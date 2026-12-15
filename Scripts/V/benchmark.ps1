# Phase V standalone benchmark: same view (C_Wide via BugItGo + matching FOV) in any map, production or maximum Lumen tier.
# powershell -File Scripts/V/benchmark.ps1 -Map /Game/Meridian/VSlice/L_DeskStudy -Width 1920 -Tier prod
param([string]$Map='/Game/Meridian/VSlice/L_DeskStudy',[int]$Width=1920,[string]$Tier='prod',[int]$Frames=1250)
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../..").Path
$exe="C:/Program Files/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe"
$height=[int]($Width*9/16)
$name=($Map.Split('/')[-1])+"-$Tier-$Width"
$log="VBench-$name.log"
# C_Wide: (-150,40,150) looking at (60,-90,70); 24 mm on a 36 mm sensor = 73.74 deg horizontal FOV
$view='BugItGo -150 40 150 -17.95 -31.76 0,fov 73.74'
$max=''
if($Tier -eq 'max'){
 $max=',r.Lumen.HardwareRayTracing 1,r.Lumen.HardwareRayTracing.LightingMode 2,r.Lumen.ScreenProbeGather.DownsampleFactor 8,r.Lumen.ScreenProbeGather.TracingOctahedronResolution 16,r.Lumen.Reflections.DownsampleFactor 1,r.Lumen.Reflections.MaxRoughnessToTrace 1,r.Lumen.TraceMeshSDFs 0,r.Shadow.Virtual.SMRT.RayCountLocal 16,r.Shadow.Virtual.SMRT.SamplesPerRayLocal 16,r.ContactShadows 1,r.Nanite.MaxPixelsPerEdge 0.5,r.Lumen.TranslucencyReflections.FrontLayer.Enable 1'
}
$argsLine=$root+'/MeridianSociety.uproject '+$Map+' -game -windowed -ResX='+$Width+' -ResY='+$height+' -ForceRes -Unattended -NoSound -nosplash -NoLiveCoding -NoVSync -csvCaptureFrames='+$Frames+' -csvNameOverride='+$name+' -Log='+$log+' -ExecCmds="EnableCheats,t.MaxFPS 0,r.ScreenPercentage 100,r.DynamicRes.OperationMode 0,'+$view+$max+',Shot" -ExitAfterCsvProfiling'
$proc=Start-Process $exe -ArgumentList $argsLine -WindowStyle Hidden -PassThru
$proc.WaitForExit()
Write-Output "$name exit $($proc.ExitCode)"
