"""Phase VII-B z-fighting audit: rendered triangles of different actors that lie in the same plane, face the same way
and overlap (they would flicker). Output: Documentation/Office/VIIB/coplanar.json"""
import sys,json,numpy as np,collections
sys.path.insert(0,'Scripts/VIIB');import tri as T
acts=T.load(sys.argv[1] if len(sys.argv)>1 else 'Saved/VIIB/')
rows=[]
for i,a in enumerate(acts):
  if a['hidden'] or a['label'] in ('MS_Cinder','MS_SmokeVeil','MS_Ash'):continue
  for s in a['secs']:
    t=s['tri'];n=-np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);ar=np.linalg.norm(n,axis=1);ok=ar>0.02
    n=n[ok]/ar[ok,None];t=t[ok]
    off=(n*t[:,0]).sum(1)
    for k in range(len(t)):rows.append((i,round(n[k,0],2),round(n[k,1],2),round(n[k,2],2),round(off[k]*20)/20,t[k]))
g=collections.defaultdict(list)
for i,nx,ny,nz,o,t in rows:g[(nx,ny,nz,o)].append((i,t))
found=collections.Counter()
for key,lst in g.items():
  owners={i for i,_ in lst}
  if len(owners)<2:continue
  n=np.array(key[:3]);ax=int(np.argmax(np.abs(n)));keep=[d for d in range(3) if d!=ax]
  boxes=[(i,t[:,keep].min(0),t[:,keep].max(0)) for i,t in lst]
  for x in range(len(boxes)):
    i,l1,h1=boxes[x]
    for y in range(x+1,len(boxes)):
      j,l2,h2=boxes[y]
      if i==j:continue
      ov=np.minimum(h1,h2)-np.maximum(l1,l2)
      if np.all(ov>0.5):found[(acts[min(i,j)]['label'],acts[max(i,j)]['label'],key)]+=float(ov[0]*ov[1])
out=[dict(a=a,b=b,normal=k[:3],offset=k[3],overlap_cm2=round(v,1)) for (a,b,k),v in sorted(found.items(),key=lambda t:-t[1])]
json.dump(out,open(sys.argv[2] if len(sys.argv)>2 else 'Documentation/Office/VIIB/coplanar.json','w'),indent=1)
for r in out[:40]:print(r)
print(len(out),'coplanar overlapping pairs')
