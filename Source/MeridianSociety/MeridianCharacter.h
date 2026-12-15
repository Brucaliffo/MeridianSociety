#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "MeridianCharacter.generated.h"

class UCameraComponent;

/**
 * First-person explorer: walk and look only (no jump, sprint, crouch, hands or weapons).
 * 176 cm capsule, eye at 170 cm, 140 cm/s walking with gentle acceleration and braking.
 * The camera carries no post-process of its own, so the level's post-process volume (the approved B4 look) applies unchanged.
 */
UCLASS()
class MERIDIANSOCIETY_API AMeridianCharacter : public ACharacter
{
    GENERATED_BODY()
public:
    AMeridianCharacter();

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Meridian") TObjectPtr<UCameraComponent> Camera;

    /** Eye height above the floor, cm. */
    UPROPERTY(EditAnywhere, Category = "Meridian") float EyeHeight = 170.f;
    /** Optional head bob: vertical amplitude in cm (lateral is half). Off unless enabled in the settings. */
    UPROPERTY(EditAnywhere, Category = "Meridian") float BobAmplitude = 0.45f;
    /** Distance covered per step, cm. */
    UPROPERTY(EditAnywhere, Category = "Meridian") float StrideLength = 72.f;

    void Move(const FVector2D& Axis);
    void Look(const FVector2D& Delta, float Sensitivity);
    void ApplyFieldOfView(float HorizontalDegrees);
    void SetHeadBob(bool bEnabled) { bHeadBob = bEnabled; }

    virtual void Tick(float DeltaSeconds) override;

protected:
    virtual void BeginPlay() override;

private:
    bool bHeadBob = false;
    float BobPhase = 0.f;
    float BobWeight = 0.f;
    FVector CameraBase = FVector::ZeroVector;
};
