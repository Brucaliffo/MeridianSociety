# Phase VII performance capture: runs the scripted tour in the packaged build at each resolution / upscaling setting
# and collects Saved/Tour/<tag>.csv from the build. Usage: powershell -File Scripts/VII/perf.ps1
param([string]$Exe = "$PSScriptRoot\..\..\Builds\Windows\MeridianSociety.exe")
$runs = @(
  @{tag='native_1080'; x=1920; y=1080; sp=100},
  @{tag='native_1440'; x=2560; y=1440; sp=100},
  @{tag='native_2160'; x=3840; y=2160; sp=100},
  @{tag='tsr67_1440';  x=2560; y=1440; sp=66.7},
  @{tag='tsr67_2160';  x=3840; y=2160; sp=66.7},
  @{tag='tsr50_2160';  x=3840; y=2160; sp=50}
)
$saved = Join-Path (Split-Path $Exe) 'MeridianSociety\Saved\Tour'
# Warm-up pass first so the shader pipeline cache is built before any measured run.
$runs = @(@{tag='warmup'; x=1920; y=1080; sp=100}) + $runs
foreach ($r in $runs) {
  # The display is 3440x1440: 4K cannot be a window, so 2160p runs render offscreen at the full 3840x2160.
  $mode = if ($r.y -gt 1440) { '-RenderOffscreen' } else { '-windowed -WinX=0 -WinY=0' }
  $args = "$mode -ResX=$($r.x) -ResY=$($r.y) -MeridianSP=$($r.sp) -MeridianTour -MeridianTourQuit -MeridianTourTag=$($r.tag) -nosound"
  Write-Host "run $($r.tag)"
  $p = Start-Process $Exe -ArgumentList $args -PassThru
  if (-not $p.WaitForExit(240000)) { Stop-Process -Id $p.Id; Write-Host "timeout $($r.tag)" }
  Start-Sleep -Seconds 3
}
Get-ChildItem $saved
