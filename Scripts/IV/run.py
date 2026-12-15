import unreal as u,json,time,math
out=root/'Documentation/Office/IV'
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
folder='/Game/Meridian/Review04'
cam=find('MS_View')
def log(v):u.log('IV '+str(v))
home=root/'Scripts/IV'
def run(n):exec(compile((home/(n+'.py')).read_text(),n,'exec'),globals())
run('queue')
# Original review batch. Saved/Art04.json {"step":"close"} runs a named step instead.
batch=[('VTracer256',1920,1,256,1,'LS_Plates'),('VTracer512',1920,1,512,1,'LS_Plates'),('VPrint',3840,0,0,4,'LS_Plates'),('VFilm',3840,0,0,4,'LS_Meridian_Rain')]
def submit():
 sub=u.get_editor_subsystem(u.MoviePipelineQueueSubsystem)
 if not sub.is_rendering():
  if not batch:
   log('batch complete')
   return
  tag,size,limit,spp,temporal,name=batch.pop(0)
  log((tag,size,spp,temporal))
  render(load(name),tag,size,limit,spp,temporal)
 jobs.update(at=time.monotonic()+2,action=submit)
ticket=root/'Saved/Art04.json'
if ticket.exists():
 step=json.loads(ticket.read_text(encoding='utf-8-sig'))['step']
 ticket.unlink()
 assert step in ('close',)
 run(step)
else:submit()
