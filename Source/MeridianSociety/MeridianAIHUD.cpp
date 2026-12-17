#include "MeridianAIHUD.h"
#include "MeridianPerformer.h"
#include "MeridianAIDirector.h"
#include "MeridianNPC.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/GameViewportClient.h"
#include "GameFramework/PlayerController.h"
#include "Framework/Application/SlateApplication.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"
#include "Widgets/Input/SEditableTextBox.h"
#include "Styling/CoreStyle.h"
#include "RHI.h"

namespace
{
    const FLinearColor Gold(0.86f, 0.62f, 0.30f), Ivory(1.f, 0.93f, 0.80f), Muted(0.62f, 0.58f, 0.52f), Ink(0.012f, 0.009f, 0.006f, 0.86f);
    const FLinearColor Dim(0.45f, 0.42f, 0.38f, 0.55f);
}

AMeridianAIDirector* AMeridianAIHUD::Director() const { return AMeridianAIDirector::Get(this); }

void AMeridianAIHUD::EndPlay(const EEndPlayReason::Type Reason)
{
    if (TypingWidget.IsValid() && GEngine && GEngine->GameViewport) GEngine->GameViewport->RemoveViewportWidgetContent(TypingWidget.ToSharedRef());
    TypingWidget.Reset();
    TypingBox.Reset();
    Super::EndPlay(Reason);
}

void AMeridianAIHUD::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (Stage) HeldTime += DeltaSeconds;
    if (!Stage && !IsTyping()) TraceTarget();
}

void AMeridianAIHUD::TraceTarget()
{
    Target.Reset();
    AMeridianAIDirector* D = Director();
    if (!D || !PlayerOwner || !PlayerOwner->GetPawn()) return;
    FVector Eye;
    FRotator Rot;
    PlayerOwner->GetPlayerViewPoint(Eye, Rot);
    FCollisionQueryParams Q(SCENE_QUERY_STAT(MeridianInteract), false, PlayerOwner->GetPawn());
    FHitResult Hit;
    if (GetWorld()->LineTraceSingleByChannel(Hit, Eye, Eye + Rot.Vector() * 260.f, ECC_Visibility, Q)) Target = D->ObjectFromHit(Hit);
}

// ---------------------------------------------------------------- drawing helpers
void AMeridianAIHUD::Text(const FString& S, float X, float Y, const FLinearColor& C, float Scale, bool bCenter, UFont* Font)
{
    if (!Font) Font = GEngine->GetMediumFont();
    float W = 0, H = 0;
    if (bCenter) GetTextSize(S, W, H, Font, Scale);
    DrawText(S, C, bCenter ? X - W * 0.5f : X, Y, Font, Scale);
}

void AMeridianAIHUD::Ring(float X, float Y, float R, const FLinearColor& C, float Thick, int32 Segments)
{
    for (int32 i = 0; i < Segments; ++i)
    {
        const float A0 = 2.f * PI * i / Segments, A1 = 2.f * PI * (i + 1) / Segments;
        DrawLine(X + R * FMath::Cos(A0), Y + R * FMath::Sin(A0), X + R * FMath::Cos(A1), Y + R * FMath::Sin(A1), C, Thick);
    }
}

TArray<FString> AMeridianAIHUD::Wrap(const FString& S, float MaxWidth, float Scale, UFont* Font)
{
    TArray<FString> Out, Words;
    S.ParseIntoArrayWS(Words);
    FString Line;
    for (const FString& Word : Words)
    {
        const FString Try = Line.IsEmpty() ? Word : Line + TEXT(" ") + Word;
        float W = 0, H = 0;
        GetTextSize(Try, W, H, Font, Scale);
        if (W > MaxWidth && !Line.IsEmpty()) { Out.Add(Line); Line = Word; }
        else Line = Try;
    }
    if (!Line.IsEmpty()) Out.Add(Line);
    return Out;
}

void AMeridianAIHUD::DrawHUD()
{
    Super::DrawHUD();
    AMeridianAIDirector* D = Director();
    if (!Canvas || !D) return;
    const float W = Canvas->SizeX, H = Canvas->SizeY, S = H / 1080.f;
    UiScale = S;
    // The character ended the conversation (it walked away, or refused to go on): close the question box.
    if (IsTyping() && !TypingWith.IsEmpty() && D->Talking != TypingWith && !D->IsSpeaking(TypingWith)) CloseQuestionBox();
    DrawLines();
    if (!Stage && !IsTyping()) DrawIndicator();
    if (Stage) DrawMenu();
    if (D->Inventory.Num())
    {
        TArray<FString> Names;
        for (const FString& I : D->Inventory) Names.Add(D->Display(I));
        const FString Inv = TEXT("In tasca:  ") + FString::Join(Names, TEXT("  ·  "));
        float TW = 0, TH = 0;
        GetTextSize(Inv, TW, TH, GEngine->GetMediumFont(), 0.85f * S);
        Text(Inv, W - TW - 28.f * S, 24.f * S, FLinearColor(Gold.R, Gold.G, Gold.B, 0.8f), 0.85f * S);
    }
    if (!D->Toast.IsEmpty() && D->Now() < D->ToastUntil) Text(D->Toast, W * 0.5f, 24.f * S, Ivory, 0.85f * S, true);
    if (D->bPerfObservations && !D->PerfObservation.IsEmpty() && D->Now() < D->PerfObservationUntil)
        Text(D->PerfObservation, 40.f * S, H - 150.f * S, FLinearColor(Ivory.R, Ivory.G, Ivory.B, 0.75f), 0.8f * S);
    if (D->bDebug) DrawDebug();
}

void AMeridianAIHUD::DrawIndicator()
{
    if (Target.IsEmpty()) return;
    AMeridianAIDirector* D = Director();
    const float W = Canvas->SizeX, H = Canvas->SizeY, S = H / 1080.f;
    Ring(W * 0.5f, H * 0.5f, 6.f * S, FLinearColor(Gold.R, Gold.G, Gold.B, 0.75f), 1.5f * S, 20);
    Text(D->Display(Target), W * 0.5f, H * 0.5f + 14.f * S, FLinearColor(Ivory.R, Ivory.G, Ivory.B, 0.7f), 0.72f * S, true);
}

void AMeridianAIHUD::DrawLines()
{
    AMeridianAIDirector* D = Director();
    const float W = Canvas->SizeX, H = Canvas->SizeY, S = H / 1080.f;
    UFont* Font = GEngine->GetMediumFont();
    const int32 First = FMath::Max(0, D->Lines.Num() - 2);
    float Y = H * (IsTyping() ? 0.60f : 0.70f);
    struct FBlock { FString Speaker; TArray<FString> Rows; FLinearColor Color; FString Tag; };
    TArray<FBlock> Blocks;
    for (int32 i = First; i < D->Lines.Num(); ++i)
    {
        const FAILine& L = D->Lines[i];
        FBlock B;
        B.Speaker = L.Speaker;
        B.Rows = Wrap(L.Text, W * 0.72f, 1.05f * S, Font);
        B.Color = L.bNarration ? FLinearColor(0.93f, 0.90f, 0.84f) : Ivory;
        B.Tag = D->bDebug ? FString(AISourceName(L.Source)) : FString();
        Blocks.Add(B);
    }
    float Total = 0.f;
    for (const FBlock& B : Blocks) Total += (B.Rows.Num() * 30.f + (B.Speaker.IsEmpty() ? 0.f : 26.f) + 18.f) * S;
    if (!Blocks.Num()) return;
    Y = FMath::Min(Y, H * 0.90f - Total);
    DrawRect(Ink, W * 0.12f, Y - 10.f * S, W * 0.76f, Total + 6.f * S);
    DrawRect(Gold, W * 0.12f, Y - 10.f * S, 2.f * S, Total + 6.f * S);
    for (const FBlock& B : Blocks)
    {
        if (!B.Speaker.IsEmpty()) { Text(B.Speaker.ToUpper(), W * 0.5f, Y, Gold, 0.78f * S, true); Y += 26.f * S; }
        for (const FString& R : B.Rows) { Text(R, W * 0.5f, Y, B.Color, 1.05f * S, true); Y += 30.f * S; }
        if (!B.Tag.IsEmpty()) Text(B.Tag, W * 0.87f, Y - 26.f * S, Muted, 0.6f * S);
        Y += 18.f * S;
    }
}

// ---------------------------------------------------------------- radial verb menu
void AMeridianAIHUD::OpenMenuFor(const FString& Id)
{
    MenuObject = Id;
    Stage = 1;
    Cursor = FVector2D::ZeroVector;
    Hover = -1;
    HeldTime = 0.f;
    bMoved = false;
}

void AMeridianAIHUD::HoverVerb(const FString& Verb)
{
    AMeridianAIDirector* D = Director();
    if (!D || Stage == 0) return;
    const TArray<FAIVerbOption> V = D->VerbsFor(MenuObject);
    for (int32 i = 0; i < V.Num(); ++i)
        if (V[i].Verb == Verb)
        {
            Hover = i;
            const float A = -PI * 0.5f + 2.f * PI * i / V.Num();
            Cursor = FVector2D(FMath::Cos(A), FMath::Sin(A)) * 100.f;
        }
}

FString AMeridianAIHUD::HoveredVerb() const
{
    AMeridianAIDirector* D = const_cast<AMeridianAIHUD*>(this)->Director();
    if (!D || Stage != 1 || Hover < 0) return FString();
    const TArray<FAIVerbOption> V = D->VerbsFor(MenuObject);
    return V.IsValidIndex(Hover) ? V[Hover].Verb : FString();
}

void AMeridianAIHUD::OpenUseWith()
{
    HoverVerb(TEXT("usa"));
    Choose();
    if (Stage == 2 && Items.Num()) { Hover = 0; Cursor = FVector2D(0.f, -100.f); }
}

void AMeridianAIHUD::SetQuestionText(const FString& Text)
{
    if (TypingBox.IsValid()) TypingBox->SetText(FText::FromString(Text));
}

void AMeridianAIHUD::SubmitTyped()
{
    if (TypingBox.IsValid()) Submit(TypingBox->GetText().ToString());
}

void AMeridianAIHUD::OnVerbPressed()
{
    AMeridianAIDirector* D = Director();
    if (!D || IsTyping()) return;
    if (Stage) { Stage = 0; return; }
    if (!Target.IsEmpty()) { OpenMenuFor(Target); return; }
    if (D->Inventory.Num())
    {
        // Nothing in sight: the ring shows what the detective carries, to examine it.
        Items = D->Inventory;
        MenuObject.Reset();
        Stage = 3;
        Cursor = FVector2D::ZeroVector;
        Hover = -1;
        HeldTime = 0.f;
        bMoved = false;
    }
}

void AMeridianAIHUD::OnVerbReleased()
{
    // Press-drag-release selects; a quick click leaves the menu open for a left click.
    if (Stage && bMoved && Hover >= 0 && HeldTime > 0.15f) Choose();
}

void AMeridianAIHUD::OnConfirm()
{
    AMeridianAIDirector* D = Director();
    if (!D || IsTyping()) return;
    if (Stage) { if (Hover >= 0) Choose(); else Stage = 0; return; }
    if (!Target.IsEmpty())
    {
        const FAIObjectDef* O = D->Obj(Target);
        if (O && O->Verbs.Contains(TEXT("esamina"))) D->PlayerVerb(TEXT("esamina"), Target);
    }
}

void AMeridianAIHUD::MenuMouse(const FVector2D& Delta)
{
    AMeridianAIDirector* D = Director();
    if (!Stage || !D) return;
    // Canvas is only valid inside DrawHUD: use the scale remembered from the last drawn frame.
    const float S = UiScale, R = 140.f * S;
    Cursor += FVector2D(Delta.X, -Delta.Y) * 4.f * S;
    if (Cursor.Size() > R * 1.2f) Cursor = Cursor.GetSafeNormal() * R * 1.2f;
    if (Cursor.Size() < 26.f * S) { Hover = -1; return; }
    bMoved = true;
    const int32 N = Stage == 1 ? D->VerbsFor(MenuObject).Num() : Items.Num();
    if (N <= 0) { Hover = -1; return; }
    float Angle = FMath::Atan2(Cursor.Y, Cursor.X) + PI * 0.5f;   // 0 at the top, clockwise
    if (Angle < 0.f) Angle += 2.f * PI;
    const int32 Sector = FMath::RoundToInt(Angle / (2.f * PI / N)) % N;
    Hover = Sector;
    if (Stage == 1 && !D->VerbsFor(MenuObject)[Sector].bEnabled) Hover = -1;
}

void AMeridianAIHUD::DrawMenu()
{
    AMeridianAIDirector* D = Director();
    const float W = Canvas->SizeX, H = Canvas->SizeY, S = H / 1080.f, R = 140.f * S;
    const float CX = W * 0.5f, CY = H * 0.5f;
    TArray<FString> Labels;
    TArray<bool> Enabled;
    if (Stage == 1)
        for (const FAIVerbOption& O : D->VerbsFor(MenuObject)) { Labels.Add(O.Label); Enabled.Add(O.bEnabled); }
    else
        for (const FString& I : Items) { Labels.Add(D->Display(I)); Enabled.Add(true); }
    Ring(CX, CY, R * 0.62f, FLinearColor(0.f, 0.f, 0.f, 0.35f), 46.f * S, 64);
    Ring(CX, CY, R * 0.38f, FLinearColor(Gold.R, Gold.G, Gold.B, 0.35f), 1.f * S, 48);
    const FString Title = Stage == 1 ? D->Display(MenuObject) : (Stage == 2 ? FString::Printf(TEXT("Usa con %s…"), *D->Display(MenuObject)) : FString(TEXT("In tasca")));
    Text(Title, CX, CY - 12.f * S, Ivory, 0.8f * S, true);
    const int32 N = Labels.Num();
    for (int32 i = 0; i < N; ++i)
    {
        const float A = -PI * 0.5f + 2.f * PI * i / N;
        const float X = CX + FMath::Cos(A) * R, Y = CY + FMath::Sin(A) * R;
        const bool bHover = i == Hover;
        float TW = 0, TH = 0;
        GetTextSize(Labels[i], TW, TH, GEngine->GetMediumFont(), 0.9f * S);
        DrawRect(bHover ? FLinearColor(0.20f, 0.13f, 0.05f, 0.92f) : Ink, X - TW * 0.5f - 10.f * S, Y - 4.f * S, TW + 20.f * S, TH + 8.f * S);
        if (bHover) DrawRect(Gold, X - TW * 0.5f - 10.f * S, Y + TH + 3.f * S, TW + 20.f * S, 2.f * S);
        Text(Labels[i], X, Y, Enabled[i] ? (bHover ? Gold : Ivory) : Dim, 0.9f * S, true);
    }
    DrawRect(Gold, CX + Cursor.X - 2.f * S, CY + Cursor.Y - 2.f * S, 4.f * S, 4.f * S);
    Text(TEXT("muovi il mouse e clicca  ·  tasto destro: chiudi"), CX, CY + R + 40.f * S, Muted, 0.62f * S, true);
}

void AMeridianAIHUD::Choose()
{
    AMeridianAIDirector* D = Director();
    if (!D || Hover < 0) return;
    if (Stage == 1)
    {
        const TArray<FAIVerbOption> V = D->VerbsFor(MenuObject);
        if (!V.IsValidIndex(Hover) || !V[Hover].bEnabled) return;
        const FString Verb = V[Hover].Verb;
        if (Verb == TEXT("usa"))
        {
            Items = D->Inventory;
            Items.Remove(MenuObject);
            if (!Items.Num()) { Stage = 0; return; }
            Stage = 2;
            Cursor = FVector2D::ZeroVector;
            Hover = -1;
            bMoved = false;
            HeldTime = 0.f;
            return;
        }
        Stage = 0;
        if (Verb == TEXT("parla"))
        {
            const FAIObjectDef* O = D->Obj(MenuObject);
            if (O && !O->Character.IsEmpty()) { D->PlayerVerb(Verb, MenuObject); OpenQuestionBox(O->Character); }
            return;
        }
        D->PlayerVerb(Verb, MenuObject);
        return;
    }
    const FString Item = Items.IsValidIndex(Hover) ? Items[Hover] : FString();
    const int32 Was = Stage;
    Stage = 0;
    if (Item.IsEmpty()) return;
    if (Was == 2) D->PlayerVerb(TEXT("usa"), MenuObject, Item);
    else D->PlayerVerb(TEXT("esamina"), Item);
}

// ---------------------------------------------------------------- interrogation box
void AMeridianAIHUD::OpenQuestionBox(const FString& CharId)
{
    AMeridianAIDirector* D = Director();
    if (!D || !GEngine || !GEngine->GameViewport || IsTyping()) return;
    if (D->Talking != CharId) D->BeginConversation(CharId);
    TypingWith = CharId;
    const FAICharacterDef* C = D->CharDef(CharId);
    const FString Prompt = FString::Printf(TEXT("Domanda a %s   ·   Invio: chiedi   ·   Esc: congeda"), C ? *C->Name : *CharId);
    TWeakObjectPtr<AMeridianAIHUD> Self(this);
    TypingWidget = SNew(SBox).VAlign(VAlign_Bottom).HAlign(HAlign_Center).Padding(FMargin(0, 0, 0, 60))
    [
        SNew(SBox).WidthOverride(980)
        [
            SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush")).BorderBackgroundColor(FLinearColor(0.01f, 0.008f, 0.006f, 0.93f)).Padding(16)
            [
                SNew(SVerticalBox)
                + SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 8)
                [
                    SNew(STextBlock).Text(FText::FromString(Prompt)).Font(FCoreStyle::GetDefaultFontStyle("Regular", 12)).ColorAndOpacity(FLinearColor(0.86f, 0.62f, 0.30f))
                ]
                + SVerticalBox::Slot().AutoHeight()
                [
                    SAssignNew(TypingBox, SEditableTextBox)
                    .Font(FCoreStyle::GetDefaultFontStyle("Regular", 16))
                    .HintText(FText::FromString(TEXT("Scrivi la tua domanda…")))
                    .ClearKeyboardFocusOnCommit(false)
                    .RevertTextOnEscape(false)
                    .OnTextCommitted_Lambda([Self](const FText& T, ETextCommit::Type How)
                    {
                        if (!Self.IsValid()) return;
                        if (How == ETextCommit::OnEnter)
                        {
                            const FString Q = T.ToString().TrimStartAndEnd();
                            if (Q.IsEmpty()) Self->CloseQuestionBox();
                            else Self->Submit(Q);
                        }
                    })
                    .OnKeyDownHandler_Lambda([Self](const FGeometry&, const FKeyEvent& K)
                    {
                        if (K.GetKey() == EKeys::Escape && Self.IsValid()) { Self->CloseQuestionBox(); return FReply::Handled(); }
                        return FReply::Unhandled();
                    })
                ]
            ]
        ]
    ];
    GEngine->GameViewport->AddViewportWidgetContent(TypingWidget.ToSharedRef(), 60);
    if (PlayerOwner)
    {
        FInputModeUIOnly M;
        M.SetWidgetToFocus(TypingBox);
        M.SetLockMouseToViewportBehavior(EMouseLockMode::LockAlways);
        PlayerOwner->SetInputMode(M);
        PlayerOwner->bShowMouseCursor = false;
    }
    FSlateApplication::Get().SetKeyboardFocus(TypingBox);
}

void AMeridianAIHUD::Submit(const FString& Question)
{
    AMeridianAIDirector* D = Director();
    if (D) D->Ask(Question);
    if (TypingBox.IsValid())
    {
        TypingBox->SetText(FText::GetEmpty());
        FSlateApplication::Get().SetKeyboardFocus(TypingBox);
    }
}

void AMeridianAIHUD::CloseQuestionBox()
{
    if (TypingWidget.IsValid() && GEngine && GEngine->GameViewport) GEngine->GameViewport->RemoveViewportWidgetContent(TypingWidget.ToSharedRef());
    TypingWidget.Reset();
    TypingBox.Reset();
    TypingWith.Reset();
    if (PlayerOwner)
    {
        PlayerOwner->SetInputMode(FInputModeGameOnly());
        PlayerOwner->bShowMouseCursor = false;
    }
    if (AMeridianAIDirector* D = Director()) D->EndConversation();
}

// ---------------------------------------------------------------- F3 debugger
void AMeridianAIHUD::ToggleDebug()
{
    if (AMeridianAIDirector* D = Director()) D->bDebug = !D->bDebug;
}

void AMeridianAIHUD::Export()
{
    if (AMeridianAIDirector* D = Director()) D->ExportMetrics();
}

void AMeridianAIHUD::DrawDebug()
{
    AMeridianAIDirector* D = Director();
    const float H = Canvas->SizeY, S = H / 1080.f;
    FMeridianLLM* L = D->GetLLM();
    const AMeridianAIDirector::FSys Sy = D->Sys();
    const FAIMetric& M = D->Last;
    TArray<TPair<FString, FLinearColor>> Rows;
    auto Row = [&](const FString& T, const FLinearColor& C = FLinearColor(0.9f, 0.88f, 0.82f)) { Rows.Add({ T, C }); };
    auto Ms = [](double V) { return V < 0 ? FString(TEXT("-")) : FString::Printf(TEXT("%.0f ms"), V); };
    Row(TEXT("MERIDIAN AI  ·  debugger (F3)   ·   F7 esporta CSV/JSON"), Gold);
    Row(FString::Printf(TEXT("FPS %.0f  (%.2f ms)   GPU %.2f ms"), D->SmoothedFps, D->SmoothedMs, FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles(0))));
    Row(FString::Printf(TEXT("Modello  %s   [%s]   caricamento %.1f s"), *D->ModelLabel, L ? *L->StateText() : TEXT("-"), L ? L->LoadSeconds() : 0.0));
    Row(FString::Printf(TEXT("RAM  gioco %.0f MB   llama-server %.0f MB"), Sy.UeRamMB, Sy.LlamaRamMB));
    Row(Sy.bValid ? FString::Printf(TEXT("VRAM  GPU %.0f / %.0f MB   llama-server %s"), Sy.GpuUsedMB, Sy.GpuTotalMB, Sy.LlamaVramMB > 0 ? *FString::Printf(TEXT("%.0f MB"), Sy.LlamaVramMB) : TEXT("n/d per processo (WDDM)")) : FString(TEXT("VRAM  (nvidia-smi non disponibile)")));
    Row(TEXT("Agenti attivi  Director · Scena · Arthur · Eleanor  (un solo modello condiviso)"));
    Row(FString::Printf(TEXT("Richieste  coda urgente %d  prefetch %d   attiva %s   completate %d"),
        L ? L->Queued(ELLMPriority::Urgent) : 0, L ? L->Queued(ELLMPriority::Prefetch) : 0,
        (L && L->ActiveId()) ? *FString::Printf(TEXT("#%d%s"), L->ActiveId(), L->ActiveIsPrefetch() ? TEXT(" (prefetch)") : TEXT("")) : TEXT("-"), L ? L->Completed() : 0));
    Row(FString::Printf(TEXT("Cache  voci %d   hit %d   miss %d   prefetch usati %d   pregenerati %d   live %d   fallback %d"),
        D->CacheSize(), D->Stats.CacheHits, D->Stats.CacheMisses, D->Stats.PrefetchHits, D->Stats.Pregen, D->Stats.Live, D->Stats.Fallback));
    Row(FString::Printf(TEXT("Prefetch  inviati %d   salvati %d   interrotti %d      Filtri  fughe %d   invenzioni %d"),
        D->Stats.PrefetchSubmitted, D->Stats.PrefetchStored, D->Stats.PrefetchPreempted, D->Stats.LeaksBlocked, D->Stats.InventedBlocked));
    Row(FString::Printf(TEXT("Interrogatori  frasi ripetute scartate %d   risposte sostituite %d   confessioni: dal modello %d, scritte %d"),
        D->Stats.RepeatsDropped, D->Stats.RepeatAnswers, D->Stats.Confessions, D->Stats.ForcedAdmissions));
    Row(FString::Printf(TEXT("Ultima risposta  [%s]  %s / %s   %s"), *M.Source, *M.Kind, *M.Agent, *M.Validation), Gold);
    Row(FString::Printf(TEXT("  TTFT %s   prima frase %s   totale %s   %.1f tok/s   prompt %d tok (%d in cache)"),
        *Ms(M.TtftMs), *Ms(M.FirstSentenceMs), *Ms(M.TotalMs), FMath::Max(0.0, M.TokPerSec), M.PromptTokens, M.CachedTokens));
    for (const auto& KV : D->AllCharacters())
    {
        const FAICharacterDef* C = D->CharDef(KV.Key);
        AMeridianNPC* N = D->Npc(KV.Key);
        const AMeridianNPCController* Ctl = N ? Cast<AMeridianNPCController>(N->GetController()) : nullptr;
        Row(FString::Printf(TEXT("%s  ·  %s  ·  emozione: %s  ·  sospetto %d  fiducia %d  irritazione %d/5  dichiarazioni %d%s"), C ? *C->Name : *KV.Key, Ctl ? *Ctl->ModeName() : TEXT("-"),
            *KV.Value.Emotion, KV.Value.Suspicion, KV.Value.Trust, KV.Value.Annoyance, KV.Value.Claims.Num(), (Ctl && Ctl->NavFallbacks) ? *FString::Printf(TEXT("  nav-fallback %d"), Ctl->NavFallbacks) : TEXT("")), Gold);
        Row(FString::Printf(TEXT("  obiettivo: %s"), *KV.Value.Goal));
        if (const UMeridianPerformer* P = N ? N->Performer.Get() : nullptr)
        {
            const FPerfModel& Pm = P->Model;
            int32 Fe = 0, Vi = 0;
            for (int32 e = 1; e < MeridianPerf::Num; ++e) { if (Pm.Felt[e] > Pm.Felt[Fe]) Fe = e; if (Pm.Visible[e] > Pm.Visible[Vi]) Vi = e; }
            const FPerfActive* Ex = Pm.ActiveExpressions.Num() ? &Pm.ActiveExpressions.Last() : nullptr;
            const FPerfActive* Ge = Pm.ActiveGestures.Num() ? &Pm.ActiveGestures.Last() : nullptr;
            const FPerfActive* Mi = Pm.ActiveMicros.Num() ? &Pm.ActiveMicros.Last() : nullptr;
            Row(FString::Printf(TEXT("  volto  provata %s %.2f   visibile %s %.2f   autocontrollo %.2f   espressività risultante %.2f   pressione %.2f"),
                MeridianPerf::EmoNames[Fe], Pm.Felt[Fe], MeridianPerf::EmoNames[Vi], Pm.Visible[Vi], Pm.Control, Pm.Visible.Max(), Pm.Pressure));
            Row(FString::Printf(TEXT("  espressione %s   micro %s   gesto %s   sguardo %s (%s)"),
                Ex ? *FString::Printf(TEXT("%s %.2f/%.1fs"), *Ex->Id, Ex->Intensity, Ex->In + Ex->Hold + Ex->Out) : TEXT("-"),
                Mi ? *FString::Printf(TEXT("%s %.0fms"), *Mi->Id, (Mi->In + Mi->Hold + Mi->Out) * 1000.f) : TEXT("-"),
                Ge ? *FString::Printf(TEXT("%s %.1fs"), *Ge->Id, Ge->In + Ge->Hold + Ge->Out) : TEXT("-"), *Pm.GazeTarget, *Pm.GazeReason));
            Row(FString::Printf(TEXT("  motivo: %s   ·   %.1f s dall'ultima reazione   ·   performer %.3f ms   ·   ultima voce %s"),
                Pm.LastReason.IsEmpty() ? TEXT("-") : *Pm.LastReason, Pm.LastReactionTime < 0.0 ? -1.0 : Pm.Clock - Pm.LastReactionTime, P->LastTickMs,
                D->LastVoiceCue.IsEmpty() ? TEXT("-") : *D->LastVoiceCue), Muted);
        }
    }
    if (!Target.IsEmpty())
        Row(FString::Printf(TEXT("Bersaglio  %s   stato %s   firma esamina %s"), *Target, *D->StateKey(Target), *D->Signature(Target, TEXT("esamina"))));
    Row(FString::Printf(TEXT("Navigazione  %s"), *D->NavState), Muted);
    Row(FString::Printf(TEXT("Eventi registrati %d   slot %s"), D->Log().Num(), *FPaths::GetCleanFilename(D->SlotDir())), Muted);
    const float X = 22.f * S, LineH = 21.f * S;
    float Y = 70.f * S;
    DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.72f), X - 10.f * S, Y - 8.f * S, 900.f * S, Rows.Num() * LineH + 16.f * S);
    for (const auto& R : Rows) { Text(R.Key, X, Y, R.Value, 0.72f * S); Y += LineH; }
}
