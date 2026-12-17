using UnrealBuildTool;

public class MeridianSociety : ModuleRules
{
    public MeridianSociety(ReadOnlyTargetRules target) : base(target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "AIModule", "NavigationSystem", "GameplayTasks", "Json" });
        PrivateDependencyModuleNames.AddRange(new[] { "Slate", "SlateCore", "RHI", "RenderCore", "PhysicsCore", "Sockets", "Networking", "ImageWrapper", "AnimationCore" });
    }
}
