# Phase VII-B: export the LOD0 render triangles (per material section) of every interior actor and of the window/door
# modules, with each actor's world matrix, for offline contact, gap and seam analysis on the rendered geometry.
import json,array
PL=u.ProceduralMeshLibrary
D=ROOT/('Saved/VIIB/'+ARGS.get('sub',''));D.mkdir(parents=True,exist_ok=True)
verts=array.array('f');tris=array.array('i');meshes={};index=[]
def twosided(mi):
  try:
    b=mi.get_base_material() if hasattr(mi,'get_base_material') else mi
    return bool(b.get_editor_property('two_sided')) or bool(getattr(mi,'get_editor_property')('base_property_overrides').get_editor_property('two_sided') if isinstance(mi,u.MaterialInstanceConstant) and mi.get_editor_property('base_property_overrides').get_editor_property('override_two_sided') else False)
  except Exception:return False
def blend(mi):
  try:
    b=mi.get_base_material();return str(b.get_editor_property('blend_mode')).split('.')[-1].split(':')[0]
  except Exception:return '?'
for q in actors():
  if not isinstance(q,u.StaticMeshActor):continue
  c=q.static_mesh_component;m=c.static_mesh
  if not m:continue
  o,e=q.get_actor_bounds(False)
  inside=abs(o.x)<345 and abs(o.y)<305 and o.z<370
  if inside==bool(ARGS.get('ext',ARGS.get('sub','')=='ext/')):continue
  if q.get_actor_label() in ('VI_SkyDome',):continue
  key=m.get_path_name()
  if key not in meshes:
    secs=[]
    for s in range(m.get_num_sections(0)):
      v,t,n,uv,tg=PL.get_section_from_static_mesh(m,0,s)
      v0=len(verts)//3;t0=len(tris)//3
      for p in v:verts.extend((p.x,p.y,p.z))
      tris.extend(t)
      secs.append([v0,len(v),t0,len(t)//3])
    meshes[key]=secs
  mats=c.get_materials()
  M=c.get_world_transform().to_matrix()
  rows=[[M.x_plane.x,M.x_plane.y,M.x_plane.z,M.x_plane.w],[M.y_plane.x,M.y_plane.y,M.y_plane.z,M.y_plane.w],[M.z_plane.x,M.z_plane.y,M.z_plane.z,M.z_plane.w],[M.w_plane.x,M.w_plane.y,M.w_plane.z,M.w_plane.w]]
  index.append(dict(name=q.get_name(),label=q.get_actor_label(),mesh=key,matrix=rows,hidden=bool(q.is_hidden_ed() or q.get_editor_property('hidden') or not c.is_visible()),
    coll=str(c.get_collision_enabled()).split('.')[-1].split(':')[0],
    mats=[(r.get_name() if r else None,twosided(r) if r else False,blend(r) if r else '?') for r in mats]))
(D/'verts.bin').write_bytes(verts.tobytes());(D/'tris.bin').write_bytes(tris.tobytes())
(D/'tris.json').write_text(json.dumps(dict(meshes=meshes,actors=index)))
len(index),len(meshes),len(verts)//3,len(tris)//3
