#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "MeridianGameMode.generated.h"

/** Phase VII exploration prototype: first-person character, exploration controller, MS_Entry player start. */
UCLASS(Blueprintable)
class MERIDIANSOCIETY_API AMeridianGameMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    AMeridianGameMode();
};
