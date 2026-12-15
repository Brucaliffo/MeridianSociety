import unreal as u,json,time,math
out=root/'Documentation/Office/III'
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
src=(root/'Scripts/stage_office.py').read_text()
exec(src[:src.index('def build')])
folder='/Game/Meridian/Review03'
cam=find('MS_View')
def log(v):u.log('REV3 '+str(v))
# -MeridianLab request art3. Without a render ticket this only audits the map.
ticket=root/'Saved/Art03.json'
if ticket.exists():
 cfg=json.loads(ticket.read_text(encoding='utf-8-sig'))
 ticket.unlink()
 assert cfg['resolution'] in (1920,3840)
 exec((root/'Scripts/III/sequence.py').read_text())
 render(load('LS_Meridian_Rain'),'Replay'+str(time.time_ns()),cfg['resolution'])
else:
 exec((root/'Scripts/III/validate.py').read_text())

