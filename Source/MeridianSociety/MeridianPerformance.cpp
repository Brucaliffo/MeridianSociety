#include "MeridianPerformance.h"
#include "MeridianAITypes.h"
#include "Dom/JsonObject.h"
#include "Misc/Paths.h"

namespace MeridianPerf
{
    const TCHAR* EmoNames[EEmo::Num] = { TEXT("anger"), TEXT("fear"), TEXT("anxiety"), TEXT("suspicion"), TEXT("sadness"),
                                        TEXT("happiness"), TEXT("contempt"), TEXT("embarrassment"), TEXT("surprise") };
    int32 EmoIndex(const FString& Name)
    {
        for (int32 i = 0; i < EEmo::Num; ++i) if (Name.Equals(EmoNames[i], ESearchCase::IgnoreCase)) return i;
        return INDEX_NONE;
    }
    static float Ease(EPerfEase E, float X)
    {
        X = FMath::Clamp(X, 0.f, 1.f);
        switch (E)
        {
        case EPerfEase::Linear: return X;
        case EPerfEase::EaseOut: return 1.f - FMath::Square(1.f - X);
        case EPerfEase::EaseIn: return X * X;
        default: return X * X * (3.f - 2.f * X);
        }
    }
    static EPerfEase ParseEase(const FString& S)
    {
        if (S == TEXT("linear")) return EPerfEase::Linear;
        if (S == TEXT("ease_out")) return EPerfEase::EaseOut;
        if (S == TEXT("ease_in")) return EPerfEase::EaseIn;
        return EPerfEase::Smooth;
    }
    static float Approach(float Cur, float Goal, float Dt, float Tau)
    {
        return Tau <= 0.f ? Goal : Cur + (Goal - Cur) * (1.f - FMath::Exp(-Dt / Tau));
    }
    /** Side of a RigLogic control from its name suffix: 1 left, -1 right, 0 centre. */
    static int32 SideOf(const FName& N)
    {
        const FString S = N.ToString();
        if (S.IsEmpty()) return 0;
        const TCHAR C = S[S.Len() - 1];
        return C == TEXT('L') ? 1 : C == TEXT('R') ? -1 : 0;
    }
    static FName Full(const FString& Short)
    {
        return FName(Short.StartsWith(TEXT("CTRL_")) ? Short : TEXT("CTRL_expressions_") + Short);
    }
}
using namespace MeridianPerf;

// ================================================================ data
void FPerfEmotions::Read(const TSharedPtr<FJsonObject>& O)
{
    if (!O.IsValid()) return;
    for (int32 i = 0; i < Num; ++i) V[i] = FMath::Clamp(float(MeridianJson::Num(O, EmoNames[i], V[i])), 0.f, 1.f);
}

TSharedPtr<FJsonObject> FPerfEmotions::Write() const
{
    TSharedPtr<FJsonObject> O = MakeShared<FJsonObject>();
    for (int32 i = 0; i < Num; ++i) O->SetNumberField(EmoNames[i], FMath::RoundToFloat(V[i] * 1000.f) / 1000.f);
    return O;
}

void FPerfProfile::Read(const TSharedPtr<FJsonObject>& O)
{
    if (!O.IsValid()) return;
    auto F = [&O](const TCHAR* K, float& V) { V = FMath::Clamp(float(MeridianJson::Num(O, K, V)), 0.f, 1.f); };
    F(TEXT("self_control"), SelfControl); F(TEXT("expressiveness"), Expressiveness); F(TEXT("baseline_anxiety"), BaselineAnxiety);
    F(TEXT("impulsiveness"), Impulsiveness); F(TEXT("deception_skill"), DeceptionSkill); F(TEXT("emotional_suppression"), EmotionalSuppression);
    F(TEXT("eye_contact"), EyeContact); F(TEXT("pressure_sensitivity"), PressureSensitivity); F(TEXT("acting_skill"), ActingSkill);
    F(TEXT("gesture_frequency"), GestureFrequency); F(TEXT("blink_frequency"), BlinkFrequency); F(TEXT("humanity"), Humanity);
    if (O->HasField(TEXT("personal_gestures"))) PersonalGestures = MeridianJson::Strings(O, TEXT("personal_gestures"));
    const TSharedPtr<FJsonObject>* B;
    if (O->TryGetObjectField(TEXT("baseline_emotion"), B)) Baseline.Read(*B);
    const TSharedPtr<FJsonObject>* R;
    if (O->TryGetObjectField(TEXT("rest_poses"), R))
    {
        RestSides = float(MeridianJson::Num(*R, TEXT("sides"), RestSides));
        RestFront = float(MeridianJson::Num(*R, TEXT("front"), RestFront));
        RestBehind = float(MeridianJson::Num(*R, TEXT("behind"), RestBehind));
    }
}

TSharedPtr<FJsonObject> FPerfProfile::Write() const
{
    TSharedPtr<FJsonObject> O = MakeShared<FJsonObject>();
    auto F = [&O](const TCHAR* K, float V) { O->SetNumberField(K, FMath::RoundToFloat(V * 100.f) / 100.f); };
    F(TEXT("self_control"), SelfControl); F(TEXT("expressiveness"), Expressiveness); F(TEXT("baseline_anxiety"), BaselineAnxiety);
    F(TEXT("impulsiveness"), Impulsiveness); F(TEXT("deception_skill"), DeceptionSkill); F(TEXT("emotional_suppression"), EmotionalSuppression);
    F(TEXT("eye_contact"), EyeContact); F(TEXT("pressure_sensitivity"), PressureSensitivity); F(TEXT("acting_skill"), ActingSkill);
    F(TEXT("gesture_frequency"), GestureFrequency); F(TEXT("blink_frequency"), BlinkFrequency); F(TEXT("humanity"), Humanity);
    O->SetArrayField(TEXT("personal_gestures"), MeridianJson::StringValues(PersonalGestures));
    O->SetObjectField(TEXT("baseline_emotion"), Baseline.Write());
    TSharedPtr<FJsonObject> R = MakeShared<FJsonObject>();
    R->SetNumberField(TEXT("sides"), RestSides); R->SetNumberField(TEXT("front"), RestFront); R->SetNumberField(TEXT("behind"), RestBehind);
    O->SetObjectField(TEXT("rest_poses"), R);
    return O;
}

void FPerfCurveSet::Read(const TSharedPtr<FJsonObject>& O)
{
    Curves.Reset();
    if (!O.IsValid()) return;
    for (const auto& KV : O->Values)
    {
        double V = 0.0;
        if (KV.Value.IsValid() && KV.Value->TryGetNumber(V)) Curves.Emplace(Full(FString(KV.Key)), float(V));
    }
}

FString FPerfLibrary::DefaultDir()
{
    return FPaths::ProjectContentDir() / TEXT("MeridianAI") / TEXT("Performance");
}

bool FPerfLibrary::Load(const FString& Dir)
{
    Errors.Reset();
    const TSharedPtr<FJsonObject> P = MeridianJson::Load(Dir / TEXT("Performance.json"));
    if (!P.IsValid()) { Errors.Add(TEXT("Performance.json missing or invalid")); return false; }
    for (const TSharedPtr<FJsonObject>& E : MeridianJson::Objects(P, TEXT("expressions")))
    {
        FPerfExpressionDef D;
        D.Id = MeridianJson::Str(E, TEXT("id"));
        D.Label = MeridianJson::Str(E, TEXT("label"), D.Id);
        D.Emotion = MeridianJson::Str(E, TEXT("emotion"));
        D.Shape.Read(E->GetObjectField(TEXT("controls")));
        D.In = MeridianJson::Num(E, TEXT("in"), D.In);
        D.Hold = MeridianJson::Num(E, TEXT("hold"), D.Hold);
        D.Out = MeridianJson::Num(E, TEXT("out"), D.Out);
        D.Ease = ParseEase(MeridianJson::Str(E, TEXT("curve"), TEXT("smooth")));
        D.Asymmetry = MeridianJson::Num(E, TEXT("asymmetry"), 0.0);
        D.Priority = int32(MeridianJson::Num(E, TEXT("priority"), 1));
        D.Cooldown = MeridianJson::Num(E, TEXT("cooldown"), 0.0);
        D.Incompatible = MeridianJson::Strings(E, TEXT("incompatible"));
        const FVector H = MeridianJson::Vec(E, TEXT("head"));   // [pitch, yaw, roll]
        D.HeadPitch = H.X; D.HeadYaw = H.Y; D.HeadRoll = H.Z;
        if (D.Id.IsEmpty()) continue;
        Expressions.Add(D.Id, D);
        ExpressionOrder.Add(D.Id);
        const int32 Emo = EmoIndex(D.Emotion);
        if (Emo != INDEX_NONE && EmotionExpression[Emo].IsEmpty()) EmotionExpression[Emo] = D.Id;
    }
    for (const TSharedPtr<FJsonObject>& E : MeridianJson::Objects(P, TEXT("micro_expressions")))
    {
        FPerfMicroDef D;
        D.Id = MeridianJson::Str(E, TEXT("id"));
        D.Label = MeridianJson::Str(E, TEXT("label"), D.Id);
        D.Shape.Read(E->GetObjectField(TEXT("controls")));
        D.MinMs = MeridianJson::Num(E, TEXT("min_ms"), D.MinMs);
        D.MaxMs = MeridianJson::Num(E, TEXT("max_ms"), D.MaxMs);
        D.Attack = MeridianJson::Num(E, TEXT("attack"), D.Attack);
        D.Release = MeridianJson::Num(E, TEXT("release"), D.Release);
        D.Cooldown = MeridianJson::Num(E, TEXT("cooldown"), D.Cooldown);
        D.bSided = MeridianJson::Bool(E, TEXT("sided"));
        D.bRegulation = MeridianJson::Bool(E, TEXT("regulation"));
        D.Special = MeridianJson::Str(E, TEXT("special"));
        D.Breath = MeridianJson::Num(E, TEXT("breath"), 0.0);
        const TSharedPtr<FJsonObject>* L;
        if (E->TryGetObjectField(TEXT("leaks"), L))
            for (const auto& KV : (*L)->Values)
            {
                const int32 Emo = EmoIndex(FString(KV.Key));
                double W = 0.0;
                if (Emo != INDEX_NONE && KV.Value->TryGetNumber(W)) D.Leaks.Add(Emo, float(W));
            }
        if (D.Id.IsEmpty()) continue;
        Micros.Add(D.Id, D);
        MicroOrder.Add(D.Id);
    }
    for (const TSharedPtr<FJsonObject>& E : MeridianJson::Objects(P, TEXT("gestures")))
    {
        FPerfGestureDef D;
        D.Id = MeridianJson::Str(E, TEXT("id"));
        D.Label = MeridianJson::Str(E, TEXT("label"), D.Id);
        D.Status = MeridianJson::Str(E, TEXT("status"), TEXT("procedural"));
        D.Method = MeridianJson::Str(E, TEXT("method"));
        D.Notes = MeridianJson::Str(E, TEXT("notes"));
        D.Duration = MeridianJson::Num(E, TEXT("duration"), D.Duration);
        D.Amplitude = MeridianJson::Num(E, TEXT("amplitude"), D.Amplitude);
        if (D.Id.IsEmpty()) continue;
        Gestures.Add(D.Id, D);
        GestureOrder.Add(D.Id);
    }
    for (const TSharedPtr<FJsonObject>& E : MeridianJson::Objects(P, TEXT("glances")))
    {
        FPerfGlanceRule G;
        G.Character = MeridianJson::Str(E, TEXT("character"));
        G.Target = MeridianJson::Str(E, TEXT("target"));
        G.Facts = MeridianJson::Strings(E, TEXT("facts"));
        G.Base = MeridianJson::Num(E, TEXT("base"), G.Base);
        Glances.Add(G);
    }
    const TSharedPtr<FJsonObject>* St;
    if (P->TryGetObjectField(TEXT("stimuli"), St))
        for (const auto& KV : (*St)->Values)
        {
            const TSharedPtr<FJsonObject> E = KV.Value->AsObject();
            FPerfStimulusDef D;
            D.Kind = MeridianJson::Str(E, TEXT("kind"), FString(KV.Key).ToLower());
            D.Pressure = MeridianJson::Num(E, TEXT("pressure"), 0.0);
            D.Personal = MeridianJson::Num(E, TEXT("personal"), 0.0);
            const TSharedPtr<FJsonObject>* Push;
            if (E->TryGetObjectField(TEXT("push"), Push)) D.Push.Read(*Push);
            Stimuli.Add(FString(KV.Key), D);
        }
    for (const TSharedPtr<FJsonObject>& O : MeridianJson::Objects(P, TEXT("observations")))
        Observations.Add({ MeridianJson::Str(O, TEXT("event")), MeridianJson::Str(O, TEXT("text")) });
    const TSharedPtr<FJsonObject>* MH;
    if (P->TryGetObjectField(TEXT("metahumans"), MH))
        for (const auto& KV : (*MH)->Values) MetaHumans.Add(FString(KV.Key), KV.Value->AsString());
    const TSharedPtr<FJsonObject> Pr = MeridianJson::Load(Dir / TEXT("Presets.json"));
    for (const TSharedPtr<FJsonObject>& E : MeridianJson::Objects(Pr, TEXT("presets")))
    {
        FPerfPresetDef D;
        D.Id = MeridianJson::Str(E, TEXT("id"));
        D.Label = MeridianJson::Str(E, TEXT("label"), D.Id);
        D.Notes = MeridianJson::Str(E, TEXT("notes"));
        const TSharedPtr<FJsonObject>* O;
        if (E->TryGetObjectField(TEXT("felt"), O)) D.Felt.Read(*O);
        if (E->TryGetObjectField(TEXT("shown"), O)) D.Shown.Read(*O);
        D.SelfControl = MeridianJson::Num(E, TEXT("self_control"), -1.0);
        D.Expressiveness = MeridianJson::Num(E, TEXT("expressiveness"), -1.0);
        D.EyeContact = MeridianJson::Num(E, TEXT("eye_contact"), -1.0);
        D.GestureFrequency = MeridianJson::Num(E, TEXT("gesture_frequency"), -1.0);
        D.BlinkFrequency = MeridianJson::Num(E, TEXT("blink_frequency"), -1.0);
        D.Humanity = MeridianJson::Num(E, TEXT("humanity"), -1.0);
        for (const TSharedPtr<FJsonObject>& X : MeridianJson::Objects(E, TEXT("hold")))
        {
            D.Expressions.Add(MeridianJson::Str(X, TEXT("id")));
            D.ExpressionIntensity.Add(MeridianJson::Num(X, TEXT("intensity"), 0.5));
        }
        if (D.Id.IsEmpty()) continue;
        Presets.Add(D.Id, D);
        PresetOrder.Add(D.Id);
    }
    if (!Pr.IsValid()) Errors.Add(TEXT("Presets.json missing or invalid"));
    const TSharedPtr<FJsonObject> Prof = MeridianJson::Load(Dir / TEXT("Profiles.json"));
    for (const TSharedPtr<FJsonObject>& E : MeridianJson::Objects(Prof, TEXT("profiles")))
    {
        FPerfProfile D;
        D.Character = MeridianJson::Str(E, TEXT("character_id"));
        D.Read(E->GetObjectField(TEXT("behaviour_profile")));
        if (!D.Character.IsEmpty()) Profiles.Add(D.Character, D);
    }
    if (!Prof.IsValid()) Errors.Add(TEXT("Profiles.json missing or invalid"));
    const TSharedPtr<FJsonObject> V = MeridianJson::Load(Dir / TEXT("VoiceCues.json"));
    for (const TSharedPtr<FJsonObject>& E : MeridianJson::Objects(V, TEXT("cues")))
    {
        FPerfVoiceCue C;
        C.Id = MeridianJson::Str(E, TEXT("id"));
        C.Character = MeridianJson::Str(E, TEXT("character"));
        C.Category = MeridianJson::Str(E, TEXT("category"));
        C.Emotion = MeridianJson::Str(E, TEXT("emotion"));
        C.File = MeridianJson::Str(E, TEXT("file"));
        C.Subtitle = MeridianJson::Str(E, TEXT("subtitle"));
        C.LipSync = MeridianJson::Str(E, TEXT("lipsync"));
        C.Conditions = MeridianJson::Strings(E, TEXT("conditions"));
        C.Probability = MeridianJson::Num(E, TEXT("probability"), C.Probability);
        C.Cooldown = MeridianJson::Num(E, TEXT("cooldown"), C.Cooldown);
        VoiceCues.Add(C);
    }
    return Errors.Num() == 0;
}

const FPerfGazePoint* FPerfWorld::Find(const FString& Name) const
{
    for (const FPerfGazePoint& P : Points) if (P.bValid && P.Name == Name) return &P;
    return nullptr;
}

float FPerfActive::Weight() const
{
    float W;
    if (T < In) W = MeridianPerf::Ease(Ease, In > 0.f ? T / In : 1.f);
    else if (bHeld || T < In + Hold) W = 1.f;
    else W = 1.f - MeridianPerf::Ease(Ease, Out > 0.f ? (T - In - Hold) / Out : 1.f);
    return FMath::Clamp(W, 0.f, 1.f) * Intensity;
}

// ================================================================ model
void FPerfModel::Init(const FPerfLibrary* InLib, const FPerfProfile& InProfile, int32 Seed)
{
    Lib = InLib;
    BaseProfile = InProfile;
    Profile = InProfile;
    Rng.Initialize(Seed);
    ResetNeutral();
    NextBlink = float(Rng.FRandRange(0.5f, 2.5f));
    BreathPhase = float(Rng.FRandRange(0.f, 2.f * PI));
    NoiseT = float(Rng.FRandRange(0.f, 100.f));
}

void FPerfModel::ResetNeutral()
{
    Profile = BaseProfile;
    Target = BaseProfile.Baseline;
    Want = FPerfEmotions();
    Pressure = 0.f;
    Preset.Reset();
    ActiveExpressions.Reset();
    ActiveMicros.Reset();
    ActiveGestures.Reset();
    Pending.Reset();
    GlanceQueue.Reset();
    PrimaryTarget = TEXT("detective");
    LastReason = TEXT("neutral");
}

void FPerfModel::Note(const FString& Text)
{
    Log.Add({ Clock, Text });
    if (Log.Num() > 60) Log.RemoveAt(0, Log.Num() - 60);
}

void FPerfModel::ApplyPreset(const FString& Id)
{
    const FPerfPresetDef* P = Lib ? Lib->Presets.Find(Id) : nullptr;
    if (!P) return;
    ResetNeutral();
    Preset = Id;
    Target = P->Felt;
    for (int32 i = 0; i < Num; ++i) Target[i] = FMath::Max(Target[i], BaseProfile.Baseline[i]);
    Want = P->Shown;
    if (P->SelfControl >= 0.f) Profile.SelfControl = P->SelfControl;
    if (P->Expressiveness >= 0.f) Profile.Expressiveness = P->Expressiveness;
    if (P->EyeContact >= 0.f) Profile.EyeContact = P->EyeContact;
    if (P->GestureFrequency >= 0.f) Profile.GestureFrequency = P->GestureFrequency;
    if (P->BlinkFrequency >= 0.f) Profile.BlinkFrequency = P->BlinkFrequency;
    if (P->Humanity >= 0.f) Profile.Humanity = P->Humanity;
    for (int32 i = 0; i < P->Expressions.Num(); ++i)
        PlayExpression(P->Expressions[i], P->ExpressionIntensity.IsValidIndex(i) ? P->ExpressionIntensity[i] : 0.5f, -1.f, TEXT("preset ") + Id, true);
    LastReason = TEXT("preset ") + Id;
    Note(TEXT("preset ") + Id);
}

void FPerfModel::PlayExpression(const FString& Id, float Intensity, float Duration, const FString& Reason, bool bHold)
{
    const FPerfExpressionDef* D = Lib ? Lib->Expressions.Find(Id) : nullptr;
    if (!D) return;
    if (!bHold && D->Cooldown > 0.f)
    {
        if (const double* Until = Cooldowns.Find(Id)) if (*Until > Clock) return;
        Cooldowns.Add(Id, Clock + D->Cooldown);
    }
    // incompatible expressions of lower priority fade out
    for (FPerfActive& A : ActiveExpressions)
    {
        const FPerfExpressionDef* O = Lib->Expressions.Find(A.Id);
        const bool bClash = D->Incompatible.Contains(A.Id) || (O && O->Incompatible.Contains(Id));
        if (bClash && O && O->Priority <= D->Priority && !A.Done())
        {
            A.bHeld = false;
            A.Hold = FMath::Max(0.f, A.T - A.In);
        }
    }
    ActiveExpressions.RemoveAll([&Id](const FPerfActive& A) { return A.Id == Id; });
    FPerfActive A;
    A.Id = Id; A.Reason = Reason;
    const float S = FMath::Max(0.2f, TransitionSpeed);
    A.In = D->In / S; A.Out = D->Out / S;
    A.Hold = Duration > 0.f ? FMath::Max(0.f, Duration - A.In - A.Out) : D->Hold;
    A.Intensity = FMath::Clamp(Intensity, 0.f, 1.f);
    A.Ease = D->Ease;
    A.bHeld = bHold;
    ActiveExpressions.Add(A);
    LastReactionTime = Clock;
    LastReason = Reason.IsEmpty() ? Id : Reason;
    Events.Add({ Clock, FString::Printf(TEXT("EXPR %s %.2f %.2f"), *Id, A.Intensity, A.In + A.Hold + A.Out) });
    Note(FString::Printf(TEXT("expression %s %.2f (%s)"), *Id, A.Intensity, *LastReason));
}

void FPerfModel::StopExpression(const FString& Id)
{
    for (FPerfActive& A : ActiveExpressions)
        if (A.Id == Id) { A.bHeld = false; A.Hold = FMath::Max(0.f, A.T - A.In); }
}

void FPerfModel::PlayMicro(const FString& Id, float Intensity, float DurationMs, int32 Side, const FString& Reason)
{
    const FPerfMicroDef* D = Lib ? Lib->Micros.Find(Id) : nullptr;
    if (!D) return;
    if (const double* Until = Cooldowns.Find(TEXT("micro:") + Id)) if (*Until > Clock && Reason != TEXT("lab")) return;
    Cooldowns.Add(TEXT("micro:") + Id, Clock + D->Cooldown);
    const float Ms = DurationMs > 0.f ? DurationMs : float(Rng.FRandRange(D->MinMs, D->MaxMs));
    const float Dur = Ms / 1000.f;
    if (D->Special == TEXT("blink_rapid")) { BlinkBurst = Rng.RandRange(3, 5); NextBlink = 0.f; }
    else if (D->Special == TEXT("blink_slow")) { BlinkSlowT = 0.f; }
    if (D->Breath > 0.f) SighT = 0.f;
    FPerfActive A;
    A.Id = Id; A.Reason = Reason;
    A.In = Dur * D->Attack; A.Out = Dur * D->Release; A.Hold = FMath::Max(0.f, Dur - A.In - A.Out);
    A.Intensity = FMath::Clamp(Intensity, 0.f, 1.f);
    A.Ease = EPerfEase::Smooth;
    A.Side = D->bSided ? (Side != 0 ? Side : (Rng.FRand() < 0.5f ? 1 : -1)) : 0;
    ActiveMicros.Add(A);
    LastReactionTime = Clock;
    LastReason = Reason.IsEmpty() ? Id : Reason;
    Events.Add({ Clock, FString::Printf(TEXT("MICRO %s %.2f %.2f"), *Id, A.Intensity, Dur) });
    Note(FString::Printf(TEXT("micro %s %.2f %.0fms (%s)"), *Id, A.Intensity, Ms, *LastReason));
}

void FPerfModel::PlayGesture(const FString& Id, float Intensity, float Duration, const FString& Reason)
{
    // CROSS_ARMS has no credible procedural pose (tried with IK: forearms, wrists and hands never read as natural). Until
    // an authored animation exists it is played as a closing-up of equal meaning: trunk back, shoulders closed, hands
    // brought together in front. -MeridianCrossArms keeps the IK pose, for work on it in the lab.
    if (Id == TEXT("CROSS_ARMS") && !FParse::Param(FCommandLine::Get(), TEXT("MeridianCrossArms")))
    {
        Note(FString::Printf(TEXT("gesture CROSS_ARMS (%s) [asset missing: substitute DEFENSIVE_POSTURE + CLASP_HANDS]"), *Reason));
        const FString Why = FString::Printf(TEXT("CROSS_ARMS substitute: %s"), *Reason);
        PlayGesture(TEXT("DEFENSIVE_POSTURE"), Intensity * 0.7f, Duration, Why);
        PlayGesture(TEXT("CLASP_HANDS"), Intensity, Duration, Why);
        return;
    }
    const FPerfGestureDef* D = Lib ? Lib->Gestures.Find(Id) : nullptr;
    if (!D) return;
    const float Dur = Duration > 0.f ? Duration : D->Duration;
    FPerfActive A;
    A.Id = Id; A.Reason = Reason;
    A.In = Dur * 0.3f; A.Out = Dur * 0.35f; A.Hold = Dur - A.In - A.Out;
    A.Intensity = FMath::Clamp(Intensity * D->Amplitude, 0.f, 1.5f);
    ActiveGestures.RemoveAll([&Id](const FPerfActive& X) { return X.Id == Id; });
    ActiveGestures.Add(A);
    if (Id == TEXT("NOD") || Id == TEXT("HEAD_SHAKE")) { NodT = 0.f; NodAmp = Intensity; NodCount = Id == TEXT("NOD") ? 2 : 3; bShake = Id == TEXT("HEAD_SHAKE"); }
    if (Id == TEXT("WEIGHT_SHIFT")) { WeightGoal = WeightGoal > 0.f ? -float(Rng.FRandRange(0.5f, 1.f)) : float(Rng.FRandRange(0.5f, 1.f)); WeightTimer = float(Rng.FRandRange(7.f, 14.f)); }
    if (Id == TEXT("ADJUST_CUFF")) Glance(TEXT("cuff"), 0.f, Dur * 0.6f, 0.45f, TEXT("gesture ADJUST_CUFF"));
    LastReactionTime = Clock;
    Events.Add({ Clock, FString::Printf(TEXT("GESTURE %s %.2f %.2f"), *Id, A.Intensity, Dur) });
    Note(FString::Printf(TEXT("gesture %s (%s)%s"), *Id, *Reason, D->Status == TEXT("missing") ? TEXT(" [asset missing: substitute]") : TEXT("")));
}

void FPerfModel::Glance(const FString& InTarget, float Delay, float Duration, float HeadShare, const FString& Reason)
{
    FGlance G;
    G.Target = InTarget; G.Delay = Delay; G.Duration = Duration; G.HeadShare = HeadShare; G.Reason = Reason;
    GlanceQueue.Add(G);
}

void FPerfModel::Schedule(const FPerfAction& A)
{
    Pending.Add(A);
}

void FPerfModel::StartAction(const FPerfAction& A)
{
    const FString& Id = A.Action;
    if (Id == TEXT("GLANCE_AT")) { Glance(A.Target, 0.f, A.Duration > 0.f ? A.Duration : 0.5f, A.Intensity < 1.f ? A.Intensity : 0.2f, A.Reason); return; }
    if (Id == TEXT("LOOK_AT")) { LookAt(A.Target, A.Reason); return; }
    if (Id == TEXT("AVERT_GAZE")) { bAverting = false; PhaseLeft = 0.f; return; }
    if (Lib->Micros.Contains(Id)) { PlayMicro(Id, A.Intensity, A.Duration > 0.f ? A.Duration * 1000.f : -1.f, 0, A.Reason); return; }
    if (Lib->Expressions.Contains(Id)) { PlayExpression(Id, A.Intensity, A.Duration, A.Reason); return; }
    if (Lib->Gestures.Contains(Id)) { PlayGesture(Id, A.Intensity, A.Duration, A.Reason); return; }
    const int32 Emo = EmoIndex(Id);
    if (Emo != INDEX_NONE) { Target[Emo] = FMath::Clamp(A.Intensity, 0.f, 1.f); return; }
    Note(TEXT("unknown action ") + Id);
}

void FPerfModel::React(const FStimulus& S)
{
    const float Sens = 0.5f + Profile.PressureSensitivity;
    Pressure = FMath::Clamp(Pressure + S.Pressure * Sens * 0.6f, 0.f, 1.f);
    // felt emotion moves (sudden part through Felt directly: a stimulus is not smoothed in)
    for (int32 i = 0; i < Num; ++i)
    {
        const float Push = S.Push[i] * (i == Anger || i == Fear || i == Anxiety ? Sens : 1.f) * (0.7f + 0.6f * S.Personal);
        if (Push <= 0.f) continue;
        Target[i] = FMath::Clamp(FMath::Max(Target[i], Felt[i]) + Push, 0.f, 1.f);
        Felt[i] = FMath::Clamp(Felt[i] + Push * 0.6f, 0.f, 1.f);
    }
    LastReason = S.Reason.IsEmpty() ? S.Kind : S.Reason;
    Note(FString::Printf(TEXT("stimulus %s p=%.2f (%s)"), *S.Kind, S.Pressure, *LastReason));
    Events.Add({ Clock, TEXT("STIMULUS ") + S.Kind });

    // 0 ms: attention to the detective
    PrimaryTarget = TEXT("detective");
    bAverting = false;
    PhaseLeft = float(Rng.FRandRange(0.8f, 1.6f));
    const float Ctrl = Control;
    float TotalPush = 0.f;
    int32 Strongest = Anxiety;
    for (int32 i = 0; i < Num; ++i) { TotalPush += S.Push[i]; if (S.Push[i] > S.Push[Strongest]) Strongest = i; }
    // 150-250 ms: startle is hard to suppress
    if (S.Push[Surprise] > 0.15f)
        Schedule({ TEXT("EYES_WIDEN"), FString(), S.Kind + TEXT(": startle"), 0.12f, 0.35f, FMath::Clamp(S.Push[Surprise] * (1.2f - 0.6f * Ctrl), 0.15f, 0.9f) });
    // 200 ms: the micro-reaction, if control does not catch it
    const float PMicro = FMath::Clamp(TotalPush * (1.15f - Ctrl) * 1.3f + 0.15f * Profile.Impulsiveness, 0.f, 0.95f);
    if (TotalPush > 0.05f && Rng.FRand() < PMicro)
    {
        TArray<FString> Ids; TArray<float> W; float Sum = 0.f;
        for (const FString& Id : Lib->MicroOrder)
        {
            const FPerfMicroDef& M = Lib->Micros[Id];
            if (M.bRegulation) continue;
            if (const float* Lw = M.Leaks.Find(Strongest)) { Ids.Add(Id); W.Add(*Lw); Sum += *Lw; }
        }
        if (Sum > 0.f)
        {
            float R = Rng.FRand() * Sum; int32 k = 0;
            for (; k < W.Num() - 1 && R > W[k]; ++k) R -= W[k];
            Schedule({ Ids[k], FString(), FString::Printf(TEXT("%s: %s escapes control (%.2f)"), *S.Kind, EmoNames[Strongest], Ctrl),
                       float(Rng.FRandRange(0.18f, 0.3f)), -1.f, FMath::Clamp(0.3f + 0.6f * S.Push[Strongest] * (1.1f - Ctrl), 0.2f, 0.85f) });
            ++Leaks;
        }
    }
    // 300-500 ms: the involuntary glance toward a hidden location the character knows
    bool bGlanced = false;
    if (!S.GlanceTarget.IsEmpty() && S.GlanceBase > 0.f)
    {
        const float Arousal = FMath::Max3(Felt[Fear], Felt[Anxiety], Felt[Surprise] * 0.7f);
        const float P = FMath::Clamp(S.GlanceBase * FMath::Pow(FMath::Max(0.f, 1.f - Ctrl), 0.7f) * (0.45f + Arousal) * (0.6f + 0.6f * Pressure), 0.f, 0.9f);
        const float Roll = Rng.FRand();
        Note(FString::Printf(TEXT("glance check %s p=%.2f roll=%.2f ctrl=%.2f"), *S.GlanceTarget, P, Roll, Ctrl));
        if (Roll < P)
        {
            const float Dur = float(Rng.FRandRange(0.3f, 0.75f)) * (1.2f - 0.4f * Ctrl);
            Glance(S.GlanceTarget, float(Rng.FRandRange(0.25f, 0.5f)), Dur, float(Rng.FRandRange(0.08f, 0.22f)),
                   FString::Printf(TEXT("%s: knows where it is, control %.2f"), *S.Kind, Ctrl));
            bGlanced = true;
            ++Glances;
        }
    }
    // 400 ms: thinking / avoidance of the gaze
    if (!bGlanced)
    {
        const float PThink = S.Kind == TEXT("question") || S.Kind == TEXT("secret") ? 0.45f : 0.2f;
        const float PAvoid = FMath::Clamp(S.Push[Embarrassment] + S.Push[Sadness] * 0.5f + S.Push[Anxiety] * (1.f - Ctrl), 0.f, 0.8f);
        if (Rng.FRand() < PThink + PAvoid)
            Schedule({ TEXT("AVERT_GAZE"), FString(), S.Kind + TEXT(": looks away to think or to avoid"), float(Rng.FRandRange(0.35f, 0.55f)), 0.f, 1.f });
    }
    // 700 ms: trying to recompose (only a character with some control does it)
    if (Ctrl > 0.45f && TotalPush > 0.2f && Rng.FRand() < Ctrl * 0.7f)
    {
        static const TCHAR* Reg[] = { TEXT("FACE_RELAX"), TEXT("SWALLOW"), TEXT("SILENT_EXHALE") };
        const float Fear01 = Felt[Fear] + Felt[Anxiety];
        const int32 k = Fear01 > 0.6f && Rng.FRand() < 0.5f ? 1 : Rng.RandRange(0, 2);
        Schedule({ Reg[k], FString(), S.Kind + TEXT(": recomposes"), float(Rng.FRandRange(0.65f, 0.9f)), -1.f, float(Rng.FRandRange(0.35f, 0.6f)) });
    }
    // 1000 ms: back to the detective, breath before speaking
    Schedule({ TEXT("LOOK_AT"), TEXT("detective"), S.Kind + TEXT(": about to answer"), 1.0f, 0.f, 1.f });
    LastReactionTime = Clock;
}

void FPerfModel::TickPending(float Dt)
{
    for (int32 i = 0; i < Pending.Num();)
    {
        Pending[i].Delay -= Dt;
        if (Pending[i].Delay <= 0.f) { const FPerfAction A = Pending[i]; Pending.RemoveAt(i); StartAction(A); }
        else ++i;
    }
}

void FPerfModel::TickEmotions(float Dt)
{
    const float S = FMath::Max(0.2f, TransitionSpeed);
    Pressure = Approach(Pressure, 0.f, Dt, 30.f);
    if (bDecayToMood)
        for (int32 i = 0; i < Num; ++i) Target[i] = Approach(Target[i], FMath::Max(Mood[i], BaseProfile.Baseline[i]), Dt, 25.f);
    for (int32 i = 0; i < Num; ++i)
    {
        float Goal = Target[i];
        if (i == Anxiety) Goal = FMath::Max(Goal, Profile.BaselineAnxiety * 0.6f + Pressure * Profile.PressureSensitivity * 0.7f);
        const float Tau = (Goal > Felt[i] ? (i == Surprise ? 0.15f : 0.7f) : (i == Surprise ? 1.2f : 6.f)) / S;
        Felt[i] = Approach(Felt[i], Goal, Dt, Tau);
    }
    // surprise does not last
    Target[Surprise] = Approach(Target[Surprise], 0.f, Dt, 2.5f / S);
    const float Arousal = FMath::Max3(Felt[Fear], Felt[Anxiety], FMath::Max(Felt[Anger], Felt[Surprise] * 0.7f));
    const float Goal = FMath::Clamp(Profile.SelfControl - Pressure * Profile.PressureSensitivity * 0.35f
        - Arousal * 0.3f * (1.f - Profile.SelfControl) - Profile.Impulsiveness * 0.08f, 0.f, 1.f);
    Control = Approach(Control, Goal, Dt, 0.8f);
    const float Suppress = Control * Profile.EmotionalSuppression;
    const float Scale = 0.2f + 1.05f * Profile.Expressiveness;
    for (int32 i = 0; i < Num; ++i)
    {
        const float Hide = Felt[i] > Want[i] ? Suppress : 0.f;
        const float FromFeeling = Felt[i] * (1.f - Hide);
        const float Acted = Want[i] > Felt[i] ? Want[i] * (0.35f + 0.65f * Profile.ActingSkill) : 0.f;
        const float V = FMath::Max(FromFeeling, Acted) * Scale;
        Visible[i] = Approach(Visible[i], FMath::Clamp(V, 0.f, 1.f), Dt, 0.35f / S);
    }
}

void FPerfModel::TickLeaks(float Dt)
{
    if (!bAutonomous) return;
    NextLeakCheck -= Dt;
    if (NextLeakCheck > 0.f) return;
    NextLeakCheck = 0.25f;
    const float Suppress = Control * Profile.EmotionalSuppression;
    float H[Num]; float Sum = 0.f;
    for (int32 i = 0; i < Num; ++i) { H[i] = Felt[i] > Want[i] ? Felt[i] * Suppress : 0.f; Sum += H[i]; }
    // acting a feeling one does not have also "leaks": the act slips
    float Acting = 0.f;
    for (int32 i = 0; i < Num; ++i) if (Want[i] > Felt[i]) Acting += (Want[i] - Felt[i]) * (1.f - Profile.ActingSkill);
    const float Rate = (Sum * (1.15f - Control) * (0.25f + Pressure) * 0.6f + Acting * 0.05f) * Profile.Humanity;
    if (Rng.FRand() >= Rate * 0.25f) return;
    // which feeling escapes
    float R = Rng.FRand() * FMath::Max(Sum, 1e-4f);
    int32 Emo = 0;
    for (; Emo < Num - 1 && R > H[Emo]; ++Emo) R -= H[Emo];
    TArray<FString> Ids; TArray<float> W; float WSum = 0.f;
    for (const FString& Id : Lib->MicroOrder)
    {
        const FPerfMicroDef& M = Lib->Micros[Id];
        if (M.bRegulation) continue;
        if (const double* Until = Cooldowns.Find(TEXT("micro:") + Id)) if (*Until > Clock) continue;
        float Wt = 0.f;
        if (const float* Lw = M.Leaks.Find(Emo)) Wt = *Lw;
        if (Profile.PersonalGestures.Contains(Id)) Wt *= 2.f;   // a character's own habits come out first
        if (Wt > 0.f) { Ids.Add(Id); W.Add(Wt); WSum += Wt; }
    }
    if (WSum <= 0.f) return;
    float Pick = Rng.FRand() * WSum; int32 k = 0;
    for (; k < W.Num() - 1 && Pick > W[k]; ++k) Pick -= W[k];
    const float Intensity = FMath::Clamp(0.25f + 0.6f * H[Emo] * (1.1f - 0.5f * Control), 0.15f, 0.85f);
    PlayMicro(Ids[k], Intensity, -1.f, 0, FString::Printf(TEXT("leak: %s %.2f held back (control %.2f)"), EmoNames[Emo], Felt[Emo], Control));
    ++Leaks;
    if (Rng.FRand() < Control * 0.6f)
    {
        static const TCHAR* Reg[] = { TEXT("FACE_RELAX"), TEXT("SWALLOW"), TEXT("SILENT_EXHALE") };
        Schedule({ Reg[Rng.RandRange(0, 2)], FString(), TEXT("recovers after a leak"), float(Rng.FRandRange(0.3f, 0.9f)), -1.f, float(Rng.FRandRange(0.3f, 0.55f)) });
    }
}

void FPerfModel::TickBlinks(float Dt, const FPerfWorld& W)
{
    const float Stare = FMath::Max(Felt[Anger], Felt[Suspicion]) * 0.35f;
    BlinkRate = (6.f + 22.f * Profile.BlinkFrequency) * (1.f + 0.9f * Felt[Anxiety] + 0.6f * Felt[Fear] + 0.3f * Pressure) * (1.f - Stare)
        * (W.bSpeaking ? 1.15f : 1.f) * FMath::Lerp(0.15f, 1.f, Profile.Humanity);
    if (BlinkT >= 0.f)
    {
        BlinkT += Dt;
        const float Close = 0.07f, Open = BlinkDur;
        if (BlinkT > Close + BlinkHold + Open) BlinkT = -1.f;
    }
    if (BlinkSlowT >= 0.f)
    {
        BlinkSlowT += Dt;
        if (BlinkSlowT > 0.85f) BlinkSlowT = -1.f;
    }
    NextBlink -= Dt;
    if (bAutonomous && NextBlink <= 0.f && BlinkT < 0.f && BlinkSlowT < 0.f)
    {
        BlinkT = 0.f;
        BlinkDur = float(Rng.FRandRange(0.1f, 0.16f));
        BlinkHold = float(Rng.FRandRange(0.01f, 0.05f));
        ++Blinks;
        if (BlinkBurst > 0) { --BlinkBurst; NextBlink = float(Rng.FRandRange(0.22f, 0.35f)); }
        else if (Rng.FRand() < 0.12f) NextBlink = float(Rng.FRandRange(0.25f, 0.4f));   // double blink
        else
        {
            const float Mean = 60.f / FMath::Max(BlinkRate, 1.f);
            NextBlink = FMath::Clamp(-Mean * FMath::Loge(FMath::Max(Rng.FRand(), 0.02f)), 0.6f, 14.f);
        }
    }
    float B = 0.f;
    if (BlinkT >= 0.f)
    {
        const float Close = 0.07f;
        if (BlinkT < Close) B = MeridianPerf::Ease(EPerfEase::EaseIn, BlinkT / Close);
        else if (BlinkT < Close + BlinkHold) B = 1.f;
        else B = 1.f - MeridianPerf::Ease(EPerfEase::EaseOut, (BlinkT - Close - BlinkHold) / BlinkDur);
    }
    if (BlinkSlowT >= 0.f)
    {
        const float T = BlinkSlowT;
        B = FMath::Max(B, T < 0.3f ? MeridianPerf::Ease(EPerfEase::Smooth, T / 0.3f) : T < 0.45f ? 1.f : 1.f - MeridianPerf::Ease(EPerfEase::Smooth, (T - 0.45f) / 0.4f));
    }
    if (B > 0.f) { Acc.FindOrAdd(Full(TEXT("eyeBlinkL"))) = FMath::Max(Acc.FindRef(Full(TEXT("eyeBlinkL"))), B); Acc.FindOrAdd(Full(TEXT("eyeBlinkR"))) = FMath::Max(Acc.FindRef(Full(TEXT("eyeBlinkR"))), B); }
}

void FPerfModel::TickGaze(float Dt, const FPerfWorld& W)
{
    // ---- choose what to look at
    FString Want_ = PrimaryTarget;
    float HeadShare = 0.85f;
    FString Why = LastReason;
    const FPerfGazePoint* Det = W.Find(TEXT("detective"));
    const bool bEngaged = W.bTalking || (Det && W.bDetectiveNear);
    if (!W.Find(Want_)) Want_ = Det ? TEXT("detective") : TEXT("forward");
    // eye contact rhythm while engaged with the detective
    const float Contact = FMath::Clamp(Profile.EyeContact * (1.f - 0.6f * Felt[Embarrassment] - 0.4f * Felt[Sadness] - 0.25f * Felt[Anxiety] * (1.f - Control))
        * (1.f + 0.3f * Felt[Anger] + 0.3f * Felt[Suspicion] + 0.2f * Felt[Contempt]), 0.05f, 1.f);
    PhaseLeft -= Dt;
    if (bAutonomous && Want_ == TEXT("detective") && PhaseLeft <= 0.f)
    {
        bAverting = !bAverting && Rng.FRand() > Contact * 0.35f;
        if (bAverting)
        {
            PhaseLeft = float(Rng.FRandRange(0.4f, 1.6f)) * (1.f + Felt[Embarrassment]);
            const float Side = Rng.FRand() < 0.5f ? -1.f : 1.f;
            if (Felt[Embarrassment] + Felt[Sadness] > 0.35f || Rng.FRand() < Felt[Anxiety] * 0.5f)
            { AvertYaw = Side * float(Rng.FRandRange(5.f, 16.f)); AvertPitch = -float(Rng.FRandRange(12.f, 24.f)); AvertTarget = TEXT("down"); }
            else if (!W.bSpeaking && LastReactionTime >= 0.0 && Clock - LastReactionTime < 3.0)
            { AvertYaw = Side * float(Rng.FRandRange(10.f, 20.f)); AvertPitch = float(Rng.FRandRange(4.f, 12.f)); AvertTarget = TEXT("thinking"); }
            else
            { AvertYaw = Side * float(Rng.FRandRange(9.f, 22.f)); AvertPitch = float(Rng.FRandRange(-8.f, 2.f)); AvertTarget = TEXT("aside"); }
        }
        else PhaseLeft = FMath::Max(0.6f, float(Rng.FRandRange(1.5f, 3.5f)) * (0.4f + 1.6f * Contact));
    }
    // idle: not engaged, wander slowly between points
    float GY = 0.f, GP = 0.f;
    if (const FPerfGazePoint* P = W.Find(Want_)) { GY = P->Yaw; GP = P->Pitch; }
    if (Want_ == TEXT("detective") && !bEngaged && bAutonomous)
    {
        // detective far: only occasional checks; mostly a resting gaze slightly down and forward
        if (!bAverting) { GY *= 0.6f; }
    }
    GazeTarget = Want_;
    GazeReason = Why;
    if (bAverting && Want_ == TEXT("detective"))
    {
        const FPerfGazePoint* P = W.Find(TEXT("detective"));
        GY = (P ? P->Yaw : 0.f) + AvertYaw; GP = (P ? P->Pitch : 0.f) + AvertPitch;
        HeadShare = AvertTarget == TEXT("down") ? 0.5f : 0.3f;
        GazeTarget = TEXT("detective (") + AvertTarget + TEXT(")");
        GazeReason = AvertTarget == TEXT("thinking") ? TEXT("recalling") : AvertTarget == TEXT("down") ? TEXT("avoids the eyes") : TEXT("breaks eye contact");
    }
    else if (Want_ == TEXT("detective"))
    {
        // scan between the detective's eyes and, now and then, the mouth
        EyeSwitchT -= Dt;
        if (EyeSwitchT <= 0.f) { EyeSide = Rng.FRand() < 0.12f ? 2 : (EyeSide == 0 ? 1 : 0); EyeSwitchT = float(Rng.FRandRange(0.4f, 1.3f)); }
        const FPerfGazePoint* P = W.Find(TEXT("detective"));
        const float Spread = P ? FMath::RadiansToDegrees(FMath::Atan2(3.2f, FMath::Max(P->Distance, 30.f))) : 1.f;
        GY += EyeSide == 0 ? -Spread : EyeSide == 1 ? Spread : 0.f;
        if (EyeSide == 2) GP -= Spread * 2.2f;
    }
    // glances override everything for their duration
    if (GlanceQueue.Num())
    {
        FGlance& G = GlanceQueue[0];
        G.T += Dt;
        if (G.T >= G.Delay)
        {
            const FPerfGazePoint* P = W.Find(G.Target);
            if (!G.bStarted)
            {
                G.bStarted = true;
                Events.Add({ Clock, FString::Printf(TEXT("GLANCE %s %.2f"), *G.Target, G.Duration) });
                Note(FString::Printf(TEXT("glance %s %.2fs (%s)%s"), *G.Target, G.Duration, *G.Reason, P ? TEXT("") : TEXT(" [target not in scene]")));
                LastReactionTime = Clock;
            }
            if (P || G.Target == TEXT("cuff"))
            {
                GY = P ? P->Yaw : -12.f; GP = P ? P->Pitch : -38.f;
                HeadShare = G.HeadShare;
                GazeTarget = G.Target;
                GazeReason = G.Reason;
            }
            if (G.T >= G.Delay + G.Duration)
            {
                GlanceQueue.RemoveAt(0);
                if (Rng.FRand() < 0.4f && BlinkT < 0.f) NextBlink = FMath::Min(NextBlink, 0.05f);   // a blink often closes a glance
            }
        }
    }
    // field of view: a target behind him cannot be seen, so he does not track it (in a conversation the controller
    // turns his whole body to the detective); up to the side, the look over the shoulder is capped
    if (FMath::Abs(GY) > 115.f)
    {
        GY = 0.f; GP = -4.f;
        GazeTarget = TEXT("forward");
        GazeReason = TEXT("target out of sight");
    }
    else GY = FMath::Clamp(GY, -100.f, 100.f);
    // microsaccades while fixating
    MicroT -= Dt;
    if (MicroT <= 0.f)
    {
        const float A = 0.35f * FMath::Lerp(0.f, 1.f, Profile.Humanity) * (1.f + Felt[Anxiety]);
        SaccadeYaw = float(Rng.FRandRange(-A, A)); SaccadePitch = float(Rng.FRandRange(-A, A)) * 0.7f;
        MicroT = float(Rng.FRandRange(0.25f, 0.7f));
    }
    GY += SaccadeYaw; GP += SaccadePitch;
    // a big gaze shift often brings a blink
    if (FMath::Abs(GY - PrevGoalYaw) + FMath::Abs(GP - PrevGoalPitch) > 18.f && BlinkT < 0.f && Rng.FRand() < 0.35f) NextBlink = 0.f;
    PrevGoalYaw = GY; PrevGoalPitch = GP;
    GazeYaw = GY; GazePitch = GP;

    // ---- eyes lead, head follows
    const float HeadGoalYawRaw = FMath::Sign(GY) * FMath::Max(0.f, FMath::Abs(GY) - 6.f) * HeadShare;
    const float HeadGoalPitchRaw = FMath::Sign(GP) * FMath::Max(0.f, FMath::Abs(GP) - 5.f) * HeadShare * 0.8f;
    // the eyes can only rotate so far in the head, so the head covers the rest; but the neck has its own limits,
    // and they win (the anatomical clamp comes last)
    const float EyeYawMax = 30.f, EyeUp = 22.f, EyeDown = 28.f;
    float HY = FMath::Clamp(HeadGoalYawRaw, GY - EyeYawMax, GY + EyeYawMax), HP = FMath::Clamp(HeadGoalPitchRaw, GP - EyeUp, GP + EyeDown);
    HY = FMath::Clamp(HY, -70.f, 70.f);
    HP = FMath::Clamp(HP, -35.f, 30.f);
    const float S = FMath::Max(0.2f, TransitionSpeed);
    const float HeadTau = (0.24f + 0.15f * (1.f - Felt[Anxiety]) - 0.08f * Felt[Surprise]) / S;
    HeadYawS = Approach(HeadYawS, HY, Dt, HeadTau);
    HeadPitchS = Approach(HeadPitchS, HP, Dt, HeadTau);
    TorsoYawS = Approach(TorsoYawS, FMath::Sign(HeadYawS) * FMath::Max(0.f, FMath::Abs(HeadYawS) - 35.f) * 0.6f, Dt, 0.6f / S);
    const float EY = FMath::Clamp(GY - HeadYawS, -EyeYawMax, EyeYawMax), EP = FMath::Clamp(GP - HeadPitchS, -EyeDown, EyeUp);
    EyeYaw = Approach(EyeYaw, EY, Dt, 0.022f);
    EyePitch = Approach(EyePitch, EP, Dt, 0.022f);
}

void FPerfModel::TickBody(float Dt, const FPerfWorld& W)
{
    const float S = FMath::Max(0.2f, TransitionSpeed);
    const float Arousal = FMath::Max3(Felt[Fear], Felt[Anxiety], FMath::Max(Felt[Anger], Felt[Surprise] * 0.7f));
    // breathing: faster and shallower with fear, deeper with anger, sighs with sadness
    BreathRate = (12.f + 8.f * Arousal + 3.f * Pressure) * (W.bSpeaking ? 0.9f : 1.f);
    const float DepthGoal = FMath::Clamp(0.45f + 0.35f * Felt[Anger] + 0.25f * Felt[Sadness] - 0.15f * Felt[Fear], 0.2f, 1.f) * Profile.Humanity;
    BreathDepthS = Approach(BreathDepthS, DepthGoal, Dt, 2.f);
    BreathPhase += Dt * BreathRate / 60.f * 2.f * PI;
    if (BreathPhase > 2.f * PI) BreathPhase -= 2.f * PI;
    // inhale ~40 %, exhale ~60 % of the cycle
    const float U = BreathPhase / (2.f * PI);
    float Breath = U < 0.4f ? -FMath::Cos(U / 0.4f * PI) : FMath::Cos((U - 0.4f) / 0.6f * PI);
    float Depth = BreathDepthS;
    if (SighT >= 0.f)
    {
        SighT += Dt;
        const float K = SighT < 1.2f ? FMath::Sin(SighT / 1.2f * PI) : 0.f;
        Depth += 0.8f * K;
        if (SighT > 1.2f) SighT = -1.f;
    }
    Out.Breath = Breath;
    Out.BreathDepth = Depth;
    Out.Cuff = Out.CrossArms = Out.Clasp = Out.HandChin = 0.f;
    AddCurve(TEXT("neckThroatInhale"), 0.18f * Depth * FMath::Max(0.f, Breath));
    AddCurve(TEXT("neckThroatExhale"), 0.12f * Depth * FMath::Max(0.f, -Breath));
    AddCurve(TEXT("noseNostrilDilateL"), 0.12f * Depth * FMath::Max(0.f, Breath) * (0.4f + Felt[Anger]));
    AddCurve(TEXT("noseNostrilDilateR"), 0.12f * Depth * FMath::Max(0.f, Breath) * (0.4f + Felt[Anger]));

    // posture
    const float Tension = FMath::Clamp(0.55f * Felt[Anxiety] + 0.5f * Felt[Fear] + 0.55f * Felt[Anger] * Control + 0.3f * Pressure, 0.f, 1.f);
    float Lean = 0.25f * Felt[Anger] * (1.f - Control) + 0.15f * Felt[Suspicion] - 0.3f * Felt[Fear] - 0.2f * Felt[Embarrassment];
    float Arm = FMath::Clamp(0.6f * Felt[Anger] * Control + 0.4f * Felt[Anxiety], 0.f, 1.f);
    float ShoulderExtra = 0.f, TiltGoal = 0.f, Fists = 0.f;
    for (const FPerfActive& G : ActiveGestures)
    {
        const float Wt = G.Weight();
        if (G.Id == TEXT("SHOULDERS_TENSE") || G.Id == TEXT("DEFENSIVE_POSTURE")) ShoulderExtra += 0.6f * Wt;
        if (G.Id == TEXT("SHOULDERS_RELAX")) ShoulderExtra -= 0.6f * Wt;
        if (G.Id == TEXT("HALF_STEP_BACK") || G.Id == TEXT("DEFENSIVE_POSTURE")) Lean -= 0.9f * Wt;
        if (G.Id == TEXT("LEAN_IN")) Lean += 0.9f * Wt;
        if (G.Id == TEXT("HEAD_TILT")) TiltGoal += 7.f * Wt;
        if (G.Id == TEXT("CLENCH_FISTS")) { Arm = FMath::Max(Arm, Wt); Fists = FMath::Max(Fists, Wt); }
        if (G.Id == TEXT("STOP_ACTIVITY")) Out.BreathDepth *= 1.f - 0.6f * Wt;
        if (G.Id == TEXT("ADJUST_CUFF")) Out.Cuff = FMath::Max(Out.Cuff, Wt);
        if (G.Id == TEXT("CROSS_ARMS")) Out.CrossArms = FMath::Max(Out.CrossArms, Wt);
        if (G.Id == TEXT("CLASP_HANDS")) Out.Clasp = FMath::Max(Out.Clasp, Wt);
        if (G.Id == TEXT("HAND_TO_CHIN")) Out.HandChin = FMath::Max(Out.HandChin, Wt);
    }
    ShoulderS = Approach(ShoulderS, FMath::Clamp(Tension + ShoulderExtra, 0.f, 1.f), Dt, 0.6f / S);
    LeanS = Approach(LeanS, FMath::Clamp(Lean, -1.f, 1.f), Dt, 0.7f / S);
    ArmS = Approach(ArmS, Arm, Dt, 0.4f / S);
    Out.ShoulderTension = ShoulderS;
    Out.Lean = LeanS;
    Out.ArmTension = ArmS;
    // resting arm pose: a character settles into one for a while (the butler's hands clasped in front, or behind the back),
    // then changes. Any arm gesture takes the arms; fear and strong anger drop the composed poses.
    // clenched fists are made with the arms down: they release a resting pose too (a fist inside a clasp would go
    // through the other hand)
    const float ArmGesture = FMath::Max3(Out.Cuff, Out.CrossArms, FMath::Max3(Out.Clasp, Out.HandChin, Fists));
    RestTimer -= Dt;
    if (bAutonomous && RestTimer <= 0.f)
    {
        const float Ws = Profile.RestSides + 0.6f * Felt[Fear], Wf = Profile.RestFront, Wb = Profile.RestBehind * (1.f - Felt[Fear]);
        const float Roll_ = float(Rng.FRand()) * FMath::Max(0.01f, Ws + Wf + Wb);
        const int32 Next = Roll_ < Ws ? 0 : Roll_ < Ws + Wf ? 1 : 2;
        if (Next != RestMode) Note(FString::Printf(TEXT("rest pose %s"), Next == 0 ? TEXT("arms at the sides") : Next == 1 ? TEXT("hands clasped in front") : TEXT("hands behind the back")));
        RestMode = Next;
        RestTimer = float(Rng.FRandRange(14.f, 34.f)) * (1.f - 0.4f * Felt[Anxiety]);
    }
    const float Free = 1.f - FMath::Clamp(ArmGesture * 1.5f, 0.f, 1.f);
    // one resting pose leaves before the other comes: the hands go round by the sides, never straight through the hips
    RestFrontS = Approach(RestFrontS, RestMode == 1 && RestBehindS < 0.2f ? Free : 0.f, Dt, 0.55f / S);
    RestBehindS = Approach(RestBehindS, RestMode == 2 && RestFrontS < 0.2f ? Free : 0.f, Dt, (Free < 1.f ? 0.3f : 0.65f) / S);
    Out.RestFront = RestFrontS;
    Out.RestBehind = RestBehindS;
    // hands behind the back come out to the sides first: an arm gesture waits until they are mostly free, otherwise
    // the hands would travel through the hips
    const float Behind = FMath::Clamp(1.f - 2.f * RestBehindS, 0.f, 1.f);
    Out.Cuff *= Behind; Out.CrossArms *= Behind; Out.Clasp *= Behind; Out.HandChin *= Behind;
    // fingers: relaxed hands are half closed; tension and clenching close them; clasped hands hold each other loosely
    // (never a fist inside the other hand)
    const float CurlFree = FMath::Clamp(0.24f + 0.8f * ArmS + 0.25f * (RestFrontS + RestBehindS), 0.f, 1.f);
    const float Holding = FMath::Max(RestFrontS, Out.Clasp);
    CurlS = Approach(CurlS, FMath::Lerp(CurlFree, FMath::Min(CurlFree, 0.5f), Holding), Dt, 0.25f / S);
    Out.FingerCurl = CurlS;
    // carriage: a composed servant stands tall; sadness and shame let the chest sink
    Out.Upright = FMath::Clamp(0.4f + 0.6f * Control - 1.2f * Felt[Sadness] - 0.8f * Felt[Embarrassment], -1.f, 1.f) * Profile.Humanity;
    // weight shifts: more frequent under anxiety
    WeightTimer -= Dt;
    if (bAutonomous && WeightTimer <= 0.f)
    {
        WeightGoal = WeightGoal > 0.f ? -float(Rng.FRandRange(0.4f, 1.f)) : float(Rng.FRandRange(0.4f, 1.f));
        WeightTimer = float(Rng.FRandRange(6.f, 16.f)) * (1.f - 0.5f * Felt[Anxiety]) * FMath::Lerp(3.f, 1.f, Profile.Humanity);
    }
    WeightS = Approach(WeightS, WeightGoal * Profile.Humanity, Dt, 1.3f);
    Out.WeightShift = WeightS;

    // head: gaze + emotional carriage + gestures + small involuntary motion
    NoiseT += Dt;
    const float N = Profile.Humanity * (0.5f + 0.6f * Felt[Anxiety]);
    const float NoiseYaw = N * (0.55f * FMath::Sin(NoiseT * 0.31f) + 0.35f * FMath::Sin(NoiseT * 0.73f + 1.3f));
    const float NoisePitch = N * (0.45f * FMath::Sin(NoiseT * 0.41f + 0.4f) + 0.25f * FMath::Sin(NoiseT * 1.07f));
    const float NoiseRoll = N * 0.35f * FMath::Sin(NoiseT * 0.23f + 2.1f);
    float EmoPitch = 0.f, EmoRoll = 0.f, EmoYaw = 0.f;
    for (int32 i = 0; i < Num; ++i)
        if (const FPerfExpressionDef* D = Lib->Expressions.Find(Lib->EmotionExpression[i]))
        { EmoPitch += D->HeadPitch * Visible[i]; EmoRoll += D->HeadRoll * Visible[i]; EmoYaw += D->HeadYaw * Visible[i]; }
    for (const FPerfActive& A : ActiveExpressions)
        if (const FPerfExpressionDef* D = Lib->Expressions.Find(A.Id))
        { const float Wt = A.Weight(); EmoPitch += D->HeadPitch * Wt; EmoRoll += D->HeadRoll * Wt; EmoYaw += D->HeadYaw * Wt; }
    TiltS = Approach(TiltS, TiltGoal, Dt, 0.4f / S);
    float GestPitch = 0.f, GestYaw = 0.f;
    if (NodT >= 0.f)
    {
        NodT += Dt;
        const float Period = bShake ? 0.42f : 0.5f;
        const float T = NodT / Period;
        if (T >= NodCount) NodT = -1.f;
        else
        {
            const float Env = FMath::Sin(FMath::Min(1.f, NodT / (Period * NodCount)) * PI);
            const float Osc = FMath::Sin(T * 2.f * PI) * Env * NodAmp;
            if (bShake) GestYaw = 6.f * Osc; else GestPitch = -5.f * FMath::Max(0.f, Osc) + 1.5f * FMath::Min(0.f, Osc);
        }
    }
    // backchannel nods while listening, if the character is at ease
    GestureTimer -= Dt;
    if (bAutonomous && GestureTimer <= 0.f)
    {
        GestureTimer = float(Rng.FRandRange(7.f, 18.f)) / FMath::Max(0.15f, Profile.GestureFrequency * 2.f);
        if (W.bTalking && !W.bSpeaking && Felt[Anger] + Felt[Fear] < 0.5f && Rng.FRand() < 0.4f + 0.4f * Felt[Happiness])
            PlayGesture(TEXT("NOD"), float(Rng.FRandRange(0.35f, 0.7f)), -1.f, TEXT("listening"));
        else if (Profile.PersonalGestures.Num() && Rng.FRand() < 0.35f + 0.4f * FMath::Max(Felt[Anxiety], Pressure))
        {
            const FString& G = Profile.PersonalGestures[Rng.RandRange(0, Profile.PersonalGestures.Num() - 1)];
            if (Lib->Gestures.Contains(G)) PlayGesture(G, 0.8f, -1.f, TEXT("habit"));
            else if (Lib->Micros.Contains(G)) PlayMicro(G, float(Rng.FRandRange(0.25f, 0.5f)), -1.f, 0, TEXT("habit"));
        }
        else if (Rng.FRand() < 0.3f) PlayGesture(TEXT("WEIGHT_SHIFT"), 1.f, -1.f, TEXT("idle"));
    }
    Out.HeadYaw = HeadYawS - TorsoYawS + NoiseYaw + EmoYaw + GestYaw;   // the torso already turned part of the way
    Out.HeadPitch = HeadPitchS + NoisePitch + EmoPitch + GestPitch - 2.f * Felt[Sadness];
    Out.HeadRoll = NoiseRoll + EmoRoll + TiltS;
    Out.TorsoYaw = TorsoYawS;
}

void FPerfModel::AddCurve(const TCHAR* Short, float W)
{
    if (W <= 0.f) return;
    float& V = Acc.FindOrAdd(Full(Short));
    V = V + W - V * W;
}

void FPerfModel::Add(const FPerfCurveSet& S, float W, int32 Side, float Asym)
{
    if (W <= 0.001f) return;
    for (const TPair<FName, float>& C : S.Curves)
    {
        const int32 Sd = SideOf(C.Key);
        if (Side != 0 && Sd != 0 && Sd != Side) continue;
        float K = C.Value * W;
        if (Asym != 0.f && Sd != 0) K *= FMath::Clamp(1.f + Asym * Sd, 0.f, 2.f);
        K = FMath::Clamp(K, 0.f, 1.f);
        float& V = Acc.FindOrAdd(C.Key);
        V = V + K - V * K;   // soft union: combining never exceeds 1 and never doubles a pose
    }
}

void FPerfModel::Tick(float Dt, const FPerfWorld& W)
{
    Dt = FMath::Clamp(Dt, 0.f, 0.1f);
    Clock += Dt;
    Acc.Reset();
    TickPending(Dt);
    TickEmotions(Dt);
    TickLeaks(Dt);
    for (FPerfActive& A : ActiveExpressions) A.T += Dt;
    for (FPerfActive& A : ActiveMicros) A.T += Dt;
    for (FPerfActive& A : ActiveGestures) A.T += Dt;
    ActiveExpressions.RemoveAll([](const FPerfActive& A) { return A.Done(); });
    ActiveMicros.RemoveAll([](const FPerfActive& A) { return A.Done(); });
    ActiveGestures.RemoveAll([](const FPerfActive& A) { return A.Done(); });

    // 1. the visible emotion (emotion channels mapped to their expressions)
    float Relax = 0.f;
    for (const FPerfActive& M : ActiveMicros) if (const FPerfMicroDef* D = Lib->Micros.Find(M.Id)) if (D->Special == TEXT("relax")) Relax = FMath::Max(Relax, M.Weight());
    for (int32 i = 0; i < Num; ++i)
        if (const FPerfExpressionDef* D = Lib->Expressions.Find(Lib->EmotionExpression[i]))
        {
            // perceptual response: small visible amounts still read on the face (ease-out), full intensity unchanged
            const float Vw = 1.f - FMath::Square(1.f - FMath::Clamp(Visible[i], 0.f, 1.f));
            Add(D->Shape, Vw * 0.9f * (1.f - 0.6f * Relax), 0, D->Asymmetry);
        }
    // 2. explicit expressions (lab, presets, Director)
    for (const FPerfActive& A : ActiveExpressions)
        if (const FPerfExpressionDef* D = Lib->Expressions.Find(A.Id)) Add(D->Shape, A.Weight() * (1.f - 0.5f * Relax), 0, D->Asymmetry);
    // 3. micro-expressions on top
    for (const FPerfActive& M : ActiveMicros)
        if (const FPerfMicroDef* D = Lib->Micros.Find(M.Id)) if (D->Special != TEXT("relax")) Add(D->Shape, M.Weight(), M.Side);
    // 4. autonomic layers
    TickBlinks(Dt, W);
    TickGaze(Dt, W);
    TickBody(Dt, W);
    // eyes: conjugate gaze from eye-in-head angles (character's right = positive yaw)
    const float LR = EyeYaw / 30.f, UD = EyePitch;
    AddCurve(TEXT("eyeLookRightL"), FMath::Clamp(LR, 0.f, 1.f));
    AddCurve(TEXT("eyeLookRightR"), FMath::Clamp(LR, 0.f, 1.f));
    AddCurve(TEXT("eyeLookLeftL"), FMath::Clamp(-LR, 0.f, 1.f));
    AddCurve(TEXT("eyeLookLeftR"), FMath::Clamp(-LR, 0.f, 1.f));
    AddCurve(TEXT("eyeLookUpL"), FMath::Clamp(UD / 22.f, 0.f, 1.f));
    AddCurve(TEXT("eyeLookUpR"), FMath::Clamp(UD / 22.f, 0.f, 1.f));
    AddCurve(TEXT("eyeLookDownL"), FMath::Clamp(-UD / 28.f, 0.f, 1.f));
    AddCurve(TEXT("eyeLookDownR"), FMath::Clamp(-UD / 28.f, 0.f, 1.f));
    // looking down lowers the upper lids a little (as real lids follow the eye)
    AddCurve(TEXT("eyeUpperLidUpL"), FMath::Clamp(UD / 60.f, 0.f, 0.3f));
    AddCurve(TEXT("eyeUpperLidUpR"), FMath::Clamp(UD / 60.f, 0.f, 0.3f));

    Out.Curves.Reset(Acc.Num());
    for (const TPair<FName, float>& KV : Acc) Out.Curves.Emplace(KV.Key, FMath::Clamp(KV.Value, 0.f, 1.f));
    if (Events.Num() > 400) Events.RemoveAt(0, Events.Num() - 400);
}

float FPerfModel::CurveValue(const FName& Name) const
{
    for (const TPair<FName, float>& C : Out.Curves) if (C.Key == Name) return C.Value;
    return 0.f;
}

TSharedPtr<FJsonObject> FPerfModel::ExportSequence(const FString& Character, double FromTime) const
{
    TSharedPtr<FJsonObject> O = MakeShared<FJsonObject>();
    O->SetStringField(TEXT("character"), Character);
    int32 Best = 0;
    for (int32 i = 0; i < Num; ++i) if (Felt[i] > Felt[Best]) Best = i;
    O->SetStringField(TEXT("emotion"), EmoNames[Best]);
    O->SetNumberField(TEXT("internal_intensity"), FMath::RoundToFloat(Felt[Best] * 100.f) / 100.f);
    O->SetNumberField(TEXT("visible_intensity"), FMath::RoundToFloat(Visible[Best] * 100.f) / 100.f);
    TArray<TSharedPtr<FJsonValue>> Perf;
    for (const TPair<double, FString>& E : Events)
    {
        if (E.Key < FromTime) continue;
        TArray<FString> T;
        E.Value.ParseIntoArrayWS(T);
        if (T.Num() < 2 || T[0] == TEXT("STIMULUS")) continue;
        TSharedPtr<FJsonObject> A = MakeShared<FJsonObject>();
        if (T[0] == TEXT("GLANCE")) { A->SetStringField(TEXT("action"), TEXT("GLANCE_AT")); A->SetStringField(TEXT("target"), T[1]); }
        else A->SetStringField(TEXT("action"), T[1]);
        A->SetNumberField(TEXT("delay"), FMath::RoundToFloat(float(E.Key - FromTime) * 100.f) / 100.f);
        if (T[0] != TEXT("GLANCE") && T.Num() > 2) A->SetNumberField(TEXT("intensity"), FCString::Atof(*T[2]));
        A->SetNumberField(TEXT("duration"), FCString::Atof(*T.Last()));
        Perf.Add(MakeShared<FJsonValueObject>(A));
    }
    O->SetArrayField(TEXT("performance"), Perf);
    return O;
}
