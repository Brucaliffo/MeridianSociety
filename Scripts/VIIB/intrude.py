"""Full-footprint intrusion check for every moved object: rendered vertices of OTHER actors that lie inside the object's
own rendered volume (its bounding box shrunk by 2 mm), so a moulding, shelf lip or wall trim passing through it shows
up even where the contact rays did not sample."""
import sys,json,numpy as np
sys.path.insert(0,'Scripts/VIIB');import tri as T
acts=T.load('Saved/VIIB/after/')
log=json.load(open('Documentation/Office/VIIB/applied.json'))
moved={r[1] for r in log if r[2] is not None and not r[0].startswith(('VIIB','MS_SM_Vintage','VI_','MS_Surface','EXT','MS_Sconce','MS_Desk','MS_Pendant'))}
allv=[(j,np.concatenate([s['tri'].reshape(-1,3) for s in a['secs']])) for j,a in enumerate(acts) if a['secs'] and not a['hidden']]
out={}
for i,a in enumerate(acts):
  if a['name'] not in moved:continue
  lo,hi=a['verts'].min(0)+0.2,a['verts'].max(0)-0.2;hits={}
  for j,v in allv:
    if j==i:continue
    m=np.all((v>lo)&(v<hi),axis=1)
    if m.any():hits[acts[j]['label']]=int(m.sum())
  out[a['label']+' '+a['name'][-4:]]=hits;print(f"{a['label'][:28]:28} {a['name'][-4:]} {hits}")
json.dump(out,open('Documentation/Office/VIIB/intrusion_after.json','w'),indent=1)
