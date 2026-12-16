#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "MeridianGameMode.generated.h"

/**
 * Phase VII exploration prototype: first-person character, exploration controller, MS_Entry player start.
 * Phase VIII-0 (experiment branch): also spawns the local AI sandbox Director and its HUD, unless -MeridianAI=0.
 */
UCLASS(Blueprintable)
class MERIDIANSOCIETY_API AMeridianGameMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    AMeridianGameMode();
    virtual void StartPlay() override;
};
