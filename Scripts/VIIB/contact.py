"""Phase VII-B contact audit on the rendered triangles: for every interior object, the gap between its lowest rendered
vertices and the surface beneath (objects on floors, furniture, shelves, desk, mantel), and for wall-mounted objects the
gap between their rearmost rendered vertices and the wall. Output: Documentation/Office/VIIB/contact.json"""
import sys,json,numpy as np
sys.path.insert(0,'Scripts/VIIB');import tri as T
acts=T.load(sys.argv[1] if len(sys.argv)>1 else 'Saved/VIIB/')
SHELL=('Wall_Module','Floor_Module','Celing_Module','MS_FloorSupport')
WALLMOUNT={'MS_SM_PaintingLong':(0,1,0),'MS_SM_PaintingSquare':(0,1,0),'MS_Mesh_Wall_Lamp_01':(0,1,0)}
def wallmount(a):
  if a['label'] in WALLMOUNT:return np.array(WALLMOUNT[a['label']],float)
  if a['label']=='MS_SM_PaintingMedium':return np.array((0,1,0.)) if a['hi'][1]>230 else np.array((1,0,0.))
  return None
skip_lbl=('MS_Cinder','MS_SmokeVeil','MS_Surface','VI_SkyDome')
res=[]
for i,a in enumerate(acts):
  L=a['label']
  if a['hidden'] or any(s in a['mesh'] for s in SHELL) or L in skip_lbl or L in ('MS_FloorSupport',):continue
  others=[j for j,b in enumerate(acts) if j!=i and not b['hidden'] and b['label'] not in skip_lbl and np.all(b['lo']<a['hi']+40) and np.all(b['hi']>a['lo']-40)]
  if not others:continue
  tri=np.concatenate([s['tri'] for j in others for s in acts[j]['secs']])
  own=np.concatenate([np.full(len(s['tri']),j) for j in others for s in acts[j]['secs']])
  v=a['verts'];wm=wallmount(a)
  if wm is not None:
    ax=int(np.argmax(np.abs(wm)));back=v[v[:,ax]>a['hi'][ax]-0.4]
    pts=back[np.linspace(0,len(back)-1,min(80,len(back))).astype(int)]
    d=wm
  else:
    bot=v[v[:,2]<a['lo'][2]+0.4]
    pts=bot[np.linspace(0,len(bot)-1,min(80,len(bot))).astype(int)];d=np.array((0,0,-1.))
  gaps=[];sup={}
  for p in pts:
    o=p-d*10.                       # start 10 cm inside/above, so sunk contact is measured as negative gap
    t,f=T.ray(o,d,tri)
    # the first surface facing the object (front face) beyond the object's own rearmost point
    t=np.where(f<0,t,np.inf);k=int(np.argmin(t))
    if np.isinf(t[k]) or t[k]>40:continue
    g=t[k]-10.;gaps.append(g);sup[acts[own[k]]['label']]=sup.get(acts[own[k]]['label'],0)+1
  if not gaps:res.append(dict(name=a['name'],label=L,kind='wall' if wm is not None else 'rest',samples=len(pts),hits=0,support=None));continue
  g=np.array(gaps)
  res.append(dict(name=a['name'],label=L,mesh=a['mesh'].split('/')[-1].split('.')[0],kind='wall' if wm is not None else 'rest',samples=len(pts),hits=len(g),
    min_gap=round(float(g.min()),2),median_gap=round(float(np.median(g)),2),max_sink=round(float(-g.min()) if g.min()<0 else 0.,2),
    support=max(sup,key=sup.get),bottom_z=round(float(a['lo'][2]),2)))
json.dump(res,open(sys.argv[2] if len(sys.argv)>2 else 'Documentation/Office/VIIB/contact.json','w'),indent=1)
flag=[r for r in res if r.get('hits') and (r['min_gap']>0.3 or r['min_gap']<-2.0)]
for r in sorted(flag,key=lambda r:-abs(r['min_gap'])):print(f"{r['label'][:30]:30} {r['name'][-12:]:12} {r['kind']:4} gap min {r['min_gap']:7.2f} med {r['median_gap']:7.2f} hits {r['hits']}/{r['samples']} on {r['support']}")
print('no support found:',[r['label'] for r in res if not r.get('hits')])
print(len(res),'objects,',len(flag),'flagged')
