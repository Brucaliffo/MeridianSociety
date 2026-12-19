import unreal as u, traceback
D = u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()) + 'ClaudeVest/'
log = open(D + 'diag_resize.txt', 'w')
def w(*a): log.write(' '.join(str(x) for x in a) + '\n'); log.flush()
SH = '/MetaHumanCharacter/Optional/Clothing/DefaultGarment/ClothAssets/'
meshes = {'arthur_body': '/Game/MetaHumans/Arthur/Body/SKM_MHC_Arthur_BodyMesh', 'arthur_face': '/Game/MetaHumans/Arthur/Face/SKM_MHC_Arthur_FaceMesh',
          'vest': '/Game/Meridian/Characters/Arthur/ClaudeVest/SKM_Arthur_ClaudeVestOnly',
          'A': SH + 'bodyShapeA/bodyShapeA_CombinedSkelMesh', 'B': SH + 'bodyShapeB/Meshes/bodyShapeB_CombinedSkelMesh', 'C': SH + 'bodyShapeC/Meshes/bodyShapeC_CombinedSkelMesh'}
for k, p in meshes.items():
    try:
        m = u.load_asset(p); dm = u.DynamicMesh()
        u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(m, dm, u.GeometryScriptCopyMeshFromAssetOptions(), u.GeometryScriptMeshReadLOD())
        bb = u.GeometryScript_MeshQueries.get_mesh_bounding_box(dm)
        sk = m.get_editor_property('skeleton')
        w(k, 'verts', u.GeometryScript_MeshQueries.get_vertex_count(dm), 'bbmin', bb.min, 'bbmax', bb.max, 'skeleton', sk.get_path_name() if sk else None)
        # a few bones' ref positions
        rs = m.get_editor_property('skeleton')
    except Exception: w('ERR', k, traceback.format_exc())
try:
    df = u.get_editor_subsystem(u.DataflowScriptingSubsystem); BL = u.DataflowBlueprintLibrary
    R = '/Game/Meridian/Characters/Arthur/ClaudeVest/Resizable/'
    if not u.EditorAssetLibrary.does_asset_exist(R + 'OA_ClaudeVest_Arthur'):
        r = df.create_asset_with_dataflow(u.ChaosOutfitAsset, R + 'OA_ClaudeVest_Arthur', '/ChaosOutfitAsset/ResizeOutfitTemplate.ResizeOutfitTemplate')
        df.set_variable_override(r, 'ResizableOutfit', R + 'OA_ClaudeVest.OA_ClaudeVest')
        df.set_variable_override(r, 'TargetBody', meshes['arthur_body'] + '.SKM_MHC_Arthur_BodyMesh')
        w('resize arthur', BL.regenerate_asset_from_dataflow(r, False)); u.EditorAssetLibrary.save_loaded_asset(r, False)
except Exception: w('ERR resize', traceback.format_exc())
