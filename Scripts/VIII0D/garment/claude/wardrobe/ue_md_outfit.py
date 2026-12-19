# Official Epic flow for a Marvelous garment (FBX variant):
#  1 import the garment as a Static Mesh
#  3 Cloth Asset from the "Static Mesh" template: StaticMeshImport (render only) -> TransferSkinWeights (Closest Point on Surface, source = combined body)
#  4 Outfit Asset from the Resizable template with one Sized Outfit Source (size name, cloth asset, source body)
import unreal as u, json, traceback
J = json.load(open(globals().get('JOB', 'C:/Users/User/Documents/ChatGPT/MeridianSociety/Saved/ClaudeWardrobe/mdvest/job.json')))
L = open(J['log'], 'w')
def w(*a): L.write(' '.join(str(x) for x in a) + '\n'); L.flush()
E = u.EditorAssetLibrary; df = u.get_editor_subsystem(u.DataflowScriptingSubsystem); EB = u.DataflowEditorBlueprintLibrary; BL = u.DataflowBlueprintLibrary
D = J['dest']; name = J['name']
def setp(dd, node, prop, val): r = EB.set_dataflow_node_property(dd, node, prop, val if isinstance(val, str) else val.get_path_name()); w('  set', node, prop, r); return r
try:
    sm_path = D + '/SM_' + name
    if J.get('reimport', True) or not E.does_asset_exist(sm_path):
        t = u.AssetImportTask(); t.filename = J['fbx']; t.destination_path = D; t.destination_name = 'SM_' + name
        t.automated = True; t.save = True; t.replace_existing = True
        o = u.FbxImportUI(); o.import_mesh = True; o.import_as_skeletal = False; o.import_materials = True; o.import_textures = False; o.import_animations = False
        o.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
        sd = o.static_mesh_import_data; sd.combine_meshes = True; sd.generate_lightmap_u_vs = False; sd.auto_generate_collision = False
        rot = J.get('rot'); 
        if rot: sd.import_rotation = u.Rotator(*rot)
        t.options = o
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
        w('imported', list(t.get_editor_property('imported_object_paths')))
    sm = u.load_asset(sm_path); w('SM', sm)
    b = sm.get_bounding_box(); w('SM box', b.min, b.max)
    body = u.load_asset(J['body']); bb = body.get_bounds(); w('body bounds', bb.origin, bb.box_extent)
    if J.get('tex_dir'):
        import sys, importlib; sys.path.insert(0, 'C:/Users/User/Documents/ChatGPT/MeridianSociety/Scripts/VIII0D/garment/claude/wardrobe')
        import ue_tailor_material as TM; importlib.reload(TM)
        mats = TM.make(J, w)
        for i, sl in enumerate(sm.get_editor_property('static_materials')):
            key = next((k for k in mats if str(sl.get_editor_property('material_slot_name')).startswith(k)), None)
            w('slot', i, sl.get_editor_property('material_slot_name'), '->', key)
            if key: sm.set_material(i, mats[key])
        E.save_loaded_asset(sm, False)
    w('tris', sm.get_num_triangles(0) if hasattr(sm, 'get_num_triangles') else '?')
    if J.get('probe_only'): raise SystemExit
    ca_path = D + '/CA_' + name
    ca = u.load_asset(ca_path) if E.does_asset_exist(ca_path) else df.create_asset_with_dataflow(u.ChaosClothAsset, ca_path, '/ChaosClothAsset/DF_StaticMeshClothTemplate.DF_StaticMeshClothTemplate')
    dd = df.get_dataflow_from_asset(ca)
    setp(dd, 'StaticMesh_Render', 'StaticMesh', sm); setp(dd, 'StaticMesh_SIM', 'StaticMesh', sm)
    setp(dd, 'StaticMeshImport_RENDER', 'StaticMesh', sm); setp(dd, 'StaticMeshImport_SIM', 'StaticMesh', sm)
    setp(dd, 'StaticMeshImport_SIM', 'bActive', 'False' if not J.get('sim') else 'True')
    setp(dd, 'TransferSkinWeights', 'SkeletalMesh', body)
    setp(dd, 'TransferSkinWeights', 'TargetMeshType', J.get('target', 'Render'))
    setp(dd, 'TransferSkinWeights', 'RenderMeshSourceType', 'SkeletalMesh')
    setp(dd, 'TransferSkinWeights', 'TransferMethod', J.get('method', 'ClosestPointOnSurface'))
    for k, prop in (('tsw_iters', 'NumSmoothingIterations'), ('tsw_strength', 'SmoothingStrength'), ('tsw_radius', 'RadiusPercentage'), ('tsw_normal', 'NormalThreshold')):
        if k in J: setp(dd, 'TransferSkinWeights', prop, str(J[k]))
    if body.get_editor_property('physics_asset'): setp(dd, 'SetPhysicsAsset', 'PhysicsAsset', body.get_editor_property('physics_asset'))
    for p in df.get_node_info(dd, 'TransferSkinWeights').get_editor_property('properties'): w('   TSW', p.get_editor_property('name'), str(p.get_editor_property('value'))[:80])
    w('CA regen', BL.regenerate_asset_from_dataflow(ca, False)); E.save_loaded_asset(ca, False)
    oa_path = D + '/OA_' + name
    oa = u.load_asset(oa_path) if E.does_asset_exist(oa_path) else df.create_asset_with_dataflow(u.ChaosOutfitAsset, oa_path, '/ChaosOutfitAsset/MakeResizableOutfitTemplate.MakeResizableOutfitTemplate')
    d2 = df.get_dataflow_from_asset(oa)
    # one entry per garment part of the same size (e.g. legs with their own skin-weight transfer, see split_fbx.py)
    parts = [ca.get_path_name()] + [u.load_asset(x).get_path_name() for x in J.get('extra_sources', [])]
    src = '(' + ','.join('(SizeName="%s",SourceAsset="%s",SourceBodyParts=("%s"))' % (J['size'], c, body.get_path_name()) for c in parts) + ')'
    w('src', df.set_variable_default_value(d2, 'SizedOutfitSource', src))
    w('OA regen', BL.regenerate_asset_from_dataflow(oa, False)); E.save_loaded_asset(oa, False)
except SystemExit: pass
except Exception: w('ERR', traceback.format_exc())
L.close()
