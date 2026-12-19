Add-Type -AssemblyName System.Drawing
$d='C:\Users\User\Documents\ChatGPT\MeridianSociety\Saved\ClaudeVest'
$o=New-Object System.Drawing.Bitmap 1500,1000; $g=[System.Drawing.Graphics]::FromImage($o); $g.Clear([System.Drawing.Color]::FromArgb(40,40,40))
$f=New-Object System.Drawing.Font('Segoe UI',20,[System.Drawing.FontStyle]::Bold); $b=[System.Drawing.Brushes]::White
$r=0
foreach($t in 'old','new'){ $j=0
  foreach($y in '000','035','180'){ $a=[System.Drawing.Image]::FromFile("$d\cy_${t}_$y.png"); $g.DrawImage($a,$j*500,$r*500,400,500); $a.Dispose(); $j++ }
  $r++ }
$g.DrawString('PRIMA',$f,$b,10,10); $g.DrawString('ADESSO (cartamodello 1903, cucito)',$f,$b,10,510)
$o.Save("$d\compare_vest.jpg",[System.Drawing.Imaging.ImageFormat]::Jpeg)
