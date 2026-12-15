"""Phase VII-B exterior audit. (1) Visibility: rays from reachable eye positions (170 cm) through a grid over both window
apertures, against the rendered triangles (glass ignored); every exterior actor hit is 'visible'. (2) Connectivity: visible
pieces whose bounds touch nothing else, or whose group is cut off from the facade/ground, are flagged.
Output: Documentation/Office/VIIB/exterior.json"""
import sys,json,math,numpy as np,collections
sys.path.insert(0,'Scripts/VIIB');import tri as T
ext=T.load('Saved/VIIB/ext/');inn=T.load('Saved/VIIB/')
acts=ext+inn
TR,OWN,_,GL=T.soup(acts,skip=('VI_SkyDome','MS_Surface','EXT_Shower','EXT_Mist'))
TR=TR[~GL];OWN=OWN[~GL]
# window apertures from the glass triangles
glass=np.concatenate([s['tri'].reshape(-1,3) for a in inn if 'Window01' in a['mesh'] for s in a['secs'] if s['blend'] not in ('BLEND_OPAQUE','BLEND_MASKED')])
print('glass x',glass[:,0].min(),glass[:,0].max(),'y',glass[:,1].min(),glass[:,1].max(),'z',glass[:,2].min(),glass[:,2].max())
cells=json.load(open('Documentation/Office/VII/navmap.json'))['cells_list']
eyes=[c for c in cells if c[0]%30==0 and c[1]%30==0]
print('eye positions',len(eyes))
gx=[x for x in np.arange(-145,146,10) if abs(x)>8]
gz=np.arange(glass[:,2].min()+3,glass[:,2].max()-2,12)
gy=glass[:,1].mean()
# bounding-box prefilter for speed: only triangles outside the room or at the window
far=TR[:,:,1].max(1)<-240
TRf=TR[far];OWNf=OWN[far]
hits=collections.Counter();firsts={}
for e in eyes:
  E=np.array([e[0],e[1],170.])
  for x in gx:
    for z in gz:
      d=np.array([x,gy,z])-E;d/=np.linalg.norm(d)
      t,f=T.ray(E,d,TRf);t=np.where(f<0,t,np.inf);k=int(np.argmin(t))
      if np.isfinite(t[k]):
        a=acts[OWNf[k]];hits[a['name']]+=1
print('rays',len(eyes)*len(gx)*len(gz),'distinct actors hit',len(hits))
vis={n for n in hits}
byname={a['name']:a for a in ext}
def box(a):return a['lo'],a['hi']
def touch(a,b,eps=1.5):
  return np.all(a['lo']<=b['hi']+eps) and np.all(b['lo']<=a['hi']+eps)
E=[a for a in ext if not a['hidden']]
adj={a['name']:[b['name'] for b in E if b is not a and touch(a,b)] for a in E}
# ground/facade anchor: anything reaching below the street level or a big facade block
anchor={a['name'] for a in E if a['lo'][2]<-300}
seen=set(anchor);stack=list(anchor)
while stack:
  n=stack.pop()
  for m in adj[n]:
    if m not in seen:seen.add(m);stack.append(m)
out=[]
for n in sorted(vis):
  if n not in byname:continue
  a=byname[n]
  flags=[]
  if not adj[n]:flags.append('touches nothing')
  elif n not in seen:flags.append('group not connected to the street/facade')
  out.append(dict(name=n,label=a['label'],mesh=a['mesh'].split('/')[-1].split('.')[0],rays=hits[n],lo=[round(v,1) for v in a['lo']],hi=[round(v,1) for v in a['hi']],flags=flags))
json.dump(out,open('Documentation/Office/VIIB/exterior.json','w'),indent=1)
print('visible exterior actors',len(out))
for r in out:
  if r['flags']:print(r)
print(collections.Counter(r['label'] for r in out))
