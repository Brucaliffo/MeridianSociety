"""Phase VII-B: targeted probes on the rendered triangles: what lies beneath/behind/above selected objects, at long range."""
import sys,numpy as np
sys.path.insert(0,'Scripts/VIIB');import tri as T
acts=T.load()
by={}
for i,a in enumerate(acts):by.setdefault(a['label'],[]).append(i)
def cast(o,d,skip,maxd=400):
  best=(np.inf,None)
  for j,b in enumerate(acts):
    if j in skip or b['hidden'] or b['label'] in ('MS_SmokeVeil','MS_Surface'):continue
    for s in b['secs']:
      t,f=T.ray(np.array(o,float),np.array(d,float),s['tri']);t=np.where(f<0,t,np.inf);k=np.argmin(t)
      if t[k]<best[0]:best=(t[k],b['label'])
  return best
def extreme(i,ax,sign,tol=.4):
  v=acts[i]['verts'];m=v[:,ax].max() if sign>0 else v[:,ax].min()
  return v[np.abs(v[:,ax]-m)<tol]
for lbl,ax,sign,d in [('MS_Mesh_Clock',2,-1,(0,0,-1)),('MS_Mesh_Candlestick_01',2,-1,(0,0,-1)),('MS_Mesh_Newspaper',2,-1,(0,0,-1)),
                      ('MS_SM_PaintingMedium',0,1,(1,0,0)),('MS_Mesh_Chandelier',2,1,(0,0,1)),('MS_Mesh_Curtain_05',2,1,(0,0,1)),('MS_Mesh_Curtain_06',2,1,(0,0,1)),
                      ('MS_SM_GrandpaClock',1,-1,(0,-1,0)),('MS_SM_Bookshelf_Double',0,1,(1,0,0)),('MS_Mesh_Fireplace_03',0,1,(1,0,0)),('MS_SM_Vintage_Door01',2,-1,(0,0,-1))]:
  for i in by[lbl]:
    pts=extreme(i,ax,sign);sel=pts[np.linspace(0,len(pts)-1,min(12,len(pts))).astype(int)]
    r=[cast(p,d,{i}) for p in sel]
    print(lbl,i,'extreme',round(float(pts[:,ax].mean()),2),'n',len(pts),'| hits:',[(round(float(t),1),l) for t,l in r][:6])
# mantel shelf height map: cast down over the mantel area
fp=[i for l in ('MS_Mesh_Fireplace_02','MS_Mesh_Fireplace_03') for i in by[l]]
print('shelf heights (x across, y along):')
for x in (232,236,240,244,248,252,256,260,265,270):
  row=[]
  for y in (50,56,80,119,160,182,188):
    t,l=cast((x,y,200),(0,0,-1),set(range(len(acts)))-set(fp),400);row.append(f"{200-t:6.1f}" if np.isfinite(t) else '  none')
  print(x,' '.join(row))
print('--- desk items: gap of each bottom sample to the first front face below (support label)')
desk=[i for i,a in enumerate(acts) if not a['hidden'] and a['lo'] is not None and -2<a['lo'][0]<92 and -152<a['lo'][1]<32 and 78<a['lo'][2]<100]
for i in desk:
  a=acts[i];v=a['verts'];bot=v[v[:,2]<a['lo'][2]+0.4];sel=bot[np.linspace(0,len(bot)-1,min(16,len(bot))).astype(int)]
  r=[cast(p+np.array((0,0,10.)),(0,0,-1),{i},60) for p in sel]
  g=[(round(float(t-10),2),l) for t,l in r if np.isfinite(t)]
  print(f"{a['label'][:26]:26} bottom {a['lo'][2]:7.2f}", sorted(set(g))[:3],'...',sorted(set(g))[-2:])
import collections
print('lights near chandelier / mantel:')
