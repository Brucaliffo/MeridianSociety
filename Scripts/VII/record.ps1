# Phase VII recording: one unedited take of the scripted first-person tour in the packaged build, 1920x1080 at 60 fps,
# captured from the game window's client area with Desktop Duplication (ffmpeg ddagrab) and NVENC.
param([string]$Exe = "$PSScriptRoot\..\..\Builds\Windows\MeridianSociety\Binaries\Win64\MeridianSociety.exe", [string]$Out = "$PSScriptRoot\..\..\Saved\Reel\VII\exploration_1080p60.mp4")
$ff = (Get-ChildItem "$PSScriptRoot\..\..\Saved\RenderTools\imageio_ffmpeg\binaries\*.exe")[0].FullName
Add-Type @'
using System;using System.Runtime.InteropServices;
public struct RECT{public int L,T,R,B;} public struct PT{public int X,Y;}
public class Win{[DllImport("user32.dll")]public static extern bool GetClientRect(IntPtr h,out RECT r);[DllImport("user32.dll")]public static extern bool ClientToScreen(IntPtr h,ref PT p);}
'@
New-Item -ItemType Directory -Force (Split-Path $Out) | Out-Null
$g = Start-Process $Exe -ArgumentList "-windowed -ResX=1920 -ResY=1080 -WinX=40 -WinY=40 -MeridianTour -MeridianTourQuit -MeridianTourTag=recording -nosound" -PassThru
while ($g.MainWindowHandle -eq 0 -and -not $g.HasExited) { Start-Sleep -Milliseconds 200; $g.Refresh() }
Start-Sleep -Seconds 2
$r = New-Object RECT; [void][Win]::GetClientRect($g.MainWindowHandle, [ref]$r)
$pt = New-Object PT; [void][Win]::ClientToScreen($g.MainWindowHandle, [ref]$pt)
$w = $r.R - $r.L; $h = $r.B - $r.T
Write-Host "client $w x $h at $($pt.X),$($pt.Y)"
$si = New-Object System.Diagnostics.ProcessStartInfo $ff
$si.Arguments = "-y -hide_banner -loglevel error -f lavfi -i ddagrab=output_idx=0:framerate=60:offset_x=$($pt.X):offset_y=$($pt.Y):video_size=$($w)x$($h) -vf hwdownload,format=bgra -c:v h264_nvenc -preset p7 -tune hq -rc vbr -cq 17 -b:v 0 -pix_fmt yuv420p `"$Out`""
$si.RedirectStandardInput = $true; $si.UseShellExecute = $false
$f = [System.Diagnostics.Process]::Start($si)
$g.WaitForExit()
$f.StandardInput.Write('q'); $f.StandardInput.Close(); [void]$f.WaitForExit(30000)
Get-Item $Out | Select-Object Name, Length
