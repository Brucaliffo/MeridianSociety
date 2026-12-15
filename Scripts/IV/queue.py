def new(n,cls,fac):
 return u.AssetToolsHelpers.get_asset_tools().create_asset(n,folder,cls,fac())
def seqbuild(name,shots):
 seq=new(name,u.LevelSequence,u.LevelSequenceFactoryNew)
 seq.set_display_rate(u.FrameRate(24,1))
 seq.set_playback_start(0)
 cuts=seq.add_track(u.MovieSceneCameraCutTrack)
 t=0
 for i,(dur,lens,start,end) in enumerate(shots):
  label='MS_Plate'+str(i)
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
def render(seq,tag,width=1920,limit=0,path=0,temporal=1):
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
 aa.temporal_sample_count=temporal
 if path:
  aa.spatial_sample_count=path
  aa.override_anti_aliasing=True
  aa.anti_aliasing_method=u.AntiAliasingMethod.AAM_NONE
 exe=sub.render_queue_instance_with_executor(queue,u.MoviePipelinePIEExecutor)
 log(exe)

plates=[[3,16,[-264,107,139,-4,-18],[-264,107,139,-4,-18]],[3,22,[-103,-151,157,11,-83],[-103,-151,157,11,-83]],[3,28,[-74,-186,184,-10,-110],[-74,-186,184,-10,-110]],[3,25,[22,47,105,-20,120],[22,47,105,-20,120]],[3,25,[71,57,98,-12,21],[71,57,98,-12,21]],[3,32,[112,137,73,-11,-6],[112,137,73,-11,-6]],[3,22,[-112,-87,129,-11,11],[-112,-87,129,-11,11]],[3,32,[-23,-111,149,-35,36],[-23,-111,149,-35,36]],[3,29,[93,61,126,-17,-43],[93,61,126,-17,-43]],[3,28,[119,51,170,0,20],[119,51,170,0,20]],[3,39,[5,-58,113,-32,7],[5,-58,113,-32,7]],[3,26,[-198,-107,148,-3,17],[-198,-107,148,-3,17]]]
