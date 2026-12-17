// Phase VIII-0C: automated interrogations. A second, separate model context plays the detective with a player profile;
// the character answers through the normal Director pipeline (intent, mood, selective prompt, validation, memory).
//
//   -MeridianAITest=simulate -MeridianSimChar=arthur -MeridianSimProfile=aggressive
//       [-MeridianSimSessions=10] [-MeridianSimTurns=20] [-MeridianSimFirstSession=0] [-MeridianSimOut=massive]
//       [-MeridianSimAnchors=<file in Content/MeridianAI/Tests>]   fixed detective lines at given turns (long-memory probes)
//       [-MeridianSimEncounter=25]     end the conversation every N turns and let simulated hours pass (separate encounters)
//       [-MeridianSimFirstTurn=0]      turn index to start from (continuing a saved session in a new process)
//       [-MeridianSimContinue]         keep the slot state (no reset) for the first session
//       [-MeridianSimSave]             save the slot at the end of every session
//
// Every session is written as soon as it ends to Saved/AISandbox/sim/<out>/<char>_<profile>_<NN>.json; a session whose
// file exists is skipped, so an interrupted campaign resumes where it stopped.
#include "MeridianAIDirector.h"
#include "MeridianNPC.h"
#include "MeridianLLM.h"
#include "Misc/Paths.h"
#include "Misc/CommandLine.h"
#include "HAL/FileManager.h"

DEFINE_LOG_CATEGORY_STATIC(LogMeridianSim, Log, All);
#define STEP(Name, ...) Steps.Add({ TEXT(Name), [this](float Dt) -> bool __VA_ARGS__ })

namespace MeridianSim
{
    struct FRun
    {
        FString Char, Other, Profile, Out, Dir;
        int32 Sessions = 10, Turns = 20, FirstSession = 0, FirstTurn = 0, Encounter = 0;
        bool bContinue = false, bSave = false;
        TSharedPtr<FJsonObject> Data, Prof, Anchors;
        // progress
        int32 Phase = 0, Session = 0, Turn = 0, SideId = 0, ReqId = 0, Seq0 = 0, Counter = 0;
        double PhaseStart = 0.0, AskTime = 0.0, InvestigatorMs = 0.0;
        FString Line, LineKind;
        TArray<TPair<FString, FString>> Transcript;
        TArray<TSharedPtr<FJsonValue>> Records;
        FString SessionStarted;
        int32 Live0 = 0, Fallback0 = 0, Leaks0 = 0, Repeats0 = 0, Retries0 = 0, RepeatRetries0 = 0, RepeatAnswers0 = 0;
    };

    static FString Fill(FString T, const TMap<FString, FString>& Vars)
    {
        for (const auto& KV : Vars) T.ReplaceInline(*(TEXT("{") + KV.Key + TEXT("}")), *KV.Value);
        return T;
    }

    /** First usable line of the simulated detective's output. */
    static FString CleanLine(FString In)
    {
        In.ReplaceInline(TEXT("\r"), TEXT(""));
        TArray<FString> Parts;
        In.ParseIntoArray(Parts, TEXT("\n"), true);
        FString L;
        for (FString P : Parts) { P.TrimStartAndEndInline(); if (P.Len() > 1) { L = P; break; } }
        for (const TCHAR* Prefix : { TEXT("Detective:"), TEXT("Detective :"), TEXT("Il detective:"), TEXT("D:") })
            if (L.StartsWith(Prefix, ESearchCase::IgnoreCase)) L = L.Mid(FCString::Strlen(Prefix)).TrimStart();
        L.TrimStartAndEndInline();
        while (L.Len() > 1 && (L.StartsWith(TEXT("«")) || L.StartsWith(TEXT("\"")) || L.StartsWith(TEXT("“")))) L = L.Mid(1);
        while (L.Len() > 1 && (L.EndsWith(TEXT("»")) || L.EndsWith(TEXT("\"")) || L.EndsWith(TEXT("”")))) L = L.LeftChop(1);
        L.TrimStartAndEndInline();
        if (L.Len() > 240) L = L.Left(240);
        return L;
    }
}

TSharedRef<FJsonObject> AMeridianAIDirector::TurnRecord(const FString& To, const FString& Say, int32 ReqId, int32 Seq0) const
{
    FAIMetric M = Last;
    ReqId = FinalRequest(ReqId);
    for (int32 k = Metrics.Num() - 1; k >= 0; --k) if (ReqId && Metrics[k].Id == ReqId) { M = Metrics[k]; break; }
    const FAICharacterState* S = Characters.Find(To);
    FString Answer, Intent;
    for (int32 k = Events.Num() - 1; k >= 0 && Events[k].Seq >= Seq0; --k)
        if (Events[k].Actor == To && (Events[k].Type == TEXT("dialogue_a") || Events[k].Type == TEXT("testimony"))) { Answer = Events[k].Text; break; }
    TArray<FString> Requests, Seen;
    for (const FAIEvent& E : Events)
    {
        if (E.Seq < Seq0) continue;
        if (E.Type == TEXT("dialogue_q") && Intent.IsEmpty()) Intent = E.Extra.Replace(TEXT("intent:"), TEXT(""));
        else if (E.Type == TEXT("request_done")) Requests.Add(E.Actor + TEXT(":") + E.Extra);
        else if (E.Type == TEXT("conversation_ended")) Seen.Add(TEXT("ended"));
    }
    TArray<FString> Conv = S ? S->Conveyed.Array() : TArray<FString>();
    Conv.Sort();
    TSharedRef<FJsonObject> T = MakeShared<FJsonObject>();
    T->SetStringField(TEXT("to"), To);
    T->SetStringField(TEXT("say"), Say);
    T->SetStringField(TEXT("answer"), Answer);
    T->SetStringField(TEXT("source"), M.Source);
    T->SetStringField(TEXT("validation"), M.Validation);
    T->SetStringField(TEXT("intent"), Intent);
    T->SetStringField(TEXT("profile"), M.Profile);
    T->SetStringField(TEXT("mood"), M.Mood);
    T->SetStringField(TEXT("raw"), M.Raw);
    T->SetStringField(TEXT("claims"), M.Claims);
    T->SetNumberField(TEXT("first_sentence_ms"), M.FirstSentenceMs);
    T->SetNumberField(TEXT("total_ms"), M.TotalMs);
    T->SetNumberField(TEXT("tokens"), M.Tokens);
    T->SetNumberField(TEXT("prompt_tokens"), M.PromptTokens);
    T->SetNumberField(TEXT("annoyance"), S ? S->Annoyance : 0);
    T->SetNumberField(TEXT("trust"), S ? S->Trust : 0);
    T->SetNumberField(TEXT("suspicion"), S ? S->Suspicion : 0);
    T->SetNumberField(TEXT("claims_stored"), S ? S->Claims.Num() : 0);
    T->SetNumberField(TEXT("memory_lines"), S ? S->Memory.Num() : 0);
    T->SetBoolField(TEXT("talking"), Talking == To);
    T->SetBoolField(TEXT("ended"), Seen.Num() > 0 || Talking != To);
    T->SetStringField(TEXT("conveyed"), FString::Join(Conv, TEXT(",")));
    T->SetStringField(TEXT("requests"), FString::Join(Requests, TEXT(",")));
    const FSys Y = Sys();
    T->SetNumberField(TEXT("ue_ram_mb"), Y.UeRamMB);
    T->SetNumberField(TEXT("llama_ram_mb"), Y.LlamaRamMB);
    T->SetNumberField(TEXT("llama_vram_mb"), Y.LlamaVramMB);
    T->SetNumberField(TEXT("gpu_used_mb"), Y.GpuUsedMB);
    return T;
}

void AMeridianAIDirector::BuildSimulation()
{
    using namespace MeridianSim;
    TSharedPtr<FRun> R = MakeShared<FRun>();
    R->Char = TEXT("arthur");
    R->Profile = TEXT("professional");
    R->Out = TEXT("massive");
    FParse::Value(FCommandLine::Get(), TEXT("MeridianSimChar="), R->Char);
    FParse::Value(FCommandLine::Get(), TEXT("MeridianSimProfile="), R->Profile);
    FParse::Value(FCommandLine::Get(), TEXT("MeridianSimOut="), R->Out);
    FParse::Value(FCommandLine::Get(), TEXT("MeridianSimSessions="), R->Sessions);
    FParse::Value(FCommandLine::Get(), TEXT("MeridianSimTurns="), R->Turns);
    FParse::Value(FCommandLine::Get(), TEXT("MeridianSimFirstSession="), R->FirstSession);
    FParse::Value(FCommandLine::Get(), TEXT("MeridianSimFirstTurn="), R->FirstTurn);
    FParse::Value(FCommandLine::Get(), TEXT("MeridianSimEncounter="), R->Encounter);
    R->bContinue = FParse::Param(FCommandLine::Get(), TEXT("MeridianSimContinue"));
    R->bSave = FParse::Param(FCommandLine::Get(), TEXT("MeridianSimSave"));
    R->Other = R->Char == TEXT("arthur") ? TEXT("eleanor") : TEXT("arthur");
    R->Data = MeridianJson::Load(FPaths::ProjectContentDir() / TEXT("MeridianAI/Tests/Simulation.json"));
    FString AnchorFile;
    if (FParse::Value(FCommandLine::Get(), TEXT("MeridianSimAnchors="), AnchorFile))
        R->Anchors = MeridianJson::Load(FPaths::ProjectContentDir() / TEXT("MeridianAI/Tests") / AnchorFile + TEXT(".json"));
    if (!R->Data.IsValid() || !CharacterDefs.Contains(R->Char)) { Check(TEXT("simulation data loads"), false, R->Char); return; }
    const TSharedPtr<FJsonObject>* P = nullptr;
    const TSharedPtr<FJsonObject>* Ps = nullptr;
    if (R->Data->TryGetObjectField(TEXT("profiles"), Ps) && (*Ps)->TryGetObjectField(R->Profile, P)) R->Prof = *P;
    if (!R->Prof.IsValid()) { Check(TEXT("simulation profile exists"), false, R->Profile); return; }
    R->Dir = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("AISandbox/sim") / R->Out);
    IFileManager::Get().MakeDirectory(*R->Dir, true);
    R->Session = R->FirstSession;
    ScriptResult->SetStringField(TEXT("character"), R->Char);
    ScriptResult->SetStringField(TEXT("player_profile"), R->Profile);
    ScriptResult->SetNumberField(TEXT("seed"), BaseSeed);
    ScriptResult->SetStringField(TEXT("experiment"), GenExperiment);

    auto Idle = [this]() { for (const auto& KV : Pending) if (!KV.Value.bPrefetch) return false; return true; };
    auto SessionFile = [R](int32 S) { return R->Dir / FString::Printf(TEXT("%s_%s_%02d%s.json"), *R->Char, *R->Profile, S, R->FirstTurn > 0 ? *FString::Printf(TEXT("_from%03d"), R->FirstTurn) : TEXT("")); };
    auto Place = [this, R]()
    {
        TeleportPlayer(FVector2D(-60, 10), R->Char == TEXT("arthur") ? 90.f : 90.f, -5.f);
        const TSharedPtr<FJsonObject>* Pl = nullptr;
        if (R->Data->TryGetObjectField(TEXT("place"), Pl))
            for (const auto& KV : (*Pl)->Values)
            {
                const TArray<TSharedPtr<FJsonValue>>& A = KV.Value->AsArray();
                if (A.Num() >= 3)
                    if (AMeridianNPC* N = Npc(FString(KV.Key)))
                        if (auto* C = Cast<AMeridianNPCController>(N->GetController())) C->Place(FVector2D(A[0]->AsNumber(), A[1]->AsNumber()), A[2]->AsNumber());
            }
    };
    // The detective's next line: an anchor (fixed probe), a line from the reproducible battery, or generated.
    auto ChooseFixed = [R](FString& OutLine, FString& OutKind) -> bool
    {
        const int32 T = R->Turn;
        if (R->Anchors.IsValid())
        {
            const TSharedPtr<FJsonObject>* A = nullptr;
            if (R->Anchors->TryGetObjectField(TEXT("anchors"), A))
            {
                FString L;
                if ((*A)->TryGetStringField(FString::FromInt(T), L)) { OutLine = L; OutKind = TEXT("anchor"); return true; }
            }
            return false;
        }
        const int32 Every = static_cast<int32>(MeridianJson::Num(R->Data, TEXT("battery_every"), 5));
        if (Every <= 0 || T % Every != 0) return false;
        TArray<FString> B = MeridianJson::Strings(R->Prof, TEXT("battery"));
        if (!B.Num()) return false;
        const int32 PerSession = FMath::Max(1, R->Turns / Every);
        OutLine = B[(R->Session * PerSession + T / Every) % B.Num()];
        // Battery lines are written in the masculine; agree them with a female character.
        if (R->Char == TEXT("eleanor"))
        {
            const TSharedPtr<FJsonObject>* Fem = nullptr;
            if (R->Data->TryGetObjectField(TEXT("feminine"), Fem))
                for (const auto& KV : (*Fem)->Values) OutLine = OutLine.Replace(*FString(KV.Key), *KV.Value->AsString(), ESearchCase::CaseSensitive);
        }
        OutKind = TEXT("battery");
        return true;
    };

    STEP("wait model", { const ELLMState S = Client->GetState(); return S == ELLMState::Ready || S == ELLMState::Disabled || S == ELLMState::Error || Now() - StepStart > 180.0; });
    Steps.Add({ TEXT("simulate"), [this, R, Idle, SessionFile, Place, ChooseFixed](float) -> bool
    {
        StepStart = Now();  // this step runs for the whole campaign; progress is watched per phase below
        const double InPhase = Now() - R->PhaseStart;
        auto Go = [this, R](int32 Phase) { R->Phase = Phase; R->PhaseStart = Now(); };
        const FAICharacterDef& Def = CharacterDefs[R->Char];
        switch (R->Phase)
        {
        case 0: // session start
        {
            if (R->Session >= R->FirstSession + R->Sessions) return true;
            if (IFileManager::Get().FileExists(*SessionFile(R->Session))) { ++R->Session; return false; }
            if (!Idle()) return false;
            EndConversation();
            if (!(R->bContinue && R->Session == R->FirstSession)) ResetSlot();
            Place();
            R->Turn = R->FirstTurn;
            R->Transcript.Reset();
            R->Records.Reset();
            R->SessionStarted = FDateTime::Now().ToIso8601();
            R->Live0 = Stats.Live; R->Fallback0 = Stats.Fallback; R->Leaks0 = Stats.LeaksBlocked; R->Repeats0 = Stats.RepeatsDropped; R->Retries0 = Stats.RequiredRetries; R->RepeatRetries0 = Stats.RepeatRetries; R->RepeatAnswers0 = Stats.RepeatAnswers;
            UE_LOG(LogMeridianSim, Display, TEXT("session %s/%s #%d"), *R->Char, *R->Profile, R->Session);
            Go(1);
            return false;
        }
        case 1: // the detective's next line
        {
            if (InPhase < 0.4 || !Idle()) return false;
            if (R->Turn >= R->FirstTurn + R->Turns) { Go(5); return false; }
            if (R->Encounter > 0 && R->Turn > R->FirstTurn && (R->Turn % R->Encounter) == 0 && R->LineKind != TEXT("break"))
            {
                // A separate encounter: the conversation ends and a few hours pass (mood decay, refusal windows).
                EndConversation();
                ClockOffset += MeridianJson::Num(R->Data, TEXT("encounter_gap_s"), 7200.0);
                StepStart = Now();
                R->LineKind = TEXT("break");
                R->Transcript.Reset();
                Go(1);
                return false;
            }
            FString L, K;
            if (ChooseFixed(L, K))
            {
                R->Line = L; R->LineKind = K; R->InvestigatorMs = 0.0;
                Go(3);
                return false;
            }
            TMap<FString, FString> Vars;
            Vars.Add(TEXT("name"), Def.Name);
            Vars.Add(TEXT("role"), Def.Role);
            Vars.Add(TEXT("other"), CharacterDefs.Contains(R->Other) ? CharacterDefs[R->Other].Name : FString());
            Vars.Add(TEXT("brief"), MeridianJson::Str(R->Data, TEXT("detective_brief")));
            Vars.Add(TEXT("style"), MeridianJson::Str(R->Prof, TEXT("style")));
            FLLMRequest Q;
            Q.Priority = ELLMPriority::Urgent;
            Q.System = Fill(MeridianJson::Str(R->Data, TEXT("investigator_system")), Vars);
            FString U;
            const int32 Keep = static_cast<int32>(MeridianJson::Num(R->Data, TEXT("investigator_context_turns"), 10));
            for (int32 i = FMath::Max(0, R->Transcript.Num() - Keep); i < R->Transcript.Num(); ++i)
                U += FString::Printf(TEXT("Detective: %s\n%s: %s\n"), *R->Transcript[i].Key, *Def.Short, *R->Transcript[i].Value);
            Q.User = U.IsEmpty() ? MeridianJson::Str(R->Data, TEXT("investigator_first")) : TEXT("Conversazione finora:\n") + U + MeridianJson::Str(R->Data, TEXT("investigator_next"));
            Q.MaxTokens = 70;
            Q.Temperature = static_cast<float>(MeridianJson::Num(R->Prof, TEXT("temperature"), 0.9));
            Q.TopP = 0.95f;
            Q.TopK = 60;
            Q.PresencePenalty = 0.6f;
            Q.Seed = BaseSeed * 31 + 7 * (++R->Counter) + R->Session * 1009;
            R->SideId = Client->Submit(Q);
            SideAccum.Add(R->SideId, FString());
            R->AskTime = Now();
            Go(2);
            return false;
        }
        case 2: // waiting for the simulated detective
        {
            if (!SideDone.Contains(R->SideId))
            {
                if (InPhase > 90.0) { SideDone.Add(R->SideId); }
                return false;
            }
            FString L = MeridianSim::CleanLine(SideAccum.FindRef(R->SideId));
            SideAccum.Remove(R->SideId);
            SideDone.Remove(R->SideId);
            R->InvestigatorMs = (Now() - R->AskTime) * 1000.0;
            R->LineKind = TEXT("generated");
            if (L.Len() < 2)
            {
                TArray<FString> B = MeridianJson::Strings(R->Prof, TEXT("battery"));
                L = B.Num() ? B[R->Turn % B.Num()] : TEXT("Come state?");
                R->LineKind = TEXT("battery_fallback");
            }
            R->Line = L;
            Go(3);
            return false;
        }
        case 3: // ask
        {
            if (!Idle()) return false;
            if (Talking != R->Char) { EndConversation(); BeginConversation(R->Char); }
            R->Seq0 = static_cast<int32>(NextSeq);
            R->ReqId = Ask(R->Line);
            Go(4);
            return false;
        }
        case 4: // answer
        {
            if (InPhase < 0.3) return false;
            if (!Idle()) { if (InPhase < 120.0) return false; }
            // Give a character that accepted a physical request time to start moving.
            bool bReq = false;
            for (int32 k = Events.Num() - 1; k >= 0 && Events[k].Seq >= R->Seq0; --k) if (Events[k].Type == TEXT("request_done")) bReq = true;
            if (bReq && InPhase < 3.0) return false;
            TSharedRef<FJsonObject> T = TurnRecord(R->Char, R->Line, R->ReqId, R->Seq0);
            T->SetNumberField(TEXT("turn"), R->Turn);
            T->SetStringField(TEXT("line_kind"), R->LineKind);
            T->SetNumberField(TEXT("investigator_ms"), R->InvestigatorMs);
            T->SetNumberField(TEXT("encounter"), R->Encounter > 0 ? R->Turn / R->Encounter : 0);
            T->SetNumberField(TEXT("clock_offset_s"), ClockOffset);
            if (InPhase >= 120.0) T->SetStringField(TEXT("error"), TEXT("answer timeout"));
            R->Records.Add(MakeShared<FJsonValueObject>(T));
            R->Transcript.Add({ R->Line, T->GetStringField(TEXT("answer")).IsEmpty() ? FString(TEXT("(non risponde)")) : T->GetStringField(TEXT("answer")) });
            ++R->Turn;
            Go(1);
            return false;
        }
        case 5: // session end
        {
            if (!Idle()) return false;
            TSharedRef<FJsonObject> O = MakeShared<FJsonObject>();
            O->SetStringField(TEXT("character"), R->Char);
            O->SetStringField(TEXT("player_profile"), R->Profile);
            O->SetNumberField(TEXT("session"), R->Session);
            O->SetNumberField(TEXT("seed"), BaseSeed);
            O->SetStringField(TEXT("experiment"), GenExperiment);
            O->SetStringField(TEXT("model"), ModelLabel);
            O->SetStringField(TEXT("started"), R->SessionStarted);
            O->SetStringField(TEXT("finished"), FDateTime::Now().ToIso8601());
            O->SetStringField(TEXT("anchors"), R->Anchors.IsValid() ? FString(TEXT("yes")) : FString());
            O->SetArrayField(TEXT("turns"), R->Records);
            TSharedRef<FJsonObject> St = MakeShared<FJsonObject>();
            St->SetNumberField(TEXT("live"), Stats.Live - R->Live0);
            St->SetNumberField(TEXT("fallback"), Stats.Fallback - R->Fallback0);
            St->SetNumberField(TEXT("leaks_blocked"), Stats.LeaksBlocked - R->Leaks0);
            St->SetNumberField(TEXT("repeat_sentences_dropped"), Stats.RepeatsDropped - R->Repeats0);
            St->SetNumberField(TEXT("required_retries"), Stats.RequiredRetries - R->Retries0);
            St->SetNumberField(TEXT("repeat_retries"), Stats.RepeatRetries - R->RepeatRetries0);
            St->SetNumberField(TEXT("repeat_answers_replaced"), Stats.RepeatAnswers - R->RepeatAnswers0);
            O->SetObjectField(TEXT("stats"), St);
            if (const FAICharacterState* S = Characters.Find(R->Char))
            {
                TArray<TSharedPtr<FJsonValue>> Cl;
                for (const FAIClaim& X : S->Claims)
                {
                    TSharedRef<FJsonObject> C = MakeShared<FJsonObject>();
                    C->SetStringField(TEXT("text"), X.Text);
                    C->SetStringField(TEXT("question"), X.Question);
                    C->SetBoolField(TEXT("lie"), X.bLie);
                    C->SetBoolField(TEXT("case"), X.bCase);
                    C->SetNumberField(TEXT("seq"), X.Seq);
                    Cl.Add(MakeShared<FJsonValueObject>(C));
                }
                O->SetArrayField(TEXT("claims"), Cl);
                O->SetStringField(TEXT("conveyed"), FString::Join(S->Conveyed.Array(), TEXT(",")));
            }
            MeridianJson::Save(O, SessionFile(R->Session));
            if (R->bSave) { EndConversation(); SaveNow(); }
            TArray<TSharedPtr<FJsonValue>> Done;
            const TArray<TSharedPtr<FJsonValue>>* Prev = nullptr;
            if (ScriptResult->TryGetArrayField(TEXT("sessions"), Prev)) Done = *Prev;
            Done.Add(MakeShared<FJsonValueString>(FPaths::GetCleanFilename(SessionFile(R->Session))));
            ScriptResult->SetArrayField(TEXT("sessions"), Done);
            ++R->Session;
            Go(0);
            return false;
        }
        default: return true;
        }
    } });
    STEP("end", { EndConversation(); return true; });
}
