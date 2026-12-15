# Contact sheet of the latest study renders: python Scripts/VI/sheet.py A B ... out.jpg
import sys;from PIL import Image
cf=sys.argv[1:-1];g=Image.new('RGB',(1920,360*len(cf)))
for r,c in enumerate(cf):
  for i in range(3):g.paste(Image.open(f'Saved/Reel/VI/{c}/{i:05d}.png').convert('RGB').resize((640,360)),(i*640,r*360))
g.save(sys.argv[-1],quality=88)
