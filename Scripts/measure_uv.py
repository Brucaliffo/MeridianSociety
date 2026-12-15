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
result={}
for label in ['Curtain_05','Curtain_06','SeatPad','Lumbar','Blotter']:
 q=find(label)
 c=comp(q)
 mi=c.get_material(0)
 tile=m.get_material_instance_scalar_parameter_value(mi,'UVTile')
 desc=c.static_mesh.get_static_mesh_description(0)
 area=uv=0
 for i in range(desc.get_triangle_count()):
  tid=u.TriangleID(i)
  if not desc.is_triangle_valid(tid) or desc.get_triangle_polygon_group(tid).get_editor_property('id_value')!=0:continue
  ids=desc.get_triangle_vertex_instances(tid)
  x,y,z=[desc.get_vertex_position(desc.get_vertex_instance_vertex(v))*q.get_actor_scale3d() for v in ids]
  h,j,k=[desc.get_vertex_instance_uv(v,0) for v in ids]
  area+=(y-x).cross(z-x).length()*.5
  uv+=abs((j.x-h.x)*(k.y-h.y)-(j.y-h.y)*(k.x-h.x))*.5
 result[label]=dict(instance=mi.get_name(),bounds=bounds(q),area=area,uv=uv,cmPerRepeat=math.sqrt(area/uv)/tile,params={str(k):m.get_material_instance_scalar_parameter_value(mi,k) for k in ('UVTile','Normal_Multiply','RoughnessMultiply','BaseColor_Brightness')},maps={str(k):m.get_material_instance_texture_parameter_value(mi,k).blueprint_get_size_x() for k in ('Tex_Normal','Tex_RoughPack','Tex_BaseColor')})
dump('uv',result)

