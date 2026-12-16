#pragma once
#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "MeridianAIHUD.generated.h"

class AMeridianAIDirector;
class SWidget;
class SEditableTextBox;

/**
 * Sandbox interface: discreet indicator on interactive objects, right-click radial verb menu (SCUMM-style verbs,
 * a second ring for "Usa con"), subtitles, written interrogation box, inventory line and the F3 AI debugger.
 */
UCLASS()
class MERIDIANSOCIETY_API AMeridianAIHUD : public AHUD
{
    GENERATED_BODY()
public:
    virtual void DrawHUD() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;

    // input routed by the player controller
    void OnVerbPressed();
    void OnVerbReleased();
    void OnConfirm();
    bool IsMenuOpen() const { return Stage != 0; }
    bool IsTyping() const { return TypingBox.IsValid(); }
    void MenuMouse(const FVector2D& Delta);
    void ToggleDebug();
    void Export();

    /** Tests and screenshots: open the menu on an object, or the question box, from code. */
    void OpenMenuFor(const FString& Id);
    void OpenQuestionBox(const FString& CharId);
    void CloseQuestionBox();
    /** Screenshots: highlight a verb of the open ring, open the "Usa con" ring, type into the question box. */
    void HoverVerb(const FString& Verb);
    FString HoveredVerb() const;
    void OpenUseWith();
    void SetQuestionText(const FString& Text);
    void SubmitTyped();
    FString Target;

private:
    AMeridianAIDirector* Director() const;
    void TraceTarget();
    void DrawIndicator();
    void DrawMenu();
    void DrawLines();
    void DrawDebug();
    void Ring(float X, float Y, float R, const FLinearColor& C, float Thick, int32 Segments = 48);
    void Text(const FString& S, float X, float Y, const FLinearColor& C, float Scale, bool bCenter = false, UFont* Font = nullptr);
    TArray<FString> Wrap(const FString& S, float MaxWidth, float Scale, UFont* Font);
    void Choose();
    void Submit(const FString& Question);

    float UiScale = 1.f;       // canvas height / 1080, from the last DrawHUD
    int32 Stage = 0;            // 0 closed, 1 verbs, 2 inventory items for "Usa con", 3 inventory items to examine
    FString MenuObject, PendingVerb;
    FVector2D Cursor = FVector2D::ZeroVector;
    int32 Hover = -1;
    float HeldTime = 0.f;
    bool bMoved = false;
    TArray<FString> Items;
    TSharedPtr<SWidget> TypingWidget;
    TSharedPtr<SEditableTextBox> TypingBox;
    FString TypingWith;
};
