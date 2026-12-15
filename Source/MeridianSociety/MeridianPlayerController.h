#pragma once
#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "MeridianPlayerController.generated.h"

class UInputAction;
class UInputMappingContext;
class AMeridianCharacter;
struct FInputActionValue;

/** One stop of the scripted exploration tour (-MeridianTour): walk to Position, then look at LookAt for Dwell seconds. */
USTRUCT()
struct FMeridianTourStop
{
    GENERATED_BODY()
    FVector2D Position = FVector2D::ZeroVector;
    FVector LookAt = FVector::ZeroVector;
    float Dwell = 0.f;
};

/**
 * Exploration controller: Enhanced Input set up in code (WASD, mouse look, F1 performance overlay,
 * F2 collision view, Escape pause menu), persistent player settings, and an optional scripted tour
 * that drives the real character movement for recordings and performance capture.
 */
UCLASS(Config = Game)
class MERIDIANSOCIETY_API AMeridianPlayerController : public APlayerController
{
    GENERATED_BODY()
public:
    AMeridianPlayerController();

    UPROPERTY(Config) float MouseSensitivity = 1.f;
    UPROPERTY(Config) float FieldOfView = 80.f;
    UPROPERTY(Config) bool bHeadBob = false;

    /** Console: MSSensitivity 1.2 */
    UFUNCTION(Exec) void MSSensitivity(float Value);
    /** Console: MSFov 85 (horizontal degrees) */
    UFUNCTION(Exec) void MSFov(float Value);
    /** Console: MSHeadBob 1 */
    UFUNCTION(Exec) void MSHeadBob(int32 bEnable);

    void SetSensitivity(float Value);
    void SetFov(float Value);
    void SetHeadBob(bool bEnable);
    void ResumeGame();
    void QuitToDesktop();

    virtual void PlayerTick(float DeltaTime) override;

protected:
    virtual void BeginPlay() override;
    virtual void SetupInputComponent() override;
    virtual void OnPossess(APawn* InPawn) override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
    void OnMove(const FInputActionValue& Value);
    void OnLook(const FInputActionValue& Value);
    void OnTogglePerf();
    void OnToggleCollision();
    void OnPause();
    void DrawCollision() const;
    void ApplySettings();
    AMeridianCharacter* Explorer() const;

    void StartTour();
    void TickTour(float DeltaTime);
    void LogFrame(float DeltaTime);
    void FinishTour();

    UPROPERTY() TObjectPtr<UInputMappingContext> Context;
    UPROPERTY() TObjectPtr<UInputAction> MoveAction;
    UPROPERTY() TObjectPtr<UInputAction> LookAction;
    UPROPERTY() TObjectPtr<UInputAction> PerfAction;
    UPROPERTY() TObjectPtr<UInputAction> CollisionAction;
    UPROPERTY() TObjectPtr<UInputAction> PauseAction;

    bool bPerfOverlay = false;
    bool bCollisionView = false;
    TSharedPtr<class SWidget> PauseMenu;

    // Scripted tour and frame log
    bool bTouring = false;
    bool bQuitAfterTour = false;
    TArray<FMeridianTourStop> Tour;
    int32 TourIndex = 0;
    float DwellLeft = 0.f;
    float StuckTime = 0.f;
    float TourTime = 0.f;
    float WarmUp = 0.f;
    FVector LastPos = FVector::ZeroVector;
    TArray<FString> Stuck;
    TArray<FString> Frames;
    FString TourTag;
};
