param([string]$tag)
Add-Type -AssemblyName System.Drawing
$d='C:\Users\User\Documents\ChatGPT\MeridianSociety\Saved\ClaudeVest'
$o=New-Object System.Drawing.Bitmap 1600,467; $g=[System.Drawing.Graphics]::FromImage($o); $j=0
foreach($y in '000','040','090','180'){ $a=[System.Drawing.Image]::FromFile("$d\${tag}_$y.png"); $g.DrawImage($a,$j*400,0,400,467); $a.Dispose(); $j++ }
$o.Save("$d\${tag}_sheet.jpg",[System.Drawing.Imaging.ImageFormat]::Jpeg)
