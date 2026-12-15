# Phase V step 1: duplicate the production office into a separate experimental level and list the desk-area actors.
src='/Game/Meridian/Maps/L_DetectiveOffice'
dst='/Game/Meridian/VSlice/L_DeskStudy'
eal=unreal.EditorAssetLibrary
les=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert world.get_path_name().startswith(src+'.')
if not eal.does_asset_exist(dst):
  assert eal.duplicate_asset(src,dst)
  eal.save_asset(dst,False)
assert les.load_level(dst)
world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
acts=unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
rows=[]
for q in acts:
  p=q.get_actor_location()
  if -160<p.x<260 and -240<p.y<160:
    o,e=q.get_actor_bounds(False)
    mesh=q.static_mesh_component.static_mesh.get_name() if isinstance(q,unreal.StaticMeshActor) and q.static_mesh_component.static_mesh else q.get_class().get_name()
    rows.append([q.get_actor_label(),mesh,[round(p.x),round(p.y),round(p.z)],[round(e.x),round(e.y),round(e.z)]])
[world.get_path_name(),len(acts),sorted(rows)]
