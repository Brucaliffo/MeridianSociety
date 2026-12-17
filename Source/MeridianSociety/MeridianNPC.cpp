#include "MeridianNPC.h"
#include "MeridianAIDirector.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Animation/AnimSequence.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Perception/AIPerceptionComponent.h"
#include "Perception/AISenseConfig_Sight.h"
#include "Perception/AISense_Sight.h"
#include "Navigation/PathFollowingComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/World.h"
#include "MeridianPerformer.h"
#include "Misc/CommandLine.h"

DEFINE_LOG_CATEGORY_STATIC(LogMeridianNPC, Log, All);

// ================================================================ mannequin
AMeridianNPC::AMeridianNPC()
{
    PrimaryActorTick.bCanEverTick = true;
    AIControllerClass = AMeridianNPCController::StaticClass();
    AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned;
    bUseControllerRotationYaw = false;
    GetCapsuleComponent()->InitCapsuleSize(30.f, 90.f);
    GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
    UCharacterMovementComponent* M = GetCharacterMovement();
    M->bOrientRotationToMovement = true;
    M->bUseControllerDesiredRotation = true;
    M->RotationRate = FRotator(0.f, 240.f, 0.f);
    M->MaxWalkSpeed = 120.f;
    M->MaxAcceleration = 600.f;
    M->BrakingDecelerationWalking = 700.f;
    Idle = nullptr;
    Walk = nullptr;
}

void AMeridianNPC::Setup(const FAICharacterDef& Def)
{
    const float Half = Def.Height * 0.5f;
    GetCapsuleComponent()->SetCapsuleSize(30.f, Half);
    GetCharacterMovement()->MaxWalkSpeed = Def.Speed;
    BaseEyeHeight = Half - 10.f;
    USkeletalMeshComponent* Body = GetMesh();
    if (USkeletalMesh* SM = LoadObject<USkeletalMesh>(nullptr, TEXT("/Engine/Tutorial/SubEditors/TutorialAssets/Character/TutorialTPP.TutorialTPP")))
    {
        Body->SetSkeletalMesh(SM);
        // Engine tutorial mannequin: feet at the origin, 192 cm tall, facing +Y.
        const float Scale = Def.Height / 192.f;
        Body->SetRelativeScale3D(FVector(Scale));
        Body->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -Half), FRotator(0.f, -90.f, 0.f));
        Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPose;
    }
    Idle = LoadObject<UAnimSequence>(nullptr, TEXT("/Engine/Tutorial/SubEditors/TutorialAssets/Character/Tutorial_Idle.Tutorial_Idle"));
    Walk = LoadObject<UAnimSequence>(nullptr, TEXT("/Engine/Tutorial/SubEditors/TutorialAssets/Character/Tutorial_Walk_Fwd.Tutorial_Walk_Fwd"));
    SpawnMetaHuman(Def);
    if (MetaHuman)
    {
        // the mannequin stays only as the (invisible) carrier of the capsule
        Body->SetVisibility(false, true);
        Body->SetComponentTickEnabled(false);
        Body->bNoSkeletonUpdate = true;
    }
    else if (Idle) Body->PlayAnimation(Idle, true);
}

void AMeridianNPC::SpawnMetaHuman(const FAICharacterDef& Def)
{
    if (FParse::Param(FCommandLine::Get(), TEXT("MeridianNoMetaHuman"))) return;
    const FString* Path = UMeridianPerformer::Library().MetaHumans.Find(Def.Id);
    if (!Path) return;
    UClass* Cls = LoadClass<AActor>(nullptr, **Path);
    if (!Cls) { UE_LOG(LogMeridianNPC, Warning, TEXT("MetaHuman %s not found for %s"), **Path, *Def.Id); return; }
    const float Half = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
    FActorSpawnParameters P;
    P.Owner = this;
    P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    AActor* MH = GetWorld()->SpawnActor<AActor>(Cls, GetActorLocation() - FVector(0, 0, Half), GetActorRotation(), P);
    if (!MH) return;
    MH->AttachToComponent(GetCapsuleComponent(), FAttachmentTransformRules::KeepWorldTransform);
    MH->SetActorRelativeLocation(FVector(0, 0, -Half));
    MH->SetActorRelativeRotation(FRotator::ZeroRotator);
    USkeletalMeshComponent* MBody = nullptr, *MFace = nullptr;
    TArray<USkeletalMeshComponent*> Meshes;
    MH->GetComponents(Meshes);
    for (USkeletalMeshComponent* M : Meshes)
    {
        const FString N = M->GetName();
        if (N == TEXT("Body")) MBody = M;
        else if (N == TEXT("Face")) MFace = M;
    }
    if (!MBody || !MFace) { UE_LOG(LogMeridianNPC, Warning, TEXT("MetaHuman %s: Body/Face components not found"), **Path); MH->Destroy(); return; }
    for (USkeletalMeshComponent* M : Meshes)
    {
        M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        M->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
    }
    MBody->SetAnimInstanceClass(UMeridianPerfAnimInstance::StaticClass());
    Performer = NewObject<UMeridianPerformer>(MH, TEXT("MeridianPerformer"));
    Performer->RegisterComponent();
    Performer->Setup(Def.Id, MBody, MFace, GetTypeHash(Def.Id) ^ 1905);
    Performer->Model.bDecayToMood = true;
    MetaHuman = MH;
    UE_LOG(LogMeridianNPC, Log, TEXT("%s: MetaHuman %s with performer"), *Def.Id, **Path);
}

void AMeridianNPC::EndPlay(const EEndPlayReason::Type Reason)
{
    if (MetaHuman) MetaHuman->Destroy();
    Super::EndPlay(Reason);
}

void AMeridianNPC::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    const float Speed = GetVelocity().Size2D();
    if (Performer) { Performer->MoveSpeed = Speed; return; }
    const bool bWant = Speed > 15.f;
    if (bWant != bWalking && Idle && Walk)
    {
        bWalking = bWant;
        GetMesh()->PlayAnimation(bWalking ? Walk.Get() : Idle.Get(), true);
    }
    if (bWalking) GetMesh()->SetPlayRate(FMath::Clamp(Speed / 150.f, 0.5f, 1.4f));
}

FVector AMeridianNPC::EyeLocation() const
{
    if (Performer) return Performer->EyeLocation();
    return GetActorLocation() + FVector(0.f, 0.f, BaseEyeHeight);
}

// ================================================================ controller
AMeridianNPCController::AMeridianNPCController()
{
    PrimaryActorTick.bCanEverTick = true;
    Perception = CreateDefaultSubobject<UAIPerceptionComponent>(TEXT("Perception"));
    Sight = CreateDefaultSubobject<UAISenseConfig_Sight>(TEXT("Sight"));
    Sight->SightRadius = 1500.f;
    Sight->LoseSightRadius = 1600.f;
    Sight->PeripheralVisionAngleDegrees = 65.f;
    Sight->DetectionByAffiliation.bDetectEnemies = true;
    Sight->DetectionByAffiliation.bDetectNeutrals = true;
    Sight->DetectionByAffiliation.bDetectFriendlies = true;
    Sight->SetMaxAge(1.f);
    Perception->ConfigureSense(*Sight);
    Perception->SetDominantSense(Sight->GetSenseImplementation());
    SetPerceptionComponent(*Perception);
}

void AMeridianNPCController::Setup(AMeridianAIDirector* InDirector, const FString& InId)
{
    Director = InDirector;
    CharId = InId;
    Def = InDirector ? InDirector->CharDef(InId) : nullptr;
    if (APawn* P = PlayerPawn()) UAIPerceptionSystem::RegisterPerceptionStimuliSource(this, UAISense_Sight::StaticClass(), P);
    ResetBehaviour();
}

void AMeridianNPCController::ResetBehaviour()
{
    StopMovement();
    Route.Reset();
    ClearFocus(EAIFocusPriority::Gameplay);
    Mode = ENpcMode::Routine;
    Waypoint = -1;
    Timer = 0.5f;
    Step = 0;
    bMoving = false;
    Cooldown = 0.f;
    ReportDelay = -1.f;
    ReportWhat.Reset();
    bDrawerWarned = bAskedAside = false;
    CloseTries = 0;
}

bool AMeridianNPCController::PlayerBlocksDrawer(const FVector& DrawerFront) const
{
    const APawn* P = PlayerPawn();
    // Used only once he has stopped short of the drawer: is the detective the reason?
    if (!P) return false;
    const APawn* Me = GetPawn();
    return FVector::Dist2D(P->GetActorLocation(), DrawerFront) < 150.f || (Me && FVector::Dist2D(P->GetActorLocation(), Me->GetActorLocation()) < 130.f);
}

APawn* AMeridianNPCController::PlayerPawn() const { return UGameplayStatics::GetPlayerPawn(this, 0); }

AActor* AMeridianNPCController::OtherNpc() const
{
    if (!Director.IsValid()) return nullptr;
    for (AMeridianNPC* N : Director->Npcs()) if (N && N->CharId != CharId) return N;
    return nullptr;
}

FString AMeridianNPCController::ModeName() const
{
    switch (Mode)
    {
    case ENpcMode::Routine: return TEXT("Routine");
    case ENpcMode::Listen: return TEXT("Ascolta");
    case ENpcMode::Intervene: return TEXT("Interviene");
    case ENpcMode::Guard: return TEXT("Sorveglia");
    case ENpcMode::CheckDrawer: return TEXT("ControllaCassetto");
    case ENpcMode::Search: return TEXT("CercaDetective");
    case ENpcMode::Confront: return TEXT("Affronta");
    case ENpcMode::Report: return TEXT("Riferisce");
    case ENpcMode::Investigate: return TEXT("Indaga");
    case ENpcMode::Errand: return TEXT("Commissione:") + ErrandKind;
    }
    return TEXT("?");
}

void AMeridianNPCController::SetMode(ENpcMode M, const FString& Reason, const FString& Goal)
{
    Mode = M;
    Step = 0;
    Timer = 0.f;
    LastModeChange = GetWorld()->GetTimeSeconds();
    if (Director.IsValid()) Director->NpcDecision(CharId, ModeName(), Reason, Goal);
}

// ---------------------------------------------------------------- perception
bool AMeridianNPCController::CanSeePoint(const FVector& Point, const AActor* Target) const
{
    const AMeridianNPC* N = Cast<AMeridianNPC>(GetPawn());
    if (!N) return false;
    const FVector Eye = N->EyeLocation();
    const FVector To = Point - Eye;
    if (To.Size() > Sight->SightRadius) return false;
    const FVector Fwd = N->GetActorForwardVector();
    if (FVector::DotProduct(To.GetSafeNormal2D(), Fwd.GetSafeNormal2D()) < FMath::Cos(FMath::DegreesToRadians(Sight->PeripheralVisionAngleDegrees))) return false;
    FCollisionQueryParams Q(SCENE_QUERY_STAT(MeridianSight), true, N);
    if (Target) Q.AddIgnoredActor(Target);
    FHitResult Hit;
    return !GetWorld()->LineTraceSingleByChannel(Hit, Eye, Point, ECC_Visibility, Q);
}

bool AMeridianNPCController::CanSee(const AActor* Target) const
{
    // Seen if the head or the chest is in the field of view with a clear line of sight (furniture blocks it).
    if (!Target) return false;
    const FVector L = Target->GetActorLocation();
    return CanSeePoint(L + FVector(0, 0, 70.f), Target) || CanSeePoint(L + FVector(0, 0, 20.f), Target);
}

// ---------------------------------------------------------------- movement helpers
void AMeridianNPCController::GoTo(const FVector& Goal, float Accept)
{
    // Route on the Director's walkable grid, then walk it waypoint by waypoint with the AI controller.
    APawn* P = GetPawn();
    if (!P || !Director.IsValid()) return;
    Route.Reset();
    RouteIndex = 0;
    RouteAccept = Accept;
    if (!Director->FindPath(P->GetActorLocation(), Goal, Route) || !Route.Num())
    {
        // No route on the grid (e.g. target inside furniture): walk straight, counted as a navigation fallback.
        ++NavFallbacks;
        Route = { FVector(Goal.X, Goal.Y, P->GetActorLocation().Z) };
    }
    FString Pts;
    for (const FVector& V : Route) Pts += FString::Printf(TEXT(" (%.0f,%.0f)"), V.X, V.Y);
    UE_LOG(LogMeridianNPC, Verbose, TEXT("%s route from (%.0f,%.0f):%s"), *CharId, P->GetActorLocation().X, P->GetActorLocation().Y, *Pts);
    MoveToNext();
}

void AMeridianNPCController::MoveToNext()
{
    if (!Route.IsValidIndex(RouteIndex)) { bMoving = false; return; }
    const bool bLast = RouteIndex == Route.Num() - 1;
    const EPathFollowingRequestResult::Type R = MoveToLocation(Route[RouteIndex], bLast ? RouteAccept : 12.f, false, false, false, false, nullptr, true);
    bMoving = R == EPathFollowingRequestResult::RequestSuccessful;
    if (R == EPathFollowingRequestResult::AlreadyAtGoal) { ++RouteIndex; MoveToNext(); }
}

void AMeridianNPCController::GoToActor(AActor* Goal, float Accept)
{
    if (Goal) GoTo(Goal->GetActorLocation(), Accept);
}

void AMeridianNPCController::OnMoveCompleted(FAIRequestID RequestID, const FPathFollowingResult& Result)
{
    Super::OnMoveCompleted(RequestID, Result);
    if (Result.IsSuccess() && Route.IsValidIndex(RouteIndex + 1)) { ++RouteIndex; MoveToNext(); return; }
    if (Result.IsInterrupted()) return;   // replaced by a newer request
    bMoving = false;
    Route.Reset();
}

void AMeridianNPCController::FaceYaw(float Yaw)
{
    if (APawn* P = GetPawn()) SetFocalPoint(P->GetActorLocation() + FRotator(0.f, Yaw, 0.f).Vector() * 200.f, EAIFocusPriority::Gameplay);
}

void AMeridianNPCController::FacePlayer()
{
    if (APawn* P = PlayerPawn()) SetFocus(P, EAIFocusPriority::Gameplay);
}

void AMeridianNPCController::Speak(const FString& Situation)
{
    if (Director.IsValid()) Director->NpcSpeak(CharId, Situation);
}

void AMeridianNPCController::ForceWaypoint(int32 Index)
{
    if (!Def || !Def->Routine.IsValidIndex(Index)) return;
    StopMovement();
    ClearFocus(EAIFocusPriority::Gameplay);
    Mode = ENpcMode::Routine;
    Waypoint = Index - 1;
    Timer = 0.f;
    bMoving = false;
}

void AMeridianNPCController::Place(const FVector2D& Pos, float Yaw)
{
    if (APawn* P = GetPawn())
    {
        StopMovement();
        bMoving = false;
        P->SetActorLocationAndRotation(FVector(Pos, P->GetActorLocation().Z), FRotator(0.f, Yaw, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
        SetControlRotation(FRotator(0.f, Yaw, 0.f));
        FaceYaw(Yaw);
        Timer = 1000.f;   // hold here until a test moves on
    }
}

// ---------------------------------------------------------------- events
void AMeridianNPCController::OnWorldEvent(const FAIEvent& E, bool bSaw, bool bHeard)
{
    if (!Director.IsValid() || !Def) return;
    const FString& Ev = E.Extra;
    if (CharId == TEXT("arthur"))
    {
        if (Ev == TEXT("letter_shown_to_arthur"))
        {
            StopMovement();
            FacePlayer();
            if (FAICharacterState* S = Director->Char(CharId)) { S->Suspicion = 3; }
            Speak(TEXT("letter_shown"));
            return;
        }
        if (!bSaw && bHeard && (Mode == ENpcMode::Routine || Mode == ENpcMode::Guard))
        {
            // A noise: he turns towards it. What he sees then decides the rest (no knowledge from the sound itself).
            SetMode(ENpcMode::Investigate, FString::Printf(TEXT("Sente un rumore (%s) e si volta"), *E.Object), TEXT("Capire da dove viene il rumore"));
            StopMovement();
            SetFocalPoint(E.Where, EAIFocusPriority::Gameplay);
            Timer = 2.5f;
            return;
        }
        if (!bSaw) return;
        if (Ev == TEXT("drawer_opened"))
        {
            ++Interventions;
            bDrawerWarned = true;   // he has spoken about this opening already
            SetMode(ENpcMode::Intervene, TEXT("Vede il detective aprire il cassetto della scrivania"), TEXT("Impedire che il detective trovi la lettera"));
            StopMovement();
            FacePlayer();
            Speak(TEXT("drawer_seen"));
        }
        else if (Ev == TEXT("letter_taken"))
        {
            ++Interventions;
            SetMode(ENpcMode::Confront, TEXT("Vede il detective prendere la busta dal cassetto"), TEXT("Riavere la lettera senza scandali"));
            StopMovement();
            FacePlayer();
            Speak(TEXT("letter_taken_seen"));
        }
        else if (Ev == TEXT("water_spilled"))
        {
            FacePlayer();
            Speak(TEXT("water_seen"));
        }
        return;
    }
    if (CharId == TEXT("eleanor"))
    {
        if (bSaw && E.bSuspicious && Mode != ENpcMode::Listen && Mode != ENpcMode::Report)
        {
            StopMovement();
            FacePlayer();
            Speak(TEXT("saw_suspicious"));
            ReportWhat = E.Public.IsEmpty() ? E.Text : E.Public;
            ReportDelay = 3.5f;
            SetMode(ENpcMode::Investigate, FString::Printf(TEXT("Vede: %s"), *ReportWhat), TEXT("Decidere se avvisare Mr Whitmore"));
            Timer = 3.5f;
        }
        else if (!bSaw && bHeard && Mode == ENpcMode::Routine)
        {
            SetMode(ENpcMode::Investigate, TEXT("Sente un rumore e si volta"), TEXT("Capire che cosa succede"));
            StopMovement();
            SetFocalPoint(E.Where, EAIFocusPriority::Gameplay);
            Timer = 2.5f;
        }
    }
}

void AMeridianNPCController::OnInformed(const FString& What)
{
    if (CharId != TEXT("arthur")) return;
    StopMovement();
    if (AActor* O = OtherNpc()) SetFocus(O, EAIFocusPriority::Gameplay);
    Speak(TEXT("report_reply"));
    SetMode(ENpcMode::CheckDrawer, FString::Printf(TEXT("Eleanor gli riferisce: %s"), *What), TEXT("Controllare il cassetto della scrivania"));
    Timer = 1.5f;
}

void AMeridianNPCController::BeginListen()
{
    if (Mode != ENpcMode::Listen) BeforeListen = Mode;
    StopMovement();
    bMoving = false;
    FacePlayer();
    SetMode(ENpcMode::Listen, TEXT("Il detective gli rivolge la parola"), TEXT("Rispondere al detective"));
}

void AMeridianNPCController::Errand(const FString& Kind, const FVector& Where, float Hold, const FString& Reason)
{
    ErrandKind = Kind;
    ErrandHold = Hold;
    ErrandWhere = Where;
    ClearFocus(EAIFocusPriority::Gameplay);
    SetMode(ENpcMode::Errand, Reason, Kind);
    if (Kind == TEXT("approach") || Kind == TEXT("summoned"))
    {
        if (APawn* P = PlayerPawn()) GoToActor(P, Kind == TEXT("approach") ? 95.f : 140.f);
    }
    else GoTo(Where, 25.f);
    RepathTimer = 1.f;
}

void AMeridianNPCController::TickErrand(float Dt)
{
    APawn* P = PlayerPawn();
    const bool bToPlayer = ErrandKind == TEXT("approach") || ErrandKind == TEXT("summoned");
    if (Step == 0)
    {
        RepathTimer -= Dt;
        const float Need = ErrandKind == TEXT("approach") ? 130.f : 180.f;
        const bool bThere = bToPlayer ? (P && FVector::Dist2D(GetPawn()->GetActorLocation(), P->GetActorLocation()) < Need)
                                      : (!bMoving && FVector::Dist2D(GetPawn()->GetActorLocation(), ErrandWhere) < 80.f);
        if (bThere)
        {
            StopMovement();
            bMoving = false;
            Step = 1;
            Timer = ErrandHold;
            if (bToPlayer) FacePlayer();
            if (Director.IsValid()) Director->NpcDecision(CharId, ModeName(), TEXT("Arrivato"), ErrandKind);
            if (ErrandKind == TEXT("approach") && Director.IsValid() && Director->Talking == CharId)
            {
                SetMode(ENpcMode::Listen, TEXT("Si è avvicinato al detective"), TEXT("Rispondere al detective"));
                return;
            }
            if (ErrandKind == TEXT("summoned")) Speak(TEXT("summoned"));
            return;
        }
        if (bToPlayer && P && (RepathTimer <= 0.f || !bMoving)) { GoToActor(P, ErrandKind == TEXT("approach") ? 95.f : 140.f); RepathTimer = 1.f; }
        else if (!bToPlayer && !bMoving && RouteRetries < 3) { ++RouteRetries; GoTo(ErrandWhere, 25.f); }
        else if (!bToPlayer && !bMoving) { Step = 1; Timer = ErrandHold; }
        return;
    }
    if (bToPlayer) FacePlayer();
    if (Timer > 0.f) return;
    RouteRetries = 0;
    ClearFocus(EAIFocusPriority::Gameplay);
    SetMode(ENpcMode::Routine, TEXT("Commissione conclusa: riprende le sue faccende"), FString());
    Waypoint = FMath::Max(Waypoint - 1, -1);
}

void AMeridianNPCController::EndListen()
{
    ClearFocus(EAIFocusPriority::Gameplay);
    if (BeforeListen == ENpcMode::Errand && ErrandKind != TEXT("approach")) { SetMode(ENpcMode::Errand, TEXT("Fine del colloquio"), ErrandKind); Step = 1; Timer = 20.f; return; }
    const bool bAlert = BeforeListen == ENpcMode::Search || BeforeListen == ENpcMode::CheckDrawer;
    SetMode(bAlert ? BeforeListen : ENpcMode::Routine, TEXT("Fine del colloquio"), FString());
    Waypoint = FMath::Max(Waypoint - 1, -1);
    Cooldown = FMath::Max(Cooldown, 4.f);
}

// ---------------------------------------------------------------- behaviour
void AMeridianNPCController::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (!Director.IsValid() || !Def || !GetPawn()) return;
    if (Director->bScripted && Timer >= 999.f && Mode == ENpcMode::Routine) return;   // placed by a test
    Timer -= DeltaSeconds;
    Cooldown -= DeltaSeconds;
    if (Mode == ENpcMode::Listen) { FacePlayer(); return; }
    if (Mode == ENpcMode::Errand) { TickErrand(DeltaSeconds); return; }
    if (CharId == TEXT("arthur")) TickButler(DeltaSeconds);
    else TickMaid(DeltaSeconds);
}

void AMeridianNPCController::TickRoutine(float Dt)
{
    if (!Def->Routine.Num()) return;
    if (bMoving) return;
    if (Step == 1)
    {
        const FAIWaypoint& W = Def->Routine[Waypoint];
        // Stopped short (blocked by someone in the way): try the route again, up to three times.
        if (FVector::Dist2D(GetPawn()->GetActorLocation(), FVector(W.Pos, 0.f)) > 60.f && RouteRetries < 3)
        {
            ++RouteRetries;
            GoTo(FVector(W.Pos, 0.f), 15.f);
            return;
        }
        RouteRetries = 0;
        // Arrived at the waypoint: face the activity and dwell.
        FaceYaw(W.Yaw);
        Timer = W.Dwell;
        Step = 2;
        if (Director.IsValid()) Director->NpcDecision(CharId, TEXT("Routine"), W.Activity, W.Activity);
        if (W.Action == TEXT("check_drawer") && Director.IsValid())
        {
            const ENpcAction R = Director->NpcAction(CharId, TEXT("check_drawer"));
            if (R == ENpcAction::LetterMissing)
            {
                SetMode(ENpcMode::Search, TEXT("La lettera nel cassetto è sparita: va a cercare il detective"), TEXT("Trovare il detective e capire se ha preso la lettera"));
                return;
            }
        }
        return;
    }
    if (Timer > 0.f) return;
    Waypoint = (Waypoint + 1) % Def->Routine.Num();
    const FAIWaypoint& W = Def->Routine[Waypoint];
    ClearFocus(EAIFocusPriority::Gameplay);
    GoTo(FVector(W.Pos, 0.f), 15.f);
    Step = 1;
    if (!bMoving) { Step = 1; }
}

void AMeridianNPCController::TickButler(float Dt)
{
    APawn* P = PlayerPawn();
    AMeridianAIDirector* D = Director.Get();
    const FVector Drawer = D->Anchor(TEXT("drawer"));
    const FVector DrawerFront = Drawer + FVector(55.f, 0.f, 0.f);
    if (!D->HasFlag(TEXT("drawer"), TEXT("open"))) { bDrawerWarned = bAskedAside = false; CloseTries = 0; }
    switch (Mode)
    {
    case ENpcMode::Routine:
    case ENpcMode::Guard:
        // Perception, not magic: he reacts to an open drawer only when he can see it with the detective beside it.
        if (P && Cooldown <= 0.f && D->HasFlag(TEXT("drawer"), TEXT("open")) && FVector::Dist2D(P->GetActorLocation(), Drawer) < 230.f && CanSee(P))
        {
            ++Interventions;
            StopMovement();
            if (!bDrawerWarned)
            {
                // The first time he speaks; this opening of the drawer has been dealt with in words.
                bDrawerWarned = true;
                SetMode(ENpcMode::Intervene, TEXT("Si accorge del cassetto aperto con il detective accanto"), TEXT("Impedire che il detective trovi la lettera"));
                FacePlayer();
                D->NpcNotice(CharId, TEXT("Hai visto il cassetto della scrivania del padrone aperto, con il detective accanto, e glielo hai fatto notare."), TEXT("drawer_open_noticed"));
                Speak(TEXT("drawer_open_seen"));
            }
            else
            {
                // Already said: he does not repeat himself, he goes back to close it.
                SetMode(ENpcMode::Intervene, TEXT("Il cassetto è ancora aperto: torna a richiuderlo"), TEXT("Richiudere il cassetto"));
                Step = 1;
                bMoving = false;
            }
            return;
        }
        if (Mode == ENpcMode::Guard)
        {
            if (P) SetFocus(P, EAIFocusPriority::Gameplay);
            if (Timer <= 0.f) { SetMode(ENpcMode::Routine, TEXT("Torna alle sue faccende, tenendo d'occhio il detective"), TEXT("Tornare alle faccende")); Waypoint = 1; }
            return;
        }
        TickRoutine(Dt);
        return;
    case ENpcMode::Investigate:
        if (P && !bDrawerWarned && D->HasFlag(TEXT("drawer"), TEXT("open")) && FVector::Dist2D(P->GetActorLocation(), Drawer) < 230.f && CanSee(P))
        {
            ++Interventions;
            bDrawerWarned = true;
            SetMode(ENpcMode::Intervene, TEXT("Voltandosi vede il cassetto aperto e il detective accanto"), TEXT("Impedire che il detective trovi la lettera"));
            FacePlayer();
            D->NpcNotice(CharId, TEXT("Hai visto il cassetto della scrivania del padrone aperto, con il detective accanto, e glielo hai fatto notare."), TEXT("drawer_open_noticed"));
            Speak(TEXT("drawer_open_seen"));
            return;
        }
        if (Timer <= 0.f) { ClearFocus(EAIFocusPriority::Gameplay); SetMode(ENpcMode::Routine, TEXT("Non vede nulla di strano"), FString()); Waypoint = FMath::Max(Waypoint - 1, -1); }
        return;
    case ENpcMode::Intervene:
        // 0: stop and turn (done on entry) - 1: approach the detective - 2: reach the drawer - 3: close it - then guard.
        if (Step == 0) { if (Timer < -0.6f) { GoToActor(P, 110.f); Step = 1; RepathTimer = 1.f; } return; }
        if (Step == 1)
        {
            RepathTimer -= Dt;
            if (bMoving && RepathTimer <= 0.f) { GoToActor(P, 110.f); RepathTimer = 1.f; }
            if (!bMoving || (P && FVector::Dist2D(GetPawn()->GetActorLocation(), P->GetActorLocation()) < 140.f))
            {
                StopMovement();
                if (!D->HasFlag(TEXT("drawer"), TEXT("open"))) { FacePlayer(); Step = 4; Timer = 0.f; }
                else { GoTo(DrawerFront, 20.f); Step = 2; CloseTries = 0; }
            }
            return;
        }
        if (Step == 2 && !bMoving)
        {
            // Did he get there? The detective may be standing where he needs to be (VIII-0C playtest: 213 cm).
            if (FVector::Dist2D(GetPawn()->GetActorLocation(), Drawer) > 160.f && D->HasFlag(TEXT("drawer"), TEXT("open")))
            {
                if (PlayerBlocksDrawer(DrawerFront)) { Step = 5; return; }
                if (CloseTries >= 2) { Step = 4; Cooldown = 25.f; return; }   // unreachable for another reason: keep watch
                ++CloseTries;
                GoTo(DrawerFront, 20.f);
                return;
            }
            FaceYaw(180.f);
            Step = 3;
            Timer = 0.6f;
            return;
        }
        if (Step == 3 && Timer <= 0.f)
        {
            // He speaks of closing it only when he really does.
            if (D->NpcAction(CharId, TEXT("close_drawer")) == ENpcAction::Done) Speak(TEXT("drawer_close"));
            FacePlayer();
            Step = 4;
            Timer = 0.f;
            return;
        }
        if (Step == 5)
        {
            // Blocked by the detective: ask once to step aside, then wait for room, then close it.
            FacePlayer();
            if (!bAskedAside) { bAskedAside = true; Speak(TEXT("drawer_blocked")); }
            Timer = 15.f;
            Step = 6;
            return;
        }
        if (Step == 6)
        {
            if (!D->HasFlag(TEXT("drawer"), TEXT("open"))) { Step = 4; return; }
            if (!PlayerBlocksDrawer(DrawerFront)) { GoTo(DrawerFront, 20.f); Step = 2; return; }
            FacePlayer();
            if (Timer <= 0.f) { Step = 4; Cooldown = 25.f; }   // he gives up for now and keeps watch
            return;
        }
        if (Step == 4)
        {
            SetMode(ENpcMode::Guard, TEXT("Resta accanto alla scrivania a sorvegliare il detective"), TEXT("Sorvegliare la scrivania"));
            Timer = 20.f;
            Cooldown = FMath::Max(Cooldown, 6.f);
        }
        return;
    case ENpcMode::CheckDrawer:
        if (Step == 0 && Timer <= 0.f) { ClearFocus(EAIFocusPriority::Gameplay); GoTo(DrawerFront, 20.f); Step = 1; return; }
        if (Step == 1 && !bMoving)
        {
            FaceYaw(180.f);
            const ENpcAction R = D->NpcAction(CharId, TEXT("check_drawer"));
            if (R == ENpcAction::LetterMissing)
                SetMode(ENpcMode::Search, TEXT("La lettera nel cassetto è sparita: va a cercare il detective"), TEXT("Trovare il detective e capire se ha preso la lettera"));
            else { SetMode(ENpcMode::Guard, TEXT("La lettera è al suo posto; resta a sorvegliare"), TEXT("Sorvegliare la scrivania")); Timer = 15.f; }
        }
        return;
    case ENpcMode::Search:
        RepathTimer -= Dt;
        if (P && FVector::Dist2D(GetPawn()->GetActorLocation(), P->GetActorLocation()) < 170.f)
        {
            StopMovement();
            SetMode(ENpcMode::Confront, TEXT("Raggiunge il detective"), TEXT("Capire se il detective ha preso la lettera"));
            FacePlayer();
            Speak(TEXT("letter_missing"));
            Timer = 12.f;
            return;
        }
        if (RepathTimer <= 0.f || !bMoving) { GoToActor(P, 120.f); RepathTimer = 1.f; }
        return;
    case ENpcMode::Confront:
        FacePlayer();
        if (Timer <= 0.f)
        {
            SetMode(ENpcMode::Guard, TEXT("Tiene d'occhio il detective"), TEXT("Non perdere di vista il detective"));
            Timer = 25.f;
        }
        return;
    default:
        SetMode(ENpcMode::Routine, TEXT("Riprende la routine"), FString());
        return;
    }
}

void AMeridianNPCController::TickMaid(float Dt)
{
    AActor* Butler = OtherNpc();
    switch (Mode)
    {
    case ENpcMode::Routine:
        TickRoutine(Dt);
        return;
    case ENpcMode::Investigate:
        if (Timer > 0.f) return;
        ClearFocus(EAIFocusPriority::Gameplay);
        if (!ReportWhat.IsEmpty() && Butler)
        {
            // She does not know what is in the drawer: she reports only what she saw, to the man she trusts.
            SetMode(ENpcMode::Report, TEXT("Decide di avvisare Mr Whitmore"), TEXT("Avvisare Mr Whitmore"));
            GoToActor(Butler, 130.f);
            RepathTimer = 1.f;
            return;
        }
        SetMode(ENpcMode::Routine, TEXT("Torna alle sue faccende"), FString());
        Waypoint = FMath::Max(Waypoint - 1, -1);
        return;
    case ENpcMode::Report:
        RepathTimer -= Dt;
        if (Butler && FVector::Dist2D(GetPawn()->GetActorLocation(), Butler->GetActorLocation()) < 170.f)
        {
            StopMovement();
            SetFocus(Butler, EAIFocusPriority::Gameplay);
            Speak(TEXT("report"));
            if (Director.IsValid()) Director->NpcInform(CharId, TEXT("arthur"), ReportWhat);
            ReportWhat.Reset();
            SetMode(ENpcMode::Guard, TEXT("Ha avvisato Mr Whitmore"), TEXT("Restare in disparte"));
            Timer = 5.f;
            return;
        }
        if (Butler && (RepathTimer <= 0.f || !bMoving)) { GoToActor(Butler, 130.f); RepathTimer = 1.f; }
        return;
    case ENpcMode::Guard:
        if (Timer <= 0.f) { ClearFocus(EAIFocusPriority::Gameplay); SetMode(ENpcMode::Routine, TEXT("Torna alle sue faccende"), FString()); }
        return;
    default:
        SetMode(ENpcMode::Routine, TEXT("Riprende la routine"), FString());
        return;
    }
}
