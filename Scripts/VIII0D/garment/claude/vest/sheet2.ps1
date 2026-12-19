Add-Type -AssemblyName System.Drawing
$d='C:\Users\User\Documents\ChatGPT\MeridianSociety\Saved\ClaudeVest'
$o=New-Object System.Drawing.Bitmap 1600,500; $g=[System.Drawing.Graphics]::FromImage($o); $j=0
foreach($n in 'cy_new_000','cy_new_035','cy_new_180','cy_new_020c'){ $a=[System.Drawing.Image]::FromFile("$d\$n.png"); $g.DrawImage($a,$j*400,0,400,500); $a.Dispose(); $j++ }
$o.Save("$d\vest_pilot.jpg",[System.Drawing.Imaging.ImageFormat]::Jpeg)
