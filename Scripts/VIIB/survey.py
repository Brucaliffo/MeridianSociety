# Phase VII-B: in-engine backup and a survey of every visible static mesh actor (bounds, mesh, folder) for the audit.
import json
BK='/Game/Meridian/Backup/L_DetectiveOffice_PhaseVII'
if not EAL.does_asset_exist(BK):
  assert EAL.duplicate_asset(PROD,BK);EAL.save_asset(BK,False)
if not world().get_path_name().startswith(PROD+'.'):assert LES.load_level(PROD)
rows=[]
for q in actors():
  if not isinstance(q,u.StaticMeshActor):continue
  c=q.static_mesh_component;m=c.static_mesh
  if not m:continue
  hidden=q.is_hidden_ed() or q.get_editor_property('hidden')
  o,e=q.get_actor_bounds(False);l=q.get_actor_location();r=q.get_actor_rotation();s=q.get_actor_scale3d()
  rows.append(dict(label=q.get_actor_label(),name=q.get_name(),mesh=m.get_name(),path=m.get_path_name().split('.')[0],folder=str(q.get_folder_path()),hidden=bool(hidden),
    o=[round(o.x,2),round(o.y,2),round(o.z,2)],e=[round(e.x,2),round(e.y,2),round(e.z,2)],loc=[round(l.x,3),round(l.y,3),round(l.z,3)],rot=[round(r.pitch,3),round(r.yaw,3),round(r.roll,3)],scale=[round(s.x,4),round(s.y,4),round(s.z,4)],
    coll=str(c.get_collision_enabled()).split('.')[-1].split(':')[0]))
(ROOT/'Documentation/Office/VIIB/survey.json').write_text(json.dumps(rows,indent=0))
len(rows)
