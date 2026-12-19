# Arthur in shirt-sleeve order: my Claude12 trousers/collar/shoes and coat, its waistcoat panel replaced by the pattern-cut waistcoat.
import unreal as u, json, math, os
ONLY = bool(os.environ.get('CLAUDE_VEST_ONLY'))
ROOT = u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())
root = '/Game/Meridian/Characters/Arthur/ClaudeVest/'; path = root + ('SKM_Arthur_ClaudeVestSuit' if 'NOCOAT' not in globals() else 'SKM_Arthur_ClaudeVestShirt')
e = u.EditorAssetLibrary; ML = u.MaterialEditingLibrary; AT = u.AssetToolsHelpers.get_asset_tools()
path = root + ('SKM_Arthur_ClaudeVestOnly' if ONLY else 'SKM_Arthur_ClaudeVestSuit3')
if e.does_asset_exist(path): raise RuntimeError('already built: ' + path)
_vd = json.load(open(ROOT + 'ClaudeVest/vest.json')); _ids = {i for t, m in _vd['tris'] if m == 2 for i in t}
ZOPEN = max(_vd['pos'][i][2] for i in _ids) + 2.0  # just above the top button
DROP = {'Button.%03d' % i for i in range(6, 12)}
def new_mat(name):
    p = root + name
    if e.does_asset_exist(p): return u.load_asset(p), False
    m = AT.create_asset(name, root[:-1], u.Material, u.MaterialFactoryNew()); return m, True
def const3(m, rgb, x, y):
    n = ML.create_material_expression(m, u.MaterialExpressionConstant3Vector, x, y); n.set_editor_property('constant', u.LinearColor(*rgb, 1)); return n
def const(m, v, x, y):
    n = ML.create_material_expression(m, u.MaterialExpressionConstant, x, y); n.set_editor_property('r', v); return n
# wool: charcoal with a chalk stripe every 14 mm along the pattern grain (UV is in metres of cloth)
wool, fresh = new_mat('M_ClaudeVest_Wool')
if fresh:
    tc = ML.create_material_expression(wool, u.MaterialExpressionTextureCoordinate, -900, 0)
    mk = ML.create_material_expression(wool, u.MaterialExpressionComponentMask, -760, 0); mk.set_editor_property('r', True); mk.set_editor_property('g', False)
    ML.connect_material_expressions(tc, '', mk, '')
    mul = ML.create_material_expression(wool, u.MaterialExpressionMultiply, -620, 0); mul.set_editor_property('const_b', 1 / 0.014)
    ML.connect_material_expressions(mk, '', mul, 'A')
    fr = ML.create_material_expression(wool, u.MaterialExpressionFrac, -500, 0); ML.connect_material_expressions(mul, '', fr, '')
    sub = ML.create_material_expression(wool, u.MaterialExpressionSubtract, -380, 0); sub.set_editor_property('const_b', 0.94); ML.connect_material_expressions(fr, '', sub, 'A')
    m2 = ML.create_material_expression(wool, u.MaterialExpressionMultiply, -260, 0); m2.set_editor_property('const_b', 9.0); ML.connect_material_expressions(sub, '', m2, 'A')
    sat = ML.create_material_expression(wool, u.MaterialExpressionSaturate, -150, 0); ML.connect_material_expressions(m2, '', sat, '')
    lp = ML.create_material_expression(wool, u.MaterialExpressionLinearInterpolate, -40, -100)
    ML.connect_material_expressions(const3(wool, (0.034, 0.035, 0.040), -260, -220), '', lp, 'A')
    ML.connect_material_expressions(const3(wool, (0.16, 0.16, 0.17), -260, -160), '', lp, 'B')
    ML.connect_material_expressions(sat, '', lp, 'Alpha')
    ML.connect_material_property(lp, '', u.MaterialProperty.MP_BASE_COLOR)
    ML.connect_material_property(const(wool, 0.86, -100, 150), '', u.MaterialProperty.MP_ROUGHNESS)
    ML.connect_material_property(const(wool, 0.3, -100, 220), '', u.MaterialProperty.MP_SPECULAR)
    wool.set_editor_property('two_sided', True)
    e.save_loaded_asset(wool, False)
def flat(name, rgb, rough, metal):
    m, fresh = new_mat(name)
    if fresh:
        ML.connect_material_property(const3(m, rgb, -300, 0), '', u.MaterialProperty.MP_BASE_COLOR)
        ML.connect_material_property(const(m, rough, -300, 120), '', u.MaterialProperty.MP_ROUGHNESS)
        ML.connect_material_property(const(m, metal, -300, 200), '', u.MaterialProperty.MP_METALLIC)
        e.save_loaded_asset(m, False)
    return m
horn = flat('M_ClaudeVest_Horn', (0.035, 0.022, 0.016), 0.3, 0.0)
gold = flat('M_ClaudeVest_Gold', (0.85, 0.62, 0.32), 0.25, 1.0)
cotton = flat('M_ClaudeVest_Cotton', (0.72, 0.71, 0.67), 0.75, 0.0)
for m in (wool, horn, gold, cotton):
    m.set_editor_property('used_with_skeletal_mesh', True); e.save_loaded_asset(m, False)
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
    if mi == 5 and not ONLY:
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
        if ONLY or mid == 2 or name.startswith(('Watch chain', 'Buttonhole')) or name in ('Shirt', 'Shirt.001') or name in DROP: continue
        if name == 'Ascot':  # the tie goes inside the waistcoat: drop what would sit below the opening
            faces = [f for f in faces if sum(pos[i][2] for i in f) / 3 > ZOPEN + 1.5]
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
vd = json.load(open(ROOT + 'ClaudeVest/vest.json'))
for k, mi in enumerate((0, 2, 3, 4)):
    if ONLY and mi == 4: continue
    tris = [t for t, m in vd['tris'] if m == mi]
    used = sorted({i for t in tris for i in t}); remap = {o: n for n, o in enumerate(used)}
    b = u.GeometryScriptSimpleMeshBuffers()
    b.vertices = [u.Vector(*vd['pos'][i]) for i in used]; b.uv0 = [u.Vector2D(*vd['uv'][i]) for i in used]
    b.vertex_colors = [u.LinearColor(1, 1, 1, 1) for i in used]
    b.triangles = [u.IntVector(remap[t[0]], remap[t[1]], remap[t[2]]) for t in tris]
    u.GeometryScript_MeshEdits.append_buffers_to_mesh(gm, b, 8 + k)
    weights.extend(vd['w'][i] for i in used)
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
mats.update({'M8': wool, 'M9': horn, 'M10': gold, 'M11': cotton})
assert all(mats.values())
opt = u.GeometryScriptCreateNewSkeletalMeshAssetOptions(); opt.set_editor_property('use_mesh_bone_proportions', True)
opt.set_editor_property('materials', mats)
sk, out = u.GeometryScript_NewAssetUtils.create_new_skeletal_mesh_asset_from_mesh(gm, body.get_editor_property('skeleton'), path, opt)
assert sk, out
sk.set_editor_property('physics_asset', body.get_editor_property('physics_asset'))
e.save_loaded_asset(sk, False)
u.log('CLAUDE_SAVED ' + sk.get_path_name())
