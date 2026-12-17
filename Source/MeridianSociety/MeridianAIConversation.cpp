// Phase VIII-0B: conversational naturalness. Rule-based intent classification (no extra model call), progressive
// mood, selective context (the case and its secrets enter the prompt only when the conversation touches them),
// structured memory of what a character has stated, physical requests mapped to real behaviour, sampling profiles.
// The data (lexicons, guidance, context per intent, profiles) lives in Content/MeridianAI/Conversation.json and
// AIConfig.json.
#include "MeridianAIDirector.h"
#include "MeridianNPC.h"
#include "Misc/CommandLine.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonWriter.h"
#include "Serialization/JsonSerializer.h"
#include "Policies/CondensedJsonPrintPolicy.h"

DEFINE_LOG_CATEGORY_STATIC(LogMeridianConv, Log, All);

namespace MeridianConversation
{
    /** A term matched at the start of a word ("ieri" does not match "cavalieri"). Both lowercase. */
    static bool HasTerm(const FString& Lower, const FString& Term)
    {
        if (Term.IsEmpty()) return false;
        int32 From = 0;
        while (true)
        {
            const int32 At = Lower.Find(Term, ESearchCase::CaseSensitive, ESearchDir::FromStart, From);
            if (At == INDEX_NONE) return false;
            if (At == 0 || !FChar::IsAlnum(Lower[At - 1])) return true;
            From = At + 1;
        }
    }

    static int32 CountTerms(const FString& Lower, const TArray<FString>& Terms)
    {
        int32 N = 0;
        for (const FString& T : Terms) if (HasTerm(Lower, T.ToLower())) ++N;
        return N;
    }

    static bool AnyTerm(const FString& Lower, const TArray<FString>& Terms) { return CountTerms(Lower, Terms) > 0; }

    /** Whole-word, case-insensitive (same rule as the output filter). */
    static bool ContainsWord(const FString& Text, const FString& Term)
    {
        if (Term.IsEmpty()) return false;
        int32 From = 0;
        while (true)
        {
            const int32 At = Text.Find(Term, ESearchCase::IgnoreCase, ESearchDir::FromStart, From);
            if (At == INDEX_NONE) return false;
            const bool bStart = At == 0 || !FChar::IsAlpha(Text[At - 1]);
            const int32 End = At + Term.Len();
            const bool bEnd = End >= Text.Len() || !FChar::IsAlpha(Text[End]) || !FChar::IsAlpha(Term[Term.Len() - 1]);
            if (bStart && bEnd) return true;
            From = At + 1;
        }
    }

    static TSharedPtr<FJsonObject> Obj(const TSharedPtr<FJsonObject>& O, const FString& Key)
    {
        const TSharedPtr<FJsonObject>* R = nullptr;
        if (O.IsValid() && !Key.IsEmpty() && O->TryGetObjectField(Key, R) && R) return *R;
        return nullptr;
    }

    static TArray<FString> Arr(const TSharedPtr<FJsonObject>& O, const FString& Key)
    {
        TArray<FString> Out;
        const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
        if (O.IsValid() && O->TryGetArrayField(Key, A) && A) for (const TSharedPtr<FJsonValue>& V : *A) Out.Add(V->AsString());
        return Out;
    }

    static FString StrOf(const TSharedPtr<FJsonObject>& O, const FString& Key)
    {
        FString S;
        if (O.IsValid()) O->TryGetStringField(Key, S);
        return S;
    }

    static double NumOf(const TSharedPtr<FJsonObject>& O, const FString& Key, double Def)
    {
        double V = Def;
        if (O.IsValid() && O->HasField(Key)) V = O->GetNumberField(Key);
        return V;
    }

    static FString List(const TArray<FString>& A) { return FString::Join(A, TEXT("; ")); }
}
namespace MC = MeridianConversation;

void AMeridianAIDirector::LoadConversationData()
{
    const FString Dir = FPaths::ProjectContentDir() / TEXT("MeridianAI");
    // -MeridianConvFile=<name>.json loads an alternative conversation file (A/B tests of data changes, VIII-0C).
    FString ConvFile = TEXT("Conversation.json");
    FParse::Value(FCommandLine::Get(), TEXT("MeridianConvFile="), ConvFile);
    ConvData = MeridianJson::Load(Dir / ConvFile);
    if (!ConvData.IsValid())
    {
        UE_LOG(LogMeridianConv, Error, TEXT("Conversation.json missing or invalid in %s"), *Dir);
        ConvData = MakeShared<FJsonObject>();
    }
    const TSharedPtr<FJsonObject> Gen = MC::Obj(Config, TEXT("generation"));
    BaseSeed = static_cast<int32>(MC::NumOf(Gen, TEXT("seed"), 1905));
    // -1 = a new seed every session, so two play-throughs do not get the same lines at the same point (VIII-0 restarted
    // from 1905 at every launch). Tests pass -MeridianSeed= to stay reproducible.
    if (BaseSeed < 0) BaseSeed = static_cast<int32>(FDateTime::UtcNow().GetTicks() % 1000000007LL);
    FParse::Value(FCommandLine::Get(), TEXT("MeridianSeed="), BaseSeed);
    GenExperiment.Reset();
    FParse::Value(FCommandLine::Get(), TEXT("MeridianGen="), GenExperiment);
    if (!GenExperiment.IsEmpty() && !MC::Obj(MC::Obj(Config, TEXT("experiments")), GenExperiment).IsValid())
        UE_LOG(LogMeridianConv, Error, TEXT("Unknown generation experiment '%s'"), *GenExperiment);
    UE_LOG(LogMeridianConv, Display, TEXT("Conversation data loaded (seed %d, experiment '%s')"), BaseSeed, *GenExperiment);
}

FString AMeridianAIDirector::NormalizeQuestion(const FString& In) { return NormalizeSentence(In); }

FVector AMeridianAIDirector::PlaceOf(const FString& Name) const
{
    const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
    const TSharedPtr<FJsonObject> Places = MC::Obj(ConvData, TEXT("places"));
    if (Places.IsValid() && Places->TryGetArrayField(Name, A) && A && A->Num() >= 2) return FVector((*A)[0]->AsNumber(), (*A)[1]->AsNumber(), 0.0);
    return FVector::ZeroVector;
}

/** A context-composition number from Conversation.json, overridable by the generation experiment. */
static double ConvNum(const TSharedPtr<FJsonObject>& Conv, const TSharedPtr<FJsonObject>& Config, const FString& Experiment, const TCHAR* Key, double Def)
{
    const TSharedPtr<FJsonObject> Ov = MC::Obj(MC::Obj(MC::Obj(Config, TEXT("experiments")), Experiment), TEXT("conversation"));
    if (Ov.IsValid() && Ov->HasField(Key)) return Ov->GetNumberField(Key);
    return MC::NumOf(Conv, Key, Def);
}

// ---------------------------------------------------------------- intent
AMeridianAIDirector::FAIIntent AMeridianAIDirector::ClassifyIntent(const FString& CharId, const FString& Question) const
{
    FAIIntent I;
    const FAICharacterDef* D = CharacterDefs.Find(CharId);
    const FAICharacterState* S = Characters.Find(CharId);
    const FString Q = Question.ToLower();
    if (!D || !S || Q.TrimStartAndEnd().IsEmpty()) { I.Primary = TEXT("SITUATION"); return I; }

    TSet<FString> Hit;
    if (const TSharedPtr<FJsonObject> Terms = MC::Obj(ConvData, TEXT("terms")))
        for (const auto& KV : Terms->Values)
        {
            TArray<FString> L;
            for (const TSharedPtr<FJsonValue>& V : KV.Value->AsArray()) L.Add(V->AsString());
            if (MC::AnyTerm(Q, L)) Hit.Add(FString(KV.Key));
        }
    const bool bCaseWords = Hit.Contains(TEXT("INVESTIGATION"));
    I.bKind = MC::AnyTerm(Q, MC::Arr(ConvData, TEXT("kind_terms")));
    for (const TSharedPtr<FJsonObject>& R : MeridianJson::Objects(ConvData, TEXT("requests")))
        if (MC::AnyTerm(Q, MC::Arr(R, TEXT("terms")))) { I.RequestKind = MC::StrOf(R, TEXT("kind")); Hit.Add(TEXT("REQUEST")); break; }
    if (const TSharedPtr<FJsonObject> Other = MC::Obj(ConvData, TEXT("other_character_terms")))
        for (const auto& KV : Other->Values)
        {
            const FString Key(KV.Key);
            if (Key == CharId) continue;
            TArray<FString> L;
            for (const TSharedPtr<FJsonValue>& V : KV.Value->AsArray()) L.Add(V->AsString());
            if (MC::AnyTerm(Q, L)) I.Other = Key;
        }

    // A secret is touched when the line names two of its topics, or one together with words of the case: a single
    // shared word ("Whitmore", "visto") does not turn small talk into an interrogation.
    for (const FString& FId : D->Secrets)
    {
        const FAIFact* F = Facts.Find(FId);
        if (!F || !S->Known.Contains(FId) || S->Conveyed.Contains(FId)) continue;
        const int32 N = MC::CountTerms(Q, F->Topics);
        if (N >= 2 || (N >= 1 && bCaseWords)) I.SecretTopics.Add(FId);
    }
    if (I.SecretTopics.Num()) Hit.Add(TEXT("INVESTIGATION"));
    for (const FString& FId : S->Known)
        if (const FAIFact* F = Facts.Find(FId))
            if (MC::CountTerms(Q, F->Topics) >= 2) { Hit.Add(TEXT("INVESTIGATION")); break; }

    // Confrontation with evidence the detective really has: a testimony actually told, an item actually held.
    for (const FAIPressure& Pr : D->Pressure)
    {
        if (!MC::AnyTerm(Q, Pr.Terms)) continue;
        if (!Pr.RequiresConveyed.IsEmpty() && PlayerKnows(Pr.RequiresConveyed)) Hit.Add(TEXT("CONTRADICTION"));
        if (!Pr.RequiresItem.IsEmpty() && Inventory.Contains(Pr.RequiresItem)) Hit.Add(TEXT("EVIDENCE_PRESENTATION"));
    }
    if (Hit.Contains(TEXT("CONTRADICTION")) || Hit.Contains(TEXT("EVIDENCE_PRESENTATION"))) Hit.Remove(TEXT("BLUFF"));

    // The same question again.
    const FString N = NormalizeQuestion(Question);
    TArray<FString> W;
    N.ParseIntoArray(W, TEXT(" "));
    const TSet<FString> WS(W);
    for (const FString& A : S->Asked)
    {
        if (A == N) { ++I.Repeats; continue; }
        TArray<FString> AW;
        A.ParseIntoArray(AW, TEXT(" "));
        if (W.Num() < 3 || AW.Num() < 3) continue;
        const TSet<FString> AS(AW);
        const int32 In = WS.Intersect(AS).Num(), Un = WS.Union(AS).Num();
        if (Un > 0 && static_cast<float>(In) / Un >= 0.75f) ++I.Repeats;
    }

    for (const FString& P : MC::Arr(ConvData, TEXT("priority")))
        if (Hit.Contains(P)) { if (I.All.IsEmpty()) I.Primary = P; I.All.Add(P); }
    if (I.All.IsEmpty()) I.Primary = TEXT("SMALL_TALK");
    if (I.Repeats > 0) I.All.Add(TEXT("REPEATED"));
    for (const FString& C : MC::Arr(ConvData, TEXT("case_intents"))) if (Hit.Contains(C)) I.bCase = true;
    return I;
}

void AMeridianAIDirector::ApplyIntent(const FString& CharId, const FAIIntent& I, const FString& Question)
{
    FAICharacterState* S = Characters.Find(CharId);
    if (!S) return;
    const double T = Now();
    // Anger cools down while the detective behaves.
    const double Decay = MC::NumOf(ConvData, TEXT("annoyance_decay_seconds"), 90.0);
    if (S->Annoyance > 0 && Decay > 0.0 && T - S->LastHostile > Decay)
    {
        const int32 NSteps = static_cast<int32>((T - S->LastHostile) / Decay);
        S->Annoyance = FMath::Max(0, S->Annoyance - NSteps);
        S->LastHostile = T;
    }
    int32 DA = 0, DR = 0, DS = 0;
    const TSharedPtr<FJsonObject> Eff = MC::Obj(ConvData, TEXT("effects"));
    auto Add = [&](const FString& K)
    {
        if (const TSharedPtr<FJsonObject> E = MC::Obj(Eff, K))
        {
            DA += static_cast<int32>(MC::NumOf(E, TEXT("annoyance"), 0));
            DR += static_cast<int32>(MC::NumOf(E, TEXT("rapport"), 0));
            DS += static_cast<int32>(MC::NumOf(E, TEXT("suspicion"), 0));
        }
    };
    for (const FString& K : I.All) if (K != TEXT("REPEATED")) Add(K);
    if (I.bKind) Add(TEXT("KIND"));
    if (I.Repeats >= 2) Add(TEXT("REPEATED"));   // the first repetition is free
    // One line never swings the mood by more than two steps.
    DA = FMath::Clamp(DA, -1, 2);
    DR = FMath::Clamp(DR, -2, 1);
    if (DA > 0) S->LastHostile = T;
    S->Annoyance = FMath::Clamp(S->Annoyance + DA, 0, 5);
    S->Trust = FMath::Clamp(S->Trust + DR, -3, 5);
    S->Suspicion = FMath::Clamp(S->Suspicion + FMath::Clamp(DS, 0, 1), 0, 3);
    S->IntentCounts.FindOrAdd(I.Primary)++;
    S->Asked.Add(NormalizeQuestion(Question));
    if (S->Asked.Num() > 60) S->Asked.RemoveAt(0);
    ApplyQuestionTone(CharId, Question);   // insistence on secrets and confrontation with evidence
}

FString AMeridianAIDirector::MoodText(const FString& CharId) const
{
    const FAICharacterDef* D = CharacterDefs.Find(CharId);
    const FAICharacterState* S = Characters.Find(CharId);
    if (!D || !S) return FString();
    if (D->AnnoyanceStages.IsEmpty()) return S->Emotion;
    return D->AnnoyanceStages[FMath::Clamp(S->Annoyance, 0, D->AnnoyanceStages.Num() - 1)];
}

FString AMeridianAIDirector::RapportText(const FString& CharId) const
{
    const FAICharacterDef* D = CharacterDefs.Find(CharId);
    const FAICharacterState* S = Characters.Find(CharId);
    if (!D || !S) return FString();
    if (D->RapportStages.IsEmpty()) return S->Relationship;
    return D->RapportStages[FMath::Clamp(S->Trust + 1, 0, D->RapportStages.Num() - 1)];
}

// ---------------------------------------------------------------- prompt
void AMeridianAIDirector::BuildCharacterPrompt(const FString& CharId, const FString& Question, const FString& Situation,
    FString& OutSystem, FString& OutUser, TArray<FString>& OutForbidden, bool& bOutDeception, FString* OutForced,
    TArray<FString>* OutRevealable, const FAIIntent* Intent, const FString& ExtraGuidance, bool bJson)
{
    const FAICharacterDef* D = CharacterDefs.Find(CharId);
    FAICharacterState* S = Characters.Find(CharId);
    bOutDeception = false;
    if (!D || !S) return;
    const bool bQuestion = !Question.IsEmpty();
    const FAIIntent I = Intent ? *Intent : ClassifyIntent(CharId, Question);
    const FString Probe = (bQuestion ? Question : Situation).ToLower();

    // FORBIDDEN / OPTIONAL / REQUIRED. Revealable (OPTIONAL) is what the Director's reveal rules authorise now;
    // REQUIRED is the authorised, untold secret the line is about: it has to come out in this answer.
    TSet<FString> Revealable;
    for (const FAIReveal& R : D->Reveal) if (Authorized(CharId, R, Question)) Revealable.Add(R.Fact);
    TSet<FString> Touched(I.SecretTopics);
    if (!bQuestion)
        for (const FString& FId : D->Secrets)
            if (const FAIFact* F = Facts.Find(FId))
                if (S->Known.Contains(FId) && !S->Conveyed.Contains(FId) && MC::AnyTerm(Probe, F->Topics)) Touched.Add(FId);
    FString Forced;
    if (bQuestion)
    {
        int32 Best = 0;
        for (const FAIReveal& R : D->Reveal)
        {
            if (!Revealable.Contains(R.Fact) || !Touched.Contains(R.Fact)) continue;
            const FAIFact* F = Facts.Find(R.Fact);
            const int32 Score = F ? MC::CountTerms(Probe, F->Topics) + MC::CountTerms(Probe, F->Convey) : 0;
            // VIII-0C: a revelation authorised only by the character's state (suspicion, trust, a topic rule), not by
            // evidence or testimony, is forced only when the line is clearly about it: enough of its words, or one of
            // them in a pressing line. One ambiguous word («un bel gioco») protects the secret but does not force it.
            if (R.Event.IsEmpty())
            {
                const TSharedPtr<FJsonObject> Rq = MC::Obj(ConvData, TEXT("required"));
                const int32 MinScore = static_cast<int32>(MC::NumOf(Rq, TEXT("min_score_without_evidence"), 1));
                const bool bPressing = MC::Arr(Rq, TEXT("pressing_intents")).ContainsByPredicate([&I](const FString& X) { return I.All.Contains(X); });
                if (Score < MinScore && !(bPressing && Score >= 1)) continue;
            }
            if (Score > Best) { Best = Score; Forced = R.Fact; }
        }
    }
    if (OutForced) *OutForced = Forced;
    if (OutRevealable) *OutRevealable = Revealable.Array();
    const bool bCase = bQuestion ? (I.bCase || !Forced.IsEmpty()) : true;

    // Who the character is: always. Which parts of the personal sheet: chosen by the intent.
    FString Sys = FString::Printf(TEXT("Sei %s, %s. %s\nChi sei: %s\nCarattere: %s\nCome parli: %s\n"),
        *D->Name, *D->Role, *Setting, *D->Bio, *D->Personality, *D->Style);
    TArray<FString> Keys = MC::Arr(MC::Obj(ConvData, TEXT("context")), I.Primary);
    if (Keys.IsEmpty()) Keys = { TEXT("temperament"), TEXT("humour"), TEXT("relations") };
    for (const FString& K : Keys)
    {
        if (K == TEXT("temperament") && !D->Temperament.IsEmpty()) Sys += TEXT("Temperamento: ") + D->Temperament + TEXT("\n");
        else if (K == TEXT("education") && !D->Education.IsEmpty()) Sys += TEXT("Istruzione: ") + D->Education + TEXT("\n");
        else if (K == TEXT("social_background") && !D->SocialBackground.IsEmpty()) Sys += TEXT("Origini: ") + D->SocialBackground + TEXT("\n");
        else if (K == TEXT("humour") && !D->Humour.IsEmpty()) Sys += TEXT("Umorismo: ") + D->Humour + TEXT("\n");
        else if (K == TEXT("interests") && D->Interests.Num()) Sys += TEXT("Ti interessano: ") + MC::List(D->Interests) + TEXT(".\n");
        else if (K == TEXT("dislikes") && D->Dislikes.Num()) Sys += TEXT("Non sopporti: ") + MC::List(D->Dislikes) + TEXT(".\n");
        else if (K == TEXT("habits") && D->Habits.Num()) Sys += TEXT("Abitudini: ") + MC::List(D->Habits) + TEXT(".\n");
        else if (K == TEXT("memories") && D->Memories.Num()) Sys += TEXT("Ricordi a cui tieni: ") + MC::List(D->Memories) + TEXT(".\n");
        else if (K == TEXT("opinions") && D->Opinions.Num()) Sys += TEXT("Le tue opinioni: ") + MC::List(D->Opinions) + TEXT(".\n");
        else if (K == TEXT("fears") && D->Fears.Num()) Sys += TEXT("Paure: ") + MC::List(D->Fears) + TEXT(".\n");
        else if (K == TEXT("ambitions") && D->Ambitions.Num()) Sys += TEXT("Desideri: ") + MC::List(D->Ambitions) + TEXT(".\n");
        else if (K == TEXT("concerns") && D->Concerns.Num()) Sys += TEXT("Pensieri di questi giorni: ") + MC::List(D->Concerns) + TEXT(".\n");
        else if (K == TEXT("relations") && D->Relations.Num())
        {
            Sys += TEXT("Le persone che conosci:\n");
            for (const TPair<FString, FString>& R : D->Relations) Sys += TEXT("- ") + R.Key + TEXT(": ") + R.Value + TEXT("\n");
        }
    }
    Sys += TEXT("Sei una persona con una vita tua: l'indagine è solo una parte delle tue giornate. Puoi parlare di te, avere opinioni, scherzare, irritarti, essere reticente, fare domande al detective o rifiutarti di rispondere.\n");

    // The case, and its secrets, only when the conversation is about it. Knowledge separation is still enforced
    // here in code: only facts in this agent's Known set are ever written.
    FString Confess;
    if (bCase)
    {
        FString Known, Optional, Hidden;
        for (const FString& FId : D->Knows)
        {
            const FAIFact* F = Facts.Find(FId);
            if (!F || !S->Known.Contains(FId)) continue;
            if (!D->Secrets.Contains(FId)) Known += TEXT("- ") + F->Text + TEXT("\n");
            else if (FId == Forced) Confess = F->Text;
            else if (Revealable.Contains(FId) || S->Conveyed.Contains(FId)) Optional += TEXT("- ") + F->Text + TEXT("\n");
            else if (Touched.Contains(FId)) Hidden += TEXT("- ") + F->Text + TEXT("\n");
        }
        Sys += TEXT("Ciò che sai di questa vicenda:\n") + Known;
        if (D->Beliefs.Num())
        {
            Sys += TEXT("Ciò che credi (potresti sbagliarti):\n");
            for (const FString& B : D->Beliefs) Sys += TEXT("- ") + B + TEXT("\n");
        }
        if (!Hidden.IsEmpty())
        {
            TArray<FString> Cares = D->CaseGoals;
            Cares.Append(D->CaseConcerns);
            if (Cares.Num()) Sys += TEXT("Che cosa ti sta a cuore in questa vicenda: ") + MC::List(Cares) + TEXT(".\n");
            Sys += TEXT("Cose che sai ma che il detective non deve sapere (la domanda ci si avvicina). Puoi negare, minimizzare, sviare o mentire, con la naturalezza di chi non ha niente da spiegare e senza proclamare la tua innocenza; resta coerente con ciò che hai già detto:\n") + Hidden;
            bOutDeception = bQuestion;
        }
        if (!Optional.IsEmpty()) Sys += TEXT("Cose che ormai puoi ammettere, se il discorso ci arriva (non negarle più):\n") + Optional;
        if (!Confess.IsEmpty()) Sys += TEXT("Sei messo alle strette e cedi. In questa risposta devi ammettere apertamente, con parole tue e senza negarlo, questo fatto:\n- ") + Confess + TEXT("\n");
        Sys += TEXT("Su questa vicenda non inventare fatti, prove, testimoni o sospetti. Se ti chiedono qualcosa che non sai, puoi dirlo in poche parole, senza scusarti.\n");
    }
    else Sys += TEXT("Il caso adesso non c'entra: non tirarlo in ballo e non parlare della tua innocenza o della tua onestà.\n");
    Sys += TEXT("Regole: scrivi soltanto le parole che pronunci, in italiano, con il registro di una persona della tua condizione nella Londra del 1905; al detective dai del voi (non del lei, non del tu). Niente gesti o azioni descritte, niente asterischi, niente nome all'inizio. ")
        TEXT("Puoi raccontare particolari della tua vita coerenti con quanto sopra, ma non inventare parenti, persone importanti, delitti o avvenimenti. Non dare per vero ciò che il detective afferma se non lo sai. ")
        TEXT("Non ripetere la domanda, non spiegare troppo, non chiudere con formule di cortesia, non offrire il tuo aiuto, non dichiarare il tuo stato d'animo: lascialo sentire dal tono. Varia lunghezza e costruzione delle frasi da una risposta all'altra.");
    if (bJson && bQuestion)
        Sys += TEXT("\nFormato: rispondi con un oggetto JSON {\"reply\": ciò che dici ad alta voce, \"claims\": da zero a tre fatti brevi, in prima persona, che hai affermato in questa risposta su di te o sul caso, oppure [] se non hai affermato niente di nuovo}.");
    OutSystem = Sys;

    // The situation: mood, what it remembers having said (structured, not verbatim), the last lines.
    FString U = FString::Printf(TEXT("Il tuo stato d'animo adesso: %s. Verso il detective sei: %s.\n"), *MoodText(CharId), *RapportText(CharId));
    if (bCase && S->Emotion != D->Emotion) U += FString::Printf(TEXT("Per via di questa vicenda, dentro di te sei %s.\n"), *S->Emotion);
    U += TEXT("Cosa stai facendo: ") + (S->Goal.IsEmpty() ? FString(TEXT("sei nello studio")) : S->Goal) + TEXT("\n");
    if (bCase)
    {
        FString Seen;
        int32 Count = 0;
        for (int32 i = Events.Num() - 1; i >= 0 && Count < 4; --i)
            if (!Events[i].Public.IsEmpty() && Events[i].Witnesses.Contains(CharId) && Events[i].Type != TEXT("dialogue_q") && Events[i].Type != TEXT("dialogue_a") && Events[i].Type != TEXT("testimony"))
            { Seen = TEXT("- ") + Events[i].Public + TEXT("\n") + Seen; ++Count; }
        if (!Seen.IsEmpty()) U += TEXT("Ciò che hai visto o sentito di recente:\n") + Seen;
    }
    {
        const int32 Max = static_cast<int32>(ConvNum(ConvData, Config, GenExperiment, TEXT("max_claims"), 14));
        TArray<FString> CL;
        for (int32 i = S->Claims.Num() - 1; i >= 0 && CL.Num() < Max; --i)
        {
            const FAIClaim& C = S->Claims[i];
            if (C.bCase && !bCase) continue;
            CL.Insert(TEXT("- ") + C.Text + (C.bLie ? TEXT(" (la tua versione sul caso: mantienila, a meno che tu non decida di ammettere)") : FString()), 0);
        }
        if (CL.Num()) U += TEXT("Cosa hai già detto al detective (in sintesi: resta coerente e non ripeterlo parola per parola):\n") + FString::Join(CL, TEXT("\n")) + TEXT("\n");
    }
    {
        const int32 NQ = static_cast<int32>(ConvNum(ConvData, Config, GenExperiment, TEXT("recent_questions"), 3));
        const int32 NA = static_cast<int32>(ConvNum(ConvData, Config, GenExperiment, TEXT("recent_answers"), 1));
        TArray<FString> Qs, As;
        const FString Prefix = D->Short + TEXT(": ");
        for (int32 i = S->Memory.Num() - 1; i >= 0 && (Qs.Num() < NQ || As.Num() < NA); --i)
        {
            if (S->Memory[i].StartsWith(TEXT("Detective: "))) { if (Qs.Num() < NQ) Qs.Insert(TEXT("«") + S->Memory[i].Mid(11) + TEXT("»"), 0); }
            else if (S->Memory[i].StartsWith(Prefix) && As.Num() < NA) As.Insert(TEXT("«") + S->Memory[i].Mid(Prefix.Len()) + TEXT("»"), 0);
        }
        if (Qs.Num()) U += TEXT("Le ultime cose che ti ha detto il detective: ") + FString::Join(Qs, TEXT(" · ")) + TEXT("\n");
        if (As.Num()) U += TEXT("La tua ultima risposta: ") + FString::Join(As, TEXT(" · ")) + TEXT("\n");
    }
    if (bQuestion)
    {
        const TSharedPtr<FJsonObject> G = MC::Obj(ConvData, TEXT("guidance"));
        FString How = MC::StrOf(G, I.Primary);
        if (I.Repeats > 0) How += TEXT(" ") + MC::StrOf(G, TEXT("REPEATED")).Replace(TEXT("%d"), *FString::FromInt(I.Repeats));
        How += TEXT(" ") + MC::StrOf(G, TEXT("UNKNOWN_ENTITY"));
        // Courtesy titles are not a verbal tic: if the last answer used one, this one does without.
        for (int32 i = S->Memory.Num() - 1; i >= 0; --i)
            if (S->Memory[i].StartsWith(D->Short + TEXT(": ")))
            {
                if (S->Memory[i].Contains(TEXT("signor"), ESearchCase::IgnoreCase)) How += TEXT(" In questa risposta non usare «signore» né altri titoli.");
                break;
            }
        if (S->Annoyance >= 4) How += TEXT(" Non hai più voglia di collaborare: rispondi secco o rifiutati.");
        else if (S->Annoyance == 3) How += TEXT(" La pazienza è agli sgoccioli.");
        if (!ExtraGuidance.IsEmpty()) How += TEXT(" ") + ExtraGuidance;
        if (bOutDeception) How += TEXT(" ") + MC::StrOf(G, TEXT("HIDDEN"));
        if (!Confess.IsEmpty()) How += TEXT(" Adesso cedi: devi dire chiaramente, con parole tue, che ") + Confess + TEXT(" Non negarlo e non dire che non sai.");
        const TArray<FString> Hints = MC::Arr(ConvData, TEXT("length_hints"));
        if (Hints.Num() && Confess.IsEmpty())
        {
            uint32 H = GetTypeHash(Question) ^ (static_cast<uint32>(BaseSeed) * 2654435761u) ^ (static_cast<uint32>(S->Asked.Num()) * 40503u);
            int32 Pick = static_cast<int32>(H % static_cast<uint32>(Hints.Num()));
            if (I.Primary == TEXT("INSULT") || I.Primary == TEXT("GREETING") || I.Primary == TEXT("REQUEST")) Pick = FMath::Min(Pick, 1);
            How += TEXT(" ") + Hints[Pick];
        }
        const TArray<FString> Shapes = MC::Arr(ConvData, TEXT("shape_hints"));
        if (Shapes.Num() && Confess.IsEmpty() && I.Primary != TEXT("REQUEST"))
        {
            const uint32 H2 = GetTypeHash(Question) * 2246822519u ^ static_cast<uint32>(BaseSeed + S->Asked.Num() * 7);
            const FString& Shape = Shapes[H2 % static_cast<uint32>(Shapes.Num())];
            if (!Shape.IsEmpty()) How += TEXT(" ") + Shape;
        }
        U += TEXT("Come comportarti adesso: ") + How.TrimStartAndEnd() + TEXT("\n");
        U += FString::Printf(TEXT("Il detective ti dice: «%s»\n%s"), *Question, bJson ? TEXT("Rispondi in JSON.") : TEXT("Rispondi:"));
    }
    else U += FString::Printf(TEXT("Situazione: %s\nParla adesso: una o due frasi brevi rivolte a chi hai davanti, senza ripeterti e senza descrivere ciò che non è vero in questo momento."), *Situation);
    OutUser = U;

    // Output filter: terms of facts this agent does not know and of secrets it may not reveal yet, unless the
    // detective said them first. Words of what it may say are never forbidden (the candle is in two facts).
    FString Said = Question;
    for (const FString& M : S->Memory) if (M.StartsWith(TEXT("Detective: "))) Said += TEXT(" ") + M;
    Said = Said.ToLower();
    FString Sayable;
    for (const FString& FId : S->Known)
        if (const FAIFact* F = Facts.Find(FId))
            if (!D->Secrets.Contains(FId) || Revealable.Contains(FId) || S->Conveyed.Contains(FId)) Sayable += F->Text.ToLower() + TEXT(" ");
    for (const TPair<FString, FAIFact>& F : Facts)
    {
        const bool bUnknown = !S->Known.Contains(F.Key);
        const bool bSecret = D->Secrets.Contains(F.Key) && !Revealable.Contains(F.Key) && !S->Conveyed.Contains(F.Key);
        if (!bUnknown && !bSecret) continue;
        for (const FString& T : F.Value.LeakTerms) if (!MC::ContainsWord(Said, T) && !MC::ContainsWord(Sayable, T)) OutForbidden.AddUnique(T);
        // A secret the line touches but that is not authorised: the words that would tell it are refused too
        // (the semantic counterpart of the REQUIRED check).
        if (bSecret && !bUnknown && Touched.Contains(F.Key))
            for (const FString& T : F.Value.Convey) if (!MC::ContainsWord(Said, T) && !MC::ContainsWord(Sayable, T)) OutForbidden.AddUnique(T);
    }
}

// ---------------------------------------------------------------- generation
FLLMRequest AMeridianAIDirector::MakeRequest(const FString& Profile, const FString& System, const FString& User, int32 DefaultTokens)
{
    FLLMRequest R;
    R.System = System;
    R.User = User;
    const TSharedPtr<FJsonObject> Gen = MC::Obj(Config, TEXT("generation"));
    const TSharedPtr<FJsonObject> Prof = MC::Obj(MC::Obj(Gen, TEXT("profiles")), Profile);
    const TSharedPtr<FJsonObject> Exp = MC::Obj(MC::Obj(Config, TEXT("experiments")), GenExperiment);
    const TSharedPtr<FJsonObject> ExpAll = MC::Obj(Exp, TEXT("all"));
    const TSharedPtr<FJsonObject> ExpProf = MC::Obj(Exp, Profile);
    auto Get = [&](const TCHAR* K, double Def) -> double
    {
        for (const TSharedPtr<FJsonObject>& O : { ExpProf, ExpAll, Prof, Gen }) if (O.IsValid() && O->HasField(K)) return O->GetNumberField(K);
        return Def;
    };
    R.MaxTokens = static_cast<int32>(Get(TEXT("max_tokens"), DefaultTokens));
    R.Temperature = static_cast<float>(Get(TEXT("temperature"), 0.6));
    R.TopP = static_cast<float>(Get(TEXT("top_p"), 0.85));
    R.TopK = static_cast<int32>(Get(TEXT("top_k"), 20));
    R.PresencePenalty = static_cast<float>(Get(TEXT("presence_penalty"), 0.0));
    for (const TCHAR* K : { TEXT("min_p"), TEXT("frequency_penalty"), TEXT("repeat_penalty"), TEXT("dry_multiplier") })
    {
        const double V = Get(K, -1.0);
        if (V >= 0.0) R.Sampling.Add(K, V);
    }
    R.Seed = BaseSeed + (++SeedCounter);   // deterministic per run, different per answer
    return R;
}

static bool StructuredOutputOn(const TSharedPtr<FJsonObject>& Config, const FString& Experiment)
{
    bool bOn = false;
    const TSharedPtr<FJsonObject> Gen = MC::Obj(Config, TEXT("generation"));
    if (Gen.IsValid() && Gen->HasField(TEXT("structured_output"))) bOn = Gen->GetBoolField(TEXT("structured_output"));
    const TSharedPtr<FJsonObject> Exp = MC::Obj(MC::Obj(Config, TEXT("experiments")), Experiment);
    if (Exp.IsValid() && Exp->HasField(TEXT("structured_output"))) bOn = Exp->GetBoolField(TEXT("structured_output"));
    return bOn;
}

FString AMeridianAIDirector::ExtractJsonString(const FString& Raw, const FString& Key, bool& bClosed)
{
    // Streaming-safe: returns what has arrived of the string value so far.
    bClosed = false;
    const FString T = Raw.TrimStart();
    if (!T.StartsWith(TEXT("{"))) return Raw;   // not JSON after all: plain text
    const int32 K = T.Find(TEXT("\"") + Key + TEXT("\""), ESearchCase::CaseSensitive);
    if (K == INDEX_NONE) return FString();
    int32 i = K + Key.Len() + 2;
    while (i < T.Len() && T[i] != TEXT('"'))
    {
        if (T[i] != TEXT(':') && !FChar::IsWhitespace(T[i])) return FString();
        ++i;
    }
    if (i >= T.Len()) return FString();
    ++i;
    FString Out;
    while (i < T.Len())
    {
        const TCHAR Ch = T[i];
        if (Ch == TEXT('"')) { bClosed = true; return Out; }
        if (Ch == TEXT('\\'))
        {
            if (i + 1 >= T.Len()) break;
            const TCHAR E = T[i + 1];
            if (E == TEXT('n') || E == TEXT('r') || E == TEXT('t')) { Out.AppendChar(TEXT(' ')); i += 2; continue; }
            if (E == TEXT('u'))
            {
                if (i + 5 >= T.Len()) break;
                Out.AppendChar(static_cast<TCHAR>(FParse::HexNumber(*T.Mid(i + 2, 4))));
                i += 6;
                continue;
            }
            Out.AppendChar(E);
            i += 2;
            continue;
        }
        Out.AppendChar(Ch);
        ++i;
    }
    return Out;
}

// ---------------------------------------------------------------- the detective speaks
int32 AMeridianAIDirector::Ask(const FString& Question)
{
    const FString C = Talking;
    const FAICharacterDef* D = CharacterDefs.Find(C);
    FAICharacterState* S = Characters.Find(C);
    if (!D || !S || Question.TrimStartAndEnd().IsEmpty()) return 0;
    const FAIIntent I = ClassifyIntent(C, Question);
    ApplyIntent(C, I, Question);
    PerformLine(C, I, Question);
    TArray<FString> Hear = { C };
    if (const APawn* P = Player())
        for (const auto& KV : NpcActors)
            if (KV.Key != C && KV.Value.IsValid() && FVector::Dist(KV.Value->GetActorLocation(), P->GetActorLocation()) < 450.f) Hear.Add(KV.Key);
    FAIEvent& QE = Record(TEXT("dialogue_q"), TEXT("player"), Question);
    QE.Object = C;
    QE.Witnesses = Hear;
    QE.Public = FString::Printf(TEXT("Il detective ha chiesto a %s: «%s»"), *D->Short, *Question);
    QE.Extra = TEXT("intent:") + I.Describe();

    // Ending the conversation, physical requests: decided here, by rules, before the model speaks.
    const TSharedPtr<FJsonObject> Wait = MC::Obj(ConvData, TEXT("wait_seconds"));
    FString Extra, Req, Fallback = D->Lines.FindRef(TEXT("deflect"));
    bool bEnd = false;
    const double T = Now();
    if (S->RefuseUntil > T)
    {
        Extra = TEXT("Hai chiuso il colloquio poco fa e non intendi riprenderlo adesso: una sola frase, poi te ne vai.");
        bEnd = true;
        Fallback = D->Lines.FindRef(TEXT("refuse_talk"));
    }
    else if (S->Annoyance >= 5)
    {
        Extra = FString::Printf(TEXT("Ne hai abbastanza (%s): congeda il detective con una sola frase, e te ne vai."), *MoodText(C));
        bEnd = true;
        Fallback = D->Lines.FindRef(TEXT("refuse_talk"));
        S->RefuseUntil = T + MC::NumOf(Wait, TEXT("refuse_after_end"), 60.0);
        S->Annoyance = 4;
        Record(TEXT("conversation_ended"), C, FString::Printf(TEXT("%s chiude il colloquio con il detective"), *D->Short)).Witnesses = Hear;
    }
    else if (!I.RequestKind.IsEmpty())
    {
        FString Note;
        if (DecideRequest(C, I, Note)) { Req = I.RequestKind; Fallback = D->Lines.FindRef(TEXT("comply")); }
        else Fallback = D->Lines.FindRef(TEXT("refuse_request"));
        Extra = Note;
    }
    if (Fallback.IsEmpty()) Fallback = D->Lines.FindRef(TEXT("deflect"));

    const bool bJson = StructuredOutputOn(Config, GenExperiment);
    FString Sys, Usr, Forced;
    TArray<FString> Forbidden, Revealable;
    bool bDec = false;
    BuildCharacterPrompt(C, Question, FString(), Sys, Usr, Forbidden, bDec, &Forced, &Revealable, &I, Extra, bJson);

    const ELLMState St = Client ? Client->GetState() : ELLMState::Disabled;
    const TSharedPtr<FJsonObject> Gen = MC::Obj(Config, TEXT("generation"));
    const bool bAuthoredConfession = !Forced.IsEmpty() && Gen.IsValid() && Gen->HasField(TEXT("authored_confessions")) && Gen->GetBoolField(TEXT("authored_confessions"));
    if ((St != ELLMState::Ready && St != ELLMState::Loading) || bAuthoredConfession)
    {
        // Without a model a confession the Director has decided on still comes out, in its authored form.
        const FAIFact* FF = Forced.IsEmpty() ? nullptr : Facts.Find(Forced);
        const FString Line = (FF && !FF->Admission.IsEmpty()) ? FF->Admission : Fallback;
        if (FF && !FF->Admission.IsEmpty())
        {
            S->Conveyed.Add(Forced);
            ++Stats.ForcedAdmissions;
            Record(TEXT("confession"), C, FString::Printf(TEXT("%s ammette: %s"), *D->Short, *Forced)).Extra = TEXT("conveyed:") + Forced;
        }
        S->Memory.Add(TEXT("Detective: ") + Question);
        S->Memory.Add(D->Short + TEXT(": ") + Line);
        ShowLine(D->Name, Line, EAISource::Fallback, false);
        FAIEvent& A = Record(TEXT("dialogue_a"), C, Line);
        A.Source = AISourceName(EAISource::Fallback);
        A.Witnesses = Hear;
        ++Stats.Fallback;
        FAIMetric M;
        M.Kind = TEXT("npc");
        M.Agent = C;
        M.Source = A.Source;
        M.TotalMs = 0.0;
        M.Text = Line;
        M.Note = Question;
        M.Intent = I.Describe();
        AddMetric(M);
        if (!Req.IsEmpty()) ExecuteRequest(C, Req);
        if (bEnd) ExecuteRequest(C, TEXT("leave"));
        return 0;
    }
    FPending P;
    P.Kind = TEXT("npc");
    P.Agent = C;
    P.Speaker = D->Name;
    P.Question = Question;
    P.Fallback = Fallback;
    P.Start = Now();
    P.Fps = SmoothedFps;
    P.Forbidden = Forbidden;
    P.bDeception = bDec && Forced.IsEmpty();
    P.Forced = Forced;
    P.Revealable = Revealable;
    P.Previous = SpokenSentences(C);
    P.bJson = bJson;
    P.Intent = I.Describe();
    P.RequestKind = Req;
    P.bEndsConversation = bEnd;
    P.Profile = (I.bCase || !Forced.IsEmpty()) ? TEXT("testimony") : TEXT("conversation");
    P.Mood = FString::Printf(TEXT("irritazione %d, rapporto %d, sospetto %d"), S->Annoyance, S->Trust, S->Suspicion);
    FLLMRequest R = MakeRequest(P.Profile, Sys, Usr, 150);
    P.RetryUser = Usr;
    if (bJson)
        if (const TSharedPtr<FJsonObject> Schema = MC::Obj(ConvData, TEXT("json_schema")))
        {
            FString Out;
            const TSharedRef<TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>> W = TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Out);
            FJsonSerializer::Serialize(Schema.ToSharedRef(), W);
            R.JsonSchema = Out;
        }
    S->Memory.Add(TEXT("Detective: ") + Question);
    P.Req = R;   // kept for one hidden retry (required fact missing, or everything already said)
    const int32 Id = Client->Submit(R);
    ShowLine(D->Name, TEXT("…"), EAISource::LiveLLM, false, Id);
    Pending.Add(Id, P);
    MarkDirty();
    return Id;
}

// ---------------------------------------------------------------- physical requests
bool AMeridianAIDirector::DecideRequest(const FString& CharId, const FAIIntent& I, FString& OutNote) const
{
    const FAICharacterDef* D = CharacterDefs.Find(CharId);
    const FAICharacterState* S = Characters.Find(CharId);
    if (!D || !S) return false;
    const FString& Kind = I.RequestKind;
    if (Kind == TEXT("unsupported"))
    {
        OutNote = TEXT("Il detective ti chiede una cosa che adesso non farai: rifiuta, rimanda o scherzaci su, ma non dire che la stai facendo e non fingere di farla.");
        return false;
    }
    if (S->Annoyance >= 4 && Kind != TEXT("leave"))
    {
        OutNote = TEXT("Il detective ti chiede qualcosa, ma non hai nessuna intenzione di accontentarlo: rifiuta.");
        return false;
    }
    if ((Kind == TEXT("leave") || Kind == TEXT("wait_door")) && !D->StaysWhileSecret.IsEmpty() && S->Known.Contains(D->StaysWhileSecret)
        && !S->Conveyed.Contains(D->StaysWhileSecret) && S->Annoyance < 3)
    {
        OutNote = TEXT("Il detective ti chiede di lasciarlo solo nello studio, ma non vuoi lasciare un estraneo da solo tra le carte del padrone: rifiuta con garbo e con una ragione plausibile, senza dire il vero motivo.");
        return false;
    }
    if (Kind == TEXT("call_other"))
    {
        FString Other;
        for (const auto& KV : CharacterDefs) if (KV.Key != CharId) { Other = KV.Key; break; }
        if (!I.Other.IsEmpty()) Other = I.Other;
        const AMeridianNPC* N = Npc(Other);
        const FAICharacterDef* OD = CharacterDefs.Find(Other);
        if (!N || !OD || Other == CharId)
        {
            OutNote = TEXT("Il detective ti chiede di chiamare qualcuno che non può venire: diglielo.");
            return false;
        }
        if (const APawn* P = Player())
            if (FVector::Dist2D(N->GetActorLocation(), P->GetActorLocation()) < 250.f)
            {
                OutNote = FString::Printf(TEXT("Il detective ti chiede di chiamare %s, che però è già qui nella stanza: faglielo notare."), *OD->Short);
                return false;
            }
        OutNote = FString::Printf(TEXT("Accetti di chiamare %s: lo fai subito e %s verrà qui. Dillo in poche parole, senza descrivere ciò che fai."), *OD->Short, *OD->Short);
        return true;
    }
    if (Kind == TEXT("approach")) { OutNote = TEXT("Accetti di avvicinarti al detective. Dillo in poche parole, senza descrivere i tuoi movimenti."); return true; }
    if (Kind == TEXT("wait_door")) { OutNote = TEXT("Accetti di andare ad aspettare vicino alla porta dello studio. Dillo in poche parole."); return true; }
    if (Kind == TEXT("leave"))
    {
        OutNote = S->Annoyance >= 3 ? TEXT("Te ne vai volentieri: ti allontani verso la porta dello studio. Congedati con una frase fredda.")
                                    : TEXT("Accetti di lasciarlo: ti allontani verso la porta dello studio e resti lì per un po'. Congedati in poche parole.");
        return true;
    }
    return false;
}

void AMeridianAIDirector::ExecuteRequest(const FString& CharId, const FString& Kind)
{
    const FAICharacterDef* D = CharacterDefs.Find(CharId);
    if (!D) return;
    const TSharedPtr<FJsonObject> Wait = MC::Obj(ConvData, TEXT("wait_seconds"));
    auto Ctl = [this](const FString& Id) -> AMeridianNPCController*
    {
        AMeridianNPC* N = Npc(Id);
        return N ? Cast<AMeridianNPCController>(N->GetController()) : nullptr;
    };
    FString What;
    if (Kind == TEXT("approach"))
    {
        if (AMeridianNPCController* K = Ctl(CharId)) K->Errand(Kind, FVector::ZeroVector, 0.f, TEXT("Il detective gli chiede di avvicinarsi"));
        What = FString::Printf(TEXT("%s si avvicina al detective"), *D->Short);
    }
    else if (Kind == TEXT("call_other"))
    {
        FString Other;
        for (const auto& KV : CharacterDefs) if (KV.Key != CharId) { Other = KV.Key; break; }
        const FAICharacterDef* OD = CharacterDefs.Find(Other);
        if (AMeridianNPCController* K = Ctl(Other))
            K->Errand(TEXT("summoned"), FVector::ZeroVector, static_cast<float>(MC::NumOf(Wait, TEXT("summoned"), 25.0)),
                FString::Printf(TEXT("%s lo chiama: il detective lo vuole"), *D->Short));
        What = FString::Printf(TEXT("%s chiama %s"), *D->Short, OD ? *OD->Short : *Other);
    }
    else
    {
        if (Talking == CharId) EndConversation();
        if (AMeridianNPCController* K = Ctl(CharId))
            K->Errand(Kind, PlaceOf(TEXT("door")), static_cast<float>(MC::NumOf(Wait, Kind, 60.0)),
                Kind == TEXT("wait_door") ? TEXT("Il detective gli chiede di aspettare alla porta") : TEXT("Si allontana dal detective"));
        What = FString::Printf(TEXT("%s si allontana verso la porta dello studio"), *D->Short);
    }
    FAIEvent& E = Record(TEXT("request_done"), CharId, What);
    E.Extra = Kind;
    E.Public = What;
    for (const auto& KV : CharacterDefs) E.Witnesses.Add(KV.Key);
    MarkDirty();
}
