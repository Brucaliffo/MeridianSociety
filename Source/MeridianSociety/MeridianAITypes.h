#pragma once
#include "CoreMinimal.h"
#include "Dom/JsonObject.h"

// Phase VIII-0 local AI sandbox: plain data shared by the Director, the agents, the NPCs and the HUD.

/** Where a piece of text came from: the four response levels plus the deterministic fallback. */
enum class EAISource : uint8 { None, Pregenerated, Cache, Prefetch, LiveLLM, Fallback };

inline const TCHAR* AISourceName(EAISource S)
{
    switch (S)
    {
    case EAISource::Pregenerated: return TEXT("PREGENERATED");
    case EAISource::Cache: return TEXT("CACHE");
    case EAISource::Prefetch: return TEXT("PREFETCH");
    case EAISource::LiveLLM: return TEXT("LIVE_LLM");
    case EAISource::Fallback: return TEXT("FALLBACK");
    default: return TEXT("-");
    }
}

inline EAISource AISourceFromName(const FString& N)
{
    if (N == TEXT("PREGENERATED")) return EAISource::Pregenerated;
    if (N == TEXT("CACHE")) return EAISource::Cache;
    if (N == TEXT("PREFETCH")) return EAISource::Prefetch;
    if (N == TEXT("LIVE_LLM")) return EAISource::LiveLLM;
    if (N == TEXT("FALLBACK")) return EAISource::Fallback;
    return EAISource::None;
}

struct FAIFact
{
    FString Id, Text;
    TArray<FString> LeakTerms, Topics;
    TArray<FString> Convey;
    TArray<FString> Contradicts;   // words that would change the canonical truth in an answer conveying it          // words showing the fact was actually said
    FString Admission;               // authored confession, used when a forced confession is not said by the model
};

struct FAIReveal
{
    FString Fact, Event;
    TArray<FString> Topics;
    int32 TrustMin = 1000, SuspicionMin = 1000;
};

/** Evidence the detective can confront a character with: raises its suspicion and records an event reveal rules use. */
struct FAIPressure
{
    TArray<FString> Terms;
    FString RequiresConveyed, RequiresItem, Event;
    int32 Suspicion = 1;
};

struct FAIWaypoint
{
    FVector2D Pos = FVector2D::ZeroVector;
    float Yaw = 0.f, Dwell = 5.f;
    FString Activity, Action;
};

struct FAICharacterDef
{
    FString Id, Name, Short, Role, Bio, Personality, Style, Relationship, Emotion;
    TArray<FString> Goals, Knows, Secrets, Beliefs;
    TArray<FAIReveal> Reveal;
    TArray<FAIPressure> Pressure;
    TMap<FString, FString> Situations, Lines;
    // Phase VIII-0B personal sheet, used in ordinary conversation.
    FString Temperament, Education, SocialBackground, Humour;
    TArray<FString> Interests, Dislikes, Habits, Memories, Opinions, Fears, Ambitions, Concerns, CaseConcerns, CaseGoals;
    TArray<TPair<FString, FString>> Relations;
    TArray<FString> AnnoyanceStages, RapportStages;
    FString StaysWhileSecret;       // will not leave the detective alone while this secret is still kept
    TArray<FAIWaypoint> Routine;
    FVector2D Spawn = FVector2D::ZeroVector;
    float SpawnYaw = 0.f, Height = 180.f, Speed = 120.f;
};

/** Something a character has stated to the detective: kept so that later answers stay consistent with it. */
struct FAIClaim
{
    FString Text, Question;
    bool bLie = false;               // said while protecting a secret: a version it has to keep up
    bool bCase = false;              // a statement about the case (sent only when the case is the topic)
    int32 Seq = 0;
};

/** Runtime state of a character agent. Known holds fact ids only: what the agent may be told. */
struct FAICharacterState
{
    TSet<FString> Known;
    TSet<FString> Conveyed;          // secrets this character has actually told the detective
    int32 Annoyance = 0;             // 0..5, see the character's annoyance_stages
    TArray<struct FAIClaim> Claims;  // structured memory of what it has stated to the detective
    TArray<FString> Asked;           // normalised questions the detective has asked it
    TMap<FString, int32> IntentCounts;
    double LastHostile = 0.0, RefuseUntil = 0.0;
    TArray<FString> Memory;          // "D: question" / "R: answer" lines of its own conversations
    FString Emotion, Goal, Mode, Relationship;
    int32 Suspicion = 0, Trust = 0;
};

struct FAIFactRule
{
    FString Verb;
    TArray<FString> When, Add;
};

struct FAIBind
{
    FString Mesh;
    FVector Near = FVector::ZeroVector;
    bool bNear = false, bAll = false;
};

struct FAIObjectDef
{
    FString Id, Name, Prompt, Character;
    TArray<FString> Verbs, Depends, Initial;
    TArray<FAIBind> Bind;
    TArray<FAIFactRule> Facts;
    TMap<FString, FString> Pregenerated;
    bool bInventory = false;
};

struct FAIActionRule
{
    FString Verb, Object, Item, Label, Event, Text, Then, Give, Take, Public;
    TArray<FString> If, Set, Clear;
    float Noise = 0.f;
    bool bSuspicious = false;
};

struct FAIPropDef
{
    FString Id, Shape, MaterialFrom, Follow;
    FVector Size = FVector(10), At = FVector::ZeroVector, OpenOffset = FVector::ZeroVector, HotspotExtent = FVector::ZeroVector;
    TArray<FString> VisibleWhen;
    FLinearColor Color = FLinearColor::White;
    bool bNoInteraction = false, bColor = false;
};

struct FAIVerbOption
{
    FString Verb, Label;
    bool bEnabled = false;
};

/** One entry of the chronological log. Public is how the event appears to someone who perceived it. */
struct FAIEvent
{
    int64 Seq = 0;
    double GameTime = 0.0;
    FString Wall, Type, Actor, Verb, Object, Item, Text, Public, Source, Sig, Extra;
    TArray<FString> Witnesses, Facts;
    bool bDeception = false, bSuspicious = false;
    FVector Where = FVector::ZeroVector;
};

struct FAICacheEntry
{
    FString Text, Context, Source, Model, Created;
    bool bUsed = false;
};

/** A subtitle line: narration (scene descriptions, action results) or speech. */
struct FAILine
{
    FString Speaker, Text;
    EAISource Source = EAISource::None;
    double Start = 0.0, Until = 0.0;
    int32 Request = 0;
    bool bNarration = false, bPending = false;
};

/** One measured response, whatever level produced it. Times in ms; -1 when not applicable. */
struct FAIMetric
{
    int32 Id = 0;
    FString Kind, Agent, Source, Model, Sig, Validation, Note, Text;
    FString Intent, Raw, Claims, Profile, Mood;   // Phase VIII-0B: classified intent, raw model output, extracted statements
    double Wall = 0.0, QueueMs = -1, TtftMs = -1, FirstSentenceMs = -1, TotalMs = -1, PromptMs = -1, TokPerSec = -1;
    int32 PromptTokens = 0, CachedTokens = 0, Tokens = 0;
    bool bCancelled = false;
    float Fps = 0.f;
};

enum class ENpcAction : uint8 { Done, Refused, LetterPresent, LetterMissing, DrawerWasOpen };

// ---------------------------------------------------------------- small JSON helpers
namespace MeridianJson
{
    MERIDIANSOCIETY_API TSharedPtr<FJsonObject> Load(const FString& Path);
    MERIDIANSOCIETY_API TSharedPtr<FJsonObject> Parse(const FString& Text);
    MERIDIANSOCIETY_API FString Write(const TSharedRef<FJsonObject>& Obj, bool bPretty);
    MERIDIANSOCIETY_API bool Save(const TSharedRef<FJsonObject>& Obj, const FString& Path);
    MERIDIANSOCIETY_API FString Str(const TSharedPtr<FJsonObject>& O, const TCHAR* Key, const FString& Default = FString());
    MERIDIANSOCIETY_API double Num(const TSharedPtr<FJsonObject>& O, const TCHAR* Key, double Default = 0.0);
    MERIDIANSOCIETY_API bool Bool(const TSharedPtr<FJsonObject>& O, const TCHAR* Key, bool Default = false);
    MERIDIANSOCIETY_API TArray<FString> Strings(const TSharedPtr<FJsonObject>& O, const TCHAR* Key);
    MERIDIANSOCIETY_API FVector Vec(const TSharedPtr<FJsonObject>& O, const TCHAR* Key, const FVector& Default = FVector::ZeroVector);
    MERIDIANSOCIETY_API TArray<TSharedPtr<FJsonObject>> Objects(const TSharedPtr<FJsonObject>& O, const TCHAR* Key);
    MERIDIANSOCIETY_API TArray<TSharedPtr<FJsonValue>> StringValues(const TArray<FString>& In);
}
