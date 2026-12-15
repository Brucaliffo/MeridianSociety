"""Phase VII-B correction planner on the rendered triangles. Computes, per object, the translation that brings its
rendered surface into contact with its support (gap target 0.02 cm; wall-hung objects 0.1 cm), without rotation.
Objects are processed bottom-up so stacked items follow their supports. Writes Saved/VIIB/moves.json.
Wall modules move 0.3 cm into the room first (corner overlap); wall-hung items are measured against that."""
import sys,json,numpy as np
sys.path.insert(0,'Scripts/VIIB');import tri as T
acts=T.load();by={}
for i,a in enumerate(acts):by.setdefault(a['label'],[]).append(i)
SKIP=('MS_SmokeVeil','MS_Surface','VI_SkyDome','MS_Cinder')
def tris_except(ex):
  ex=set(ex);L=[s['tri'] for j,b in enumerate(acts) if j not in ex and not b['hidden'] and b['label'] not in SKIP for s in b['secs']]
  O=[np.full(len(s['tri']),j) for j,b in enumerate(acts) if j not in ex and not b['hidden'] and b['label'] not in SKIP for s in b['secs']]
  return np.concatenate(L),np.concatenate(O)
def samples(v,ax,sign,tol=0.4,n=120):
  m=v[:,ax].max() if sign>0 else v[:,ax].min()
  s=v[np.abs(v[:,ax]-m)<tol]
  return s[np.linspace(0,len(s)-1,min(n,len(s))).astype(int)]
def signed_gap(i,d,TR,OWN,extra=None,lead=0.5):
  """min signed distance along d from the object's extreme vertices to the first surface (negative = penetrating)."""
  a=acts[i];v=a['verts'] if extra is None else a['verts']+extra
  ax=int(np.argmax(np.abs(d)));sign=np.sign(d[ax])
  best=np.inf;who=None
  for p in samples(v,ax,sign):
    t,f=T.ray(p-d*lead,d,TR)                     # from 'lead' cm behind the extreme point, forwards: a support the
    tf=np.where(f<0,t,np.inf);k=int(np.argmin(tf)) # object sinks into (by less than lead) is met first, as a negative gap
    g=tf[k]-lead if np.isfinite(tf[k]) and tf[k]<60 else np.inf
    if g<best:best=g;who=acts[OWN[k]]['label'] if np.isfinite(tf[k]) else None
  return best,who
moves={}
def add(i,dv,why):
  a=acts[i];k=a['name'];m=moves.setdefault(k,dict(label=a['label'],d=[0.,0.,0.],why=[]));m['d']=list(np.array(m['d'])+dv);m['why'].append(why)
DOWN=np.array((0,0,-1.))
# 1. desk: claw feet onto the rug, by the median gap of the lowest feet; everything on the desk follows
desk=by['MS_SM_Desk_01a'][0]
TR,OWN=tris_except([desk])
v=acts[desk]['verts'];bot=v[v[:,2]<acts[desk]['lo'][2]+0.4]
feet={}
for p in bot:
  q=(int(p[0]>44),int(p[1]>-60))
  t,f=T.ray(p+np.array((0,0,.5)),DOWN,TR);t=np.where(f<0,t,np.inf);g=t.min()-0.5
  feet.setdefault(q,[]).append(g)
fg={k:round(float(np.min(g)),2) for k,g in feet.items()}
drop=float(max(fg.values()))-0.05   # every foot reaches the rug; feet over a ruck in the pile press into it
print('desk feet gaps',fg,'lower desk by',round(drop,2))
ontop=[i for i,a in enumerate(acts) if a['lo'] is not None and not a['hidden'] and -3<a['lo'][0] and a['hi'][0]<93 and -153<a['lo'][1] and a['hi'][1]<33 and 79<a['lo'][2]<100 and i!=desk]
for i in [desk]+ontop:add(i,np.array((0,0,-drop)),'desk group lowered onto the rug')
# 2. desk items settle bottom-up onto whatever is under them
shift={i:np.array((0,0,-drop)) for i in [desk]+ontop}
def cur(i):return acts[i]['lo'][2]+shift.get(i,np.zeros(3))[2]
for i in sorted(ontop,key=cur):
  if acts[i]['label']=='MS_Mesh_Manuscript_02':continue   # a loose sheet on the blotter, its corner tucked under the notebook: left as is
  # geometry with all moves so far applied: rebuild the soup with shifted copies
  L=[];O=[]
  for j,b in enumerate(acts):
    if j==i or b['hidden'] or b['label'] in SKIP:continue
    # supports only: things that start lower than this object (and the ledger leaf under the pen)
    if not (cur(j)<cur(i)-0.05 or (acts[i]['label']=='MS_Mesh_Pen' and b['label']=='MS_Register')):continue
    s0=shift.get(j,np.zeros(3))
    for s in b['secs']:L.append(s['tri']+s0);O.append(np.full(len(s['tri']),j))
  TR,OWN=np.concatenate(L),np.concatenate(O)
  g,who=signed_gap(i,DOWN,TR,OWN,extra=shift[i],lead=3.0)
  if np.isfinite(g) and abs(g-0.02)>0.05:
    shift[i]=shift[i]+np.array((0,0,-(g-0.02)));add(i,np.array((0,0,-(g-0.02))),f'settled on {who} (was {g:+.2f} cm)')
  print(f"  {acts[i]['label'][:26]:26} gap {g:+.2f} on {who}")
# 3. mantel: clock and candlesticks back onto the shelf (they stood in front of it), then down onto it
TR,OWN=tris_except([])
for lbl,x in (('MS_Mesh_Clock',252.),('MS_Mesh_Candlestick_01',252.)):
  for i in by[lbl]:
    a=acts[i];cx=(a['lo'][0]+a['hi'][0])/2;dx=x-cx
    TRi,OWNi=tris_except([i])
    g,who=signed_gap(i,DOWN,TRi,OWNi,extra=np.array((dx,0,0)))
    add(i,np.array((dx,0,-(g-0.02))),f'moved {dx:+.1f} cm back onto the mantel shelf, {g:+.2f} cm down onto {who}')
    print(lbl,'dx',round(dx,1),'gap',round(g,2),who)
# 4. newspaper onto the rug; chandelier up to the ceiling rose
for lbl,d,target,why in (('MS_Mesh_Newspaper',DOWN,0.02,'dropped onto the rug'),('MS_Mesh_Chandelier',np.array((0,0,1.)),0.0,'raised to the ceiling')):
  for i in by[lbl]:
    TRi,OWNi=tris_except([i]);g,who=signed_gap(i,d,TRi,OWNi)
    add(i,d*(g-target),f'{why} ({g:+.2f} cm gap to {who})');print(lbl,round(g,2),who)
# 5. wall-hung: paintings and the sconce to the wall (north wall comes 0.3 cm into the room); fireplace painting to the overmantel
for lbl in ('MS_SM_PaintingLong','MS_SM_PaintingSquare','MS_SM_PaintingMedium','MS_Mesh_Wall_Lamp_01'):
  for i in by[lbl]:
    a=acts[i];north=a['hi'][1]>230;d=np.array((0,1.,0)) if north else np.array((1.,0,0))
    TRi,OWNi=tris_except([i]);g,who=signed_gap(i,d,TRi,OWNi)
    if north:g-=0.3
    add(i,d*(g-0.1),f'hung flat against {who} ({g:+.2f} cm off)');print(lbl,i,round(g,2),who)
json.dump(moves,open('Saved/VIIB/moves.json','w'),indent=1)
print(len(moves),'objects to move')
