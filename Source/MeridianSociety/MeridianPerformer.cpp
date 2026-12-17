#include "MeridianPerformer.h"
#include "Components/SkeletalMeshComponent.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimNodeBase.h"
#include "Animation/AnimationPoseData.h"
#include "AnimationRuntime.h"
#include "TwoBoneIK.h"
#include "BonePose.h"
#include "GameFramework/Actor.h"
#include "HAL/PlatformTime.h"

DEFINE_LOG_CATEGORY_STATIC(LogMeridianPerf, Log, All);

// ================================================================ performer component
UMeridianPerformer::UMeridianPerformer()
{
    PrimaryComponentTick.bCanEverTick = true;
    PrimaryComponentTick.TickGroup = TG_PrePhysics;
}

FPerfLibrary& UMeridianPerformer::Library()
{
    static FPerfLibrary Lib;
    static bool bLoaded = false;
    if (!bLoaded)
    {
        bLoaded = true;
        if (!Lib.Load(FPerfLibrary::DefaultDir()))
            for (const FString& E : Lib.Errors) UE_LOG(LogMeridianPerf, Error, TEXT("Performance library: %s"), *E);
        UE_LOG(LogMeridianPerf, Log, TEXT("Performance library: %d expressions, %d micro, %d gestures, %d presets, %d profiles, %d voice cues"),
            Lib.Expressions.Num(), Lib.Micros.Num(), Lib.Gestures.Num(), Lib.Presets.Num(), Lib.Profiles.Num(), Lib.VoiceCues.Num());
    }
    return Lib;
}

bool UMeridianPerformer::ReloadLibrary()
{
    FPerfLibrary& Lib = Library();
    Lib = FPerfLibrary();
    return Lib.Load(FPerfLibrary::DefaultDir());
}

void UMeridianPerformer::Setup(const FString& InCharId, USkeletalMeshComponent* InBody, USkeletalMeshComponent* InFace, int32 Seed)
{
    CharId = InCharId;
    Body = InBody;
    // MetaHuman meshes face +Y: turn the body so the character faces its actor's forward (+X)
    if (InBody) InBody->SetRelativeRotation(FRotator(0.f, -90.f, 0.f));
    Face = InFace;
    FPerfLibrary& Lib = Library();
    FPerfProfile P;
    if (const FPerfProfile* Found = Lib.Profiles.Find(CharId)) P = *Found;
    P.Character = CharId;
    Model.Init(&Lib, P, Seed);
}

FVector UMeridianPerformer::EyeLocation() const
{
    if (USkeletalMeshComponent* F = Face.Get())
    {
        const int32 L = F->GetBoneIndex(TEXT("FACIAL_L_Eye")), R = F->GetBoneIndex(TEXT("FACIAL_R_Eye"));
        if (L != INDEX_NONE && R != INDEX_NONE) return (F->GetBoneLocation(TEXT("FACIAL_L_Eye")) + F->GetBoneLocation(TEXT("FACIAL_R_Eye"))) * 0.5f;
    }
    if (USkeletalMeshComponent* B = Body.Get()) return B->GetBoneLocation(TEXT("head")) + GetOwner()->GetActorForwardVector() * 9.f + FVector(0, 0, 6.f);
    return GetOwner() ? GetOwner()->GetActorLocation() + FVector(0, 0, 165.f) : FVector::ZeroVector;
}

void UMeridianPerformer::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
    Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
    const double T0 = FPlatformTime::Seconds();
    AActor* Owner = GetOwner();
    if (!Owner) return;
    const FVector Eye = EyeLocation();
    const FQuat ActorQ = Owner->GetActorQuat();
    FPerfWorld W;
    W.Points.Reserve(Points.Num() + 1);
    for (const TPair<FString, FVector>& KV : Points)
    {
        const FVector L = ActorQ.UnrotateVector(KV.Value - Eye);
        FPerfGazePoint P;
        P.Name = KV.Key;
        P.Yaw = FMath::RadiansToDegrees(FMath::Atan2(L.Y, L.X));
        P.Pitch = FMath::RadiansToDegrees(FMath::Atan2(L.Z, FVector2D(L.X, L.Y).Size()));
        P.Distance = L.Size();
        P.bValid = true;
        W.Points.Add(P);
    }
    {
        FPerfGazePoint F;
        F.Name = TEXT("forward"); F.Yaw = 0.f; F.Pitch = -6.f; F.Distance = 300.f; F.bValid = true;
        W.Points.Add(F);
        FPerfGazePoint Fl;
        Fl.Name = TEXT("floor"); Fl.Yaw = 0.f; Fl.Pitch = -40.f; Fl.Distance = 200.f; Fl.bValid = true;
        if (!Points.Contains(TEXT("floor"))) W.Points.Add(Fl);
    }
    if (USkeletalMeshComponent* B = Body.Get())
    {
        // the right cuff, for ADJUST_CUFF (the eyes follow the hand)
        const FVector Cuff = B->GetBoneLocation(TEXT("hand_r"));
        const FVector L = ActorQ.UnrotateVector(Cuff - Eye);
        FPerfGazePoint C;
        C.Name = TEXT("cuff");
        C.Yaw = FMath::RadiansToDegrees(FMath::Atan2(L.Y, L.X));
        C.Pitch = FMath::RadiansToDegrees(FMath::Atan2(L.Z, FVector2D(L.X, L.Y).Size()));
        C.Distance = L.Size();
        C.bValid = !Cuff.IsNearlyZero();
        W.Points.Add(C);
    }
    W.bTalking = bTalking;
    W.bSpeaking = bSpeaking;
    W.bDetectiveNear = DetectiveDistance < 350.f;
    Model.Tick(DeltaTime, W);
    LastWorld = MoveTemp(W);
    Frame = Model.Frame();
    if (USkeletalMeshComponent* B = Body.Get())
    {
        ComponentToActor = ActorQ.Inverse() * B->GetComponentQuat();
        ComponentInActor = B->GetComponentTransform().GetRelativeTransform(Owner->GetActorTransform());
    }
    LastTickMs = (FPlatformTime::Seconds() - T0) * 1000.0;
}

// ================================================================ animation instance
FAnimInstanceProxy* UMeridianPerfAnimInstance::CreateAnimInstanceProxy()
{
    return new FMeridianPerfAnimProxy(this);
}

void UMeridianPerfAnimInstance::NativeInitializeAnimation()
{
    Super::NativeInitializeAnimation();
    if (!Idle) Idle = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Meridian/Characters/Arthur/Anim/AS_Arthur_StandIdle.AS_Arthur_StandIdle"));
    if (!Walk) Walk = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Meridian/Characters/Arthur/Anim/AS_Arthur_WalkFwd.AS_Arthur_WalkFwd"));
}

void FMeridianPerfAnimProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
    FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);
    UMeridianPerfAnimInstance* I = CastChecked<UMeridianPerfAnimInstance>(InAnimInstance);
    Idle = I->Idle;
    Walk = I->Walk;
    bPerformance = false;
    AActor* Owner = I->GetOwningActor();
    if (UMeridianPerformer* P = Owner ? Owner->FindComponentByClass<UMeridianPerformer>() : nullptr)
    {
        bPerformance = P->bPerformanceOn;
        bBody = P->bBodyLayerOn;
        Frame = P->Frame;
        CompToActor = P->ComponentToActor;
        CompInActor = P->ComponentInActor;
        Speed = P->MoveSpeed;
    }
}

void FMeridianPerfAnimProxy::Update(float DeltaSeconds)
{
    IdleTime += DeltaSeconds;
    const float WantWalk = FMath::Clamp((Speed - 10.f) / 40.f, 0.f, 1.f);
    WalkWeight = FMath::FInterpTo(WalkWeight, WantWalk, DeltaSeconds, 6.f);
    // the template walk covers about 150 cm/s at rate 1
    WalkTime += DeltaSeconds * FMath::Clamp(Speed / 150.f, 0.55f, 1.4f);
}

namespace
{
    struct FChain
    {
        FCompactPose& Pose;
        const FBoneContainer& BC;
        explicit FChain(FCompactPose& P) : Pose(P), BC(P.GetBoneContainer()) {}
        FCompactPoseBoneIndex Find(const TCHAR* Name) const
        {
            const int32 Mesh = BC.GetPoseBoneIndexForBoneName(FName(Name));
            return Mesh == INDEX_NONE ? FCompactPoseBoneIndex(INDEX_NONE) : BC.MakeCompactPoseIndex(FMeshPoseBoneIndex(Mesh));
        }
        FTransform CS(FCompactPoseBoneIndex I) const
        {
            FTransform T = FTransform::Identity;
            while (I.IsValid()) { T = T * Pose[I]; I = BC.GetParentBoneIndex(I); }
            return T;
        }
        /** Rotate a bone about its own pivot by a component-space rotation, and/or move it by a component-space offset. */
        void Apply(const TCHAR* Name, const FQuat& DeltaCS, const FVector& OffsetCS = FVector::ZeroVector)
        {
            const FCompactPoseBoneIndex I = Find(Name);
            if (!I.IsValid()) return;
            const FCompactPoseBoneIndex Parent = BC.GetParentBoneIndex(I);
            const FTransform ParentCS = Parent.IsValid() ? CS(Parent) : FTransform::Identity;
            const FQuat PQ = ParentCS.GetRotation();
            FTransform& L = Pose[I];
            L.SetRotation((PQ.Inverse() * DeltaCS * PQ * L.GetRotation()).GetNormalized());
            if (!OffsetCS.IsNearlyZero()) L.AddToTranslation(ParentCS.InverseTransformVectorNoScale(OffsetCS));
        }
    };
    inline float Rad(float Deg) { return FMath::DegreesToRadians(Deg); }
}

bool FMeridianPerfAnimProxy::Evaluate(FPoseContext& Output)
{
    if (Idle)
    {
        FAnimationPoseData Data(Output);
        Idle->GetAnimationPose(Data, FAnimExtractContext(FMath::Fmod(IdleTime, double(FMath::Max(Idle->GetPlayLength(), 0.1f))), false));
        if (Walk && WalkWeight > 0.01f)
        {
            FPoseContext WalkPose(Output);
            FAnimationPoseData WalkData(WalkPose);
            Walk->GetAnimationPose(WalkData, FAnimExtractContext(FMath::Fmod(WalkTime, double(FMath::Max(Walk->GetPlayLength(), 0.1f))), false));
            FAnimationRuntime::BlendTwoPosesTogetherInPlace(Data, WalkData, 1.f - WalkWeight);
        }
    }
    else Output.ResetToRefPose();
    if (!bPerformance) return true;

    // ---- procedural body layer, rotations expressed in actor space (X forward, Y right, Z up) then moved to component space
    const FQuat C2A = CompToActor, A2C = CompToActor.Inverse();
    auto ToCS = [&](const FQuat& QA) { return A2C * QA * C2A; };
    auto Yaw = [](float D) { return FQuat(FVector::UpVector, Rad(D)); };          // + turns right
    auto Pitch = [](float D) { return FQuat(FVector::RightVector, Rad(-D)); };    // + looks up
    auto Roll = [](float D) { return FQuat(FVector::ForwardVector, Rad(-D)); };   // + tilts to the right ear
    FChain Chain(Output.Pose);
    if (bBody)
    {
        const float Br = Frame.Breath * Frame.BreathDepth;
        const float Still = 1.f - WalkWeight;
        // breathing: chest rises, shoulders follow slightly, the neck compensates so the head stays steady
        Chain.Apply(TEXT("spine_03"), ToCS(Pitch(0.55f * Br * Still)));
        Chain.Apply(TEXT("spine_04"), ToCS(Pitch(0.45f * Br * Still)));
        Chain.Apply(TEXT("neck_01"), ToCS(Pitch(-0.8f * Br * Still)));
        // posture: forward / backward lean from the lower spine
        Chain.Apply(TEXT("spine_01"), ToCS(Pitch(-3.5f * Frame.Lean * Still)));
        // weight shift: pelvis slides and rolls a little, the spine rebalances
        Chain.Apply(TEXT("pelvis"), ToCS(Roll(1.4f * Frame.WeightShift * Still)), C2A.Inverse().RotateVector(FVector(0.f, 1.2f * Frame.WeightShift * Still, 0.f)));
        Chain.Apply(TEXT("spine_02"), ToCS(Roll(-1.2f * Frame.WeightShift * Still)));
        // torso turn
        Chain.Apply(TEXT("spine_02"), ToCS(Yaw(Frame.TorsoYaw * 0.3f)));
        Chain.Apply(TEXT("spine_03"), ToCS(Yaw(Frame.TorsoYaw * 0.35f)));
        Chain.Apply(TEXT("spine_04"), ToCS(Yaw(Frame.TorsoYaw * 0.35f)));
        // shoulders: tension raises and draws the clavicles in; breathing lifts them a touch
        const float Sh = 5.5f * Frame.ShoulderTension + 0.6f * FMath::Max(0.f, Br);
        Chain.Apply(TEXT("clavicle_l"), ToCS(FQuat(FVector::ForwardVector, Rad(-Sh)) * FQuat(FVector::UpVector, Rad(-1.5f * Frame.ShoulderTension))));
        Chain.Apply(TEXT("clavicle_r"), ToCS(FQuat(FVector::ForwardVector, Rad(Sh)) * FQuat(FVector::UpVector, Rad(1.5f * Frame.ShoulderTension))));
        // arms drawn in under tension (hands close to the body)
        const float Arm = 6.f * Frame.ArmTension;
        Chain.Apply(TEXT("upperarm_l"), ToCS(FQuat(FVector::ForwardVector, Rad(Arm))));
        Chain.Apply(TEXT("upperarm_r"), ToCS(FQuat(FVector::ForwardVector, Rad(-Arm))));
    }
    // arm gestures: two-bone IK of each arm toward a hand position in actor space (X forward, Y right, Z up, cm from
    // the feet), blended in by the gesture weight. Provisional: no finger poses, no collision with the clothes.
    if (bBody)
    {
        const FTransform A2CT = CompInActor.Inverse();
        auto SolveArm = [&](const TCHAR* Up, const TCHAR* Lo, const TCHAR* Ha, const FVector& HandA, const FVector& PoleA, float W)
        {
            if (W <= 0.001f) return;
            const FCompactPoseBoneIndex iU = Chain.Find(Up), iL = Chain.Find(Lo), iH = Chain.Find(Ha);
            if (!iU.IsValid() || !iL.IsValid() || !iH.IsValid()) return;
            if (Chain.BC.GetParentBoneIndex(iL) != iU || Chain.BC.GetParentBoneIndex(iH) != iL) return;
            const FCompactPoseBoneIndex iP = Chain.BC.GetParentBoneIndex(iU);
            const FTransform ParentCS = iP.IsValid() ? Chain.CS(iP) : FTransform::Identity;
            FTransform UCS = Output.Pose[iU] * ParentCS;
            FTransform LCS = Output.Pose[iL] * UCS;
            FTransform HCS = Output.Pose[iH] * LCS;
            const FVector Eff = FMath::Lerp(HCS.GetLocation(), A2CT.TransformPosition(HandA), FMath::Clamp(W, 0.f, 1.f));
            AnimationCore::SolveTwoBoneIK(UCS, LCS, HCS, A2CT.TransformPosition(PoleA), Eff, false, 1.0, 1.0);
            Output.Pose[iU] = UCS.GetRelativeTransform(ParentCS);
            Output.Pose[iL] = LCS.GetRelativeTransform(UCS);
            Output.Pose[iH] = HCS.GetRelativeTransform(LCS);
        };
        // adjusting the right cuff: right forearm forward, the left hand at the right wrist
        SolveArm(TEXT("upperarm_r"), TEXT("lowerarm_r"), TEXT("hand_r"), FVector(24.f, 6.f, 106.f), FVector(0.f, 40.f, 108.f), Frame.Cuff);
        SolveArm(TEXT("upperarm_l"), TEXT("lowerarm_l"), TEXT("hand_l"), FVector(23.f, 1.f, 110.f), FVector(5.f, -40.f, 105.f), Frame.Cuff);
        // arms crossed on the chest
        SolveArm(TEXT("upperarm_r"), TEXT("lowerarm_r"), TEXT("hand_r"), FVector(15.f, -19.f, 123.f), FVector(10.f, 45.f, 112.f), Frame.CrossArms);
        SolveArm(TEXT("upperarm_l"), TEXT("lowerarm_l"), TEXT("hand_l"), FVector(12.f, 19.f, 127.f), FVector(10.f, -45.f, 112.f), Frame.CrossArms);
        // hands clasped in front (butler's rest)
        SolveArm(TEXT("upperarm_r"), TEXT("lowerarm_r"), TEXT("hand_r"), FVector(17.f, 0.f, 99.f), FVector(-5.f, 35.f, 112.f), Frame.Clasp);
        SolveArm(TEXT("upperarm_l"), TEXT("lowerarm_l"), TEXT("hand_l"), FVector(17.f, 3.f, 98.f), FVector(-5.f, -35.f, 112.f), Frame.Clasp);
        // HAND_TO_CHIN is not solved here: it needs a hand pose (listed as a missing animation)
    }
    // head and neck: gaze, carriage and gestures, distributed down the chain so the turn looks natural
    const FQuat HeadA = Yaw(Frame.HeadYaw) * Pitch(Frame.HeadPitch) * Roll(Frame.HeadRoll);
    const float Share[4] = { 0.1f, 0.22f, 0.26f, 0.42f };
    const TCHAR* Bones[4] = { TEXT("spine_05"), TEXT("neck_01"), TEXT("neck_02"), TEXT("head") };
    for (int32 i = 0; i < 4; ++i) Chain.Apply(Bones[i], ToCS(FQuat::Slerp(FQuat::Identity, HeadA, Share[i])));

    for (const TPair<FName, float>& C : Frame.Curves) Output.Curve.Set(C.Key, C.Value);
    return true;
}
