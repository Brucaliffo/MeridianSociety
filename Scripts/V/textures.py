"""Phase V period details: procedural textures for the desk slice (host side, Pillow + numpy).
Writes Scripts/V/tex/*.png. Deterministic (fixed seeds)."""
import numpy as np, pathlib, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
out=pathlib.Path('Scripts/V/tex');out.mkdir(exist_ok=True)
F='C:/Windows/Fonts/'
rng=np.random.default_rng(1905)
def noise(n,scales,seed):
  g=np.random.default_rng(seed);acc=np.zeros((n,n),np.float32)
  for s,w in scales:
    m=g.random((max(2,n//s),max(2,n//s))).astype(np.float32)
    acc+=w*np.asarray(Image.fromarray((m*255).astype(np.uint8)).resize((n,n),Image.BICUBIC),np.float32)/255
  return acc/sum(w for _,w in scales)
# 1. Blotting paper (48 x 68 cm leaf): faded teal, cotton fibres, mirrored ink offsets, edge wear.
N=2048;H=int(N*68/48)
base=np.array([44,66,60],np.float32)
f=noise(N,[(256,.5),(32,.3),(4,.2)],1)[:, :];f=np.asarray(Image.fromarray((f*255).astype(np.uint8)).resize((N,H)),np.float32)/255
img=np.clip(base[None,None,:]*(0.86+0.28*f[...,None]),0,255)
# light fading toward the window side and a sun-bleached band
y=np.linspace(0,1,H)[:,None,None];img*=0.94+0.08*y
paper=Image.fromarray(img.astype(np.uint8))
ink=Image.new('L',(N,H),0);d=ImageDraw.Draw(ink)
lines=['Lincoln\u2019s Inn Fields, 9th November','Dear Sir, I beg to acknowledge','the receipt of your letter','respecting the matter at Wapping','I remain, Sir, yours faithfully','Received of Mr. Hartley the sum of','two guineas, being fee in full','Paddington \u2014 4.15 train','Mrs. Abernethy, 3 Calthorpe St.','re: the Lambeth inquiry']
fs=[ImageFont.truetype(F+'FRSCRIPT.TTF',s) for s in (54,62,70)]
random.seed(7)
for k in range(26):
  t=random.choice(lines);x=random.randint(-200,N-300);yy=random.randint(60,H-80)
  layer=Image.new('L',(N,H),0);ImageDraw.Draw(layer).text((x,yy),t,font=random.choice(fs),fill=random.randint(120,230))
  layer=layer.rotate(random.uniform(-6,6),resample=Image.BICUBIC,center=(x,yy))
  ink=Image.fromarray(np.maximum(np.asarray(ink),np.asarray(layer)))
ink=ink.transpose(Image.FLIP_LEFT_RIGHT).filter(ImageFilter.GaussianBlur(1.6))  # offsets read mirrored and bleed into the fibres
# a few soaked blots
bd=ImageDraw.Draw(ink)
for k in range(9):
  cx,cy,r=random.randint(100,N-100),random.randint(100,H-100),random.randint(6,26)
  bd.ellipse((cx-r,cy-r*0.8,cx+r,cy+r*0.8),fill=random.randint(120,200))
ink=ink.filter(ImageFilter.GaussianBlur(2.2))
a=np.asarray(ink,np.float32)[...,None]/255
inkc=np.array([28,30,52],np.float32)
img=np.asarray(paper,np.float32)*(1-a*0.85)+inkc*a*0.85
# worn, slightly grubby edges where hands rest
yy,xx=np.mgrid[0:H,0:N];e=np.minimum(np.minimum(xx,N-1-xx)/N,np.minimum(yy,H-1-yy)/H)
grime=np.clip(1-e/0.06,0,1)**2
img*=1-0.22*grime[...,None]
Image.fromarray(np.clip(img,0,255).astype(np.uint8)).save(out/'T_VS_Blotter.png')
# roughness: blotting paper is very matt; ink-soaked areas slightly less
Image.fromarray(np.clip((0.93-0.12*a[...,0])*255,0,255).astype(np.uint8)).save(out/'T_VS_Blotter_R.png')
# 2. Dust decal (covers the desk top, 180 x 90 cm): fine dust, densest in corners and away from used areas.
W,Hd=2048,1024
fine=noise(W,[(512,.35),(64,.35),(8,.2),(2,.1)],3)[:Hd]
yy,xx=np.mgrid[0:Hd,0:W]/np.array([Hd,W],np.float32)[:,None,None]
edge=np.clip(1-np.minimum(np.minimum(xx,1-xx)*2.2,np.minimum(yy,1-yy)*2.2),0,1)
used=np.exp(-(((xx-0.45)/0.28)**2+((yy-0.55)/0.35)**2))  # writing area is wiped clean by sleeves
dens=np.clip(0.25+0.55*edge**1.5+0.35*(fine-0.5)-0.45*used,0,1)
specks=(rng.random((Hd,W))>0.9985).astype(np.float32)
specks=np.asarray(Image.fromarray((specks*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)),np.float32)/255
alpha=np.clip(dens*0.55+specks*0.8,0,1)
rgba=np.dstack([np.full((Hd,W),150),np.full((Hd,W),142),np.full((Hd,W),128),alpha*255]).astype(np.uint8)
Image.fromarray(rgba,'RGBA').save(out/'T_VS_Dust.png')
# 3. Old ink stain with a darker tide line, plus spatter (decal 20 x 20 cm)
S=1024;yy,xx=np.mgrid[0:S,0:S]/S-0.5
ang=np.arctan2(yy,xx);r=np.hypot(xx,yy)
rad=0.16+0.025*np.sin(ang*3+1)+0.018*np.sin(ang*7)+0.01*np.sin(ang*13+2)
inside=np.clip((rad-r)/0.006,0,1)
tide=np.exp(-((r-rad+0.008)/0.006)**2)
a=np.clip(inside*0.55+tide*0.4,0,1)
for k in range(40):
  cx,cy,rr=rng.normal(0.12,0.12),rng.normal(-0.05,0.12),abs(rng.normal(0.006,0.004))
  a=np.maximum(a,np.clip((rr-np.hypot(xx-cx,yy-cy))/0.002,0,1)*0.8)
a=np.asarray(Image.fromarray((a*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)),np.float32)
rgba=np.dstack([np.full((S,S),18),np.full((S,S),20),np.full((S,S),36),a]).astype(np.uint8)
Image.fromarray(rgba,'RGBA').save(out/'T_VS_InkStain.png')
# 4. Two posted envelopes (laid paper, hand-addressed, postmark, an invented one-penny stamp)
def envelope(name,addr,seed):
  w,h=1400,900;g=np.random.default_rng(seed)
  p=noise(1400,[(128,.5),(16,.3),(2,.2)],seed)[:h]
  col=np.array([206,193,164],np.float32)*(0.92+0.1*p[...,None])
  col[::18,:,:]*=0.985  # laid lines
  im=Image.fromarray(np.clip(col,0,255).astype(np.uint8));d=ImageDraw.Draw(im)
  d.text((330,380),addr[0],font=ImageFont.truetype(F+'FRSCRIPT.TTF',84),fill=(40,36,52))
  for i,l in enumerate(addr[1:]):d.text((420,490+i*95),l,font=ImageFont.truetype(F+'FRSCRIPT.TTF',72),fill=(40,36,52))
  # stamp: plain frame, profile silhouette ellipse, value text (original design)
  sx,sy=1180,60;d.rectangle((sx,sy,sx+150,sy+180),fill=(150,40,48));d.rectangle((sx+10,sy+10,sx+140,sy+170),outline=(235,220,200),width=3)
  d.ellipse((sx+35,sy+35,sx+115,sy+125),fill=(120,28,36));d.text((sx+75,sy+150),'ONE PENNY',font=ImageFont.truetype(F+'GARABD.TTF',22),fill=(235,220,200),anchor='mm')
  # postmark rings and cancel bars
  pm=Image.new('L',(w,h),0);pd=ImageDraw.Draw(pm)
  pd.ellipse((1000,90,1200,290),outline=180,width=5);pd.ellipse((1030,120,1170,260),outline=150,width=3)
  pd.text((1100,190),'LONDON W.C.',font=ImageFont.truetype(F+'GARABD.TTF',22),fill=170,anchor='mm')
  pd.text((1100,222),'NO 9 05',font=ImageFont.truetype(F+'GARABD.TTF',20),fill=170,anchor='mm')
  for i in range(5):pd.line((1210,110+i*30,1380,110+i*30),fill=170,width=7)
  pm=pm.filter(ImageFilter.GaussianBlur(1.1));a=np.asarray(pm,np.float32)[...,None]/255*(0.6+0.4*noise(1400,[(8,1)],seed+1)[:h,:,None])
  arr=np.asarray(im,np.float32)*(1-a)+np.array([30,28,34],np.float32)*a
  # handling: corner soiling, a crease
  yy,xx=np.mgrid[0:h,0:w];arr*=1-0.12*np.exp(-((xx-w)**2+(yy-h)**2)/2e5)[...,None]
  arr[:,int(w*0.62):int(w*0.62)+3]*=0.93
  Image.fromarray(np.clip(arr,0,255).astype(np.uint8)).transpose(Image.ROTATE_180).save(out/f'T_VS_{name}.png')  # Plane UVs: read correctly from the sitter's side
envelope('EnvelopeA',['Mr. J. Hartley, Esq.','14 Great Turnstile','Lincoln\u2019s Inn Fields, W.C.'],11)
envelope('EnvelopeB',['The Meridian Society','Private Inquiries','Lincoln\u2019s Inn Fields, W.C.'],12)
print(sorted(p.name for p in out.iterdir()))
