// Phase VIII-0D: the Director side of the nonverbal performance (gaze targets from the real scene, stimuli from the
// detective's lines, mood from the character state). No model call: everything here is decided by rules and by the
// performance model, during the time the local LLM takes to write the answer.
#include "MeridianAIDirector.h"
#include "MeridianNPC.h"
#include "MeridianPerformer.h"
#include "Engine/StaticMeshActor.h"
#include "GameFramework/PlayerController.h"
#include "Camera/PlayerCameraManager.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

DEFINE_LOG_CATEGORY_STATIC(LogMeridianPerfDir, Log, All);

UMeridianPerformer* AMeridianAIDirector::PerformerOf(const FString& Id) const
{
    if (const TWeakObjectPtr<AMeridianNPC>* N = NpcActors.Find(Id)) if (N->IsValid()) return (*N)->Performer;
    return nullptr;
}

FVector AMeridianAIDirector::GazePoint(const FString& Id) const
{
    if (Id == TEXT("letter"))
    {
        if (Inventory.Contains(TEXT("letter")))
            if (const APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0))
                if (PC->PlayerCameraManager)
                {
                    const FRotator R = PC->PlayerCameraManager->GetCameraRotation();
                    return PC->PlayerCameraManager->GetCameraLocation() + R.Vector() * 40.f - FVector(0, 0, 24.f);
                }
        if (const TWeakObjectPtr<AStaticMeshActor>* P = PropActors.Find(TEXT("letter"))) if (P->IsValid()) return (*P)->GetActorLocation();
        return Anchor(TEXT("drawer"));
    }
    if (const FVector* Fixed = PerfFixedPoints.Find(Id)) return *Fixed;
    return Anchor(Id);
}

void AMeridianAIDirector::TickPerformers(float DeltaSeconds)
{
    PerfPointClock -= DeltaSeconds;
    const bool bRefresh = PerfPointClock <= 0.f;
    if (bRefresh) PerfPointClock = 0.25f;
    const APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
    FVector Cam = FVector::ZeroVector, Held = FVector::ZeroVector;
    bool bCam = false;
    if (PC && PC->PlayerCameraManager)
    {
        Cam = PC->PlayerCameraManager->GetCameraLocation();
        Held = Cam + PC->PlayerCameraManager->GetCameraRotation().Vector() * 40.f - FVector(0, 0, 24.f);
        bCam = true;
    }
    const double T = Now();
    for (const auto& KV : NpcActors)
    {
        AMeridianNPC* N = KV.Value.Get();
        UMeridianPerformer* P = N ? N->Performer.Get() : nullptr;
        if (!P) continue;
        const FString& Id = KV.Key;
        if (bCam && !PerfCameraOverride.Contains(Id))
        {
            P->Points.Add(TEXT("detective"), Cam);
            P->Points.Add(TEXT("held"), Held);
            P->DetectiveDistance = FVector::Dist2D(Cam, P->EyeLocation());
        }
        else if (const FVector* O = PerfCameraOverride.Find(Id))
        {
            P->Points.Add(TEXT("detective"), *O);
            P->DetectiveDistance = FVector::Dist2D(*O, P->EyeLocation());
        }
        for (const auto& Other : NpcActors)
            if (Other.Key != Id && Other.Value.IsValid()) P->Points.Add(Other.Key, Other.Value->EyeLocation());
        if (bRefresh)
        {
            for (const FString& O : ObjectOrder) if (!NpcActors.Contains(O)) P->Points.Add(O, GazePoint(O));
            for (const auto& F : PerfFixedPoints) P->Points.Add(F.Key, F.Value);
        }
        P->bTalking = Talking == Id;
        P->bSpeaking = false;
        if (const FAICharacterDef* D = CharacterDefs.Find(Id))
            for (const FAILine& L : Lines) if (!L.bPending && L.Speaker == D->Short && L.Start <= T && L.Until > T) P->bSpeaking = true;
        // mood the felt emotion returns to, from the character's state
        if (const FAICharacterState* S = Characters.Find(Id))
        {
            FPerfEmotions M;
            M[MeridianPerf::Anger] = FMath::Clamp(0.13f * S->Annoyance, 0.f, 0.75f);
            M[MeridianPerf::Contempt] = FMath::Clamp(0.06f * (S->Annoyance - 1), 0.f, 0.35f);
            M[MeridianPerf::Suspicion] = FMath::Clamp(0.1f * S->Suspicion, 0.f, 0.6f);
            M[MeridianPerf::Happiness] = FMath::Clamp(0.06f * S->Trust, 0.f, 0.35f);
            if (const FAICharacterDef* D = CharacterDefs.Find(Id))
            {
                int32 Exposed = 0;
                for (const FString& F : D->Secrets) if (S->Known.Contains(F) && S->Conveyed.Contains(F)) ++Exposed;
                M[MeridianPerf::Anxiety] = FMath::Clamp(0.12f * Exposed, 0.f, 0.6f);
            }
            P->Model.Mood = M;
        }
        // optional detective observations: only what can be seen, never an interpretation
        {
            int32& Seen = PerfEventsSeen.FindOrAdd(Id);
            const TArray<TPair<double, FString>>& Ev = P->Model.Events;
            if (Seen > Ev.Num()) Seen = 0;
            for (; Seen < Ev.Num(); ++Seen)
            {
                if (!bPerfObservations || Talking != Id || T < PerfObservationNext) continue;
                const FString& E = Ev[Seen].Value;
                const FString* Line = nullptr;
                for (const TPair<FString, FString>& O : UMeridianPerformer::Library().Observations)
                    if (E.Contains(O.Key)) { Line = &O.Value; break; }
                if (!Line || FMath::FRand() > 0.6f) continue;
                const FAICharacterDef* D = CharacterDefs.Find(Id);
                PerfObservation = Line->Replace(TEXT("{name}"), D ? *D->Short : *Id);
                PerfObservationUntil = T + 4.0;
                PerfObservationNext = T + 9.0;
            }
        }
        // another character coming close during a conversation is a stimulus of its own
        for (const auto& Other : NpcActors)
        {
            if (Other.Key == Id || !Other.Value.IsValid()) continue;
            const bool bNear = FVector::Dist2D(Other.Value->GetActorLocation(), N->GetActorLocation()) < 320.f;
            bool& bWas = PerfPresence.FindOrAdd(Id + TEXT(">") + Other.Key);
            if (bNear && !bWas && Talking == Id)
            {
                const FPerfLibrary& Lib = UMeridianPerformer::Library();
                FPerfModel::FStimulus S;
                if (const FPerfStimulusDef* Def = Lib.Stimuli.Find(TEXT("PRESENCE")))
                { S.Kind = Def->Kind; S.Pressure = Def->Pressure; S.Personal = Def->Personal; S.Push = Def->Push; }
                S.Reason = FString::Printf(TEXT("%s comes near"), *Other.Key);
                P->Model.React(S);
                P->Model.Glance(Other.Key, float(P->Model.Rng.FRandRange(0.15f, 0.4f)), float(P->Model.Rng.FRandRange(0.6f, 1.2f)), 0.7f, S.Reason);
            }
            bWas = bNear;
        }
    }
}

void AMeridianAIDirector::PerformLine(const FString& CharId, const FAIIntent& I, const FString& Question)
{
    UMeridianPerformer* P = PerformerOf(CharId);
    if (!P) return;
    const FPerfLibrary& Lib = UMeridianPerformer::Library();
    FPerfModel::FStimulus S;
    S.Kind = TEXT("question");
    // all the intents of the line add up (an insult inside an accusation is both)
    TArray<FString> Keys = I.All;
    if (Keys.IsEmpty()) Keys.Add(I.Primary);
    if (I.SecretTopics.Num()) Keys.Add(TEXT("SECRET"));
    bool bFirst = true;
    for (const FString& K : Keys)
    {
        const FPerfStimulusDef* D = Lib.Stimuli.Find(K);
        if (!D) continue;
        if (bFirst) { S.Kind = D->Kind; bFirst = false; }
        S.Pressure = FMath::Max(S.Pressure, D->Pressure);
        S.Personal = FMath::Max(S.Personal, D->Personal);
        for (int32 e = 0; e < MeridianPerf::Num; ++e) S.Push[e] = FMath::Clamp(S.Push[e] + D->Push[e], 0.f, 1.f);
    }
    if (I.Repeats > 0) { S.Pressure = FMath::Min(1.f, S.Pressure + 0.1f * I.Repeats); S.Push[MeridianPerf::Anger] += 0.05f * I.Repeats; }
    // a hidden location the character knows and the line touches: the real position, never a keyword
    for (const FPerfGlanceRule& G : Lib.Glances)
    {
        if (G.Character != CharId) continue;
        bool bTouched = false;
        for (const FString& F : G.Facts) if (I.SecretTopics.Contains(F)) bTouched = true;
        if (!bTouched) continue;
        S.GlanceTarget = G.Target;
        S.GlanceBase = G.Base;
    }
    S.Reason = FString::Printf(TEXT("%s%s"), *I.Describe(), I.SecretTopics.Num() ? *(TEXT(" touches ") + FString::Join(I.SecretTopics, TEXT(","))) : TEXT(""));
    const double From = P->Model.Clock;
    P->Model.React(S);
    LastPerformanceStart.Add(CharId, From);
    {
        TMap<FString, float> F;
        F.Add(TEXT("stimulus:") + S.Kind, 1.f);
        if (I.SecretTopics.Num()) F.Add(TEXT("secret_touched"), 1.f);
        if (const FAICharacterState* St = Characters.Find(CharId)) F.Add(TEXT("annoyance"), float(St->Annoyance));
        for (int32 e = 0; e < MeridianPerf::Num; ++e) F.Add(FString(TEXT("felt:")) + MeridianPerf::EmoNames[e], P->Model.Felt[e]);
        const TCHAR* Cat = S.Kind == TEXT("accusation") ? TEXT("SURPRISE") : S.Kind == TEXT("insult") ? TEXT("DISAPPROVAL")
            : I.SecretTopics.Num() ? TEXT("HESITATION") : TEXT("THINKING");
        VoiceCue(CharId, Cat, F);
    }
    UE_LOG(LogMeridianPerfDir, Log, TEXT("%s reacts: %s (glance target '%s')"), *CharId, *S.Reason, *S.GlanceTarget);
}

void AMeridianAIDirector::PerformGreeting(const FString& CharId)
{
    UMeridianPerformer* P = PerformerOf(CharId);
    if (!P) return;
    FPerfModel::FStimulus S;
    if (const FPerfStimulusDef* D = UMeridianPerformer::Library().Stimuli.Find(TEXT("CONVERSATION_START")))
    { S.Kind = D->Kind; S.Pressure = D->Pressure; S.Personal = D->Personal; S.Push = D->Push; }
    else S.Kind = TEXT("greeting");
    S.Reason = TEXT("the detective addresses him");
    P->Model.React(S);
    TMap<FString, float> F;
    const bool bMet = VoiceMet.Contains(CharId);
    F.Add(bMet ? TEXT("met_before") : TEXT("first_meeting"), 1.f);
    if (const FAICharacterState* St = Characters.Find(CharId)) F.Add(TEXT("annoyance"), float(St->Annoyance));
    VoiceCue(CharId, bMet ? TEXT("RETURN_GREETING") : TEXT("FIRST_GREETING"), F);
    VoiceMet.Add(CharId);
}

FString AMeridianAIDirector::VoiceCue(const FString& CharId, const FString& Category, const TMap<FString, float>& Have)
{
    const double T = Now();
    TArray<const FPerfVoiceCue*> Ok;
    for (const FPerfVoiceCue& C : UMeridianPerformer::Library().VoiceCues)
    {
        if (C.Character != CharId || C.Category != Category) continue;
        if (const double* Used = VoiceCueUsed.Find(C.Id)) if (T - *Used < C.Cooldown) continue;
        bool bPass = true;
        for (const FString& Cond : C.Conditions)
        {
            // "key", "key>=v", "key>v" against the facts the caller passes (missing = 0)
            FString K = Cond, V;
            float Need = 0.5f;
            bool bGe = false;
            if (Cond.Split(TEXT(">="), &K, &V)) { Need = FCString::Atof(*V); bGe = true; }
            else if (Cond.Split(TEXT(">"), &K, &V)) Need = FCString::Atof(*V);
            const float Got = Have.FindRef(K);
            if (bGe ? Got < Need : Got <= Need) { bPass = false; break; }
        }
        if (bPass) Ok.Add(&C);
    }
    if (Ok.IsEmpty()) return FString();
    const FPerfVoiceCue* C = Ok[FMath::RandRange(0, Ok.Num() - 1)];
    if (FMath::FRand() > C->Probability) return FString();   // silence is a valid answer
    VoiceCueUsed.Add(C->Id, T);
    LastVoiceCue = C->Id;
    if (!C->File.IsEmpty())
        if (USoundBase* Snd = LoadObject<USoundBase>(nullptr, *C->File))
            if (AMeridianNPC* N = Npc(CharId)) UGameplayStatics::SpawnSoundAttached(Snd, N->GetRootComponent());
    UE_LOG(LogMeridianPerfDir, Log, TEXT("voice cue %s (%s)%s"), *C->Id, *Category, C->File.IsEmpty() ? TEXT(" - no audio yet, silent") : TEXT(""));
    return C->Id;
}
