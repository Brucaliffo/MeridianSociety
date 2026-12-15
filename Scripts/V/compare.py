"""Phase V comparisons (host): python Scripts/V/compare.py   (PYTHONPATH=Saved/RenderTools)
Reads Saved/Reel/V/{B,A,X}_* and writes Documentation/Office/V/{Stills,Compare,Macro,Crops}/ + compare.json."""
import json, numpy as np, pathlib
from PIL import Image, ImageDraw, ImageFont
R=pathlib.Path('Saved/Reel/V');D=pathlib.Path('Documentation/Office/V')
cams=json.loads((D/'cameras.json').read_text())
SH=cams['order'];MA=cams['macro_order']
CF=['Lumen','LumenMax','PT512','PT1024']
LAB={'Lumen':'Lumen produzione','LumenMax':'Lumen HWRT massimo','PT512':'Path Tracer 512','PT1024':'Path Tracer 1024'}
F=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',30)
for s in ['Stills','Compare','Macro','Crops','Before']:(D/s).mkdir(parents=True,exist_ok=True)
def load(tag,i):return np.asarray(Image.open(R/tag/('%05d.png'%i)).convert('RGB'),np.float32)
def lum(a):return (a/255.)**2.2@np.array([.2126,.7152,.0722])
def metrics(a,b):
  d=np.abs(a-b).mean(-1)
  return dict(mae=round(float(d.mean()),2),over10=round(float((d>10).mean()*100),2),lumRatio=round(float(lum(a).mean()/max(lum(b).mean(),1e-6)),3))
def label(im,t):
  d=ImageDraw.Draw(im);w=d.textlength(t,font=F);d.rectangle((0,0,w+28,48),fill=(0,0,0));d.text((14,6),t,font=F,fill=(235,230,220));return im
out={'shots':{},'macro':{}}
for i,s in enumerate(SH):
  r={}
  for st in 'BA':
    ref=load(st+'_PT1024',i)
    r[st]={c:metrics(load(st+'_'+c,i),ref) for c in CF[:-1]}
  # before/after with the reference renderer and with production Lumen
  for c in ['PT1024','Lumen']:
    b=Image.open(R/('B_'+c)/('%05d.png'%i)).convert('RGB');a=Image.open(R/('A_'+c)/('%05d.png'%i)).convert('RGB')
    b.save(D/'Before'/f'{s}-{c}-before.jpg',quality=92);a.save(D/'Before'/f'{s}-{c}-after.jpg',quality=92)
  # renderer grid (after), 1920 wide
  for st in 'BA':
    g=Image.new('RGB',(1920,1080))
    for k,c in enumerate(CF):g.paste(label(Image.open(R/(st+'_'+c)/('%05d.png'%i)).convert('RGB').resize((960,540),Image.LANCZOS),LAB[c]),((k%2)*960,(k//2)*540))
    g.save(D/'Compare'/f'{s}-{"before" if st=="B" else "after"}-renderers.jpg',quality=90)
  Image.open(R/'A_PT1024'/('%05d.png'%i)).save(D/'Stills'/f'{s}.png')
  out['shots'][s]=r
for i,s in enumerate(MA):
  ref=load('X_PT512',i)
  out['macro'][s]={c:metrics(load('X_'+c,i),ref) for c in ['Lumen','LumenMax']}
  Image.open(R/'X_PT512'/('%05d.png'%i)).save(D/'Macro'/f'{s}.png')
  g=Image.new('RGB',(1920*3//2,540))
  for k,c in enumerate(['Lumen','LumenMax','PT512']):g.paste(label(Image.open(R/('X_'+c)/('%05d.png'%i)).convert('RGB').resize((960,540),Image.LANCZOS),LAB[c]),(k*960,0))
  g.save(D/'Compare'/f'{s}-macro-renderers.jpg',quality=90)
# 100% crops (1:1 pixels from the 4K frames) where the limitation analysis is made
CROPS=json.loads((D/'crops.json').read_text()) if (D/'crops.json').exists() else {}
for name,(shot,x,y) in CROPS.items():
  i=SH.index(shot);tiles=[]
  for tag in ['B_Lumen','B_PT1024','A_Lumen','A_PT1024']:
    im=Image.open(R/tag/('%05d.png'%i)).convert('RGB').crop((x,y,x+640,y+640));tiles.append(label(im,{'B_Lumen':'Prima \u00b7 Lumen','B_PT1024':'Prima \u00b7 PT1024','A_Lumen':'Dopo \u00b7 Lumen','A_PT1024':'Dopo \u00b7 PT1024'}[tag]))
  g=Image.new('RGB',(1280,1280))
  for k,t in enumerate(tiles):g.paste(t,((k%2)*640,(k//2)*640))
  g.save(D/'Crops'/f'{name}.jpg',quality=92)
# sampling noise of PT512 against PT1024
out['ptNoise']={s:metrics(load('A_PT512',i),load('A_PT1024',i))['mae'] for i,s in enumerate(SH)}
(D/'compare.json').write_text(json.dumps(out,indent=1))
print(json.dumps(out,indent=1))
