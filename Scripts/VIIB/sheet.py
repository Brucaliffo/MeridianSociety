"""Contact sheet of inspection shots: python sheet.py <dir> <out.jpg> name1 name2 ... (4 per row, 640x360 tiles, labelled)"""
import sys
from PIL import Image,ImageDraw
d,out,names=sys.argv[1],sys.argv[2],sys.argv[3:]
W,H=int(640*1),360
cols=min(4,len(names));rows=(len(names)+cols-1)//cols
s=Image.new('RGB',(cols*W,rows*H))
for i,n in enumerate(names):
  im=Image.open(f'{d}/{n}.png').convert('RGB').resize((W,H))
  ImageDraw.Draw(im).text((6,4),n,fill=(255,255,0))
  s.paste(im,((i%cols)*W,(i//cols)*H))
s.save(out,quality=88)
