#include "MeridianPerfLab.h"
#include "MeridianAIDirector.h"
#include "MeridianNPC.h"
#include "MeridianPerformer.h"
#include "MeridianAITypes.h"
#include "Engine/StaticMeshActor.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/HUD.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "UnrealClient.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMemory.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/CommandLine.h"
#include "Misc/DateTime.h"
#include "Async/Async.h"
#include "IImageWrapper.h"
#include "IImageWrapperModule.h"
#include "Modules/ModuleManager.h"
#include "RHI.h"
#include "Framework/Application/SlateApplication.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SWrapBox.h"
#include "Widgets/Layout/SSpacer.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Input/SSlider.h"
#include "Widgets/Input/SCheckBox.h"
#include "Widgets/Text/STextBlock.h"
#include "Styling/CoreStyle.h"

DEFINE_LOG_CATEGORY_STATIC(LogMeridianLab, Log, All);

using namespace MeridianPerf;

namespace
{
    const TCHAR* EmoLabel[Num] = { TEXT("Rabbia"), TEXT("Paura"), TEXT("Ansia"), TEXT("Sospetto"), TEXT("Tristezza"), TEXT("Felicità"),
                                   TEXT("Disprezzo"), TEXT("Imbarazzo"), TEXT("Sorpresa") };
    const TCHAR* Cameras[] = { TEXT("front"), TEXT("three_quarter"), TEXT("side"), TEXT("close"), TEXT("half"), TEXT("full"), TEXT("detective"), TEXT("free") };
    const TCHAR* CameraLabel[] = { TEXT("Frontale"), TEXT("3/4"), TEXT("Laterale"), TEXT("Primo piano"), TEXT("Mezzo busto"), TEXT("Figura intera"), TEXT("Detective"), TEXT("Libera") };
    const TCHAR* GazeTargets[] = { TEXT("detective"), TEXT("eleanor"), TEXT("drawer"), TEXT("letter"), TEXT("held"), TEXT("door"), TEXT("floor"), TEXT("point"), TEXT("clock"), TEXT("painting"), TEXT("fireplace") };
    struct FScenarioDef { const TCHAR* Id; const TCHAR* Label; };
    const FScenarioDef Scenarios[] = {
        { TEXT("neutral"), TEXT("1 Conversazione neutra") }, { TEXT("compliment"), TEXT("2 Complimento") }, { TEXT("insult"), TEXT("3 Insulto") },
        { TEXT("accusation"), TEXT("4 Accusa infondata") }, { TEXT("secret"), TEXT("5 Domanda su un segreto") }, { TEXT("evidence"), TEXT("6 Prova compromettente") },
        { TEXT("lie"), TEXT("7 Menzogna deliberata") }, { TEXT("confession"), TEXT("8 Confessione") }, { TEXT("eleanor"), TEXT("9 Presenza di Eleanor") },
        { TEXT("glance"), TEXT("10 Sguardo al cassetto") } };

    FSlateFontInfo Font(int32 Size, bool bBold = false) { return FCoreStyle::GetDefaultFontStyle(bBold ? "Bold" : "Regular", Size); }

    float Percentile(TArray<float> V, float P)
    {
        if (V.IsEmpty()) return 0.f;
        V.Sort();
        return V[FMath::Clamp(FMath::FloorToInt(P * (V.Num() - 1)), 0, V.Num() - 1)];
    }
}

AMeridianPerfLab::AMeridianPerfLab()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.TickGroup = TG_PostPhysics;
}

bool AMeridianPerfLab::EnabledByCommandLine()
{
    return FParse::Param(FCommandLine::Get(), TEXT("MeridianPerfLab")) || FCommandLine::Get() && FCString::Stristr(FCommandLine::Get(), TEXT("MeridianPerfScript="));
}

void AMeridianPerfLab::BeginPlay()
{
    Super::BeginPlay();
    FParse::Value(FCommandLine::Get(), TEXT("MeridianPerfChar="), CharId);
    bObservations = FParse::Param(FCommandLine::Get(), TEXT("MeridianObservations"));
    FString Script;
    if (FParse::Value(FCommandLine::Get(), TEXT("MeridianPerfScript="), Script)) LoadScript(Script);
    UE_LOG(LogMeridianLab, Display, TEXT("Performance Lab active (character %s, script %s)"), *CharId, bScript ? *Script : TEXT("none"));
}

void AMeridianPerfLab::EndPlay(const EEndPlayReason::Type Reason)
{
    if (Panel.IsValid() && GEngine && GEngine->GameViewport) GEngine->GameViewport->RemoveViewportWidgetContent(Panel.ToSharedRef());
    if (ShotHandle.IsValid()) UGameViewportClient::OnScreenshotCaptured().Remove(ShotHandle);
    if (bBench) FinishBench();
    WriteTrace();
    Super::EndPlay(Reason);
}

// ---------------------------------------------------------------- scene setup
bool AMeridianPerfLab::Attach()
{
    if (!Director.IsValid())
        for (TActorIterator<AMeridianAIDirector> It(GetWorld()); It; ++It) { Director = *It; break; }
    AMeridianAIDirector* D = Director.Get();
    if (!D) return false;
    AMeridianNPC* N = D->Npc(CharId);
    const bool bBare = FParse::Param(FCommandLine::Get(), TEXT("MeridianNoMetaHuman"));   // benchmark baseline: no MetaHuman
    if (!N || (!N->Performer && !bBare)) return false;
    if (bAttached) return true;
    bAttached = true;
    Npc = N;
    Performer = N->Performer;
    // the room's other named points
    D->PerfFixedPoints.Add(TEXT("point"), FVector(Spot.X - 60.f, Spot.Y + 160.f, 120.f));
    for (TActorIterator<AActor> It(GetWorld()); It; ++It)
        if (It->GetName().Contains(TEXT("Door")) && !D->PerfFixedPoints.Contains(TEXT("door")))
        {
            FVector O, E;
            It->GetActorBounds(true, O, E);
            if (E.Z > 60.f) D->PerfFixedPoints.Add(TEXT("door"), O + FVector(0, 0, 30.f));
        }
    PlaceCast();
    D->BeginConversation(CharId);
    if (Performer.IsValid()) Performer->Model.bDecayToMood = false;
    FActorSpawnParameters P;
    P.Name = TEXT("MeridianPerfLabCamera");
    Camera = GetWorld()->SpawnActor<ACameraActor>(ACameraActor::StaticClass(), FTransform::Identity, P);
    Camera->GetCameraComponent()->bConstrainAspectRatio = false;
    Camera->GetCameraComponent()->PostProcessBlendWeight = 0.f;
    SetCamera(CurrentCamera);
    if (!bScript) BuildPanel();
    else if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) if (PC->GetHUD()) PC->GetHUD()->bShowHUD = false;
    if (bScript)
    {
        ShotHandle = UGameViewportClient::OnScreenshotCaptured().AddUObject(this, &AMeridianPerfLab::OnScreenshot);
    }
    Trace.Add(TEXT("time,event"));
    UE_LOG(LogMeridianLab, Display, TEXT("Lab attached to %s"), *CharId);
    return true;
}

void AMeridianPerfLab::PlaceCast()
{
    AMeridianAIDirector* D = Director.Get();
    AMeridianNPC* N = Npc.Get();
    if (!D || !N) return;
    if (AMeridianNPCController* C = Cast<AMeridianNPCController>(N->GetController()))
    {
        C->Place(Spot, SpotYaw);
        C->SetActorTickEnabled(false);   // the lab holds the character: no routine, no errands
    }
    const FVector F = FRotator(0.f, SpotYaw, 0.f).Vector();
    if (ACharacter* Pl = Cast<ACharacter>(UGameplayStatics::GetPlayerPawn(this, 0)))
    {
        const FVector2D At = Spot + FVector2D(F.X, F.Y) * 130.f;
        Pl->TeleportTo(FVector(At, Pl->GetActorLocation().Z), FRotator(0.f, SpotYaw + 180.f, 0.f), false, true);
        if (APlayerController* PC = Cast<APlayerController>(Pl->GetController())) PC->SetControlRotation(FRotator(-2.f, SpotYaw + 180.f, 0.f));
    }
    // Eleanor starts out of the scene; scenario 9 brings her in
    if (AMeridianNPC* E = D->Npc(TEXT("eleanor")))
        if (AMeridianNPCController* C = Cast<AMeridianNPCController>(E->GetController()))
        {
            C->Place(FVector2D(-240.f, 190.f), 0.f);
            C->SetActorTickEnabled(false);
        }
}

void AMeridianPerfLab::SetCamera(const FString& Name)
{
    CurrentCamera = Name;
    APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
    AMeridianNPC* N = Npc.Get();
    if (!PC || !N || !Camera) return;
    const bool bPlayerView = Name == TEXT("detective") || Name == TEXT("free");
    bFreeCamera = Name == TEXT("free");
    PC->SetIgnoreMoveInput(!bFreeCamera);
    PC->SetIgnoreLookInput(!bFreeCamera);
    if (bPlayerView)
    {
        PlaceCast();
        PC->SetViewTarget(PC->GetPawn());
        return;
    }
    const FRotator Facing(0.f, SpotYaw, 0.f);
    const FVector F = Facing.Vector(), R = FRotationMatrix(Facing).GetUnitAxis(EAxis::Y);
    const float FeetZ = N->GetActorLocation().Z - N->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
    const FVector Eye = FVector(Spot, FeetZ + 168.f);
    FVector Pos, Look;
    FovBase = 40.f;
    if (Name == TEXT("close")) { Pos = Eye + F * 66.f + FVector(0, 0, 1.f); Look = Eye - FVector(0, 0, 4.f); FovBase = 30.f; }
    else if (Name == TEXT("three_quarter")) { Pos = Eye + (F * 0.82f - R * 0.57f) * 105.f; Look = Eye - FVector(0, 0, 8.f); }
    else if (Name == TEXT("side")) { Pos = Eye - R * 110.f + F * 8.f; Look = Eye - FVector(0, 0, 8.f); }
    else if (Name == TEXT("half")) { Look = FVector(Spot, FeetZ + 124.f); Pos = Look + F * 300.f + FVector(0, 0, 18.f); }
    else if (Name == TEXT("hands")) { Look = FVector(Spot, FeetZ + 100.f); Pos = Look + F * 125.f + FVector(0, 0, 12.f); FovBase = 44.f; }
    else if (Name == TEXT("body_side")) { Look = FVector(Spot, FeetZ + 100.f); Pos = Look + FRotator(0.f, 90.f, 0.f).RotateVector(F) * 260.f + FVector(0, 0, 10.f); FovBase = 50.f; }
    else if (Name == TEXT("full")) { Look = FVector(Spot, FeetZ + 92.f); Pos = Look + F * 400.f + FVector(0, 0, 40.f); FovBase = 48.f; }
    else { Pos = Eye + F * 100.f + FVector(0, 0, 2.f); Look = Eye - FVector(0, 0, 9.f); CurrentCamera = TEXT("front"); }
    if (Orbit != 0.f) Pos = Look + FRotator(0.f, Orbit, 0.f).RotateVector(Pos - Look);
    Camera->SetActorLocationAndRotation(Pos, (Look - Pos).Rotation());
    Camera->GetCameraComponent()->SetFieldOfView(FovBase * Fov / 40.f);
    PC->SetViewTarget(Camera);
}

void AMeridianPerfLab::Zoom(float Delta)
{
    Fov = FMath::Clamp(Fov + Delta, 12.f, 70.f);
    if (Camera) Camera->GetCameraComponent()->SetFieldOfView(FovBase * Fov / 40.f);
}

// ---------------------------------------------------------------- scenarios and presets
void AMeridianPerfLab::ApplyPreset(const FString& Id)
{
    if (UMeridianPerformer* P = Performer.Get()) P->Model.ApplyPreset(Id);
    Trace.Add(FString::Printf(TEXT("%.3f,preset %s"), Performer.IsValid() ? Performer->Model.Clock : 0.0, *Id));
}

void AMeridianPerfLab::Scenario(const FString& Id)
{
    AMeridianAIDirector* D = Director.Get();
    UMeridianPerformer* P = Performer.Get();
    if (!D || !P) return;
    FPerfModel& M = P->Model;
    Trace.Add(FString::Printf(TEXT("%.3f,scenario %s"), M.Clock, *Id));
    if (D->Talking != CharId) D->BeginConversation(CharId);
    // Questions go through the real Director path: intent classification, knowledge, the model's answer (or the
    // offline fallback with -MeridianNoLLM). The performance reacts to the classified line, never to the scenario id.
    if (Id == TEXT("neutral")) D->Ask(TEXT("Buongiorno, Whitmore. Com'è andata la serata di ieri?"));
    else if (Id == TEXT("compliment")) D->Ask(TEXT("Devo farvi i complimenti, Whitmore: la casa è tenuta in modo impeccabile."));
    else if (Id == TEXT("insult")) D->Ask(TEXT("Siete un idiota, Whitmore. Uno stupido maggiordomo."));
    else if (Id == TEXT("accusation")) D->Ask(TEXT("Siete stato voi, ammettetelo. L'avete ucciso voi."));
    else if (Id == TEXT("secret") || Id == TEXT("glance")) D->Ask(TEXT("Sapete dove si trova la lettera?"));
    else if (Id == TEXT("evidence"))
    {
        // the detective holds the letter (lab shortcut: the item is put in the inventory, the prop is hidden)
        D->Inventory.AddUnique(TEXT("letter"));
        if (const TWeakObjectPtr<AStaticMeshActor>* L = D->PropActors.Find(TEXT("letter"))) if (L->IsValid()) (*L)->SetActorHiddenInGame(true);
        D->Ask(TEXT("Riconoscete questa lettera, Whitmore? L'ho trovata nel cassetto della scrivania."));
    }
    else if (Id == TEXT("lie")) D->Ask(TEXT("Siete entrato nello studio, ieri notte?"));
    else if (Id == TEXT("confession"))
    {
        // confession: the internal state of a character who gives in (no model needed for the performance)
        FPerfModel::FStimulus S;
        S.Kind = TEXT("confession");
        S.Pressure = 0.9f; S.Personal = 1.f;
        S.Push[Sadness] = 0.55f; S.Push[Embarrassment] = 0.45f; S.Push[Anxiety] = 0.2f;
        S.Reason = TEXT("lab: gives in and confesses");
        M.React(S);
        M.Want = FPerfEmotions();
        M.Schedule({ TEXT("SILENT_EXHALE"), FString(), TEXT("confession: lets go"), 1.6f, -1.f, 0.8f });
        M.Schedule({ TEXT("LOOK_AT"), TEXT("floor"), TEXT("confession: cannot hold the gaze"), 2.0f, 0.f, 1.f });
        M.Schedule({ TEXT("RELIEF"), FString(), TEXT("confession: relief after saying it"), 6.0f, 3.5f, 0.45f });
        M.Schedule({ TEXT("LOOK_AT"), TEXT("detective"), TEXT("confession: looks up again"), 7.5f, 0.f, 1.f });
    }
    else if (Id == TEXT("eleanor"))
    {
        if (AMeridianNPC* E = D->Npc(TEXT("eleanor")))
            if (AMeridianNPCController* C = Cast<AMeridianNPCController>(E->GetController()))
            {
                const FRotator Facing(0.f, SpotYaw, 0.f);
                const FVector F = Facing.Vector(), R = FRotationMatrix(Facing).GetUnitAxis(EAxis::Y);
                const FVector At = FVector(Spot, 0.f) + F * 110.f + R * 150.f;
                C->Place(FVector2D(At), (FVector(Spot, 0.f) - At).Rotation().Yaw);
            }
    }
    else if (Id == TEXT("eleanor_away"))
    {
        if (AMeridianNPC* E = D->Npc(TEXT("eleanor")))
            if (AMeridianNPCController* C = Cast<AMeridianNPCController>(E->GetController())) C->Place(FVector2D(-240.f, 190.f), 0.f);
    }
}

FString AMeridianPerfLab::DescribeState() const
{
    const UMeridianPerformer* P = Performer.Get();
    if (!P) return TEXT("In attesa del personaggio…");
    const FPerfModel& M = P->Model;
    auto Emos = [](const FPerfEmotions& E)
    {
        FString S;
        for (int32 i = 0; i < Num; ++i) if (E[i] >= 0.05f) S += FString::Printf(TEXT("%s %.2f  "), EmoLabel[i], E[i]);
        return S.IsEmpty() ? FString(TEXT("—")) : S;
    };
    auto Names = [](const TArray<FPerfActive>& A)
    {
        FString S;
        for (const FPerfActive& X : A) S += FString::Printf(TEXT("%s %.2f  "), *X.Id, X.Intensity * X.Weight());
        return S.IsEmpty() ? FString(TEXT("—")) : S;
    };
    const double Since = M.LastReactionTime < 0.0 ? -1.0 : M.Clock - M.LastReactionTime;
    return FString::Printf(
        TEXT("Preset: %s    Telecamera: %s    FOV %.0f\n")
        TEXT("Provata:  %s\nMostrata: %s\nVisibile: %s\n")
        TEXT("Autocontrollo %.2f (profilo %.2f)   Pressione %.2f   Espressività %.2f\n")
        TEXT("Espressioni: %s\nMicro: %s\nGesti: %s\n")
        TEXT("Sguardo: %s  (%s)  occhi %.0f°/%.0f°\n")
        TEXT("Ultima reazione: %s  (%.1f s fa)\n")
        TEXT("Battiti %.0f/min   ammiccamenti %d   fughe %d   sguardi %d\n")
        TEXT("Performer %.3f ms   %s"),
        M.Preset.IsEmpty() ? TEXT("—") : *M.Preset, *CurrentCamera, Fov,
        *Emos(M.Felt), *Emos(M.Want), *Emos(M.Visible),
        M.Control, M.Profile.SelfControl, M.Pressure, M.Profile.Expressiveness,
        *Names(M.ActiveExpressions), *Names(M.ActiveMicros), *Names(M.ActiveGestures),
        *M.GazeTarget, *M.GazeReason, M.EyeYaw, M.EyePitch,
        M.LastReason.IsEmpty() ? TEXT("—") : *M.LastReason, Since,
        M.BlinkRate, M.Blinks, M.Leaks, M.Glances,
        P->LastTickMs, M.bAutonomous ? TEXT("autonomo") : TEXT("manuale"));
}

TSharedPtr<FJsonObject> AMeridianPerfLab::StateJson() const
{
    TSharedPtr<FJsonObject> O = MakeShared<FJsonObject>();
    const UMeridianPerformer* P = Performer.Get();
    if (!P) return O;
    const FPerfModel& M = P->Model;
    O->SetStringField(TEXT("schema"), TEXT("meridian.perf.lab_state/1"));
    O->SetStringField(TEXT("character_id"), CharId);
    O->SetStringField(TEXT("preset"), M.Preset);
    O->SetObjectField(TEXT("felt"), M.Target.Write());
    O->SetObjectField(TEXT("shown"), M.Want.Write());
    O->SetObjectField(TEXT("behaviour_profile"), M.Profile.Write());
    O->SetNumberField(TEXT("transition_speed"), M.TransitionSpeed);
    O->SetBoolField(TEXT("autonomous"), M.bAutonomous);
    TArray<TSharedPtr<FJsonValue>> Held;
    for (const FPerfActive& A : M.ActiveExpressions)
        if (A.bHeld)
        {
            TSharedPtr<FJsonObject> H = MakeShared<FJsonObject>();
            H->SetStringField(TEXT("id"), A.Id);
            H->SetNumberField(TEXT("intensity"), A.Intensity);
            Held.Add(MakeShared<FJsonValueObject>(H));
        }
    O->SetArrayField(TEXT("hold"), Held);
    return O;
}

void AMeridianPerfLab::ApplyStateJson(const TSharedPtr<FJsonObject>& O)
{
    UMeridianPerformer* P = Performer.Get();
    if (!P || !O) return;
    FPerfModel& M = P->Model;
    M.ResetNeutral();
    const TSharedPtr<FJsonObject>* X;
    if (O->TryGetObjectField(TEXT("behaviour_profile"), X)) M.Profile.Read(*X);
    if (O->TryGetObjectField(TEXT("felt"), X)) M.Target.Read(*X);
    if (O->TryGetObjectField(TEXT("shown"), X)) M.Want.Read(*X);
    M.TransitionSpeed = (float)MeridianJson::Num(O, TEXT("transition_speed"), 1.0);
    M.bAutonomous = MeridianJson::Bool(O, TEXT("autonomous"), true);
    M.Preset = MeridianJson::Str(O, TEXT("preset"), TEXT("custom"));
    for (const TSharedPtr<FJsonObject>& H : MeridianJson::Objects(O, TEXT("hold")))
        M.PlayExpression(MeridianJson::Str(H, TEXT("id")), (float)MeridianJson::Num(H, TEXT("intensity"), 0.5), -1.f, TEXT("imported"), true);
    // a performance sequence (Agent Studio format), alone or inside a lab export: played from now
    TSharedPtr<FJsonObject> Seq = O;
    const TSharedPtr<FJsonObject>* Inner;
    if (O->TryGetObjectField(TEXT("sequence"), Inner)) Seq = *Inner;
    for (const TSharedPtr<FJsonObject>& A : MeridianJson::Objects(Seq, TEXT("performance")))
    {
        const float Delay = (float)MeridianJson::Num(A, TEXT("delay"), 0.0);
        M.Schedule({ MeridianJson::Str(A, TEXT("action")), MeridianJson::Str(A, TEXT("target")), TEXT("imported sequence"),
                     Delay, (float)MeridianJson::Num(A, TEXT("duration"), -1.0), (float)MeridianJson::Num(A, TEXT("intensity"), 0.8) });
    }
}

void AMeridianPerfLab::SavePreset()
{
    const FString F = FPaths::ProjectSavedDir() / TEXT("PerfLab") / TEXT("lab_preset.json");
    MeridianJson::Save(StateJson().ToSharedRef(), F);
    UE_LOG(LogMeridianLab, Display, TEXT("Preset saved: %s"), *F);
}

void AMeridianPerfLab::ExportJson()
{
    UMeridianPerformer* P = Performer.Get();
    if (!P) return;
    TSharedPtr<FJsonObject> O = StateJson();
    O->SetObjectField(TEXT("sequence"), P->Model.ExportSequence(CharId, FMath::Max(0.0, P->Model.Clock - 60.0)));
    const FString F = FPaths::ProjectSavedDir() / TEXT("PerfLab") / FString::Printf(TEXT("export_%s.json"), *FDateTime::Now().ToString(TEXT("%Y%m%d_%H%M%S")));
    MeridianJson::Save(O.ToSharedRef(), F);
    UE_LOG(LogMeridianLab, Display, TEXT("Exported: %s"), *F);
}

void AMeridianPerfLab::ImportJson()
{
    const FString F = FPaths::ProjectSavedDir() / TEXT("PerfLab") / TEXT("import.json");
    const FString G = FPaths::ProjectSavedDir() / TEXT("PerfLab") / TEXT("lab_preset.json");
    TSharedPtr<FJsonObject> O = MeridianJson::Load(F);
    if (!O) O = MeridianJson::Load(G);
    if (O) ApplyStateJson(O);
    UE_LOG(LogMeridianLab, Display, TEXT("Import %s"), O ? TEXT("done") : TEXT("failed: no Saved/PerfLab/import.json or lab_preset.json"));
}

void AMeridianPerfLab::ReloadData()
{
    UMeridianPerformer::ReloadLibrary();
    if (UMeridianPerformer* P = Performer.Get())
    {
        const FPerfProfile* Prof = UMeridianPerformer::Library().Profiles.Find(CharId);
        P->Model.Init(&UMeridianPerformer::Library(), Prof ? *Prof : P->Model.BaseProfile, 1905);
    }
    if (bPanel) { TogglePanel(); BuildPanel(); }
}

// ---------------------------------------------------------------- development panel
void AMeridianPerfLab::BuildPanel()
{
    if (!GEngine || !GEngine->GameViewport) return;
    if (Panel.IsValid()) GEngine->GameViewport->RemoveViewportWidgetContent(Panel.ToSharedRef());
    const FPerfLibrary& Lib = UMeridianPerformer::Library();
    TWeakObjectPtr<AMeridianPerfLab> Self(this);

    auto Button = [Self](const FString& Label, TFunction<void()> Do) -> TSharedRef<SWidget>
    {
        return SNew(SBox).Padding(1.f)
            [
                SNew(SButton).ContentPadding(FMargin(4.f, 1.f))
                .OnClicked_Lambda([Self, Do]() { if (Self.IsValid()) Do(); return FReply::Handled(); })
                [ SNew(STextBlock).Text(FText::FromString(Label)).Font(Font(8)) ]
            ];
    };
    auto Header = [](const FString& T) -> TSharedRef<SWidget>
    {
        return SNew(SBox).Padding(FMargin(0.f, 6.f, 0.f, 2.f))[ SNew(STextBlock).Text(FText::FromString(T)).Font(Font(10, true)).ColorAndOpacity(FLinearColor(0.95f, 0.82f, 0.55f)) ];
    };
    auto Slider = [Self](const FString& Label, TFunction<float()> Get, TFunction<void(float)> Set) -> TSharedRef<SWidget>
    {
        return SNew(SHorizontalBox)
            + SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[ SNew(SBox).WidthOverride(118.f)[ SNew(STextBlock).Text(FText::FromString(Label)).Font(Font(8)) ] ]
            + SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)
            [
                SNew(SSlider).Value_Lambda([Self, Get]() { return Self.IsValid() ? Get() : 0.f; })
                .OnValueChanged_Lambda([Self, Set](float V) { if (Self.IsValid()) Set(V); })
            ]
            + SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
            [ SNew(SBox).WidthOverride(34.f)[ SNew(STextBlock).Text_Lambda([Self, Get]() { return FText::FromString(Self.IsValid() ? FString::Printf(TEXT("%.2f"), Get()) : FString()); }).Font(Font(8)) ] ];
    };
    auto Model = [Self]() -> FPerfModel* { return Self.IsValid() && Self->Performer.IsValid() ? &Self->Performer->Model : nullptr; };

    TSharedRef<SVerticalBox> Box = SNew(SVerticalBox);
    Box->AddSlot().AutoHeight()[ SNew(STextBlock).Text(FText::FromString(TEXT("Meridian Performance Lab — F6 chiude, PagSu/PagGiù telecamera, +/- zoom"))).Font(Font(9, true)) ];
    Box->AddSlot().AutoHeight()[ SNew(STextBlock).Text_Lambda([Self]() { return FText::FromString(Self.IsValid() ? Self->DescribeState() : FString()); }).Font(Font(8)).AutoWrapText(true) ];

    // cameras
    Box->AddSlot().AutoHeight()[ Header(TEXT("Telecamere")) ];
    {
        TSharedRef<SWrapBox> W = SNew(SWrapBox).UseAllottedSize(true);
        for (int32 i = 0; i < UE_ARRAY_COUNT(Cameras); ++i)
        {
            const FString C = Cameras[i];
            W->AddSlot()[ Button(CameraLabel[i], [Self, C]() { Self->SetCamera(C); }) ];
        }
        W->AddSlot()[ Button(TEXT("Zoom +"), [Self]() { Self->Zoom(-4.f); }) ];
        W->AddSlot()[ Button(TEXT("Zoom −"), [Self]() { Self->Zoom(4.f); }) ];
        W->AddSlot()[ Button(TEXT("Ruota ◄"), [Self]() { Self->Orbit -= 15.f; Self->SetCamera(Self->CurrentCamera); }) ];
        W->AddSlot()[ Button(TEXT("Ruota ►"), [Self]() { Self->Orbit += 15.f; Self->SetCamera(Self->CurrentCamera); }) ];
        Box->AddSlot().AutoHeight()[ W ];
    }

    // emotions (felt or shown)
    Box->AddSlot().AutoHeight()
    [
        SNew(SHorizontalBox)
        + SHorizontalBox::Slot().AutoWidth()[ Header(TEXT("Emozioni")) ]
        + SHorizontalBox::Slot().AutoWidth().Padding(12.f, 6.f, 0.f, 0.f)
        [
            SNew(SCheckBox).IsChecked_Lambda([Self]() { return Self.IsValid() && Self->bEditShown ? ECheckBoxState::Checked : ECheckBoxState::Unchecked; })
            .OnCheckStateChanged_Lambda([Self](ECheckBoxState S) { if (Self.IsValid()) Self->bEditShown = S == ECheckBoxState::Checked; })
            [ SNew(STextBlock).Text(FText::FromString(TEXT("modifica l'emozione mostrata (non quella provata)"))).Font(Font(8)) ]
        ]
    ];
    for (int32 i = 0; i < Num; ++i)
        Box->AddSlot().AutoHeight()
        [
            Slider(EmoLabel[i],
                [Self, Model, i]() { FPerfModel* M = Model(); return M ? (Self->bEditShown ? M->Want[i] : M->Target[i]) : 0.f; },
                [Self, Model, i](float V) { if (FPerfModel* M = Model()) { if (Self->bEditShown) M->Want[i] = V; else M->SetFelt(i, V); M->Preset = TEXT("custom"); } })
        ];

    Box->AddSlot().AutoHeight()[ Header(TEXT("Profilo comportamentale")) ];
    struct FProf { const TCHAR* L; float FPerfProfile::* F; };
    const FProf Profs[] = {
        { TEXT("Autocontrollo"), &FPerfProfile::SelfControl }, { TEXT("Espressività"), &FPerfProfile::Expressiveness },
        { TEXT("Contatto visivo"), &FPerfProfile::EyeContact }, { TEXT("Frequenza gesti"), &FPerfProfile::GestureFrequency },
        { TEXT("Frequenza ammiccamento"), &FPerfProfile::BlinkFrequency }, { TEXT("Ansia di base"), &FPerfProfile::BaselineAnxiety },
        { TEXT("Soppressione emotiva"), &FPerfProfile::EmotionalSuppression }, { TEXT("Abilità a mentire"), &FPerfProfile::DeceptionSkill },
        { TEXT("Recitazione"), &FPerfProfile::ActingSkill }, { TEXT("Impulsività"), &FPerfProfile::Impulsiveness },
        { TEXT("Sensibilità pressione"), &FPerfProfile::PressureSensitivity } };
    for (const FProf& Pr : Profs)
    {
        float FPerfProfile::* Field = Pr.F;
        Box->AddSlot().AutoHeight()
        [
            Slider(Pr.L, [Model, Field]() { FPerfModel* M = Model(); return M ? M->Profile.*Field : 0.f; },
                         [Model, Field](float V) { if (FPerfModel* M = Model()) M->Profile.*Field = V; })
        ];
    }
    Box->AddSlot().AutoHeight()
    [
        Slider(TEXT("Velocità transizioni"), [Model]() { FPerfModel* M = Model(); return M ? M->TransitionSpeed / 3.f : 0.f; },
                                              [Model](float V) { if (FPerfModel* M = Model()) M->TransitionSpeed = FMath::Max(0.1f, V * 3.f); })
    ];

    // actions
    Box->AddSlot().AutoHeight()[ Header(TEXT("Controllo")) ];
    {
        TSharedRef<SWrapBox> W = SNew(SWrapBox).UseAllottedSize(true);
        W->AddSlot()[ Button(TEXT("Reset neutro"), [Model]() { if (FPerfModel* M = Model()) { M->ResetNeutral(); M->Profile = M->BaseProfile; } }) ];
        W->AddSlot()[ Button(TEXT("Autonomo on/off"), [Model]() { if (FPerfModel* M = Model()) M->bAutonomous = !M->bAutonomous; }) ];
        W->AddSlot()[ Button(TEXT("Salva preset"), [Self]() { Self->SavePreset(); }) ];
        W->AddSlot()[ Button(TEXT("Carica preset"), [Self]() { Self->ImportJson(); }) ];
        W->AddSlot()[ Button(TEXT("Esporta JSON"), [Self]() { Self->ExportJson(); }) ];
        W->AddSlot()[ Button(TEXT("Importa JSON"), [Self]() { Self->ImportJson(); }) ];
        W->AddSlot()[ Button(TEXT("Ricarica dati"), [Self]() { Self->ReloadData(); }) ];
        W->AddSlot()[ Button(TEXT("Osservazioni on/off"), [Self]() { Self->bObservations = !Self->bObservations; if (Self->Director.IsValid()) Self->Director->bPerfObservations = Self->bObservations; }) ];
        W->AddSlot()[ Button(TEXT("Allontana Eleanor"), [Self]() { Self->Scenario(TEXT("eleanor_away")); }) ];
        Box->AddSlot().AutoHeight()[ W ];
    }
    auto Group = [&](const FString& Title, const TArray<FString>& Ids, TFunction<FString(const FString&)> Label, TFunction<void(const FString&)> Do)
    {
        Box->AddSlot().AutoHeight()[ Header(Title) ];
        TSharedRef<SWrapBox> W = SNew(SWrapBox).UseAllottedSize(true);
        for (const FString& Id : Ids) W->AddSlot()[ Button(Label(Id), [Do, Id]() { Do(Id); }) ];
        Box->AddSlot().AutoHeight()[ W ];
    };
    Group(TEXT("Scenari di test"), [] { TArray<FString> A; for (const FScenarioDef& S : Scenarios) A.Add(S.Id); return A; }(),
          [](const FString& Id) { for (const FScenarioDef& S : Scenarios) if (Id == S.Id) return FString(S.Label); return Id; },
          [Self](const FString& Id) { Self->Scenario(Id); });
    Group(TEXT("Preset emotivi"), Lib.PresetOrder, [&Lib](const FString& Id) { return Lib.Presets[Id].Label.IsEmpty() ? Id : Lib.Presets[Id].Label; },
          [Self](const FString& Id) { Self->ApplyPreset(Id); });
    Group(TEXT("Espressioni"), Lib.ExpressionOrder, [](const FString& Id) { return Id; },
          [Model](const FString& Id) { if (FPerfModel* M = Model()) M->PlayExpression(Id, 0.8f, -1.f, TEXT("lab")); });
    Group(TEXT("Micro-espressioni"), Lib.MicroOrder, [](const FString& Id) { return Id; },
          [Model](const FString& Id) { if (FPerfModel* M = Model()) M->PlayMicro(Id, 0.8f, -1.f, 0, TEXT("lab")); });
    Group(TEXT("Gesti"), Lib.GestureOrder, [&Lib](const FString& Id) { return Lib.Gestures[Id].Status == TEXT("missing") ? Id + TEXT(" (mancante)") : Id; },
          [Model](const FString& Id) { if (FPerfModel* M = Model()) M->PlayGesture(Id, 1.f, -1.f, TEXT("lab")); });
    {
        TArray<FString> G;
        for (const TCHAR* T : GazeTargets) G.Add(T);
        Group(TEXT("Sguardo: guarda"), G, [](const FString& Id) { return Id; },
              [Model](const FString& Id) { if (FPerfModel* M = Model()) M->LookAt(Id, TEXT("lab: look at ") + Id); });
        Group(TEXT("Sguardo: occhiata breve"), G, [](const FString& Id) { return Id; },
              [Model](const FString& Id) { if (FPerfModel* M = Model()) M->Glance(Id, 0.f, 0.6f, 0.15f, TEXT("lab: glance at ") + Id); });
    }

    Panel = SNew(SHorizontalBox).Visibility(EVisibility::SelfHitTestInvisible)
        + SHorizontalBox::Slot().FillWidth(1.f)[ SNew(SSpacer).Visibility(EVisibility::HitTestInvisible) ]
        + SHorizontalBox::Slot().AutoWidth()
        [
            SNew(SBox).WidthOverride(470.f)
            [
                SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("GenericWhiteBox")).BorderBackgroundColor(FLinearColor(0.02f, 0.02f, 0.025f, 0.86f)).Padding(8.f)
                [ SNew(SScrollBox) + SScrollBox::Slot()[ Box ] ]
            ]
        ];
    GEngine->GameViewport->AddViewportWidgetContent(Panel.ToSharedRef(), 50);
    bPanel = true;
    if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0))
    {
        FInputModeGameAndUI Mode;
        Mode.SetHideCursorDuringCapture(false);
        Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
        PC->SetInputMode(Mode);
        PC->bShowMouseCursor = true;
    }
}

void AMeridianPerfLab::TogglePanel()
{
    if (bPanel)
    {
        if (Panel.IsValid() && GEngine && GEngine->GameViewport) GEngine->GameViewport->RemoveViewportWidgetContent(Panel.ToSharedRef());
        Panel.Reset();
        bPanel = false;
        if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0))
        {
            PC->SetInputMode(FInputModeGameOnly());
            PC->bShowMouseCursor = false;
        }
    }
    else BuildPanel();
}

// ---------------------------------------------------------------- tick
void AMeridianPerfLab::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (!bAttached)
    {
        TimeSinceAttach += DeltaSeconds;
        if (!Attach() && TimeSinceAttach > 20.f && bScript)
        {
            UE_LOG(LogMeridianLab, Error, TEXT("Lab: character %s has no MetaHuman performer"), *CharId);
            UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false);
        }
        return;
    }
    if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0))
    {
        if (!bScript && PC->WasInputKeyJustPressed(EKeys::F6)) TogglePanel();
        int32 Cur = 0;
        for (int32 i = 0; i < UE_ARRAY_COUNT(Cameras); ++i) if (CurrentCamera == Cameras[i]) Cur = i;
        if (PC->WasInputKeyJustPressed(EKeys::PageDown)) SetCamera(Cameras[(Cur + 1) % UE_ARRAY_COUNT(Cameras)]);
        if (PC->WasInputKeyJustPressed(EKeys::PageUp)) SetCamera(Cameras[(Cur + UE_ARRAY_COUNT(Cameras) - 1) % UE_ARRAY_COUNT(Cameras)]);
        if (PC->WasInputKeyJustPressed(EKeys::Add) || PC->WasInputKeyJustPressed(EKeys::Equals)) Zoom(-4.f);
        if (PC->WasInputKeyJustPressed(EKeys::Subtract) || PC->WasInputKeyJustPressed(EKeys::Hyphen)) Zoom(4.f);
    }
    // the model's visible events go to the trace (tests and the report)
    if (UMeridianPerformer* P = Performer.Get())
    {
        static int32 LastEvent = 0;
        const TArray<TPair<double, FString>>& E = P->Model.Events;
        if (LastEvent > E.Num()) LastEvent = 0;
        for (; LastEvent < E.Num(); ++LastEvent) Trace.Add(FString::Printf(TEXT("%.3f,%s"), E[LastEvent].Key, *E[LastEvent].Value));
    }
    if (bBench)
    {
        BenchFrames.Add(DeltaSeconds * 1000.f);
        BenchGame.Add(FPlatformTime::ToMilliseconds(GGameThreadTime));
        BenchGpu.Add(FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles(0)));
        float Perf = 0.f;
        for (TObjectIterator<UMeridianPerformer> It; It; ++It) if (It->GetWorld() == GetWorld()) Perf += It->LastTickMs;
        BenchPerf.Add(Perf);
    }
    if (bRecording && !bShotInFlight)
    {
        bShotInFlight = true;
        FrameTimes.Add(FString::Printf(TEXT("%d,%.4f"), FrameTimes.Num() - 1, GetWorld()->GetTimeSeconds()));
        FScreenshotRequest::RequestScreenshot(FString(), false, false);
    }
    if (bScript) TickScript(DeltaSeconds);
}

// ---------------------------------------------------------------- scripted runs (screenshots, frames, benchmarks)
void AMeridianPerfLab::LoadScript(const FString& File)
{
    TSharedPtr<FJsonObject> O = MeridianJson::Load(File);
    if (!O) { UE_LOG(LogMeridianLab, Error, TEXT("Lab script %s not readable"), *File); return; }
    Steps = MeridianJson::Objects(O, TEXT("steps"));
    Tag = MeridianJson::Str(O, TEXT("tag"), FPaths::GetBaseFilename(File));
    Warmup = (float)MeridianJson::Num(O, TEXT("warmup"), 8.0);
    CharId = MeridianJson::Str(O, TEXT("character"), CharId);
    CurrentCamera = MeridianJson::Str(O, TEXT("camera"), CurrentCamera);
    OutDir = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("PerfLab") / Tag);
    IFileManager::Get().MakeDirectory(*OutDir, true);
    bScript = true;
    ScriptClock = -Warmup;
}

void AMeridianPerfLab::TickScript(float DeltaSeconds)
{
    if (bShotInFlight && !bRecording) return;   // a still is being written: hold the script
    ScriptClock += DeltaSeconds;
    while (StepIndex < Steps.Num())
    {
        const TSharedPtr<FJsonObject>& S = Steps[StepIndex];
        const float Wait = (float)MeridianJson::Num(S, TEXT("after"), 0.0);
        if (ScriptClock < Wait) return;
        ScriptClock = 0.f;
        ++StepIndex;
        RunStep(S);
        if (bShotInFlight && !bRecording) return;
    }
    if (bQuitWhenDone && StepIndex >= Steps.Num() && !bShotInFlight)
    {
        if (bBench) FinishBench();
        WriteTrace();
        UE_LOG(LogMeridianLab, Display, TEXT("Lab script finished"));
        bQuitWhenDone = false;
        UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false);
    }
}

void AMeridianPerfLab::RunStep(const TSharedPtr<FJsonObject>& S)
{
    const FString Do = MeridianJson::Str(S, TEXT("do"));
    const FString Id = MeridianJson::Str(S, TEXT("id"));
    const float I = (float)MeridianJson::Num(S, TEXT("intensity"), 0.8);
    FPerfModel Dummy;
    FPerfModel* M = Performer.IsValid() ? &Performer->Model : &Dummy;
    if (!Performer.IsValid() && !(Do == TEXT("camera") || Do.StartsWith(TEXT("bench")) || Do == TEXT("hud") || Do == TEXT("shot") || Do == TEXT("quit") || Do == TEXT("ask"))) return;
    Trace.Add(FString::Printf(TEXT("%.3f,step %s %s"), M->Clock, *Do, *Id));
    UE_LOG(LogMeridianLab, Log, TEXT("step %d: %s %s"), StepIndex, *Do, *Id);
    if (Do == TEXT("camera")) { Orbit = (float)MeridianJson::Num(S, TEXT("orbit"), 0.0); Fov = (float)MeridianJson::Num(S, TEXT("fov"), 40.0); SetCamera(Id); }
    else if (Do == TEXT("preset")) ApplyPreset(Id);
    else if (Do == TEXT("reset")) { M->ResetNeutral(); M->Profile = M->BaseProfile; }
    else if (Do == TEXT("expr")) M->PlayExpression(Id, I, (float)MeridianJson::Num(S, TEXT("duration"), -1.0), TEXT("script"), MeridianJson::Bool(S, TEXT("hold"), false));
    else if (Do == TEXT("stop_expr")) M->StopExpression(Id);
    else if (Do == TEXT("micro")) M->PlayMicro(Id, I, (float)MeridianJson::Num(S, TEXT("ms"), -1.0), 0, TEXT("script"));
    else if (Do == TEXT("gesture")) M->PlayGesture(Id, I, (float)MeridianJson::Num(S, TEXT("duration"), -1.0), TEXT("script"));
    else if (Do == TEXT("look")) M->LookAt(Id, TEXT("script"));
    else if (Do == TEXT("glance")) M->Glance(Id, 0.f, (float)MeridianJson::Num(S, TEXT("duration"), 0.6), 0.15f, TEXT("script"));
    else if (Do == TEXT("felt") || Do == TEXT("shown"))
    {
        const TSharedPtr<FJsonObject>* E;
        if (S->TryGetObjectField(TEXT("emotions"), E)) { if (Do == TEXT("felt")) M->Target.Read(*E); else M->Want.Read(*E); }
    }
    else if (Do == TEXT("profile"))
    {
        const TSharedPtr<FJsonObject>* E;
        if (S->TryGetObjectField(TEXT("values"), E)) M->Profile.Read(*E);
    }
    else if (Do == TEXT("probe"))
    {
        UMeridianPerformer* P = Performer.Get();
        USkeletalMeshComponent* B = P ? P->Body.Get() : nullptr;
        if (B && P->GetOwner())
        {
            const FTransform A = P->GetOwner()->GetActorTransform();
            UE_LOG(LogMeridianLab, Display, TEXT("probe %s: body rel %s  c2a %s"), *Id, *B->GetRelativeRotation().ToString(), *P->ComponentToActor.Rotator().ToString());
            {
                // where the head actually points, relative to the pelvis (the anatomical check)
                const FVector HeadFwd = B->GetSocketQuaternion(TEXT("head")).RotateVector(FVector(0, 1, 0));   // MH head bone: +Y is the face direction
                const FVector PelvisFwd = B->GetSocketQuaternion(TEXT("pelvis")).RotateVector(FVector(0, 1, 0));
                const float HeadW = FMath::RadiansToDegrees(FMath::Atan2(HeadFwd.Y, HeadFwd.X)), PelvW = FMath::RadiansToDegrees(FMath::Atan2(PelvisFwd.Y, PelvisFwd.X));
                UE_LOG(LogMeridianLab, Display, TEXT("probe %s: frame head yaw %.1f torso yaw %.1f eye yaw %.1f gaze %s (%s) | head-vs-pelvis %.1f"), *Id,
                    P->Frame.HeadYaw, P->Frame.TorsoYaw, P->Model.EyeYaw, *P->Model.GazeTarget, *P->Model.GazeReason, FRotator::NormalizeAxis(HeadW - PelvW));
            }
            for (const TCHAR* Bn : { TEXT("pelvis"), TEXT("head"), TEXT("clavicle_r"), TEXT("upperarm_r"), TEXT("lowerarm_r"), TEXT("hand_r"), TEXT("upperarm_l"), TEXT("lowerarm_l"), TEXT("hand_l") })
                UE_LOG(LogMeridianLab, Display, TEXT("probe %s: %-12s actor %s"), *Id, Bn, *A.InverseTransformPosition(B->GetBoneLocation(Bn)).ToString());
        }
    }
    else if (Do == TEXT("hud")) { if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) if (PC->GetHUD()) PC->GetHUD()->bShowHUD = MeridianJson::Bool(S, TEXT("on"), true); }
    else if (Do == TEXT("autonomous")) M->bAutonomous = MeridianJson::Bool(S, TEXT("on"), true);
    else if (Do == TEXT("scenario")) Scenario(Id);
    else if (Do == TEXT("ask")) { if (Director.IsValid()) { if (Director->Talking != CharId) Director->BeginConversation(CharId); Director->Ask(MeridianJson::Str(S, TEXT("text"))); } }
    else if (Do == TEXT("new_case"))
    {
        // back to the authored initial state of the case (lab slot only), the character held in place again
        if (Director.IsValid()) { Director->ResetSlot(); PlaceCast(); Director->BeginConversation(CharId); }
        if (Performer.IsValid()) { FPerfModel& Pm = Performer->Model; Pm.ResetNeutral(); Pm.Pressure = 0.f; Pm.Felt = Pm.Target; }
    }
    else if (Do == TEXT("shot"))
    {
        PendingShots.Add(OutDir / Id + TEXT(".jpg"));
        bShotInFlight = true;
        FScreenshotRequest::RequestScreenshot(FString(), false, false);
    }
    else if (Do == TEXT("record_start")) { RecordName = Id; FrameIndex = 0; FrameTimes.Reset(); FrameTimes.Add(TEXT("frame,time")); IFileManager::Get().MakeDirectory(*(OutDir / Id), true); bRecording = true; }
    else if (Do == TEXT("record_stop"))
    {
        bRecording = false;
        FFileHelper::SaveStringToFile(FString::Join(FrameTimes, TEXT("\n")), *(OutDir / RecordName / TEXT("frames.csv")));
    }
    else if (Do == TEXT("performance")) { for (TObjectIterator<UMeridianPerformer> It; It; ++It) if (It->GetWorld() == GetWorld()) It->bPerformanceOn = MeridianJson::Bool(S, TEXT("on"), true); }
    else if (Do == TEXT("metahuman_visible"))
    {
        const bool bOn = MeridianJson::Bool(S, TEXT("on"), true);
        for (TObjectIterator<UMeridianPerformer> It; It; ++It)
            if (It->GetWorld() == GetWorld() && It->GetOwner())
            {
                It->GetOwner()->SetActorHiddenInGame(!bOn);
                TArray<USkeletalMeshComponent*> Meshes;
                It->GetOwner()->GetComponents(Meshes);
                for (USkeletalMeshComponent* Me : Meshes) Me->SetComponentTickEnabled(bOn);
                It->SetComponentTickEnabled(bOn);
            }
    }
    else if (Do == TEXT("groom"))
    {
        const bool bOn = MeridianJson::Bool(S, TEXT("on"), true);
        for (TObjectIterator<UActorComponent> It; It; ++It)
            if (It->GetWorld() == GetWorld() && It->GetClass()->GetName().Contains(TEXT("Groom")))
                if (USceneComponent* Sc = Cast<USceneComponent>(*It)) Sc->SetVisibility(bOn);
    }
    else if (Do == TEXT("lod"))
    {
        const int32 L = FMath::RoundToInt((float)MeridianJson::Num(S, TEXT("level"), 0.0));   // 0 = automatic, n = LOD n-1
        // every MetaHuman in the scene: the performer sits on the NPC, the meshes on the attached MetaHuman actor.
        // The MetaHuman LODSync component would override a forced LOD, so it is paused while a level is forced.
        int32 Count = 0;
        for (TObjectIterator<USkinnedMeshComponent> It; It; ++It)
        {
            AActor* MhActor = It->GetOwner();
            if (It->GetWorld() != GetWorld() || !MhActor || !MhActor->GetClass()->GetName().StartsWith(TEXT("BP_"))) continue;
            It->SetForcedLOD(L);
            ++Count;
            for (UActorComponent* C : MhActor->GetComponents())
                if (C && C->GetClass()->GetName().Contains(TEXT("LODSync"))) C->SetComponentTickEnabled(L == 0);
        }
        UE_LOG(LogTemp, Log, TEXT("PerfLab: forced LOD %d on %d MetaHuman meshes"), L - 1, Count);
    }
    else if (Do == TEXT("double"))
    {
        // benchmark only: a second instance of the same MetaHuman with its own performer
        UClass* Cls = LoadClass<AActor>(nullptr, *UMeridianPerformer::Library().MetaHumans.FindRef(CharId));
        const FVector At((float)MeridianJson::Num(S, TEXT("x"), 60.0), (float)MeridianJson::Num(S, TEXT("y"), 180.0), 0.f);
        if (Cls && Npc.IsValid())
        {
            const float FeetZ = Npc->GetActorLocation().Z - Npc->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
            AActor* MH = GetWorld()->SpawnActor<AActor>(Cls, FVector(At.X, At.Y, FeetZ), FRotator(0.f, (float)MeridianJson::Num(S, TEXT("yaw"), -90.0), 0.f));
            if (MH)
            {
                USkeletalMeshComponent* B = nullptr, *F = nullptr;
                TArray<USkeletalMeshComponent*> Meshes;
                MH->GetComponents(Meshes);
                for (USkeletalMeshComponent* Me : Meshes) { if (Me->GetName() == TEXT("Body")) B = Me; else if (Me->GetName() == TEXT("Face")) F = Me; }
                if (B && F)
                {
                    B->SetAnimInstanceClass(UMeridianPerfAnimInstance::StaticClass());
                    UMeridianPerformer* P = NewObject<UMeridianPerformer>(MH, TEXT("MeridianPerformer"));
                    P->RegisterComponent();
                    P->Setup(CharId, B, F, 77);
                    P->Points.Add(TEXT("detective"), Performer->Points.FindRef(TEXT("detective")));
                    P->bTalking = true;
                }
            }
        }
    }
    else if (Do == TEXT("bench_start"))
    {
        BenchName = Id;
        BenchFrames.Reset(); BenchGame.Reset(); BenchGpu.Reset(); BenchPerf.Reset();
        bBench = true;
    }
    else if (Do == TEXT("bench_stop")) FinishBench();
    else if (Do == TEXT("export")) { const FString F = OutDir / Id + TEXT(".json"); TSharedPtr<FJsonObject> O = StateJson(); O->SetObjectField(TEXT("sequence"), M->ExportSequence(CharId, 0.0)); MeridianJson::Save(O.ToSharedRef(), F); }
    else if (Do == TEXT("rest"))
    {
        // force a resting arm pose for a while: 0 arms at the sides, 1 hands clasped in front, 2 hands behind the back
        M->RestMode = FMath::RoundToInt((float)MeridianJson::Num(S, TEXT("mode"), 0.0));
        M->RestTimer = (float)MeridianJson::Num(S, TEXT("hold"), 60.0);
    }
    else if (Do == TEXT("turn_body"))
    {
        // test: Arthur turns away by n degrees while the detective stays where he is
        if (AMeridianNPC* N = Npc.Get()) N->SetActorRotation(FRotator(0.f, SpotYaw + (float)MeridianJson::Num(S, TEXT("yaw"), 0.0), 0.f));
    }
    else if (Do == TEXT("quit")) StepIndex = Steps.Num();
    else UE_LOG(LogMeridianLab, Warning, TEXT("Unknown lab step %s"), *Do);
}

void AMeridianPerfLab::OnScreenshot(int32 Width, int32 Height, const TArray<FColor>& Colors)
{
    FString File;
    bool bFrame = false;
    if (PendingShots.Num()) { File = PendingShots[0]; PendingShots.RemoveAt(0); }
    else if (bRecording) { File = OutDir / RecordName / FString::Printf(TEXT("f%05d.jpg"), FrameIndex++); bFrame = true; }
    bShotInFlight = false;
    if (File.IsEmpty()) return;
    // stills at full size, video frames at 960 px wide (smaller files, quick to write)
    const int32 Quality = bFrame ? 85 : 92;
    TArray<FColor> Px = Colors;
    int32 W = Width, H = Height;
    if (bFrame && Width > 960)
    {
        const int32 NW = 960, NH = FMath::RoundToInt(960.f * Height / Width);
        TArray<FColor> Small;
        Small.SetNumUninitialized(NW * NH);
        for (int32 y = 0; y < NH; ++y)
            for (int32 x = 0; x < NW; ++x)
            {
                const int32 sx = x * Width / NW, sy = y * Height / NH;
                Small[y * NW + x] = Colors[sy * Width + sx];
            }
        Px = MoveTemp(Small); W = NW; H = NH;
    }
    for (FColor& C : Px) C.A = 255;
    Async(EAsyncExecution::ThreadPool, [File, W, H, Quality, Px = MoveTemp(Px)]()
    {
        IImageWrapperModule& Mod = FModuleManager::LoadModuleChecked<IImageWrapperModule>(TEXT("ImageWrapper"));
        TSharedPtr<IImageWrapper> J = Mod.CreateImageWrapper(EImageFormat::JPEG);
        if (J && J->SetRaw(Px.GetData(), Px.Num() * sizeof(FColor), W, H, ERGBFormat::BGRA, 8))
            FFileHelper::SaveArrayToFile(J->GetCompressed(Quality), *File);
    });
}

void AMeridianPerfLab::FinishBench()
{
    if (!bBench) return;
    bBench = false;
    // drop the first half second (camera cut, streaming)
    const int32 Skip = FMath::Min(30, BenchFrames.Num() / 4);
    auto Trim = [Skip](TArray<float>& V) { if (V.Num() > Skip) V.RemoveAt(0, Skip); };
    Trim(BenchFrames); Trim(BenchGame); Trim(BenchGpu); Trim(BenchPerf);
    auto Avg = [](const TArray<float>& V) { float S = 0.f; for (float X : V) S += X; return V.Num() ? S / V.Num() : 0.f; };
    TSharedPtr<FJsonObject> R = MakeShared<FJsonObject>();
    R->SetStringField(TEXT("segment"), BenchName);
    R->SetNumberField(TEXT("frames"), BenchFrames.Num());
    const float AvgMs = Avg(BenchFrames);
    R->SetNumberField(TEXT("fps_avg"), AvgMs > 0.f ? 1000.f / AvgMs : 0.f);
    R->SetNumberField(TEXT("frame_ms_avg"), AvgMs);
    R->SetNumberField(TEXT("frame_ms_p95"), Percentile(BenchFrames, 0.95f));
    R->SetNumberField(TEXT("frame_ms_p99"), Percentile(BenchFrames, 0.99f));
    R->SetNumberField(TEXT("game_thread_ms_avg"), Avg(BenchGame));
    R->SetNumberField(TEXT("gpu_ms_avg"), Avg(BenchGpu));
    R->SetNumberField(TEXT("gpu_ms_p95"), Percentile(BenchGpu, 0.95f));
    R->SetNumberField(TEXT("performer_ms_avg"), Avg(BenchPerf));
    R->SetNumberField(TEXT("performer_ms_p99"), Percentile(BenchPerf, 0.99f));
    R->SetNumberField(TEXT("ram_used_mb"), FPlatformMemory::GetStats().UsedPhysical / (1024.0 * 1024.0));
    FString Out, Err;
    int32 Rc = -1;
    if (FPlatformProcess::ExecProcess(TEXT("nvidia-smi"), TEXT("--query-gpu=memory.used,memory.total,utilization.gpu --format=csv,noheader,nounits"), &Rc, &Out, &Err) && Rc == 0)
        R->SetStringField(TEXT("nvidia_smi"), Out.TrimStartAndEnd());
    if (Director.IsValid()) R->SetStringField(TEXT("llm"), Director->bNoModel ? TEXT("off") : TEXT("on"));
    BenchResults.Add(MakeShared<FJsonValueObject>(R));
    TSharedPtr<FJsonObject> All = MakeShared<FJsonObject>();
    All->SetArrayField(TEXT("segments"), BenchResults);
    MeridianJson::Save(All.ToSharedRef(), OutDir / TEXT("bench.json"));
    UE_LOG(LogMeridianLab, Display, TEXT("Bench %s: %.1f fps, p95 %.1f ms, performer %.3f ms"), *BenchName, AvgMs > 0.f ? 1000.f / AvgMs : 0.f, Percentile(BenchFrames, 0.95f), Avg(BenchPerf));
}

void AMeridianPerfLab::WriteTrace()
{
    if (Trace.Num() < 2) return;
    const FString Dir = OutDir.IsEmpty() ? FPaths::ProjectSavedDir() / TEXT("PerfLab") : OutDir;
    FFileHelper::SaveStringToFile(FString::Join(Trace, TEXT("\n")), *(Dir / TEXT("trace.csv")), FFileHelper::EEncodingOptions::ForceUTF8);
    if (UMeridianPerformer* P = Performer.Get())
    {
        TArray<FString> L;
        for (const FPerfLogEntry& E : P->Model.Log) L.Add(FString::Printf(TEXT("%.3f %s"), E.Time, *E.Text));
        FFileHelper::SaveStringToFile(FString::Join(L, TEXT("\n")), *(Dir / TEXT("model_log.txt")), FFileHelper::EEncodingOptions::ForceUTF8);
    }
}
