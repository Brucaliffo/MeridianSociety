def new(n,cls,fac):
 return u.AssetToolsHelpers.get_asset_tools().create_asset(n,folder,cls,fac())
def seqbuild(name,shots):
 seq=new(name,u.LevelSequence,u.LevelSequenceFactoryNew)
 seq.set_display_rate(u.FrameRate(24,1))
 seq.set_playback_start(0)
 cuts=seq.add_track(u.MovieSceneCameraCutTrack)
 t=0
 for i,(dur,lens,start,end) in enumerate(shots):
  label='MS_Reel'+str(i)
  q=next((x for x in actors if x.get_actor_label()==label),None)
  if not q:q=a.duplicate_actor(cam)
  q.set_actor_label(label)
  q.set_actor_location_and_rotation(V(*start[:3]),R(pitch=start[3],yaw=start[4]),False,True)
  q.get_cine_camera_component().current_focal_length=lens
  binding=seq.add_possessable(q)
  cut=cuts.add_section()
  cut.set_range(t,t+dur)
  cut.set_camera_binding_id(seq.get_binding_id(binding))
  st=binding.add_track(u.MovieScene3DTransformTrack).add_section()
  st.set_range(t-2,t+dur+2)
  for ch,v,v2 in zip(st.get_all_channels(),[*start[:3],0,*start[3:],1,1,1],[*end[:3],0,*end[3:],1,1,1]):
   ch.add_key(u.FrameNumber(t),float(v))
   ch.add_key(u.FrameNumber(t+dur),float(v2))
  t+=dur
 seq.set_playback_end(t)
 assets.save_loaded_asset(seq,False)
 assert l.save_current_level()
 return seq
def render(seq,tag,width=1920,limit=0,path=False):
 sub=u.get_editor_subsystem(u.MoviePipelineQueueSubsystem)
 queue=u.MoviePipelineQueue()
 job=queue.allocate_new_job(u.MoviePipelineExecutorJob)
 job.set_editor_property('map',u.SoftObjectPath(w.get_path_name()))
 job.set_editor_property('sequence',u.SoftObjectPath(seq.get_path_name()))
 cfg=job.get_configuration()
 setup=cfg.find_or_add_setting_by_class
 setup(u.MoviePipelineDeferredPassBase if not path else u.MoviePipelineDeferredPass_PathTracer)
 setup(u.MoviePipelineImageSequenceOutput_PNG)
 settings=setup(u.MoviePipelineOutputSetting)
 settings.output_directory=u.DirectoryPath((root/'Saved/Reel'/tag).as_posix())
 settings.file_name_format='{frame_number}'
 settings.output_resolution=u.IntPoint(width,width*9//16)
 settings.zero_pad_frame_numbers=5
 if limit:
  settings.use_custom_playback_range=True
  settings.custom_start_frame=0
  settings.custom_end_frame=limit
 aa=setup(u.MoviePipelineAntiAliasingSetting)
 aa.engine_warm_up_count=24
 aa.render_warm_up_count=8
 aa.temporal_sample_count=1
 if path:
  aa.spatial_sample_count=32
  aa.override_anti_aliasing=True
  aa.anti_aliasing_method=u.AntiAliasingMethod.AAM_NONE
 exe=sub.render_queue_instance_with_executor(queue,u.MoviePipelinePIEExecutor)
 log(exe)

shots=[[96,16,[-264,107,139,-4,-18],[-173,63,134,-5,-17]],[96,23,[-112,-143,157,18,-77],[-42,-148,163,1,-101]],[72,27,[-98,-195,181,-9,-102],[-66,-197,178,-11,-115]],[72,27,[34,30,113,-20,119],[8,69,94,-19,122]],[84,24,[71,57,98,-12,21],[114,107,86,-12,6]],[60,26,[114,144,74,-9,-11],[135,137,72,-13,-9]],[120,21,[-195,-84,144,-9,10],[-45,-82,124,-20,13]],[72,32,[-23,-111,149,-35,36],[2,-104,135,-34,40]]]

