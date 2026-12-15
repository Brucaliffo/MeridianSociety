# Phase VII: functional check of F1 (performance overlay), F2 (collision view) and Escape (pause menu) in the packaged build.
# Screenshots of the game window's client area go to Documentation/Office/VII/keys.
param([string]$Exe = "$PSScriptRoot\..\..\Builds\Windows\MeridianSociety\Binaries\Win64\MeridianSociety.exe")
$out = "$PSScriptRoot\..\..\Documentation\Office\VII\keys"; New-Item -ItemType Directory -Force $out | Out-Null
$ff = (Get-ChildItem "$PSScriptRoot\..\..\Saved\RenderTools\imageio_ffmpeg\binaries\*.exe")[0].FullName
Add-Type -AssemblyName System.Windows.Forms
Add-Type @'
using System;using System.Runtime.InteropServices;
public struct RC{public int L,T,R,B;} public struct PT2{public int X,Y;}
public class W2{[DllImport("user32.dll")]public static extern bool GetClientRect(IntPtr h,out RC r);[DllImport("user32.dll")]public static extern bool ClientToScreen(IntPtr h,ref PT2 p);[DllImport("user32.dll")]public static extern bool SetForegroundWindow(IntPtr h);
[DllImport("user32.dll")]public static extern bool SetCursorPos(int x,int y);[DllImport("user32.dll")]public static extern void mouse_event(uint f,int x,int y,uint d,UIntPtr e);
[DllImport("user32.dll")]public static extern void keybd_event(byte vk,byte scan,uint flags,UIntPtr extra);}
'@
$g = Start-Process $Exe -ArgumentList "-windowed -ResX=1280 -ResY=720 -WinX=60 -WinY=60 -nosound" -PassThru
while ($g.MainWindowHandle -eq 0 -and -not $g.HasExited) { Start-Sleep -Milliseconds 200; $g.Refresh() }
Start-Sleep -Seconds 10
$h = $g.MainWindowHandle
function Shot($name) {
  $r = New-Object RC; [void][W2]::GetClientRect($h, [ref]$r); $p = New-Object PT2; [void][W2]::ClientToScreen($h, [ref]$p)
  & $ff -y -hide_banner -loglevel error -f lavfi -i "ddagrab=output_idx=0:offset_x=$($p.X):offset_y=$($p.Y):video_size=$($r.R)x$($r.B)" -frames:v 1 -vf "hwdownload,format=bgra" "$out\$name.png"
}
function Key([byte]$vk) { [void][W2]::SetForegroundWindow($h); Start-Sleep -Milliseconds 300; [W2]::keybd_event($vk,0,0,[UIntPtr]::Zero); Start-Sleep -Milliseconds 80; [W2]::keybd_event($vk,0,2,[UIntPtr]::Zero); Start-Sleep -Milliseconds 1200 }
[void][W2]::SetForegroundWindow($h); Start-Sleep 1
Shot 'start'
Key 0x70; Shot 'f1_overlay'; Key 0x70
Key 0x71; Shot 'f2_collision'; Key 0x71
Key 0x1B; Shot 'esc_pause'; Key 0x1B; Shot 'esc_resumed'
Key 0x1B
# Click "Quit" in the pause menu. The button is found in the screenshot as the lowest light row of the centred panel.
Shot 'esc_pause_quit'
Add-Type -AssemblyName System.Drawing
$bmp = [System.Drawing.Bitmap]::FromFile((Resolve-Path "$out\esc_pause_quit.png"))
$cx = [int]($bmp.Width / 2); $qy = 0
for ($y = $bmp.Height - 1; $y -gt 0; $y--) { $c = $bmp.GetPixel($cx, $y); if ($c.R -gt 40 -and $c.R -lt 90 -and [math]::Abs($c.R - $c.B) -lt 6) { $qy = $y - 8; break } }
$bmp.Dispose()
$r = New-Object RC; [void][W2]::GetClientRect($h, [ref]$r); $p = New-Object PT2; [void][W2]::ClientToScreen($h, [ref]$p)
[void][W2]::SetCursorPos($p.X + $cx, $p.Y + $qy); Start-Sleep -Milliseconds 400
[W2]::mouse_event(2,0,0,0,[UIntPtr]::Zero); Start-Sleep -Milliseconds 80; [W2]::mouse_event(4,0,0,0,[UIntPtr]::Zero)
if ($g.WaitForExit(15000)) { "Quit button: game exited (code $($g.ExitCode))" } else { "Quit button: game still running"; Stop-Process -Id $g.Id }
Get-ChildItem $out | Select-Object Name, Length
