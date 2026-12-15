"""Before/after comparison images from the first-person inspection shots (same pose list, packaged build).
python pairs.py <before_dir> <after_dir> <out_dir>
Each pair: before | after at 960x540. Seam pairs add a 3x enlarged crop of the joint, brightened x2.5 in both
(the same gain for both, only to make sub-pixel sky see-through visible to the reader; the game image is untouched)."""
import sys,os
from PIL import Image,ImageDraw,ImageEnhance
B,A,O=sys.argv[1:4];os.makedirs(O,exist_ok=True)
PAIRS={  # name: (title, crop box in 1920x1080 or None)
 'paint_north_oblique_w':('North-wall paintings stood 7 cm off the wall',None),
 'paint_medium_side':('Painting side view: shadow gap closed',None),
 'paint_fireplace_side':('Overmantel painting floated 31 cm in front of the chimney breast',None),
 'paint_fireplace_side2':('Overmantel painting, second angle',None),
 'mantel_front':('Clock and candlesticks hung in the air in front of the mantel shelf',None),
 'mantel_oblique_s':('Mantel from the south',None),
 'mantel_low':('Mantel from below: objects now stand on the shelf',None),
 'desk_close':('Desk items rested 0.3-1.4 cm above the desk; desk 1.5-2.5 cm above the rug',None),
 'floor_overview':('Newspaper floated 34 cm above the rug by the hearth',None),
 'ceiling_centre':('Chandelier hung 4.3 cm below the ceiling',None),
 'window_w_level':('Roof slabs above the mansards read as loose beams (west window)',None),
 'window_e_level':('Roof slabs above the mansards (east window)',None),
 'window_w_up':('West window looking up',None),
 'window_e_up':('East window looking up',None),
 'corner_ne_up':('NE corner: dotted sky line in the wall junction',(810,0,1110,1080)),
 'corner_nw_up':('NW corner',(810,0,1110,1080)),
 'corner_se_up':('SE corner',(810,0,1110,1080)),
 'corner_sw_up':('SW corner',(810,0,1110,1080)),
 'seam_north_mid':('North wall module joint',(810,0,1110,1080)),
 'seam_east_mid':('East wall module joint',(810,0,1110,1080)),
 'skirting_north':('Skirting and dado at the north joint (coplanar trims)',(660,540,1260,1080)),
 'door_frame':('Door frame',(660,0,1260,1080)),
}
def lab(im,t):
  d=ImageDraw.Draw(im);d.rectangle((0,0,im.width,22),fill=(0,0,0));d.text((6,5),t,fill=(255,235,120));return im
for n,(title,crop) in PAIRS.items():
  if not (os.path.exists(f'{B}/{n}.png') and os.path.exists(f'{A}/{n}.png')):print('skip',n);continue
  b=Image.open(f'{B}/{n}.png').convert('RGB');a=Image.open(f'{A}/{n}.png').convert('RGB')
  rows=[(b.resize((960,540)),a.resize((960,540)))]
  if crop:
    w,h=crop[2]-crop[0],crop[3]-crop[1];s=min(960/w,540/h)*1.0
    z=lambda im:ImageEnhance.Brightness(im.crop(crop).resize((int(w*s),int(h*s)),Image.NEAREST)).enhance(2.5)
    zb,za=z(b),z(a);pb=Image.new('RGB',(960,540));pa=Image.new('RGB',(960,540))
    pb.paste(zb,((960-zb.width)//2,(540-zb.height)//2));pa.paste(za,((960-za.width)//2,(540-za.height)//2))
    rows.append((pb,pa))
  out=Image.new('RGB',(1920,540*len(rows)+26),(0,0,0));ImageDraw.Draw(out).text((8,7),title,fill=(255,255,255))
  for i,(x,y) in enumerate(rows):
    out.paste(lab(x,'BEFORE'+(' (crop, x2.5 brightness)' if i else '')),(0,26+540*i));out.paste(lab(y,'AFTER'+(' (crop, x2.5 brightness)' if i else '')),(960,26+540*i))
  out.save(f'{O}/{n}.jpg',quality=86);print('ok',n)
