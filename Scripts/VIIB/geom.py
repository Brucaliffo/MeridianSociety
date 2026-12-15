# Phase VII-B: rendered-geometry probe. For every interior decorative/architectural actor, read the LOD0 render vertices
# (not pivots, bounds or collision) and write world-space extremes plus a vertex sample to Documentation/Office/VIIB/geom.json.
import json
PL=u.ProceduralMeshLibrary
out={}
for q in actors():
  if not isinstance(q,u.StaticMeshActor):continue
  c=q.static_mesh_component;m=c.static_mesh
  if not m:continue
  o,e=q.get_actor_bounds(False)
  if not(abs(o.x)<340 and abs(o.y)<300 and o.z<360):continue
  if q.get_actor_label() in ('VI_SkyDome','MS_Cinder'):continue
  T=c.get_world_transform()
  pts=[]
  for s in range(m.get_num_sections(0)):
    try:
      v,tri,n,uv,tg=PL.get_section_from_static_mesh(m,0,s)
    except Exception as ex:
      continue
    step=max(1,len(v)//6000)
    for p in list(v)[::step]:
      w=T.transform_location(p);pts.append([round(w.x,2),round(w.y,2),round(w.z,2)])
  out[q.get_name()]=dict(label=q.get_actor_label(),mesh=m.get_name(),n=len(pts),pts=pts)
(ROOT/'Saved/VIIB').mkdir(parents=True,exist_ok=True)
(ROOT/'Saved/VIIB/geom.json').write_text(json.dumps(out))
len(out),sum(x['n'] for x in out.values())
