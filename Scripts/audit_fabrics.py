import unreal as u,json,time,math
out=root/'Documentation/Office/Textiles'
ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
w=ed.get_editor_world()
assert 'L_DetectiveOffice.' in w.get_path_name()
a=u.get_editor_subsystem(u.EditorActorSubsystem)
l=u.get_editor_subsystem(u.LevelEditorSubsystem)
m=u.MaterialEditingLibrary
V,R=u.Vector,u.Rotator
actors=list(a.get_all_level_actors())
def find(n):return next(q for q in actors if n in q.get_actor_label())
def vec(v):return [round(x,2) for x in (v.x,v.y,v.z)]
def bounds(q):return [vec(v) for v in q.get_actor_bounds(False)]
def dump(n,data):(out/(n+'.json')).write_text(json.dumps(data,indent=1))
def comp(q):return q.static_mesh_component
rows=[]
for q in actors:
 if not isinstance(q,u.StaticMeshActor):continue
 c=comp(q)
 if any(n in q.get_actor_label() for n in ('chair','Curtain','Desk','Sofa','Door','Carpet','Clock','Pile8','Table_01','Surface')):
  rows.append([q.get_actor_label(),bounds(q),[t.get_name() if t else '' for t in c.get_materials()],str(c.get_collision_profile_name()),u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_simple_collision_count(c.static_mesh)])
dump('original',rows)
info={}
for p in json.loads((out/'candidates.json').read_text()):
 if 'Wool' in p:continue
 mi=u.load_asset(p)
 info[p]={}
 for kind in ['scalar','vector','texture']:
  info[p][kind]={}
  for k in getattr(m,'get_'+kind+'_parameter_names')(mi):
   v=getattr(m,'get_material_instance_'+kind+'_parameter_value')(mi,k)
   info[p][kind][str(k)]=[v.get_name(),v.blueprint_get_size_x(),v.blueprint_get_size_y(),str(v.get_editor_property('compression_settings'))] if kind=='texture' and v else str(v)
dump('parameters',info)

