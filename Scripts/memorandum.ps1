Add-Type -AssemblyName System.Drawing
$b=[Drawing.Bitmap]::new(900,1250)
$g=[Drawing.Graphics]::FromImage($b)
$g.TextRenderingHint=[Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$g.Clear([Drawing.Color]::FromArgb(221,199,155))
$ink=[Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(54,39,28))
$red=[Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(149,42,29))
$rule=[Drawing.Pen]::new($ink,3)
function Write-SheetLine($str,$x,$y,$size,$family='Courier New',$brush=$ink){$font=[Drawing.Font]::new($family,$size);$g.DrawString($str,$font,$brush,$x,$y);$font.Dispose()}
$g.DrawRectangle($rule,36,36,827,1177)
Write-SheetLine 'THE MERIDIAN SOCIETY' 72 87 43 'Times New Roman'
Write-SheetLine 'P R I V A T E   I N Q U I R I E S' 164 178 20
Write-SheetLine "17, Lincoln's Inn Fields, London, W.C." 175 220 17 'Georgia'
$g.DrawLine($rule,68,284,832,284)
Write-SheetLine 'FILE  17 / B' 72 313 20
Write-SheetLine '9 November 1905' 536 313 20
Write-SheetLine 'MEMORANDUM' 228 412 36 'Georgia'
Write-SheetLine 'Re. The disappearance of Mr. Vale' 79 536 23 'Georgia'
$lines=@('The watchman at the river stairs','now denies having seen the cab.','','Retain the enclosed photograph.','Compare the face at the window','with the second plate.','','Do not return the negative.')
for($i=0;$i -lt $lines.Count;$i++){Write-SheetLine $lines[$i] 86 (641+49*$i) 21}
$g.TranslateTransform(485,1080)
$g.RotateTransform(-8)
$g.DrawRectangle([Drawing.Pen]::new($red,5),0,0,323,70)
Write-SheetLine 'CONFIDENTIAL' 9 10 28 'Georgia' $red
$g.Dispose()
$rng=[Random]::new(1905)
for($i=0;$i -lt 60000;$i++){$x=$rng.Next(900);$y=$rng.Next(1250);$c=$b.GetPixel($x,$y);$v=[math]::Min([int]$c.B,$rng.Next(24));$b.SetPixel($x,$y,[drawing.color]::FromArgb($c.R-$v,$c.G-$v,$c.B-$v))}
$b.Save("$PWD/Scripts/Art/T_Memorandum.png",[Drawing.Imaging.ImageFormat]::Png)
$b.Dispose()
