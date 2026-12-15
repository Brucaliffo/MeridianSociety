# Phase VII: no motion blur on the production look, and the legacy review cameras inherit the B4 post-process volume.
# Review cameras keep lens, focus, depth of field and the production Lumen quality values; exposure and grade overrides are removed.
assert world().get_path_name().startswith(PROD+'.')
v=find('VI_PPV_Look');s=v.get_editor_property('settings')
s.set_editor_property('override_motion_blur_amount',True);s.set_editor_property('motion_blur_amount',0.)
v.set_editor_property('settings',s)
LOOK=('auto_exposure','camera_iso','camera_shutter_speed','white_temp','white_tint','color_','film_','bloom_','vignette_intensity','film_grain','local_exposure','scene_fringe','lens_flare','tone_curve','expand_gamut','blue_correction','scene_color_tint','histogram','motion_blur')
names=[n for n in dir(u.PostProcessSettings) if n.startswith('override_')]
cams=[q for q in actors() if isinstance(q,u.CineCameraActor) and q.get_actor_label().startswith(('MS_View','MS_Reel','MS_Plate'))]
cleared={}
for q in cams:
  c=q.get_cine_camera_component();pp=c.post_process_settings;n=0
  for o in names:
    k=o[len('override_'):]
    if k.startswith(LOOK) and pp.get_editor_property(o):pp.set_editor_property(o,False);n+=1
  c.post_process_settings=pp;cleared[q.get_actor_label()]=n
LES.save_current_level()
kept=[o for o in names if find('MS_View').get_cine_camera_component().post_process_settings.get_editor_property(o)]
[len(cams),cleared,kept]
