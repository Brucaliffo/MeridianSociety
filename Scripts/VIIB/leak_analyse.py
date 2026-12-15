"""Phase VII-B see-through analysis: compare the magenta-sky and green-sky unlit renders of the same player-eye camera.
Pixels that change show the sky through the geometry. Writes per-frame counts and highlighted crops.
python leak_analyse.py <tag>  (reads Saved/VIIB/<tag>_M and _G, poses from Saved/VIIB/leak_args.json)"""
import sys,json,os,numpy as np
from PIL import Image
tag=sys.argv[1];A=f'Saved/VIIB/{tag}_M';B=f'Saved/VIIB/{tag}_G'
poses=json.load(open(sys.argv[2] if len(sys.argv)>2 else 'Saved/VIIB/leak_args.json'))['poses']
out=f'Saved/VIIB/{tag}_hits';os.makedirs(out,exist_ok=True)
rows=[];total=0
for i,p in enumerate(poses):
  fa=f'{A}/{i:04d}.png';fb=f'{B}/{i:04d}.png'
  if not os.path.exists(fa):continue
  a=np.asarray(Image.open(fa).convert('RGB')).astype(int);b=np.asarray(Image.open(fb).convert('RGB')).astype(int)
  dd=a-b;d=np.abs(dd).sum(2)
  # the sky term flips magenta (R,B up, G down) to green: only that signature counts; flames and animated emissives do not
  m=(dd[...,0]>8)&(dd[...,2]>8)&(dd[...,1]<-8)
  n=int(m.sum());total+=n
  rows.append(dict(i=i,name=p[0],pixels=n,max_diff=int(d.max())))
  if n:
    ys,xs=np.nonzero(m)
    im=Image.fromarray(np.where(m[...,None],np.array([255,0,255]),(a*0.6).astype(int)).astype(np.uint8))
    im.resize((960,540),Image.BOX).save(f'{out}/{i:04d}_{p[0]}.jpg',quality=85)
    rows[-1].update(bbox=[int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())])
json.dump(dict(total=total,frames=rows),open(f'Saved/VIIB/{tag}.json','w'),indent=1)
bad=[r for r in rows if r['pixels']]
print('frames',len(rows),'with see-through pixels',len(bad),'total pixels',total)
for r in sorted(bad,key=lambda r:-r['pixels'])[:40]:print(r['i'],r['name'],r['pixels'],r.get('bbox'))
