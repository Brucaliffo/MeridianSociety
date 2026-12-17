#include "MeridianGameMode.h"
#include "MeridianCharacter.h"
#include "MeridianPlayerController.h"
#include "MeridianAIDirector.h"
#include "MeridianAIHUD.h"
#include "MeridianPerfLab.h"
#include "Engine/World.h"

AMeridianGameMode::AMeridianGameMode()
{
    DefaultPawnClass = AMeridianCharacter::StaticClass();
    PlayerControllerClass = AMeridianPlayerController::StaticClass();
    if (AMeridianAIDirector::EnabledByCommandLine()) HUDClass = AMeridianAIHUD::StaticClass();
}

void AMeridianGameMode::StartPlay()
{
    if (AMeridianAIDirector::EnabledByCommandLine() && GetWorld() && GetWorld()->IsGameWorld())
    {
        FActorSpawnParameters P;
        P.Name = TEXT("MeridianAIDirector");
        GetWorld()->SpawnActor<AMeridianAIDirector>(AMeridianAIDirector::StaticClass(), FTransform::Identity, P);
        if (AMeridianPerfLab::EnabledByCommandLine())
        {
            FActorSpawnParameters L;
            L.Name = TEXT("MeridianPerfLab");
            GetWorld()->SpawnActor<AMeridianPerfLab>(AMeridianPerfLab::StaticClass(), FTransform::Identity, L);
        }
    }
    Super::StartPlay();
}
