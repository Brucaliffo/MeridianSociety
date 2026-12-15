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
assets=u.EditorAssetLibrary
for label,name,params in [('Desk_01','Walnut',{'Normal Strength':1.16,'Specular':.38}),('Brooklyn','Hide',{'Roughness MIN':.29,'Normal Intensity':1.19}),('Armchair','Chester',{'Specular':.39,'DetailPower':3.3})]:
 c=comp(find(label))
 n='MI_Meridian_'+name
 folder='/Game/Meridian/Art'
 path=folder+'/'+n
 if not assets.does_asset_exist(path):
  mi=u.AssetToolsHelpers.get_asset_tools().create_asset(n,folder,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
  m.set_material_instance_parent(mi,c.get_material(0))
  for k,v in params.items():assert m.set_material_instance_scalar_parameter_value(mi,k,v)
  m.update_material_instance(mi)
  assets.save_loaded_asset(mi,False)
 c.modify()
 c.set_material(0,u.load_asset(path))
cam=find('MS_View')
cam.set_actor_location_and_rotation(V(-264,107,139),R(pitch=-4,yaw=-18),False,True)
cam.get_cine_camera_component().current_focal_length=15.5
ed.set_level_viewport_camera_info(cam.get_actor_location(),cam.get_actor_rotation())
assert l.save_current_level()
assert l.load_level('/Engine/Maps/Entry')
assert l.load_level('/Game/Meridian/Maps/L_DetectiveOffice')

