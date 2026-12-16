# Phase VIII-0 benchmark: runs every AI scenario in the packaged build, for each local model, at 1920x1080 windowed
# (the Phase VII reference resolution). Results: <build>\MeridianSociety\Saved\AISandbox\bench\<tag>.json (+ metrics CSV/JSON)
# and the frame CSV of the scripted tour in <build>\MeridianSociety\Saved\Tour\ai_<tag>.csv.
# Usage: powershell -File Scripts/VIII0/bench.ps1 [-Models qwen3-4b,qwen3-8b] [-Scenarios ambient,interrogation]
param(
  [string]$Exe = "$PSScriptRoot\..\..\Builds\VIII0\Windows\MeridianSociety.exe",
  [string[]]$Models = @('qwen3-1.7b', 'qwen3-4b', 'qwen3-8b'),
  [string[]]$Scenarios = @('idle', 'ambient', 'interrogation', 'reaction', 'prefetch'),
  [switch]$NoBaseline
)
$common = '-windowed -WinX=0 -WinY=0 -ResX=1920 -ResY=1080 -nosound'
function Invoke-Run([string]$Tag, [string]$Extra) {
  Write-Host "run $Tag"
  $p = Start-Process $Exe -ArgumentList "$common $Extra" -PassThru
  if (-not $p.WaitForExit(420000)) { Stop-Process -Id $p.Id -Force; Write-Host "timeout $Tag" }
  Get-Process llama-server -ErrorAction SilentlyContinue | Where-Object { $_.Path -like '*MeridianSociety*' } | Stop-Process -Force
  Start-Sleep -Seconds 4
}
if (-not $NoBaseline) {
  Invoke-Run 'warmup' '-MeridianAI=0 -MeridianTour -MeridianTourQuit -MeridianTourTag=ai_warmup'
  Invoke-Run 'noai' '-MeridianAI=0 -MeridianTour -MeridianTourQuit -MeridianTourTag=ai_noai'
  Invoke-Run 'nomodel' '-MeridianAIBench=idle -MeridianNoLLM -MeridianAITag=nomodel'
}
foreach ($m in $Models) {
  foreach ($s in $Scenarios) {
    $tag = "$($s)_$m"
    Invoke-Run $tag "-MeridianAIBench=$s -MeridianModel=$m -MeridianAITag=$tag"
  }
}
