"""Copy the study renders into Documentation/Office/VI and measure them: PYTHONPATH=Saved/RenderTools python Scripts/VI/collect.py"""
import json,shutil,numpy as np
from PIL import Image
cfg=json.load(open('Scripts/VI/configs.json',encoding='utf-8'));out={}
def merged(c):
  P=cfg['configs'][c]
  if 'base' not in P:return P
  B=dict(merged(P['base']));B.update({k:v for k,v in P.items() if k!='base'});return B
for c in cfg['configs']:
  for i,s in enumerate(cfg['shots']):
    src=f'Saved/Reel/VI/{c}/{i:05d}.png';dst=f'Documentation/Office/VI/{c}-{s}.png';shutil.copy(src,dst)
    im=Image.open(src).convert('RGB');im.resize((960,540),Image.LANCZOS).save(f'Documentation/Office/VI/thumbs/{c}-{s}.jpg',quality=90)
    a=np.asarray(im,np.float32);y=a@[0.2126,0.7152,0.0722]
    sh=cfg['shots'][s];P=merged(c);ev=P['ev100']+P.get('shot_ev',{}).get(s,0)
    out[f'{c}-{s}']=dict(median=round(float(np.median(y)),1),mean=round(float(y.mean()),1),black=round(float((y<=3).mean()*100),1),clip=round(float((a.max(-1)>=254).mean()*100),2),
      ev100=round(ev,2),iso=int(round(100*sh['fstop']**2*cfg['shutter']/2**ev,-2)),fstop=sh['fstop'],focal=sh['focal'])
json.dump(out,open('Documentation/Office/VI/stats.json','w'),indent=1)
for k,v in out.items():print(k,v)
