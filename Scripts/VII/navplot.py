"""Top-down plot of a navmap JSON: PYTHONPATH=Saved/RenderTools python Scripts/VII/navplot.py before"""
import json,sys
from PIL import Image,ImageDraw,ImageFont
tag=sys.argv[1];d=json.load(open(f'Documentation/Office/VII/navmap{tag}.json'))
S=2;X0,X1,Y0,Y1=-340,330,-290,260
W,H=(X1-X0)*S,(Y1-Y0)*S
im=Image.new('RGB',(W,H),(18,17,19));dr=ImageDraw.Draw(im)
P=lambda x,y:((x-X0)*S,(Y1-y)*S)   # +X right, +Y up (top view, windows at the bottom)
g=d['grid']/2
for x,y in d['cells_list']:
  a=P(x-g,y+g);b=P(x+g,y-g);dr.rectangle([a,b],fill=(52,92,70))
for k,v in d.get('deep_cells',{}).items():
  for x,y in v:a=P(x-g,y+g);b=P(x+g,y-g);dr.rectangle([a,b],fill=(170,120,40))
f=ImageFont.load_default()
for l,x0,y0,x1,y1,top in d['rects']:
  dr.rectangle([P(x0,y1),P(x1,y0)],outline=(200,190,170));dr.text(P(x0+2,y1-2),l.replace('MS_','').replace('Mesh_','').replace('SM_','')[:16],fill=(220,210,190),font=f)
for x,y in d.get('route',[]):dr.ellipse([P(x-2,y+2),P(x+2,y-2)],fill=(220,60,60))
sx,sy=d['start'];dr.ellipse([P(sx-6,sy+6),P(sx+6,sy-6)],outline=(255,255,255),width=2)
dr.text((8,8),f"walkable {d['area_m2']} m2  capsule r={d['radius']} cm  green=reachable  amber=>8cm visual intrusion  red=tour path  white=MS_Entry",fill=(230,230,230),font=f)
im.save(f'Documentation/Office/VII/navmap{tag}.png');print('ok')
