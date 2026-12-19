# Export source/target bodies (ref pose, UE cm) + skeleton joints to Saved/ClaudeWardrobe/bodies/<name>.json for Blender.
import unreal as u, json, traceback, os
D = u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()) + 'ClaudeWardrobe/'
os.makedirs(D + 'bodies', exist_ok=True)
log = open(D + 'export_bodies.txt', 'w')
def pick(r):
    if isinstance(r, tuple):
        r = [x for x in r if not isinstance(x, (u.DynamicMesh, bool))][0]
    try: return r.get_editor_property('list')
    except Exception: return r
def w(*a): log.write(' '.join(str(x) for x in a) + '\n'); log.flush()
BW = u.GeometryScript_BoneWeights
w('bone fns', [m for m in dir(BW) if not m.startswith('_')])
SH = '/MetaHumanCharacter/Optional/Clothing/DefaultGarment/ClothAssets/'
B = {'arthur': '/Game/Meridian/Characters/Arthur/ClaudeVest/Body/MHC_Arthur_FullBody'}
for k in 'ABCDEF': B['shape' + k] = SH + ('bodyShapeA/' if k == 'A' else 'bodyShape%s/Meshes/' % k) + 'bodyShape%s_CombinedSkelMesh' % k
for name, p in B.items():
    try:
        m = u.load_asset(p); dm = u.DynamicMesh()
        u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(m, dm, u.GeometryScriptCopyMeshFromAssetOptions(), u.GeometryScriptMeshReadLOD())
        V = u.GeometryScript_MeshQueries.get_all_vertex_positions(dm, skip_gaps=False)
        w('Vtype', type(V), (type(V[0]), len(V)) if isinstance(V, tuple) else '')
        V = u.GeometryScript_List.convert_vector_list_to_array(pick(V))
        T = u.GeometryScript_MeshQueries.get_all_triangle_indices(dm, skip_gaps=False)
        w('Ttype', type(T), (type(T[0]), len(T)) if isinstance(T, tuple) else '')
        T = u.GeometryScript_List.convert_triangle_list_to_array(pick(T))
        bones = {}
        try:
            info = BW.get_all_bones_info(dm)
            info = pick(info); pass
            for b in info:
                t = b.get_editor_property('world_transform'); n = str(b.get_editor_property('name'))
                if t is not None:
                    l = t.translation; bones[n] = [round(l.x, 3), round(l.y, 3), round(l.z, 3)]
        except Exception: w('bones ERR', name, traceback.format_exc()[-600:])
        json.dump({'v': [[round(x.x, 3), round(x.y, 3), round(x.z, 3)] for x in V], 't': [[t.x, t.y, t.z] for t in T], 'bones': bones, 'path': p},
                  open(D + 'bodies/%s.json' % name, 'w'), separators=(',', ':'))
        w('ok', name, len(bones))
    except Exception: w('ERR', name, traceback.format_exc()[-1500:])
