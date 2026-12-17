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
    /** Direction of finger flexion along the knuckle line; flipped with -MeridianCurlFlip while checking a new skeleton. */
    // Read on first use, never during static initialisation: in a packaged (monolithic) build statics run before the
    // engine has set up the command line, and reading it there stops the game at launch.
    FVector CrossTarget(bool bRight)
    {
        static const FVector R = []{ FVector V(15.f, -10.f, 124.f); FString S; if (FParse::Value(FCommandLine::Get(), TEXT("MeridianCrossR="), S)) V.InitFromString(S); return V; }();
        static const FVector L = []{ FVector V(13.f, 11.f, 118.f); FString S; if (FParse::Value(FCommandLine::Get(), TEXT("MeridianCrossL="), S)) V.InitFromString(S); return V; }();
        return bRight ? R : L;
    }
    float CurlSignValue()
    {
        static const float V = FParse::Param(FCommandLine::Get(), TEXT("MeridianCurlFlip")) ? 1.f : -1.f;   // -1 verified on the MetaHuman hand
        return V;
    }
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
    // the chest as the idle animation leaves it: the arm targets are authored against it, then follow whatever the
    // procedural layer does to the trunk (twist toward the gaze, lean, carriage, sagging)
    const FCompactPoseBoneIndex iChest = Chain.Find(TEXT("spine_05"));
    const FTransform ChestBase = iChest.IsValid() ? Chain.CS(iChest) : FTransform::Identity;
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
        // carriage: chest up and shoulders back when composed, sunken when sad or ashamed; the neck keeps the head level
        const float Up = Frame.Upright * Still;
        Chain.Apply(TEXT("spine_03"), ToCS(Pitch(1.6f * Up)));
        Chain.Apply(TEXT("spine_04"), ToCS(Pitch(1.4f * Up)));
        Chain.Apply(TEXT("neck_01"), ToCS(Pitch(-2.2f * Up)));
        Chain.Apply(TEXT("clavicle_l"), ToCS(FQuat(FVector::UpVector, Rad(-2.5f * FMath::Max(0.f, Up)))));
        Chain.Apply(TEXT("clavicle_r"), ToCS(FQuat(FVector::UpVector, Rad(2.5f * FMath::Max(0.f, Up)))));
        // stance: the template idle stands with the feet wide apart; draw the legs in a little (the feet stay flat)
        {
            const float In = 3.5f * Still;
            Chain.Apply(TEXT("thigh_l"), ToCS(FQuat(FVector::ForwardVector, Rad(In))));
            Chain.Apply(TEXT("thigh_r"), ToCS(FQuat(FVector::ForwardVector, Rad(-In))));
            Chain.Apply(TEXT("foot_l"), ToCS(FQuat(FVector::ForwardVector, Rad(-In))));
            Chain.Apply(TEXT("foot_r"), ToCS(FQuat(FVector::ForwardVector, Rad(In))));
        }
        // relaxed arms: closer to the body than the idle's A-pose, a little forward, elbows soft. They also lag behind
        // the weight shift and move with the breath, so they never hang like a mannequin's.
        {
            const float Sway = -1.2f * Frame.WeightShift * Still, Fwd = 3.f + 0.8f * Br;
            Chain.Apply(TEXT("upperarm_l"), ToCS(FQuat(FVector::ForwardVector, Rad(5.f + Sway)) * Pitch(Fwd)));
            Chain.Apply(TEXT("upperarm_r"), ToCS(FQuat(FVector::ForwardVector, Rad(-5.f + Sway)) * Pitch(Fwd)));
            Chain.Apply(TEXT("lowerarm_l"), ToCS(Pitch(15.f + 0.6f * Br)));
            Chain.Apply(TEXT("lowerarm_r"), ToCS(Pitch(15.f + 0.6f * Br)));
        }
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
        const FVector CrossR = CrossTarget(true), CrossL = CrossTarget(false);
        const FTransform ChestNow = iChest.IsValid() ? Chain.CS(iChest) : FTransform::Identity;
        // a component-space point carried along by the trunk, fully (K = 1, chest-high targets) or partly (hip-high)
        auto Follow = [&](const FVector& PCS, float K)
        {
            return FMath::Lerp(PCS, ChestNow.TransformPosition(ChestBase.InverseTransformPosition(PCS)), K);
        };
        const FQuat ChestTurn = ChestNow.GetRotation() * ChestBase.GetRotation().Inverse();
        // ArcA: an actor-space bulge added to the hand's path halfway through the blend, so a hand travelling between
        // the side and the front (or the back) goes round the hip instead of through it
        auto SolveArm = [&](const TCHAR* Up, const TCHAR* Lo, const TCHAR* Ha, const FVector& HandA, const FVector& PoleA, float W, float K, const FVector& ArcA)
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
            const float Wc = FMath::Clamp(W, 0.f, 1.f);
            const FVector Eff = FMath::Lerp(HCS.GetLocation(), Follow(A2CT.TransformPosition(HandA), K), Wc)
                + A2CT.TransformVector(ArcA) * (4.f * Wc * (1.f - Wc));
            AnimationCore::SolveTwoBoneIK(UCS, LCS, HCS, Follow(A2CT.TransformPosition(PoleA), K), Eff, false, 1.0, 1.0);
            Output.Pose[iU] = UCS.GetRelativeTransform(ParentCS);
            Output.Pose[iL] = LCS.GetRelativeTransform(UCS);
            Output.Pose[iH] = HCS.GetRelativeTransform(LCS);
        };
        // hand orientation for the resting poses: the fingers point along a direction and the palm faces another, in actor
        // space; measured on the hand itself (wrist to middle knuckle, and the knuckle line), so it suits either hand
        const FQuat A2CQ = CompToActor.Inverse();
        auto OrientHand = [&](const TCHAR* Sx, int32 Side, const FVector& AlongA, const FVector& PalmA, float W, float K)
        {
            if (W <= 0.001f) return;
            const FCompactPoseBoneIndex H = Chain.Find(*FString::Printf(TEXT("hand_%s"), Sx)), M1 = Chain.Find(*FString::Printf(TEXT("middle_01_%s"), Sx));
            const FCompactPoseBoneIndex I1 = Chain.Find(*FString::Printf(TEXT("index_01_%s"), Sx)), P1 = Chain.Find(*FString::Printf(TEXT("pinky_01_%s"), Sx));
            if (!H.IsValid() || !M1.IsValid() || !I1.IsValid() || !P1.IsValid()) return;
            const FVector HL = Chain.CS(H).GetLocation();
            const FVector Along = (Chain.CS(M1).GetLocation() - HL).GetSafeNormal();
            FVector Across = Chain.CS(P1).GetLocation() - Chain.CS(I1).GetLocation();
            Across = (Across - Along * FVector::DotProduct(Across, Along)).GetSafeNormal();
            const FVector Flex = Across * (Side == 1 ? -1.f : 1.f) * CurlSignValue();
            const FVector Palm = FVector::CrossProduct(Flex, Along).GetSafeNormal();
            const FQuat Turn = FQuat::Slerp(FQuat::Identity, ChestTurn, K);
            const FVector WantAlong = Turn.RotateVector(A2CQ.RotateVector(AlongA.GetSafeNormal())), WantPalm = Turn.RotateVector(A2CQ.RotateVector(PalmA.GetSafeNormal()));
            const FQuat Q1 = FQuat::FindBetweenNormals(Along, WantAlong);
            FVector P1v = Q1.RotateVector(Palm), P2v = WantPalm;
            P1v = (P1v - WantAlong * FVector::DotProduct(P1v, WantAlong)).GetSafeNormal();
            P2v = (P2v - WantAlong * FVector::DotProduct(P2v, WantAlong)).GetSafeNormal();
            const FQuat Q2 = (P1v.IsNearlyZero() || P2v.IsNearlyZero()) ? FQuat::Identity : FQuat::FindBetweenNormals(P1v, P2v);
            // the roll about the forearm is made by the forearm (pronation, supination), not by the wrist: split the
            // rotation into a twist about the forearm axis, given to the lower arm, and a swing left to the hand
            const FQuat Qw = FQuat::Slerp(FQuat::Identity, Q2 * Q1, FMath::Clamp(W, 0.f, 1.f));
            const FCompactPoseBoneIndex LA = Chain.Find(*FString::Printf(TEXT("lowerarm_%s"), Sx));
            FQuat Roll = FQuat::Identity;
            if (LA.IsValid())
            {
                const FVector Axis = (HL - Chain.CS(LA).GetLocation()).GetSafeNormal();
                FQuat Swing, Twist;
                Qw.ToSwingTwist(Axis, Swing, Twist);
                Roll = FQuat::Slerp(FQuat::Identity, Twist, 0.8f);
                Chain.Apply(*FString::Printf(TEXT("lowerarm_%s"), Sx), Roll);
            }
            Chain.Apply(*FString::Printf(TEXT("hand_%s"), Sx), Qw * Roll.Inverse());
        };
        // resting poses first, so a gesture blends from them: hands clasped in front (the butler's rest, also the
        // CLASP_HANDS gesture) and hands behind the back. Each is solved with its hand orientation; while one fades and
        // the other rises the weaker is solved first, so the stronger one decides the pose (a fading pose solved last
        // would drag the elbows back toward it, through the body)
        const float FrontW = FMath::Max(Frame.RestFront, Frame.Clasp);
        auto RestFrontPose = [&]()
        {
            SolveArm(TEXT("upperarm_r"), TEXT("lowerarm_r"), TEXT("hand_r"), FVector(16.f, 7.f, 99.f), FVector(-5.f, 35.f, 110.f), FrontW, 0.4f, FVector(12.f, 12.f, 0.f));
            SolveArm(TEXT("upperarm_l"), TEXT("lowerarm_l"), TEXT("hand_l"), FVector(14.f, -7.f, 97.f), FVector(-5.f, -35.f, 110.f), FrontW, 0.4f, FVector(12.f, -12.f, 0.f));
            // fingers down and inward, palms to the body, the right hand over the left
            OrientHand(TEXT("r"), 1, FVector(0.2f, -0.8f, -0.55f), FVector(-1.f, 0.f, 0.f), FrontW, 0.4f);
            OrientHand(TEXT("l"), 0, FVector(0.25f, 0.75f, -0.6f), FVector(-1.f, 0.f, 0.f), FrontW, 0.4f);
        };
        auto RestBehindPose = [&]()
        {
            SolveArm(TEXT("upperarm_r"), TEXT("lowerarm_r"), TEXT("hand_r"), FVector(-17.f, 7.f, 102.f), FVector(-45.f, 24.f, 114.f), Frame.RestBehind, 0.4f, FVector(-12.f, 12.f, 0.f));
            SolveArm(TEXT("upperarm_l"), TEXT("lowerarm_l"), TEXT("hand_l"), FVector(-18.f, -7.f, 101.f), FVector(-45.f, -24.f, 114.f), Frame.RestBehind, 0.4f, FVector(-12.f, -12.f, 0.f));
            // fingers inward and down, palms facing back, away from the body
            OrientHand(TEXT("r"), 1, FVector(-0.1f, -0.8f, -0.55f), FVector(-1.f, 0.f, 0.f), Frame.RestBehind, 0.4f);
            OrientHand(TEXT("l"), 0, FVector(-0.1f, 0.8f, -0.55f), FVector(-1.f, 0.f, 0.f), Frame.RestBehind, 0.4f);
        };
        if (FrontW >= Frame.RestBehind) { RestBehindPose(); RestFrontPose(); }
        else { RestFrontPose(); RestBehindPose(); }
        // adjusting the right cuff: right forearm forward, the left hand at the right wrist
        SolveArm(TEXT("upperarm_r"), TEXT("lowerarm_r"), TEXT("hand_r"), FVector(27.f, 9.f, 104.f), FVector(0.f, 40.f, 108.f), Frame.Cuff, 0.8f, FVector(10.f, 12.f, 0.f));
        SolveArm(TEXT("upperarm_l"), TEXT("lowerarm_l"), TEXT("hand_l"), FVector(18.f, -1.f, 113.f), FVector(5.f, -40.f, 105.f), Frame.Cuff, 0.8f, FVector(10.f, -12.f, 0.f));
        // the right hand forward, palm in and down; the left fingers come over the right cuff from above
        OrientHand(TEXT("r"), 1, FVector(1.f, 0.1f, -0.15f), FVector(0.f, -0.6f, -0.8f), Frame.Cuff, 0.8f);
        OrientHand(TEXT("l"), 0, FVector(0.35f, 0.6f, -0.7f), FVector(0.1f, 0.4f, -0.9f), Frame.Cuff, 0.8f);
        // arms crossed on the chest
        // the left forearm lies in front and lower, its hand tucked under the right arm; the right forearm lies above and
        // nearer the chest, its hand resting on the left upper arm. Elbows out and slightly forward, so the upper arms
        // clear the ribs and the forearms do not meet.
        SolveArm(TEXT("upperarm_r"), TEXT("lowerarm_r"), TEXT("hand_r"), CrossR, FVector(25.f, 60.f, 108.f), Frame.CrossArms, 1.f, FVector(14.f, 12.f, 0.f));
        SolveArm(TEXT("upperarm_l"), TEXT("lowerarm_l"), TEXT("hand_l"), CrossL, FVector(30.f, -60.f, 104.f), Frame.CrossArms, 1.f, FVector(14.f, -12.f, 0.f));
        OrientHand(TEXT("r"), 1, FVector(-0.6f, -0.75f, 0.1f), FVector(0.3f, -1.f, 0.f), Frame.CrossArms, 1.f);
        OrientHand(TEXT("l"), 0, FVector(-0.6f, 0.75f, 0.1f), FVector(0.3f, 1.f, 0.f), Frame.CrossArms, 1.f);
        // HAND_TO_CHIN is not solved here: it needs a hand pose (listed as a missing animation)
    }
    // hands: after the arm IK, so the fingers close whatever pose the arms are in
    if (bBody)
    {
        // fingers: each of index, middle, ring and pinky flexes toward the palm. The flexion axis is measured on the hand
        // itself (the line across the knuckles), so it is right for either hand and any hand orientation.
        const float Curl = Frame.FingerCurl;
        const float SegMax[3] = { 62.f, 88.f, 55.f };
        const float FingerShare[4] = { 0.85f, 1.f, 1.08f, 1.18f };   // the little finger curls most, as in a relaxed hand
        const TCHAR* Fingers[4] = { TEXT("index"), TEXT("middle"), TEXT("ring"), TEXT("pinky") };
        for (int32 Side = 0; Side < 2; ++Side)
        {
            const TCHAR* Sx = Side == 0 ? TEXT("l") : TEXT("r");
            const FCompactPoseBoneIndex I1 = Chain.Find(*FString::Printf(TEXT("index_01_%s"), Sx)), P1 = Chain.Find(*FString::Printf(TEXT("pinky_01_%s"), Sx));
            if (!I1.IsValid() || !P1.IsValid()) continue;
            const FVector Across = Chain.CS(P1).GetLocation() - Chain.CS(I1).GetLocation();
            for (int32 f = 0; f < 4; ++f)
                for (int32 Seg = 1; Seg <= 3; ++Seg)
                {
                    const FString Bone = FString::Printf(TEXT("%s_0%d_%s"), Fingers[f], Seg, Sx);
                    const FCompactPoseBoneIndex B = Chain.Find(*Bone);
                    if (!B.IsValid()) continue;
                    const FString Child = Seg < 3 ? FString::Printf(TEXT("%s_0%d_%s"), Fingers[f], Seg + 1, Sx) : FString();
                    const FCompactPoseBoneIndex Cb = Child.IsEmpty() ? FCompactPoseBoneIndex(INDEX_NONE) : Chain.Find(*Child);
                    const FTransform BT = Chain.CS(B);
                    const FVector Along = Cb.IsValid() ? (Chain.CS(Cb).GetLocation() - BT.GetLocation()).GetSafeNormal() : FVector::ZeroVector;
                    FVector Axis = (Along.IsNearlyZero() ? Across : Across - Along * FVector::DotProduct(Across, Along)).GetSafeNormal();
                    if (Side == 1) Axis = -Axis;   // mirrored hand
                    Chain.Apply(*Bone, FQuat(Axis * CurlSignValue(), Rad(Curl * SegMax[Seg - 1] * FingerShare[f])));
                }
        }
    }
    // head and neck: gaze, carriage and gestures, distributed down the chain so the turn looks natural
    const FQuat HeadA = Yaw(Frame.HeadYaw) * Pitch(Frame.HeadPitch) * Roll(Frame.HeadRoll);
    const float Share[4] = { 0.1f, 0.22f, 0.26f, 0.42f };
    const TCHAR* Bones[4] = { TEXT("spine_05"), TEXT("neck_01"), TEXT("neck_02"), TEXT("head") };
    for (int32 i = 0; i < 4; ++i) Chain.Apply(Bones[i], ToCS(FQuat::Slerp(FQuat::Identity, HeadA, Share[i])));

    for (const TPair<FName, float>& C : Frame.Curves) Output.Curve.Set(C.Key, C.Value);
    return true;
}
