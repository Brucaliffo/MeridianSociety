#include "Modules/ModuleManager.h"

class FMeridianModule : public FDefaultGameModuleImpl
{
public:
    virtual void StartupModule() override
    {
        UE_LOG(LogTemp, Display, TEXT("MeridianSociety native module started"));
    }
};
IMPLEMENT_PRIMARY_GAME_MODULE(FMeridianModule, MeridianSociety, "MeridianSociety");
