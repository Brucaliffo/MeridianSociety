param($pattern,$out,$w=450,$h=675)
Add-Type -AssemblyName System.Drawing
$f=Get-ChildItem $pattern|sort Name
$o=New-Object System.Drawing.Bitmap ($w*$f.Count),$h; $g=[System.Drawing.Graphics]::FromImage($o); $i=0
foreach($x in $f){$a=[System.Drawing.Image]::FromFile($x.FullName); $g.DrawImage($a,$i*$w,0,$w,$h); $a.Dispose(); $i++}
$o.Save($out,[System.Drawing.Imaging.ImageFormat]::Jpeg)
