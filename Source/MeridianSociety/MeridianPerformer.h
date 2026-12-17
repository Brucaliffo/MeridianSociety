#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "MeridianPerformance.h"
#include "MeridianPerformer.generated.h"

class USkeletalMeshComponent;
class UAnimSequence;

/**
 * Phase VIII-0D: drives one MetaHuman with the nonverbal performance model. Lives on the assembled MetaHuman actor
 * (BP_<Name>). Every tick it measures the real gaze targets from the character's eyes (player camera, other characters,
 * the real position of objects), advances the model and hands the frame to the body animation instance. The face
 * copies pose and curves from the body (Epic's ABP_Face), so RigLogic receives the CTRL_expressions_* controls.
 */
UCLASS(ClassGroup = (Meridian))
class MERIDIANSOCIETY_API UMeridianPerformer : public UActorComponent
{
    GENERATED_BODY()
public:
    UMeridianPerformer();
    void Setup(const FString& InCharId, USkeletalMeshComponent* InBody, USkeletalMeshComponent* InFace, int32 Seed);
    virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

    static FPerfLibrary& Library();
    static bool ReloadLibrary();

    FPerfModel Model;
    FString CharId;
    TWeakObjectPtr<USkeletalMeshComponent> Body, Face;

    /** World positions of named gaze targets, refreshed by whoever owns the scene (Director, lab). */
    TMap<FString, FVector> Points;
    bool bTalking = false, bSpeaking = false;
    float DetectiveDistance = 1000.f;
    /** Body speed for the idle/walk blend (the actor carrying the MetaHuman). */
    float MoveSpeed = 0.f;
    /** Off: the face and body stay on the plain idle (benchmark "MetaHuman inactive"). */
    bool bPerformanceOn = true;
    /** Off: no procedural body layer (benchmark "facial only"). */
    bool bBodyLayerOn = true;
    FVector EyeLocation() const;
    FPerfWorld LastWorld;
    double LastTickMs = 0.0;

    /** Snapshot for the animation thread. */
    FPerfFrame Frame;
    FQuat ComponentToActor = FQuat::Identity;
    FTransform ComponentInActor = FTransform::Identity;
};

/** Native animation instance of the MetaHuman body: Epic's idle/walk loops plus the procedural performance layer. */
UCLASS(Transient, NotBlueprintable)
class MERIDIANSOCIETY_API UMeridianPerfAnimInstance : public UAnimInstance
{
    GENERATED_BODY()
public:
    UPROPERTY(Transient) TObjectPtr<UAnimSequence> Idle;
    UPROPERTY(Transient) TObjectPtr<UAnimSequence> Walk;
protected:
    virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
    virtual void NativeInitializeAnimation() override;
};

struct FMeridianPerfAnimProxy : public FAnimInstanceProxy
{
    FMeridianPerfAnimProxy() {}
    FMeridianPerfAnimProxy(UAnimInstance* In) : FAnimInstanceProxy(In) {}
    virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
    virtual void Update(float DeltaSeconds) override;
    virtual bool Evaluate(FPoseContext& Output) override;

    UAnimSequence* Idle = nullptr;
    UAnimSequence* Walk = nullptr;
    FPerfFrame Frame;
    FQuat CompToActor = FQuat::Identity;
    FTransform CompInActor = FTransform::Identity;
    bool bPerformance = false, bBody = true;
    float Speed = 0.f, WalkWeight = 0.f;
    double IdleTime = 0.0, WalkTime = 0.0;
};
