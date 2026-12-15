#include "MeridianGameMode.h"
#include "MeridianCharacter.h"
#include "MeridianPlayerController.h"

AMeridianGameMode::AMeridianGameMode()
{
    DefaultPawnClass = AMeridianCharacter::StaticClass();
    PlayerControllerClass = AMeridianPlayerController::StaticClass();
}
