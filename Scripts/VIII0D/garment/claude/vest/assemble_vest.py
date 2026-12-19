# Builds /Game/Meridian/Characters/Arthur/ClaudeVest/SKM_Arthur_ClaudeVest from Saved/ClaudeVest/vest.json, with its own materials.
import unreal as u, json
ROOT = u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())
root = '/Game/Meridian/Characters/Arthur/ClaudeVest/'; path = root + 'SKM_Arthur_ClaudeVest'
e = u.EditorAssetLibrary; ML = u.MaterialEditingLibrary; AT = u.AssetToolsHelpers.get_asset_tools()
if e.does_asset_exist(path): raise RuntimeError('already built: ' + path)
def new_mat(name):
    p = root + name
    if e.does_asset_exist(p): return u.load_asset(p), False
    return AT.create_asset(name, root[:-1], u.Material, u.MaterialFactoryNew()), True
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
body = u.load_asset('/Game/MetaHumans/Arthur/Body/SKM_MHC_Arthur_BodyMesh')
src = u.DynamicMesh()
u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(body, src, u.GeometryScriptCopyMeshFromAssetOptions(), u.GeometryScriptMeshReadLOD())
d = json.load(open(ROOT + 'ClaudeVest/vest.json'))
gm = u.DynamicMesh(); bw = u.GeometryScript_BoneWeights; u.GeometryScript_Materials.enable_material_i_ds(gm)
order = []
for mi in (0, 2, 3):
    tris = [t for t, m in d['tris'] if m == mi]
    used = sorted({i for t in tris for i in t}); remap = {o: n for n, o in enumerate(used)}
    b = u.GeometryScriptSimpleMeshBuffers()
    b.vertices = [u.Vector(*d['pos'][i]) for i in used]
    b.uv0 = [u.Vector2D(*d['uv'][i]) for i in used]
    b.triangles = [u.IntVector(remap[t[0]], remap[t[1]], remap[t[2]]) for t in tris]
    u.GeometryScript_MeshEdits.append_buffers_to_mesh(gm, b, [0, 2, 3].index(mi))
    order += used
bw.mesh_create_bone_weights(gm); bw.copy_bones_from_mesh(src, gm)
bones = {}
for vid, i in enumerate(order):
    vals = []
    for name, value in d['w'][i]:
        if name not in bones:
            _, ok, idx = bw.get_bone_index(gm, name); assert ok, name; bones[name] = idx
        x = u.GeometryScriptBoneWeight(); x.bone_index = bones[name]; x.weight = value; vals.append(x)
    _, ok = bw.set_vertex_bone_weights(gm, vid, vals)
    if not ok: raise RuntimeError(str(vid))
u.GeometryScript_Normals.compute_split_normals(gm, u.GeometryScriptSplitNormalsOptions(), u.GeometryScriptCalculateNormalsOptions())
opt = u.GeometryScriptCreateNewSkeletalMeshAssetOptions(); opt.set_editor_property('use_mesh_bone_proportions', True)
opt.set_editor_property('materials', {'M0': wool, 'M1': horn, 'M2': gold})
sk, out = u.GeometryScript_NewAssetUtils.create_new_skeletal_mesh_asset_from_mesh(gm, body.get_editor_property('skeleton'), path, opt)
assert sk, out
sk.set_editor_property('physics_asset', body.get_editor_property('physics_asset'))
e.save_loaded_asset(sk, False)
u.log('CLAUDEVEST_SAVED ' + sk.get_path_name())
