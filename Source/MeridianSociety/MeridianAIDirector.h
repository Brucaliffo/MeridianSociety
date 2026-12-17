#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "MeridianAITypes.h"
#include "MeridianLLM.h"
#include "MeridianAIDirector.generated.h"

class AMeridianNPC;
class AStaticMeshActor;
class UStaticMeshComponent;
class UBoxComponent;

/**
 * Phase VIII-0 Director: the deterministic core of the AI sandbox. It owns the world state (object flags, inventory),
 * the knowledge of each agent, the chronological event log, the narrative cache and its context signatures, the
 * finite catalogue of physical actions, persistence, metrics, and the one shared llama.cpp server. Agents (Scene,
 * Arthur, Eleanor) are prompt builders plus validators that live here: a model only ever receives what the Director
 * assembles for that agent, and its output is checked before anyone sees it.
 */
UCLASS()
class MERIDIANSOCIETY_API AMeridianAIDirector : public AActor
{
    GENERATED_BODY()
public:
    AMeridianAIDirector();
    static AMeridianAIDirector* Get(const UObject* Context);
    /** Sandbox on unless -MeridianAI=0 or an environment-QA run (-MeridianShots=). */
    static bool EnabledByCommandLine();

    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    virtual void Tick(float DeltaSeconds) override;

    // ---------------------------------------------------------------- objects and world state
    const FAIObjectDef* Obj(const FString& Id) const { return Objects.Find(Id); }
    FString ObjectFromHit(const FHitResult& Hit) const;
    FString Display(const FString& Id) const;
    TArray<FAIVerbOption> VerbsFor(const FString& Id) const;
    bool Test(const FString& Token, const FString& Self = FString()) const;
    bool HasFlag(const FString& Id, const FString& Flag) const;
    FVector Anchor(const FString& Id) const;
    FString StateKey(const FString& Id) const;
    FString Signature(const FString& Id, const FString& Verb, FString* OutContext = nullptr) const;
    TArray<FString> Inventory;

    // ---------------------------------------------------------------- the detective
    /** One entry of the finite action catalogue (verb on object, optionally with an inventory item). */
    void PlayerVerb(const FString& Verb, const FString& Id, const FString& Item = FString());
    void BeginConversation(const FString& CharId);
    void EndConversation();
    int32 Ask(const FString& Question);
    FString Talking;

    // ---------------------------------------------------------------- characters
    const FAICharacterDef* CharDef(const FString& Id) const { return CharacterDefs.Find(Id); }
    FAICharacterState* Char(const FString& Id) { return Characters.Find(Id); }
    const TMap<FString, FAICharacterState>& AllCharacters() const { return Characters; }
    AMeridianNPC* Npc(const FString& Id) const;
    TArray<AMeridianNPC*> Npcs() const;
    int32 NpcSpeak(const FString& CharId, const FString& Situation);
    ENpcAction NpcAction(const FString& CharId, const FString& Action);
    void NpcInform(const FString& From, const FString& To, const FString& What);
    void NpcDecision(const FString& CharId, const FString& Mode, const FString& Reason, const FString& Goal);
    /** Something a character noticed by itself (not the act as it happened): enters only its own context. */
    void NpcNotice(const FString& CharId, const FString& What, const FString& Extra);
    bool IsRequestPending(int32 Id) const { return Pending.Contains(Id); }
    bool IsSpeaking(const FString& CharId) const;
    /** Phase VIII-0B: what the detective's line is, decided by rules (no extra model call). */
    struct FAIIntent
    {
        FString Primary = TEXT("SMALL_TALK");
        TArray<FString> All;
        bool bKind = false, bCase = false;
        FString RequestKind, Other;
        int32 Repeats = 0;
        TArray<FString> SecretTopics;   // secrets still kept that the line touches
        FString Describe() const { return All.Num() ? FString::Join(All, TEXT("+")) : Primary; }
    };
    FAIIntent ClassifyIntent(const FString& CharId, const FString& Question) const;
    /** Phase VIII-0D: nonverbal performance (MeridianAIPerformance.cpp). */
    class UMeridianPerformer* PerformerOf(const FString& Id) const;
    FVector GazePoint(const FString& Id) const;
    void TickPerformers(float DeltaSeconds);
    void PerformLine(const FString& CharId, const FAIIntent& I, const FString& Question);
    void PerformGreeting(const FString& CharId);
    /** Named points of the room that are not objects (the door, the window), and per-character overrides of where the
     *  detective is (the Performance Lab points them at its camera). */
    TMap<FString, FVector> PerfFixedPoints;
    TMap<FString, FVector> PerfCameraOverride;
    TMap<FString, double> LastPerformanceStart;
    float PerfPointClock = 0.f;
    TMap<FString, bool> PerfPresence;
    /** Optional detective observations of visible behaviour (off by default, -MeridianObservations). */
    bool bPerfObservations = false;
    FString PerfObservation;
    double PerfObservationUntil = 0.0, PerfObservationNext = 0.0;
    TMap<FString, int32> PerfEventsSeen;
    /** Voice cues (catalogue in VoiceCues.json): chosen by category, conditions, probability and cooldown. A cue
     *  without an audio asset stays silent; lips never move without audio. */
    FString VoiceCue(const FString& CharId, const FString& Category, const TMap<FString, float>& Have);
    TMap<FString, double> VoiceCueUsed;
    TSet<FString> VoiceMet;
    FString LastVoiceCue;
    /** The whole context a character agent receives. Only facts in its Known set, events it perceived and its own conversations;
     *  in VIII-0B the case (and its secrets) enter only when the conversation touches it. */
    void BuildCharacterPrompt(const FString& CharId, const FString& Question, const FString& Situation,
        FString& OutSystem, FString& OutUser, TArray<FString>& OutForbidden, bool& bOutDeception, FString* OutForced = nullptr,
        TArray<FString>* OutRevealable = nullptr, const FAIIntent* Intent = nullptr, const FString& ExtraGuidance = FString(), bool bJson = false);
    FString MoodText(const FString& CharId) const;
    FString RapportText(const FString& CharId) const;
    TSharedPtr<FJsonObject> ConvData;
    int32 BaseSeed = 1905;
    FString GenExperiment;
    void BuildScenePrompt(const FString& Id, const FString& Verb, FString& OutSystem, FString& OutUser, TArray<FString>& OutForbidden) const;
    TArray<FString> PerceivableFacts(const FString& Id, const FString& Verb) const;

    // ---------------------------------------------------------------- subtitles and UI
    TArray<FAILine> Lines;
    FString Toast;
    double ToastUntil = 0.0;
    void Notify(const FString& Text, float Seconds = 3.f);
    double Now() const;

    // ---------------------------------------------------------------- debugger and metrics
    struct FStats
    {
        int32 Pregen = 0, CacheHits = 0, CacheMisses = 0, PrefetchHits = 0, Live = 0, Fallback = 0;
        int32 PrefetchSubmitted = 0, PrefetchStored = 0, PrefetchPreempted = 0, LeaksBlocked = 0, InventedBlocked = 0;
        int32 RepeatsDropped = 0, RepeatAnswers = 0, Confessions = 0, ForcedAdmissions = 0, RequiredRetries = 0, RepeatRetries = 0;
    } Stats;
    TArray<FAIMetric> Metrics;
    FAIMetric Last;
    struct FSys { double GpuUsedMB = 0, GpuTotalMB = 0, LlamaVramMB = 0, UeRamMB = 0, LlamaRamMB = 0; bool bValid = false; };
    FSys Sys() const;
    float SmoothedFps = 0.f, SmoothedMs = 0.f;
    bool bDebug = false;
    FString NavState;
    FString ExportMetrics(const FString& Tag = FString());
    FMeridianLLM* GetLLM() const { return Client.Get(); }
    FString ModelId, ModelLabel;
    bool bNoModel = false;
    int32 CacheSize() const { return Cache.Num(); }
    int32 PendingUrgent() const;
    const TArray<FAIEvent>& Log() const { return Events; }

    // ---------------------------------------------------------------- model and slot
    void SwitchModel(const FString& Id);
    void ResetSlot();
    void SaveNow();
    FString SlotDir() const;

    // ---------------------------------------------------------------- scripted tests and benchmarks (MeridianAIScenarios.cpp)
    bool bScripted = false;
    bool bForceLive = false;      // benchmarks: bypass pregenerated text and cache
    void StartScript(const FString& Suite, bool bBench);
    void TickScript(float DeltaSeconds);

    friend class AMeridianPerfLab;
private:
    // data
    void LoadData();
    void BindActors();
    void SpawnProps();
    void SpawnNpcs();
    void UpdateProps();
    void StartModel();
    FString FindAIRoot() const;
    TMap<FString, FAIObjectDef> Objects;
    TArray<FString> ObjectOrder;
    TArray<FAIActionRule> Actions;
    TArray<FAIPropDef> Props;
    TMap<FString, FString> VerbLabels, Refusals;
    TArray<FString> PerceptionVerbs, ClueTerms;
    TMap<FString, FAIFact> Facts;
    TMap<FString, FAICharacterDef> CharacterDefs;
    TMap<FString, FAICharacterState> Characters;
    FString Setting;
    TSharedPtr<FJsonObject> Config;
    TMap<TWeakObjectPtr<AActor>, FString> ActorToObject;
    TMap<FString, TArray<TWeakObjectPtr<AActor>>> ObjectActors;
    TMap<FString, TWeakObjectPtr<AStaticMeshActor>> PropActors;
    TMap<FString, FTransform> PropHome;
    TMap<FString, TWeakObjectPtr<AMeridianNPC>> NpcActors;
    float Reach = 270.f;

    // state
    TMap<FString, TSet<FString>> Flags;
    void SetFlag(const FString& Token, bool bOn);
    TMap<FString, FAICacheEntry> Cache;
    TArray<FAIEvent> Events;
    int64 NextSeq = 1;
    double GameClock = 0.0;

    // responses
    struct FPending
    {
        FString Kind, Agent, Speaker, Obj, Verb, Sig, Context, Question, Situation, Fallback, Accum, Shown, Forced;
        TArray<FString> Forbidden, Previous, Revealable;
        int32 Consumed = 0, Repeats = 0;
        bool bJson = false, bEndsConversation = false;
        int32 Stock = 0;
        FString Intent, RequestKind, Profile, Mood;
        FString RetryUser;
        FLLMRequest Req;
        bool bRetried = false;
        double Start = 0.0, FirstSentenceMs = -1.0;
        bool bPrefetch = false, bBlocked = false, bDeception = false, bNarration = false;
        FString Validation = TEXT("ok");
        float Fps = 0.f;
    };
    TMap<int32, FPending> Pending;
    TSet<FString> PrefetchInFlight;
    double NextPrefetch = 0.0;
    void Describe(const FString& Id, const FString& Verb, double T0, const FString& Prefix);
    int32 SubmitScene(const FString& Id, const FString& Verb, bool bPrefetch, const FString& Prefix);
    FString ComposeFallback(const FString& Id, const FString& Verb) const;
    void HandleLLM(const FLLMEvent& E);
    void FlushSentences(int32 Id, FPending& P, bool bFinal);
    bool Violates(const FString& Sentence, const FPending& P, FString& OutTerm) const;
    FString Clean(const FString& In) const;
    void FinishPending(int32 Id, FPending& P, const FLLMEvent& E);
    int32 ShowLine(const FString& Speaker, const FString& Text, EAISource Source, bool bNarration, int32 Request = 0, float Seconds = 0.f);
    void TickPrefetch();
    void AddMetric(FAIMetric M);
    bool Authorized(const FString& CharId, const FAIReveal& R, const FString& Question) const;
    void UpdateEmotion(const FString& CharId);
    void ApplyQuestionTone(const FString& CharId, const FString& Question);
    void ApplyIntent(const FString& CharId, const FAIIntent& I, const FString& Question);
    bool DecideRequest(const FString& CharId, const FAIIntent& I, FString& OutNote) const;
    void ExecuteRequest(const FString& CharId, const FString& Kind);
    void LoadConversationData();
    FLLMRequest MakeRequest(const FString& Profile, const FString& System, const FString& User, int32 DefaultTokens);
    static FString ExtractJsonString(const FString& Raw, const FString& Key, bool& bClosed);
    static FString NormalizeQuestion(const FString& In);
    FVector PlaceOf(const FString& Name) const;
public:
    /** Phase VIII-0B dialogue tests and experiment control. */
    void BuildDialogue();
    TSharedPtr<FJsonObject> DialogueScript;
private:
    bool PlayerKnows(const FString& FactId) const;
    TArray<FString> SpokenSentences(const FString& CharId) const;
    static FString NormalizeSentence(const FString& In);
    static bool IsRepeat(const FString& Sentence, const TArray<FString>& Previous);
    /** VIII-0C character-line repetition: content words, recent window; see Conversation.json "repetition". */
    bool IsRepeatLine(const FString& Sentence, const TArray<FString>& Previous) const;
    double RepetitionNum(const TCHAR* Key, double Def) const;
    static TArray<FString> SplitSentences(const FString& Text);
    int32 SeedCounter = 0;

    // events and witnesses
    FAIEvent& Record(const FString& Type, const FString& Actor, const FString& Text);
    TArray<FString> WitnessesOfPlayer(float Noise, const FVector& Where, TArray<FString>& OutHeard) const;
    void Broadcast(const FAIEvent& E, const TArray<FString>& Heard);
    APawn* Player() const;

    // persistence and metrics I/O (MeridianAIDirectorIO.cpp)
    void LoadSlot();
    void MarkDirty() { bDirty = true; }
    void WriteState(bool bSync);
    void AppendEventLine(const FAIEvent& E);
    void FlushEventLines(bool bSync);
    void LoadEvents();
    TSharedRef<FJsonObject> EventJson(const FAIEvent& E) const;
    void TickMonitor(float DeltaSeconds);
    bool bDirty = false;
    int64 WrittenSeq = 0;
    double NextSave = 0.0, NextMonitor = 0.0;
    FString Slot;
    TArray<FString> PendingEventLines;
    mutable FCriticalSection SysLock;
    FSys SysData;
    TSharedPtr<FThreadSafeBool, ESPMode::ThreadSafe> bMonitorBusy;
    TArray<float> FrameMs;          // rolling window for the debugger
    TUniquePtr<FMeridianLLM> Client;
    FLLMServerConfig ServerConfig;

    // scripts (MeridianAIScenarios.cpp)
    struct FStep { FString Name; TFunction<bool(float)> Run; };
    TArray<FStep> Steps;
    int32 StepIndex = 0;
    double StepStart = 0.0;
    FString ScriptName;
    TSharedPtr<FJsonObject> ScriptResult;
    TArray<TSharedPtr<FJsonValue>> ScriptChecks;
    TArray<float> BenchFrames, BenchGpu;
    bool bBenchRecording = false;
    void Check(const FString& Name, bool bPass, const FString& Detail);
    void FinishScript();
    void TeleportPlayer(const FVector2D& Pos, float Yaw, float Pitch);
    void BuildConsistency(bool bPersistPart);
    void BuildKnowledge();
    void BuildScenario();
    void BuildShots();
    void BuildInterrogation();
    void BuildBench(const FString& Scenario);
public:
    /** Path on the walkable grid (string-pulled waypoints, excluding From). False when no route exists. */
    bool FindPath(const FVector& From, const FVector& To, TArray<FVector>& Out) const;
private:
    void BuildNavGrid();
    FVector2D CellCenter(int32 X, int32 Y) const;
    bool CellOf(const FVector2D& P, int32& X, int32& Y) const;
    bool IsFree(int32 X, int32 Y) const;
    bool NearestFree(const FVector2D& P, int32& OutX, int32& OutY) const;
    bool LineFree(const FVector2D& A, const FVector2D& B) const;
    TArray<bool> Walkable;
    FVector2D GridOrigin = FVector2D::ZeroVector;
    int32 GridNX = 0, GridNY = 0;
    float GridCell = 15.f, GridRadius = 30.f;
    bool TourDone() const;
    void LookAtPoint(const FVector& Target);
    void Shot(const FString& Name);

    // Phase VIII-0C: simulated players and long sessions (MeridianAISimulation.cpp)
    void BuildSimulation();
    TSharedRef<FJsonObject> TurnRecord(const FString& To, const FString& Say, int32 ReqId, int32 Seq0) const;
    TMap<int32, int32> RetryChain;    // request id -> the hidden retry that replaced it
    int32 FinalRequest(int32 Id) const { int32 Guard = 0; while (const int32* N = RetryChain.Find(Id)) { Id = *N; if (++Guard > 4) break; } return Id; }
    TMap<int32, FString> SideAccum;   // requests that are not character lines (the simulated detective)
    TSet<int32> SideDone;
    double ClockOffset = 0.0;         // tests: simulated passing of time between encounters
    friend class AMeridianAIHUD;
};
