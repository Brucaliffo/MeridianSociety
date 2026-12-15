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
from pathlib import Path
src=(root/'Scripts/stage_office.py').read_text()
exec(src[:src.index('def lamp')])
def shift(q,x,y,z,scale=(1,1,1)):
 q.modify()
 q.set_actor_scale3d(q.get_actor_scale3d()*V(*scale))
 b,h=q.get_actor_bounds(False)
 q.set_actor_location(q.get_actor_location()+V(x-b.x,y-b.y,z-b.z+h.z),False,True)
def make(n,parent,tile,bright,rough,normal,tint):
 path=folder+'/'+n
 t=load(path) if assets.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset(n,folder,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
 mel.set_material_instance_parent(t,load(parent))
 for k,v in [('UVTile',tile),('BaseColor_Brightness',bright),('Normal_Multiply',normal),('RoughnessMultiply',rough),('Emis_Brightness',0)]:
  assert mel.set_material_instance_scalar_parameter_value(t,k,v)
 mel.set_material_instance_vector_parameter_value(t,'BaseColor_Colorize',u.LinearColor(*tint,1))
 mel.update_material_instance(t)
 assets.save_loaded_asset(t,False)
 return t

red=make('MI_Meridian_Claret','MI_Velvet_01Red',9.8,1.08,1.02,1.08,(.54,.28,.22))
trim=make('MI_Meridian_Trim','MI_Velvet_01Red',1.14,1.16,1.03,1.06,(.6,.32,.27))
comp(find('Lumbar')).set_material(0,trim)
green=make('MI_Meridian_Bottle','MI_Velvet_07Green',1.45,.4,1.04,1.08,(.1,.23,.22))
felt=make('MI_Meridian_Baize','MI_FeltFine_07Green',1.55,.09,1.16,.85,(.09,.18,.16))
assert l.save_current_level()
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
for n in ('Lumbar','SeatPad','Curtain_05','Curtain_06'):
 c=comp(find(n))
 c.set_material(0,c.static_mesh.get_material(0))
comp(find('Blotter')).set_visibility(False)
