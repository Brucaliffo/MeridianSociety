#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "MeridianPerfLab.generated.h"

class AMeridianAIDirector;
class AMeridianNPC;
class UMeridianPerformer;
class ACameraActor;
class SWidget;
class SVerticalBox;
class STextBlock;
class FJsonObject;

/**
 * Phase VIII-0D MetaHuman Performance Lab (-MeridianPerfLab). Runs inside the real office (approved B4 lighting),
 * with the AI Director in place (model optional: -MeridianNoLLM). Holds the character still at a lab spot, gives
 * front / three-quarter / side / close-up / half-body / full-body / detective / free cameras with zoom, and a
 * development panel (F2) with sliders for felt or shown emotion and the behaviour profile, buttons for every
 * preset, expression, micro-expression, gesture and gaze target, and the ten test scenarios. Presets can be saved,
 * loaded, exported and imported as JSON.
 *
 * -MeridianPerfScript=<file.json> runs a timed script instead (screenshots, JPEG frame sequences for the videos,
 * benchmark segments) and quits at the end.
 */
UCLASS()
class MERIDIANSOCIETY_API AMeridianPerfLab : public AActor
{
    GENERATED_BODY()
public:
    AMeridianPerfLab();
    static bool EnabledByCommandLine();
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    virtual void Tick(float DeltaSeconds) override;

    void SetCamera(const FString& Name);
    void Zoom(float Delta);
    void Scenario(const FString& Id);
    void ApplyPreset(const FString& Id);
    FString DescribeState() const;
    FString CurrentCamera = TEXT("front");

private:
    bool Attach();
    void BuildPanel();
    void TogglePanel();
    void PlaceCast();
    void UpdateCamera(float DeltaSeconds);
    void SavePreset();
    void ExportJson();
    void ImportJson();
    void ReloadData();
    TSharedPtr<FJsonObject> StateJson() const;
    void ApplyStateJson(const TSharedPtr<FJsonObject>& O);

    // script and capture
    void LoadScript(const FString& File);
    void TickScript(float DeltaSeconds);
    void RunStep(const TSharedPtr<FJsonObject>& S);
    void OnScreenshot(int32 Width, int32 Height, const TArray<FColor>& Colors);
    void WriteTrace();
    void FinishBench();
    TArray<TSharedPtr<FJsonObject>> Steps;
    int32 StepIndex = 0;
    float ScriptClock = -1.f;
    float Warmup = 6.f;
    FString Tag, OutDir;
    bool bScript = false, bRecording = false, bQuitWhenDone = true;
    FString RecordName;
    int32 FrameIndex = 0;
    TArray<FString> FrameTimes;
    TArray<FString> PendingShots;
    bool bShotInFlight = false;
    FDelegateHandle ShotHandle;
    TArray<FString> Trace;
    // benchmark segments
    bool bBench = false;
    FString BenchName;
    TArray<float> BenchFrames, BenchGame, BenchGpu, BenchPerf;
    TArray<TSharedPtr<class FJsonValue>> BenchResults;

    TWeakObjectPtr<AMeridianAIDirector> Director;
    TWeakObjectPtr<AMeridianNPC> Npc;
    TWeakObjectPtr<UMeridianPerformer> Performer;
    UPROPERTY() TObjectPtr<ACameraActor> Camera;
    FString CharId = TEXT("arthur");
    FVector2D Spot = FVector2D(195.f, 110.f);
    float SpotYaw = -150.f;
    float Fov = 40.f, FovBase = 40.f, Orbit = 0.f;
    bool bFreeCamera = false;
    bool bPanel = false;
    bool bEditShown = false;
    bool bObservations = false;
    TSharedPtr<SWidget> Panel;
    TSharedPtr<STextBlock> StateText;
    float TimeSinceAttach = 0.f;
    bool bAttached = false;
};
