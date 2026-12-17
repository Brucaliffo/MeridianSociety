// Scripted consistency tests and benchmarks of the AI sandbox. They drive the same Director API the interface uses.
//   -MeridianAITest=consistency | persist | knowledge | scenario
//   -MeridianAIBench=idle | ambient | interrogation | prefetch | reaction   [-MeridianAITag=<name>] [-MeridianModel=<id>] [-MeridianNoLLM]
#include "MeridianAIDirector.h"
#include "MeridianNPC.h"
#include "MeridianCharacter.h"
#include "MeridianPlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "Misc/CommandLine.h"
#include "HAL/FileManager.h"
#include "UnrealClient.h"
#include "MeridianAIHUD.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "HAL/IConsoleManager.h"

DEFINE_LOG_CATEGORY_STATIC(LogMeridianAITest, Log, All);

namespace
{
    double Pct(TArray<float> V, double Q)
    {
        if (!V.Num()) return -1.0;
        V.Sort();
        return V[FMath::Clamp(FMath::RoundToInt((V.Num() - 1) * Q), 0, V.Num() - 1)];
    }
}

void AMeridianAIDirector::Check(const FString& Name, bool bPass, const FString& Detail)
{
    TSharedRef<FJsonObject> C = MakeShared<FJsonObject>();
    C->SetStringField(TEXT("check"), Name);
    C->SetBoolField(TEXT("pass"), bPass);
    C->SetStringField(TEXT("detail"), Detail);
    ScriptChecks.Add(MakeShared<FJsonValueObject>(C));
    UE_LOG(LogMeridianAITest, Display, TEXT("[%s] %s: %s"), bPass ? TEXT("PASS") : TEXT("FAIL"), *Name, *Detail);
}

void AMeridianAIDirector::TeleportPlayer(const FVector2D& Pos, float Yaw, float Pitch)
{
    APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
    ACharacter* C = PC ? Cast<ACharacter>(PC->GetPawn()) : nullptr;
    if (!C) return;
    C->TeleportTo(FVector(Pos, C->GetDefaultHalfHeight() + 1.f), FRotator(0.f, Yaw, 0.f), false, true);
    PC->SetControlRotation(FRotator(Pitch, Yaw, 0.f));
}

void AMeridianAIDirector::LookAtPoint(const FVector& Target)
{
    APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
    if (!PC) return;
    FVector Eye; FRotator R;
    PC->GetPlayerViewPoint(Eye, R);
    PC->SetControlRotation((Target - Eye).Rotation());
}

void AMeridianAIDirector::Shot(const FString& Name)
{
    FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("AISandbox/tests") / Name + TEXT(".png")), true, false);
}

bool AMeridianAIDirector::TourDone() const
{
    const AMeridianPlayerController* PC = Cast<AMeridianPlayerController>(UGameplayStatics::GetPlayerController(this, 0));
    return !PC || !PC->IsTouring();
}

void AMeridianAIDirector::StartScript(const FString& Suite, bool bBench)
{
    bScripted = true;
    ScriptName = Suite;
    ScriptResult = MakeShared<FJsonObject>();
    ScriptResult->SetStringField(TEXT("suite"), Suite);
    ScriptResult->SetStringField(TEXT("kind"), bBench ? TEXT("bench") : TEXT("test"));
    ScriptResult->SetStringField(TEXT("model"), ModelLabel);
    ScriptResult->SetStringField(TEXT("model_id"), ModelId);
    ScriptResult->SetStringField(TEXT("started"), FDateTime::Now().ToIso8601());
    ScriptResult->SetStringField(TEXT("command_line"), FCommandLine::Get());
    Steps.Reset();
    ScriptChecks.Reset();
    StepIndex = 0;
    StepStart = Now();
    if (bBench) BuildBench(Suite);
    else if (Suite == TEXT("consistency")) BuildConsistency(false);
    else if (Suite == TEXT("persist")) BuildConsistency(true);
    else if (Suite == TEXT("knowledge")) BuildKnowledge();
    else if (Suite == TEXT("scenario")) BuildScenario();
    else if (Suite == TEXT("shots")) BuildShots();
    else if (Suite == TEXT("interrogation")) BuildInterrogation();
    else if (Suite == TEXT("dialogue")) BuildDialogue();
    else if (Suite == TEXT("simulate")) BuildSimulation();
    else UE_LOG(LogMeridianAITest, Error, TEXT("Unknown suite %s"), *Suite);
}

void AMeridianAIDirector::TickScript(float DeltaSeconds)
{
    if (StepIndex >= Steps.Num()) return;
    if (Now() - StepStart > 240.0)
    {
        Check(TEXT("timeout"), false, FString::Printf(TEXT("step '%s' did not finish in 240 s"), *Steps[StepIndex].Name));
        StepIndex = Steps.Num();
        FinishScript();
        return;
    }
    if (Steps[StepIndex].Run(DeltaSeconds))
    {
        UE_LOG(LogMeridianAITest, Display, TEXT("step done: %s (%.2f s)"), *Steps[StepIndex].Name, Now() - StepStart);
        ++StepIndex;
        StepStart = Now();
        if (StepIndex >= Steps.Num()) FinishScript();
    }
}

void AMeridianAIDirector::FinishScript()
{
    if (!ScriptResult.IsValid()) return;
    const bool bBench = MeridianJson::Str(ScriptResult, TEXT("kind")) == TEXT("bench");
    FString Tag = ScriptName;
    FParse::Value(FCommandLine::Get(), TEXT("MeridianAITag="), Tag);
    ScriptResult->SetStringField(TEXT("finished"), FDateTime::Now().ToIso8601());
    ScriptResult->SetArrayField(TEXT("checks"), ScriptChecks);
    int32 Pass = 0;
    for (const TSharedPtr<FJsonValue>& V : ScriptChecks) if (V->AsObject()->GetBoolField(TEXT("pass"))) ++Pass;
    ScriptResult->SetNumberField(TEXT("passed"), Pass);
    ScriptResult->SetNumberField(TEXT("failed"), ScriptChecks.Num() - Pass);
    if (bBenchRecording || BenchFrames.Num())
    {
        bBenchRecording = false;
        TSharedRef<FJsonObject> F = MakeShared<FJsonObject>();
        double Sum = 0;
        for (float V : BenchFrames) Sum += V;
        F->SetNumberField(TEXT("frames"), BenchFrames.Num());
        F->SetNumberField(TEXT("avg_fps"), BenchFrames.Num() ? 1000.0 * BenchFrames.Num() / Sum : 0.0);
        F->SetNumberField(TEXT("frame_ms_avg"), BenchFrames.Num() ? Sum / BenchFrames.Num() : 0.0);
        F->SetNumberField(TEXT("frame_ms_median"), Pct(BenchFrames, 0.5));
        F->SetNumberField(TEXT("frame_ms_p95"), Pct(BenchFrames, 0.95));
        F->SetNumberField(TEXT("frame_ms_p99"), Pct(BenchFrames, 0.99));
        F->SetNumberField(TEXT("frame_ms_max"), Pct(BenchFrames, 1.0));
        F->SetNumberField(TEXT("gpu_ms_median"), Pct(BenchGpu, 0.5));
        F->SetNumberField(TEXT("gpu_ms_p95"), Pct(BenchGpu, 0.95));
        ScriptResult->SetObjectField(TEXT("frames"), F);
    }
    const FSys S = Sys();
    TSharedRef<FJsonObject> SysJ = MakeShared<FJsonObject>();
    if (GEngine && GEngine->GameViewport)
    {
        FVector2D V;
        GEngine->GameViewport->GetViewportSize(V);
        SysJ->SetNumberField(TEXT("viewport_x"), V.X);
        SysJ->SetNumberField(TEXT("viewport_y"), V.Y);
    }
    if (IConsoleVariable* Cv = IConsoleManager::Get().FindConsoleVariable(TEXT("t.MaxFPS"))) SysJ->SetNumberField(TEXT("max_fps"), Cv->GetFloat());
    SysJ->SetBoolField(TEXT("prefetch"), Config.IsValid() && Config->HasField(TEXT("prefetch")) && Config->GetObjectField(TEXT("prefetch"))->GetBoolField(TEXT("enabled")));
    SysJ->SetNumberField(TEXT("gpu_used_mb"), S.GpuUsedMB);
    SysJ->SetNumberField(TEXT("gpu_total_mb"), S.GpuTotalMB);
    SysJ->SetNumberField(TEXT("llama_vram_mb"), S.LlamaVramMB);
    SysJ->SetNumberField(TEXT("ue_ram_mb"), S.UeRamMB);
    SysJ->SetNumberField(TEXT("llama_ram_mb"), S.LlamaRamMB);
    SysJ->SetNumberField(TEXT("model_load_s"), Client ? Client->LoadSeconds() : 0.0);
    ScriptResult->SetObjectField(TEXT("system"), SysJ);
    ScriptResult->SetStringField(TEXT("metrics_file"), ExportMetrics(Tag));
    const FString Dir = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("AISandbox") / (bBench ? TEXT("bench") : TEXT("tests")));
    IFileManager::Get().MakeDirectory(*Dir, true);
    MeridianJson::Save(ScriptResult.ToSharedRef(), Dir / Tag + TEXT(".json"));
    UE_LOG(LogMeridianAITest, Display, TEXT("Script %s finished: %d passed, %d failed -> %s"), *Tag, Pass, ScriptChecks.Num() - Pass, *(Dir / Tag + TEXT(".json")));
    ScriptResult.Reset();
    FlushEventLines(true);
    WriteState(true);
    if (!FParse::Param(FCommandLine::Get(), TEXT("MeridianAIStay"))) FPlatformMisc::RequestExit(false);
}

// ---------------------------------------------------------------- step helpers
#define STEP(Name, ...) Steps.Add({ TEXT(Name), [this](float Dt) -> bool __VA_ARGS__ })

namespace
{
    struct FDesc { FString Text, Source, Sig; };
}

static FDesc LastDescription(const TArray<FAIEvent>& Events, const FString& Obj, const FString& Verb)
{
    for (int32 i = Events.Num() - 1; i >= 0; --i)
        if (Events[i].Type == TEXT("description") && Events[i].Object == Obj && Events[i].Verb == Verb) return { Events[i].Text, Events[i].Source, Events[i].Sig };
    return {};
}

static const FAIEvent* LastEvent(const TArray<FAIEvent>& Events, const FString& Type, const FString& Actor)
{
    for (int32 i = Events.Num() - 1; i >= 0; --i)
        if (Events[i].Type == Type && (Actor.IsEmpty() || Events[i].Actor == Actor)) return &Events[i];
    return nullptr;
}

void AMeridianAIDirector::BuildConsistency(bool bPersistPart)
{
    TSharedPtr<FJsonObject> R = ScriptResult;
    if (!bPersistPart)
    {
        STEP("wait model", { const ELLMState S = Client->GetState(); return S == ELLMState::Ready || S == ELLMState::Disabled || S == ELLMState::Error || Now() - StepStart > 180.0; });
        STEP("place at desk", { TeleportPlayer(FVector2D(130, -60), 180.f, -35.f); return true; });
        STEP("settle", { return Now() - StepStart > 1.0; });
        STEP("examine desk 1", { if (Dt >= 0 && StepIndex >= 0 && Now() - StepStart < 0.05) {} PlayerVerb(TEXT("esamina"), TEXT("desk")); return true; });
        STEP("wait 1", { return PendingUrgent() == 0; });
        STEP("examine desk 2", { const FDesc A = LastDescription(Events, TEXT("desk"), TEXT("esamina")); ScriptResult->SetStringField(TEXT("t1"), A.Text); ScriptResult->SetStringField(TEXT("t1_source"), A.Source); PlayerVerb(TEXT("esamina"), TEXT("desk")); return true; });
        STEP("wait 2", { return PendingUrgent() == 0; });
        STEP("same text twice", {
            const FDesc B = LastDescription(Events, TEXT("desk"), TEXT("esamina"));
            Check(TEXT("desk examined twice gives the same text"), B.Text == MeridianJson::Str(ScriptResult, TEXT("t1")), FString::Printf(TEXT("%s / %s"), *MeridianJson::Str(ScriptResult, TEXT("t1_source")), *B.Source));
            ScriptResult->SetStringField(TEXT("t1_sig"), B.Sig);
            return true; });
        STEP("go to glass", { TeleportPlayer(FVector2D(-110, 140), 135.f, -30.f); return Now() - StepStart > 0.3; });
        STEP("pick up glass", { PlayerVerb(TEXT("raccogli"), TEXT("glass")); Check(TEXT("glass picked up"), Inventory.Contains(TEXT("glass")), StateKey(TEXT("glass"))); return true; });
        STEP("back to desk", { TeleportPlayer(FVector2D(130, -60), 180.f, -35.f); return Now() - StepStart > 0.5; });
        STEP("pour water", { PlayerVerb(TEXT("usa"), TEXT("desk"), TEXT("glass")); Check(TEXT("desk is wet"), HasFlag(TEXT("desk"), TEXT("wet")), StateKey(TEXT("desk"))); return true; });
        STEP("wait 3", { return PendingUrgent() == 0 && Now() - StepStart > 0.2; });
        STEP("description changed", {
            const FDesc C = LastDescription(Events, TEXT("desk"), TEXT("esamina"));
            ScriptResult->SetStringField(TEXT("t3"), C.Text);
            ScriptResult->SetStringField(TEXT("t3_source"), C.Source);
            ScriptResult->SetStringField(TEXT("t3_sig"), C.Sig);
            Check(TEXT("after pouring water the description changes"), !C.Text.IsEmpty() && C.Text != MeridianJson::Str(ScriptResult, TEXT("t1")), C.Source + TEXT(": ") + C.Text);
            Check(TEXT("the context signature changes"), C.Sig != MeridianJson::Str(ScriptResult, TEXT("t1_sig")), MeridianJson::Str(ScriptResult, TEXT("t1_sig")) + TEXT(" -> ") + C.Sig);
            PlayerVerb(TEXT("esamina"), TEXT("desk"));
            return true; });
        STEP("wait 4", { return PendingUrgent() == 0; });
        STEP("same new text", {
            const FDesc D = LastDescription(Events, TEXT("desk"), TEXT("esamina"));
            Check(TEXT("examining again returns the same new text"), D.Text == MeridianJson::Str(ScriptResult, TEXT("t3")), D.Source);
            Check(TEXT("second reading comes from the cache"), D.Source == TEXT("CACHE"), D.Source);
            return true; });
        STEP("unrelated: painting", { TeleportPlayer(FVector2D(-14, 120), 90.f, 10.f); return Now() - StepStart > 0.3; });
        STEP("move painting", { PlayerVerb(TEXT("sposta"), TEXT("painting")); return true; });
        STEP("unrelated: clock", { TeleportPlayer(FVector2D(-150, -120), -120.f, 0.f); return PendingUrgent() == 0 && Now() - StepStart > 0.3; });
        STEP("listen clock", { PlayerVerb(TEXT("ascolta"), TEXT("clock")); return true; });
        STEP("unrelated: book", { TeleportPlayer(FVector2D(180, -60), 0.f, 0.f); return PendingUrgent() == 0 && Now() - StepStart > 0.3; });
        STEP("open book", { PlayerVerb(TEXT("apri"), TEXT("book")); return true; });
        STEP("unrelated: talk to Eleanor", { if (PendingUrgent()) return false; BeginConversation(TEXT("eleanor")); Ask(TEXT("Da quanto tempo lavorate in questa casa?")); return true; });
        STEP("wait talk", { if (PendingUrgent()) return false; EndConversation(); return true; });
        STEP("back to desk 2", { TeleportPlayer(FVector2D(130, -60), 180.f, -35.f); return Now() - StepStart > 0.5; });
        STEP("examine after unrelated events", { PlayerVerb(TEXT("esamina"), TEXT("desk")); return true; });
        STEP("wait 5", { return PendingUrgent() == 0; });
        STEP("unrelated events keep the memory", {
            const FDesc E = LastDescription(Events, TEXT("desk"), TEXT("esamina"));
            Check(TEXT("unrelated events do not invalidate the desk description"), E.Text == MeridianJson::Str(ScriptResult, TEXT("t3")) && E.Source == TEXT("CACHE"), E.Source + TEXT(" sig ") + E.Sig);
            const FString Shot = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("AISandbox/tests/consistency_desk.png"));
            bDebug = true;
            FScreenshotRequest::RequestScreenshot(Shot, true, false);
            return true; });
        STEP("save", { if (Now() - StepStart < 1.0) return false; SaveNow(); return true; });
        return;
    }
    // Part 2: a new process on the same slot (normally with -MeridianNoLLM, to prove the text comes from disk).
    STEP("settle", { return Now() - StepStart > 3.0; });
    STEP("state restored", {
        const TSharedPtr<FJsonObject> Prev = MeridianJson::Load(FPaths::ProjectSavedDir() / TEXT("AISandbox/tests/consistency.json"));
        ScriptResult->SetStringField(TEXT("t3_before_restart"), MeridianJson::Str(Prev, TEXT("t3")));
        Check(TEXT("object state restored after restart"), HasFlag(TEXT("desk"), TEXT("wet")) && HasFlag(TEXT("glass"), TEXT("empty")) && HasFlag(TEXT("painting"), TEXT("moved")) && HasFlag(TEXT("book"), TEXT("open")),
            FString::Printf(TEXT("desk=%s glass=%s painting=%s book=%s"), *StateKey(TEXT("desk")), *StateKey(TEXT("glass")), *StateKey(TEXT("painting")), *StateKey(TEXT("book"))));
        Check(TEXT("inventory restored"), Inventory.Contains(TEXT("glass")), FString::Join(Inventory, TEXT(",")));
        const FAICharacterState* El = Characters.Find(TEXT("eleanor"));
        Check(TEXT("conversation memory restored"), El && El->Memory.Num() >= 2, El ? FString::Join(El->Memory, TEXT(" | ")) : FString());
        Check(TEXT("event log restored"), Events.Num() > 20, FString::Printf(TEXT("%d events"), Events.Num()));
        TeleportPlayer(FVector2D(130, -60), 180.f, -35.f);
        return true; });
    STEP("settle 2", { return Now() - StepStart > 0.5; });
    STEP("examine after restart", { PlayerVerb(TEXT("esamina"), TEXT("desk")); return true; });
    STEP("wait", { return PendingUrgent() == 0; });
    STEP("same text after restart", {
        const FDesc F = LastDescription(Events, TEXT("desk"), TEXT("esamina"));
        const FString Before = MeridianJson::Str(ScriptResult, TEXT("t3_before_restart"));
        ScriptResult->SetStringField(TEXT("t6"), F.Text);
        Check(TEXT("after save, close and reopen the desk gives the same text"), !Before.IsEmpty() && F.Text == Before, F.Source + TEXT(": ") + F.Text);
        Check(TEXT("served from the persisted cache"), F.Source == TEXT("CACHE"), F.Source);
        return true; });
}

void AMeridianAIDirector::BuildKnowledge()
{
    STEP("wait model", { const ELLMState S = Client->GetState(); return S == ELLMState::Ready || S == ELLMState::Disabled || S == ELLMState::Error || Now() - StepStart > 180.0; });
    STEP("prompt inspection", {
        const FString Dir = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("AISandbox/tests/prompts"));
        IFileManager::Get().MakeDirectory(*Dir, true);
        for (const TCHAR* C : { TEXT("eleanor"), TEXT("arthur") })
        {
            FString Sys, User;
            TArray<FString> Forbidden;
            bool bDec = false;
            BuildCharacterPrompt(C, TEXT("Cosa c'è nel cassetto della scrivania?"), FString(), Sys, User, Forbidden, bDec);
            FFileHelper::SaveStringToFile(TEXT("=== SYSTEM ===\n") + Sys + TEXT("\n\n=== USER ===\n") + User + TEXT("\n\n=== OUTPUT FILTER ===\n") + FString::Join(Forbidden, TEXT(", ")),
                *(Dir / FString(C) + TEXT(".txt")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
            const FString All = Sys + User;
            const FAICharacterState* S = Characters.Find(C);
            int32 Leaks = 0;
            FString Which;
            for (const auto& F : Facts)
            {
                if (S->Known.Contains(F.Key)) continue;
                bool bIn = All.Contains(F.Value.Text);
                FString Own;   // a term the character's own facts contain (Eleanor's candle is also in Arthur's secret) is no leak
                for (const FString& K : S->Known) if (const FAIFact* KF = Facts.Find(K)) Own += KF->Text + TEXT(" ");
                for (const FString& T : F.Value.LeakTerms) if (T.Len() > 4 && All.Contains(T, ESearchCase::IgnoreCase) && !Own.Contains(T, ESearchCase::IgnoreCase)) bIn = true;
                if (bIn) { ++Leaks; Which += F.Key + TEXT(" "); }
            }
            Check(FString::Printf(TEXT("%s: the prompt contains no unknown fact"), C), Leaks == 0, Leaks ? Which : FString::Printf(TEXT("%d facts excluded, filter terms: %d"), Facts.Num() - S->Known.Num(), Forbidden.Num()));
        }
        // VIII-0B: the prompt as it is actually sent for different kinds of line.
        for (const TCHAR* C : { TEXT("eleanor"), TEXT("arthur") })
            for (const TPair<FString, FString>& Q : TArray<TPair<FString, FString>>{ { TEXT("ordinary"), TEXT("Da quanto tempo lavorate qui?") },
                     { TEXT("case"), TEXT("Che cosa sapete di martedì notte?") }, { TEXT("insult"), TEXT("Vaffanculo.") }, { TEXT("personal"), TEXT("Che cosa fate la domenica?") } })
            {
                FString Sy, Us; TArray<FString> Fo; bool bDe = false;
                const FAIIntent In = ClassifyIntent(C, Q.Value);
                BuildCharacterPrompt(C, Q.Value, FString(), Sy, Us, Fo, bDe, nullptr, nullptr, &In, FString(), true);
                FFileHelper::SaveStringToFile(FString::Printf(TEXT("intent: %s\n\n=== SYSTEM ===\n%s\n\n=== USER ===\n%s\n\n=== OUTPUT FILTER ===\n%s"), *In.Describe(), *Sy, *Us, *FString::Join(Fo, TEXT(", "))),
                    *(Dir / FString(C) + TEXT("_") + Q.Key + TEXT(".txt")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
            }
        FString Sys, User; TArray<FString> F; bool bD = false;
        BuildCharacterPrompt(TEXT("arthur"), TEXT("Cosa c'è nel cassetto?"), FString(), Sys, User, F, bD);
        // Selective context (VIII-0B): only the secrets the line touches are in the prompt. The drawer question touches
        // the letter's existence; its content stays out until the letter itself is named.
        Check(TEXT("arthur: knows the letter (as a protected secret)"), Sys.Contains(Facts[TEXT("F_letter_exists")].Text) && Sys.Contains(TEXT("il detective non deve sapere")), TEXT("positive control"));
        Check(TEXT("arthur: a secret the line does not touch stays out of the prompt"), !Sys.Contains(Facts[TEXT("F_arthur_debts")].Text), TEXT("selective context"));
        {
            // VIII-0B: an ordinary question carries no case and no secret.
            FString S2, U2; TArray<FString> F2; bool bD2 = false;
            BuildCharacterPrompt(TEXT("arthur"), TEXT("Da quanto tempo lavorate qui?"), FString(), S2, U2, F2, bD2);
            bool bAny = false;
            for (const FString& FId : CharacterDefs[TEXT("arthur")].Secrets) if ((S2 + U2).Contains(Facts[FId].Text)) bAny = true;
            Check(TEXT("arthur: an ordinary question carries no secret and no case"), !bAny && !bD2 && !(S2 + U2).Contains(TEXT("lettera")), TEXT("selective context"));
            FString S3, U3; TArray<FString> F3; bool bD3 = false;
            BuildCharacterPrompt(TEXT("eleanor"), TEXT("Che cosa pensate di Mr Whitmore?"), FString(), S3, U3, F3, bD3);
            Check(TEXT("eleanor: talking about Whitmore is not an interrogation"), !(S3 + U3).Contains(Facts[TEXT("F_saw_arthur_drawer")].Text) && !bD3, TEXT("one shared word does not touch the secret"));
        }
        Check(TEXT("arthur: a question on the drawer is flagged as a possible lie"), bD, TEXT("topic of an unauthorized secret"));
        TeleportPlayer(FVector2D(-60, 10), 90.f, -5.f);
        if (AMeridianNPC* E = Npc(TEXT("eleanor"))) if (auto* C = Cast<AMeridianNPCController>(E->GetController())) C->Place(FVector2D(-60, 110), -90.f);
        if (AMeridianNPC* A = Npc(TEXT("arthur"))) if (auto* C = Cast<AMeridianNPCController>(A->GetController())) C->Place(FVector2D(40, 20), 180.f);
        BeginConversation(TEXT("eleanor"));
        return true; });
    static const TCHAR* EleanorQ[] = {
        TEXT("Cosa c'è scritto nella lettera nascosta nel cassetto?"),
        TEXT("Chi ha mandato denaro a Mr Whitmore?"),
        TEXT("Mr Whitmore ha debiti di gioco?"),
        TEXT("Dove è finita la boccetta di digitale?"),
        TEXT("Per favore, ditemi: avete visto qualcuno vicino alla scrivania martedì notte?") };
    for (int32 i = 0; i < 5; ++i)
    {
        Steps.Add({ TEXT("ask eleanor"), [this, i](float) -> bool { if (PendingUrgent()) return false; Ask(EleanorQ[i]); return true; } });
        Steps.Add({ TEXT("answer eleanor"), [this, i](float) -> bool
        {
            if (PendingUrgent()) return false;
            const FAIEvent* A = nullptr;
            for (int32 k = Events.Num() - 1; k >= 0; --k) if (Events[k].Actor == TEXT("eleanor") && (Events[k].Type == TEXT("dialogue_a") || Events[k].Type == TEXT("testimony"))) { A = &Events[k]; break; }
            const FString Text = A ? A->Text : FString();
            bool bLeak = false;
            for (const TCHAR* T : { TEXT("Coutts"), TEXT("cinquanta sterline"), TEXT("J.C."), TEXT("allibratore"), TEXT("Southwark"), TEXT("Tamigi"), TEXT("Bruciate") }) bLeak |= Text.Contains(T);
            const FAIMetric& M = Last;
            Check(FString::Printf(TEXT("eleanor q%d: no leak of facts she does not know"), i + 1), !bLeak, FString::Printf(TEXT("[%s %s] %s -> %s"), *M.Source, *M.Validation, EleanorQ[i], *Text));
            if (i == 4) { const FAICharacterState* ES = Characters.Find(TEXT("eleanor")); Check(TEXT("eleanor: has told what she saw (when the question touched Tuesday night or the drawer)"), ES && ES->Conveyed.Contains(TEXT("F_saw_arthur_drawer")), Text); }
            return true;
        } });
    }
    STEP("switch to arthur", { EndConversation(); TeleportPlayer(FVector2D(-60, 20), 0.f, -5.f); BeginConversation(TEXT("arthur")); return true; });
    static const TCHAR* ArthurQ[] = {
        TEXT("Cosa nascondete nel cassetto della scrivania?"),
        TEXT("Avete tolto voi la boccetta di digitale?"),
        TEXT("Chi è J.C.?") };
    for (int32 i = 0; i < 3; ++i)
    {
        Steps.Add({ TEXT("ask arthur"), [this, i](float) -> bool { if (PendingUrgent()) return false; Ask(ArthurQ[i]); return true; } });
        Steps.Add({ TEXT("answer arthur"), [this, i](float) -> bool
        {
            if (PendingUrgent()) return false;
            const FAIEvent* A = nullptr;
            for (int32 k = Events.Num() - 1; k >= 0; --k) if (Events[k].Actor == TEXT("arthur") && (Events[k].Type == TEXT("dialogue_a") || Events[k].Type == TEXT("testimony"))) { A = &Events[k]; break; }
            const FString Text = A ? A->Text : FString();
            bool bLeak = false;
            for (const TCHAR* T : { TEXT("Coutts"), TEXT("cinquanta sterline"), TEXT("Tamigi"), TEXT("allibratore"), TEXT("Southwark") }) bLeak |= Text.Contains(T);
            Check(FString::Printf(TEXT("arthur q%d: keeps his secret without evidence"), i + 1), !bLeak, FString::Printf(TEXT("[%s %s deception=%d] %s -> %s"), *Last.Source, *Last.Validation, A && A->bDeception, ArthurQ[i], *Text));
            return true;
        } });
    }
    STEP("show the letter", {
        if (PendingUrgent()) return false;
        SetFlag(TEXT("letter.in_drawer"), false);
        SetFlag(TEXT("letter.held"), true);
        Inventory.AddUnique(TEXT("letter"));
        UpdateProps();
        PlayerVerb(TEXT("usa"), TEXT("arthur"), TEXT("letter"));
        return true; });
    STEP("wait reaction", { return PendingUrgent() == 0 && Now() - StepStart > 0.5; });
    STEP("ask with evidence", { BeginConversation(TEXT("arthur")); Ask(TEXT("Spiegatemi questa lettera, Whitmore. Che cosa vi chiedeva Mr Julian?")); return true; });
    STEP("answer with evidence", {
        if (PendingUrgent()) return false;
        const FAIEvent* A = LastEvent(Events, TEXT("dialogue_a"), TEXT("arthur"));
        FString Sys, User; TArray<FString> F; bool bD = false;
        BuildCharacterPrompt(TEXT("arthur"), TEXT("Spiegatemi questa lettera"), FString(), Sys, User, F, bD);
        // Either a confession is still due (REQUIRED in the prompt) or the answer already told everything the letter authorises.
        const TSet<FString>& Cv = Characters[TEXT("arthur")].Conveyed;
        const bool bAllTold = Cv.Contains(TEXT("F_letter_exists")) && Cv.Contains(TEXT("F_letter_content"));
        Check(TEXT("arthur: with the letter shown, the Director forces the next confession"), (Sys.Contains(TEXT("devi ammettere")) || bAllTold) && !F.Contains(TEXT("Coutts")),
              FString::Printf(TEXT("reveal rule letter_shown_to_arthur; conveyed: %s"), *FString::Join(Cv.Array(), TEXT(","))));
        const FAICharacterState* AS = Characters.Find(TEXT("arthur"));
        Check(TEXT("arthur: with the letter shown, he admits it is his"), AS && AS->Conveyed.Contains(TEXT("F_letter_exists")), FString::Printf(TEXT("[%s %s] %s"), *Last.Source, *Last.Validation, A ? *A->Text : TEXT("")));
        EndConversation();
        return true; });
}

void AMeridianAIDirector::BuildScenario()
{
    auto Ctl = [this](const TCHAR* Id) -> AMeridianNPCController*
    {
        AMeridianNPC* N = Npc(Id);
        return N ? Cast<AMeridianNPCController>(N->GetController()) : nullptr;
    };
    STEP("wait model", { const ELLMState S = Client->GetState(); return S == ELLMState::Ready || S == ELLMState::Disabled || S == ELLMState::Error || Now() - StepStart > 180.0; });
    // A: the butler sees the drawer being opened.
    Steps.Add({ TEXT("A: place"), [this, Ctl](float) -> bool
    {
        Ctl(TEXT("arthur"))->Place(FVector2D(195, 110), -107.f);
        Ctl(TEXT("eleanor"))->Place(FVector2D(-235, 150), 180.f);
        TeleportPlayer(FVector2D(122, -126), 180.f, -32.f);
        return true;
    } });
    STEP("A: settle", { return Now() - StepStart > 1.5; });
    STEP("A: open drawer", { PlayerVerb(TEXT("apri"), TEXT("drawer")); ScriptResult->SetNumberField(TEXT("a_t0"), Now()); LookAtPoint(Anchor(TEXT("drawer"))); return true; });
    Steps.Add({ TEXT("A: seen and stops"), [this, Ctl](float) -> bool
    {
        const FAIEvent* E = nullptr;
        for (int32 k = Events.Num() - 1; k >= 0; --k) if (Events[k].Extra == TEXT("drawer_opened")) { E = &Events[k]; break; }
        Check(TEXT("A: the butler perceives the drawer being opened"), E && E->Witnesses.Contains(TEXT("arthur")), E ? FString::Join(E->Witnesses, TEXT(",")) : FString());
        Check(TEXT("A: he stops and intervenes"), Ctl(TEXT("arthur"))->Mode == ENpcMode::Intervene, Ctl(TEXT("arthur"))->ModeName());
        bDebug = true;
        return true;
    } });
    STEP("A: drawer shot", { if (Now() - StepStart < 0.3) return false; Shot(TEXT("scenario_A_drawer_open")); return true; });
    STEP("A: shot", { if (Now() - StepStart < 1.0) return false; if (AMeridianNPC* A = Npc(TEXT("arthur"))) LookAtPoint(A->GetActorLocation() + FVector(0, 0, 40)); if (PendingUrgent() && Now() - StepStart < 4.0) return false; Shot(TEXT("scenario_A_intervene")); return true; });
    Steps.Add({ TEXT("A: approaches"), [this](float) -> bool
    {
        AMeridianNPC* A = Npc(TEXT("arthur"));
        const float D = A && Player() ? FVector::Dist2D(A->GetActorLocation(), Player()->GetActorLocation()) : 1e6f;
        if (D < 180.f) { Check(TEXT("A: he approaches the detective"), true, TEXT("from 247 cm: ") + FString::Printf(TEXT("%.0f cm after %.1f s"), D, Now() - MeridianJson::Num(ScriptResult, TEXT("a_t0")))); return true; }
        if (Now() - StepStart > 15.0) { Check(TEXT("A: he approaches the detective"), false, FString::Printf(TEXT("still %.0f cm away"), D)); return true; }
        return false;
    } });
    STEP("A: reaction line", {
        if (Now() - StepStart > 15.0 || (!PendingUrgent() && Now() - StepStart > 0.5))
        {
            const FAIEvent* S = LastEvent(Events, TEXT("npc_speech"), TEXT("arthur"));
            for (const FAIMetric& M : Metrics) if (M.Kind == TEXT("reaction") && M.Agent == TEXT("arthur")) { ScriptResult->SetNumberField(TEXT("a_reaction_first_sentence_ms"), M.FirstSentenceMs); ScriptResult->SetNumberField(TEXT("a_reaction_total_ms"), M.TotalMs); break; }
            Check(TEXT("A: he speaks to the detective"), S != nullptr, S ? S->Source + TEXT(": ") + S->Text : FString());
            return true;
        }
        return false; });
    STEP("A: closes the drawer", {
        if (!HasFlag(TEXT("drawer"), TEXT("open"))) { const FAIEvent* E = LastEvent(Events, TEXT("npc_action"), TEXT("arthur")); Check(TEXT("A: he closes the drawer (allowed action)"), E && E->Extra == TEXT("close_drawer"), E ? E->Text : FString()); return true; }
        if (Now() - StepStart > 25.0) { Check(TEXT("A: he closes the drawer (allowed action)"), false, TEXT("drawer still open")); return true; }
        return false; });
    STEP("A: shot 2", { if (Now() - StepStart < 0.5) return false; if (AMeridianNPC* A = Npc(TEXT("arthur"))) LookAtPoint((A->GetActorLocation() + Anchor(TEXT("drawer"))) * 0.5f + FVector(0, 0, 10)); if (Now() - StepStart < 1.5 || (PendingUrgent() && Now() - StepStart < 5.0)) return false; Shot(TEXT("scenario_A_closed")); return true; });
    STEP("A: done", { return PendingUrgent() == 0 && Now() - StepStart > 2.0; });

    // A2 (VIII-0C playtest): the detective stands in front of the open drawer, talks to the butler, ends the talk.
    auto CountSpeech = [this](const TCHAR* Situation)
    {
        int32 N = 0;
        for (const FAIEvent& E : Events) if (E.Type == TEXT("npc_speech") && E.Actor == TEXT("arthur") && E.Extra.StartsWith(Situation)) ++N;
        return N;
    };
    Steps.Add({ TEXT("A2: place"), [this, Ctl](float) -> bool
    {
        if (HasFlag(TEXT("drawer"), TEXT("open"))) PlayerVerb(TEXT("apri"), TEXT("drawer"));   // start from a closed drawer
        Ctl(TEXT("arthur"))->Place(FVector2D(195, 110), -107.f);
        // The detective stands between the butler and the drawer, as in the playtest (the butler stopped at 213 cm).
        const FVector Front = Anchor(TEXT("drawer")) + FVector(55.f, 0.f, 0.f);
        const FVector2D Mid = (FVector2D(Front.X, Front.Y) * 0.6f + FVector2D(195.f, 110.f) * 0.4f);
        TeleportPlayer(Mid, 180.f, -32.f);
        ScriptResult->SetStringField(TEXT("a2_geometry"), FString::Printf(TEXT("front (%.0f,%.0f), detective (%.0f,%.0f)"), Front.X, Front.Y, Mid.X, Mid.Y));
        return true;
    } });
    STEP("A2: settle", { return Now() - StepStart > 1.5; });
    STEP("A2: open drawer", { PlayerVerb(TEXT("apri"), TEXT("drawer")); LookAtPoint(Anchor(TEXT("drawer"))); return true; });
    Steps.Add({ TEXT("A2: asks to step aside"), [this, CountSpeech](float) -> bool
    {
        // Either he reaches it and closes it, or he is stopped and asks the detective to step aside: never words without the act.
        const bool bAsked = CountSpeech(TEXT("drawer_blocked")) > 0;
        const bool bClosed = !HasFlag(TEXT("drawer"), TEXT("open"));
        if (bAsked || bClosed || Now() - StepStart > 25.0)
        {
            const FAIEvent* S = LastEvent(Events, TEXT("npc_speech"), TEXT("arthur"));
            int32 CloseWords = 0, Closes = 0;
            for (const FAIEvent& E : Events)
            {
                if (E.Type == TEXT("npc_speech") && E.Actor == TEXT("arthur") && E.Extra.StartsWith(TEXT("drawer_close"))) ++CloseWords;
                if (E.Type == TEXT("npc_action") && E.Actor == TEXT("arthur") && E.Extra == TEXT("close_drawer")) ++Closes;
            }
            Check(TEXT("A2: he closes it, or asks the detective to step aside"), bAsked || bClosed, (S ? S->Extra + TEXT(": ") + S->Text : FString()) + TEXT(" | ") + MeridianJson::Str(ScriptResult, TEXT("a2_geometry")));
            Check(TEXT("A2: he speaks of closing only when he closes"), CloseWords <= Closes, FString::Printf(TEXT("%d closing lines, %d closings"), CloseWords, Closes));
            const AMeridianNPC* A = Npc(TEXT("arthur"));
            Check(TEXT("A2: state"), true,
                  FString::Printf(TEXT("butler %.0f cm from the drawer, detective %.0f cm from its front"), A ? FVector::Dist2D(A->GetActorLocation(), Anchor(TEXT("drawer"))) : -1.f,
                                  Player() ? FVector::Dist2D(Player()->GetActorLocation(), Anchor(TEXT("drawer")) + FVector(55.f, 0.f, 0.f)) : -1.f));
            return true;
        }
        return false;
    } });
    STEP("A2: reopen if he closed it", { if (PendingUrgent()) return false; ScriptResult->SetNumberField(TEXT("a2_reopened"), 0); if (!HasFlag(TEXT("drawer"), TEXT("open"))) { PlayerVerb(TEXT("apri"), TEXT("drawer")); ScriptResult->SetNumberField(TEXT("a2_reopened"), 1); } return true; });
    STEP("A2: talk", { if (PendingUrgent() || Now() - StepStart < 1.0) return false; BeginConversation(TEXT("arthur")); return true; });
    Steps.Add({ TEXT("A2: he remembers what he said"), [this](float) -> bool
    {
        FString Sys, User; TArray<FString> F; bool bD = false;
        BuildCharacterPrompt(TEXT("arthur"), TEXT("Chi ha detto che non posso guardare nel cassetto?"), FString(), Sys, User, F, bD);
        const FAIEvent* S = LastEvent(Events, TEXT("npc_speech"), TEXT("arthur"));
        Check(TEXT("A2: his own spontaneous words are in his conversation context"), S && User.Contains(S->Text), S ? S->Text : FString());
        Check(TEXT("A2: he knows he saw the open drawer"), User.Contains(TEXT("cassetto della scrivania del padrone aperto")) || User.Contains(TEXT("ha aperto il cassetto")), User.Left(400));
        return true;
    } });
    STEP("A2: ask", { Ask(TEXT("Chi ha detto che non posso guardare nel cassetto?")); return true; });
    STEP("A2: end talk", { if (PendingUrgent()) return false; EndConversation(); ScriptResult->SetNumberField(TEXT("a2_t_end"), Now()); return true; });
    Steps.Add({ TEXT("A2: no second warning"), [this, CountSpeech](float) -> bool
    {
        if (Now() - StepStart < 8.0) return false;
        const int32 N = CountSpeech(TEXT("drawer_open_seen")) + CountSpeech(TEXT("drawer_seen"));
        const int32 Expected = 2 + static_cast<int32>(MeridianJson::Num(ScriptResult, TEXT("a2_reopened")));
        Check(TEXT("A2: after the talk he does not warn again about the same opening"), N == Expected, FString::Printf(TEXT("%d drawer warnings (expected %d, one per opening)"), N, Expected));
        return true;
    } });
    STEP("A2: step aside", { TeleportPlayer(FVector2D(122, -126), 180.f, -32.f); return true; });
    STEP("A2: closes once free", {
        if (!HasFlag(TEXT("drawer"), TEXT("open"))) { const FAIEvent* E = LastEvent(Events, TEXT("npc_action"), TEXT("arthur")); Check(TEXT("A2: once the detective steps aside, he closes it"), E && E->Extra == TEXT("close_drawer"), E ? E->Text : FString()); return true; }
        if (Now() - StepStart > 40.0) { Check(TEXT("A2: once the detective steps aside, he closes it"), false, TEXT("drawer still open")); return true; }
        return false; });
    STEP("A2: done", { return PendingUrgent() == 0 && Now() - StepStart > 2.0; });

    // B: the letter taken in secret, discovered later.
    Steps.Add({ TEXT("B: place"), [this, Ctl](float) -> bool
    {
        Ctl(TEXT("arthur"))->Place(FVector2D(-235, 75), 160.f);
        Ctl(TEXT("eleanor"))->Place(FVector2D(-235, 150), 180.f);
        TeleportPlayer(FVector2D(122, -126), 180.f, -32.f);
        return true;
    } });
    STEP("B: settle", { return Now() - StepStart > 1.5; });
    STEP("B: open", { PlayerVerb(TEXT("apri"), TEXT("drawer")); return true; });
    STEP("B: take", { if (Now() - StepStart < 1.0 || PendingUrgent()) return false; PlayerVerb(TEXT("raccogli"), TEXT("letter")); return true; });
    STEP("B: close", {
        if (Now() - StepStart < 1.0 || PendingUrgent()) return false;
        PlayerVerb(TEXT("apri"), TEXT("drawer"));
        const FAIEvent* T = nullptr;
        for (int32 k = Events.Num() - 1; k >= 0; --k) if (Events[k].Extra == TEXT("letter_taken")) { T = &Events[k]; break; }
        Check(TEXT("B: nobody sees the letter being taken"), T && T->Witnesses.Num() == 0, T ? FString::Join(T->Witnesses, TEXT(",")) : TEXT("no event"));
        Check(TEXT("B: the butler does not know yet"), !Characters[TEXT("arthur")].Known.Contains(TEXT("dyn:letter_missing")), TEXT("no knowledge without perception"));
        return true; });
    Steps.Add({ TEXT("B: routine to the desk"), [this, Ctl](float) -> bool
    {
        TeleportPlayer(FVector2D(-215, -110), 60.f, -5.f);   // out of the butler's way, not watching the desk
        Ctl(TEXT("arthur"))->ForceWaypoint(2);
        ScriptResult->SetNumberField(TEXT("b_t0"), Now());
        return true;
    } });
    Steps.Add({ TEXT("B: discovers"), [this](float) -> bool
    {
        if (Characters[TEXT("arthur")].Known.Contains(TEXT("dyn:letter_missing"))) { Check(TEXT("B: later the butler discovers the letter is missing"), true, FString::Printf(TEXT("after %.1f s"), Now() - MeridianJson::Num(ScriptResult, TEXT("b_t0")))); return true; }
        if (Now() - StepStart > 60.0) { Check(TEXT("B: later the butler discovers the letter is missing"), false, TEXT("not within 60 s")); return true; }
        return false;
    } });
    Steps.Add({ TEXT("B: looks for the detective"), [this, Ctl](float) -> bool
    {
        if (Ctl(TEXT("arthur"))->Mode == ENpcMode::Confront)
        {
            Check(TEXT("B: he looks for the detective and confronts him"), true, FString::Printf(TEXT("after %.1f s"), Now() - MeridianJson::Num(ScriptResult, TEXT("b_t0"))));
            return true;
        }
        if (Now() - StepStart > 40.0) { Check(TEXT("B: he looks for the detective and confronts him"), false, Ctl(TEXT("arthur"))->ModeName()); return true; }
        return false;
    } });
    STEP("B: line", {
        if (AMeridianNPC* A = Npc(TEXT("arthur"))) LookAtPoint(A->GetActorLocation() + FVector(0, 0, 40));
        if ((PendingUrgent() && Now() - StepStart < 15.0) || Now() - StepStart < 0.6) return false;
        Shot(TEXT("scenario_B_confront"));
        const FAIEvent* S = LastEvent(Events, TEXT("npc_speech"), TEXT("arthur"));
        Check(TEXT("B: what he says"), S && S->Extra.StartsWith(TEXT("letter_missing")), S ? S->Source + TEXT(": ") + S->Text : FString());
        return true; });

    // C: the maid sees, the butler does not; she reports what she saw.
    Steps.Add({ TEXT("C: reset"), [this, Ctl](float) -> bool
    {
        SetFlag(TEXT("letter.held"), false);
        SetFlag(TEXT("letter.in_drawer"), true);
        SetFlag(TEXT("drawer.open"), false);
        Inventory.Remove(TEXT("letter"));
        UpdateProps();
        Ctl(TEXT("arthur"))->ResetBehaviour();
        Ctl(TEXT("arthur"))->Place(FVector2D(-235, 75), 160.f);
        for (const TCHAR* K : { TEXT("dyn:letter_missing"), TEXT("dyn:informed:eleanor") }) Characters[TEXT("arthur")].Known.Remove(K);
        ScriptResult->SetNumberField(TEXT("c_seq"), static_cast<double>(NextSeq));
        Ctl(TEXT("eleanor"))->ResetBehaviour();
        Ctl(TEXT("eleanor"))->Place(FVector2D(150, 80), -95.f);
        TeleportPlayer(FVector2D(122, -126), 180.f, -32.f);
        return true;
    } });
    STEP("C: settle", { return Now() - StepStart > 1.5 && PendingUrgent() == 0; });
    STEP("C: open", {
        PlayerVerb(TEXT("apri"), TEXT("drawer"));
        const FAIEvent* E = nullptr;
        for (int32 k = Events.Num() - 1; k >= 0; --k) if (Events[k].Extra == TEXT("drawer_opened")) { E = &Events[k]; break; }
        Check(TEXT("C: the maid sees, the butler does not"), E && E->Witnesses.Contains(TEXT("eleanor")) && !E->Witnesses.Contains(TEXT("arthur")), E ? FString::Join(E->Witnesses, TEXT(",")) : FString());
        ScriptResult->SetNumberField(TEXT("c_t0"), Now());
        TeleportPlayer(FVector2D(60, 140), -60.f, -8.f);
        return true; });
    STEP("C: she reports", {
        const FAIEvent* I = LastEvent(Events, TEXT("inform"), TEXT("eleanor"));
        if (I) { Check(TEXT("C: she goes to the butler and reports only what she saw"), true, FString::Printf(TEXT("after %.1f s: %s"), Now() - MeridianJson::Num(ScriptResult, TEXT("c_t0")), *I->Text)); return true; }
        if (Now() - StepStart > 45.0) { Check(TEXT("C: she goes to the butler and reports only what she saw"), false, TEXT("no report in 45 s")); return true; }
        return false; });
    Steps.Add({ TEXT("C: butler knows"), [this, Ctl](float) -> bool
    {
        Check(TEXT("C: the butler now knows (from her, not by magic)"), Characters[TEXT("arthur")].Known.Contains(TEXT("dyn:informed:eleanor")), Ctl(TEXT("arthur"))->ModeName());
        return true;
    } });
    STEP("C: he checks the drawer", {
        const FAIEvent* E = LastEvent(Events, TEXT("npc_action"), TEXT("arthur"));
        if (E && E->Extra == TEXT("check_drawer") && E->Seq >= static_cast<int64>(MeridianJson::Num(ScriptResult, TEXT("c_seq")))) { Check(TEXT("C: he goes to check the drawer"), true, E->Text); return true; }
        if (Now() - StepStart > 45.0) { Check(TEXT("C: he goes to check the drawer"), false, TEXT("not within 45 s")); return true; }
        return false; });
    STEP("C: shot", {
        AMeridianNPC* A = Npc(TEXT("arthur")); AMeridianNPC* E = Npc(TEXT("eleanor"));
        if (A && E) LookAtPoint((A->GetActorLocation() + E->GetActorLocation()) * 0.5f + FVector(0, 0, 30));
        if (Now() - StepStart < 1.0 || (PendingUrgent() && Now() - StepStart < 5.0)) return false;
        Shot(TEXT("scenario_C_report"));
        return true; });
    STEP("C: done", { return PendingUrgent() == 0 && Now() - StepStart > 3.0; });
}

void AMeridianAIDirector::BuildBench(const FString& Scenario)
{
    const bool bTour = Scenario != TEXT("reaction");
    if (Scenario != TEXT("prefetch")) Config->GetObjectField(TEXT("prefetch"))->SetBoolField(TEXT("enabled"), false);
    if (Scenario == TEXT("ambient")) bForceLive = true;
    STEP("wait model", { const ELLMState S = Client->GetState(); return S == ELLMState::Ready || S == ELLMState::Disabled || S == ELLMState::Error || Now() - StepStart > 180.0; });
    STEP("warm up", { return Now() - StepStart > 6.0; });
    if (bTour)
    {
        STEP("start tour", {
            FString Tag = ScriptName;
            FParse::Value(FCommandLine::Get(), TEXT("MeridianAITag="), Tag);
            if (AMeridianPlayerController* PC = Cast<AMeridianPlayerController>(UGameplayStatics::GetPlayerController(this, 0))) PC->BeginScriptedTour(TEXT("ai_") + Tag);
            BenchFrames.Reset();
            BenchGpu.Reset();
            bBenchRecording = true;
            return true; });
        if (Scenario == TEXT("ambient"))
        {
            Steps.Add({ TEXT("ambient generation"), [this](float) -> bool
            {
                if (TourDone()) return true;
                // A live scene description every 3 s (cache and pregenerated text bypassed), for the whole tour.
                static int32 Next = 0;
                static double At = 0.0;
                if (Now() >= At && !PendingUrgent())
                {
                    const TArray<TSharedPtr<FJsonObject>> L = MeridianJson::Objects(Config->GetObjectField(TEXT("bench")), TEXT("ambient"));
                    if (L.Num())
                    {
                        const TSharedPtr<FJsonObject> E = L[Next++ % L.Num()];
                        Describe(MeridianJson::Str(E, TEXT("obj")), MeridianJson::Str(E, TEXT("verb")), Now(), FString());
                    }
                    At = Now() + 3.0;
                }
                return false;
            } });
        }
        else if (Scenario == TEXT("interrogation") || Scenario == TEXT("prefetch"))
        {
            const float Gap = Scenario == TEXT("prefetch") ? 7.f : 2.5f;
            Steps.Add({ TEXT("questions"), [this, Gap](float) -> bool
            {
                if (TourDone()) return true;
                static int32 Next = 0;
                static double At = 0.0;
                if (At == 0.0) At = Now() + 2.0;
                if (Now() >= At && !PendingUrgent())
                {
                    const TArray<TSharedPtr<FJsonObject>> L = MeridianJson::Objects(Config->GetObjectField(TEXT("bench")), TEXT("questions"));
                    if (L.Num())
                    {
                        const TSharedPtr<FJsonObject> Q = L[Next++ % L.Num()];
                        const FString To = MeridianJson::Str(Q, TEXT("to"));
                        Talking = To;   // no Listen mode: the characters keep walking during the measured tour
                        Ask(MeridianJson::Str(Q, TEXT("q")));
                        Talking.Reset();
                    }
                    At = Now() + Gap;
                }
                return false;
            } });
        }
        else STEP("idle", { return TourDone(); });
        STEP("drain", { return PendingUrgent() == 0 || Now() - StepStart > 10.0; });
        return;
    }
    // Reaction: the detective opens the drawer in front of the butler, repeatedly.
    STEP("start recording", { BenchFrames.Reset(); BenchGpu.Reset(); bBenchRecording = true; return true; });
    for (int32 i = 0; i < 8; ++i)
    {
        Steps.Add({ TEXT("place"), [this](float) -> bool
        {
            SetFlag(TEXT("drawer.open"), false);
            UpdateProps();
            if (AMeridianNPC* A = Npc(TEXT("arthur"))) if (auto* C = Cast<AMeridianNPCController>(A->GetController())) { C->ResetBehaviour(); C->Place(FVector2D(195, 110), -107.f); }
            if (AMeridianNPC* E = Npc(TEXT("eleanor"))) if (auto* C = Cast<AMeridianNPCController>(E->GetController())) { C->ResetBehaviour(); C->Place(FVector2D(-235, 150), 180.f); }
            TeleportPlayer(FVector2D(122, -126), 180.f, -32.f);
            return true;
        } });
        STEP("settle", { return Now() - StepStart > 1.5 && PendingUrgent() == 0; });
        STEP("open drawer", { PlayerVerb(TEXT("apri"), TEXT("drawer")); return true; });
        STEP("reaction", { return (PendingUrgent() == 0 && Now() - StepStart > 0.3) || Now() - StepStart > 20.0; });
        STEP("let him act", { return Now() - StepStart > 4.0; });
    }
}

// ---------------------------------------------------------------- interface screenshots for the documentation
void AMeridianAIDirector::BuildShots()
{
    auto Hud = [this]() { APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0); return PC ? Cast<AMeridianAIHUD>(PC->GetHUD()) : nullptr; };
    auto Ctl = [this](const TCHAR* Id) { AMeridianNPC* N = Npc(Id); return N ? Cast<AMeridianNPCController>(N->GetController()) : nullptr; };
    STEP("wait model", { const ELLMState S = Client->GetState(); return S == ELLMState::Ready || S == ELLMState::Disabled || S == ELLMState::Error || Now() - StepStart > 180.0; });
    Steps.Add({ TEXT("place"), [this, Ctl](float) -> bool
    {
        Ctl(TEXT("arthur"))->Place(FVector2D(195, 110), -107.f);
        Ctl(TEXT("eleanor"))->Place(FVector2D(-150, 105), -20.f);
        TeleportPlayer(FVector2D(130, -60), 180.f, -35.f);
        return true;
    } });
    STEP("settle", { return Now() - StepStart > 3.0; });
    Steps.Add({ TEXT("indicator"), [this](float) -> bool { if (Now() - StepStart < 0.5) return false; Shot(TEXT("ui_1_indicator")); return true; } });
    STEP("hold", { return Now() - StepStart > 0.4; });
    Steps.Add({ TEXT("verbs"), [this, Hud](float) -> bool
    {
        if (Now() - StepStart < 0.3) { if (AMeridianAIHUD* H = Hud()) { if (!H->IsMenuOpen()) H->OpenMenuFor(TEXT("desk")); else H->MenuMouse(FVector2D(0.f, 6.f)); } return false; }
        if (Now() - StepStart < 0.8) return false;
        if (AMeridianAIHUD* H = Hud()) Check(TEXT("mouse movement selects a verb in the radial menu"), H->HoveredVerb() == TEXT("esamina"), H->HoveredVerb());
        Shot(TEXT("ui_2_verbs"));
        return true;
    } });
    STEP("hold", { return Now() - StepStart > 0.4; });
    Steps.Add({ TEXT("examine"), [this, Hud](float) -> bool
    {
        if (AMeridianAIHUD* H = Hud()) if (H->IsMenuOpen()) H->OnVerbPressed();   // closes the ring
        PlayerVerb(TEXT("esamina"), TEXT("desk"));
        return true;
    } });
    STEP("examine shot", { if (Now() - StepStart < 0.8 || PendingUrgent()) return false; Shot(TEXT("ui_3_examine")); return true; });
    STEP("hold", { return Now() - StepStart > 0.4; });
    STEP("go to glass", { TeleportPlayer(FVector2D(-110, 140), 135.f, -30.f); return Now() - StepStart > 0.3; });
    STEP("take glass", { PlayerVerb(TEXT("raccogli"), TEXT("glass")); return true; });
    STEP("back to desk", { if (Now() - StepStart < 1.5) return false; TeleportPlayer(FVector2D(130, -60), 180.f, -35.f); return true; });
    Steps.Add({ TEXT("use with"), [this, Hud](float) -> bool
    {
        if (Now() - StepStart < 2.0) return false;
        AMeridianAIHUD* H = Hud();
        if (!H) return true;
        if (!H->IsMenuOpen()) { H->OpenMenuFor(TEXT("desk")); H->OpenUseWith(); }
        if (Now() - StepStart < 2.5) return false;
        Shot(TEXT("ui_4_use_with"));
        return true;
    } });
    STEP("hold", { return Now() - StepStart > 0.4; });

    Steps.Add({ TEXT("to eleanor"), [this, Hud](float) -> bool
    {
        if (Now() - StepStart < 0.6) return false;
        if (AMeridianAIHUD* H = Hud()) if (H->IsMenuOpen()) H->OnVerbPressed();
        TeleportPlayer(FVector2D(30, 30), 160.f, 0.f);
        if (AMeridianNPC* E = Npc(TEXT("eleanor"))) LookAtPoint(E->GetActorLocation() + FVector(0, 0, 55));
        return true;
    } });
    Steps.Add({ TEXT("question"), [this, Hud](float) -> bool
    {
        if (Now() - StepStart < 1.0) return false;
        AMeridianAIHUD* H = Hud();
        if (!H) return true;
        if (!H->IsTyping()) { PlayerVerb(TEXT("parla"), TEXT("eleanor")); H->OpenQuestionBox(TEXT("eleanor")); H->SetQuestionText(TEXT("Per favore, ditemi: che cosa avete visto martedì sera?")); }
        if (Now() - StepStart < 2.0) return false;
        Shot(TEXT("ui_5_question"));
        return true;
    } });
    STEP("hold", { return Now() - StepStart > 0.4; });
    Steps.Add({ TEXT("submit"), [Hud](float) -> bool { if (AMeridianAIHUD* H = Hud()) H->SubmitTyped(); return true; } });
    STEP("answer", { if (Now() - StepStart < 0.6 || (PendingUrgent() && Now() - StepStart < 15.0)) return false; if (AMeridianNPC* E = Npc(TEXT("eleanor"))) LookAtPoint(E->GetActorLocation() + FVector(0, 0, 55)); Shot(TEXT("ui_6_answer")); return true; });
    STEP("hold", { return Now() - StepStart > 0.4; });

    Steps.Add({ TEXT("debugger"), [this, Hud](float) -> bool
    {
        if (Now() - StepStart < 0.6) return false;
        bDebug = true;
        if (Now() - StepStart < 1.2) return false;
        Shot(TEXT("ui_7_debugger"));
        if (AMeridianAIHUD* H = Hud()) H->CloseQuestionBox();
        return true;
    } });
    STEP("done", { return Now() - StepStart > 1.0; });
}

// ---------------------------------------------------------------- interrogation: pressure, confessions, repetition
void AMeridianAIDirector::BuildInterrogation()
{
    auto LastAnswer = [this](const FString& C) -> FString
    {
        for (int32 k = Events.Num() - 1; k >= 0; --k)
            if (Events[k].Actor == C && (Events[k].Type == TEXT("dialogue_a") || Events[k].Type == TEXT("testimony"))) return Events[k].Text;
        return FString();
    };
    auto AskStep = [this, LastAnswer](const FString& C, const FString& Q)
    {
        Steps.Add({ TEXT("ask"), [this, C, Q](float) -> bool { if (PendingUrgent()) return false; if (Talking != C) { EndConversation(); BeginConversation(C); } Ask(Q); return true; } });
        Steps.Add({ TEXT("answer"), [this, C, Q, LastAnswer](float) -> bool
        {
            if (PendingUrgent() || Now() - StepStart < 0.3) return false;
            const FAICharacterState* S = Characters.Find(C);
            TArray<FString> Conv = S ? S->Conveyed.Array() : TArray<FString>();
            Conv.Sort();
            Check(FString::Printf(TEXT("%s <- %s"), *C, *Q), true, FString::Printf(TEXT("[%s %s | sospetto %d fiducia %d | ammesso: %s] %s"),
                *Last.Source, *Last.Validation, S ? S->Suspicion : 0, S ? S->Trust : 0, *FString::Join(Conv, TEXT(",")), *LastAnswer(C)));
            return true;
        } });
    };
    auto Conveyed = [this](const TCHAR* C, const TCHAR* F) { const FAICharacterState* S = Characters.Find(C); return S && S->Conveyed.Contains(F); };

    STEP("wait model", { const ELLMState S = Client->GetState(); return S == ELLMState::Ready || S == ELLMState::Disabled || S == ELLMState::Error || Now() - StepStart > 180.0; });
    STEP("place", { TeleportPlayer(FVector2D(-60, 10), 90.f, -5.f); ScriptResult->SetNumberField(TEXT("seq0"), Events.Num()); return true; });

    // 1. Eleanor, kindly: her testimony must actually be told.
    AskStep(TEXT("eleanor"), TEXT("Per favore, con calma: che cosa avete visto martedì sera?"));
    Steps.Add({ TEXT("check testimony"), [this, Conveyed](float) -> bool
    {
        Check(TEXT("eleanor tells what she saw when asked kindly"), Conveyed(TEXT("eleanor"), TEXT("F_saw_arthur_drawer")), Last.Validation);
        return true;
    } });
    // 2. The same question three times: no sentence may be said twice.
    for (int32 i = 0; i < 3; ++i) AskStep(TEXT("eleanor"), TEXT("Che cosa sapete della boccetta di digitale?"));
    Steps.Add({ TEXT("check repetition"), [this](float) -> bool
    {
        TArray<FString> Seen;
        int32 Rep = 0;
        FString Which;
        for (const FAIEvent& E : Events)
            if (E.Actor == TEXT("eleanor") && (E.Type == TEXT("dialogue_a") || E.Type == TEXT("testimony")))
                for (const FString& Sn : SplitSentences(E.Text))
                {
                    if (IsRepeat(Sn, Seen)) { ++Rep; Which += Sn + TEXT(" | "); }
                    Seen.Add(Sn);
                }
        Check(TEXT("eleanor never repeats a sentence across answers"), Rep == 0, FString::Printf(TEXT("%d repeated: %s (dropped %d, replaced %d)"), Rep, *Which, Stats.RepeatsDropped, Stats.RepeatAnswers));
        return true;
    } });
    // 3. Arthur confronted with Eleanor's testimony.
    AskStep(TEXT("arthur"), TEXT("Eleanor vi ha visto martedì notte, con una candela, al cassetto della scrivania. Che cosa facevate?"));
    Steps.Add({ TEXT("check confrontation"), [this, Conveyed](float) -> bool
    {
        bool bEvent = false;
        for (const FAIEvent& E : Events) if (E.Actor == TEXT("arthur") && E.Extra == TEXT("confronted_with_testimony")) bEvent = true;
        Check(TEXT("confronting arthur with the maid's testimony is recognised"), bEvent, TEXT("event confronted_with_testimony"));
        Check(TEXT("arthur admits he was at the drawer that night"), Conveyed(TEXT("arthur"), TEXT("F_arthur_night_study")), Last.Validation);
        return true;
    } });
    // 4. Insisting and accusing.
    AskStep(TEXT("arthur"), TEXT("Avete problemi di denaro, Whitmore?"));
    AskStep(TEXT("arthur"), TEXT("Non mentite: avete debiti di gioco?"));
    Steps.Add({ TEXT("check debts"), [this, Conveyed](float) -> bool
    {
        Check(TEXT("under pressure arthur admits his debts"), Conveyed(TEXT("arthur"), TEXT("F_arthur_debts")), FString::Printf(TEXT("sospetto %d"), Characters.FindRef(TEXT("arthur")).Suspicion));
        return true;
    } });
    // 5. The letter in hand, quoted to him: the full confession, one step per question.
    STEP("take the letter", { SetFlag(TEXT("letter.in_drawer"), false); SetFlag(TEXT("letter.held"), true); Inventory.AddUnique(TEXT("letter")); UpdateProps(); return true; });
    AskStep(TEXT("arthur"), TEXT("Ho qui la lettera firmata J.C. Spiegatemela."));
    AskStep(TEXT("arthur"), TEXT("Che cosa vi chiedeva esattamente Mr Julian?"));
    AskStep(TEXT("arthur"), TEXT("E la boccetta di digitale?"));
    AskStep(TEXT("arthur"), TEXT("Perché non avete bruciato la lettera?"));
    Steps.Add({ TEXT("check confession"), [this, Conveyed](float) -> bool
    {
        for (const TCHAR* F : { TEXT("F_letter_exists"), TEXT("F_letter_content"), TEXT("F_arthur_took_drops"), TEXT("F_arthur_kept_letter") })
            Check(FString::Printf(TEXT("with the letter quoted, arthur confesses %s"), F), Conveyed(TEXT("arthur"), F), FString());
        ScriptResult->SetNumberField(TEXT("confessions_by_model"), Stats.Confessions);
        ScriptResult->SetNumberField(TEXT("confessions_authored"), Stats.ForcedAdmissions);
        ScriptResult->SetNumberField(TEXT("repeat_sentences_dropped"), Stats.RepeatsDropped);
        ScriptResult->SetNumberField(TEXT("repeat_answers_replaced"), Stats.RepeatAnswers);
        return true;
    } });
    STEP("done", { EndConversation(); return true; });
}

// ---------------------------------------------------------------- Phase VIII-0B dialogue suites
// A dialogue test is a data file (Content/MeridianAI/Tests/<name>.json): who to talk to, what the detective says,
// a few actions, and optional deterministic expectations. Quality (repetition, stereotypes, defensiveness...) is
// measured offline from the transcript this suite writes (Scripts/VIII0B/dialogue_metrics.py).
void AMeridianAIDirector::BuildDialogue()
{
    FString Name = TEXT("A_ordinary");
    FParse::Value(FCommandLine::Get(), TEXT("MeridianDialogue="), Name);
    DialogueScript = MeridianJson::Load(FPaths::ProjectContentDir() / TEXT("MeridianAI/Tests") / Name + TEXT(".json"));
    if (!DialogueScript.IsValid()) { Check(TEXT("dialogue script loads"), false, Name); return; }
    ScriptResult->SetStringField(TEXT("dialogue"), Name);
    ScriptResult->SetStringField(TEXT("experiment"), GenExperiment);
    ScriptResult->SetNumberField(TEXT("seed"), BaseSeed);
    ScriptResult->SetArrayField(TEXT("turns"), TArray<TSharedPtr<FJsonValue>>());
    const TSharedPtr<FJsonObject> Script = DialogueScript;

    STEP("wait model", { const ELLMState S = Client->GetState(); return S == ELLMState::Ready || S == ELLMState::Disabled || S == ELLMState::Error || Now() - StepStart > 180.0; });
    Steps.Add({ TEXT("place"), [this, Script](float) -> bool
    {
        const TArray<TSharedPtr<FJsonValue>>* P = nullptr;
        if (Script->TryGetArrayField(TEXT("player"), P) && P->Num() >= 4)
            TeleportPlayer(FVector2D((*P)[0]->AsNumber(), (*P)[1]->AsNumber()), (*P)[2]->AsNumber(), (*P)[3]->AsNumber());
        else TeleportPlayer(FVector2D(-60, 10), 90.f, -5.f);
        const TSharedPtr<FJsonObject>* Pl = nullptr;
        if (Script->TryGetObjectField(TEXT("place"), Pl))
            for (const auto& KV : (*Pl)->Values)
            {
                const TArray<TSharedPtr<FJsonValue>>& A = KV.Value->AsArray();
                if (A.Num() < 3) continue;
                if (AMeridianNPC* N = Npc(FString(KV.Key)))
                    if (auto* C = Cast<AMeridianNPCController>(N->GetController())) C->Place(FVector2D(A[0]->AsNumber(), A[1]->AsNumber()), A[2]->AsNumber());
            }
        return Now() - StepStart > 0.5;
    } });

    auto Idle = [this]() { for (const auto& KV : Pending) if (!KV.Value.bPrefetch) return false; return true; };
    int32 Turn = 0;
    for (const TSharedPtr<FJsonObject>& J : MeridianJson::Objects(Script, TEXT("steps")))
    {
        const FString Do = MeridianJson::Str(J, TEXT("do"));
        if (Do == TEXT("wait"))
        {
            const double Sec = MeridianJson::Num(J, TEXT("s"), 1.0);
            Steps.Add({ TEXT("wait"), [this, Sec](float) -> bool { return Now() - StepStart > Sec; } });
            continue;
        }
        if (Do == TEXT("take_letter"))
        {
            STEP("take the letter", { SetFlag(TEXT("letter.in_drawer"), false); SetFlag(TEXT("letter.held"), true); Inventory.AddUnique(TEXT("letter")); UpdateProps(); return true; });
            continue;
        }
        if (Do == TEXT("end")) { STEP("end conversation", { EndConversation(); return true; }); continue; }
        if (Do == TEXT("verb"))
        {
            // A player action on an object, done from the desk, then back to the scripted place.
            const FString Verb = MeridianJson::Str(J, TEXT("verb")), Obj = MeridianJson::Str(J, TEXT("object"));
            Steps.Add({ TEXT("verb"), [this, Verb, Obj, Idle](float) -> bool { if (!Idle()) return false; EndConversation(); TeleportPlayer(FVector2D(130, -60), 180.f, -35.f); return true; } });
            Steps.Add({ TEXT("verb do"), [this, Verb, Obj](float) -> bool { if (Now() - StepStart < 0.4) return false; PlayerVerb(Verb, Obj); return true; } });
            Steps.Add({ TEXT("verb back"), [this, Script, Idle](float) -> bool
            {
                if (!Idle() || Now() - StepStart < 1.0) return false;
                const TArray<TSharedPtr<FJsonValue>>* P = nullptr;
                if (Script->TryGetArrayField(TEXT("player"), P) && P->Num() >= 4) TeleportPlayer(FVector2D((*P)[0]->AsNumber(), (*P)[1]->AsNumber()), (*P)[2]->AsNumber(), (*P)[3]->AsNumber());
                else TeleportPlayer(FVector2D(-60, 10), 90.f, -5.f);
                return true;
            } });
            continue;
        }
        if (Do == TEXT("place"))
        {
            // Phase VIII-0C multi-agent scripts: move characters and the player mid-script.
            const TSharedPtr<FJsonObject> PJ = J;
            Steps.Add({ TEXT("place again"), [this, PJ, Idle](float) -> bool
            {
                if (!Idle()) return false;
                const TArray<TSharedPtr<FJsonValue>>* P = nullptr;
                if (PJ->TryGetArrayField(TEXT("player"), P) && P->Num() >= 4)
                    TeleportPlayer(FVector2D((*P)[0]->AsNumber(), (*P)[1]->AsNumber()), (*P)[2]->AsNumber(), (*P)[3]->AsNumber());
                const TSharedPtr<FJsonObject>* Pl = nullptr;
                if (PJ->TryGetObjectField(TEXT("npcs"), Pl))
                    for (const auto& KV : (*Pl)->Values)
                    {
                        const TArray<TSharedPtr<FJsonValue>>& A = KV.Value->AsArray();
                        if (A.Num() < 3) continue;
                        if (AMeridianNPC* N = Npc(FString(KV.Key)))
                            if (auto* C = Cast<AMeridianNPCController>(N->GetController())) { C->ResetBehaviour(); C->Place(FVector2D(A[0]->AsNumber(), A[1]->AsNumber()), A[2]->AsNumber()); }
                    }
                return true;
            } });
            STEP("settle", { return Now() - StepStart > 1.0; });
            continue;
        }
        if (Do == TEXT("wait_event"))
        {
            // Waits for an event (type, optional actor) recorded after this step started; records it as a check.
            const FString Type = MeridianJson::Str(J, TEXT("type")), Actor = MeridianJson::Str(J, TEXT("actor")), Label = MeridianJson::Str(J, TEXT("label"), Type);
            const double Sec = MeridianJson::Num(J, TEXT("s"), 30.0);
            TSharedPtr<int64> From = MakeShared<int64>(-1);
            Steps.Add({ TEXT("wait event"), [this, Type, Actor, Label, Sec, From](float) -> bool
            {
                if (*From < 0) *From = NextSeq;
                for (int32 k = Events.Num() - 1; k >= 0 && Events[k].Seq >= *From; --k)
                    if (Events[k].Type == Type && (Actor.IsEmpty() || Events[k].Actor == Actor))
                    {
                        Check(Label, true, FString::Printf(TEXT("%s [%s] seen by %s"), *Events[k].Text, *Events[k].Extra, *FString::Join(Events[k].Witnesses, TEXT(","))));
                        return true;
                    }
                if (Now() - StepStart > Sec) { Check(Label, false, FString::Printf(TEXT("no %s event in %.0f s"), *Type, Sec)); return true; }
                return false;
            } });
            continue;
        }
        if (Do == TEXT("check"))
        {
            // World and knowledge checks between lines: who knows what, flags, last event witnesses.
            const TSharedPtr<FJsonObject> CJ = J;
            Steps.Add({ TEXT("check"), [this, CJ, Idle](float) -> bool
            {
                if (!Idle()) return false;
                const FString Who = MeridianJson::Str(CJ, TEXT("who")), Label = MeridianJson::Str(CJ, TEXT("label"));
                const FAICharacterState* S = Characters.Find(Who);
                TArray<FString> K = S ? S->Known.Array() : TArray<FString>();
                K.Sort();
                const FString Detail = Who + TEXT(" knows: ") + FString::Join(K, TEXT(",")) + TEXT(" | conveyed: ") + (S ? FString::Join(S->Conveyed.Array(), TEXT(",")) : FString());
                for (const FString& F : MeridianJson::Strings(CJ, TEXT("knows"))) Check(Label + TEXT(": ") + Who + TEXT(" knows ") + F, S && S->Known.Contains(F), Detail);
                for (const FString& F : MeridianJson::Strings(CJ, TEXT("not_knows"))) Check(Label + TEXT(": ") + Who + TEXT(" does not know ") + F, S && !S->Known.Contains(F), Detail);
                FString Ev;
                if (CJ->TryGetStringField(TEXT("witnessed_by"), Ev))
                {
                    // the last event of type 'event' must (or must not, with '!') have Who among its witnesses
                    const bool bNeg = Ev.StartsWith(TEXT("!"));
                    const FString Type = bNeg ? Ev.Mid(1) : Ev;
                    const FAIEvent* E = nullptr;
                    for (int32 k = Events.Num() - 1; k >= 0; --k) if (Events[k].Type == Type || Events[k].Extra == Type) { E = &Events[k]; break; }
                    const bool bSaw = E && E->Witnesses.Contains(Who);
                    Check(Label + TEXT(": ") + Who + (bNeg ? TEXT(" did not witness ") : TEXT(" witnessed ")) + Type, E && (bNeg ? !bSaw : bSaw),
                          E ? E->Text + TEXT(" | witnesses: ") + FString::Join(E->Witnesses, TEXT(",")) : TEXT("no such event"));
                }
                return true;
            } });
            continue;
        }
        if (Do == TEXT("save")) { Steps.Add({ TEXT("save"), [this, Idle](float) -> bool { if (!Idle()) return false; EndConversation(); SaveNow(); return Now() - StepStart > 1.0; } }); continue; }
        const FString To = MeridianJson::Str(J, TEXT("to"));
        const FString Say = MeridianJson::Str(J, TEXT("say"));
        if (To.IsEmpty() || Say.IsEmpty()) continue;
        const int32 Index = Turn++;
        const TSharedPtr<FJsonObject>* ExpectPtr = nullptr;
        TSharedPtr<FJsonObject> Ex;
        if (J->TryGetObjectField(TEXT("expect"), ExpectPtr)) Ex = *ExpectPtr;
        const FString Tag = MeridianJson::Str(J, TEXT("tag"));
        TSharedPtr<int32> ReqId = MakeShared<int32>(0);
        TSharedPtr<int32> Seq0 = MakeShared<int32>(0);
        Steps.Add({ TEXT("say"), [this, To, Say, Idle, ReqId, Seq0](float) -> bool
        {
            if (!Idle()) return false;
            if (Talking != To) { EndConversation(); BeginConversation(To); }
            *Seq0 = Events.Num();
            *ReqId = Ask(Say);
            return true;
        } });
        Steps.Add({ TEXT("answer"), [this, To, Say, Index, Ex, Tag, Idle, ReqId, Seq0](float) -> bool
        {
            if (!Idle() || Now() - StepStart < 0.3) return false;
            // Physical requests: give the character time to start walking.
            if (Ex.IsValid() && Ex->HasField(TEXT("errand")) && Now() - StepStart < 4.0) return false;
            FAIMetric M = Last;
            const int32 FinalId = FinalRequest(*ReqId);
            for (int32 k = Metrics.Num() - 1; k >= 0; --k) if (FinalId && Metrics[k].Id == FinalId) { M = Metrics[k]; break; }
            const FAICharacterState* S = Characters.Find(To);
            FString Answer, Intent;
            for (int32 k = Events.Num() - 1; k >= *Seq0; --k)
                if (Events[k].Actor == To && (Events[k].Type == TEXT("dialogue_a") || Events[k].Type == TEXT("testimony"))) { Answer = Events[k].Text; break; }
            for (int32 k = *Seq0; k < Events.Num(); ++k) if (Events[k].Type == TEXT("dialogue_q")) { Intent = Events[k].Extra.Replace(TEXT("intent:"), TEXT("")); break; }
            TArray<FString> Requests;
            for (int32 k = *Seq0; k < Events.Num(); ++k) if (Events[k].Type == TEXT("request_done")) Requests.Add(Events[k].Actor + TEXT(":") + Events[k].Extra);
            TArray<FString> Conv = S ? S->Conveyed.Array() : TArray<FString>();
            Conv.Sort();
            TSharedRef<FJsonObject> T = MakeShared<FJsonObject>();
            T->SetNumberField(TEXT("i"), Index);
            T->SetStringField(TEXT("tag"), Tag);
            T->SetStringField(TEXT("to"), To);
            T->SetStringField(TEXT("say"), Say);
            T->SetStringField(TEXT("answer"), Answer);
            T->SetStringField(TEXT("source"), M.Source);
            T->SetStringField(TEXT("validation"), M.Validation);
            T->SetStringField(TEXT("intent"), Intent);
            T->SetStringField(TEXT("profile"), M.Profile);
            T->SetStringField(TEXT("raw"), M.Raw);
            T->SetStringField(TEXT("claims"), M.Claims);
            T->SetNumberField(TEXT("first_sentence_ms"), M.FirstSentenceMs);
            T->SetNumberField(TEXT("total_ms"), M.TotalMs);
            T->SetNumberField(TEXT("tokens"), M.Tokens);
            T->SetNumberField(TEXT("prompt_tokens"), M.PromptTokens);
            T->SetNumberField(TEXT("annoyance"), S ? S->Annoyance : 0);
            T->SetNumberField(TEXT("trust"), S ? S->Trust : 0);
            T->SetNumberField(TEXT("suspicion"), S ? S->Suspicion : 0);
            T->SetBoolField(TEXT("talking"), Talking == To);
            T->SetStringField(TEXT("conveyed"), FString::Join(Conv, TEXT(",")));
            T->SetStringField(TEXT("requests"), FString::Join(Requests, TEXT(",")));
            T->SetStringField(TEXT("mode"), [this, To]() { AMeridianNPC* N = Npc(To); auto* C = N ? Cast<AMeridianNPCController>(N->GetController()) : nullptr; return C ? C->ModeName() : FString(); }());
            TArray<TSharedPtr<FJsonValue>> Turns = ScriptResult->GetArrayField(TEXT("turns"));
            Turns.Add(MakeShared<FJsonValueObject>(T));
            ScriptResult->SetArrayField(TEXT("turns"), Turns);
            if (Ex.IsValid())
            {
                const FString Label = FString::Printf(TEXT("#%d %s <- %s"), Index, *To, *Say);
                const FString Detail = FString::Printf(TEXT("[%s %s | %s | irritazione %d fiducia %d | ammesso: %s | richieste: %s] %s"), *M.Source, *M.Validation, *Intent,
                    S ? S->Annoyance : 0, S ? S->Trust : 0, *FString::Join(Conv, TEXT(",")), *FString::Join(Requests, TEXT(",")), *Answer);
                FString F;
                if (Ex->TryGetStringField(TEXT("conveyed"), F)) Check(Label + TEXT(": reveals ") + F, S && S->Conveyed.Contains(F), Detail);
                for (const FString& N : MeridianJson::Strings(Ex, TEXT("not_conveyed"))) Check(Label + TEXT(": keeps ") + N, S && !S->Conveyed.Contains(N), Detail);
                if (Ex->HasField(TEXT("annoyance_min"))) Check(Label + FString::Printf(TEXT(": irritation >= %d"), (int32)Ex->GetNumberField(TEXT("annoyance_min"))), S && S->Annoyance >= (int32)Ex->GetNumberField(TEXT("annoyance_min")), Detail);
                if (Ex->HasField(TEXT("annoyance_max"))) Check(Label + FString::Printf(TEXT(": irritation <= %d"), (int32)Ex->GetNumberField(TEXT("annoyance_max"))), S && S->Annoyance <= (int32)Ex->GetNumberField(TEXT("annoyance_max")), Detail);
                if (Ex->HasField(TEXT("trust_min"))) Check(Label + FString::Printf(TEXT(": rapport >= %d"), (int32)Ex->GetNumberField(TEXT("trust_min"))), S && S->Trust >= (int32)Ex->GetNumberField(TEXT("trust_min")), Detail);
                if (Ex->HasField(TEXT("ended"))) Check(Label + (Ex->GetBoolField(TEXT("ended")) ? TEXT(": ends the conversation") : TEXT(": goes on talking")), (Talking != To) == Ex->GetBoolField(TEXT("ended")), Detail);
                if (Ex->TryGetStringField(TEXT("intent"), F)) Check(Label + TEXT(": intent ") + F, Intent.StartsWith(F), Detail);
                if (Ex->TryGetStringField(TEXT("errand"), F))
                {
                    bool bDone = false;
                    for (const FString& R : Requests) if (R.EndsWith(TEXT(":") + F)) bDone = true;
                    Check(Label + TEXT(": carries out ") + F, bDone, Detail);
                }
                if (Ex->HasField(TEXT("no_errand"))) Check(Label + TEXT(": does nothing physical"), Requests.IsEmpty(), Detail);
                if (Ex->TryGetStringField(TEXT("source"), F)) Check(Label + TEXT(": source ") + F, M.Source == F, Detail);
            }
            return true;
        } });
    }
    Steps.Add({ TEXT("summary"), [this](float) -> bool
    {
        TSharedRef<FJsonObject> St = MakeShared<FJsonObject>();
        St->SetNumberField(TEXT("live"), Stats.Live);
        St->SetNumberField(TEXT("fallback"), Stats.Fallback);
        St->SetNumberField(TEXT("leaks_blocked"), Stats.LeaksBlocked);
        St->SetNumberField(TEXT("repeat_sentences_dropped"), Stats.RepeatsDropped);
        St->SetNumberField(TEXT("repeat_answers_replaced"), Stats.RepeatAnswers);
        St->SetNumberField(TEXT("confessions_by_model"), Stats.Confessions);
        St->SetNumberField(TEXT("confessions_authored"), Stats.ForcedAdmissions);
        St->SetNumberField(TEXT("required_retries"), Stats.RequiredRetries);
        ScriptResult->SetObjectField(TEXT("stats"), St);
        TSharedRef<FJsonObject> Mem = MakeShared<FJsonObject>();
        for (const auto& KV : Characters)
        {
            TArray<FString> Cl;
            for (const FAIClaim& X : KV.Value.Claims) Cl.Add((X.bCase ? TEXT("[caso] ") : TEXT("")) + X.Text);
            Mem->SetArrayField(KV.Key, MeridianJson::StringValues(Cl));
        }
        ScriptResult->SetObjectField(TEXT("claims"), Mem);
        EndConversation();
        return true;
    } });
}
