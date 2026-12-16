#include "MeridianLLM.h"
#include "MeridianAITypes.h"
#include "HAL/RunnableThread.h"
#include "HAL/PlatformProcess.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Sockets.h"
#include "SocketSubsystem.h"
#include "IPAddress.h"
#include "Dom/JsonObject.h"

DEFINE_LOG_CATEGORY_STATIC(LogMeridianLLM, Log, All);

namespace
{
    FSocket* ConnectLocal(int32 Port)
    {
        ISocketSubsystem* SS = ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM);
        if (!SS) return nullptr;
        FSocket* S = SS->CreateSocket(NAME_Stream, TEXT("MeridianLLM"), false);
        if (!S) return nullptr;
        TSharedRef<FInternetAddr> Addr = SS->CreateInternetAddr();
        Addr->SetIp(0x7F000001u);
        Addr->SetPort(Port);
        S->SetNoDelay(true);
        if (!S->Connect(*Addr))
        {
            S->Close();
            SS->DestroySocket(S);
            return nullptr;
        }
        return S;
    }

    void CloseSocket(FSocket*& S)
    {
        if (!S) return;
        S->Close();
        ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM)->DestroySocket(S);
        S = nullptr;
    }

    bool SendAll(FSocket* S, const uint8* Data, int32 Size)
    {
        int32 Done = 0;
        while (Done < Size)
        {
            int32 Sent = 0;
            if (!S->Send(Data + Done, Size - Done, Sent) || Sent <= 0) return false;
            Done += Sent;
        }
        return true;
    }

    FString Utf8(const uint8* Data, int32 Size)
    {
        if (Size <= 0) return FString();
        const FUTF8ToTCHAR Conv(reinterpret_cast<const ANSICHAR*>(Data), Size);
        return FString(Conv.Length(), Conv.Get());
    }

    /** Incremental HTTP/1.1 response reader: header, optional chunked transfer coding, body split into lines. */
    struct FHttpStream
    {
        TArray<uint8> Raw, Body;
        int32 Status = 0;
        bool bHeader = false, bChunked = false, bEnd = false;

        void Feed(const uint8* Data, int32 Size)
        {
            Raw.Append(Data, Size);
            if (!bHeader)
            {
                int32 End = -1;
                for (int32 i = 0; i + 3 < Raw.Num(); ++i)
                    if (Raw[i] == '\r' && Raw[i + 1] == '\n' && Raw[i + 2] == '\r' && Raw[i + 3] == '\n') { End = i; break; }
                if (End < 0) return;
                const FString Head = Utf8(Raw.GetData(), End);
                FString Line, Rest;
                if (!Head.Split(TEXT("\r\n"), &Line, &Rest)) Line = Head;
                TArray<FString> Parts;
                Line.ParseIntoArrayWS(Parts);
                Status = Parts.Num() > 1 ? FCString::Atoi(*Parts[1]) : 0;
                bChunked = Head.Contains(TEXT("transfer-encoding: chunked"), ESearchCase::IgnoreCase);
                bHeader = true;
                Raw.RemoveAt(0, End + 4);
            }
            if (!bChunked)
            {
                Body.Append(Raw);
                Raw.Reset();
                return;
            }
            int32 Pos = 0;
            while (!bEnd)
            {
                int32 Crlf = -1;
                for (int32 i = Pos; i + 1 < Raw.Num(); ++i) if (Raw[i] == '\r' && Raw[i + 1] == '\n') { Crlf = i; break; }
                if (Crlf < 0) break;
                FString SizeText = Utf8(Raw.GetData() + Pos, Crlf - Pos);
                int32 Semi;
                if (SizeText.FindChar(TEXT(';'), Semi)) SizeText.LeftInline(Semi);
                SizeText.TrimStartAndEndInline();
                const int32 Chunk = static_cast<int32>(FParse::HexNumber(*SizeText));
                if (Chunk == 0) { bEnd = true; Pos = Crlf + 2; break; }
                if (Raw.Num() < Crlf + 2 + Chunk + 2) break;
                Body.Append(Raw.GetData() + Crlf + 2, Chunk);
                Pos = Crlf + 2 + Chunk + 2;
            }
            if (Pos > 0) Raw.RemoveAt(0, Pos);
        }

        bool NextLine(FString& Out)
        {
            int32 Nl = INDEX_NONE;
            Body.Find('\n', Nl);
            if (Nl == INDEX_NONE) return false;
            int32 Len = Nl;
            if (Len > 0 && Body[Len - 1] == '\r') --Len;
            Out = Utf8(Body.GetData(), Len);
            Body.RemoveAt(0, Nl + 1);
            return true;
        }

        FString Rest() const { return Utf8(Body.GetData(), Body.Num()); }
    };
}

FMeridianLLM::FMeridianLLM()
{
    Wake = FPlatformProcess::GetSynchEventFromPool(false);
}

FMeridianLLM::~FMeridianLLM()
{
    Shutdown();
    if (Wake) { FPlatformProcess::ReturnSynchEventToPool(Wake); Wake = nullptr; }
}

void FMeridianLLM::Start(const FLLMServerConfig& In)
{
    {
        FScopeLock L(&Lock);
        NextConfig = In;
    }
    bRestart = true;
    SetState(In.Model.IsEmpty() ? ELLMState::Disabled : ELLMState::Loading, In.Model.IsEmpty() ? TEXT("no model") : TEXT("starting"));
    if (!Thread) Thread = FRunnableThread::Create(this, TEXT("MeridianLLM"), 0, TPri_BelowNormal);
    Wake->Trigger();
}

void FMeridianLLM::Shutdown()
{
    if (!Thread) return;
    bStopping = true;
    Wake->Trigger();
    Thread->WaitForCompletion();
    delete Thread;
    Thread = nullptr;
}

void FMeridianLLM::SetState(ELLMState S, const FString& Msg)
{
    State = static_cast<uint8>(S);
    FScopeLock L(&Lock);
    Message = Msg;
}

FString FMeridianLLM::StateText() const
{
    static const TCHAR* Names[] = { TEXT("DISABLED"), TEXT("LOADING"), TEXT("READY"), TEXT("ERROR") };
    FScopeLock L(&Lock);
    return Message.IsEmpty() ? FString(Names[State.load()]) : FString::Printf(TEXT("%s (%s)"), Names[State.load()], *Message);
}

FString FMeridianLLM::ModelLabel() const
{
    FScopeLock L(&Lock);
    const FLLMServerConfig& C = bRestart ? NextConfig : Config;
    return C.Model.IsEmpty() ? FString(TEXT("none")) : C.ModelLabel;
}

int32 FMeridianLLM::Submit(FLLMRequest R)
{
    FScopeLock L(&Lock);
    R.Id = ++NextId;
    R.EnqueueTime = FPlatformTime::Seconds();
    (R.Priority == ELLMPriority::Urgent ? Urgent : Prefetch).Add(R);
    Wake->Trigger();
    return R.Id;
}

void FMeridianLLM::Cancel(int32 Id)
{
    FScopeLock L(&Lock);
    for (TArray<FLLMRequest>* Q : { &Urgent, &Prefetch })
        for (int32 i = 0; i < Q->Num(); ++i)
            if ((*Q)[i].Id == Id)
            {
                Q->RemoveAt(i);
                FLLMEvent E;
                E.Type = ELLMEventType::Done;
                E.Id = Id;
                E.bCancelled = true;
                E.Error = TEXT("cancelled in queue");
                Events.Enqueue(E);
                return;
            }
    if (Active.load() == Id) CancelId = Id;
}

int32 FMeridianLLM::Queued(ELLMPriority P) const
{
    FScopeLock L(&Lock);
    return P == ELLMPriority::Urgent ? Urgent.Num() : Prefetch.Num();
}

bool FMeridianLLM::HasUrgent() const
{
    FScopeLock L(&Lock);
    return Urgent.Num() > 0;
}

bool FMeridianLLM::PopNext(FLLMRequest& Out)
{
    FScopeLock L(&Lock);
    TArray<FLLMRequest>& Q = Urgent.Num() ? Urgent : Prefetch;
    if (!Q.Num()) return false;
    Out = Q[0];
    Q.RemoveAt(0);
    return true;
}

uint32 FMeridianLLM::Run()
{
    while (!bStopping)
    {
        if (bRestart.exchange(false))
        {
            KillServer();
            {
                FScopeLock L(&Lock);
                Config = NextConfig;
            }
            LaunchServer();
        }
        const ELLMState S = GetState();
        if (S == ELLMState::Loading) { PollHealth(); FPlatformProcess::Sleep(0.2f); continue; }
        if (S != ELLMState::Ready) { Wake->Wait(100); continue; }
        if (!FPlatformProcess::IsProcRunning(Proc)) { SetState(ELLMState::Error, TEXT("server exited")); continue; }
        FLLMRequest R;
        if (!PopNext(R)) { Wake->Wait(50); continue; }
        Execute(R);
    }
    KillServer();
    return 0;
}

void FMeridianLLM::KillStale()
{
    // A previous session that crashed may have left its server running: stop it only if it is our llama-server.
    FString Text;
    if (Config.PidFile.IsEmpty() || !FFileHelper::LoadFileToString(Text, *Config.PidFile)) return;
    const uint32 Old = static_cast<uint32>(FCString::Atoi64(*Text));
    if (Old && FPlatformProcess::IsApplicationRunning(Old) && FPlatformProcess::GetApplicationName(Old).Contains(TEXT("llama-server")))
    {
        FProcHandle H = FPlatformProcess::OpenProcess(Old);
        if (H.IsValid()) { FPlatformProcess::TerminateProc(H, true); FPlatformProcess::CloseProc(H); }
        UE_LOG(LogMeridianLLM, Warning, TEXT("Stopped stale llama-server %u"), Old);
    }
    IFileManager::Get().Delete(*Config.PidFile);
}

void FMeridianLLM::LaunchServer()
{
    if (Config.Model.IsEmpty()) { SetState(ELLMState::Disabled, TEXT("no model")); return; }
    if (!FPaths::FileExists(Config.Exe)) { SetState(ELLMState::Error, FString::Printf(TEXT("missing %s"), *Config.Exe)); return; }
    if (!FPaths::FileExists(Config.Model)) { SetState(ELLMState::Error, FString::Printf(TEXT("missing %s"), *Config.Model)); return; }
    KillStale();
    // Skip ports something else already answers on.
    for (int32 i = 0; i < 10; ++i)
    {
        FSocket* S = ConnectLocal(Config.Port);
        if (!S) break;
        CloseSocket(S);
        ++Config.Port;
    }
    FString Args = FString::Printf(TEXT("-m \"%s\" --host 127.0.0.1 --port %d -c %d -np %d -ngl %d %s"),
        *Config.Model, Config.Port, Config.Ctx, Config.Parallel, Config.GpuLayers, *Config.Extra);
    if (!Config.LogFile.IsEmpty()) Args += FString::Printf(TEXT(" --log-file \"%s\""), *Config.LogFile);
    uint32 NewPid = 0;
    Proc = FPlatformProcess::CreateProc(*Config.Exe, *Args, false, true, true, &NewPid, 0, *FPaths::GetPath(Config.Exe), nullptr, nullptr);
    if (!Proc.IsValid()) { SetState(ELLMState::Error, TEXT("launch failed")); return; }
    Pid = NewPid;
    if (!Config.PidFile.IsEmpty()) FFileHelper::SaveStringToFile(FString::Printf(TEXT("%u"), NewPid), *Config.PidFile);
    LaunchTime = FPlatformTime::Seconds();
    LoadTime = 0.0;
    SetState(ELLMState::Loading, FString::Printf(TEXT("loading %s"), *Config.ModelLabel));
    UE_LOG(LogMeridianLLM, Display, TEXT("llama-server pid %u port %d: %s %s"), NewPid, Config.Port, *Config.Exe, *Args);
}

void FMeridianLLM::KillServer()
{
    if (Proc.IsValid())
    {
        FPlatformProcess::TerminateProc(Proc, true);
        FPlatformProcess::WaitForProc(Proc);
        FPlatformProcess::CloseProc(Proc);
        Proc.Reset();
        UE_LOG(LogMeridianLLM, Display, TEXT("llama-server %u stopped"), Pid.load());
    }
    Pid = 0;
    if (!Config.PidFile.IsEmpty()) IFileManager::Get().Delete(*Config.PidFile, false, false, true);
}

void FMeridianLLM::PollHealth()
{
    if (!FPlatformProcess::IsProcRunning(Proc)) { SetState(ELLMState::Error, TEXT("server exited while loading")); return; }
    if (FPlatformTime::Seconds() - LaunchTime > 180.0) { SetState(ELLMState::Error, TEXT("load timeout")); return; }
    FSocket* S = ConnectLocal(Config.Port);
    if (!S) return;
    const FString Req = FString::Printf(TEXT("GET /health HTTP/1.1\r\nHost: 127.0.0.1:%d\r\nConnection: close\r\n\r\n"), Config.Port);
    const FTCHARToUTF8 U(*Req);
    FHttpStream H;
    if (SendAll(S, reinterpret_cast<const uint8*>(U.Get()), U.Length()))
    {
        uint8 Buf[2048];
        const double T0 = FPlatformTime::Seconds();
        while (!H.bHeader && FPlatformTime::Seconds() - T0 < 1.0)
        {
            if (!S->Wait(ESocketWaitConditions::WaitForRead, FTimespan::FromMilliseconds(50))) continue;
            int32 N = 0;
            const bool bOk = S->Recv(Buf, sizeof(Buf), N);
            if (N > 0) H.Feed(Buf, N);
            if (!bOk) break;
        }
    }
    CloseSocket(S);
    if (H.Status == 200)
    {
        LoadTime = FPlatformTime::Seconds() - LaunchTime;
        SetState(ELLMState::Ready, FString());
        UE_LOG(LogMeridianLLM, Display, TEXT("llama-server ready in %.2f s (%s)"), LoadTime.load(), *Config.ModelLabel);
    }
}

void FMeridianLLM::Execute(const FLLMRequest& R)
{
    const double T0 = FPlatformTime::Seconds();
    Active = R.Id;
    bActivePrefetch = R.Priority == ELLMPriority::Prefetch;
    FLLMEvent Done;
    Done.Type = ELLMEventType::Done;
    Done.Id = R.Id;
    Done.QueueMs = (T0 - R.EnqueueTime) * 1000.0;

    TSharedRef<FJsonObject> J = MakeShared<FJsonObject>();
    TArray<TSharedPtr<FJsonValue>> Messages;
    auto Msg = [&](const TCHAR* Role, const FString& Content)
    {
        TSharedRef<FJsonObject> M = MakeShared<FJsonObject>();
        M->SetStringField(TEXT("role"), Role);
        M->SetStringField(TEXT("content"), Content);
        Messages.Add(MakeShared<FJsonValueObject>(M));
    };
    Msg(TEXT("system"), R.System);
    Msg(TEXT("user"), R.User);
    J->SetArrayField(TEXT("messages"), Messages);
    J->SetBoolField(TEXT("stream"), true);
    J->SetNumberField(TEXT("max_tokens"), R.MaxTokens);
    J->SetNumberField(TEXT("temperature"), R.Temperature);
    J->SetNumberField(TEXT("top_p"), R.TopP);
    J->SetNumberField(TEXT("top_k"), R.TopK);
    J->SetNumberField(TEXT("seed"), R.Seed);
    if (R.PresencePenalty > 0.f) J->SetNumberField(TEXT("presence_penalty"), R.PresencePenalty);
    for (const auto& KV : R.Sampling) J->SetNumberField(KV.Key, KV.Value);
    if (!R.JsonSchema.IsEmpty())
    {
        TSharedPtr<FJsonObject> Schema;
        const TSharedRef<TJsonReader<>> Rd = TJsonReaderFactory<>::Create(R.JsonSchema);
        if (FJsonSerializer::Deserialize(Rd, Schema) && Schema.IsValid()) J->SetObjectField(TEXT("json_schema"), Schema);
    }
    J->SetBoolField(TEXT("cache_prompt"), true);
    // Separate slots keep the urgent conversation prefix cached while prefetch runs on the other one.
    if (Config.Parallel > 1) J->SetNumberField(TEXT("id_slot"), R.Priority == ELLMPriority::Urgent ? 0 : 1);
    TSharedRef<FJsonObject> Kw = MakeShared<FJsonObject>();
    Kw->SetBoolField(TEXT("enable_thinking"), false);
    J->SetObjectField(TEXT("chat_template_kwargs"), Kw);
    const FString Body = MeridianJson::Write(J, false);
    const FTCHARToUTF8 BodyUtf8(*Body);
    const FString Head = FString::Printf(TEXT("POST /v1/chat/completions HTTP/1.1\r\nHost: 127.0.0.1:%d\r\nContent-Type: application/json\r\nAccept: text/event-stream\r\nContent-Length: %d\r\nConnection: close\r\n\r\n"),
        Config.Port, BodyUtf8.Length());
    const FTCHARToUTF8 HeadUtf8(*Head);

    FSocket* S = ConnectLocal(Config.Port);
    const double Send = FPlatformTime::Seconds();
    FHttpStream H;
    FString Text;
    if (!S || !SendAll(S, reinterpret_cast<const uint8*>(HeadUtf8.Get()), HeadUtf8.Length()) || !SendAll(S, reinterpret_cast<const uint8*>(BodyUtf8.Get()), BodyUtf8.Length()))
    {
        Done.Error = TEXT("connect/send failed");
    }
    else
    {
        uint8 Buf[16384];
        bool bFinished = false;
        while (!bFinished)
        {
            if (bStopping) { Done.bCancelled = true; Done.Error = TEXT("shutdown"); break; }
            if (CancelId.load() == R.Id) { Done.bCancelled = true; Done.Error = TEXT("cancelled"); break; }
            if (R.Priority == ELLMPriority::Prefetch && HasUrgent()) { Done.bCancelled = true; Done.Error = TEXT("preempted"); break; }
            if (FPlatformTime::Seconds() - Send > Config.TimeoutSeconds) { Done.Error = TEXT("timeout"); break; }
            if (!S->Wait(ESocketWaitConditions::WaitForRead, FTimespan::FromMilliseconds(5))) continue;
            int32 N = 0;
            const bool bOk = S->Recv(Buf, sizeof(Buf), N);
            if (N > 0) H.Feed(Buf, N);
            FString Line;
            while (H.NextLine(Line))
            {
                if (!Line.StartsWith(TEXT("data:"))) continue;
                const FString Data = Line.Mid(5).TrimStartAndEnd();
                if (Data == TEXT("[DONE]")) { bFinished = true; break; }
                const TSharedPtr<FJsonObject> O = MeridianJson::Parse(Data);
                if (!O.IsValid()) continue;
                const TSharedPtr<FJsonObject>* Err = nullptr;
                if (O->TryGetObjectField(TEXT("error"), Err)) { Done.Error = MeridianJson::Str(*Err, TEXT("message"), TEXT("server error")); bFinished = true; break; }
                const TArray<TSharedPtr<FJsonValue>>* Choices = nullptr;
                if (O->TryGetArrayField(TEXT("choices"), Choices) && Choices->Num() > 0)
                {
                    const TSharedPtr<FJsonObject> C = (*Choices)[0]->AsObject();
                    const TSharedPtr<FJsonObject>* Delta = nullptr;
                    FString Piece;
                    if (C.IsValid() && C->TryGetObjectField(TEXT("delta"), Delta) && (*Delta)->TryGetStringField(TEXT("content"), Piece) && !Piece.IsEmpty())
                    {
                        if (Done.TtftMs < 0) Done.TtftMs = (FPlatformTime::Seconds() - Send) * 1000.0;
                        Text += Piece;
                        FLLMEvent E;
                        E.Type = ELLMEventType::Delta;
                        E.Id = R.Id;
                        E.Text = Piece;
                        Events.Enqueue(E);
                    }
                }
                const TSharedPtr<FJsonObject>* T = nullptr;
                if (O->TryGetObjectField(TEXT("timings"), T))
                {
                    Done.PromptTokens = static_cast<int32>(MeridianJson::Num(*T, TEXT("prompt_n")));
                    Done.CachedTokens = static_cast<int32>(MeridianJson::Num(*T, TEXT("cache_n")));
                    Done.PromptMs = MeridianJson::Num(*T, TEXT("prompt_ms"));
                    Done.Tokens = static_cast<int32>(MeridianJson::Num(*T, TEXT("predicted_n")));
                    Done.GenMs = MeridianJson::Num(*T, TEXT("predicted_ms"));
                    Done.TokPerSec = MeridianJson::Num(*T, TEXT("predicted_per_second"));
                }
            }
            if (H.bEnd || !bOk) bFinished = true;
        }
        if (H.bHeader && H.Status != 200 && Done.Error.IsEmpty() && !Done.bCancelled)
            Done.Error = FString::Printf(TEXT("http %d %s"), H.Status, *H.Rest().Left(200));
    }
    CloseSocket(S);
    Done.TotalMs = (FPlatformTime::Seconds() - Send) * 1000.0;
    Done.Text = Text;
    Done.bOk = Done.Error.IsEmpty() && !Done.bCancelled;
    if (!Done.bOk && !Done.bCancelled) UE_LOG(LogMeridianLLM, Warning, TEXT("request %d failed: %s"), R.Id, *Done.Error);
    CancelId = 0;
    Active = 0;
    bActivePrefetch = false;
    ++CompletedCount;
    Events.Enqueue(Done);
}
