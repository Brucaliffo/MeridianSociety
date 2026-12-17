#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "AIController.h"
#include "MeridianAITypes.h"
#include "MeridianNPC.generated.h"

class UAnimSequence;
class UAIPerceptionComponent;
class UAISenseConfig_Sight;
class AMeridianAIDirector;
class UMeridianPerformer;

/** Provisional mannequin for a character agent (engine tutorial mannequin, idle and walk loops). */
UCLASS()
class MERIDIANSOCIETY_API AMeridianNPC : public ACharacter
{
    GENERATED_BODY()
public:
    AMeridianNPC();
    void Setup(const FAICharacterDef& Def);
    virtual void Tick(float DeltaSeconds) override;
    FString CharId;
    FVector EyeLocation() const;

    UPROPERTY() TObjectPtr<UAnimSequence> Idle;
    UPROPERTY() TObjectPtr<UAnimSequence> Walk;
    /** Phase VIII-0D: the assembled MetaHuman carried by this character (Performance.json "metahumans"), if any. */
    UPROPERTY() TObjectPtr<AActor> MetaHuman;
    UPROPERTY() TObjectPtr<UMeridianPerformer> Performer;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
private:
    void SpawnMetaHuman(const FAICharacterDef& Def);
    bool bWalking = false;
};

UENUM()
enum class ENpcMode : uint8 { Routine, Listen, Intervene, Guard, CheckDrawer, Search, Confront, Report, Investigate, Errand };

/**
 * Deterministic behaviour of a character: a routine of waypoints, and reactions to what it perceives. Perception is
 * the engine's AI sight sense plus an explicit field-of-view and line-of-sight test used at the moment of an event;
 * hearing is a noise radius. Movement uses the navigation mesh (generated at runtime inside code-registered room bounds). Speech and
 * physical actions go through the Director, which validates them.
 */
UCLASS()
class MERIDIANSOCIETY_API AMeridianNPCController : public AAIController
{
    GENERATED_BODY()
public:
    AMeridianNPCController();
    void Setup(AMeridianAIDirector* InDirector, const FString& InId);
    virtual void Tick(float DeltaSeconds) override;
    virtual void OnMoveCompleted(FAIRequestID RequestID, const FPathFollowingResult& Result) override;

    bool CanSee(const AActor* Target) const;
    bool CanSeePoint(const FVector& Point, const AActor* Target) const;
    void OnWorldEvent(const FAIEvent& E, bool bSaw, bool bHeard);
    void OnInformed(const FString& What);
    void BeginListen();
    void EndListen();
    /** Phase VIII-0B: a physical request the character has accepted. Kind: approach (to the player, then listen),
     *  wait (go to Where and stay Hold seconds), summoned (come to the player, announce itself, wait), leave (walk
     *  away to Where, then resume the routine after Hold seconds). */
    void Errand(const FString& Kind, const FVector& Where, float Hold, const FString& Reason);
    FString ErrandKind;
    /** Tests: jump the routine to a waypoint, or place the character. */
    void ForceWaypoint(int32 Index);
    void Place(const FVector2D& Pos, float Yaw);
    void ResetBehaviour();

    ENpcMode Mode = ENpcMode::Routine;
    FString CharId;
    FString ModeName() const;
    int32 Interventions = 0, NavFallbacks = 0;
    double LastModeChange = 0.0;

    UPROPERTY(VisibleAnywhere) TObjectPtr<UAIPerceptionComponent> Perception;
    UPROPERTY() TObjectPtr<UAISenseConfig_Sight> Sight;

private:
    void SetMode(ENpcMode M, const FString& Reason, const FString& Goal);
    void GoTo(const FVector& Goal, float Accept);
    void GoToActor(AActor* Goal, float Accept);
    void MoveToNext();
    TArray<FVector> Route;
    int32 RouteIndex = 0;
    float RouteAccept = 15.f;
    int32 RouteRetries = 0;
    void FaceYaw(float Yaw);
    void FacePlayer();
    APawn* PlayerPawn() const;
    AActor* OtherNpc() const;
    void TickRoutine(float Dt);
    void TickButler(float Dt);
    void TickMaid(float Dt);
    void TickErrand(float Dt);
    float ErrandHold = 0.f;
    FVector ErrandWhere = FVector::ZeroVector;
    void Speak(const FString& Situation);
    bool Arrived() const { return !bMoving; }

    TWeakObjectPtr<AMeridianAIDirector> Director;
    const FAICharacterDef* Def = nullptr;
    int32 Waypoint = -1;
    float Timer = 0.f, Cooldown = 0.f, RepathTimer = 0.f;
    int32 Step = 0;
    bool bMoving = false, bListenResume = false;
    FString ReportWhat;
    float ReportDelay = -1.f;
    ENpcMode BeforeListen = ENpcMode::Routine;
    /** One warning per opening of the drawer; one request to step aside. Reset when the drawer is closed. */
    bool bDrawerWarned = false, bAskedAside = false;
    int32 CloseTries = 0;
    bool PlayerBlocksDrawer(const FVector& DrawerFront) const;
};
