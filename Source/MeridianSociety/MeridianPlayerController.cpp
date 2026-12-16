#include "MeridianPlayerController.h"
#include "MeridianCharacter.h"
#include "MeridianAIHUD.h"
#include "MeridianAIDirector.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Engine.h"
#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "RenderCore.h"
#include "RHI.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Input/SSlider.h"
#include "Widgets/Input/SCheckBox.h"
#include "Widgets/Text/STextBlock.h"
#include "Styling/CoreStyle.h"
#include "DrawDebugHelpers.h"
#include "Components/PrimitiveComponent.h"
#include "PhysicsEngine/BodySetup.h"
#include "Engine/OverlapResult.h"
#include "UnrealClient.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/DefaultValueHelper.h"

DEFINE_LOG_CATEGORY_STATIC(LogMeridian, Log, All);

// ---------------------------------------------------------------- pause menu (Slate, no assets)
class SMeridianPauseMenu : public SCompoundWidget
{
public:
    SLATE_BEGIN_ARGS(SMeridianPauseMenu) {}
        SLATE_ARGUMENT(TWeakObjectPtr<AMeridianPlayerController>, Owner)
    SLATE_END_ARGS()

    void Construct(const FArguments& Args)
    {
        Owner = Args._Owner;
        const FSlateFontInfo Title = FCoreStyle::GetDefaultFontStyle("Regular", 30);
        const FSlateFontInfo Small = FCoreStyle::GetDefaultFontStyle("Regular", 13);
        const FSlateFontInfo Label = FCoreStyle::GetDefaultFontStyle("Regular", 15);
        const FLinearColor Ink(0.91f, 0.89f, 0.85f), Muted(0.6f, 0.57f, 0.53f);
        auto Button = [&](const FText& Text, TFunction<void()> Do)
        {
            return SNew(SButton).HAlign(HAlign_Center).ContentPadding(FMargin(24, 10))
                .OnClicked_Lambda([Do]() { Do(); return FReply::Handled(); })
                [SNew(STextBlock).Text(Text).Font(Label)];
        };
        AMeridianPlayerController* PC = Owner.Get();
        ChildSlot
        [
            SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush")).BorderBackgroundColor(FLinearColor(0, 0, 0, 0.55f))
            .HAlign(HAlign_Center).VAlign(VAlign_Center)
            [
                SNew(SBox).WidthOverride(460)
                [
                    SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush")).BorderBackgroundColor(FLinearColor(0.006f, 0.0055f, 0.005f, 0.94f)).Padding(36)
                    [
                        SNew(SVerticalBox)
                        + SVerticalBox::Slot().AutoHeight()[SNew(STextBlock).Text(FText::FromString(TEXT("THE MERIDIAN SOCIETY"))).Font(Small).ColorAndOpacity(Muted)]
                        + SVerticalBox::Slot().AutoHeight().Padding(0, 4, 0, 24)[SNew(STextBlock).Text(FText::FromString(TEXT("Paused"))).Font(Title).ColorAndOpacity(Ink)]
                        + SVerticalBox::Slot().AutoHeight()[SNew(STextBlock).Text_Lambda([this]() { return FText::FromString(FString::Printf(TEXT("Mouse sensitivity  %.2f"), Owner.IsValid() ? Owner->MouseSensitivity : 1.f)); }).Font(Label).ColorAndOpacity(Ink)]
                        + SVerticalBox::Slot().AutoHeight().Padding(0, 4, 0, 16)
                        [
                            SNew(SSlider).SliderBarColor(FLinearColor(0.32f, 0.3f, 0.27f)).SliderHandleColor(FLinearColor(0.85f, 0.62f, 0.3f)).MinValue(0.2f).MaxValue(3.f).Value(PC ? PC->MouseSensitivity : 1.f)
                            .OnValueChanged_Lambda([this](float V) { if (Owner.IsValid()) Owner->SetSensitivity(FMath::RoundToFloat(V * 20.f) / 20.f); })
                        ]
                        + SVerticalBox::Slot().AutoHeight()[SNew(STextBlock).Text_Lambda([this]() { return FText::FromString(FString::Printf(TEXT("Field of view  %.0f\u00b0"), Owner.IsValid() ? Owner->FieldOfView : 80.f)); }).Font(Label).ColorAndOpacity(Ink)]
                        + SVerticalBox::Slot().AutoHeight().Padding(0, 4, 0, 16)
                        [
                            SNew(SSlider).SliderBarColor(FLinearColor(0.32f, 0.3f, 0.27f)).SliderHandleColor(FLinearColor(0.85f, 0.62f, 0.3f)).MinValue(60.f).MaxValue(110.f).Value(PC ? PC->FieldOfView : 80.f)
                            .OnValueChanged_Lambda([this](float V) { if (Owner.IsValid()) Owner->SetFov(FMath::RoundToFloat(V)); })
                        ]
                        + SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 28)
                        [
                            SNew(SCheckBox).IsChecked(PC && PC->bHeadBob ? ECheckBoxState::Checked : ECheckBoxState::Unchecked)
                            .OnCheckStateChanged_Lambda([this](ECheckBoxState S) { if (Owner.IsValid()) Owner->SetHeadBob(S == ECheckBoxState::Checked); })
                            [SNew(STextBlock).Text(FText::FromString(TEXT("Subtle head bob"))).Font(Label).ColorAndOpacity(Ink)]
                        ]
                        + SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 10)[Button(FText::FromString(TEXT("Resume")), [this]() { if (Owner.IsValid()) Owner->ResumeGame(); })]
                        + SVerticalBox::Slot().AutoHeight()[Button(FText::FromString(TEXT("Quit")), [this]() { if (Owner.IsValid()) Owner->QuitToDesktop(); })]
                    ]
                ]
            ]
        ];
    }
private:
    TWeakObjectPtr<AMeridianPlayerController> Owner;
};

// ---------------------------------------------------------------- setup
AMeridianPlayerController::AMeridianPlayerController()
{
    bShowMouseCursor = false;
}

static UInputAction* MakeAction(UObject* Outer, const TCHAR* Name, EInputActionValueType Type, bool bWhenPaused)
{
    UInputAction* A = NewObject<UInputAction>(Outer, Name);
    A->ValueType = Type;
    A->bTriggerWhenPaused = bWhenPaused;
    return A;
}

void AMeridianPlayerController::SetupInputComponent()
{
    Super::SetupInputComponent();
    Context = NewObject<UInputMappingContext>(this, TEXT("IMC_Explore"));
    MoveAction = MakeAction(this, TEXT("IA_Move"), EInputActionValueType::Axis2D, false);
    LookAction = MakeAction(this, TEXT("IA_Look"), EInputActionValueType::Axis2D, false);
    PerfAction = MakeAction(this, TEXT("IA_Performance"), EInputActionValueType::Boolean, true);
    CollisionAction = MakeAction(this, TEXT("IA_Collision"), EInputActionValueType::Boolean, true);
    PauseAction = MakeAction(this, TEXT("IA_Pause"), EInputActionValueType::Boolean, true);
    VerbAction = MakeAction(this, TEXT("IA_Verb"), EInputActionValueType::Boolean, false);
    ConfirmAction = MakeAction(this, TEXT("IA_Confirm"), EInputActionValueType::Boolean, false);
    AIDebugAction = MakeAction(this, TEXT("IA_AIDebug"), EInputActionValueType::Boolean, true);
    AIExportAction = MakeAction(this, TEXT("IA_AIExport"), EInputActionValueType::Boolean, true);

    auto Swizzle = [this]() { UInputModifierSwizzleAxis* M = NewObject<UInputModifierSwizzleAxis>(this); M->Order = EInputAxisSwizzle::YXZ; return M; };
    auto Negate = [this]() { return NewObject<UInputModifierNegate>(this); };
    for (const FKey& Key : { EKeys::W, EKeys::Up }) Context->MapKey(MoveAction, Key).Modifiers.Add(Swizzle());
    for (const FKey& Key : { EKeys::S, EKeys::Down }) { FEnhancedActionKeyMapping& M = Context->MapKey(MoveAction, Key); M.Modifiers.Add(Swizzle()); M.Modifiers.Add(Negate()); }
    for (const FKey& Key : { EKeys::D, EKeys::Right }) Context->MapKey(MoveAction, Key);
    for (const FKey& Key : { EKeys::A, EKeys::Left }) Context->MapKey(MoveAction, Key).Modifiers.Add(Negate());
    Context->MapKey(LookAction, EKeys::Mouse2D);
    Context->MapKey(PerfAction, EKeys::F1);
    Context->MapKey(CollisionAction, EKeys::F2);
    Context->MapKey(PauseAction, EKeys::Escape);
    Context->MapKey(VerbAction, EKeys::RightMouseButton);
    Context->MapKey(ConfirmAction, EKeys::LeftMouseButton);
    Context->MapKey(AIDebugAction, EKeys::F3);
    Context->MapKey(AIExportAction, EKeys::F7);

    if (UEnhancedInputComponent* EIC = Cast<UEnhancedInputComponent>(InputComponent))
    {
        EIC->BindAction(MoveAction, ETriggerEvent::Triggered, this, &AMeridianPlayerController::OnMove);
        EIC->BindAction(LookAction, ETriggerEvent::Triggered, this, &AMeridianPlayerController::OnLook);
        EIC->BindAction(PerfAction, ETriggerEvent::Started, this, &AMeridianPlayerController::OnTogglePerf);
        EIC->BindAction(CollisionAction, ETriggerEvent::Started, this, &AMeridianPlayerController::OnToggleCollision);
        EIC->BindAction(PauseAction, ETriggerEvent::Started, this, &AMeridianPlayerController::OnPause);
        EIC->BindAction(VerbAction, ETriggerEvent::Started, this, &AMeridianPlayerController::OnVerb);
        EIC->BindAction(VerbAction, ETriggerEvent::Completed, this, &AMeridianPlayerController::OnVerbEnd);
        EIC->BindAction(ConfirmAction, ETriggerEvent::Started, this, &AMeridianPlayerController::OnConfirm);
        EIC->BindAction(AIDebugAction, ETriggerEvent::Started, this, &AMeridianPlayerController::OnAIDebug);
        EIC->BindAction(AIExportAction, ETriggerEvent::Started, this, &AMeridianPlayerController::OnAIExport);
    }
}

void AMeridianPlayerController::BeginPlay()
{
    Super::BeginPlay();
    if (IsLocalController())
    {
        if (UEnhancedInputLocalPlayerSubsystem* Sub = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer()))
            Sub->AddMappingContext(Context, 0);
        SetInputMode(FInputModeGameOnly());
        bShowMouseCursor = false;

        // Optional upscaling for evaluation: -MeridianSP=67 renders at 67% and lets TSR reconstruct to the output resolution.
        float SP = 0.f;
        if (FParse::Value(FCommandLine::Get(), TEXT("MeridianSP="), SP) && SP > 0.f)
            if (IConsoleVariable* CV = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage"))) CV->Set(SP, ECVF_SetByCommandline);
        float Sens = 0.f, Fov = 0.f;
        if (FParse::Value(FCommandLine::Get(), TEXT("MeridianSensitivity="), Sens)) MouseSensitivity = Sens;
        if (FParse::Value(FCommandLine::Get(), TEXT("MeridianFov="), Fov)) FieldOfView = Fov;
        if (FParse::Param(FCommandLine::Get(), TEXT("MeridianHeadBob"))) bHeadBob = true;
        if (FParse::Param(FCommandLine::Get(), TEXT("MeridianTour"))) StartTour();
        FString ShotFile;
        if (FParse::Value(FCommandLine::Get(), TEXT("MeridianShots="), ShotFile)) StartShots(ShotFile);
    }
}

void AMeridianPlayerController::OnPossess(APawn* InPawn)
{
    Super::OnPossess(InPawn);
    ApplySettings();
}

void AMeridianPlayerController::EndPlay(const EEndPlayReason::Type Reason)
{
    if (PauseMenu.IsValid() && GEngine && GEngine->GameViewport) GEngine->GameViewport->RemoveViewportWidgetContent(PauseMenu.ToSharedRef());
    PauseMenu.Reset();
    Super::EndPlay(Reason);
}

AMeridianCharacter* AMeridianPlayerController::Explorer() const { return Cast<AMeridianCharacter>(GetPawn()); }

void AMeridianPlayerController::ApplySettings()
{
    if (AMeridianCharacter* C = Explorer())
    {
        C->ApplyFieldOfView(FieldOfView);
        C->SetHeadBob(bHeadBob);
    }
}

void AMeridianPlayerController::SetSensitivity(float Value) { MouseSensitivity = FMath::Clamp(Value, 0.1f, 5.f); SaveConfig(); }
void AMeridianPlayerController::SetFov(float Value) { FieldOfView = FMath::Clamp(Value, 60.f, 110.f); ApplySettings(); SaveConfig(); }
void AMeridianPlayerController::SetHeadBob(bool bEnable) { bHeadBob = bEnable; ApplySettings(); SaveConfig(); }
void AMeridianPlayerController::MSSensitivity(float Value) { SetSensitivity(Value); }
void AMeridianPlayerController::MSFov(float Value) { SetFov(Value); }
void AMeridianPlayerController::MSHeadBob(int32 bEnable) { SetHeadBob(bEnable != 0); }

// ---------------------------------------------------------------- input
void AMeridianPlayerController::OnMove(const FInputActionValue& Value)
{
    if (bTouring) return;
    if (AMeridianCharacter* C = Explorer()) C->Move(Value.Get<FVector2D>());
}

void AMeridianPlayerController::OnLook(const FInputActionValue& Value)
{
    if (bTouring) return;
    if (AMeridianAIHUD* H = AIHud()) if (H->IsMenuOpen()) { H->MenuMouse(Value.Get<FVector2D>()); return; }
    if (AMeridianCharacter* C = Explorer()) C->Look(Value.Get<FVector2D>(), MouseSensitivity);
}

// ---------------------------------------------------------------- AI sandbox input (no effect when the sandbox is off)
AMeridianAIHUD* AMeridianPlayerController::AIHud() const { return Cast<AMeridianAIHUD>(MyHUD); }
void AMeridianPlayerController::OnVerb() { if (AMeridianAIHUD* H = AIHud()) H->OnVerbPressed(); }
void AMeridianPlayerController::OnVerbEnd() { if (AMeridianAIHUD* H = AIHud()) H->OnVerbReleased(); }
void AMeridianPlayerController::OnConfirm() { if (AMeridianAIHUD* H = AIHud()) H->OnConfirm(); }
void AMeridianPlayerController::OnAIDebug() { if (AMeridianAIHUD* H = AIHud()) H->ToggleDebug(); }
void AMeridianPlayerController::OnAIExport() { if (AMeridianAIHUD* H = AIHud()) H->Export(); }
void AMeridianPlayerController::MSAIModel(const FString& ModelId) { if (AMeridianAIDirector* D = AMeridianAIDirector::Get(this)) D->SwitchModel(ModelId); }
void AMeridianPlayerController::MSAIReset() { if (AMeridianAIDirector* D = AMeridianAIDirector::Get(this)) D->ResetSlot(); }
void AMeridianPlayerController::MSAISave() { if (AMeridianAIDirector* D = AMeridianAIDirector::Get(this)) D->SaveNow(); }

void AMeridianPlayerController::OnTogglePerf()
{
    bPerfOverlay = !bPerfOverlay;
    ConsoleCommand(TEXT("stat fps"));
    ConsoleCommand(TEXT("stat unit"));
}

void AMeridianPlayerController::OnToggleCollision()
{
    bCollisionView = !bCollisionView;
}

// F2: draws the simple collision the character actually collides with (boxes, spheres, capsules, convex hull bounds) for
// everything within 6 m. The engine's collision show flags do not draw static-mesh collision in cooked builds.
// Green: simple shapes. Orange: components that collide with their render mesh (complex as simple), shown by their bounds.
void AMeridianPlayerController::DrawCollision() const
{
    const APawn* P = GetPawn();
    UWorld* W = GetWorld();
    if (!P || !W) return;
    TArray<FOverlapResult> Hits;
    FCollisionObjectQueryParams Types;
    Types.AddObjectTypesToQuery(ECC_WorldStatic);
    Types.AddObjectTypesToQuery(ECC_WorldDynamic);
    W->OverlapMultiByObjectType(Hits, P->GetActorLocation(), FQuat::Identity, Types, FCollisionShape::MakeSphere(600.f));
    const FColor Simple(70, 220, 120), Complex(240, 150, 40);
    for (const FOverlapResult& H : Hits)
    {
        UPrimitiveComponent* C = H.GetComponent();
        if (!C || C->GetOwner() == P || C->GetCollisionEnabled() == ECollisionEnabled::NoCollision) continue;
        const FTransform T = C->GetComponentTransform();
        const UBodySetup* B = C->GetBodySetup();
        if (!B || B->GetCollisionTraceFlag() == CTF_UseComplexAsSimple)
        {
            DrawDebugBox(W, C->Bounds.Origin, C->Bounds.BoxExtent, Complex, false, -1.f, 0, 0.f);
            continue;
        }
        const FVector S = T.GetScale3D().GetAbs();
        for (const FKBoxElem& E : B->AggGeom.BoxElems)
        {
            const FTransform ET = E.GetTransform() * T;
            DrawDebugBox(W, ET.GetLocation(), FVector(E.X, E.Y, E.Z) * 0.5f * S, ET.GetRotation(), Simple, false, -1.f, 0, 0.f);
        }
        for (const FKSphereElem& E : B->AggGeom.SphereElems)
            DrawDebugSphere(W, T.TransformPosition(E.Center), E.Radius * S.GetMax(), 12, Simple, false, -1.f, 0, 0.f);
        for (const FKSphylElem& E : B->AggGeom.SphylElems)
        {
            const FTransform ET = E.GetTransform() * T;
            DrawDebugCapsule(W, ET.GetLocation(), (E.Length * 0.5f + E.Radius) * S.Z, E.Radius * FMath::Max(S.X, S.Y), ET.GetRotation(), Simple, false, -1.f, 0, 0.f);
        }
        for (const FKConvexElem& E : B->AggGeom.ConvexElems)
            DrawDebugBox(W, T.TransformPosition(E.ElemBox.GetCenter()), E.ElemBox.GetExtent() * S, T.GetRotation(), Simple, false, -1.f, 0, 0.f);
    }
}

void AMeridianPlayerController::OnPause()
{
    if (IsPaused()) { ResumeGame(); return; }
    if (!GEngine || !GEngine->GameViewport) return;
    SetPause(true);
    PauseMenu = SNew(SMeridianPauseMenu).Owner(this);
    GEngine->GameViewport->AddViewportWidgetContent(PauseMenu.ToSharedRef(), 100);
    FInputModeGameAndUI Mode;
    Mode.SetWidgetToFocus(PauseMenu);
    Mode.SetLockMouseToViewportBehavior(EMouseLockMode::LockAlways);
    Mode.SetHideCursorDuringCapture(false);
    SetInputMode(Mode);
    bShowMouseCursor = true;
}

void AMeridianPlayerController::ResumeGame()
{
    if (PauseMenu.IsValid() && GEngine && GEngine->GameViewport) GEngine->GameViewport->RemoveViewportWidgetContent(PauseMenu.ToSharedRef());
    PauseMenu.Reset();
    SetPause(false);
    SetInputMode(FInputModeGameOnly());
    bShowMouseCursor = false;
}

void AMeridianPlayerController::QuitToDesktop()
{
    UKismetSystemLibrary::QuitGame(this, this, EQuitPreference::Quit, false);
}

// ---------------------------------------------------------------- scripted tour (recording, performance and navigation capture)
void AMeridianPlayerController::StartTour()
{
    auto Stop = [this](float X, float Y, FVector Look, float Dwell) { FMeridianTourStop S; S.Position = FVector2D(X, Y); S.LookAt = Look; S.Dwell = Dwell; Tour.Add(S); };
    // Office coordinates in cm (floor at z 0). Every position lies in the walkable area of navmap.json.
    Stop(-120.f, -60.f, FVector(45.f, -60.f, 90.f), 1.5f);     // towards the desk
    Stop(-38.f, 74.f, FVector(-49.f, 177.f, 70.f), 1.5f);      // sofa and side table
    Stop(126.f, 74.f, FVector(265.f, 120.f, 55.f), 3.f);       // fireplace
    Stop(140.f, 10.f, FVector(60.f, -40.f, 82.f), 0.5f);       // round the desk
    Stop(124.f, -56.f, FVector(52.f, -54.f, 82.f), 3.5f);      // desk objects, close
    Stop(126.f, -188.f, FVector(75.f, -260.f, 150.f), 1.5f);   // window corner
    Stop(0.f, -188.f, FVector(-75.f, -320.f, 130.f), 3.f);     // out of the window
    Stop(-100.f, -150.f, FVector(-208.f, -214.f, 160.f), 1.5f);// grandfather clock
    Stop(-150.f, 60.f, FVector(-242.f, 64.f, 30.f), 1.5f);     // papers by the door
    Stop(-210.f, -40.f, FVector(265.f, 120.f, 100.f), 3.f);    // back to the entry, the room in view
    bTouring = true;
    bQuitAfterTour = FParse::Param(FCommandLine::Get(), TEXT("MeridianTourQuit"));
    FParse::Value(FCommandLine::Get(), TEXT("MeridianTourTag="), TourTag);
    if (TourTag.IsEmpty()) TourTag = TEXT("tour");
    WarmUp = 4.f;   // let streaming, Lumen and TSR history settle before the clock starts
    Frames.Add(TEXT("frame,t,dt_ms,game_ms,render_ms,gpu_ms,x,y,z,yaw,pitch,speed,viewport_x,viewport_y,screen_percentage"));
}

void AMeridianPlayerController::PlayerTick(float DeltaTime)
{
    Super::PlayerTick(DeltaTime);
    if (bTouring) TickTour(DeltaTime);
    if (ShotIndex >= 0) TickShots(DeltaTime);
    if (bCollisionView) DrawCollision();
}

// ---------------------------------------------------------------- inspection shots (environment QA)
void AMeridianPlayerController::StartShots(const FString& File)
{
    TArray<FString> Lines;
    if (!FFileHelper::LoadFileToStringArray(Lines, *File)) { UE_LOG(LogMeridian, Error, TEXT("Shot list %s not found"), *File); return; }
    for (const FString& L : Lines)
    {
        TArray<FString> T;
        L.ParseIntoArrayWS(T);
        if (T.Num() < 5 || T[0].StartsWith(TEXT("#"))) continue;
        FInspectShot S;
        S.Name = T[0];
        S.Pos = FVector2D(FCString::Atof(*T[1]), FCString::Atof(*T[2]));
        S.Yaw = FCString::Atof(*T[3]);
        S.Pitch = FCString::Atof(*T[4]);
        if (T.Num() > 5) S.Turn = FCString::Atof(*T[5]);
        if (T.Num() > 7) S.Walk = FVector2D(FCString::Atof(*T[6]), FCString::Atof(*T[7])).GetSafeNormal();
        Shots.Add(S);
    }
    FString Tag = TEXT("shots");
    FParse::Value(FCommandLine::Get(), TEXT("MeridianShotTag="), Tag);
    FParse::Value(FCommandLine::Get(), TEXT("MeridianShotSettle="), ShotSettle);
    ShotDir = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("Shots") / Tag);
    IFileManager::Get().MakeDirectory(*ShotDir, true);
    ShotIndex = 0;
    ShotPhase = 0;
    ShotClock = -4.f;   // first shot: streaming, shaders and Lumen warm-up
    ShotLog.Add(TEXT("name,x,y,z,eye_z,yaw,pitch,speed"));
}

void AMeridianPlayerController::TickShots(float DeltaTime)
{
    AMeridianCharacter* C = Explorer();
    if (!C) return;
    if (ShotIndex >= Shots.Num())
    {
        FFileHelper::SaveStringToFile(FString::Join(ShotLog, TEXT("\n")), *(ShotDir / TEXT("poses.csv")));
        UE_LOG(LogMeridian, Display, TEXT("Inspection shots finished: %d"), Shots.Num());
        ShotIndex = -1;
        QuitToDesktop();
        return;
    }
    const FInspectShot& S = Shots[ShotIndex];
    if (ShotPhase == 0)
    {
        // Place the character on the floor (capsule centre at half height) and aim. Turning shots start behind the target yaw.
        const float Start = S.Yaw - S.Turn * ShotSettle;
        C->TeleportTo(FVector(S.Pos.X, S.Pos.Y, C->GetDefaultHalfHeight() + 1.f), FRotator(0.f, Start, 0.f), false, true);
        C->GetCharacterMovement()->StopMovementImmediately();
        SetControlRotation(FRotator(S.Pitch, Start, 0.f));
        ShotPhase = 1;
        ShotClock = FMath::Min(ShotClock, 0.f);
        return;
    }
    ShotClock += DeltaTime;
    if (ShotPhase == 1)
    {
        if (S.Turn != 0.f) SetControlRotation(FRotator(S.Pitch, GetControlRotation().Yaw + S.Turn * DeltaTime, 0.f));
        if (!S.Walk.IsZero()) C->AddMovementInput(FVector(S.Walk, 0.f), 1.f);
        if (ShotClock >= ShotSettle)
        {
            FScreenshotRequest::RequestScreenshot(ShotDir / S.Name + TEXT(".png"), false, false);
            const FVector P = C->GetActorLocation();
            const FRotator R = GetControlRotation().GetNormalized();
            ShotLog.Add(FString::Printf(TEXT("%s,%.1f,%.1f,%.1f,%.1f,%.2f,%.2f,%.1f"), *S.Name, P.X, P.Y, P.Z, P.Z + C->BaseEyeHeight, R.Yaw, R.Pitch, C->GetVelocity().Size2D()));
            ShotPhase = 2;
        }
        return;
    }
    // Phase 2: one frame for the screenshot to be written, then the next shot.
    ++ShotIndex;
    ShotPhase = 0;
    ShotClock = 0.f;
}

void AMeridianPlayerController::TickTour(float DeltaTime)
{
    AMeridianCharacter* C = Explorer();
    if (!C) return;
    if (WarmUp > 0.f) { WarmUp -= DeltaTime; LastPos = C->GetActorLocation(); return; }
    TourTime += DeltaTime;
    LogFrame(DeltaTime);
    if (TourIndex >= Tour.Num()) { FinishTour(); return; }

    const FMeridianTourStop& S = Tour[TourIndex];
    const FVector Pos = C->GetActorLocation();
    const FVector2D ToGo = S.Position - FVector2D(Pos);
    const float Dist = ToGo.Size();
    FRotator Want;
    if (Dist > 10.f)
    {
        const FVector Dir(ToGo.GetSafeNormal(), 0.f);
        C->AddMovementInput(Dir, FMath::Clamp(Dist / 50.f, 0.3f, 1.f));
        Want = FRotator(-6.f, Dir.Rotation().Yaw, 0.f);
        // Not getting closer for 3 s: blocked by collision. Logged and skipped.
        StuckTime = (FVector::Dist2D(Pos, LastPos) < 0.5f) ? StuckTime + DeltaTime : 0.f;
        if (StuckTime > 3.f) { Stuck.Add(FString::Printf(TEXT("stop %d at %.0f,%.0f (%.0f cm short)"), TourIndex, Pos.X, Pos.Y, Dist)); ++TourIndex; StuckTime = 0.f; }
        DwellLeft = S.Dwell;
    }
    else
    {
        const FVector Eye = Pos + FVector(0, 0, C->BaseEyeHeight);
        Want = (S.LookAt - Eye).Rotation();
        DwellLeft -= DeltaTime;
        if (DwellLeft <= 0.f) ++TourIndex;
    }
    LastPos = Pos;
    const FRotator Now = GetControlRotation().GetNormalized();
    SetControlRotation(FMath::RInterpTo(Now, Want.GetNormalized(), DeltaTime, Dist > 10.f ? 2.2f : 1.6f));
}

void AMeridianPlayerController::LogFrame(float DeltaTime)
{
    const AMeridianCharacter* C = Explorer();
    const FVector P = C->GetActorLocation();
    const FRotator R = GetControlRotation().GetNormalized();
    FVector2D VP(0, 0);
    if (GEngine && GEngine->GameViewport) GEngine->GameViewport->GetViewportSize(VP);
    float SP = 100.f;
    if (IConsoleVariable* CV = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage"))) SP = CV->GetFloat();
    Frames.Add(FString::Printf(TEXT("%llu,%.4f,%.3f,%.3f,%.3f,%.3f,%.1f,%.1f,%.1f,%.2f,%.2f,%.1f,%.0f,%.0f,%.1f"),
        (unsigned long long)GFrameCounter, TourTime, DeltaTime * 1000.f,
        FPlatformTime::ToMilliseconds(GGameThreadTime), FPlatformTime::ToMilliseconds(GRenderThreadTime), FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles(0)),
        P.X, P.Y, P.Z, R.Yaw, R.Pitch, C->GetVelocity().Size2D(), VP.X, VP.Y, SP));
}

void AMeridianPlayerController::BeginScriptedTour(const FString& Tag)
{
    Tour.Reset();
    Frames.Reset();
    Stuck.Reset();
    TourIndex = 0;
    TourTime = 0.f;
    StartTour();
    bQuitAfterTour = false;
    TourTag = Tag;
}

void AMeridianPlayerController::FinishTour()
{
    bTouring = false;
    const FString Dir = FPaths::ProjectSavedDir() / TEXT("Tour");
    FFileHelper::SaveStringToFile(FString::Join(Frames, TEXT("\n")), *(Dir / TourTag + TEXT(".csv")));
    FFileHelper::SaveStringToFile(Stuck.Num() ? FString::Join(Stuck, TEXT("\n")) : FString(TEXT("none")), *(Dir / TourTag + TEXT("_stuck.txt")));
    UE_LOG(LogMeridian, Display, TEXT("Tour %s finished: %.1f s, %d frames, %d blocked stops"), *TourTag, TourTime, Frames.Num() - 1, Stuck.Num());
    if (bQuitAfterTour) QuitToDesktop();
}
