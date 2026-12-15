for q in actors:
 if isinstance(q,u.CineCameraActor) and q.get_actor_label().startswith('MS_'):
  cc=q.get_cine_camera_component()
  pp=cc.get_editor_property('post_process_settings')
  put(pp,override_lumen_diffuse_color_boost=True,lumen_diffuse_color_boost=1.09)
  cc.set_editor_property('post_process_settings',pp)
assert l.save_current_level()
