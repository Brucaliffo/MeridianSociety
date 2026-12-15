# The Phase VI sky dome kept the sphere's default BlockAll collision: a player spawned inside it is stuck. Visual output unchanged.
assert world().get_path_name().startswith(PROD+'.')
n=0
for q in actors():
  if q.get_actor_label().startswith('VI_SkyDome'):
    c=q.static_mesh_component;c.set_collision_profile_name('NoCollision');c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION);n+=1
LES.save_current_level();n
