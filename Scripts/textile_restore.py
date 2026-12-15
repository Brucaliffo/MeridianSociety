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
for n,mat in [('Curtain_05','Claret'),('Curtain_06','Claret'),('Lumbar','Trim'),('SeatPad','Bottle')]:
 comp(find(n)).set_material(0,u.load_asset('/Game/Meridian/Art/MI_Meridian_'+mat))
comp(find('Blotter')).set_visibility(True)
assert l.save_current_level()
dump('matchedlight',[[q.get_actor_label(),vec(q.get_actor_location()),q.get_component_by_class(u.LightComponent).get_editor_property('intensity')] for q in actors if isinstance(q,u.Light)])

