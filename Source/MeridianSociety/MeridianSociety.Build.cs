using UnrealBuildTool;

public class MeridianSociety : ModuleRules
{
    public MeridianSociety(ReadOnlyTargetRules target) : base(target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput" });
        PrivateDependencyModuleNames.AddRange(new[] { "Slate", "SlateCore", "RHI", "RenderCore", "PhysicsCore" });
    }
}
