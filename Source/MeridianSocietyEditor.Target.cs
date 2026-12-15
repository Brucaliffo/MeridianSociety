using UnrealBuildTool;

public class MeridianSocietyEditorTarget : TargetRules
{
    public MeridianSocietyEditorTarget(TargetInfo target) : base(target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.V8;
        IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_9;
        ExtraModuleNames.Add("MeridianSociety");
    }
}
