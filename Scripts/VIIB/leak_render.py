# Phase VII-B see-through audit. Two copies of a map (default: production) render the same player-eye cameras in the unlit
# pass, one with the sky dome pure magenta and one pure green, with the exterior street hidden and the window glass made
# opaque. Any pixel that differs between the two renders shows the sky through the room's geometry: a gap or seam.
# ARGS: src (map), tag (output name), poses (list of [name,x,y,eye_z,yaw,pitch])
import math
SRC=ARGS.get('src',PROD);TAG=ARGS.get('tag','leak_before');poses=ARGS['poses']
black=MATF+'/M_VIIB_OpaqueBlack'
if not EAL.does_asset_exist(black):
  m=u.AssetToolsHelpers.get_asset_tools().create_asset('M_VIIB_OpaqueBlack',MATF,u.Material,u.MaterialFactoryNew())
  m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT);m.set_editor_property('two_sided',True)
  MEL.recompile_material(m);EAL.save_loaded_asset(m,False)
black=u.load_asset(black)
def sky_mi(name,rgb):
  p=MATF+'/'+name
  if EAL.does_asset_exist(p):EAL.delete_asset(p)
  q=u.AssetToolsHelpers.get_asset_tools().create_asset(name,MATF,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
  MEL.set_material_instance_parent(q,sky_material())
  MEL.set_material_instance_vector_parameter_value(q,'Horizon',u.LinearColor(*rgb,1));MEL.set_material_instance_vector_parameter_value(q,'Zenith',u.LinearColor(*rgb,1))
  MEL.set_material_instance_scalar_parameter_value(q,'Luminance',1.);EAL.save_loaded_asset(q,False);return q
jobs=[]
for colour,rgb in (('M',(1,0,1)),('G',(0,1,0))):
  dst=FOLDER+'/L_Audit_Leak'+colour
  if EAL.does_asset_exist(dst):EAL.delete_asset(dst)
  assert EAL.duplicate_asset(SRC,dst);EAL.save_asset(dst,False);assert LES.load_level(dst)
  sky=sky_mi('MI_VIIB_Sky'+colour,rgb)
  for q in actors():
    L=q.get_actor_label()
    if L.startswith('EXT_') or L=='MS_Surface':q.set_actor_hidden_in_game(True)
    if L=='VI_SkyDome':q.static_mesh_component.set_material(0,sky)
    if isinstance(q,u.StaticMeshActor) and q.static_mesh_component.static_mesh:
      c=q.static_mesh_component
      for i,r in enumerate(c.get_materials()):
        if r and r.get_name()=='M_InnerPane':c.set_material(i,black)
  cams=[]
  for n,x,y,z,yaw,pitch in poses:
    q=EAS.spawn_actor_from_class(u.CineCameraActor,V(x,y,z));q.set_actor_label('LK_'+n)
    q.set_actor_rotation(u.Rotator(roll=0,pitch=pitch,yaw=yaw),False)
    c=q.get_cine_camera_component();fb=c.filmback;fb.sensor_width=36.;fb.sensor_height=20.25;c.filmback=fb
    c.current_focal_length=18./math.tan(math.radians(40.))   # 80 degrees horizontal, the player's field of view
    fs=c.focus_settings;fs.focus_method=u.CameraFocusMethod.DISABLE;c.focus_settings=fs
    cams.append('LK_'+n)
  seq=sequence('LS_Audit_Leak'+colour,cams);LES.save_current_level()
  jobs.append((seq.get_path_name(),dst))
def submit_unlit(seqpath,mappath,tag):
  sub=u.get_editor_subsystem(u.MoviePipelineQueueSubsystem);queue=u.MoviePipelineQueue()
  job=queue.allocate_new_job(u.MoviePipelineExecutorJob)
  job.set_editor_property('map',u.SoftObjectPath(mappath+'.'+mappath.split('/')[-1]));job.set_editor_property('sequence',u.SoftObjectPath(seqpath))
  cfg=job.get_configuration();setup=cfg.find_or_add_setting_by_class
  setup(u.MoviePipelineDeferredPass_Unlit);setup(u.MoviePipelineImageSequenceOutput_PNG)
  s=setup(u.MoviePipelineOutputSetting)
  s.output_directory=u.DirectoryPath((ROOT/'Saved/VIIB'/tag).as_posix());s.file_name_format='{frame_number}'
  s.output_resolution=u.IntPoint(3840,2160);s.zero_pad_frame_numbers=4;s.override_existing_output=True
  aa=setup(u.MoviePipelineAntiAliasingSetting)
  aa.engine_warm_up_count=4;aa.render_warm_up_count=2;aa.use_camera_cut_for_warm_up=False
  aa.temporal_sample_count=1;aa.spatial_sample_count=4;aa.override_anti_aliasing=True;aa.anti_aliasing_method=u.AntiAliasingMethod.AAM_NONE
  c=setup(u.MoviePipelineConsoleVariableSetting)
  for k,v in {'r.TextureStreaming':0,'r.Nanite.MaxPixelsPerEdge':0.5}.items():c.add_or_update_console_variable(k,float(v))
  return sub.render_queue_instance_with_executor(queue,u.MoviePipelinePIEExecutor)
# reuse run_batch's sequencing with a custom submit
import time
logf=ROOT/'Saved/VIIB'/(TAG+'.log')
todo=[(s,m,TAG+('_M' if m.endswith('M') else '_G')) for s,m in jobs];state=dict(tag=None)
def write(s):
  with open(logf,'a') as f:f.write(time.strftime('%H:%M:%S ')+s+'\n')
def tick(dt):
  sub=u.get_editor_subsystem(u.MoviePipelineQueueSubsystem)
  if sub.is_rendering():state['seen']=True;return
  if state['tag'] and not state.get('seen') and time.time()-state['start']<600:return
  if state['tag']:write('done '+state['tag']);state['tag']=None
  if not todo:write('batch complete');u.unregister_slate_post_tick_callback(state['h']);return
  s,m,t=todo.pop(0);state.update(tag=t,start=time.time(),seen=False);write('start '+t);submit_unlit(s,m,t)
write('batch '+TAG);state['h']=u.register_slate_post_tick_callback(tick)
len(poses)
