#include "MeridianCharacter.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Controller.h"

namespace
{
    constexpr float CapsuleRadius = 30.f;      // radius tested by the Phase III/IV route sweeps
    constexpr float CapsuleHalfHeight = 88.f;  // 176 cm tall
    constexpr float DegreesPerCount = 0.07f;   // mouse look at sensitivity 1.0
}

AMeridianCharacter::AMeridianCharacter()
{
    PrimaryActorTick.bCanEverTick = true;
    GetCapsuleComponent()->InitCapsuleSize(CapsuleRadius, CapsuleHalfHeight);

    bUseControllerRotationYaw = true;
    bUseControllerRotationPitch = false;
    bUseControllerRotationRoll = false;

    BaseEyeHeight = EyeHeight - CapsuleHalfHeight;
    Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
    Camera->SetupAttachment(GetCapsuleComponent());
    Camera->SetRelativeLocation(FVector(0.f, 0.f, BaseEyeHeight));
    Camera->bUsePawnControlRotation = true;
    Camera->SetFieldOfView(80.f);
    Camera->bConstrainAspectRatio = false;
    Camera->PostProcessBlendWeight = 0.f;       // inherit the level post-process volume, no camera overrides

    UCharacterMovementComponent* Move = GetCharacterMovement();
    Move->MaxWalkSpeed = 140.f;
    Move->MaxAcceleration = 380.f;             // about 0.4 s from standstill to walking pace
    Move->BrakingDecelerationWalking = 420.f;  // about 0.35 s to stop
    Move->GroundFriction = 6.f;
    Move->bUseSeparateBrakingFriction = true;
    Move->BrakingFriction = 2.f;
    Move->MaxStepHeight = 25.f;                // rug edges and thresholds, not furniture
    Move->SetWalkableFloorAngle(40.f);
    Move->NavAgentProps.bCanJump = false;
    Move->NavAgentProps.bCanCrouch = false;
    Move->bCanWalkOffLedges = true;
    JumpMaxCount = 0;
}

void AMeridianCharacter::BeginPlay()
{
    Super::BeginPlay();
    BaseEyeHeight = EyeHeight - CapsuleHalfHeight;
    CameraBase = FVector(0.f, 0.f, BaseEyeHeight);
    Camera->SetRelativeLocation(CameraBase);
}

void AMeridianCharacter::Move(const FVector2D& Axis)
{
    if (!Controller) return;
    const FRotator Yaw(0.f, Controller->GetControlRotation().Yaw, 0.f);
    AddMovementInput(FRotationMatrix(Yaw).GetUnitAxis(EAxis::X), Axis.Y);
    AddMovementInput(FRotationMatrix(Yaw).GetUnitAxis(EAxis::Y), Axis.X);
}

void AMeridianCharacter::Look(const FVector2D& Delta, float Sensitivity)
{
    if (!Controller) return;
    FRotator R = Controller->GetControlRotation().GetNormalized();
    R.Yaw += Delta.X * Sensitivity * DegreesPerCount;
    R.Pitch = FMath::Clamp(R.Pitch + Delta.Y * Sensitivity * DegreesPerCount, -85.f, 85.f);
    Controller->SetControlRotation(R);
}

void AMeridianCharacter::ApplyFieldOfView(float HorizontalDegrees)
{
    Camera->SetFieldOfView(FMath::Clamp(HorizontalDegrees, 60.f, 110.f));
}

void AMeridianCharacter::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    // Head bob: a slight vertical and lateral sway tied to distance walked; fades in and out with speed.
    const float Speed = GetVelocity().Size2D();
    const float Target = (bHeadBob && GetCharacterMovement()->IsMovingOnGround()) ? FMath::Clamp(Speed / 140.f, 0.f, 1.f) : 0.f;
    BobWeight = FMath::FInterpTo(BobWeight, Target, DeltaSeconds, 4.f);
    BobPhase = FMath::Fmod(BobPhase + Speed * DeltaSeconds / StrideLength * PI, 2.f * PI);
    const FVector Offset(0.f, FMath::Sin(BobPhase) * BobAmplitude * 0.5f, FMath::Abs(FMath::Sin(BobPhase)) * BobAmplitude - BobAmplitude * 0.5f);
    Camera->SetRelativeLocation(CameraBase + Offset * BobWeight);
}
