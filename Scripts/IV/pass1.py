def configure(q):
 cc=q.get_cine_camera_component()
 pp=cc.get_editor_property('post_process_settings')
 def post(k,v):
  pp.set_editor_property('override_'+k,True)
  pp.set_editor_property(k,v)
 for k,v in dict(auto_exposure_method=u.AutoExposureMethod.AEM_MANUAL,auto_exposure_apply_physical_camera_exposure=True,camera_iso=12800.,camera_shutter_speed=48.,auto_exposure_bias=0.,lumen_final_gather_quality=2.,lumen_reflection_quality=2.,lumen_scene_lighting_quality=1.5,lumen_scene_detail=1.6,bloom_intensity=.14,film_shoulder=.32).items():post(k,v)
 cc.set_editor_property('post_process_settings',pp)
 cc.current_aperture=4.
 fs=cc.focus_settings
 fs.focus_method=u.CameraFocusMethod.MANUAL
 name=q.get_actor_label()
 if 'Plate' in name:dist=[340,370,690,149,182,156,162,100,150,149,58,310][int(name.split('Plate')[1])]
 elif 'Reel' in name:dist=[301,290,360,138,169,141,166,99][int(name.split('Reel')[1])]
 else:dist=340
 fs.manual_focus_distance=dist
 fs.smooth_focus_changes=False
 cc.focus_settings=fs
for q in actors:
 if isinstance(q,u.CineCameraActor) and q.get_actor_label().startswith('MS_'):
  q.modify()
  configure(q)
 if not isinstance(q,u.Light):continue
 c=q.get_component_by_class(u.LightComponent)
 n=q.get_actor_label()
 c.modify()
 for label,kelvin in [('MS_Desk',2570),('MS_Sconce',2430),('MS_Pendant',2680),('MS_Dusk',8300),('MS_Bounce',6900),('MS_ClubBounce',3150)]:
  if n!=label:continue
  c.set_light_color(u.LinearColor(1,1,1,1))
  put(c,use_temperature=True,temperature=float(kelvin),contact_shadow_length=.026)
  if n=='MS_Dusk':c.set_light_color(u.LinearColor(.49,.68,1,1))
  if n=='MS_Desk':put(c,source_radius=6.2)
  if n=='MS_Bounce':put(c,specular_scale=.12)
  if n=='MS_Pendant':put(c,specular_scale=.42)
dump('lighting',[[q.get_actor_label(),vec(q.get_actor_location()),q.get_component_by_class(u.LightComponent).get_editor_property('intensity')] for q in actors if isinstance(q,u.Light)])
dump('renderer',{k:u.SystemLibrary.get_console_variable_int_value(k) for k in ['r.RayTracing','r.Lumen.HardwareRayTracing','r.Lumen.HardwareRayTracing.LightingMode','r.DynamicGlobalIlluminationMethod','r.ReflectionMethod','r.Shadow.Virtual.Enable','r.PathTracing']})
assert l.save_current_level()

