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
red=make('MI_Meridian_Claret','MI_Velvet_01Red',3.2,.46,1.14,.65,(.55,.18,.13))
green=make('MI_Meridian_Bottle','MI_Velvet_07Green',1.8,.52,1.08,.72,(.09,.32,.21))
felt=make('MI_Meridian_Baize','MI_FeltFine_07Green',1.6,.6,1.12,.8,(.1,.3,.2))
for q in actors:
 if 'Curtain' in q.get_actor_label():
  q.modify()
  comp(q).modify()
  comp(q).set_material(0,red)
club=find('Brooklyn')
chair=find('Armchair')
if not any('MS_SeatPad'==q.get_actor_label() for q in actors):
 shift(club,-49,163,.45,(.97,.97,.78))
 shift(chair,195,-56,.55,(.88,.88,.92))
 shift(find('Suitcase'),-210,114,.4)
 for q in actors:
  if 'BookPile18' in q.get_actor_label() and bounds(q)[0][2]<30 or 'Newspapers' in q.get_actor_label():
   q.set_actor_location(q.get_actor_location()+V(-365,28,0),False,True)
 def pad(n,kind,loc,ang,size,mat):
  q=mesh(kind,*loc,ang,size)
  q.set_actor_label(n)
  comp(q).set_material(0,mat)
  comp(q).set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
 pad('MS_SeatPad','Mesh_Pillow_03',(-43,151,35.8),26,(52,46,10),green)
 pad('MS_Lumbar','Mesh_Pillow_04',(-59,180,39),26,(43,21,32),red)
 pad('MS_Blotter','/Engine/BasicShapes/Plane',(47,-57,80.93),0,.52,felt)
actors=list(a.get_all_level_actors())
find('MS_Blotter').set_actor_scale3d(V(.52,.82,1))
dump('layout',[[q.get_actor_label(),bounds(q)] for q in actors if isinstance(q,u.StaticMeshActor) and bounds(q)[0][2]<100 and 'Book' not in q.get_actor_label()])

