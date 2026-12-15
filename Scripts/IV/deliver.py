"""PYTHONPATH=Saved/RenderTools python Scripts/IV/deliver.py  (from the project root)
Builds the Phase IV review assets from the final renders in Saved/Reel."""
from pathlib import Path
from PIL import Image
import numpy as np,json,shutil
doc=Path('Documentation/Office/IV');reel=Path('Saved/Reel')
names=['Room','Window','Street','Chesterfield','Hearth','Flame','Desk','Blotter','Chair','Mantel','Register','Corner']
for d in ['Stills','Before','Closeups','Compare']:(doc/d).mkdir(exist_ok=True)
for i,n in enumerate(names):
 shutil.copyfile(reel/'FPrint'/f'{i*3+1:05d}.png',doc/'Stills'/(n+'.png'))
 Image.open(reel/'VBase'/f'{i*3+1:05d}.png').convert('RGB').save(doc/'Before'/(n+'.jpg'),quality=93)
crops={'Leather':(8,(700,450,2500,1650)),'Velvet':(1,(0,250,1300,1450)),'RainGlass':(2,(1700,150,3500,1350)),'Brass':(6,(2650,350,3750,1500)),'Paper':(10,(150,250,2250,1500)),'Walnut':(7,(0,1150,1700,2160)),'Embers':(5,(1100,700,3300,2160)),'Chesterfield':(3,(250,450,2450,1700)),'Clock':(9,(2250,1250,3550,2160)),'Wallpaper':(0,(700,0,2400,1000))}
for n,(i,box) in crops.items():
 Image.open(doc/'Stills'/(names[i]+'.png')).convert('RGB').crop(box).save(doc/'Closeups'/(n+'.png'))
def arr(p):return np.asarray(Image.open(p).convert('RGB')).astype('float32')/255
lin=lambda a:np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
lum=lambda a:(lin(a)*[.2126,.7152,.0722]).sum(-1)
L,P2,P5=[arr(reel/t/'00000.png') for t in ['FLumen','FTracer256','FTracer512']]
for t,n in [('FLumen','Lumen'),('FTracer256','PathTracer256'),('FTracer512','PathTracer512')]:shutil.copyfile(reel/t/'00000.png',doc/'Compare'/(n+'.png'))
mask=np.ones(L.shape[:2],bool)
mask[520:830,1230:1560]=False   # fireplace opening: particles are not path traced
mask[580:700,720:950]=False     # desk photographs render blank in the path tracer
def stats(a,b,m):
 d=abs(a-b).mean(-1)
 la,lb=lum(a),lum(b)
 return dict(meanAbsDiff8bit=round(float(d[m].mean()*255),2),pctPixelsOver10=round(float((d[m]*255>10).mean()*100),2),meanLuminanceRatio=round(float(la[m].mean()/lb[m].mean()),3))
d=abs(L-P5).mean(-1)
Image.fromarray(np.clip(d*255*4,0,255).astype('uint8')).save(doc/'Compare'/'Lumen-vs-PT512-diff.png')
ratio=np.log2((lum(L)+1e-3)/(lum(P5)+1e-3))
heat=np.zeros(L.shape,'float32');heat[...,0]=np.clip(ratio,0,1);heat[...,2]=np.clip(-ratio,0,1);heat[...,1]=0
Image.fromarray((heat*255).astype('uint8')).save(doc/'Compare'/'Lumen-vs-PT512-exposure.png')
out=dict(note='1920x1080, camera MS_Plate0, frame 0. Lumen uses 4 temporal samples; path tracer 256 and 512 spp, no denoise setting changed. Masked: fireplace opening and desk photo frames.',lumenVsPT512=stats(L,P5,mask),lumenVsPT512Unmasked=stats(L,P5,np.ones_like(mask)),pt256VsPT512=stats(P2,P5,mask),regions={})
for n,(y0,y1,x0,x1) in dict(window=(40,460,120,330),bookcase=(130,600,620,1130),desk=(640,860,380,1060),rug=(840,1080,200,1500),hearthSurround=(440,820,1200,1640),wallRight=(100,500,1640,1850)).items():
 m=np.zeros_like(mask);m[y0:y1,x0:x1]=True;m&=mask
 out['regions'][n]=stats(L,P5,m)
(doc/'compare.json').write_text(json.dumps(out,indent=1))
print(json.dumps(out,indent=1))
