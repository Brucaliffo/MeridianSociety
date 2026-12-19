# Unreal (via ue_live.py): give the cloth asset a second render branch with its own skin-weight transfer.
# The main branch (vest + shirt) keeps ClosestPointOnSurface; the legs branch (trousers + shoes) uses InpaintWeights, which
# stops the crotch from following the wrong thigh. Both are merged into the one collection before the weight maps.
# JOB keys: ca, oa, legs_sm, legs_method, legs_radius, legs_normal, log
import unreal as u, json, traceback
J = json.load(open(JOB))
L = open(J['log'], 'w')
def w(*a): L.write(' '.join(str(x) for x in a) + '\n'); L.flush()
try:
    df = u.get_editor_subsystem(u.DataflowScriptingSubsystem); BL = u.DataflowBlueprintLibrary; E = u.EditorAssetLibrary
    ca = u.load_asset(J['ca']); d = df.get_dataflow_from_asset(ca)
    names = [n.get_editor_property('name') for n in df.get_graph_info(d, '').get_editor_property('nodes')]
    old = [n for n in ('InpaintPatterns', 'InpaintVerts', 'InpaintMaskMap', 'StaticMesh_Legs', 'StaticMeshImport_LEGS', 'TransferSkinWeights_Legs', 'MergeLegs') if n in names]
    if old: df.remove_nodes(d, old); w('removed', old)
    df.add_link(d, 'MergeClothCollections.Collection', 'TransferSkinWeights.Collection')
    df.add_node(d, '', 'FGetStaticMeshDataflowNode_v2', 'StaticMesh_Legs', u.Vector2D(-400, 900))
    df.add_node(d, '', 'FChaosClothAssetStaticMeshImportNode_v2', 'StaticMeshImport_LEGS', u.Vector2D(-100, 900))
    df.add_node(d, '', 'FChaosClothAssetTransferSkinWeightsNode', 'TransferSkinWeights_Legs', u.Vector2D(450, 900))
    df.add_node(d, '', 'FChaosClothAssetMergeClothCollectionsNode_v2', 'MergeLegs', u.Vector2D(750, 700))
    sm = "/Script/Engine.StaticMesh'%s'" % u.load_asset(J['legs_sm']).get_path_name()
    df.set_node_properties(d, 'StaticMesh_Legs', {'StaticMesh': sm})
    df.set_node_properties(d, 'StaticMeshImport_LEGS', {'StaticMesh': sm, 'bImportSimMesh': 'False', 'bImportRenderMesh': 'True'})
    tsw = {p.get_editor_property('name'): str(p.get_editor_property('value')) for p in df.get_node_info(d, 'TransferSkinWeights').get_editor_property('properties')}
    props = {k: tsw[k] for k in ('TargetMeshType', 'RenderMeshSourceType', 'SkeletalMesh', 'LodIndex', 'LayeredMeshSupport', 'NumSmoothingIterations', 'SmoothingStrength', 'MaxNumInfluences')}
    props.update(TransferMethod=J.get('legs_method', 'InpaintWeights'), RadiusPercentage=str(J.get('legs_radius', 0.05)), NormalThreshold=str(J.get('legs_normal', 30)))
    df.set_node_properties(d, 'TransferSkinWeights_Legs', props)
    df.add_link(d, 'StaticMesh_Legs.StaticMesh', 'StaticMeshImport_LEGS.StaticMesh')
    df.add_link(d, 'StaticMeshImport_LEGS.Collection', 'TransferSkinWeights_Legs.Collection')
    df.add_link(d, 'TransferSkinWeights.Collection', 'MergeLegs.Collections[0]')
    df.add_link(d, 'TransferSkinWeights_Legs.Collection', 'MergeLegs.Collections[1]')
    df.add_link(d, 'MergeLegs.Collection', 'WeightMap_MaxDistance.Collection')
    for nm in ('TransferSkinWeights_Legs', 'MergeLegs', 'WeightMap_MaxDistance'):
        for p in df.get_node_info(d, nm).get_editor_property('pins'): w('PIN', p.get_editor_property('path'), list(p.get_editor_property('linked_pin_paths')))
    for p in df.get_node_info(d, 'TransferSkinWeights_Legs').get_editor_property('properties'): w('  TSWL', p.get_editor_property('name'), str(p.get_editor_property('value'))[:100])
    w('CA regen', BL.regenerate_asset_from_dataflow(ca, False)); E.save_loaded_asset(ca, False)
    oa = u.load_asset(J['oa']); w('OA regen', BL.regenerate_asset_from_dataflow(oa, False)); E.save_loaded_asset(oa, False)
except Exception: w(traceback.format_exc())
L.close()
