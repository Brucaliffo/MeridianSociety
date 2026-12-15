# Shared helpers, prepended by Scripts/V/py.py to every Phase V step run in the lab editor.
import json,math,time,pathlib
u=unreal
V,R=u.Vector,u.Rotator
ROOT=pathlib.Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
DOC=ROOT/'Documentation/Office/V'
SLICE='/Game/Meridian/VSlice/L_DeskStudy'
FOLDER='/Game/Meridian/VSlice'
EAS=u.get_editor_subsystem(u.EditorActorSubsystem)
LES=u.get_editor_subsystem(u.LevelEditorSubsystem)
EAL=u.EditorAssetLibrary
MEL=u.MaterialEditingLibrary
def world():return u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
def in_slice():
  assert world().get_path_name().startswith(SLICE+'.'),'experimental level is not loaded: '+world().get_path_name()
def actors():return list(EAS.get_all_level_actors())
def find(label,required=True):
  r=[q for q in actors() if q.get_actor_label()==label]
  assert r or not required,label
  return r[0] if r else None
def put(o,**k):
  for a,b in k.items():o.set_editor_property(a,b)
  return o
def vec(v):return [round(v.x,2),round(v.y,2),round(v.z,2)]
CAMS={}
def camera(label,loc,target,focal,fstop,iso,shutter,tier='prod',focus=None,ev_bias=0.):
  """Full-frame 36 x 20.25 mm 16:9 cine camera with manual physical exposure."""
  q=find(label,False)
  if not q:
    q=EAS.spawn_actor_from_class(u.CineCameraActor,V(*loc))
    q.set_actor_label(label)
    base=find('MS_View').get_cine_camera_component().post_process_settings
    q.get_cine_camera_component().post_process_settings=base  # start from the production look
  rot=u.MathLibrary.find_look_at_rotation(V(*loc),V(*target))
  q.set_actor_location_and_rotation(V(*loc),rot,False,True)
  c=q.get_cine_camera_component()
  fb=c.filmback;fb.sensor_width=36.;fb.sensor_height=20.25;c.filmback=fb
  c.current_focal_length=focal;c.current_aperture=fstop
  fs=c.focus_settings;fs.focus_method=u.CameraFocusMethod.MANUAL
  fs.manual_focus_distance=focus or (V(*target)-V(*loc)).length();c.focus_settings=fs
  pp=c.post_process_settings
  def o(k,v):
    pp.set_editor_property('override_'+k,True);pp.set_editor_property(k,v)
  o('auto_exposure_method',u.AutoExposureMethod.AEM_MANUAL);o('auto_exposure_apply_physical_camera_exposure',True)
  o('camera_iso',float(iso));o('camera_shutter_speed',float(shutter));o('auto_exposure_bias',float(ev_bias))
  o('depth_of_field_fstop',float(fstop))
  q2=4. if tier=='max' else 2.
  for k in ('lumen_final_gather_quality','lumen_reflection_quality','lumen_scene_lighting_quality','lumen_scene_detail'):o(k,q2)
  if tier=='max':
    o('lumen_ray_lighting_mode',u.LumenRayLightingModeOverride.HIT_LIGHTING)
    o('lumen_max_trace_distance',2000.)
    o('lumen_final_gather_lighting_update_speed',4.);o('lumen_scene_lighting_update_speed',4.)
    o('path_tracing_max_bounces',24);o('path_tracing_samples_per_pixel',1024)
  c.post_process_settings=pp
  return q
def sequence(name,labels):
  path=FOLDER+'/'+name
  if EAL.does_asset_exist(path):EAL.delete_asset(path)
  seq=u.AssetToolsHelpers.get_asset_tools().create_asset(name,FOLDER,u.LevelSequence,u.LevelSequenceFactoryNew())
  seq.set_display_rate(u.FrameRate(24,1));seq.set_playback_start(0)
  cuts=seq.add_track(u.MovieSceneCameraCutTrack)
  for i,l in enumerate(labels):
    b=seq.add_possessable(find(l))
    cut=cuts.add_section();cut.set_range(i,i+1)
    cut.set_camera_binding_id(seq.get_binding_id(b))
  seq.set_playback_end(len(labels))
  EAL.save_loaded_asset(seq,False)
  return seq
CVARS={
 'prod':{},
 'max':{'r.Lumen.HardwareRayTracing':1,'r.Lumen.HardwareRayTracing.LightingMode':2,'r.Lumen.Reflections.HardwareRayTracing.Translucent.Refraction.EnableForProject':1,'r.Lumen.TranslucencyReflections.FrontLayer.Enable':1,'r.Lumen.TranslucencyReflections.FrontLayer.EnableForProject':1,'r.Lumen.ScreenProbeGather.DownsampleFactor':8,'r.Lumen.ScreenProbeGather.TracingOctahedronResolution':16,'r.Lumen.Reflections.DownsampleFactor':1,'r.Lumen.Reflections.MaxRoughnessToTrace':1.0,'r.Lumen.TraceMeshSDFs':0,'r.Shadow.Virtual.SMRT.RayCountLocal':16,'r.Shadow.Virtual.SMRT.SamplesPerRayLocal':16,'r.Shadow.Virtual.SMRT.RayCountDirectional':16,'r.ContactShadows':1,'r.DepthOfFieldQuality':4,'r.Tonemapper.Quality':5,'r.MotionBlurQuality':0,'r.RayTracing.Shadows':0,'r.Nanite.MaxPixelsPerEdge':0.5,'r.Streaming.FramesForFullUpdate':1,'r.TextureStreaming':0,'r.ViewDistanceScale':10},
 'pt':{'r.PathTracing.Denoiser':1,'r.TextureStreaming':0,'r.Nanite.MaxPixelsPerEdge':0.5,'r.PathTracing.MaxBounces':24},
}
def submit(seq,tag,width=3840,spp=0,temporal=4,cv='prod',warm=48,out='Saved/Reel/V'):
  sub=u.get_editor_subsystem(u.MoviePipelineQueueSubsystem)
  queue=u.MoviePipelineQueue()
  job=queue.allocate_new_job(u.MoviePipelineExecutorJob)
  job.set_editor_property('map',u.SoftObjectPath(world().get_path_name()))
  job.set_editor_property('sequence',u.SoftObjectPath(seq.get_path_name()))
  cfg=job.get_configuration();setup=cfg.find_or_add_setting_by_class
  setup(u.MoviePipelineDeferredPass_PathTracer if spp else u.MoviePipelineDeferredPassBase)
  setup(u.MoviePipelineImageSequenceOutput_PNG)
  s=setup(u.MoviePipelineOutputSetting)
  s.output_directory=u.DirectoryPath((ROOT/out/tag).as_posix());s.file_name_format='{frame_number}'
  s.output_resolution=u.IntPoint(width,width*9//16);s.zero_pad_frame_numbers=5;s.override_existing_output=True
  aa=setup(u.MoviePipelineAntiAliasingSetting)
  aa.engine_warm_up_count=warm;aa.render_warm_up_count=warm//2;aa.use_camera_cut_for_warm_up=False
  aa.temporal_sample_count=1 if spp else temporal
  if spp:
    aa.spatial_sample_count=spp;aa.override_anti_aliasing=True;aa.anti_aliasing_method=u.AntiAliasingMethod.AAM_NONE
  cvs=CVARS['pt' if spp else cv]
  if cvs:
    c=setup(u.MoviePipelineConsoleVariableSetting)
    for k,v in cvs.items():c.add_or_update_console_variable(k,float(v))
  return sub.render_queue_instance_with_executor(queue,u.MoviePipelinePIEExecutor)
def run_batch(jobs,name):
  """jobs: list of (sequence path, tag, submit kwargs). Submits one at a time from a Slate tick; progress in Saved/Reel/V/<name>.log"""
  logf=ROOT/'Saved/Reel/V'/(name+'.log');logf.parent.mkdir(parents=True,exist_ok=True)
  todo=list(jobs);state=dict(handle=None,start=None,tag=None)
  def write(s):
    with open(logf,'a') as f:f.write(time.strftime('%H:%M:%S ')+s+'\n')
  def tick(dt):
    sub=u.get_editor_subsystem(u.MoviePipelineQueueSubsystem)
    if sub.is_rendering():state['seen']=True;return
    if state['tag'] and not state.get('seen'):  # job submitted but PIE not started yet (shader compilation)
      if time.time()-state['start']<600:return
    if state['tag']:write('done %s %.0fs'%(state['tag'],time.time()-state['start']));state['tag']=None
    if not todo:
      write('batch complete');u.unregister_slate_post_tick_callback(state['handle']);return
    seq,tag,kw=todo.pop(0)
    state.update(tag=tag,start=time.time(),seen=False);write('start %s %s'%(tag,kw))
    submit(u.load_asset(seq),tag,**kw)
  write('batch %s: %d jobs'%(name,len(todo)))
  state['handle']=u.register_slate_post_tick_callback(tick)
MS='/Game/Fab/Megascans/3D/'
SCANS={
 'desk':MS+'Historic_Mansion_Furniture_Desk_Wood_Old_03_ybmjabe/Raw/SM_ybmjabe_tier_0/StaticMeshes/SM_ybmjabe_tier_0',
 'club':MS+'Historic_Mansion_Furniture_Chair_Mixed_Old_07_xgpjahh/Raw/SM_xgpjahh_tier_0/StaticMeshes/SM_xgpjahh_tier_0',
 'side':MS+'Historic_Mansion_Furniture_Chair_Mixed_Old_03_xgthcag/Raw/SM_xgthcag_tier_0/StaticMeshes/SM_xgthcag_tier_0',
 'cushion':MS+'Historic_Mansion_Furniture_Cushion_Leather_Old_01_xivsead/Raw/SM_xivsead_tier_0/StaticMeshes/SM_xivsead_tier_0',
}
def retire(label):
  """Hide a production actor in the slice only (reversible), tagging it so it can be restored."""
  q=find(label)
  q.set_actor_hidden_in_game(True);q.set_is_temporarily_hidden_in_editor(True)
  q.set_actor_enable_collision(False)
  if 'VSliceRetired' not in [str(t) for t in q.tags]:q.tags=list(q.tags)+['VSliceRetired']
  return q
def place(label,mesh,loc,yaw,scale=(1,1,1)):
  q=find(label,False)
  if not q:
    q=EAS.spawn_actor_from_class(u.StaticMeshActor,V(*loc));q.set_actor_label(label)
    q.tags=['VSliceAdded']
  q.static_mesh_component.set_static_mesh(u.load_asset(mesh))
  q.set_actor_location_and_rotation(V(*loc),u.Rotator(roll=0,pitch=0,yaw=yaw),False,True)
  q.set_actor_scale3d(V(*scale));return q
def trace_top(target,x,y,z0=200,z1=0):
  others=[q for q in actors() if q!=target]
  r=u.SystemLibrary.line_trace_single(world(),V(x,y,z0),V(x,y,z1),u.TraceTypeQuery.TRACE_TYPE_QUERY1,True,others,u.DrawDebugTrace.NONE,True)
  t=r.to_tuple() if r else None
  return t[4].z if t and t[0] else None
PS,RS=1,1
def level_top(target,xs,ys,height,passes=3):
  """Level a scanned surface (least-squares plane through traced points) and set its mean height."""

  for _ in range(passes):
    pts=[(x,y,trace_top(target,x,y)) for x in xs for y in ys];pts=[p for p in pts if p[2] is not None]
    n=len(pts);mx=sum(p[0] for p in pts)/n;my=sum(p[1] for p in pts)/n;mz=sum(p[2] for p in pts)/n
    sxx=sum((p[0]-mx)**2 for p in pts);syy=sum((p[1]-my)**2 for p in pts);sxy=sum((p[0]-mx)*(p[1]-my) for p in pts)
    sxz=sum((p[0]-mx)*(p[2]-mz) for p in pts);syz=sum((p[1]-my)*(p[2]-mz) for p in pts)
    det=sxx*syy-sxy*sxy;a=(sxz*syy-syz*sxy)/det;b=(syz*sxx-sxz*sxy)/det
    sx,sy=math.degrees(math.atan(a)),math.degrees(math.atan(b))
    target.add_actor_world_rotation(u.Rotator(pitch=-sx*PS,roll=sy*RS,yaw=0),False,True)
  pts=[trace_top(target,x,y) for x in xs for y in ys];pts=[p for p in pts if p is not None]
  dz=height-sum(pts)/len(pts);target.add_actor_world_offset(V(0,0,dz),False,True)
  pts=[trace_top(target,x,y) for x in xs for y in ys];pts=[p for p in pts if p is not None]
  return dict(slope=[round(sx,3),round(sy,3)],min=round(min(pts),2),max=round(max(pts),2),rot=[round(v,3) for v in (target.get_actor_rotation().pitch,target.get_actor_rotation().roll)])
TEX=FOLDER+'/Tex';MAT=FOLDER+'/Materials'
AT=u.AssetToolsHelpers.get_asset_tools()
def import_tex(png,srgb=True,gray=False):
  t=put(u.AssetImportTask(),filename=str(ROOT/png),destination_path=TEX,automated=True,save=True,replace_existing=True)
  AT.import_asset_tasks([t]);tex=u.load_asset(TEX+'/'+pathlib.Path(png).stem)
  tex.set_editor_property('srgb',srgb)
  if gray:tex.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_GRAYSCALE)
  EAL.save_loaded_asset(tex,False);return tex
def new_material(name):
  p=MAT+'/'+name
  if EAL.does_asset_exist(p):EAL.delete_asset(p)
  return AT.create_asset(name,MAT,u.Material,u.MaterialFactoryNew())
def node(m,cls,x,y,**props):
  n=MEL.create_material_expression(m,cls,x,y)
  for k,v in props.items():n.set_editor_property(k,v)
  return n
def tparam(m,name,tex,x,y,sampler=None):
  n=node(m,u.MaterialExpressionTextureSampleParameter2D,x,y,parameter_name=name,texture=tex)
  if sampler:n.set_editor_property('sampler_type',sampler)
  return n
def sparam(m,name,v,x,y):return node(m,u.MaterialExpressionScalarParameter,x,y,parameter_name=name,default_value=v)
def finish(m):
  MEL.recompile_material(m);EAL.save_loaded_asset(m,False);return m
def mi(name,parent,scalars={},textures={},vectors={}):
  p=MAT+'/'+name
  if EAL.does_asset_exist(p):EAL.delete_asset(p)
  i=AT.create_asset(name,MAT,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
  MEL.set_material_instance_parent(i,parent)
  for k,v in scalars.items():MEL.set_material_instance_scalar_parameter_value(i,k,v)
  for k,v in textures.items():MEL.set_material_instance_texture_parameter_value(i,k,v)
  for k,v in vectors.items():MEL.set_material_instance_vector_parameter_value(i,k,u.LinearColor(*v))
  MEL.update_material_instance(i);EAL.save_loaded_asset(i,False);return i
