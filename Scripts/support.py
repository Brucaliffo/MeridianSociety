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

shift(find('Armchair'),201,-56,.55,(1,.96,1))
if not any('MS_FloorSupport' in q.get_actor_label() for q in actors):
 q=mesh('/Engine/BasicShapes/Cube',0,0,-6,0,(600,500,6))
 q.set_actor_label('MS_FloorSupport')
 comp(q).set_visibility(False)
 comp(q).set_hidden_in_game(True)
 comp(q).set_cast_shadow(False)
 comp(q).set_collision_profile_name('BlockAll')
K=u.SystemLibrary
channel=u.TraceTypeQuery.TRACE_TYPE_QUERY1
def ray(x,y,z=165,complex=True,end=None,ignore=[]):
 hit=K.line_trace_single(w,V(x,y,z),V(*(end or (x,y,-20))),channel,complex,ignore,u.DrawDebugTrace.NONE,False)
 if hit:
  t=hit.to_tuple()
  return [t[9].get_actor_label() if t[9] else '-',vec(t[4])]
door=find('Vintage_Door01')
def sweep(start,end,opened=False,radius=30):
 h=K.capsule_trace_single_by_profile(w,V(*start,97),V(*end,97),radius,92,'Pawn',False,[door] if opened else [],u.DrawDebugTrace.NONE,False)
 if h:
  t=h.to_tuple()
  return [t[9].get_actor_label(),vec(t[5])]
points=[(-365,0),(-245,0),(-100,0),(-38,74),(126,74),(126,-56),(126,-188),(0,-188)]
rows=[]
for i,(x,y) in enumerate(zip(points,points[1:])):
 rows.append([x,y,sweep(x,y,i==0),sweep(x,y,i==0,34)])
dump('walk',rows)
dump('door',dict(closed=sweep(*points[:2]),width=[ray(-270,y,110,True,(-350,y,110),[door]) for y in range(-60,61,2)],height=[ray(-270,0,z,True,(-350,0,z),[door]) for z in range(0,301,2)]))
dump('seats',[[x,y,ray(x,y),ray(x,y,165,False)] for x,y in [(201,-56),(182,-56),(-43,165),(-40,149),(160,-128),(0,90),(-175,0),(44,-60)]])

floors=[]
for start,end in zip(points[1:],points[2:]):
 for i in range(21):
  x,y=[k+(j-k)*i/20 for k,j in zip(start,end)]
  floors.append([x,y,ray(x,y,8,False)])
dump('floor',floors)
dump('stops',[sweep(x,y) for x,y in [((126,-56),(44,-56)),((126,-56),(210,-56)),((-40,74),(-40,180)),((0,-188),(196,-188)),((130,65),(265,65))]])

dump('tools',[x for x in dir(u.StaticMesh) if 'description' in x]+[x for x in dir(u) if 'GeometryScript' in x and 'Query' in x])
