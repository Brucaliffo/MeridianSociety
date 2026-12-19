# Resizable MetaHuman waistcoat with UE 5.9 Chaos Outfit Asset, fully scripted:
#  CA_ClaudeVest (cloth asset from the skinned waistcoat, render-only) -> OA_ClaudeVest (resizable, source = Arthur)
#  -> OA_ClaudeVest_<bodyShape> (resized onto Epic's template bodies A..F).
import unreal as u, traceback, os
D = u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()) + 'ClaudeVest/'
log = open(D + 'resizable_log.txt', 'w')
def w(*a): log.write(' '.join(str(x) for x in a) + '\n'); log.flush()
df = u.get_editor_subsystem(u.DataflowScriptingSubsystem); BL = u.DataflowBlueprintLibrary; EB = u.DataflowEditorBlueprintLibrary; e = u.EditorAssetLibrary
R = '/Game/Meridian/Characters/Arthur/ClaudeVest/Resizable/'
VEST = '/Game/Meridian/Characters/Arthur/ClaudeVest/SKM_Arthur_ClaudeVestOnly.SKM_Arthur_ClaudeVestOnly'
BODY = '/Game/Meridian/Characters/Arthur/ClaudeVest/Body/MHC_Arthur_FullBody.MHC_Arthur_FullBody'  # complete body+head (the game body has the torso faces removed)
FACE = '/Game/MetaHumans/Arthur/Face/SKM_MHC_Arthur_FaceMesh.SKM_MHC_Arthur_FaceMesh'
SHAPES = {k: '/MetaHumanCharacter/Optional/Clothing/DefaultGarment/ClothAssets/bodyShape%s/%sbodyShape%s_CombinedSkelMesh.bodyShape%s_CombinedSkelMesh' % (k, '' if k == 'A' else 'Meshes/', k, k) for k in 'ABCDEF'}
def setp(d, node, name, value):
    ok = EB.set_dataflow_node_property(d, node, name, value if isinstance(value, str) else (str(value) if isinstance(value, bool) else value.get_path_name())); w('set', node, name, ok); return ok
def make(cls, name, tmpl):
    p = R + name
    if e.does_asset_exist(p): raise RuntimeError('exists ' + p)
    a = df.create_asset_with_dataflow(cls, p, tmpl); return a, df.get_dataflow_from_asset(a)
try:
    vest = u.load_asset(VEST); assert vest
    if e.does_asset_exist(R + 'CA_ClaudeVest'):
        ca = u.load_asset(R + 'CA_ClaudeVest')
    else:
        ca, d = make(u.ChaosClothAsset, 'CA_ClaudeVest', '/ChaosClothAsset/DF_SkeletalMeshClothTemplate.DF_SkeletalMeshClothTemplate')
        setp(d, 'SkeletalMesh_RENDER', 'SkeletalMesh', vest)
        setp(d, 'SkeletalMesh_SIM', 'SkeletalMesh', vest)
        setp(d, 'SkeletalMeshImport_SIM', 'bActive', False)
        setp(d, 'SetPhysicsAsset', 'PhysicsAsset', vest.get_editor_property('physics_asset'))
        w('CA regenerate', BL.regenerate_asset_from_dataflow(ca, False))
        e.save_loaded_asset(ca, False)
    oa, d2 = make(u.ChaosOutfitAsset, 'OA_ClaudeVest2', '/ChaosOutfitAsset/MakeResizableOutfitTemplate.MakeResizableOutfitTemplate')
    src = '((SizeName="Arthur",SourceAsset="%s",SourceBodyParts=("%s"),NumResizingInterpolationPoints=1500))' % (ca.get_path_name(), BODY)
    df.set_variable_default_value(d2, 'SizedOutfitSource', src)
    w('vars', BL.get_dataflow_variable_list(oa))
    w('OA regenerate', BL.regenerate_asset_from_dataflow(oa, False))
    e.save_loaded_asset(oa, False)
    for k, body in SHAPES.items():
        try:
            assert u.load_asset(body), body
            r, d3 = make(u.ChaosOutfitAsset, 'OA_ClaudeVest2_bodyShape' + k, '/ChaosOutfitAsset/ResizeOutfitTemplate.ResizeOutfitTemplate')
            df.set_variable_override(r, 'ResizableOutfit', oa.get_path_name())
            df.set_variable_override(r, 'TargetBody', body)
            w('resize', k, BL.regenerate_asset_from_dataflow(r, False))
            e.save_loaded_asset(r, False)
        except Exception:
            w('ERR resize', k, traceback.format_exc())
except Exception:
    w('ERR', traceback.format_exc())
w('done')
