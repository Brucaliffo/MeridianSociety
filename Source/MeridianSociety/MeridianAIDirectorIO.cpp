// Persistence (state, narrative cache, chronological event log), system monitor and metrics export of the AI Director.
#include "MeridianAIDirector.h"
#include "MeridianNPC.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformProcess.h"
#include "HAL/PlatformMemory.h"
#include "Async/Async.h"

DEFINE_LOG_CATEGORY_STATIC(LogMeridianAIIO, Log, All);

namespace
{
    FCriticalSection GWriteLock;
    int64 GStateWritten = 0;
    int64 GStateSerial = 0;

    void WriteFiles(const TArray<TPair<FString, FString>>& Files, int64 Serial)
    {
        FScopeLock L(&GWriteLock);
        if (Serial < GStateWritten) return;   // a newer snapshot is already on disk
        for (const TPair<FString, FString>& F : Files)
        {
            const FString Tmp = F.Key + TEXT(".tmp");
            if (FFileHelper::SaveStringToFile(F.Value, *Tmp, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
                IFileManager::Get().Move(*F.Key, *Tmp, true, true);
        }
        GStateWritten = Serial;
    }

    void AppendLines(const FString& Path, const FString& Text)
    {
        FScopeLock L(&GWriteLock);
        FFileHelper::SaveStringToFile(Text, *Path, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM, &IFileManager::Get(), FILEWRITE_Append);
    }

    double Percentile(TArray<double> V, double Q)
    {
        if (!V.Num()) return -1.0;
        V.Sort();
        return V[FMath::Clamp(FMath::RoundToInt((V.Num() - 1) * Q), 0, V.Num() - 1)];
    }
}

void AMeridianAIDirector::LoadSlot()
{
    const TSharedPtr<FJsonObject> S = MeridianJson::Load(SlotDir() / TEXT("state.json"));
    if (S.IsValid())
    {
        const TSharedPtr<FJsonObject>* F = nullptr;
        if (S->TryGetObjectField(TEXT("flags"), F))
        {
            Flags.Reset();
            for (const auto& KV : (*F)->Values)
                for (const TSharedPtr<FJsonValue>& V : KV.Value->AsArray()) Flags.FindOrAdd(FString(KV.Key)).Add(V->AsString());
        }
        Inventory = MeridianJson::Strings(S, TEXT("inventory"));
        GameClock = MeridianJson::Num(S, TEXT("clock"));
        const TSharedPtr<FJsonObject>* C = nullptr;
        if (S->TryGetObjectField(TEXT("characters"), C))
            for (const auto& KV : (*C)->Values)
            {
                FAICharacterState* St = Characters.Find(FString(KV.Key));
                const TSharedPtr<FJsonObject> J = KV.Value->AsObject();
                if (!St || !J.IsValid()) continue;
                St->Known.Reset();
                for (const FString& K : MeridianJson::Strings(J, TEXT("known"))) St->Known.Add(K);
                St->Conveyed.Reset();
                for (const FString& K : MeridianJson::Strings(J, TEXT("conveyed"))) St->Conveyed.Add(K);
                St->Memory = MeridianJson::Strings(J, TEXT("memory"));
                St->Emotion = MeridianJson::Str(J, TEXT("emotion"), St->Emotion);
                St->Relationship = MeridianJson::Str(J, TEXT("relationship"), St->Relationship);
                St->Goal = MeridianJson::Str(J, TEXT("goal"));
                St->Suspicion = static_cast<int32>(MeridianJson::Num(J, TEXT("suspicion")));
                St->Trust = static_cast<int32>(MeridianJson::Num(J, TEXT("trust")));
                St->Annoyance = static_cast<int32>(MeridianJson::Num(J, TEXT("annoyance")));
                St->LastHostile = FPlatformTime::Seconds();   // the mood carries over; its cooling restarts at load
                St->Asked = MeridianJson::Strings(J, TEXT("asked"));
                St->Claims.Reset();
                for (const TSharedPtr<FJsonObject>& O : MeridianJson::Objects(J, TEXT("claims")))
                {
                    FAIClaim X;
                    X.Text = MeridianJson::Str(O, TEXT("text"));
                    X.Question = MeridianJson::Str(O, TEXT("question"));
                    X.bLie = O->HasField(TEXT("lie")) && O->GetBoolField(TEXT("lie"));
                    X.bCase = O->HasField(TEXT("case")) && O->GetBoolField(TEXT("case"));
                    X.Seq = static_cast<int32>(MeridianJson::Num(O, TEXT("seq")));
                    St->Claims.Add(X);
                }
                St->IntentCounts.Reset();
                const TSharedPtr<FJsonObject>* IC = nullptr;
                if (J->TryGetObjectField(TEXT("intent_counts"), IC))
                    for (const auto& I : (*IC)->Values) St->IntentCounts.Add(FString(I.Key), static_cast<int32>(I.Value->AsNumber()));
            }
        UE_LOG(LogMeridianAIIO, Display, TEXT("Slot %s restored: %d objects with state, %d items"), *Slot, Flags.Num(), Inventory.Num());
    }
    const TSharedPtr<FJsonObject> K = MeridianJson::Load(SlotDir() / TEXT("cache.json"));
    if (K.IsValid())
        for (const auto& KV : K->Values)
        {
            const TSharedPtr<FJsonObject> J = KV.Value->AsObject();
            if (!J.IsValid()) continue;
            FAICacheEntry& E = Cache.Add(FString(KV.Key));
            E.Text = MeridianJson::Str(J, TEXT("text"));
            E.Context = MeridianJson::Str(J, TEXT("context"));
            E.Source = MeridianJson::Str(J, TEXT("source"));
            E.Model = MeridianJson::Str(J, TEXT("model"));
            E.Created = MeridianJson::Str(J, TEXT("created"));
            E.bUsed = MeridianJson::Bool(J, TEXT("used"));
        }
}

void AMeridianAIDirector::LoadEvents()
{
    TArray<FString> LinesIn;
    if (!FFileHelper::LoadFileToStringArray(LinesIn, *(SlotDir() / TEXT("events.jsonl")))) return;
    for (const FString& L : LinesIn)
    {
        const TSharedPtr<FJsonObject> J = MeridianJson::Parse(L);
        if (!J.IsValid()) continue;
        FAIEvent& E = Events.AddDefaulted_GetRef();
        E.Seq = static_cast<int64>(MeridianJson::Num(J, TEXT("seq")));
        E.GameTime = MeridianJson::Num(J, TEXT("t"));
        E.Wall = MeridianJson::Str(J, TEXT("wall"));
        E.Type = MeridianJson::Str(J, TEXT("type"));
        E.Actor = MeridianJson::Str(J, TEXT("actor"));
        E.Verb = MeridianJson::Str(J, TEXT("verb"));
        E.Object = MeridianJson::Str(J, TEXT("object"));
        E.Item = MeridianJson::Str(J, TEXT("item"));
        E.Text = MeridianJson::Str(J, TEXT("text"));
        E.Public = MeridianJson::Str(J, TEXT("public"));
        E.Source = MeridianJson::Str(J, TEXT("source"));
        E.Sig = MeridianJson::Str(J, TEXT("sig"));
        E.Extra = MeridianJson::Str(J, TEXT("extra"));
        E.Witnesses = MeridianJson::Strings(J, TEXT("witnesses"));
        E.Facts = MeridianJson::Strings(J, TEXT("facts"));
        E.bDeception = MeridianJson::Bool(J, TEXT("deception"));
        E.bSuspicious = MeridianJson::Bool(J, TEXT("suspicious"));
        NextSeq = FMath::Max(NextSeq, E.Seq + 1);
    }
    WrittenSeq = NextSeq - 1;
    UE_LOG(LogMeridianAIIO, Display, TEXT("Slot %s: %d events loaded"), *Slot, Events.Num());
}

TSharedRef<FJsonObject> AMeridianAIDirector::EventJson(const FAIEvent& E) const
{
    TSharedRef<FJsonObject> J = MakeShared<FJsonObject>();
    J->SetNumberField(TEXT("seq"), static_cast<double>(E.Seq));
    J->SetNumberField(TEXT("t"), FMath::RoundToDouble(E.GameTime * 1000.0) / 1000.0);
    J->SetStringField(TEXT("wall"), E.Wall);
    J->SetStringField(TEXT("type"), E.Type);
    J->SetStringField(TEXT("actor"), E.Actor);
    if (!E.Verb.IsEmpty()) J->SetStringField(TEXT("verb"), E.Verb);
    if (!E.Object.IsEmpty()) J->SetStringField(TEXT("object"), E.Object);
    if (!E.Item.IsEmpty()) J->SetStringField(TEXT("item"), E.Item);
    J->SetStringField(TEXT("text"), E.Text);
    if (!E.Public.IsEmpty()) J->SetStringField(TEXT("public"), E.Public);
    if (!E.Source.IsEmpty()) J->SetStringField(TEXT("source"), E.Source);
    if (!E.Sig.IsEmpty()) J->SetStringField(TEXT("sig"), E.Sig);
    if (!E.Extra.IsEmpty()) J->SetStringField(TEXT("extra"), E.Extra);
    if (E.Witnesses.Num()) J->SetArrayField(TEXT("witnesses"), MeridianJson::StringValues(E.Witnesses));
    if (E.Facts.Num()) J->SetArrayField(TEXT("facts"), MeridianJson::StringValues(E.Facts));
    if (E.bDeception) J->SetBoolField(TEXT("deception"), true);
    if (E.bSuspicious) J->SetBoolField(TEXT("suspicious"), true);
    return J;
}

void AMeridianAIDirector::AppendEventLine(const FAIEvent& E)
{
    PendingEventLines.Add(MeridianJson::Write(EventJson(E), false));
}

void AMeridianAIDirector::FlushEventLines(bool bSync)
{
    for (const FAIEvent& E : Events)
        if (E.Seq > WrittenSeq) AppendEventLine(E);
    if (Events.Num()) WrittenSeq = FMath::Max(WrittenSeq, Events.Last().Seq);
    if (!PendingEventLines.Num()) return;
    const FString Path = SlotDir() / TEXT("events.jsonl");
    const FString Text = FString::Join(PendingEventLines, TEXT("\n")) + TEXT("\n");
    PendingEventLines.Reset();
    if (bSync) AppendLines(Path, Text);
    else Async(EAsyncExecution::ThreadPool, [Path, Text]() { AppendLines(Path, Text); });
}

void AMeridianAIDirector::WriteState(bool bSync)
{
    TSharedRef<FJsonObject> S = MakeShared<FJsonObject>();
    S->SetNumberField(TEXT("version"), 1);
    S->SetStringField(TEXT("saved"), FDateTime::Now().ToIso8601());
    S->SetStringField(TEXT("model"), ModelLabel);
    S->SetNumberField(TEXT("clock"), GameClock);
    TSharedRef<FJsonObject> F = MakeShared<FJsonObject>();
    for (const auto& KV : Flags)
    {
        TArray<FString> A = KV.Value.Array();
        A.Sort();
        F->SetArrayField(KV.Key, MeridianJson::StringValues(A));
    }
    S->SetObjectField(TEXT("flags"), F);
    S->SetArrayField(TEXT("inventory"), MeridianJson::StringValues(Inventory));
    TSharedRef<FJsonObject> C = MakeShared<FJsonObject>();
    for (const auto& KV : Characters)
    {
        TSharedRef<FJsonObject> J = MakeShared<FJsonObject>();
        TArray<FString> Known = KV.Value.Known.Array();
        Known.Sort();
        J->SetArrayField(TEXT("known"), MeridianJson::StringValues(Known));
        TArray<FString> Conveyed = KV.Value.Conveyed.Array();
        Conveyed.Sort();
        J->SetArrayField(TEXT("conveyed"), MeridianJson::StringValues(Conveyed));
        J->SetArrayField(TEXT("memory"), MeridianJson::StringValues(KV.Value.Memory));
        J->SetStringField(TEXT("emotion"), KV.Value.Emotion);
        J->SetStringField(TEXT("relationship"), KV.Value.Relationship);
        J->SetStringField(TEXT("goal"), KV.Value.Goal);
        J->SetStringField(TEXT("mode"), KV.Value.Mode);
        J->SetNumberField(TEXT("suspicion"), KV.Value.Suspicion);
        J->SetNumberField(TEXT("trust"), KV.Value.Trust);
        J->SetNumberField(TEXT("annoyance"), KV.Value.Annoyance);
        J->SetArrayField(TEXT("asked"), MeridianJson::StringValues(KV.Value.Asked));
        TArray<TSharedPtr<FJsonValue>> Cl;
        for (const FAIClaim& X : KV.Value.Claims)
        {
            TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
            O->SetStringField(TEXT("text"), X.Text);
            O->SetStringField(TEXT("question"), X.Question);
            O->SetBoolField(TEXT("lie"), X.bLie);
            O->SetBoolField(TEXT("case"), X.bCase);
            O->SetNumberField(TEXT("seq"), X.Seq);
            Cl.Add(MakeShared<FJsonValueObject>(O));
        }
        J->SetArrayField(TEXT("claims"), Cl);
        TSharedRef<FJsonObject> IC = MakeShared<FJsonObject>();
        for (const auto& I : KV.Value.IntentCounts) IC->SetNumberField(I.Key, I.Value);
        J->SetObjectField(TEXT("intent_counts"), IC);
        C->SetObjectField(KV.Key, J);
    }
    S->SetObjectField(TEXT("characters"), C);
    TSharedRef<FJsonObject> K = MakeShared<FJsonObject>();
    for (const auto& KV : Cache)
    {
        TSharedRef<FJsonObject> J = MakeShared<FJsonObject>();
        J->SetStringField(TEXT("text"), KV.Value.Text);
        J->SetStringField(TEXT("context"), KV.Value.Context);
        J->SetStringField(TEXT("source"), KV.Value.Source);
        J->SetStringField(TEXT("model"), KV.Value.Model);
        J->SetStringField(TEXT("created"), KV.Value.Created);
        J->SetBoolField(TEXT("used"), KV.Value.bUsed);
        K->SetObjectField(KV.Key, J);
    }
    TArray<TPair<FString, FString>> Files;
    Files.Add({ SlotDir() / TEXT("state.json"), MeridianJson::Write(S, true) });
    Files.Add({ SlotDir() / TEXT("cache.json"), MeridianJson::Write(K, true) });
    const int64 Serial = ++GStateSerial;
    if (bSync) WriteFiles(Files, Serial);
    else Async(EAsyncExecution::ThreadPool, [Files, Serial]() { WriteFiles(Files, Serial); });
}

void AMeridianAIDirector::SaveNow()
{
    FlushEventLines(true);
    WriteState(true);
    Notify(FString::Printf(TEXT("Salvato: %s"), *SlotDir()));
}

void AMeridianAIDirector::ResetSlot()
{
    // New game in the same slot: back to the authored initial state, empty cache and log.
    Pending.Reset();
    PrefetchInFlight.Reset();
    Cache.Reset();
    Events.Reset();
    Inventory.Reset();
    Flags.Reset();
    Lines.Reset();
    NextSeq = 1;
    WrittenSeq = 0;
    for (const TPair<FString, FAIObjectDef>& O : Objects)
        for (const FString& F : O.Value.Initial) Flags.FindOrAdd(O.Key).Add(F);
    for (const TPair<FString, FAICharacterDef>& C : CharacterDefs)
    {
        FAICharacterState& S = Characters.FindOrAdd(C.Key);
        S = FAICharacterState();
        for (const FString& F : C.Value.Knows) S.Known.Add(F);
        S.Emotion = C.Value.Emotion;
        S.Relationship = C.Value.Relationship;
        S.Mode = TEXT("Routine");
        if (AMeridianNPC* N = Npc(C.Key)) if (AMeridianNPCController* Ctl = Cast<AMeridianNPCController>(N->GetController())) Ctl->ResetBehaviour();
    }
    {
        FScopeLock L(&GWriteLock);
        IFileManager::Get().Delete(*(SlotDir() / TEXT("events.jsonl")), false, false, true);
    }
    UpdateProps();
    Record(TEXT("session"), TEXT("director"), TEXT("Nuova partita (slot azzerato)"));
    WriteState(true);
    Notify(TEXT("Slot azzerato"));
}

// ---------------------------------------------------------------- system monitor
AMeridianAIDirector::FSys AMeridianAIDirector::Sys() const
{
    FScopeLock L(&SysLock);
    return SysData;
}

void AMeridianAIDirector::TickMonitor(float DeltaSeconds)
{
    const double T = Now();
    if (T < NextMonitor) return;
    NextMonitor = T + 2.0;
    const uint32 LlamaPid = Client ? Client->ServerPid() : 0;
    double UeRam = FPlatformMemory::GetStats().UsedPhysical / (1024.0 * 1024.0);
    double LlamaRam = 0.0;
    SIZE_T Bytes = 0;
    if (LlamaPid && FPlatformProcess::GetApplicationMemoryUsage(LlamaPid, &Bytes)) LlamaRam = Bytes / (1024.0 * 1024.0);
    {
        FScopeLock L(&SysLock);
        SysData.UeRamMB = UeRam;
        SysData.LlamaRamMB = LlamaRam;
    }
    if (*bMonitorBusy) return;
    *bMonitorBusy = true;
    TSharedPtr<FThreadSafeBool, ESPMode::ThreadSafe> Busy = bMonitorBusy;
    TWeakObjectPtr<AMeridianAIDirector> Self(this);
    Async(EAsyncExecution::ThreadPool, [Busy, Self, LlamaPid]()
    {
        // nvidia-smi runs off the game thread; the numbers are informative (whole GPU, and the llama-server process).
        int32 Rc = 0;
        FString Out, Err, Apps;
        double Used = 0, Total = 0, Llama = 0;
        if (FPlatformProcess::ExecProcess(TEXT("nvidia-smi"), TEXT("--query-gpu=memory.used,memory.total --format=csv,noheader,nounits"), &Rc, &Out, &Err) && Rc == 0)
        {
            TArray<FString> P;
            Out.ParseIntoArray(P, TEXT(","));
            if (P.Num() >= 2) { Used = FCString::Atod(*P[0].TrimStartAndEnd()); Total = FCString::Atod(*P[1].TrimStartAndEnd()); }
        }
        if (LlamaPid && FPlatformProcess::ExecProcess(TEXT("nvidia-smi"), TEXT("--query-compute-apps=pid,used_memory --format=csv,noheader,nounits"), &Rc, &Apps, &Err) && Rc == 0)
        {
            TArray<FString> Rows;
            Apps.ParseIntoArrayLines(Rows);
            for (const FString& R : Rows)
            {
                TArray<FString> P;
                R.ParseIntoArray(P, TEXT(","));
                if (P.Num() >= 2 && static_cast<uint32>(FCString::Atoi64(*P[0].TrimStartAndEnd())) == LlamaPid) Llama = FCString::Atod(*P[1].TrimStartAndEnd());
            }
        }
        AsyncTask(ENamedThreads::GameThread, [Self, Busy, Used, Total, Llama]()
        {
            if (AMeridianAIDirector* D = Self.Get())
            {
                FScopeLock L(&D->SysLock);
                D->SysData.GpuUsedMB = Used;
                D->SysData.GpuTotalMB = Total;
                D->SysData.LlamaVramMB = Llama;
                D->SysData.bValid = Total > 0;
            }
            *Busy = false;
        });
    });
}

// ---------------------------------------------------------------- export
FString AMeridianAIDirector::ExportMetrics(const FString& Tag)
{
    const FString Dir = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("AISandbox") / TEXT("metrics"));
    IFileManager::Get().MakeDirectory(*Dir, true);
    const FString Base = Dir / FDateTime::Now().ToString(TEXT("%Y%m%d-%H%M%S")) + (Tag.IsEmpty() ? FString() : TEXT("_") + Tag);
    TSharedRef<FJsonObject> J = MakeShared<FJsonObject>();
    J->SetStringField(TEXT("model"), ModelLabel);
    J->SetStringField(TEXT("model_id"), ModelId);
    J->SetStringField(TEXT("slot"), Slot);
    J->SetStringField(TEXT("llm_state"), Client ? Client->StateText() : FString(TEXT("none")));
    J->SetNumberField(TEXT("model_load_s"), Client ? Client->LoadSeconds() : 0.0);
    const FSys S = Sys();
    TSharedRef<FJsonObject> SysJ = MakeShared<FJsonObject>();
    SysJ->SetNumberField(TEXT("gpu_used_mb"), S.GpuUsedMB);
    SysJ->SetNumberField(TEXT("gpu_total_mb"), S.GpuTotalMB);
    SysJ->SetNumberField(TEXT("llama_vram_mb"), S.LlamaVramMB);
    SysJ->SetNumberField(TEXT("ue_ram_mb"), S.UeRamMB);
    SysJ->SetNumberField(TEXT("llama_ram_mb"), S.LlamaRamMB);
    J->SetObjectField(TEXT("system"), SysJ);
    TSharedRef<FJsonObject> St = MakeShared<FJsonObject>();
    St->SetNumberField(TEXT("pregenerated"), Stats.Pregen);
    St->SetNumberField(TEXT("cache_hits"), Stats.CacheHits);
    St->SetNumberField(TEXT("cache_misses"), Stats.CacheMisses);
    St->SetNumberField(TEXT("prefetch_hits"), Stats.PrefetchHits);
    St->SetNumberField(TEXT("live"), Stats.Live);
    St->SetNumberField(TEXT("fallback"), Stats.Fallback);
    St->SetNumberField(TEXT("prefetch_submitted"), Stats.PrefetchSubmitted);
    St->SetNumberField(TEXT("prefetch_stored"), Stats.PrefetchStored);
    St->SetNumberField(TEXT("prefetch_preempted"), Stats.PrefetchPreempted);
    St->SetNumberField(TEXT("leaks_blocked"), Stats.LeaksBlocked);
    St->SetNumberField(TEXT("repeat_sentences_dropped"), Stats.RepeatsDropped);
    St->SetNumberField(TEXT("repeat_answers_replaced"), Stats.RepeatAnswers);
    St->SetNumberField(TEXT("confessions_by_model"), Stats.Confessions);
    St->SetNumberField(TEXT("confessions_authored"), Stats.ForcedAdmissions);
    St->SetNumberField(TEXT("invented_blocked"), Stats.InventedBlocked);
    St->SetNumberField(TEXT("cache_entries"), Cache.Num());
    St->SetNumberField(TEXT("events"), Events.Num());
    J->SetObjectField(TEXT("stats"), St);

    // Summary per kind and source: median and 95th percentile of each timing.
    TMap<FString, TArray<const FAIMetric*>> Groups;
    for (const FAIMetric& M : Metrics) Groups.FindOrAdd(M.Kind + TEXT("/") + M.Source).Add(&M);
    TSharedRef<FJsonObject> Sum = MakeShared<FJsonObject>();
    for (const auto& G : Groups)
    {
        TArray<double> Ttft, First, Total, Tps;
        for (const FAIMetric* M : G.Value)
        {
            if (M->bCancelled) continue;
            if (M->TtftMs >= 0) Ttft.Add(M->TtftMs);
            if (M->FirstSentenceMs >= 0) First.Add(M->FirstSentenceMs);
            if (M->TotalMs >= 0) Total.Add(M->TotalMs);
            if (M->TokPerSec > 0) Tps.Add(M->TokPerSec);
        }
        TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
        O->SetNumberField(TEXT("count"), G.Value.Num());
        O->SetNumberField(TEXT("ttft_median_ms"), Percentile(Ttft, 0.5));
        O->SetNumberField(TEXT("ttft_p95_ms"), Percentile(Ttft, 0.95));
        O->SetNumberField(TEXT("first_sentence_median_ms"), Percentile(First, 0.5));
        O->SetNumberField(TEXT("first_sentence_p95_ms"), Percentile(First, 0.95));
        O->SetNumberField(TEXT("total_median_ms"), Percentile(Total, 0.5));
        O->SetNumberField(TEXT("total_p95_ms"), Percentile(Total, 0.95));
        O->SetNumberField(TEXT("tok_s_median"), Percentile(Tps, 0.5));
        Sum->SetObjectField(G.Key, O);
    }
    J->SetObjectField(TEXT("summary"), Sum);

    TArray<TSharedPtr<FJsonValue>> Rows;
    FString Csv = TEXT("id,wall,kind,agent,source,model,queue_ms,ttft_ms,first_sentence_ms,total_ms,prompt_ms,tok_s,prompt_tokens,cached_tokens,tokens,cancelled,validation,fps,sig,note,text\n");
    auto Q = [](const FString& S) { return TEXT("\"") + S.Replace(TEXT("\""), TEXT("\"\"")) + TEXT("\""); };
    for (const FAIMetric& M : Metrics)
    {
        TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
        O->SetNumberField(TEXT("id"), M.Id);
        O->SetNumberField(TEXT("wall"), M.Wall);
        O->SetStringField(TEXT("kind"), M.Kind);
        O->SetStringField(TEXT("agent"), M.Agent);
        O->SetStringField(TEXT("source"), M.Source);
        O->SetStringField(TEXT("model"), M.Model);
        O->SetNumberField(TEXT("queue_ms"), M.QueueMs);
        O->SetNumberField(TEXT("ttft_ms"), M.TtftMs);
        O->SetNumberField(TEXT("first_sentence_ms"), M.FirstSentenceMs);
        O->SetNumberField(TEXT("total_ms"), M.TotalMs);
        O->SetNumberField(TEXT("prompt_ms"), M.PromptMs);
        O->SetNumberField(TEXT("tok_s"), M.TokPerSec);
        O->SetNumberField(TEXT("prompt_tokens"), M.PromptTokens);
        O->SetNumberField(TEXT("cached_tokens"), M.CachedTokens);
        O->SetNumberField(TEXT("tokens"), M.Tokens);
        O->SetBoolField(TEXT("cancelled"), M.bCancelled);
        O->SetStringField(TEXT("validation"), M.Validation);
        O->SetNumberField(TEXT("fps"), M.Fps);
        O->SetStringField(TEXT("sig"), M.Sig);
        O->SetStringField(TEXT("note"), M.Note);
        O->SetStringField(TEXT("text"), M.Text);
        O->SetStringField(TEXT("intent"), M.Intent);
        O->SetStringField(TEXT("raw"), M.Raw);
        O->SetStringField(TEXT("claims"), M.Claims);
        O->SetStringField(TEXT("profile"), M.Profile);
        O->SetStringField(TEXT("mood"), M.Mood);
        Rows.Add(MakeShared<FJsonValueObject>(O));
        Csv += FString::Printf(TEXT("%d,%.3f,%s,%s,%s,%s,%.1f,%.1f,%.1f,%.2f,%.1f,%.1f,%d,%d,%d,%d,%s,%.1f,%s,%s,%s\n"),
            M.Id, M.Wall, *M.Kind, *M.Agent, *M.Source, *Q(M.Model), M.QueueMs, M.TtftMs, M.FirstSentenceMs, M.TotalMs, M.PromptMs, M.TokPerSec,
            M.PromptTokens, M.CachedTokens, M.Tokens, M.bCancelled ? 1 : 0, *Q(M.Validation), M.Fps, *M.Sig, *Q(M.Note), *Q(M.Text));
    }
    J->SetArrayField(TEXT("requests"), Rows);
    TSharedRef<FJsonObject> Agents = MakeShared<FJsonObject>();
    for (const auto& KV : Characters)
    {
        TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
        O->SetStringField(TEXT("mode"), KV.Value.Mode);
        O->SetStringField(TEXT("goal"), KV.Value.Goal);
        O->SetStringField(TEXT("emotion"), KV.Value.Emotion);
        O->SetNumberField(TEXT("suspicion"), KV.Value.Suspicion);
        O->SetNumberField(TEXT("trust"), KV.Value.Trust);
        Agents->SetObjectField(KV.Key, O);
    }
    J->SetObjectField(TEXT("agents"), Agents);
    MeridianJson::Save(J, Base + TEXT(".json"));
    FFileHelper::SaveStringToFile(Csv, *(Base + TEXT(".csv")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    Notify(FString::Printf(TEXT("Metriche esportate: %s.json / .csv"), *FPaths::GetCleanFilename(Base)), 4.f);
    return Base;
}
