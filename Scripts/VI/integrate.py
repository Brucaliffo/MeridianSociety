# Phase VI integration: apply the approved lighting configuration (ARGS cfg, default B4) to the production map.
# Lighting, atmosphere and a level post-process volume only; furniture, geometry, collision, player start and cameras untouched.
BK='/Game/Meridian/Backup/L_DetectiveOffice_PhaseIV'
assert EAL.does_asset_exist(BK),'backup missing'
c=ARGS.get('cfg','B4');F=CFG['fixed']
def merged(c):
  P=CFG['configs'][c]
  if 'base' not in P:return P
  def deep(a,b):
    r=dict(a)
    for k,v in b.items():r[k]=deep(r[k],v) if isinstance(v,dict) and isinstance(r.get(k),dict) else v
    return r
  return deep(merged(P['base']),{k:v for k,v in P.items() if k!='base'})
P=merged(c)
MATF='/Game/Meridian/Lighting'  # production copies of the lighting materials, independent of the study folder
if not world().get_path_name().startswith(PROD+'.'):assert LES.load_level(PROD)
def snap():
  r={}
  for q in actors():
    l=q.get_actor_label()
    if l.startswith('VI_'):continue
    t=q.get_actor_transform();k=f'{l}|{q.get_name()}'
    e=[q.get_class().get_name(),[round(x,3) for x in (t.translation.x,t.translation.y,t.translation.z,t.rotation.x,t.rotation.y,t.rotation.z,t.rotation.w,t.scale3d.x,t.scale3d.y,t.scale3d.z)]]
    for cmp in q.get_components_by_class(u.PrimitiveComponent):
      e.append([cmp.get_name(),str(cmp.get_collision_profile_name()),str(cmp.get_collision_enabled()),cmp.get_editor_property('can_character_step_up_on') is not None])
    r[k]=e
  return r
before=snap()
for q in actors():
  if q.get_actor_label().startswith('VI_PPV'):EAS.destroy_actor(q)
  elif q.get_actor_label().startswith(('VI_SkyDome','VI_SkyLight','VI_GasLamp','VI_NDGel','VI_DeskLamp','VI_WindowSoft')):EAS.destroy_actor(q)
exec(open(str(ROOT/'Scripts/VI/apply_light.py'),encoding='utf-8').read())
# Level post-process volume: the B4 look for the player camera. Starts from MS_View's post-process (production Lumen
# quality values), then the B4 exposure and grade. Exposure is manual and camera-independent (EV100 via bias), no depth of field.
v=EAS.spawn_actor_from_class(u.PostProcessVolume,V(0,0,150));v.set_actor_label('VI_PPV_Look');v.set_editor_property('unbound',True)
v.set_editor_property('priority',0.)
pp=find('MS_View').get_cine_camera_component().post_process_settings
def o(k,val):pp.set_editor_property('override_'+k,True);pp.set_editor_property(k,val)
def off(k):
  try:pp.set_editor_property('override_'+k,False)
  except Exception:pass
for k in ('depth_of_field_fstop','depth_of_field_focal_distance','depth_of_field_sensor_width','depth_of_field_min_fstop','depth_of_field_blade_count','depth_of_field_depth_blur_amount','depth_of_field_depth_blur_radius','camera_iso','camera_shutter_speed'):off(k)
o('auto_exposure_method',u.AutoExposureMethod.AEM_MANUAL);o('auto_exposure_apply_physical_camera_exposure',False)
o('auto_exposure_bias',-float(P['ev100']))
o('white_temp',float(P['wb']));o('white_tint',float(P.get('tint',0)))
g=P['grade']
o('color_saturation',u.Vector4(*[g['sat']]*3+[1]));o('color_contrast',u.Vector4(*[g['contrast']]*3+[1]))
o('color_gamma',u.Vector4(*g.get('gamma',[1,1,1])+[1]));o('color_gain',u.Vector4(*g.get('gain',[1,1,1])+[1]))
o('color_offset',u.Vector4(*g.get('offset',[0,0,0])+[0]))
o('color_saturation_shadows',u.Vector4(*[g.get('sat_shadows',1)]*3+[1]));o('color_saturation_highlights',u.Vector4(*[g.get('sat_highlights',1)]*3+[1]))
o('film_toe',float(g.get('toe',.55)));o('film_shoulder',float(g.get('shoulder',.26)));o('film_slope',float(g.get('slope',.88)))
o('film_black_clip',0.);o('film_white_clip',float(g.get('white_clip',.04)))
o('bloom_method',u.BloomMethod.BM_SOG);o('bloom_intensity',float(g.get('bloom',.1)));o('bloom_threshold',-1.)
o('vignette_intensity',float(g.get('vignette',.3)))
o('film_grain_intensity',float(g.get('grain',.12)));o('film_grain_intensity_shadows',float(g.get('grain',.12)))
o('local_exposure_highlight_contrast_scale',float(g.get('le_high',.8)));o('local_exposure_shadow_contrast_scale',float(g.get('le_shadow',.95)))
o('local_exposure_detail_strength',1.);o('scene_fringe_intensity',0.);o('lens_flare_intensity',0.)
v.set_editor_property('settings',pp)
after=snap()
changed=[k for k in before if k in after and before[k]!=after[k]];gone=[k for k in before if k not in after];new=[k for k in after if k not in before]
assert not gone and not new,(gone,new)
assert not changed,changed  # transforms, classes and collision of every pre-existing actor are identical
assert world().get_path_name().startswith(PROD+'.')
LES.save_current_level()
added=sorted({q.get_actor_label() for q in actors() if q.get_actor_label().startswith('VI_')})
[c,len(before),'unchanged transforms/collision',added]
