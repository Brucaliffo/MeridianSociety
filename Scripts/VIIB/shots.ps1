# Phase VII-B: run the inspection shot list in the packaged build at 1920x1080 (native, TSR as the anti-aliaser).
param([string]$Tag = "before", [string]$List = "$PSScriptRoot\..\..\Saved\VIIB\shots.txt")
$exe = "$PSScriptRoot\..\..\Builds\Windows\MeridianSociety\Binaries\Win64\MeridianSociety.exe"
$list = (Resolve-Path $List).Path
$g = Start-Process $exe -ArgumentList "-windowed -ResX=1920 -ResY=1080 -WinX=40 -WinY=40 -nosound -MeridianShots=`"$list`" -MeridianShotTag=$Tag" -PassThru
if (-not $g.WaitForExit(900000)) { Stop-Process -Id $g.Id; "timeout" }
$d = "$PSScriptRoot\..\..\Builds\Windows\MeridianSociety\Saved\Shots\$Tag"
"exit $($g.ExitCode); shots: " + (Get-ChildItem $d -Filter *.png).Count
