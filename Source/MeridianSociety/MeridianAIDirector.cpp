#include "MeridianAIDirector.h"
#include "MeridianNPC.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "Components/StaticMeshComponent.h"
#include "Components/BoxComponent.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "Hash/CityHash.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformProcess.h"
#include "RHI.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogMeridianAI, Log, All);

namespace
{
    /** Case-insensitive whole-word search (so that "busta" does not match "robusta"). */
    bool ContainsWord(const FString& Text, const FString& Term)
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

    FString Capitalize(const FString& S)
    {
        if (S.IsEmpty()) return S;
        return S.Left(1).ToUpper() + S.Mid(1);
    }
}

AMeridianAIDirector::AMeridianAIDirector()
{
    PrimaryActorTick.bCanEverTick = true;
    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
    bMonitorBusy = MakeShared<FThreadSafeBool, ESPMode::ThreadSafe>(false);
}

AMeridianAIDirector* AMeridianAIDirector::Get(const UObject* Context)
{
    const UWorld* W = Context ? Context->GetWorld() : nullptr;
    if (!W) return nullptr;
    for (TActorIterator<AMeridianAIDirector> It(const_cast<UWorld*>(W)); It; ++It) return *It;
    return nullptr;
}

bool AMeridianAIDirector::EnabledByCommandLine()
{
    int32 V = 1;
    FString Shots;
    if (FParse::Value(FCommandLine::Get(), TEXT("MeridianAI="), V) && V == 0) return false;
    if (FParse::Value(FCommandLine::Get(), TEXT("MeridianShots="), Shots)) return false;
    return true;
}

double AMeridianAIDirector::Now() const { return FPlatformTime::Seconds() + ClockOffset; }

APawn* AMeridianAIDirector::Player() const { return UGameplayStatics::GetPlayerPawn(this, 0); }

// ================================================================ startup
void AMeridianAIDirector::BeginPlay()
{
    Super::BeginPlay();
    Slot = TEXT("default");
    // the Performance Lab never touches the player's slot
    if (FParse::Param(FCommandLine::Get(), TEXT("MeridianPerfLab")) || FCString::Stristr(FCommandLine::Get(), TEXT("MeridianPerfScript="))) Slot = TEXT("perflab");
    FParse::Value(FCommandLine::Get(), TEXT("MeridianAISlot="), Slot);
    FString Suite;
    bool bBench = false;
    if (FParse::Value(FCommandLine::Get(), TEXT("MeridianAIBench="), Suite)) bBench = true;
    else FParse::Value(FCommandLine::Get(), TEXT("MeridianAITest="), Suite);
    if (!Suite.IsEmpty())
    {
        FString Tag = Suite;
        FParse::Value(FCommandLine::Get(), TEXT("MeridianAITag="), Tag);
        Slot = bBench ? TEXT("bench_") + Tag : (Suite == TEXT("persist") ? FString(TEXT("test_consistency")) : (Suite == TEXT("dialogue") ? TEXT("test_dialogue_") + Tag : TEXT("test_") + Suite));
        FParse::Value(FCommandLine::Get(), TEXT("MeridianAISlot="), Slot);
    }
    if (FParse::Param(FCommandLine::Get(), TEXT("MeridianAIReset")) || (!Suite.IsEmpty() && Suite != TEXT("persist") && !FParse::Param(FCommandLine::Get(), TEXT("MeridianAIKeep"))))
        IFileManager::Get().DeleteDirectory(*SlotDir(), false, true);
    IFileManager::Get().MakeDirectory(*SlotDir(), true);

    LoadData();
    {
        // Phase VIII-0C: prefetch and frame cap from the command line (tests); the defaults stay in AIConfig.json.
        int32 V = -1;
        if (FParse::Value(FCommandLine::Get(), TEXT("MeridianPrefetch="), V) && Config.IsValid() && Config->HasField(TEXT("prefetch")))
            Config->GetObjectField(TEXT("prefetch"))->SetBoolField(TEXT("enabled"), V != 0);
        int32 Fps = 0;
        if (FParse::Value(FCommandLine::Get(), TEXT("MeridianMaxFPS="), Fps) && GEngine)
            GEngine->Exec(GetWorld(), *FString::Printf(TEXT("t.MaxFPS %d"), Fps));
    }
    BindActors();
    for (const TPair<FString, FAIObjectDef>& O : Objects)
        for (const FString& F : O.Value.Initial) Flags.FindOrAdd(O.Key).Add(F);
    for (const TPair<FString, FAICharacterDef>& C : CharacterDefs)
    {
        FAICharacterState& S = Characters.Add(C.Key);
        for (const FString& F : C.Value.Knows) S.Known.Add(F);
        S.Emotion = C.Value.Emotion;
        S.Relationship = C.Value.Relationship;
        S.Mode = TEXT("Routine");
    }
    LoadSlot();
    LoadEvents();
    SpawnProps();
    BuildNavGrid();
    SpawnNpcs();
    UpdateProps();
    StartModel();
    FAIEvent& E = Record(TEXT("session"), TEXT("director"), FString::Printf(TEXT("Sessione avviata (slot %s, modello %s)"), *Slot, *ModelLabel));
    E.Extra = Suite;
    if (!Suite.IsEmpty()) StartScript(Suite, bBench);
}

void AMeridianAIDirector::EndPlay(const EEndPlayReason::Type Reason)
{
    FlushEventLines(true);
    WriteState(true);
    if (Client) { Client->Shutdown(); Client.Reset(); }
    Super::EndPlay(Reason);
}

FString AMeridianAIDirector::SlotDir() const
{
    return FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("AISandbox") / Slot);
}

FString AMeridianAIDirector::FindAIRoot() const
{
    FString Override;
    if (FParse::Value(FCommandLine::Get(), TEXT("MeridianAIDir="), Override)) return Override;
    TSharedPtr<FJsonObject> Server = Config.IsValid() ? Config->GetObjectField(TEXT("server")) : nullptr;
    const FString Rel = MeridianJson::Str(Server, TEXT("dir"), TEXT("LocalAI/llama")) / MeridianJson::Str(Server, TEXT("exe"), TEXT("llama-server.exe"));
    for (FString D : { FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()), FPaths::ConvertRelativePathToFull(FString(FPlatformProcess::BaseDir())) })
    {
        for (int32 i = 0; i < 8 && !D.IsEmpty(); ++i)
        {
            FPaths::NormalizeDirectoryName(D);
            if (FPaths::FileExists(D / Rel)) return D;
            const FString Up = FPaths::GetPath(D);
            if (Up == D) break;
            D = Up;
        }
    }
    return FPaths::ConvertRelativePathToFull(FPaths::ProjectDir());
}

void AMeridianAIDirector::StartModel()
{
    Client = MakeUnique<FMeridianLLM>();
    bNoModel = FParse::Param(FCommandLine::Get(), TEXT("MeridianNoLLM"));
    FString Id = MeridianJson::Str(Config, TEXT("active_model"), TEXT("qwen3-4b"));
    FParse::Value(FCommandLine::Get(), TEXT("MeridianModel="), Id);
    SwitchModel(Id);
}

void AMeridianAIDirector::SwitchModel(const FString& Id)
{
    if (!Client) return;
    const TSharedPtr<FJsonObject> Server = Config.IsValid() ? Config->GetObjectField(TEXT("server")) : nullptr;
    const TSharedPtr<FJsonObject> Gen = Config.IsValid() ? Config->GetObjectField(TEXT("generation")) : nullptr;
    const FString Root = FindAIRoot();
    FLLMServerConfig C;
    C.Exe = Root / MeridianJson::Str(Server, TEXT("dir"), TEXT("LocalAI/llama")) / MeridianJson::Str(Server, TEXT("exe"), TEXT("llama-server.exe"));
    C.Port = static_cast<int32>(MeridianJson::Num(Server, TEXT("port"), 8089));
    C.Ctx = static_cast<int32>(MeridianJson::Num(Server, TEXT("ctx"), 8192));
    C.Parallel = static_cast<int32>(MeridianJson::Num(Server, TEXT("parallel"), 2));
    C.GpuLayers = static_cast<int32>(MeridianJson::Num(Server, TEXT("gpu_layers"), 99));
    C.Extra = MeridianJson::Str(Server, TEXT("extra"));
    C.TimeoutSeconds = static_cast<float>(MeridianJson::Num(Gen, TEXT("timeout_s"), 20));
    const FString Dir = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("AISandbox"));
    C.LogFile = Dir / TEXT("llama-server.log");
    C.PidFile = Dir / TEXT("llama-server.pid");
    // Phase VIII-0C test options: several game instances at once (own server, port and pid file), partial GPU offload.
    FString Instance;
    if (FParse::Value(FCommandLine::Get(), TEXT("MeridianAIInstance="), Instance) && !Instance.IsEmpty())
    {
        C.LogFile = Dir / TEXT("llama-server_") + Instance + TEXT(".log");
        C.PidFile = Dir / TEXT("llama-server_") + Instance + TEXT(".pid");
    }
    FParse::Value(FCommandLine::Get(), TEXT("MeridianAIPort="), C.Port);
    FParse::Value(FCommandLine::Get(), TEXT("MeridianGpuLayers="), C.GpuLayers);
    ModelId = TEXT("none");
    ModelLabel = TEXT("nessun modello");
    if (!bNoModel)
        for (const TSharedPtr<FJsonObject>& M : MeridianJson::Objects(Config, TEXT("models")))
            if (MeridianJson::Str(M, TEXT("id")) == Id)
            {
                C.Model = Root / MeridianJson::Str(Config, TEXT("models_dir"), TEXT("LocalAI/models")) / MeridianJson::Str(M, TEXT("file"));
                C.ModelId = Id;
                C.ModelLabel = MeridianJson::Str(M, TEXT("label"), Id);
                ModelId = Id;
                ModelLabel = C.ModelLabel;
            }
    if (!bNoModel && C.Model.IsEmpty()) Notify(FString::Printf(TEXT("Modello sconosciuto: %s"), *Id), 5.f);
    ServerConfig = C;
    Client->Start(C);
    if (Events.Num()) Record(TEXT("decision"), TEXT("director"), FString::Printf(TEXT("Modello attivo: %s"), *ModelLabel)).Extra = TEXT("model_switch");
    UE_LOG(LogMeridianAI, Display, TEXT("AI root %s, model %s"), *Root, *ModelLabel);
}

// ================================================================ data
void AMeridianAIDirector::LoadData()
{
    const FString Dir = FPaths::ProjectContentDir() / TEXT("MeridianAI");
    Config = MeridianJson::Load(Dir / TEXT("AIConfig.json"));
    if (!Config.IsValid()) { UE_LOG(LogMeridianAI, Error, TEXT("AIConfig.json missing or invalid in %s"), *Dir); Config = MakeShared<FJsonObject>(); }
    Reach = static_cast<float>(MeridianJson::Num(Config, TEXT("player_reach_cm"), 270));

    const TSharedPtr<FJsonObject> O = MeridianJson::Load(Dir / TEXT("Objects.json"));
    if (!O.IsValid()) { UE_LOG(LogMeridianAI, Error, TEXT("Objects.json missing or invalid")); return; }
    for (const TSharedPtr<FJsonObject>& V : MeridianJson::Objects(O, TEXT("verbs"))) VerbLabels.Add(MeridianJson::Str(V, TEXT("id")), MeridianJson::Str(V, TEXT("label")));
    PerceptionVerbs = MeridianJson::Strings(O, TEXT("perception_verbs"));
    ClueTerms = MeridianJson::Strings(O, TEXT("clue_terms"));
    const TSharedPtr<FJsonObject>* R = nullptr;
    if (O->TryGetObjectField(TEXT("refusals"), R))
        for (const TPair<FString, TSharedPtr<FJsonValue>>& P : (*R)->Values) Refusals.Add(P.Key, P.Value->AsString());
    for (const TSharedPtr<FJsonObject>& J : MeridianJson::Objects(O, TEXT("objects")))
    {
        FAIObjectDef D;
        D.Id = MeridianJson::Str(J, TEXT("id"));
        D.Name = MeridianJson::Str(J, TEXT("name"), D.Id);
        D.Prompt = MeridianJson::Str(J, TEXT("prompt"), D.Name);
        D.Character = MeridianJson::Str(J, TEXT("character"));
        D.Verbs = MeridianJson::Strings(J, TEXT("verbs"));
        D.Depends = MeridianJson::Strings(J, TEXT("depends"));
        D.Initial = MeridianJson::Strings(J, TEXT("initial"));
        D.bInventory = MeridianJson::Bool(J, TEXT("inventory"));
        for (const TSharedPtr<FJsonObject>& B : MeridianJson::Objects(J, TEXT("bind")))
        {
            FAIBind Bind;
            Bind.Mesh = MeridianJson::Str(B, TEXT("mesh"));
            Bind.bAll = MeridianJson::Bool(B, TEXT("all"));
            Bind.bNear = B->HasField(TEXT("near"));
            Bind.Near = MeridianJson::Vec(B, TEXT("near"));
            D.Bind.Add(Bind);
        }
        for (const TSharedPtr<FJsonObject>& F : MeridianJson::Objects(J, TEXT("facts")))
        {
            FAIFactRule Rule;
            Rule.Verb = MeridianJson::Str(F, TEXT("verb"));
            Rule.When = MeridianJson::Strings(F, TEXT("when"));
            Rule.Add = MeridianJson::Strings(F, TEXT("add"));
            D.Facts.Add(Rule);
        }
        const TSharedPtr<FJsonObject>* P = nullptr;
        if (J->TryGetObjectField(TEXT("pregenerated"), P))
            for (const TPair<FString, TSharedPtr<FJsonValue>>& KV : (*P)->Values) D.Pregenerated.Add(KV.Key, KV.Value->AsString());
        ObjectOrder.Add(D.Id);
        Objects.Add(D.Id, D);
    }
    for (const TSharedPtr<FJsonObject>& J : MeridianJson::Objects(O, TEXT("actions")))
    {
        FAIActionRule A;
        A.Verb = MeridianJson::Str(J, TEXT("verb"));
        A.Object = MeridianJson::Str(J, TEXT("object"));
        A.Item = MeridianJson::Str(J, TEXT("item"));
        A.Label = MeridianJson::Str(J, TEXT("label"));
        A.Event = MeridianJson::Str(J, TEXT("event"));
        A.Text = MeridianJson::Str(J, TEXT("text"));
        A.Then = MeridianJson::Str(J, TEXT("then"));
        A.Give = MeridianJson::Str(J, TEXT("give"));
        A.Take = MeridianJson::Str(J, TEXT("take"));
        A.Public = MeridianJson::Str(J, TEXT("public"));
        A.If = MeridianJson::Strings(J, TEXT("if"));
        A.Set = MeridianJson::Strings(J, TEXT("set"));
        A.Clear = MeridianJson::Strings(J, TEXT("clear"));
        A.Noise = static_cast<float>(MeridianJson::Num(J, TEXT("noise")));
        A.bSuspicious = MeridianJson::Bool(J, TEXT("suspicious"));
        Actions.Add(A);
    }
    for (const TSharedPtr<FJsonObject>& J : MeridianJson::Objects(O, TEXT("props")))
    {
        FAIPropDef P;
        P.Id = MeridianJson::Str(J, TEXT("id"));
        P.Shape = MeridianJson::Str(J, TEXT("shape"), TEXT("cube"));
        P.MaterialFrom = MeridianJson::Str(J, TEXT("material_from"));
        if (J->HasField(TEXT("color"))) { const FVector Cv = MeridianJson::Vec(J, TEXT("color")); P.Color = FLinearColor(Cv.X, Cv.Y, Cv.Z); P.bColor = true; }
        P.Follow = MeridianJson::Str(J, TEXT("follow"));
        P.Size = MeridianJson::Vec(J, TEXT("size"), FVector(10));
        P.At = MeridianJson::Vec(J, TEXT("at"));
        P.OpenOffset = MeridianJson::Vec(J, TEXT("open_offset"));
        P.HotspotExtent = MeridianJson::Vec(J, TEXT("hotspot_extent"));
        P.VisibleWhen = MeridianJson::Strings(J, TEXT("visible_when"));
        P.bNoInteraction = MeridianJson::Bool(J, TEXT("no_interaction"));
        Props.Add(P);
    }

    const TSharedPtr<FJsonObject> C = MeridianJson::Load(Dir / TEXT("Characters.json"));
    if (!C.IsValid()) { UE_LOG(LogMeridianAI, Error, TEXT("Characters.json missing or invalid")); return; }
    Setting = MeridianJson::Str(C, TEXT("setting"));
    for (const TSharedPtr<FJsonObject>& J : MeridianJson::Objects(C, TEXT("facts")))
    {
        FAIFact F;
        F.Id = MeridianJson::Str(J, TEXT("id"));
        F.Text = MeridianJson::Str(J, TEXT("text"));
        F.LeakTerms = MeridianJson::Strings(J, TEXT("leak_terms"));
        F.Topics = MeridianJson::Strings(J, TEXT("topics"));
        F.Convey = MeridianJson::Strings(J, TEXT("convey"));
        F.Contradicts = MeridianJson::Strings(J, TEXT("contradicts"));
        F.Admission = MeridianJson::Str(J, TEXT("admission"));
        Facts.Add(F.Id, F);
    }
    for (const TSharedPtr<FJsonObject>& J : MeridianJson::Objects(C, TEXT("characters")))
    {
        FAICharacterDef D;
        D.Id = MeridianJson::Str(J, TEXT("id"));
        D.Name = MeridianJson::Str(J, TEXT("name"));
        D.Short = MeridianJson::Str(J, TEXT("short"), D.Name);
        D.Role = MeridianJson::Str(J, TEXT("role"));
        D.Bio = MeridianJson::Str(J, TEXT("bio"));
        D.Personality = MeridianJson::Str(J, TEXT("personality"));
        D.Style = MeridianJson::Str(J, TEXT("style"));
        D.Relationship = MeridianJson::Str(J, TEXT("relationship"));
        D.Emotion = MeridianJson::Str(J, TEXT("emotion"));
        D.Goals = MeridianJson::Strings(J, TEXT("goals"));
        D.Knows = MeridianJson::Strings(J, TEXT("knows"));
        D.Secrets = MeridianJson::Strings(J, TEXT("secrets"));
        D.Beliefs = MeridianJson::Strings(J, TEXT("beliefs"));
        D.Temperament = MeridianJson::Str(J, TEXT("temperament"));
        D.Education = MeridianJson::Str(J, TEXT("education"));
        D.SocialBackground = MeridianJson::Str(J, TEXT("social_background"));
        D.Humour = MeridianJson::Str(J, TEXT("humour"));
        D.Interests = MeridianJson::Strings(J, TEXT("interests"));
        D.Dislikes = MeridianJson::Strings(J, TEXT("dislikes"));
        D.Habits = MeridianJson::Strings(J, TEXT("habits"));
        D.Memories = MeridianJson::Strings(J, TEXT("memories"));
        D.Opinions = MeridianJson::Strings(J, TEXT("opinions"));
        D.Fears = MeridianJson::Strings(J, TEXT("fears"));
        D.Ambitions = MeridianJson::Strings(J, TEXT("ambitions"));
        D.Concerns = MeridianJson::Strings(J, TEXT("concerns"));
        D.CaseConcerns = MeridianJson::Strings(J, TEXT("case_concerns"));
        D.CaseGoals = MeridianJson::Strings(J, TEXT("case_goals"));
        D.AnnoyanceStages = MeridianJson::Strings(J, TEXT("annoyance_stages"));
        D.RapportStages = MeridianJson::Strings(J, TEXT("rapport_stages"));
        D.StaysWhileSecret = MeridianJson::Str(J, TEXT("stays_while_secret"));
        const TSharedPtr<FJsonObject>* Rel = nullptr;
        if (J->TryGetObjectField(TEXT("relations"), Rel))
            for (const auto& KV : (*Rel)->Values) D.Relations.Add(TPair<FString, FString>(FString(KV.Key), KV.Value->AsString()));
        for (const TSharedPtr<FJsonObject>& RJ : MeridianJson::Objects(J, TEXT("reveal")))
        {
            FAIReveal Rv;
            Rv.Fact = MeridianJson::Str(RJ, TEXT("fact"));
            Rv.Event = MeridianJson::Str(RJ, TEXT("event"));
            Rv.Topics = MeridianJson::Strings(RJ, TEXT("topics"));
            Rv.TrustMin = static_cast<int32>(MeridianJson::Num(RJ, TEXT("trust_min"), 1000));
            Rv.SuspicionMin = static_cast<int32>(MeridianJson::Num(RJ, TEXT("suspicion_min"), 1000));
            D.Reveal.Add(Rv);
        }
        for (const TSharedPtr<FJsonObject>& PJ : MeridianJson::Objects(J, TEXT("pressure")))
        {
            FAIPressure Pr;
            Pr.Terms = MeridianJson::Strings(PJ, TEXT("terms"));
            Pr.RequiresConveyed = MeridianJson::Str(PJ, TEXT("requires_conveyed"));
            Pr.RequiresItem = MeridianJson::Str(PJ, TEXT("requires_item"));
            Pr.Event = MeridianJson::Str(PJ, TEXT("event"));
            Pr.Suspicion = static_cast<int32>(MeridianJson::Num(PJ, TEXT("suspicion"), 1));
            D.Pressure.Add(Pr);
        }
        const TSharedPtr<FJsonObject>* M = nullptr;
        if (J->TryGetObjectField(TEXT("situations"), M)) for (const auto& KV : (*M)->Values) D.Situations.Add(FString(KV.Key), KV.Value->AsString());
        if (J->TryGetObjectField(TEXT("lines"), M)) for (const auto& KV : (*M)->Values) D.Lines.Add(FString(KV.Key), KV.Value->AsString());
        for (const TSharedPtr<FJsonObject>& W : MeridianJson::Objects(J, TEXT("routine")))
        {
            FAIWaypoint P;
            const FVector V = MeridianJson::Vec(W, TEXT("pos"));
            P.Pos = FVector2D(V.X, V.Y);
            P.Yaw = static_cast<float>(MeridianJson::Num(W, TEXT("yaw")));
            P.Dwell = static_cast<float>(MeridianJson::Num(W, TEXT("dwell"), 5));
            P.Activity = MeridianJson::Str(W, TEXT("activity"));
            P.Action = MeridianJson::Str(W, TEXT("action"));
            D.Routine.Add(P);
        }
        const FVector S = MeridianJson::Vec(J, TEXT("spawn"));
        D.Spawn = FVector2D(S.X, S.Y);
        D.SpawnYaw = static_cast<float>(MeridianJson::Num(J, TEXT("spawn_yaw")));
        D.Height = static_cast<float>(MeridianJson::Num(J, TEXT("height"), 180));
        D.Speed = static_cast<float>(MeridianJson::Num(J, TEXT("speed"), 120));
        CharacterDefs.Add(D.Id, D);
    }
    LoadConversationData();
    UE_LOG(LogMeridianAI, Display, TEXT("AI data: %d objects, %d actions, %d facts, %d characters"), Objects.Num(), Actions.Num(), Facts.Num(), CharacterDefs.Num());
}

void AMeridianAIDirector::BindActors()
{
    TMap<FString, TArray<AStaticMeshActor*>> ByMesh;
    for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
        if (UStaticMesh* M = It->GetStaticMeshComponent()->GetStaticMesh()) ByMesh.FindOrAdd(M->GetName()).Add(*It);
    for (const FString& Id : ObjectOrder)
    {
        const FAIObjectDef& D = Objects[Id];
        for (const FAIBind& B : D.Bind)
        {
            const TArray<AStaticMeshActor*>* Found = ByMesh.Find(B.Mesh);
            if (!Found || !Found->Num()) { UE_LOG(LogMeridianAI, Warning, TEXT("Object %s: no actor with mesh %s"), *Id, *B.Mesh); continue; }
            TArray<AStaticMeshActor*> Pick;
            if (B.bAll) Pick = *Found;
            else if (B.bNear)
            {
                AStaticMeshActor* Best = nullptr;
                double BestD = 1e9;
                for (AStaticMeshActor* A : *Found)
                {
                    const double Dist = FVector::Dist(A->GetStaticMeshComponent()->Bounds.Origin, B.Near);
                    if (Dist < BestD) { BestD = Dist; Best = A; }
                }
                if (Best && BestD < 120.0) Pick.Add(Best);
            }
            else Pick.Add((*Found)[0]);
            for (AStaticMeshActor* A : Pick)
            {
                ActorToObject.Add(A, Id);
                ObjectActors.FindOrAdd(Id).Add(A);
            }
        }
    }
    UE_LOG(LogMeridianAI, Display, TEXT("Bound %d level actors to %d objects"), ActorToObject.Num(), ObjectActors.Num());
}

void AMeridianAIDirector::SpawnProps()
{
    // Temporary sandbox objects: spawned at runtime only, never saved into the approved map.
    UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
    UStaticMesh* Cylinder = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
    TMap<FString, UMaterialInterface*> MaterialOf;
    for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
        if (UStaticMesh* M = It->GetStaticMeshComponent()->GetStaticMesh())
            if (!MaterialOf.Contains(M->GetName())) MaterialOf.Add(M->GetName(), It->GetStaticMeshComponent()->GetMaterial(0));
    for (const FAIPropDef& P : Props)
    {
        FActorSpawnParameters Params;
        Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        AStaticMeshActor* A = GetWorld()->SpawnActor<AStaticMeshActor>(P.At, FRotator::ZeroRotator, Params);
        if (!A) continue;
        UStaticMeshComponent* C = A->GetStaticMeshComponent();
        C->SetMobility(EComponentMobility::Movable);
        C->SetStaticMesh(P.Shape == TEXT("cylinder") ? Cylinder : Cube);
        A->SetActorScale3D(P.Size / 100.0);
        if (P.bColor)
        {
            // Plain tinted engine shape material: a neutral prop that cannot be mistaken for an authored asset.
            if (UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial")))
            {
                UMaterialInstanceDynamic* MI = UMaterialInstanceDynamic::Create(Base, A);
                MI->SetVectorParameterValue(TEXT("Color"), P.Color);
                C->SetMaterial(0, MI);
            }
        }
        else if (UMaterialInterface** M = MaterialOf.Find(P.MaterialFrom)) C->SetMaterial(0, *M);
        if (P.bNoInteraction) C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        else
        {
            C->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
            C->SetCollisionResponseToAllChannels(ECR_Ignore);
            C->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
        }
        if (!P.HotspotExtent.IsNearlyZero())
        {
            UBoxComponent* Box = NewObject<UBoxComponent>(A, TEXT("Hotspot"));
            Box->SetupAttachment(A->GetRootComponent());
            Box->SetUsingAbsoluteScale(true);
            Box->SetBoxExtent(P.HotspotExtent);
            Box->SetRelativeLocation(FVector(50.0, 0, 0));   // front face of the unit cube
            Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
            Box->SetCollisionResponseToAllChannels(ECR_Ignore);
            Box->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
            Box->RegisterComponent();
        }
        PropActors.Add(P.Id, A);
        PropHome.Add(P.Id, A->GetActorTransform());
        if (!P.bNoInteraction && Objects.Contains(P.Id))
        {
            ActorToObject.Add(A, P.Id);
            ObjectActors.FindOrAdd(P.Id).Add(A);
        }
    }
}

void AMeridianAIDirector::UpdateProps()
{
    for (const FAIPropDef& P : Props)
    {
        AStaticMeshActor* A = PropActors.FindRef(P.Id).Get();
        if (!A) continue;
        bool bVisible = true;
        for (const FString& T : P.VisibleWhen) bVisible &= Test(T, P.Id);
        FVector Offset = FVector::ZeroVector;
        const FString& Mover = P.Follow.IsEmpty() ? P.Id : P.Follow;
        for (const FAIPropDef& Q : Props)
            if (Q.Id == Mover && HasFlag(Q.Id, TEXT("open"))) Offset = Q.OpenOffset;
        A->SetActorLocation(PropHome[P.Id].GetLocation() + Offset);
        A->SetActorHiddenInGame(!bVisible);
        A->SetActorEnableCollision(bVisible && !P.bNoInteraction);
    }
}

void AMeridianAIDirector::SpawnNpcs()
{
    for (const TPair<FString, FAICharacterDef>& KV : CharacterDefs)
    {
        const FAICharacterDef& D = KV.Value;
        const float Half = D.Height * 0.5f;
        const FTransform T(FRotator(0, D.SpawnYaw, 0), FVector(D.Spawn.X, D.Spawn.Y, Half + 2.f));
        AMeridianNPC* N = GetWorld()->SpawnActorDeferred<AMeridianNPC>(AMeridianNPC::StaticClass(), T, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn);
        if (!N) continue;
        N->CharId = D.Id;
        N->Setup(D);
        N->FinishSpawning(T);
        if (!N->GetController()) N->SpawnDefaultController();
        if (AMeridianNPCController* C = Cast<AMeridianNPCController>(N->GetController())) C->Setup(this, D.Id);
        NpcActors.Add(D.Id, N);
        if (Objects.Contains(D.Id))
        {
            ActorToObject.Add(N, D.Id);
            ObjectActors.FindOrAdd(D.Id).Add(N);
        }
    }
}

AMeridianNPC* AMeridianAIDirector::Npc(const FString& Id) const { return NpcActors.FindRef(Id).Get(); }

TArray<AMeridianNPC*> AMeridianAIDirector::Npcs() const
{
    TArray<AMeridianNPC*> Out;
    for (const auto& KV : NpcActors) if (KV.Value.IsValid()) Out.Add(KV.Value.Get());
    return Out;
}

// ================================================================ state
bool AMeridianAIDirector::HasFlag(const FString& Id, const FString& Flag) const
{
    const TSet<FString>* F = Flags.Find(Id);
    return F && F->Contains(Flag);
}

bool AMeridianAIDirector::Test(const FString& Token, const FString& Self) const
{
    FString T = Token;
    const bool bNot = T.RemoveFromStart(TEXT("!"));
    FString Id = Self, Flag = T;
    T.Split(TEXT("."), &Id, &Flag);
    if (!T.Contains(TEXT("."))) { Id = Self; Flag = T; }
    return HasFlag(Id, Flag) != bNot;
}

void AMeridianAIDirector::SetFlag(const FString& Token, bool bOn)
{
    FString Id, Flag;
    if (!Token.Split(TEXT("."), &Id, &Flag)) return;
    if (bOn) Flags.FindOrAdd(Id).Add(Flag);
    else if (TSet<FString>* F = Flags.Find(Id)) F->Remove(Flag);
}

FString AMeridianAIDirector::StateKey(const FString& Id) const
{
    TArray<FString> Parts;
    if (const TSet<FString>* F = Flags.Find(Id)) { TArray<FString> A = F->Array(); A.Sort(); Parts.Append(A); }
    if (const FAIObjectDef* D = Objects.Find(Id))
        for (const FString& Dep : D->Depends)
            if (const TSet<FString>* F = Flags.Find(Dep))
            {
                TArray<FString> A = F->Array();
                A.Sort();
                for (const FString& S : A) Parts.Add(Dep + TEXT(".") + S);
            }
    return Parts.Num() ? FString::Join(Parts, TEXT("+")) : FString(TEXT("default"));
}

FString AMeridianAIDirector::Signature(const FString& Id, const FString& Verb, FString* OutContext) const
{
    // Only the object's own state and the objects it depends on enter the signature, so unrelated events never
    // invalidate a description, while any change that matters produces a new one.
    const FString Context = FString::Printf(TEXT("v1|%s|%s|%s"), *Id, *Verb, *StateKey(Id));
    if (OutContext) *OutContext = Context;
    const FTCHARToUTF8 U(*Context);
    return FString::Printf(TEXT("%016llx"), static_cast<unsigned long long>(CityHash64(U.Get(), U.Length())));
}

FString AMeridianAIDirector::Display(const FString& Id) const
{
    const FAIObjectDef* D = Objects.Find(Id);
    return D ? D->Name : Id;
}

FVector AMeridianAIDirector::Anchor(const FString& Id) const
{
    if (const TWeakObjectPtr<AMeridianNPC>* N = NpcActors.Find(Id)) if (N->IsValid()) return (*N)->GetActorLocation();
    if (const TArray<TWeakObjectPtr<AActor>>* A = ObjectActors.Find(Id))
        for (const TWeakObjectPtr<AActor>& W : *A)
            if (W.IsValid())
            {
                FVector O, E;
                W->GetActorBounds(false, O, E);
                return O;
            }
    if (const APawn* P = Player()) return P->GetActorLocation();
    return FVector::ZeroVector;
}

FString AMeridianAIDirector::ObjectFromHit(const FHitResult& Hit) const
{
    if (const FString* Id = ActorToObject.Find(Hit.GetActor())) return *Id;
    return FString();
}

TArray<FAIVerbOption> AMeridianAIDirector::VerbsFor(const FString& Id) const
{
    TArray<FAIVerbOption> Out;
    const FAIObjectDef* D = Objects.Find(Id);
    for (const TPair<FString, FString>& V : VerbLabels)
    {
        FAIVerbOption O;
        O.Verb = V.Key;
        O.Label = V.Value;
        O.bEnabled = D && D->Verbs.Contains(V.Key);
        if (O.bEnabled && V.Key == TEXT("usa")) O.bEnabled = Inventory.Num() > 0;
        if (O.bEnabled)
            for (const FAIActionRule& R : Actions)
                if (R.Verb == V.Key && R.Object == Id && R.Item.IsEmpty() && !R.Label.IsEmpty())
                {
                    bool bOk = true;
                    for (const FString& T : R.If) bOk &= Test(T, Id);
                    if (bOk) { O.Label = R.Label; break; }
                }
        Out.Add(O);
    }
    return Out;
}

// ================================================================ player actions
void AMeridianAIDirector::PlayerVerb(const FString& Verb, const FString& Id, const FString& Item)
{
    const double T0 = Now();
    const FAIObjectDef* D = Objects.Find(Id);
    if (!D) return;
    const APawn* P = Player();
    const bool bHeld = Inventory.Contains(Id);
    if (!bHeld && P && D->Character.IsEmpty() && FVector::Dist(P->GetActorLocation(), Anchor(Id)) > Reach)
    {
        ShowLine(FString(), Refusals.FindRef(TEXT("far")), EAISource::Pregenerated, true);
        return;
    }
    if (Verb == TEXT("parla"))
    {
        if (!D->Character.IsEmpty()) BeginConversation(D->Character);
        else ShowLine(FString(), Refusals.FindRef(TEXT("parla")), EAISource::Pregenerated, true);
        return;
    }
    if (PerceptionVerbs.Contains(Verb))
    {
        FAIEvent& E = Record(TEXT("action"), TEXT("player"), FString::Printf(TEXT("%s: %s"), *VerbLabels.FindRef(Verb), *D->Name));
        E.Verb = Verb;
        E.Object = Id;
        E.Where = Anchor(Id);
        Describe(Id, Verb, T0, FString());
        return;
    }
    const FAIActionRule* Rule = nullptr;
    for (const FAIActionRule& R : Actions)
    {
        if (R.Verb != Verb || R.Object != Id || R.Item != Item) continue;
        bool bOk = true;
        for (const FString& T : R.If) bOk &= Test(T, Id);
        if (bOk) { Rule = &R; break; }
    }
    if (!Rule)
    {
        const FString Text = (Verb == TEXT("usa") && Item.IsEmpty()) ? Refusals.FindRef(TEXT("noitem")) : Refusals.FindRef(Verb);
        ShowLine(FString(), Text, EAISource::Pregenerated, true);
        FAIEvent& E = Record(TEXT("action_refused"), TEXT("player"), Text);
        E.Verb = Verb;
        E.Object = Id;
        E.Item = Item;
        return;
    }
    for (const FString& T : Rule->Set) SetFlag(T, true);
    for (const FString& T : Rule->Clear) SetFlag(T, false);
    if (!Rule->Give.IsEmpty()) Inventory.AddUnique(Rule->Give);
    if (!Rule->Take.IsEmpty()) Inventory.Remove(Rule->Take);
    UpdateProps();
    MarkDirty();

    TArray<FString> Heard;
    const FVector Where = Anchor(Id);
    const TArray<FString> Seen = WitnessesOfPlayer(Rule->Noise, Where, Heard);
    FAIEvent& E = Record(TEXT("action"), TEXT("player"), Rule->Text);
    E.Verb = Verb;
    E.Object = Id;
    E.Item = Item;
    E.Public = Rule->Public;
    E.Witnesses = Seen;
    E.bSuspicious = Rule->bSuspicious;
    E.Extra = Rule->Event;
    E.Where = Where;
    E.Source = AISourceName(EAISource::Pregenerated);
    const FAIEvent Copy = E;
    FAIEvent& Change = Record(TEXT("object_change"), TEXT("director"), FString::Printf(TEXT("%s -> %s"), *Id, *StateKey(Id)));
    Change.Object = Id;
    if (!Item.IsEmpty()) Record(TEXT("object_change"), TEXT("director"), FString::Printf(TEXT("%s -> %s"), *Item, *StateKey(Item))).Object = Item;

    ShowLine(FString(), Rule->Text, EAISource::Pregenerated, true);
    FAIMetric M;
    M.Kind = TEXT("action");
    M.Agent = TEXT("director");
    M.Source = AISourceName(EAISource::Pregenerated);
    M.TotalMs = (Now() - T0) * 1000.0;
    M.Note = Rule->Event;
    AddMetric(M);
    Broadcast(Copy, Heard);
    if (!Rule->Then.IsEmpty()) Describe(Rule->Give.IsEmpty() ? Id : Rule->Give, Rule->Then, Now(), FString());
}

void AMeridianAIDirector::Describe(const FString& Id, const FString& Verb, double T0, const FString& Prefix)
{
    const FAIObjectDef* D = Objects.Find(Id);
    if (!D) return;
    FString Context;
    const FString Sig = Signature(Id, Verb, &Context);
    const FString Key = Verb + TEXT("|") + StateKey(Id);
    FAIMetric M;
    M.Kind = TEXT("scene");
    M.Agent = TEXT("scene");
    M.Sig = Sig;
    M.Model = ModelLabel;
    M.Fps = SmoothedFps;
    auto Done = [&](const FString& Text, EAISource Source)
    {
        M.Source = AISourceName(Source);
        M.TotalMs = (Now() - T0) * 1000.0;
        M.Text = Text;
        AddMetric(M);
        ShowLine(FString(), Text, Source, true);
        FAIEvent& E = Record(TEXT("description"), TEXT("scene"), Text);
        E.Verb = Verb;
        E.Object = Id;
        E.Source = AISourceName(Source);
        E.Sig = Sig;
        E.Extra = Context;
    };
    if (!bForceLive)
    {
        if (const FString* Pre = D->Pregenerated.Find(Key)) { ++Stats.Pregen; Done(*Pre, EAISource::Pregenerated); return; }
        if (FAICacheEntry* C = Cache.Find(Sig))
        {
            const bool bFirstPrefetch = C->Source == TEXT("PREFETCH") && !C->bUsed;
            C->bUsed = true;
            if (bFirstPrefetch) ++Stats.PrefetchHits; else ++Stats.CacheHits;
            MarkDirty();
            Done(C->Text, bFirstPrefetch ? EAISource::Prefetch : EAISource::Cache);
            return;
        }
        ++Stats.CacheMisses;
    }
    const ELLMState S = Client ? Client->GetState() : ELLMState::Disabled;
    if (S == ELLMState::Ready || S == ELLMState::Loading)
    {
        SubmitScene(Id, Verb, false, Prefix);
        return;
    }
    const FString Text = ComposeFallback(Id, Verb);
    FAICacheEntry& C = Cache.Add(Sig);
    C.Text = Text;
    C.Context = Context;
    C.Source = AISourceName(EAISource::Fallback);
    C.Model = ModelLabel;
    C.Created = FDateTime::Now().ToIso8601();
    C.bUsed = true;
    ++Stats.Fallback;
    MarkDirty();
    Done(Text, EAISource::Fallback);
}

TArray<FString> AMeridianAIDirector::PerceivableFacts(const FString& Id, const FString& Verb) const
{
    TArray<FString> Out;
    if (const FAIObjectDef* D = Objects.Find(Id))
        for (const FAIFactRule& R : D->Facts)
        {
            if (R.Verb != Verb) continue;
            bool bOk = true;
            for (const FString& T : R.When) bOk &= Test(T, Id);
            if (bOk) Out.Append(R.Add);
        }
    return Out;
}

FString AMeridianAIDirector::ComposeFallback(const FString& Id, const FString& Verb) const
{
    // Deterministic text built only from the perceivable facts: used when no model is available or an output is rejected.
    TArray<FString> F = PerceivableFacts(Id, Verb);
    if (!F.Num()) return TEXT("Niente di particolare.");
    for (FString& S : F) S = Capitalize(S.TrimStartAndEnd()) + TEXT(".");
    return FString::Join(F, TEXT(" "));
}

void AMeridianAIDirector::BuildScenePrompt(const FString& Id, const FString& Verb, FString& OutSystem, FString& OutUser, TArray<FString>& OutForbidden) const
{
    const FAIObjectDef* D = Objects.Find(Id);
    const TArray<FString> F = PerceivableFacts(Id, Verb);
    OutSystem = FString::Printf(TEXT("Sei l'Agente di Scena di un gioco investigativo in prima persona. %s\n")
        TEXT("Descrivi soltanto ciò che il detective percepisce con l'azione indicata, usando esclusivamente i fatti elencati.\n")
        TEXT("Regole:\n- Italiano sobrio e letterario, adatto al 1905; se serve usa la seconda persona singolare (noti, senti).\n")
        TEXT("- Da una a tre frasi, al massimo 55 parole.\n")
        TEXT("- Non aggiungere oggetti, persone, odori, suoni o dettagli che non sono nei fatti.\n")
        TEXT("- Non fare deduzioni né ipotesi e non spiegare che cosa significano i dettagli.\n")
        TEXT("- Nessun titolo, elenco o premessa: solo la descrizione."), *Setting);
    FString List;
    for (const FString& S : F) List += TEXT("- ") + S + TEXT("\n");
    OutUser = FString::Printf(TEXT("Azione: %s\nOggetto: %s\nFatti percepibili:\n%sDescrizione:"), *VerbLabels.FindRef(Verb), D ? *D->Prompt : *Id, *List);
    const FString All = FString::Join(F, TEXT(" ")) + TEXT(" ") + (D ? D->Prompt : FString());
    for (const FString& T : ClueTerms) if (!ContainsWord(All, T)) OutForbidden.Add(T);
}

int32 AMeridianAIDirector::SubmitScene(const FString& Id, const FString& Verb, bool bPrefetch, const FString& Prefix)
{
    if (!Client) return 0;
    const TSharedPtr<FJsonObject> Gen = Config->GetObjectField(TEXT("generation"));
    FPending P;
    P.Kind = bPrefetch ? TEXT("prefetch") : TEXT("scene");
    P.Agent = TEXT("scene");
    P.Obj = Id;
    P.Verb = Verb;
    P.Sig = Signature(Id, Verb, &P.Context);
    P.bPrefetch = bPrefetch;
    P.bNarration = true;
    P.Start = Now();
    P.Fallback = ComposeFallback(Id, Verb);
    P.Fps = SmoothedFps;
    FLLMRequest R;
    BuildScenePrompt(Id, Verb, R.System, R.User, P.Forbidden);
    R.Priority = bPrefetch ? ELLMPriority::Prefetch : ELLMPriority::Urgent;
    R.MaxTokens = static_cast<int32>(MeridianJson::Num(Gen, TEXT("scene_max_tokens"), 110));
    R.Temperature = static_cast<float>(MeridianJson::Num(Gen, TEXT("temperature"), 0.6));
    R.TopP = static_cast<float>(MeridianJson::Num(Gen, TEXT("top_p"), 0.85));
    R.TopK = static_cast<int32>(MeridianJson::Num(Gen, TEXT("top_k"), 20));
    R.Seed = BaseSeed; // per session (AIConfig seed -1) or -MeridianSeed=
    R.PresencePenalty = static_cast<float>(MeridianJson::Num(Gen, TEXT("presence_penalty"), 0.0));
    const int32 Id2 = Client->Submit(R);
    if (bPrefetch) { PrefetchInFlight.Add(P.Sig); ++Stats.PrefetchSubmitted; }
    else ShowLine(FString(), TEXT("…"), EAISource::LiveLLM, true, Id2);
    Pending.Add(Id2, P);
    return Id2;
}

// ================================================================ conversations and characters
void AMeridianAIDirector::BeginConversation(const FString& CharId)
{
    if (!CharacterDefs.Contains(CharId)) return;
    Talking = CharId;
    if (AMeridianNPC* N = Npc(CharId)) if (AMeridianNPCController* C = Cast<AMeridianNPCController>(N->GetController())) C->BeginListen();
    Record(TEXT("dialogue_start"), TEXT("player"), FString::Printf(TEXT("Il detective parla con %s"), *CharacterDefs[CharId].Name)).Object = CharId;
    PerformGreeting(CharId);
}

void AMeridianAIDirector::EndConversation()
{
    if (Talking.IsEmpty()) return;
    if (AMeridianNPC* N = Npc(Talking)) if (AMeridianNPCController* C = Cast<AMeridianNPCController>(N->GetController())) C->EndListen();
    { TMap<FString, float> F; F.Add(TEXT("conversation_end"), 1.f); VoiceCue(Talking, TEXT("FAREWELL"), F); }
    Record(TEXT("dialogue_end"), TEXT("player"), FString::Printf(TEXT("Fine del colloquio con %s"), *CharacterDefs[Talking].Name)).Object = Talking;
    Talking.Reset();
    MarkDirty();
}

void AMeridianAIDirector::ApplyQuestionTone(const FString& CharId, const FString& Question)
{
    FAICharacterState* S = Characters.Find(CharId);
    if (!S) return;
    const FString Q = Question.ToLower();   // kindness, threats and insults: see ApplyIntent (Conversation.json)

    const FAICharacterDef* D = CharacterDefs.Find(CharId);
    if (D)
    {
        // Insisting: two questions in a row on a secret it still protects wear the character down.
        auto TouchesSecret = [this, D, S](const FString& Text)
        {
            for (const FString& FId : D->Secrets)
            {
                const FAIFact* F = Facts.Find(FId);
                if (!F || !S->Known.Contains(FId) || S->Conveyed.Contains(FId)) continue;
                for (const FString& T : F->Topics) if (Text.Contains(T.ToLower())) return true;
            }
            return false;
        };
        FString PrevQ;
        for (int32 i = S->Memory.Num() - 1; i >= 0; --i)
            if (S->Memory[i].StartsWith(TEXT("Detective: "))) { PrevQ = S->Memory[i].Mid(11).ToLower(); break; }
        if (TouchesSecret(Q) && !PrevQ.IsEmpty() && TouchesSecret(PrevQ))
        {
            S->Suspicion = FMath::Min(S->Suspicion + 1, 3);
            Record(TEXT("pressure"), CharId, FString::Printf(TEXT("Il detective insiste su un segreto di %s (sospetto %d)"), *D->Short, S->Suspicion));
        }
        // Confrontation with evidence the detective really has (a testimony actually told, an item actually held).
        for (const FAIPressure& Pr : D->Pressure)
        {
            bool bFired = false;
            for (const FAIEvent& E : Events) if (E.Actor == CharId && E.Extra == Pr.Event) { bFired = true; break; }
            if (bFired) continue;
            if (!Pr.RequiresConveyed.IsEmpty() && !PlayerKnows(Pr.RequiresConveyed)) continue;
            if (!Pr.RequiresItem.IsEmpty() && !Inventory.Contains(Pr.RequiresItem)) continue;
            bool bHit = false;
            for (const FString& T : Pr.Terms) if (Q.Contains(T.ToLower())) { bHit = true; break; }
            if (!bHit) continue;
            S->Suspicion = FMath::Min(S->Suspicion + Pr.Suspicion, 3);
            FAIEvent& E = Record(TEXT("confrontation"), CharId, FString::Printf(TEXT("Il detective mette %s davanti a una prova (%s)"), *D->Short, *Pr.Event));
            E.Extra = Pr.Event;
        }
    }
    UpdateEmotion(CharId);
}

bool AMeridianAIDirector::PlayerKnows(const FString& FactId) const
{
    for (const auto& KV : Characters) if (KV.Value.Conveyed.Contains(FactId)) return true;
    return false;
}

FString AMeridianAIDirector::NormalizeSentence(const FString& In)
{
    FString Out;
    bool bSpace = false;
    for (TCHAR C : In.ToLower())
    {
        if (FChar::IsAlnum(C)) { Out.AppendChar(C); bSpace = false; }
        else if (!bSpace && !Out.IsEmpty()) { Out.AppendChar(TEXT(' ')); bSpace = true; }
    }
    return Out.TrimEnd();
}

TArray<FString> AMeridianAIDirector::SplitSentences(const FString& Text)
{
    TArray<FString> Out;
    FString Cur;
    for (TCHAR C : Text)
    {
        Cur.AppendChar(C);
        if (C == TEXT('.') || C == TEXT('!') || C == TEXT('?') || C == TEXT('…'))
        {
            const FString N = NormalizeSentence(Cur);
            if (!N.IsEmpty() && N != TEXT("mr") && N != TEXT("dr") && !N.EndsWith(TEXT(" mr")) && !N.EndsWith(TEXT(" dr"))) { Out.Add(N); Cur.Reset(); }
        }
    }
    const FString N = NormalizeSentence(Cur);
    if (!N.IsEmpty()) Out.Add(N);
    return Out;
}

bool AMeridianAIDirector::IsRepeat(const FString& Sentence, const TArray<FString>& Previous)
{
    // Short courtesies ("Sì, signore.") may recur; longer sentences may not, nor may stock openings.
    const FString N = NormalizeSentence(Sentence);
    TArray<FString> W;
    N.ParseIntoArray(W, TEXT(" "));
    if (W.Num() < 4) return false;
    const TSet<FString> Set(W);
    for (const FString& P : Previous)
    {
        if (P == N) return true;
        TArray<FString> PW;
        P.ParseIntoArray(PW, TEXT(" "));
        if (PW.Num() < 4) continue;
        const TSet<FString> PSet(PW);
        const int32 Inter = Set.Intersect(PSet).Num();
        const int32 Union = Set.Union(PSet).Num();
        if (Union > 0 && static_cast<float>(Inter) / Union >= 0.6f) return true;
        if (W.Num() >= 5 && PW.Num() >= 5 && W[0] == PW[0] && W[1] == PW[1] && W[2] == PW[2] && W[3] == PW[3]) return true;
    }
    return false;
}

double AMeridianAIDirector::RepetitionNum(const TCHAR* Key, double Def) const
{
    // Conversation.json "repetition" block, overridable per generation experiment (AIConfig experiments.<name>.repetition).
    if (!GenExperiment.IsEmpty() && Config.IsValid())
    {
        const TSharedPtr<FJsonObject>* Ex = nullptr; const TSharedPtr<FJsonObject>* E = nullptr; const TSharedPtr<FJsonObject>* R = nullptr;
        if (Config->TryGetObjectField(TEXT("experiments"), Ex) && (*Ex)->TryGetObjectField(GenExperiment, E) && (*E)->TryGetObjectField(TEXT("repetition"), R) && (*R)->HasField(Key))
            return (*R)->GetNumberField(Key);
    }
    const TSharedPtr<FJsonObject>* R = nullptr;
    if (ConvData.IsValid() && ConvData->TryGetObjectField(TEXT("repetition"), R) && (*R)->HasField(Key)) return (*R)->GetNumberField(Key);
    return Def;
}

bool AMeridianAIDirector::IsRepeatLine(const FString& Sentence, const TArray<FString>& Previous) const
{
    if (RepetitionNum(TEXT("content_mode"), 0) < 0.5) return IsRepeat(Sentence, Previous);
    // VIII-0C: in a long interrogation, short denials share their function words ("non credo di aver ...") without
    // being the same statement. Compare content words, against recent sentences only; identical sentences anywhere.
    static const TSet<FString> Stop = { TEXT("non"), TEXT("che"), TEXT("di"), TEXT("del"), TEXT("della"), TEXT("dei"), TEXT("delle"), TEXT("il"), TEXT("lo"), TEXT("la"),
        TEXT("le"), TEXT("gli"), TEXT("un"), TEXT("una"), TEXT("uno"), TEXT("in"), TEXT("con"), TEXT("su"), TEXT("per"), TEXT("tra"), TEXT("fra"), TEXT("e"), TEXT("o"),
        TEXT("ma"), TEXT("mi"), TEXT("ti"), TEXT("si"), TEXT("ci"), TEXT("vi"), TEXT("ne"), TEXT("ho"), TEXT("ha"), TEXT("hanno"), TEXT("sono"), TEXT("era"), TEXT("al"),
        TEXT("alla"), TEXT("nel"), TEXT("nella"), TEXT("come"), TEXT("più"), TEXT("se"), TEXT("anche"), TEXT("già"), TEXT("poi"), TEXT("solo"), TEXT("mai"), TEXT("così"),
        TEXT("questo"), TEXT("questa"), TEXT("quello"), TEXT("quella"), TEXT("io"), TEXT("voi"), TEXT("lui"), TEXT("lei"), TEXT("signore"), TEXT("sì"), TEXT("no"),
        TEXT("credo"), TEXT("so"), TEXT("aver"), TEXT("avere"), TEXT("essere"), TEXT("nulla"), TEXT("niente"), TEXT("molto"), TEXT("sempre"), TEXT("certo") };
    const FString N = NormalizeSentence(Sentence);
    TArray<FString> W;
    N.ParseIntoArray(W, TEXT(" "));
    if (W.Num() < 4) return false;
    TSet<FString> C;
    for (const FString& X : W) if (X.Len() > 2 && !Stop.Contains(X)) C.Add(X);
    const int32 Window = static_cast<int32>(RepetitionNum(TEXT("window"), 24));
    const int32 OpenWindow = static_cast<int32>(RepetitionNum(TEXT("opening_window"), 8));
    const float Jac = static_cast<float>(RepetitionNum(TEXT("jaccard"), 0.6));
    const int32 MinContent = static_cast<int32>(RepetitionNum(TEXT("min_content_words"), 3));
    for (int32 i = Previous.Num() - 1; i >= 0; --i)
    {
        const FString& P = Previous[i];
        if (P == N) return true;
        const int32 Age = Previous.Num() - 1 - i;
        if (Age >= Window) continue;
        TArray<FString> PW;
        P.ParseIntoArray(PW, TEXT(" "));
        if (Age < OpenWindow && W.Num() >= 6 && PW.Num() >= 6 && W[0] == PW[0] && W[1] == PW[1] && W[2] == PW[2] && W[3] == PW[3]) return true;
        if (C.Num() < MinContent) continue;
        TSet<FString> PC;
        for (const FString& X : PW) if (X.Len() > 2 && !Stop.Contains(X)) PC.Add(X);
        if (PC.Num() < MinContent) continue;
        const int32 Inter = C.Intersect(PC).Num(), Union = C.Union(PC).Num();
        if (Union > 0 && static_cast<float>(Inter) / Union >= Jac) return true;
    }
    return false;
}

TArray<FString> AMeridianAIDirector::SpokenSentences(const FString& CharId) const
{
    TArray<FString> Out;
    for (const FAIEvent& E : Events)
        if (E.Actor == CharId && (E.Type == TEXT("dialogue_a") || E.Type == TEXT("testimony") || E.Type == TEXT("npc_speech")))
            Out.Append(SplitSentences(E.Text));
    return Out;
}

void AMeridianAIDirector::UpdateEmotion(const FString& CharId)
{
    FAICharacterState* S = Characters.Find(CharId);
    const FAICharacterDef* D = CharacterDefs.Find(CharId);
    if (!S || !D) return;
    bool bShown = false;
    for (const FAIEvent& E : Events) if (E.Extra == TEXT("letter_shown_to_") + CharId || E.Extra == TEXT("letter_quoted_to_") + CharId) bShown = true;
    if (CharId == TEXT("arthur"))
    {
        static const TCHAR* Levels[] = { TEXT("composto"), TEXT("guardingo"), TEXT("allarmato"), TEXT("agitato, a stento controllato") };
        S->Emotion = bShown ? TEXT("scosso, messo alle strette") : Levels[FMath::Clamp(S->Suspicion, 0, 3)];
    }
    else
        S->Emotion = S->Trust >= 2 ? TEXT("più tranquilla, si fida del detective") : (S->Suspicion >= 1 ? TEXT("inquieta") : D->Emotion);
    S->Relationship = S->Trust <= -1 ? TEXT("ostile e chiuso") : (S->Trust >= 2 ? TEXT("ben disposto") : D->Relationship);
}

bool AMeridianAIDirector::Authorized(const FString& CharId, const FAIReveal& R, const FString& Question) const
{
    if (!R.Event.IsEmpty()) for (const FAIEvent& E : Events) if (E.Extra == R.Event) return true;
    const FString Q = Question.ToLower();
    for (const FString& T : R.Topics) if (!Q.IsEmpty() && Q.Contains(T.ToLower())) return true;
    const FAICharacterState* S = Characters.Find(CharId);
    if (S && R.SuspicionMin < 1000 && S->Suspicion >= R.SuspicionMin) return true;
    return S && R.TrustMin < 1000 && S->Trust >= R.TrustMin;
}

int32 AMeridianAIDirector::NpcSpeak(const FString& CharId, const FString& Situation)
{
    const FAICharacterDef* D = CharacterDefs.Find(CharId);
    if (!D) return 0;
    const FString SitText = D->Situations.FindRef(Situation);
    const FString Authored = D->Lines.FindRef(Situation);
    const ELLMState St = Client ? Client->GetState() : ELLMState::Disabled;
    TArray<FString> Hear;
    if (AMeridianNPC* N = Npc(CharId))
        for (const auto& KV : NpcActors)
            if (KV.Key != CharId && KV.Value.IsValid() && FVector::Dist(KV.Value->GetActorLocation(), N->GetActorLocation()) < 600.f) Hear.Add(KV.Key);
    if (St != ELLMState::Ready || SitText.IsEmpty())
    {
        ShowLine(D->Name, Authored, EAISource::Fallback, false);
        if (FAICharacterState* SS = Characters.Find(CharId)) SS->Memory.Add(D->Short + TEXT(": ") + Authored);
        FAIEvent& E = Record(TEXT("npc_speech"), CharId, Authored);
        E.Source = AISourceName(EAISource::Fallback);
        E.Extra = Situation;
        E.Witnesses = Hear;
        E.Public = FString::Printf(TEXT("%s ha detto: «%s»"), *D->Short, *Authored);
        ++Stats.Fallback;
        FAIMetric M;
        M.Kind = TEXT("reaction");
        M.Agent = CharId;
        M.Source = E.Source;
        M.TotalMs = 0.0;
        M.Note = Situation;
        M.Text = Authored;
        AddMetric(M);
        return 0;
    }
    const TSharedPtr<FJsonObject> Gen = Config->GetObjectField(TEXT("generation"));
    FPending P;
    P.Kind = TEXT("reaction");
    P.Agent = CharId;
    P.Speaker = D->Name;
    P.Situation = Situation;
    P.Fallback = Authored;
    P.Start = Now();
    P.Fps = SmoothedFps;
    FString Sys, Usr;
    BuildCharacterPrompt(CharId, FString(), SitText, Sys, Usr, P.Forbidden, P.bDeception);
    P.Previous = SpokenSentences(CharId);
    P.Profile = TEXT("reaction");
    FLLMRequest R = MakeRequest(TEXT("reaction"), Sys, Usr, static_cast<int32>(MeridianJson::Num(Gen, TEXT("reaction_max_tokens"), 60)));
    const int32 Id = Client->Submit(R);
    ShowLine(D->Name, TEXT("…"), EAISource::LiveLLM, false, Id);
    Pending.Add(Id, P);
    return Id;
}

bool AMeridianAIDirector::IsSpeaking(const FString& CharId) const
{
    for (const auto& KV : Pending) if (KV.Value.Agent == CharId) return true;
    return false;
}

void AMeridianAIDirector::NpcNotice(const FString& CharId, const FString& What, const FString& Extra)
{
    FAIEvent& E = Record(TEXT("perception"), CharId, What);
    E.Public = What;
    E.Extra = Extra;
    E.Witnesses = { CharId };
    MarkDirty();
}

ENpcAction AMeridianAIDirector::NpcAction(const FString& CharId, const FString& Action)
{
    AMeridianNPC* N = Npc(CharId);
    FAICharacterState* S = Characters.Find(CharId);
    if (!N || !S) return ENpcAction::Refused;
    const float Dist = FVector::Dist2D(N->GetActorLocation(), Anchor(TEXT("drawer")));
    const APawn* P = Player();
    TArray<FString> PlayerSees;
    if (P && FVector::Dist(P->GetActorLocation(), N->GetActorLocation()) < 1500.f) PlayerSees.Add(TEXT("player"));
    if (Action == TEXT("close_drawer"))
    {
        // Allowed action only: close the drawer when standing at it. Nobody can take what the detective holds.
        if (!HasFlag(TEXT("drawer"), TEXT("open")) || Dist > 170.f)
        {
            Record(TEXT("npc_action_refused"), CharId, FString::Printf(TEXT("close_drawer rifiutata (aperto=%d, distanza %.0f cm)"), HasFlag(TEXT("drawer"), TEXT("open")), Dist));
            return ENpcAction::Refused;
        }
        SetFlag(TEXT("drawer.open"), false);
        UpdateProps();
        MarkDirty();
        FAIEvent& E = Record(TEXT("npc_action"), CharId, FString::Printf(TEXT("%s richiude il cassetto della scrivania."), *CharacterDefs[CharId].Short));
        E.Object = TEXT("drawer");
        E.Extra = TEXT("close_drawer");
        E.Witnesses = PlayerSees;
        E.Witnesses.Add(CharId);
        Record(TEXT("object_change"), TEXT("director"), FString::Printf(TEXT("drawer -> %s"), *StateKey(TEXT("drawer")))).Object = TEXT("drawer");
        return ENpcAction::Done;
    }
    if (Action == TEXT("check_drawer"))
    {
        if (Dist > 170.f)
        {
            Record(TEXT("npc_action_refused"), CharId, FString::Printf(TEXT("check_drawer rifiutata (distanza %.0f cm)"), Dist));
            return ENpcAction::Refused;
        }
        const bool bWasOpen = HasFlag(TEXT("drawer"), TEXT("open"));
        const bool bLetter = HasFlag(TEXT("letter"), TEXT("in_drawer"));
        FAIEvent& E = Record(TEXT("npc_action"), CharId, FString::Printf(TEXT("%s controlla il cassetto della scrivania."), *CharacterDefs[CharId].Short));
        E.Object = TEXT("drawer");
        E.Extra = TEXT("check_drawer");
        E.Witnesses = PlayerSees;
        if (bWasOpen)
        {
            SetFlag(TEXT("drawer.open"), false);
            UpdateProps();
            MarkDirty();
            Record(TEXT("object_change"), TEXT("director"), TEXT("drawer -> chiuso da Arthur")).Object = TEXT("drawer");
            S->Suspicion = FMath::Max(S->Suspicion, 1);
        }
        if (!bLetter)
        {
            if (!S->Known.Contains(TEXT("dyn:letter_missing")))
            {
                S->Known.Add(TEXT("dyn:letter_missing"));
                FAIEvent& K = Record(TEXT("knowledge"), CharId, TEXT("Arthur scopre che la lettera non è più nel cassetto."));
                K.Witnesses = { CharId };
                K.Public = TEXT("Hai scoperto che la lettera nascosta nel cassetto è sparita.");
                K.Facts = { TEXT("dyn:letter_missing") };
                K.Extra = TEXT("letter_missing");
            }
            S->Suspicion = 3;
            UpdateEmotion(CharId);
            MarkDirty();
            return ENpcAction::LetterMissing;
        }
        UpdateEmotion(CharId);
        return bWasOpen ? ENpcAction::DrawerWasOpen : ENpcAction::LetterPresent;
    }
    return ENpcAction::Refused;
}

void AMeridianAIDirector::NpcInform(const FString& From, const FString& To, const FString& What)
{
    const FAICharacterDef* F = CharacterDefs.Find(From);
    FAICharacterState* T = Characters.Find(To);
    if (!F || !T) return;
    FAIEvent& E = Record(TEXT("inform"), From, What);
    E.Object = To;
    E.Witnesses = { From, To };
    E.Public = FString::Printf(TEXT("%s ti ha riferito: %s"), *F->Short, *What);
    const FString Fact = TEXT("dyn:informed:") + From;
    T->Known.Add(Fact);
    E.Facts = { Fact };
    T->Suspicion = FMath::Min(T->Suspicion + 1, 3);
    UpdateEmotion(To);
    MarkDirty();
    if (AMeridianNPC* N = Npc(To)) if (AMeridianNPCController* C = Cast<AMeridianNPCController>(N->GetController())) C->OnInformed(What);
}

void AMeridianAIDirector::NpcDecision(const FString& CharId, const FString& Mode, const FString& Reason, const FString& Goal)
{
    FAICharacterState* S = Characters.Find(CharId);
    if (!S) return;
    const bool bChanged = S->Mode != Mode;
    S->Mode = Mode;
    if (!Goal.IsEmpty()) S->Goal = Goal;
    if (bChanged)
    {
        FAIEvent& E = Record(TEXT("decision"), CharId, Reason);
        E.Extra = Mode;
    }
}

// ================================================================ LLM results
FString AMeridianAIDirector::Clean(const FString& In) const
{
    FString S = In;
    int32 Think = S.Find(TEXT("<think>"));
    while (Think != INDEX_NONE)
    {
        const int32 End = S.Find(TEXT("</think>"), ESearchCase::IgnoreCase, ESearchDir::FromStart, Think);
        if (End == INDEX_NONE) { S.LeftInline(Think); break; }
        S.RemoveAt(Think, End + 8 - Think);
        Think = S.Find(TEXT("<think>"));
    }
    S.ReplaceInline(TEXT("*"), TEXT(""));
    S.ReplaceInline(TEXT("\""), TEXT(""));
    S.ReplaceInline(TEXT("“"), TEXT(""));
    S.ReplaceInline(TEXT("”"), TEXT(""));
    S.ReplaceInline(TEXT("\r"), TEXT(" "));
    S.ReplaceInline(TEXT("\n"), TEXT(" "));
    S.ReplaceInline(TEXT("\t"), TEXT(" "));
    while (S.ReplaceInline(TEXT("  "), TEXT(" "))) {}
    S.TrimStartInline();
    for (const auto& KV : CharacterDefs)
        for (const FString& Label : { KV.Value.Name + TEXT(":"), KV.Value.Short + TEXT(":") })
            if (S.StartsWith(Label)) { S.RightChopInline(Label.Len()); S.TrimStartInline(); }
    return S;
}

bool AMeridianAIDirector::Violates(const FString& Sentence, const FPending& P, FString& OutTerm) const
{
    for (const FString& T : P.Forbidden) if (ContainsWord(Sentence, T)) { OutTerm = T; return true; }
    return false;
}

void AMeridianAIDirector::FlushSentences(int32 Id, FPending& P, bool bFinal)
{
    // Text is released sentence by sentence, each one validated first: a rejected sentence never reaches the screen.
    bool bClosed = true;
    const FString All = Clean(P.bJson ? ExtractJsonString(P.Accum, TEXT("reply"), bClosed) : P.Accum);
    if (P.bJson && bClosed) bFinal = true;   // the spoken part is complete even if the claims are still coming
    int32 From = P.Consumed;
    while (From < All.Len() && !P.bBlocked)
    {
        int32 End = INDEX_NONE;
        for (int32 i = From; i < All.Len(); ++i)
        {
            const TCHAR Ch = All[i];
            if (Ch != TEXT('.') && Ch != TEXT('!') && Ch != TEXT('?') && Ch != TEXT('…')) continue;
            int32 j = i + 1;
            while (j < All.Len() && (All[j] == TEXT('.') || All[j] == TEXT('!') || All[j] == TEXT('?') || All[j] == TEXT('»') || All[j] == TEXT(')') || All[j] == TEXT('\''))) ++j;
            if (j >= All.Len()) { if (bFinal) End = j; break; }
            if (!FChar::IsWhitespace(All[j])) continue;
            // Abbreviations such as "Mr." or "Dr." do not end a sentence.
            int32 w = i - 1;
            while (w >= From && FChar::IsAlpha(All[w])) --w;
            const FString Word = All.Mid(w + 1, i - w - 1);
            if (Word == TEXT("Mr") || Word == TEXT("Mrs") || Word == TEXT("Dr") || Word == TEXT("St") || (Word.Len() == 1 && FChar::IsUpper(Word[0]))) continue;
            End = j;
            break;
        }
        if (End == INDEX_NONE)
        {
            if (!bFinal) break;
            End = All.Len();
        }
        const FString Sentence = All.Mid(From, End - From);
        FString Term;
        if (Violates(Sentence, P, Term))
        {
            P.bBlocked = true;
            P.Validation = (P.Agent == TEXT("scene") ? TEXT("invented:") : TEXT("leak:")) + Term;
            if (P.Agent == TEXT("scene")) ++Stats.InventedBlocked; else ++Stats.LeaksBlocked;
            if (Client) Client->Cancel(Id);
            UE_LOG(LogMeridianAI, Warning, TEXT("Request %d (%s) blocked on '%s': %s"), Id, *P.Agent, *Term, *Sentence);
            break;
        }
        From = End;
        P.Consumed = End;
        if (!P.Previous.IsEmpty() && (P.Agent == TEXT("scene") ? IsRepeat(Sentence, P.Previous) : IsRepeatLine(Sentence, P.Previous)))
        {
            ++P.Repeats;
            ++Stats.RepeatsDropped;
            continue;   // a sentence this character has already said is not shown again
        }
        if (P.Agent != TEXT("scene") && !P.Previous.IsEmpty())
        {
            // Stock formulas ("la mia coscienza", "non so niente", "mi scuso") may be said once, not as a habit.
            const FString NS = NormalizeSentence(Sentence);
            bool bStock = false;
            for (const FString& Ph : MeridianJson::Strings(ConvData, TEXT("stock_phrases")))
            {
                const FString NP = NormalizeSentence(Ph);
                if (NP.IsEmpty() || !NS.Contains(NP)) continue;
                for (const FString& Prev : P.Previous) if (Prev.Contains(NP)) { bStock = true; break; }
                if (bStock) break;
            }
            if (bStock) { ++P.Repeats; ++Stats.RepeatsDropped; ++P.Stock; continue; }
        }
        P.Shown += Sentence;
        if (P.FirstSentenceMs < 0 && !P.Shown.TrimStartAndEnd().IsEmpty()) P.FirstSentenceMs = (Now() - P.Start) * 1000.0;
    }
    if (P.bPrefetch || !P.Forced.IsEmpty()) return;   // a forced confession is shown only once it has been checked
    for (FAILine& L : Lines)
        if (L.Request == Id)
        {
            const FString Visible = P.Shown.TrimStartAndEnd();
            if (!Visible.IsEmpty()) L.Text = Visible;
            L.Until = Now() + 6.0 + Visible.Len() * 0.045;
        }
}

void AMeridianAIDirector::HandleLLM(const FLLMEvent& E)
{
    if (FString* Side = SideAccum.Find(E.Id))
    {
        if (E.Type == ELLMEventType::Delta) *Side += E.Text;
        else SideDone.Add(E.Id);
        return;
    }
    FPending* P = Pending.Find(E.Id);
    if (!P) return;
    if (E.Type == ELLMEventType::Delta)
    {
        P->Accum += E.Text;
        if (!P->bPrefetch) FlushSentences(E.Id, *P, false);
        return;
    }
    FPending Copy = *P;
    Pending.Remove(E.Id);
    FinishPending(E.Id, Copy, E);
}

void AMeridianAIDirector::FinishPending(int32 Id, FPending& P, const FLLMEvent& E)
{
    if (!P.bBlocked) FlushSentences(Id, P, true);
    FAIMetric M;
    M.Id = Id;
    M.Kind = P.Kind;
    M.Agent = P.Agent;
    M.Model = ModelLabel;
    M.Sig = P.Sig;
    M.QueueMs = E.QueueMs;
    M.TtftMs = E.TtftMs >= 0 ? E.QueueMs + E.TtftMs : -1.0;
    M.FirstSentenceMs = P.FirstSentenceMs;
    M.TotalMs = (Now() - P.Start) * 1000.0;
    M.PromptMs = E.PromptMs;
    M.TokPerSec = E.TokPerSec;
    M.PromptTokens = E.PromptTokens;
    M.CachedTokens = E.CachedTokens;
    M.Tokens = E.Tokens;
    M.bCancelled = E.bCancelled;
    M.Validation = P.Validation;
    M.Fps = P.Fps;
    M.Note = P.Kind == TEXT("npc") ? P.Question : (P.Kind == TEXT("reaction") ? P.Situation : P.Obj + TEXT("|") + P.Verb);
    if (P.bPrefetch) PrefetchInFlight.Remove(P.Sig);
    if (P.bPrefetch && E.bCancelled && !P.bBlocked)
    {
        ++Stats.PrefetchPreempted;
        M.Source = TEXT("PREFETCH");
        M.Validation = TEXT("preempted");
        AddMetric(M);
        return;
    }
    FString Final = P.Shown.TrimStartAndEnd();
    EAISource Src = P.bPrefetch ? EAISource::Prefetch : EAISource::LiveLLM;
    const FAICharacterDef* CD = CharacterDefs.Find(P.Agent);
    FAICharacterState* CS = Characters.Find(P.Agent);
    if (CD && CS && P.Kind == TEXT("npc"))
    {
        auto Conveys = [this](const FString& Text, const FString& FId)
        {
            const FAIFact* F = Facts.Find(FId);
            if (!F) return false;
            const FString L = Text.ToLower();
            for (const FString& T : F->Contradicts) if (ContainsWord(L, T)) return false;   // said, but wrongly
            for (const FString& T : F->Convey) if (L.Contains(T.ToLower())) return true;
            return false;
        };
        const bool bUsable = !P.bBlocked && E.bOk && !Final.IsEmpty();
        if (!P.Forced.IsEmpty() && !(bUsable && Conveys(Final, P.Forced)) && !P.bRetried && Client && E.bOk)
        {
            // REQUIRED fact missing: one more attempt (the line is still held back, the player sees only "…"),
            // then the authored admission.
            const FAIFact* F = Facts.Find(P.Forced);
            FLLMRequest R2 = P.Req;
            R2.Seed += 7919;
            R2.User = P.RetryUser + FString::Printf(TEXT("\nAttenzione: la tua risposta deve contenere l'ammissione che %s"), F ? *F->Text : TEXT(""));
            FPending P2 = P;
            P2.bRetried = true;
            P2.Accum.Reset();
            P2.Shown.Reset();
            P2.Consumed = 0;
            P2.Repeats = 0;
            P2.Stock = 0;
            P2.bBlocked = false;
            P2.Validation = TEXT("ok");
            P2.FirstSentenceMs = -1.0;
            const int32 NewId = Client->Submit(R2);
            for (FAILine& L : Lines) if (L.Request == Id) L.Request = NewId;
            RetryChain.Add(Id, NewId);
            Pending.Add(NewId, P2);
            M.Source = TEXT("LIVE_LLM");
            M.Validation = TEXT("required_missing:retry");
            M.Intent = P.Intent;
            M.Raw = P.Accum;
            M.Note = P.Question;
            AddMetric(M);
            ++Stats.RequiredRetries;
            return;
        }
        if (!P.Forced.IsEmpty())
        {
            const FAIFact* F = Facts.Find(P.Forced);
            if (bUsable && Conveys(Final, P.Forced)) { ++Stats.Confessions; M.Validation = P.bRetried ? TEXT("confession_retry") : TEXT("confession"); }
            else if (F && !F->Admission.IsEmpty())
            {
                // The model did not say what the Director decided must come out: the authored confession is used.
                Final = F->Admission;
                Src = EAISource::Fallback;
                M.Validation = TEXT("forced_admission") + (P.bBlocked ? TEXT(" after ") + P.Validation : FString());
                P.bBlocked = false;
                ++Stats.ForcedAdmissions;
                ++Stats.Fallback;
            }
            CS->Conveyed.Add(P.Forced);
            Record(TEXT("confession"), P.Agent, FString::Printf(TEXT("%s ammette: %s"), *CD->Short, *P.Forced)).Extra = TEXT("conveyed:") + P.Forced;
        }
        // Anything else it was allowed to say and actually said counts as told, so it is not forced out again later.
        if (bUsable && Src != EAISource::Fallback)
            for (const FString& FId : P.Revealable)
                if (CD->Secrets.Contains(FId) && !CS->Conveyed.Contains(FId) && Conveys(Final, FId))
                {
                    CS->Conveyed.Add(FId);
                    Record(TEXT("confession"), P.Agent, FString::Printf(TEXT("%s ammette: %s"), *CD->Short, *FId)).Extra = TEXT("conveyed:") + FId;
                }
        if (Src != EAISource::Fallback && Final.IsEmpty() && P.Repeats > 0 && !P.bBlocked && E.bOk && !P.bRetried && Client
            && RepetitionNum(TEXT("retry"), 0) > 0.5 && !P.Req.User.IsEmpty())
        {
            // VIII-0C: everything it said had been said before. One hidden retry that names what not to repeat,
            // before falling back on an authored evasion.
            FString Txt = P.Accum;
            if (P.bJson) { bool bClosed = false; Txt = ExtractJsonString(P.Accum, TEXT("reply"), bClosed); }
            FString Said;
            for (const FString& S2 : SplitSentences(Txt)) Said += TEXT("«") + S2 + TEXT("» ");
            FLLMRequest R2 = P.Req;
            R2.Seed += 104729;
            R2.User = P.RetryUser + TEXT("\nAttenzione: hai già detto ") + Said.TrimEnd() + TEXT(". Non ripeterlo: rispondi a questa domanda con parole e contenuto nuovi, oppure di' in breve che hai già risposto e aggiungi un particolare nuovo.");
            FPending P2 = P;
            P2.bRetried = true;
            P2.Accum.Reset(); P2.Shown.Reset(); P2.Consumed = 0; P2.Repeats = 0; P2.Stock = 0; P2.bBlocked = false;
            P2.Validation = TEXT("ok");
            P2.FirstSentenceMs = -1.0;
            const int32 NewId = Client->Submit(R2);
            for (FAILine& L : Lines) if (L.Request == Id) L.Request = NewId;
            RetryChain.Add(Id, NewId);
            Pending.Add(NewId, P2);
            M.Source = TEXT("LIVE_LLM");
            M.Validation = TEXT("repeat_retry");
            M.Intent = P.Intent;
            M.Raw = P.Accum;
            M.Note = P.Question;
            AddMetric(M);
            ++Stats.RepeatRetries;
            return;
        }
        if (Src != EAISource::Fallback && Final.IsEmpty() && P.Repeats > 0 && !P.bBlocked && E.bOk)
        {
            // Everything it said had been said before: an authored evasion it has not used yet.
            TArray<FString> Keys;
            CD->Lines.GetKeys(Keys);
            Keys.Sort();
            FString Pick = CD->Lines.FindRef(TEXT("deflect"));
            for (const FString& K : Keys)
                if (K.StartsWith(TEXT("evade")) && !IsRepeat(CD->Lines[K], P.Previous)) { Pick = CD->Lines[K]; break; }
            if (P.bRetried) M.Note = TEXT("after repeat_retry");
            Final = Pick;
            Src = EAISource::Fallback;
            M.Validation = FString::Printf(TEXT("repeat:%d"), P.Repeats);
            ++Stats.RepeatAnswers;
            ++Stats.Fallback;
        }
    }
    if (Src != EAISource::Fallback && (P.bBlocked || !E.bOk || Final.IsEmpty()))
    {
        if (!P.bBlocked && !E.bOk) M.Validation = TEXT("error:") + E.Error;
        if (Final.IsEmpty() && P.Validation == TEXT("ok") && E.bOk) M.Validation = TEXT("empty");
        Final = P.Fallback;
        Src = EAISource::Fallback;
        ++Stats.Fallback;
    }
    else if (!P.bPrefetch && Src != EAISource::Fallback) ++Stats.Live;
    M.Intent = P.Intent;
    M.Profile = P.Profile;
    M.Mood = P.Mood;
    M.Raw = P.Accum;
    if (P.Stock) M.Validation += FString::Printf(TEXT(" stock:%d"), P.Stock);
    if (CD && CS && P.Kind == TEXT("npc") && P.bJson && Src == EAISource::LiveLLM)
    {
        // Structured memory: what it has stated, in short, instead of its answers verbatim.
        TSharedPtr<FJsonObject> J;
        const TSharedRef<TJsonReader<>> Rd = TJsonReaderFactory<>::Create(P.Accum.TrimStartAndEnd());
        TArray<FString> Added;
        if (FJsonSerializer::Deserialize(Rd, J) && J.IsValid())
            for (const FString& Cl : MeridianJson::Strings(J, TEXT("claims")))
            {
                const FString Tc = Cl.TrimStartAndEnd();
                FString Term;
                if (Tc.Len() < 4 || Tc.Len() > 200 || Violates(Tc, P, Term)) continue;
                if (Tc.Contains(TEXT("niente di nuovo"), ESearchCase::IgnoreCase) || Tc.Contains(TEXT("nulla di nuovo"), ESearchCase::IgnoreCase)) continue;
                bool bDup = false;
                for (const FAIClaim& X : CS->Claims) if (NormalizeSentence(X.Text) == NormalizeSentence(Tc)) { bDup = true; break; }
                if (bDup) continue;
                FAIClaim X;
                X.Text = Tc;
                X.Question = P.Question;
                X.bLie = P.bDeception;
                X.bCase = P.Profile == TEXT("testimony");
                X.Seq = static_cast<int32>(NextSeq);
                CS->Claims.Add(X);
                Added.Add(Tc);
            }
        while (CS->Claims.Num() > 80) CS->Claims.RemoveAt(0);
        M.Claims = FString::Join(Added, TEXT(" | "));
    }
    M.Source = AISourceName(Src);
    M.Text = Final;
    AddMetric(M);

    for (FAILine& L : Lines)
        if (L.Request == Id)
        {
            L.Text = Final;
            L.Source = Src;
            L.bPending = false;
            L.Until = Now() + 4.0 + Final.Len() * 0.05;
        }

    if (P.Kind == TEXT("scene") || P.Kind == TEXT("prefetch"))
    {
        if (P.bPrefetch && Src == EAISource::Fallback && !P.bBlocked) return;   // failed prefetch: try again later
        FAICacheEntry& C = Cache.Add(P.Sig);
        C.Text = Final;
        C.Context = P.Context;
        C.Source = AISourceName(Src);
        C.Model = ModelLabel;
        C.Created = FDateTime::Now().ToIso8601();
        C.bUsed = !P.bPrefetch;
        if (P.bPrefetch) ++Stats.PrefetchStored;
        MarkDirty();
        FAIEvent& Ev = Record(P.bPrefetch ? TEXT("prefetch") : TEXT("description"), TEXT("scene"), Final);
        Ev.Verb = P.Verb;
        Ev.Object = P.Obj;
        Ev.Source = AISourceName(Src);
        Ev.Sig = P.Sig;
        Ev.Extra = P.Context + (P.bBlocked ? TEXT(" | ") + P.Validation : FString());
        return;
    }
    const FAICharacterDef* D = CharacterDefs.Find(P.Agent);
    FAICharacterState* S = Characters.Find(P.Agent);
    if (!D || !S) return;
    TArray<FString> Hear = { TEXT("player") };
    if (AMeridianNPC* N = Npc(P.Agent))
        for (const auto& KV : NpcActors)
            if (KV.Key != P.Agent && KV.Value.IsValid() && FVector::Dist(KV.Value->GetActorLocation(), N->GetActorLocation()) < 600.f) Hear.Add(KV.Key);
    if (P.Kind == TEXT("npc"))
    {
        S->Memory.Add(D->Short + TEXT(": ") + Final);
        FAIEvent& Ev = Record(P.bDeception ? TEXT("testimony") : TEXT("dialogue_a"), P.Agent, Final);
        Ev.Source = AISourceName(Src);
        Ev.bDeception = P.bDeception;
        Ev.Witnesses = Hear;
        Ev.Public = FString::Printf(TEXT("%s ha risposto al detective: «%s»"), *D->Short, *Final);
        Ev.Extra = P.bDeception ? TEXT("possible_lie: the question touches a secret this character may not reveal yet") : FString();
        if (P.bBlocked) Ev.Extra += TEXT(" | ") + P.Validation;
        if (!P.Intent.IsEmpty()) Ev.Extra += TEXT(" | intent:") + P.Intent;
        if (!P.RequestKind.IsEmpty()) ExecuteRequest(P.Agent, P.RequestKind);
        if (P.bEndsConversation) ExecuteRequest(P.Agent, TEXT("leave"));
    }
    else
    {
        // What it said of its own accord is part of the conversation it remembers (VIII-0C playtest: he denied it).
        S->Memory.Add(D->Short + TEXT(": ") + Final);
        FAIEvent& Ev = Record(TEXT("npc_speech"), P.Agent, Final);
        Ev.Source = AISourceName(Src);
        Ev.Witnesses = Hear;
        Ev.Extra = P.Situation + (P.bBlocked ? TEXT(" | ") + P.Validation : FString());
        Ev.Public = FString::Printf(TEXT("%s ha detto: «%s»"), *D->Short, *Final);
    }
    MarkDirty();
}

int32 AMeridianAIDirector::ShowLine(const FString& Speaker, const FString& Text, EAISource Source, bool bNarration, int32 Request, float Seconds)
{
    FAILine L;
    L.Speaker = Speaker;
    L.Text = Text;
    L.Source = Source;
    L.bNarration = bNarration;
    L.Request = Request;
    L.bPending = Request != 0;
    L.Start = Now();
    L.Until = L.Start + (Seconds > 0.f ? Seconds : 4.0 + Text.Len() * 0.05);
    Lines.Add(L);
    while (Lines.Num() > 4) Lines.RemoveAt(0);
    return Lines.Num() - 1;
}

void AMeridianAIDirector::Notify(const FString& Text, float Seconds)
{
    Toast = Text;
    ToastUntil = Now() + Seconds;
}

int32 AMeridianAIDirector::PendingUrgent() const
{
    int32 N = 0;
    for (const auto& KV : Pending) if (!KV.Value.bPrefetch) ++N;
    return N;
}

// ================================================================ prefetch
void AMeridianAIDirector::TickPrefetch()
{
    const TSharedPtr<FJsonObject> PF = Config->GetObjectField(TEXT("prefetch"));
    if (!Client || Client->GetState() != ELLMState::Ready || !MeridianJson::Bool(PF, TEXT("enabled"), true)) return;
    if (Now() < NextPrefetch || PrefetchInFlight.Num() || PendingUrgent() || Client->Queued(ELLMPriority::Urgent)) return;
    NextPrefetch = Now() + MeridianJson::Num(PF, TEXT("interval_s"), 0.4);
    const APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
    if (!PC || !PC->GetPawn()) return;
    FVector Eye;
    FRotator Rot;
    PC->GetPlayerViewPoint(Eye, Rot);
    const FVector Fwd = Rot.Vector();
    const float Radius = static_cast<float>(MeridianJson::Num(PF, TEXT("radius_cm"), 450));
    const float Cone = FMath::Cos(FMath::DegreesToRadians(static_cast<float>(MeridianJson::Num(PF, TEXT("view_cone_deg"), 55))));
    FString BestId, BestVerb;
    float Best = 0.f;
    for (const FString& Id : ObjectOrder)
    {
        const FAIObjectDef& D = Objects[Id];
        if (!D.Character.IsEmpty() || Inventory.Contains(Id) || !ObjectActors.Contains(Id)) continue;
        if (const TWeakObjectPtr<AStaticMeshActor>* Prop = PropActors.Find(Id)) if (Prop->IsValid() && (*Prop)->IsHidden()) continue;
        const FVector To = Anchor(Id) - Eye;
        const float Dist = To.Size();
        if (Dist > Radius) continue;
        const bool bInView = FVector::DotProduct(To.GetSafeNormal(), Fwd) > Cone;
        for (const FString& Verb : PerceptionVerbs)
        {
            if (!D.Verbs.Contains(Verb) || D.Pregenerated.Contains(Verb + TEXT("|") + StateKey(Id))) continue;
            if (Cache.Contains(Signature(Id, Verb))) continue;
            const float Score = (bInView ? 2.f : 1.f) * (1.1f - Dist / Radius) * (Verb == TEXT("esamina") ? 1.5f : 1.f);
            if (Score > Best) { Best = Score; BestId = Id; BestVerb = Verb; }
        }
    }
    if (!BestId.IsEmpty()) SubmitScene(BestId, BestVerb, true, FString());
}

// ================================================================ events
FAIEvent& AMeridianAIDirector::Record(const FString& Type, const FString& Actor, const FString& Text)
{
    FAIEvent& E = Events.AddDefaulted_GetRef();
    E.Seq = NextSeq++;
    E.GameTime = GameClock;
    E.Wall = FDateTime::Now().ToIso8601();
    E.Type = Type;
    E.Actor = Actor;
    E.Text = Text;
    return E;
}

TArray<FString> AMeridianAIDirector::WitnessesOfPlayer(float Noise, const FVector& Where, TArray<FString>& OutHeard) const
{
    TArray<FString> Out;
    APawn* P = Player();
    for (const auto& KV : NpcActors)
    {
        AMeridianNPC* N = KV.Value.Get();
        AMeridianNPCController* C = N ? Cast<AMeridianNPCController>(N->GetController()) : nullptr;
        if (!C) continue;
        if (P && C->CanSee(P)) Out.Add(KV.Key);
        else if (Noise > 0.f && FVector::Dist(N->GetActorLocation(), Where) <= Noise) OutHeard.Add(KV.Key);
    }
    return Out;
}

void AMeridianAIDirector::Broadcast(const FAIEvent& E, const TArray<FString>& Heard)
{
    for (const auto& KV : NpcActors)
        if (AMeridianNPC* N = KV.Value.Get())
            if (AMeridianNPCController* C = Cast<AMeridianNPCController>(N->GetController()))
                C->OnWorldEvent(E, E.Witnesses.Contains(KV.Key), Heard.Contains(KV.Key));
}

void AMeridianAIDirector::AddMetric(FAIMetric M)
{
    M.Wall = Now();
    if (M.Model.IsEmpty()) M.Model = ModelLabel;
    if (M.Fps <= 0.f) M.Fps = SmoothedFps;
    if (!M.Id) M.Id = -(Metrics.Num() + 1);
    Last = M;
    Metrics.Add(M);
}

// ================================================================ tick
void AMeridianAIDirector::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    GameClock += DeltaSeconds;
    FrameMs.Add(DeltaSeconds * 1000.f);
    if (FrameMs.Num() > 90) FrameMs.RemoveAt(0, FrameMs.Num() - 90);
    float Sum = 0.f;
    for (float F : FrameMs) Sum += F;
    SmoothedMs = Sum / FMath::Max(1, FrameMs.Num());
    SmoothedFps = SmoothedMs > 0.f ? 1000.f / SmoothedMs : 0.f;
    if (bBenchRecording)
    {
        BenchFrames.Add(DeltaSeconds * 1000.f);
        BenchGpu.Add(FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles(0)));
    }

    if (Client)
    {
        FLLMEvent E;
        int32 Budget = 256;
        while (Budget-- > 0 && Client->Poll(E)) HandleLLM(E);
    }
    TickPrefetch();
    const double T = Now();
    Lines.RemoveAll([T](const FAILine& L) { return !L.bPending && L.Until < T; });
    FlushEventLines(false);
    if (bDirty && T >= NextSave) { WriteState(false); bDirty = false; NextSave = T + 1.0; }
    TickMonitor(DeltaSeconds);
    TickPerformers(DeltaSeconds);
    if (bScripted) TickScript(DeltaSeconds);
}

// ---------------------------------------------------------------- walkable grid and A* (character movement)
// The production map has no NavMeshBoundsVolume and is not edited in this phase, and a navmesh generated at runtime
// from code-registered bounds came out fragmentary. Characters therefore path on a deterministic grid: every 15 cm
// cell of the office floor is tested with the character capsule against static and dynamic world geometry at load.
void AMeridianAIDirector::BuildNavGrid()
{
    const double T0 = FPlatformTime::Seconds();
    GridOrigin = FVector2D(-300.f, -250.f);
    GridNX = FMath::CeilToInt(600.f / GridCell);
    GridNY = FMath::CeilToInt(500.f / GridCell);
    Walkable.Init(false, GridNX * GridNY);
    FCollisionObjectQueryParams Obj;
    Obj.AddObjectTypesToQuery(ECC_WorldStatic);
    Obj.AddObjectTypesToQuery(ECC_WorldDynamic);
    FCollisionQueryParams Q(SCENE_QUERY_STAT(MeridianGrid), false, this);
    const FCollisionShape Capsule = FCollisionShape::MakeCapsule(GridRadius, 75.f);
    int32 Free = 0;
    for (int32 Y = 0; Y < GridNY; ++Y)
        for (int32 X = 0; X < GridNX; ++X)
        {
            const FVector2D P = CellCenter(X, Y);
            // Capsule from 15 cm (clears rugs and thresholds) to 180 cm above the floor.
            const bool bFree = !GetWorld()->OverlapAnyTestByObjectType(FVector(P, 97.5f), FQuat::Identity, Obj, Capsule, Q);
            Walkable[Y * GridNX + X] = bFree;
            Free += bFree ? 1 : 0;
        }
    NavState = FString::Printf(TEXT("griglia %dx%d da %.0f cm, %d celle libere (%.0f ms)"), GridNX, GridNY, GridCell, Free, (FPlatformTime::Seconds() - T0) * 1000.0);
    UE_LOG(LogMeridianAI, Display, TEXT("Navigation: %s"), *NavState);
    // ASCII picture of the grid (north up, west left), for the documentation and for checking furniture clearance.
    FString Map;
    for (int32 Y = GridNY - 1; Y >= 0; --Y)
    {
        for (int32 X = 0; X < GridNX; ++X) Map += Walkable[Y * GridNX + X] ? TEXT(".") : TEXT("#");
        Map += TEXT("\n");
    }
    FFileHelper::SaveStringToFile(Map, *(FPaths::ProjectSavedDir() / TEXT("AISandbox/navgrid.txt")));
}

FVector2D AMeridianAIDirector::CellCenter(int32 X, int32 Y) const
{
    return GridOrigin + FVector2D((X + 0.5f) * GridCell, (Y + 0.5f) * GridCell);
}

bool AMeridianAIDirector::CellOf(const FVector2D& P, int32& X, int32& Y) const
{
    X = FMath::FloorToInt((P.X - GridOrigin.X) / GridCell);
    Y = FMath::FloorToInt((P.Y - GridOrigin.Y) / GridCell);
    return X >= 0 && Y >= 0 && X < GridNX && Y < GridNY;
}

bool AMeridianAIDirector::IsFree(int32 X, int32 Y) const
{
    return X >= 0 && Y >= 0 && X < GridNX && Y < GridNY && Walkable[Y * GridNX + X];
}

bool AMeridianAIDirector::NearestFree(const FVector2D& P, int32& OutX, int32& OutY) const
{
    int32 CX, CY;
    CellOf(P, CX, CY);
    CX = FMath::Clamp(CX, 0, GridNX - 1);
    CY = FMath::Clamp(CY, 0, GridNY - 1);
    for (int32 R = 0; R < 12; ++R)
    {
        float Best = TNumericLimits<float>::Max();
        for (int32 Y = CY - R; Y <= CY + R; ++Y)
            for (int32 X = CX - R; X <= CX + R; ++X)
            {
                if (FMath::Max(FMath::Abs(X - CX), FMath::Abs(Y - CY)) != R || !IsFree(X, Y)) continue;
                const float D = FVector2D::DistSquared(CellCenter(X, Y), P);
                if (D < Best) { Best = D; OutX = X; OutY = Y; }
            }
        if (Best < TNumericLimits<float>::Max()) return true;
    }
    return false;
}

bool AMeridianAIDirector::LineFree(const FVector2D& A, const FVector2D& B) const
{
    const float Len = FVector2D::Distance(A, B);
    const int32 Samples = FMath::Max(1, FMath::CeilToInt(Len / (GridCell * 0.5f)));
    for (int32 i = 0; i <= Samples; ++i)
    {
        int32 X, Y;
        if (!CellOf(FMath::Lerp(A, B, static_cast<float>(i) / Samples), X, Y) || !IsFree(X, Y)) return false;
    }
    return true;
}

bool AMeridianAIDirector::FindPath(const FVector& From, const FVector& To, TArray<FVector>& Out) const
{
    Out.Reset();
    if (!Walkable.Num()) return false;
    int32 SX, SY, GX, GY;
    if (!NearestFree(FVector2D(From), SX, SY) || !NearestFree(FVector2D(To), GX, GY)) return false;
    const int32 N = GridNX * GridNY, Start = SY * GridNX + SX, Goal = GY * GridNX + GX;
    TArray<float> G;
    G.Init(TNumericLimits<float>::Max(), N);
    TArray<int32> Parent;
    Parent.Init(-1, N);
    TArray<bool> Closed;
    Closed.Init(false, N);
    auto H = [&](int32 I) { return FVector2D::Distance(FVector2D(I % GridNX, I / GridNX), FVector2D(GX, GY)); };
    TArray<TPair<float, int32>> Open;
    G[Start] = 0.f;
    Open.HeapPush({ H(Start), Start }, [](const TPair<float, int32>& A, const TPair<float, int32>& B) { return A.Key < B.Key; });
    static const int32 DX[8] = { 1, -1, 0, 0, 1, 1, -1, -1 }, DY[8] = { 0, 0, 1, -1, 1, -1, 1, -1 };
    bool bFound = false;
    while (Open.Num())
    {
        TPair<float, int32> Top;
        Open.HeapPop(Top, [](const TPair<float, int32>& A, const TPair<float, int32>& B) { return A.Key < B.Key; });
        const int32 C = Top.Value;
        if (Closed[C]) continue;
        Closed[C] = true;
        if (C == Goal) { bFound = true; break; }
        const int32 CX = C % GridNX, CY = C / GridNX;
        for (int32 k = 0; k < 8; ++k)
        {
            const int32 X = CX + DX[k], Y = CY + DY[k];
            if (!IsFree(X, Y)) continue;
            if (k >= 4 && (!IsFree(CX + DX[k], CY) || !IsFree(CX, CY + DY[k]))) continue;   // no corner cutting
            const int32 I = Y * GridNX + X;
            const float NG = G[C] + (k >= 4 ? 1.4142f : 1.f);
            if (NG < G[I])
            {
                G[I] = NG;
                Parent[I] = C;
                Open.HeapPush({ NG + H(I), I }, [](const TPair<float, int32>& A, const TPair<float, int32>& B) { return A.Key < B.Key; });
            }
        }
    }
    if (!bFound) return false;
    TArray<FVector2D> Cells;
    for (int32 C = Goal; C != -1; C = Parent[C]) Cells.Insert(CellCenter(C % GridNX, C / GridNX), 0);
    Cells[0] = FVector2D(From);
    if (IsFree(GX, GY) && FVector2D::Distance(FVector2D(To), Cells.Last()) < GridCell) Cells.Last() = FVector2D(To);
    // String pulling: keep only the corners that the straight line cannot skip.
    TArray<FVector2D> Pulled = { Cells[0] };
    int32 Anchor = 0;
    for (int32 i = 2; i < Cells.Num(); ++i)
        if (!LineFree(Cells[Anchor], Cells[i])) { Pulled.Add(Cells[i - 1]); Anchor = i - 1; }
    Pulled.Add(Cells.Last());
    for (int32 i = 1; i < Pulled.Num(); ++i) Out.Add(FVector(Pulled[i], From.Z));
    return true;
}
