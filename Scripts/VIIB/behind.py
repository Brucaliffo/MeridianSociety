"""What does a crack in the shell show? For points on every architectural joint (wall corners, in-plane module joints,
wall/ceiling and wall/floor lines, door frame) seen from reachable eyes, remove the shell modules and find what the ray
meets next. Before VII-B: open sky (or the street far away). After: the backing or seam backers, a few cm behind."""
import sys,json,numpy as np
sys.path.insert(0,'Scripts/VIIB');import tri as T
def run(path):
  acts=T.load(path)
  shell=lambda a:any(k in a['mesh'] for k in ('Wall_Module','Celing_Module','Floor_Module','Door01')) or a['label'] in ('MS_FloorSupport',)
  keep=[a for a in acts if not shell(a) and not a['hidden'] and a['label'] not in ('MS_Surface','MS_SmokeVeil','VI_SkyDome')]
  TR=np.concatenate([s['tri'] for a in keep for s in a['secs'] if s['blend'] in ('BLEND_OPAQUE','BLEND_MASKED')])
  OWN=np.concatenate([np.full(len(s['tri']),i) for i,a in enumerate(keep) for s in a['secs'] if s['blend'] in ('BLEND_OPAQUE','BLEND_MASKED')])
  pts=[]
  for x,y in ((300,250),(-300,250),(300,-250),(-300,-250)):pts+=[(x,y,z,'corner') for z in range(20,340,40)]
  pts+=[(0,250,z,'joint N') for z in range(20,340,40)]+[(x,-250,z,'joint S') for x in (-150,150) for z in range(20,340,40)]+[(0,-250,z,'joint S') for z in (20,60,100,300)]
  pts+=[(300,0,z,'joint E') for z in range(20,340,40)]+[(-300,y,z,'joint W') for y in (-83.33,83.33) for z in range(20,340,40)]
  pts+=[(x,250,340,'ceiling line') for x in range(-280,290,80)]+[(300,y,340,'ceiling line') for y in range(-230,240,80)]
  pts+=[(x,250,0,'floor line') for x in range(-280,290,80)]+[(-300,y,0,'floor line') for y in (-200,-120,120,200)]
  eyes=[(0,0,167),(-150,100,167),(150,-150,167),(200,150,167),(-200,-150,167)]
  res={}
  for e in eyes:
    e=np.array(e,float)
    for x,y,z,k in pts:
      p=np.array((x,y,z),float);d=p-e;L=np.linalg.norm(d);d/=L
      t,f=T.ray(e,d,TR);t=np.where(t>L-2,t,np.inf);i=int(np.argmin(t))   # first surface at or beyond the joint
      what='sky' if not np.isfinite(t[i]) else keep[OWN[i]]['label'];dist=None if what=='sky' else round(float(t[i]-L),1)
      if what.startswith('EXT') and dist>100:what='street (far)'
      r=res.setdefault(k,{});r[what]=r.get(what,0)+1
  return res
out={'before':run('Saved/VIIB/'),'after':run('Saved/VIIB/after/')}
for k in out:print(k);[print('  ',j,v) for j,v in out[k].items()]
json.dump(out,open('Documentation/Office/VIIB/behind_joints.json','w'),indent=1)
