param([int]$Width=1920,[int]$Frames=1250)
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../..").Path
$exe="C:/Program Files/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe"
$height=[int]($Width*9/16)
$stamp=Get-Date -Format yyyyMMddHHmmss
$log="OfficeBench$stamp.log"
$argsLine=$root+'/MeridianSociety.uproject /Game/Meridian/Maps/L_DetectiveOffice -game -windowed -ResX='+$Width+' -ResY='+$height+' -ForceRes -Unattended -NoSound -nosplash -NoLiveCoding -NoVSync -csvCaptureFrames='+$Frames+' -Log='+$log+' -ExecCmds="EnableCheats,t.MaxFPS 0,r.ScreenPercentage 100,r.DynamicRes.OperationMode 0,ViewActor CineCameraActor_4,stat fps,Shot" -ExitAfterCsvProfiling'
$proc=Start-Process $exe -ArgumentList $argsLine -WindowStyle Hidden -PassThru
Write-Output "$($proc.Id) $log"

