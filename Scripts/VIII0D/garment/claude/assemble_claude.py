# Builds /Game/Meridian/Characters/Arthur/ClaudeTailor/SKM_Arthur_Claude12 from Saved/ClaudeTailor/claude12.json.
# Same assembly as Codex's assemble_v13.py (read-only reference), without its procedural reshaping and without Chaos:
# the refit already happened in Blender and the clothes are skinned to the skeleton only.
import unreal as u, json, math
ROOT = u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())
root = '/Game/Meridian/Characters/Arthur/ClaudeTailor/'
path = root + 'SKM_Arthur_Claude12'
e = u.EditorAssetLibrary
if e.does_asset_exist(path): raise RuntimeError('already built: ' + path)
body = u.load_asset('/Game/MetaHumans/Arthur/Body/SKM_MHC_Arthur_BodyMesh')
src = u.DynamicMesh()
u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(body, src, u.GeometryScriptCopyMeshFromAssetOptions(), u.GeometryScriptMeshReadLOD())
gm = u.DynamicMesh(); bw = u.GeometryScript_BoneWeights
u.GeometryScript_Materials.enable_material_i_ds(gm)
parts = json.load(open(ROOT + 'ClaudeTailor/claude12.json'))
palette = [(.021,.029,.031),(.019,.025,.028),(.087,.012,.02),(.58,.50,.39),(.41,.208,.052),(.025,.011,.006),(.012,.018,.022),(.061,.047,.03)]
weights = []
for mi, col in enumerate(palette):
    V = []; T = []; C = []; UV = []
    if mi == 5:
        with open(ROOT + 'Blender/FabOxford0.txt') as source:
            for line in source:
                if line.strip() == 'faces': break
                f = line.split(); x, y, z, tu, tv = map(float, f[:5])
                V.append(u.Vector(x - math.copysign(.24, x), y + .65, z + 2.01)); UV.append(u.Vector2D(tu, tv)); C.append(u.LinearColor(1, 1, 1, 1))
                weights.append([(b, int(w) / 65535) for b, w in zip(f[5::2], f[6::2])])
            for line in source:
                i, j, k = map(int, line.split()); T.append(u.IntVector(i, j, k))
    for mid, name, pos, faces, w, wear in parts:
        if mid != 1 and min(pt[2] for pt in pos) < 30: continue
        if mid == 5: mid = 7
        if mi != mid: continue
        start = len(V)
        for (x, y, z), (fade, dirt, _) in zip(pos, wear):
            V.append(u.Vector(x, y, z))
            scale = [24,17,12,10,19,19,21,19][mi]
            UV.append(u.Vector2D((x + .53 * y) / scale, (z + .17 * y) / scale))
            f = 1 + .72 * fade + .09 * math.sin(1.7 * x + z) * math.sin(y * .34 + z)
            if mi == 2 and abs(math.cos(4.85 * x) + math.cos(3.93 * z)) < .32: f *= 1.32
            C.append(u.LinearColor(*[(1.055 * (c * f + dirt * .014 + fade * .006) ** (1 / 2.4) - .055) for c in col], 1))
        T.extend(u.IntVector(i + start, j + start, k + start) for i, j, k in faces)
        weights.extend(w)
    b = u.GeometryScriptSimpleMeshBuffers(); b.vertices = V; b.triangles = T; b.vertex_colors = C; b.uv0 = UV
    u.GeometryScript_MeshEdits.append_buffers_to_mesh(gm, b, mi)
    print('CLAUDE_PART', mi, len(V), len(T))
bw.mesh_create_bone_weights(gm); bw.copy_bones_from_mesh(src, gm)
bones = {}
for i, w in enumerate(weights):
    vals = []
    for name, value in w:
        if name not in bones:
            _, ok, idx = bw.get_bone_index(gm, name); assert ok, name; bones[name] = idx
        val = u.GeometryScriptBoneWeight(); val.bone_index = bones[name]; val.weight = value; vals.append(val)
    _, ok = bw.set_vertex_bone_weights(gm, i, vals)
    if not ok: raise RuntimeError(str(i))
u.GeometryScript_Normals.compute_split_normals(gm, u.GeometryScriptSplitNormalsOptions(), u.GeometryScriptCalculateNormalsOptions())
V11 = '/Game/Meridian/Characters/Arthur/V11/'
mats = {'M%d' % i: u.load_asset(V11 + ('M_Oxford_Espresso' if i == 5 else 'M_Atelier11_' + str(i))) for i in range(8)}
assert all(mats.values())
opt = u.GeometryScriptCreateNewSkeletalMeshAssetOptions(); opt.set_editor_property('use_mesh_bone_proportions', True)
opt.set_editor_property('materials', mats)
sk, out = u.GeometryScript_NewAssetUtils.create_new_skeletal_mesh_asset_from_mesh(gm, body.get_editor_property('skeleton'), path, opt)
assert sk, out
sk.set_editor_property('physics_asset', body.get_editor_property('physics_asset'))
e.save_loaded_asset(sk, False)
print('CLAUDE_SAVED', sk.get_path_name(), len(bones))
