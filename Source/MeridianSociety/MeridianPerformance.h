#pragma once
#include "CoreMinimal.h"
#include "Math/RandomStream.h"

class FJsonObject;

/**
 * Phase VIII-0D: nonverbal performance model (pure logic, no UObjects, deterministic for a seed).
 *
 * The model keeps separate:
 *   - internal emotion (what the character feels, per channel 0..1) and its intensity,
 *   - self-control (how much of it the character manages to hold back right now),
 *   - shown emotion (what the character wants to display, produced with its acting skill),
 *   - involuntary leakage (micro-reactions that escape control, chosen from what is felt and hidden),
 *   - visible emotion (the result that drives the face),
 * and turns them, every tick, into MetaHuman rig control curves (CTRL_expressions_*), eye and head angles, breathing,
 * shoulder tension and weight shift. No rule maps "lying" to a gesture: reactions come from emotion, control,
 * knowledge and the situation only, and the same stimulus can give different reactions.
 */
namespace MeridianPerf
{
    enum EEmo : int32 { Anger, Fear, Anxiety, Suspicion, Sadness, Happiness, Contempt, Embarrassment, Surprise, Num };
    extern const TCHAR* EmoNames[EEmo::Num];
    int32 EmoIndex(const FString& Name);
}

struct FPerfEmotions
{
    float V[MeridianPerf::Num] = {};
    float& operator[](int32 i) { return V[i]; }
    float operator[](int32 i) const { return V[i]; }
    float Max() const { float M = 0.f; for (float x : V) M = FMath::Max(M, x); return M; }
    void Read(const TSharedPtr<FJsonObject>& O);
    TSharedPtr<FJsonObject> Write() const;
};

/** behaviour_profile of a character (see Documentation/Office/VIII0D/BehaviourProfile.md for each effect). */
struct FPerfProfile
{
    FString Character;
    float SelfControl = 0.7f, Expressiveness = 0.5f, BaselineAnxiety = 0.2f, Impulsiveness = 0.2f, DeceptionSkill = 0.5f,
          EmotionalSuppression = 0.6f, EyeContact = 0.6f, PressureSensitivity = 0.5f, ActingSkill = 0.5f,
          GestureFrequency = 0.4f, BlinkFrequency = 0.5f;
    TArray<FString> PersonalGestures;
    /** Optional: emotions this character feels at rest (e.g. a baseline suspicion). */
    FPerfEmotions Baseline;
    /** 1 = human. Below 1 the idle loses its small involuntary movements (used by "unnatural presence"). */
    float Humanity = 1.f;
    /** How this character rests when nothing else uses the arms: relative weights of arms at the sides, hands clasped in
     *  front (the butler's rest) and hands behind the back. */
    float RestSides = 0.6f, RestFront = 0.4f, RestBehind = 0.f;
    void Read(const TSharedPtr<FJsonObject>& O);
    TSharedPtr<FJsonObject> Write() const;
};

/** A set of rig control weights at intensity 1. Curve names are the RigLogic controls without the CTRL_expressions_ prefix. */
struct FPerfCurveSet
{
    TArray<TPair<FName, float>> Curves;
    void Read(const TSharedPtr<FJsonObject>& O);
};

enum class EPerfEase : uint8 { Linear, Smooth, EaseOut, EaseIn };

struct FPerfExpressionDef
{
    FString Id, Label, Emotion;
    FPerfCurveSet Shape;
    float In = 0.35f, Hold = 1.5f, Out = 0.6f;
    EPerfEase Ease = EPerfEase::Smooth;
    /** -1..1: >0 stronger on the character's left side, <0 on the right. */
    float Asymmetry = 0.f;
    int32 Priority = 1;
    float Cooldown = 0.f;
    /** Expressions this one may not be layered with (the lower priority one is faded out). */
    TArray<FString> Incompatible;
    float HeadPitch = 0.f, HeadRoll = 0.f, HeadYaw = 0.f;   // degrees at intensity 1 (e.g. a slight tilt for confusion)
};

struct FPerfMicroDef
{
    FString Id, Label;
    FPerfCurveSet Shape;
    float MinMs = 200.f, MaxMs = 600.f;
    float Attack = 0.25f, Release = 0.45f;   // fractions of the duration
    float Cooldown = 1.5f;
    /** Felt emotions that can leak through this micro-reaction (weights). */
    TMap<int32, float> Leaks;
    bool bSided = false;          // played on one side only (asymmetric)
    bool bRegulation = false;     // a recovery action (FACE_RELAX, SWALLOW, SILENT_EXHALE) after a leak
    FString Special;              // "blink_rapid", "blink_slow", "swallow", "exhale"
    float Breath = 0.f;           // extra breath amplitude
};

struct FPerfGestureDef
{
    FString Id, Label, Status, Method, Notes;
    float Duration = 1.2f;
    float Amplitude = 1.f;
};

struct FPerfPresetDef
{
    FString Id, Label, Notes;
    FPerfEmotions Felt, Shown;
    /** Overrides of the profile while the preset is active (negative = keep profile). */
    float SelfControl = -1.f, Expressiveness = -1.f, EyeContact = -1.f, GestureFrequency = -1.f, BlinkFrequency = -1.f;
    float Humanity = -1.f;
    TArray<FString> Expressions;  // expressions held while active (intensity in ExpressionIntensity)
    TArray<float> ExpressionIntensity;
};

struct FPerfVoiceCue
{
    FString Id, Character, Category, Emotion, File, Subtitle, LipSync;
    TArray<FString> Conditions;
    float Probability = 0.3f, Cooldown = 30.f;
};

struct FPerfGlanceRule
{
    FString Character, Target;          // target: object id whose real position is used
    TArray<FString> Facts;              // facts the character must know and still keep secret
    float Base = 0.55f;
};

/** How a kind of line from the detective moves a character (keyed by the Director's intent, e.g. INSULT). */
struct FPerfStimulusDef
{
    FString Kind;
    float Pressure = 0.f, Personal = 0.f;
    FPerfEmotions Push;
};

/** Everything loaded from Content/MeridianAI/Performance/*.json. */
struct FPerfLibrary
{
    TMap<FString, FPerfExpressionDef> Expressions;
    TArray<FString> ExpressionOrder;
    TMap<FString, FPerfMicroDef> Micros;
    TArray<FString> MicroOrder;
    TMap<FString, FPerfGestureDef> Gestures;
    TArray<FString> GestureOrder;
    TMap<FString, FPerfPresetDef> Presets;
    TArray<FString> PresetOrder;
    TMap<FString, FPerfProfile> Profiles;
    TArray<FPerfVoiceCue> VoiceCues;
    TArray<FPerfGlanceRule> Glances;
    TMap<FString, FPerfStimulusDef> Stimuli;
    /** character id -> MetaHuman blueprint class path */
    TMap<FString, FString> MetaHumans;
    /** Optional detective observations: model event substring -> neutral description of what is visible. */
    TArray<TPair<FString, FString>> Observations;
    /** Emotion channel -> expression id that shows it. */
    FString EmotionExpression[MeridianPerf::Num];
    TArray<FString> Errors;
    bool Load(const FString& Dir);
    static FString DefaultDir();
};

/** A gaze target, as seen from the character: yaw/pitch in degrees relative to the body forward, from the eyes. */
struct FPerfGazePoint
{
    FString Name;
    float Yaw = 0.f, Pitch = 0.f, Distance = 150.f;
    bool bValid = false;
};

/** What the world tells the model each tick. */
struct FPerfWorld
{
    TArray<FPerfGazePoint> Points;   // "detective" (face), "detective_eyes_l/r", "eleanor", "door", "floor", "drawer", "held", ...
    bool bDetectiveNear = false;
    bool bTalking = false;           // in conversation with the detective
    bool bSpeaking = false;          // its own line is on screen
    const FPerfGazePoint* Find(const FString& Name) const;
};

/** One scheduled, timed action (from a stimulus timeline, a performance sequence or the lab). */
struct FPerfAction
{
    FString Action, Target, Reason;
    float Delay = 0.f, Duration = 0.f, Intensity = 1.f;
};

struct FPerfActive
{
    FString Id, Reason;
    float T = 0.f, In = 0.3f, Hold = 1.f, Out = 0.5f, Intensity = 1.f;
    EPerfEase Ease = EPerfEase::Smooth;
    int32 Side = 0;      // micros: -1 right, 1 left, 0 both
    bool bHeld = false;  // expressions held by a preset or the lab (no timeout)
    float Weight() const;
    bool Done() const { return !bHeld && T >= In + Hold + Out; }
};

/** The model's output for one frame, read by the animation instance. */
struct FPerfFrame
{
    TArray<TPair<FName, float>> Curves;   // full names (CTRL_expressions_*)
    float HeadYaw = 0.f, HeadPitch = 0.f, HeadRoll = 0.f;   // degrees, body forward space
    float TorsoYaw = 0.f;
    float Breath = 0.f;          // -1..1 chest phase signal
    float BreathDepth = 0.5f;
    float ShoulderTension = 0.f; // 0..1
    float WeightShift = 0.f;     // -1..1 (left..right)
    float Lean = 0.f;            // -1 back .. 1 forward
    float ArmTension = 0.f;      // 0..1 (hands closing, arms drawn in)
    /** Procedural arm gestures (FK layer, 0..1 weights): adjusting the right cuff, arms crossed, hands clasped in front. */
    float Cuff = 0.f, CrossArms = 0.f, Clasp = 0.f, HandChin = 0.f;
    /** Resting arm poses (0..1): hands clasped in front, hands behind the back. 0 for both = arms relaxed at the sides. */
    float RestFront = 0.f, RestBehind = 0.f;
    /** Finger flexion 0..1: relaxed hands are half closed, tension closes them. */
    float FingerCurl = 0.3f;
    /** Carriage -1..1: tall chest and shoulders back (composure) .. sunken chest (sadness, shame). */
    float Upright = 0.5f;
};

struct FPerfLogEntry { double Time = 0.0; FString Text; };

class FPerfModel
{
public:
    void Init(const FPerfLibrary* InLib, const FPerfProfile& InProfile, int32 Seed);
    void Tick(float Dt, const FPerfWorld& World);
    const FPerfFrame& Frame() const { return Out; }

    // ---- state the lab and the Director drive
    FPerfProfile Profile;          // effective profile (lab sliders write here)
    FPerfProfile BaseProfile;      // as loaded
    FPerfEmotions Target;          // felt emotion the character is moving toward
    FPerfEmotions Felt;            // felt now (smoothed)
    FPerfEmotions Want;            // emotion it wants to show
    FPerfEmotions Visible;         // resulting visible emotion
    float Control = 0.7f;          // current self-control (profile, lowered by arousal and pressure)
    float Pressure = 0.f;          // 0..1 situational pressure (questions, evidence), decays
    float TransitionSpeed = 1.f;   // lab: multiplies every emotional and expression transition rate
    bool bAutonomous = true;       // idle behaviour, leaks, blinks and gaze shifts
    /** In game the felt emotion drifts back to the mood the Director derives from the character's state (annoyance,
     *  suspicion, secrets at risk). In the lab the sliders hold it instead. */
    bool bDecayToMood = false;
    FPerfEmotions Mood;
    FString Preset;
    FString PrimaryTarget = TEXT("detective");
    FString LastReason;
    double Clock = 0.0;
    double LastReactionTime = -1.0;

    void ApplyPreset(const FString& Id);
    void ResetNeutral();
    void SetFelt(int32 Emo, float V) { Target[Emo] = FMath::Clamp(V, 0.f, 1.f); }
    void PlayExpression(const FString& Id, float Intensity, float Duration = -1.f, const FString& Reason = FString(), bool bHold = false);
    void StopExpression(const FString& Id);
    void PlayMicro(const FString& Id, float Intensity, float DurationMs = -1.f, int32 Side = 0, const FString& Reason = FString());
    void PlayGesture(const FString& Id, float Intensity = 1.f, float Duration = -1.f, const FString& Reason = FString());
    void Glance(const FString& Target, float Delay, float Duration, float HeadShare, const FString& Reason);
    void LookAt(const FString& InTarget, const FString& Reason) { PrimaryTarget = InTarget; LastReason = Reason; }
    void Schedule(const FPerfAction& A);
    /** Stimulus from the Director: the detective asked something. Builds the 0-1000 ms reaction timeline. */
    struct FStimulus
    {
        FString Kind;            // question, compliment, insult, accusation, secret, evidence, confession, presence, greeting
        float Pressure = 0.f;    // 0..1
        float Personal = 0.f;    // 0..1 how personal / touching
        FPerfEmotions Push;      // felt emotion added by the stimulus
        FString GlanceTarget;    // a hidden location the character knows (real position), empty if none
        float GlanceBase = 0.f;
        FString Reason;
    };
    void React(const FStimulus& S);

    // ---- introspection (lab / F3 debugger / tests)
    TArray<FPerfActive> ActiveExpressions, ActiveMicros, ActiveGestures;
    TArray<FPerfAction> Pending;
    TArray<FPerfLogEntry> Log;
    FString GazeTarget, GazeReason;
    float GazeYaw = 0.f, GazePitch = 0.f, EyeYaw = 0.f, EyePitch = 0.f;
    /** Resting arm pose now (0 sides, 1 clasped in front, 2 behind the back) and the time until it may change. */
    int32 RestMode = 0;
    float RestTimer = 2.f;
    float BlinkRate = 0.f;   // per minute, current
    int32 Blinks = 0, Leaks = 0, Glances = 0;
    TArray<TPair<double, FString>> Events;   // everything visible that happened (for sequences export and tests)
    void Note(const FString& Text);
    TSharedPtr<FJsonObject> ExportSequence(const FString& Character, double FromTime) const;
    float CurveValue(const FName& Name) const;

    const FPerfLibrary* Lib = nullptr;
    FRandomStream Rng;

private:
    FPerfFrame Out;
    TMap<FName, float> Acc;
    void Add(const FPerfCurveSet& S, float W, int32 Side = 0, float Asym = 0.f);
    void AddCurve(const TCHAR* Short, float W);
    void TickEmotions(float Dt);
    void TickLeaks(float Dt);
    void TickBlinks(float Dt, const FPerfWorld& W);
    void TickGaze(float Dt, const FPerfWorld& W);
    void TickBody(float Dt, const FPerfWorld& W);
    void TickPending(float Dt);
    void StartAction(const FPerfAction& A);
    // blink
    float NextBlink = 1.5f, BlinkT = -1.f, BlinkDur = 0.15f, BlinkHold = 0.f;
    int32 BlinkBurst = 0;
    float BlinkSlowT = -1.f;
    // gaze
    struct FGlance { FString Target, Reason; float T = 0.f, Delay = 0.f, Duration = 0.f, HeadShare = 0.2f; bool bStarted = false; };
    TArray<FGlance> GlanceQueue;
    FString AvertTarget;
    float AvertYaw = 0.f, AvertPitch = 0.f, PhaseLeft = 2.f;
    bool bAverting = false;
    float SaccadeYaw = 0.f, SaccadePitch = 0.f, MicroT = 0.f, EyeSwitchT = 0.f;
    int32 EyeSide = 0;
    float HeadYawS = 0.f, HeadPitchS = 0.f, HeadRollS = 0.f, TorsoYawS = 0.f;
    float GoalYaw = 0.f, GoalPitch = 0.f, HeadShareNow = 0.5f;
    float PrevGoalYaw = 0.f, PrevGoalPitch = 0.f;
    // body
    float BreathPhase = 0.f, BreathRate = 14.f, BreathDepthS = 0.5f, SighT = -1.f;
    float WeightGoal = 0.f, WeightS = 0.f, WeightTimer = 6.f;
    float ShoulderS = 0.f, LeanS = 0.f, ArmS = 0.f;
    float RestFrontS = 0.f, RestBehindS = 0.f, CurlS = 0.3f;
    float NodT = -1.f, NodAmp = 0.f; int32 NodCount = 0; bool bShake = false;
    float TiltS = 0.f;
    float NoiseT = 0.f;
    float NextLeakCheck = 0.3f;
    TMap<FString, double> Cooldowns;
    float GestureTimer = 8.f;
};
