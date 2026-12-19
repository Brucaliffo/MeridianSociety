# Export Arthur's complete combined body (body+head, no hidden faces) as the source body for resizing. MHC_Arthur itself is not saved.
import unreal as u, traceback
D = u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()) + 'ClaudeVest/'
log = open(D + 'export_body.txt', 'w')
def w(*a): log.write(' '.join(str(x) for x in a) + '\n'); log.flush()
s = u.get_editor_subsystem(u.MetaHumanCharacterEditorSubsystem)
w('edit fns', [m for m in dir(s) if 'edit' in m.lower() or 'open' in m.lower() or 'add_object' in m.lower()])
ch = u.load_asset('/Game/Meridian/Characters/Arthur/MHC_Arthur')
try:
    for fn in ('try_add_object_to_edit', 'add_object_to_edit', 'begin_editing', 'open_for_editing'):
        if hasattr(s, fn):
            w('call', fn, getattr(s, fn)(ch)); break
    p = u.MetaHumanGeometryExportParams()
    p.set_editor_property('full_body_skeletal_mesh', True); p.set_editor_property('body_skeletal_mesh', False); p.set_editor_property('head_skeletal_mesh', False)
    p.set_editor_property('overwrite_existing_assets', False); p.set_editor_property('project_path', '/Game/Meridian/Characters/Arthur/ClaudeVest/Body')
    u.MetaHumanCharacterExportBlueprintLibrary.export_geometry(ch, p)
    for a in u.EditorAssetLibrary.list_assets('/Game/Meridian/Characters/Arthur/ClaudeVest/Body', True, False):
        w('asset', a); o = u.load_asset(a)
        if isinstance(o, u.SkeletalMesh):
            dm = u.DynamicMesh(); u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(o, dm, u.GeometryScriptCopyMeshFromAssetOptions(), u.GeometryScriptMeshReadLOD())
            bb = u.GeometryScript_MeshQueries.get_mesh_bounding_box(dm); w(' verts', u.GeometryScript_MeshQueries.get_vertex_count(dm), bb.min, bb.max)
        u.EditorAssetLibrary.save_asset(a, False)
except Exception: w('ERR', traceback.format_exc())
w('done')
u.SystemLibrary.quit_editor()
