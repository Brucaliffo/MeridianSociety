# Render the integrated production map from the three Phase VI cameras without touching it: a copy of the saved
# production map gets the cameras (lens and focus only; look and exposure come from the map's own post-process volume).
c=ARGS.get('cfg','B4')
def merged(c):
  P=dict(CFG['configs'][c])
  if 'base' in P:B=merged(P.pop('base'));B.update(P);P=B
  return P
P=merged(c);shot_ev=P.get('shot_ev',{})
DST=FOLDER+'/L_Verify_Prod'
if not EAL.does_asset_exist(DST):
  assert EAL.duplicate_asset(PROD,DST)
EAL.save_asset(DST,False)
assert LES.load_level(DST);in_study()
for q in actors():
  if q.get_actor_label().startswith('VR_'):EAS.destroy_actor(q)
labels=[]
for name,sh in CFG['shots'].items():
  q=EAS.spawn_actor_from_class(u.CineCameraActor,V(*sh['loc']));q.set_actor_label('VR_'+name)
  q.set_actor_rotation(u.MathLibrary.find_look_at_rotation(V(*sh['loc']),V(*sh['target'])),False)
  k=q.get_cine_camera_component();fb=k.filmback;fb.sensor_width=36.;fb.sensor_height=20.25;k.filmback=fb
  k.current_focal_length=float(sh['focal']);k.current_aperture=float(sh['fstop'])
  fs=k.focus_settings;fs.focus_method=u.CameraFocusMethod.MANUAL;fs.manual_focus_distance=float(sh['focus']);k.focus_settings=fs
  pp=k.post_process_settings
  if shot_ev.get(name):  # the same per-shot exposure offset the study camera used, as a bias on top of the volume
    pp.set_editor_property('override_auto_exposure_bias',True);pp.set_editor_property('auto_exposure_bias',-(P['ev100']+shot_ev[name]))
  k.post_process_settings=pp;labels.append('VR_'+name)
seq=sequence('LS_Verify_Prod',labels);LES.save_current_level()
run_batch([(seq.get_path_name(),'Prod_'+c,dict(width=1920,temporal=8,out=OUT))],'verify_'+c)
[world().get_path_name(),labels,shot_ev]
