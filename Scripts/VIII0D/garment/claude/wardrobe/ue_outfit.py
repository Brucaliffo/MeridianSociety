# Unreal commandlet: builds a resizable MetaHuman outfit from Saved/ClaudeWardrobe/export/<outfit>_<body>.json.
# Job in Saved/ClaudeWardrobe/ue_job.json: {"outfit":..., "body":..., "targets":[bodynames], "replace": bool}
#   SKM (skin weights transferred from the source body) -> CA cloth asset -> OA resizable (source = complete body) -> OA_<target> resized
import unreal as u, json, os, sys, traceback
SAVED = u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()) + 'ClaudeWardrobe/'
sys.path.insert(0, u.Paths.convert_relative_path_to_full(u.Paths.project_dir()) + 'Scripts/VIII0D/garment/claude/wardrobe')
import fabrics
job = json.load(open(SAVED + 'ue_job.json'))
log = open(SAVED + 'ue_%s_%s.txt' % (job['outfit'], job['body']), 'w')
def w(*a): log.write(' '.join(str(x) for x in a) + '\n'); log.flush()
e = u.EditorAssetLibrary; ML = u.MaterialEditingLibrary; AT = u.AssetToolsHelpers.get_asset_tools()
ROOT = '/Game/Meridian/Characters/ClaudeWardrobe/'
MATS = ROOT + 'Materials/'
D = ROOT + job['outfit'].capitalize() + '/'
BW = u.GeometryScript_BoneWeights


def body_path(name):
    p = json.load(open(SAVED + 'bodies/%s.json' % name))['path']; return p if '.' in p.split('/')[-1] else p + '.' + p.split('/')[-1]


def master():
    p = MATS + 'M_ClaudeCloth'
    if e.does_asset_exist(p):
        m = u.load_asset(p)
        if m.get_editor_property('two_sided') != job.get('two_sided', False):
            m.set_editor_property('two_sided', job.get('two_sided', False)); e.save_loaded_asset(m, False); w('two_sided ->', job.get('two_sided', False))
        return m
    m = AT.create_asset('M_ClaudeCloth', MATS[:-1], u.Material, u.MaterialFactoryNew())
    def vp(name, v, x, y):
        n = ML.create_material_expression(m, u.MaterialExpressionVectorParameter, x, y); n.set_editor_property('parameter_name', name); n.set_editor_property('default_value', u.LinearColor(*v, 1)); return n
    def sp(name, v, x, y):
        n = ML.create_material_expression(m, u.MaterialExpressionScalarParameter, x, y); n.set_editor_property('parameter_name', name); n.set_editor_property('default_value', v); return n
    tc = ML.create_material_expression(m, u.MaterialExpressionTextureCoordinate, -1200, 0)
    mk = ML.create_material_expression(m, u.MaterialExpressionComponentMask, -1050, 0); mk.set_editor_property('r', True); mk.set_editor_property('g', False)
    ML.connect_material_expressions(tc, '', mk, '')
    div = ML.create_material_expression(m, u.MaterialExpressionDivide, -900, 0); ML.connect_material_expressions(mk, '', div, 'A'); ML.connect_material_expressions(sp('StripePitch', 0.01, -1050, 120), '', div, 'B')
    fr = ML.create_material_expression(m, u.MaterialExpressionFrac, -780, 0); ML.connect_material_expressions(div, '', fr, '')
    # stripe mask = 1 - step(width, frac) with a soft edge
    sub = ML.create_material_expression(m, u.MaterialExpressionSubtract, -660, 0); ML.connect_material_expressions(sp('StripeWidth', 0.0, -800, 140), '', sub, 'A'); ML.connect_material_expressions(fr, '', sub, 'B')
    mul = ML.create_material_expression(m, u.MaterialExpressionMultiply, -540, 0); mul.set_editor_property('const_b', 40.0); ML.connect_material_expressions(sub, '', mul, 'A')
    sat = ML.create_material_expression(m, u.MaterialExpressionSaturate, -430, 0); ML.connect_material_expressions(mul, '', sat, '')
    lp = ML.create_material_expression(m, u.MaterialExpressionLinearInterpolate, -250, -80)
    ML.connect_material_expressions(vp('Base', (0.02, 0.02, 0.02), -450, -260), '', lp, 'A'); ML.connect_material_expressions(vp('Stripe', (0.2, 0.2, 0.2), -450, -160), '', lp, 'B')
    ML.connect_material_expressions(sat, '', lp, 'Alpha')
    ML.connect_material_property(lp, '', u.MaterialProperty.MP_BASE_COLOR)
    ML.connect_material_property(sp('Roughness', 0.8, -250, 120), '', u.MaterialProperty.MP_ROUGHNESS)
    ML.connect_material_property(sp('Metallic', 0.0, -250, 200), '', u.MaterialProperty.MP_METALLIC)
    ML.connect_material_property(sp('Specular', 0.35, -250, 280), '', u.MaterialProperty.MP_SPECULAR)
    m.set_editor_property('two_sided', job.get('two_sided', False)); m.set_editor_property('used_with_skeletal_mesh', True)
    e.save_loaded_asset(m, False); return m


def instance(name, parent):
    p = MATS + 'MI_Claude_' + name
    if e.does_asset_exist(p):
        mi = u.load_asset(p); set_two_sided(mi, name); return mi
    sp_ = fabrics.SPEC[name]
    mi = AT.create_asset('MI_Claude_' + name, MATS[:-1], u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property('parent', parent)
    ML.set_material_instance_vector_parameter_value(mi, 'Base', u.LinearColor(*sp_['base'], 1))
    if sp_['stripe']:
        (c, pitch, wf) = sp_['stripe']
        ML.set_material_instance_vector_parameter_value(mi, 'Stripe', u.LinearColor(*c, 1))
        ML.set_material_instance_scalar_parameter_value(mi, 'StripePitch', pitch); ML.set_material_instance_scalar_parameter_value(mi, 'StripeWidth', wf)
    ML.set_material_instance_scalar_parameter_value(mi, 'Roughness', sp_['rough']); ML.set_material_instance_scalar_parameter_value(mi, 'Metallic', sp_['metal'])
    ML.set_material_instance_scalar_parameter_value(mi, 'Specular', 0.5 if sp_['rough'] < 0.4 else 0.3)
    set_two_sided(mi, name); e.save_loaded_asset(mi, False); return mi


THIN = ('linen',)          # exported as a single surface (no solidify): needs two-sided shading


def set_two_sided(mi, name):
    o = mi.get_editor_property('base_property_overrides')
    want = name in THIN
    if o.get_editor_property('override_two_sided') == want and o.get_editor_property('two_sided') == want: return
    o.set_editor_property('override_two_sided', want); o.set_editor_property('two_sided', want)
    mi.set_editor_property('base_property_overrides', o); u.MaterialEditingLibrary.update_material_instance(mi)
    e.save_loaded_asset(mi, False); w('two-sided override', name, want)


import re
MAIN = re.compile(r'^(root|pelvis|spine_0[1-5]|neck_0[12]|head|clavicle_[lr]|upperarm_[lr]|lowerarm_[lr]|hand_[lr]|thigh_[lr]|calf_[lr]|foot_[lr]|ball_[lr]|(upperarm|lowerarm)_twist_0[12]_[lr])$')


def main_bone_remap(gm):
    """fold every helper/corrective bone into its nearest main ancestor: cloth must not follow skin correctives"""
    bones = BW.get_all_bones_info(gm); bones = [x for x in bones if not isinstance(x, u.DynamicMesh)][0] if isinstance(bones, tuple) else bones
    names = [str(b.name) for b in bones]; par = [getattr(b, 'parent_index', -1) for b in bones]
    def main_of(i):
        k = 0
        while i >= 0 and not MAIN.match(names[i]) and k < 40: i = par[i]; k += 1
        return i if i >= 0 else 0
    mp = [main_of(i) for i in range(len(names))]
    nv = u.GeometryScript_MeshQueries.get_vertex_count(gm); changed = 0
    for vid in range(nv):
        ww = BW.get_vertex_bone_weights(gm, vid); wl = ww[1] if isinstance(ww, tuple) else ww
        if not any(mp[x.bone_index] != x.bone_index for x in wl): continue
        acc = {}
        for x in wl: acc[mp[x.bone_index]] = acc.get(mp[x.bone_index], 0.0) + x.weight
        tot = sum(acc.values()) or 1.0; out = []
        for bi, wt in acc.items():
            g = u.GeometryScriptBoneWeight(); g.bone_index = bi; g.weight = wt / tot; out.append(g)
        BW.set_vertex_bone_weights(gm, vid, out); changed += 1
    return names, changed, nv


def clean_body(name):
    """copy of a target body whose skin weights use main bones only, so the resizer transfers clean weights"""
    p = ROOT + 'Bodies/SKM_Clean_' + name
    if e.does_asset_exist(p) and not job.get('rebuild_bodies'): return p + '.SKM_Clean_' + name
    if e.does_asset_exist(p): e.delete_asset(p)
    body = u.load_asset(body_path(name)); m = u.DynamicMesh()
    u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(body, m, u.GeometryScriptCopyMeshFromAssetOptions(), u.GeometryScriptMeshReadLOD())
    _, ch, nv = main_bone_remap(m)
    opt = u.GeometryScriptCreateNewSkeletalMeshAssetOptions(); opt.set_editor_property('use_mesh_bone_proportions', True)
    mats = {}
    try:
        for k, sm in enumerate(body.get_editor_property('materials')): mats['M%d' % k] = sm.get_editor_property('material_interface')
        opt.set_editor_property('materials', mats)
    except Exception as ex: w('mats', ex)
    sk, out = u.GeometryScript_NewAssetUtils.create_new_skeletal_mesh_asset_from_mesh(m, body.get_editor_property('skeleton'), p, opt)
    e.save_loaded_asset(sk, False); w('clean body', name, ch, nv)
    return sk.get_path_name()


def build_skm(outfit, bodyname):
    path = D + 'SKM_%s_%s' % (outfit.capitalize(), bodyname)
    if e.does_asset_exist(path):
        if not job.get('replace') or job.get('keep_skm'): return u.load_asset(path)
        e.delete_asset(path)
    d = json.load(open(SAVED + 'export/%s_%s.json' % (outfit, bodyname)))
    body = u.load_asset(body_path(bodyname)); src = u.DynamicMesh()
    u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(body, src, u.GeometryScriptCopyMeshFromAssetOptions(), u.GeometryScriptMeshReadLOD())
    mids = sorted(set(d['m'])); par = master(); mats = {}
    def make_gm():
        g = u.DynamicMesh(); u.GeometryScript_Materials.enable_material_i_ds(g)
        for k, mid in enumerate(mids):
            tris = [i for i, m in enumerate(d['m']) if m == mid]
            used = sorted({v for i in tris for v in d['t'][i]}); remap = {o: n for n, o in enumerate(used)}
            b = u.GeometryScriptSimpleMeshBuffers()
            b.vertices = [u.Vector(*d['v'][i]) for i in used]
            uv = {}
            for i in tris:
                for c, v in enumerate(d['t'][i]): uv.setdefault(v, d['uv'][i][c])
            b.uv0 = [u.Vector2D(*uv[i]) for i in used]
            b.triangles = [u.IntVector(remap[d['t'][i][0]], remap[d['t'][i][2]], remap[d['t'][i][1]]) for i in tris]  # UE winding is opposite
            u.GeometryScript_MeshEdits.append_buffers_to_mesh(g, b, k)
        BW.mesh_create_bone_weights(g); BW.copy_bones_from_mesh(src, g)
        return g
    gm = make_gm()
    for k, mid in enumerate(mids): mats['M%d' % k] = instance(d['fabrics'][str(mid)], par)
    opts = u.GeometryScriptTransferBoneWeightsOptions()
    w('transfer opts', [x for x in dir(opts) if not x.startswith('_')][:40])
    try:
        opts.set_editor_property('transfer_method', getattr(u.TransferBoneWeightsMethod, job.get('weights', 'INPAINT_WEIGHTS')))
        opts.set_editor_property('num_smoothing_iterations', job.get('smooth_it', 12)); opts.set_editor_property('smoothing_strength', job.get('smooth', 0.6))
        if job.get('normal_thr') is not None: opts.set_editor_property('normal_threshold', job['normal_thr'])
        if job.get('radius') is not None: opts.set_editor_property('radius_percentage', job['radius'])
    except Exception as ex: w('opt', ex)
    r = BW.transfer_bone_weights_from_mesh(src, gm, opts)
    w('transfer', r)
    if 'armok' in d and job.get('armless', False):
        # second transfer from the body without arms, used for every vertex that is not a sleeve
        arm = set(json.load(open(SAVED + 'bodies/%s_arm.json' % bodyname))['arm'])
        bj = json.load(open(SAVED + 'bodies/%s.json' % bodyname))
        src2 = u.DynamicMesh()
        u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(body, src2, u.GeometryScriptCopyMeshFromAssetOptions(), u.GeometryScriptMeshReadLOD())
        vl = u.GeometryScript_MeshQueries.get_all_vertex_positions(src2, skip_gaps=False)
        vl = [x for x in vl if not isinstance(x, u.DynamicMesh)][0] if isinstance(vl, tuple) else vl
        P = list(u.GeometryScript_List.convert_vector_list_to_array(vl))
        for i in arm: P[i] = u.Vector(P[i].x, P[i].y, P[i].z + 600.0)   # arms lifted far away: never the nearest surface
        setter = None
        for cn in [x for x in dir(u) if x.startswith('GeometryScript_')]:
            c = getattr(u, cn)
            if hasattr(c, 'set_all_mesh_vertex_positions'): setter = c.set_all_mesh_vertex_positions; break
        nl = u.GeometryScript_List.convert_array_to_vector_list(P); nl = nl[-1] if isinstance(nl, tuple) else nl
        setter(src2, nl); w('arms lifted', len(arm), setter)
        gm2 = make_gm()
        BW.transfer_bone_weights_from_mesh(src2, gm2, opts)
        order = []
        for mid in mids:
            tris = [i for i, m in enumerate(d['m']) if m == mid]
            order += sorted({v for i in tris for v in d['t'][i]})
        nset = 0
        for vid, ov in enumerate(order):
            if not d['armok'][ov]:
                ww = BW.get_vertex_bone_weights(gm2, vid)
                wl = ww[1] if isinstance(ww, tuple) else ww
                BW.set_vertex_bone_weights(gm, vid, wl); nset += 1
        w('armless weights on', nset, 'of', len(order))
    if job.get('main_bones', True):
        names, changed, nv = main_bone_remap(gm)
        w('main-bone remap on', changed, 'of', nv)
        if 'skirtw' in d:
            bi = {n: i for i, n in enumerate(names)}; ids = [bi['pelvis'], bi['thigh_l'], bi['thigh_r']]
            order = []
            for mid in mids:
                tris = [i for i, m in enumerate(d['m']) if m == mid]; order += sorted({v for i in tris for v in d['t'][i]})
            ns = 0
            for vid, ov in enumerate(order):
                sw = d['skirtw'][ov]
                if sw:
                    out = []
                    for b_, wt in zip(ids, sw):
                        if wt > 0.001: g = u.GeometryScriptBoneWeight(); g.bone_index = b_; g.weight = wt; out.append(g)
                    BW.set_vertex_bone_weights(gm, vid, out); ns += 1
            w('skirt weights on', ns)
    if job.get('probe'):
        order = []
        for mid in mids:
            tris = [i for i, m in enumerate(d['m']) if m == mid]; order += [(mid, v) for v in sorted({v for i in tris for v in d['t'][i]})]
        import math as _m
        bones = BW.get_all_bones_info(gm); bones = [x for x in bones if not isinstance(x, u.DynamicMesh)][0] if isinstance(bones, tuple) else bones
        names = [str(b.name) for b in bones]
        for pt in job['probe']:
            best = min(range(len(order)), key=lambda k: sum((d['v'][order[k][1]][j] - pt[j]) ** 2 for j in range(3)))
            ww = BW.get_vertex_bone_weights(gm, best); wl = ww[1] if isinstance(ww, tuple) else ww
            w('probe', pt, 'mat', d['fabrics'][str(order[best][0])], [(names[x.bone_index], round(x.weight, 2)) for x in sorted(wl, key=lambda x: -x.weight)[:5]])
    u.GeometryScript_Normals.set_per_vertex_normals(gm) if job.get('smooth_normals', True) else u.GeometryScript_Normals.compute_split_normals(gm, u.GeometryScriptSplitNormalsOptions(), u.GeometryScriptCalculateNormalsOptions())
    opt = u.GeometryScriptCreateNewSkeletalMeshAssetOptions(); opt.set_editor_property('use_mesh_bone_proportions', True)
    opt.set_editor_property('materials', mats)
    sk, out = u.GeometryScript_NewAssetUtils.create_new_skeletal_mesh_asset_from_mesh(gm, body.get_editor_property('skeleton'), path, opt)
    assert sk, out
    pa = body.get_editor_property('physics_asset') or u.load_asset('/Game/MetaHumans/Arthur/Body/SKM_MHC_Arthur_BodyMesh').get_editor_property('physics_asset')
    if pa: sk.set_editor_property('physics_asset', pa)
    e.save_loaded_asset(sk, False); w('SKM', sk.get_path_name(), len(d['v']), len(d['t']))
    return sk


def sim_setup(df, dd, setp, outfit, bodyname, sim):
    """MaxDistance map from a vertex selection (no painting): Selection(SimVertices3D, z < sim.z) -> SelectionToWeightMap
    'MaxDistance' (1 selected, 0 elsewhere), inserted right after the template's painted WeightMap_MaxDistance node."""
    d = json.load(open(SAVED + 'export/%s_%s.json' % (outfit, bodyname)))
    order = []
    for mid in sorted(set(d['m'])):
        tris = [i for i, m in enumerate(d['m']) if m == mid]; order += sorted({v for i in tris for v in d['t'][i]})
    free = [k for k, ov in enumerate(order) if d['v'][ov][2] < sim['z']]
    w('sim free vertices', len(free), 'of', len(order), 'below z', sim['z'])
    def exists(n):
        try: df.get_node_info(dd, n); return True
        except Exception: return False
    if not exists('FreeSel'):
        info = df.get_node_info(dd, 'WeightMap_MaxDistance')
        outs = [p for p in info.get_editor_property('pins') if str(p.get_editor_property('direction')) == 'Output' and str(p.get_editor_property('name')) == 'Collection']
        down = list(outs[0].get_editor_property('linked_pin_paths')); w('maxdist downstream', down)
        df.add_node(dd, '', 'FChaosClothAssetSelectionNode_v2', 'FreeSel', u.Vector2D(2600, 900))
        df.add_node(dd, '', 'FChaosClothAssetSelectionToWeightMapNode', 'FreeMap', u.Vector2D(2900, 900))
        src = 'WeightMap_MaxDistance.Collection'
        for p in down: df.remove_link(dd, src, str(p))
        df.add_link(dd, src, 'FreeSel.Collection'); df.add_link(dd, 'FreeSel.Collection', 'FreeMap.Collection')
        df.add_link(dd, 'FreeSel.OutputName.StringValue', 'FreeMap.SelectionName')
        for p in down: df.add_link(dd, 'FreeMap.Collection', str(p))
    w('sel', setp(dd, 'FreeSel', 'OutputName', '(StringValue="FreeBelowKnee")'), setp(dd, 'FreeSel', 'Group', '(Name="SimVertices3D")'),
      setp(dd, 'FreeSel', 'Indices', '(' + ','.join(map(str, free)) + ')'))
    w('map', setp(dd, 'FreeMap', 'WeightMapName', 'MaxDistance'), setp(dd, 'FreeMap', 'SelectedValue', str(1.0)), setp(dd, 'FreeMap', 'UnselectedValue', str(0.0)))
    w('maxdist', setp(dd, 'SimulationMaxDistanceConfig', 'MaxDistance', '(Low=0.000000,High=%f,WeightMap="MaxDistance")' % sim['max']))
    for n in ('FreeSel', 'FreeMap', 'SimulationMaxDistanceConfig'):
        w('node', n, [(str(p.get_editor_property('name')), str(p.get_editor_property('value'))[:80]) for p in df.get_node_info(dd, n).get_editor_property('properties')][:6])


def resizable(outfit, bodyname, skm, targets):
    df = u.get_editor_subsystem(u.DataflowScriptingSubsystem); BL = u.DataflowBlueprintLibrary; EB = u.DataflowEditorBlueprintLibrary
    R = D + 'Resizable/'
    def setp(dd, node, name, value):
        return EB.set_dataflow_node_property(dd, node, name, value if isinstance(value, str) else (str(value) if isinstance(value, bool) else value.get_path_name()))
    def make(cls, name, tmpl):
        p = R + name
        if e.does_asset_exist(p):
            a = u.load_asset(p); return a, df.get_dataflow_from_asset(a)
        a = df.create_asset_with_dataflow(cls, p, tmpl); return a, df.get_dataflow_from_asset(a)
    ca, dd = make(u.ChaosClothAsset, 'CA_%s_%s' % (outfit, bodyname), '/ChaosClothAsset/DF_SkeletalMeshClothTemplate.DF_SkeletalMeshClothTemplate')
    setp(dd, 'SkeletalMesh_RENDER', 'SkeletalMesh', skm); setp(dd, 'SkeletalMesh_SIM', 'SkeletalMesh', skm)
    sim = job.get('sim_below')  # {"z": cm, "max": cm}: vertices below z simulate within max cm of the skinned pose, the rest stays skinned
    setp(dd, 'SkeletalMeshImport_SIM', 'bActive', bool(sim))
    if skm.get_editor_property('physics_asset'): setp(dd, 'SetPhysicsAsset', 'PhysicsAsset', skm.get_editor_property('physics_asset'))
    if sim: sim_setup(df, dd, setp, outfit, bodyname, sim)
    w('CA', BL.regenerate_asset_from_dataflow(ca, False)); e.save_loaded_asset(ca, False)
    oa, d2 = make(u.ChaosOutfitAsset, 'OA_%s' % outfit, '/ChaosOutfitAsset/MakeResizableOutfitTemplate.MakeResizableOutfitTemplate')
    src = '((SizeName="%s",SourceAsset="%s",SourceBodyParts=("%s"),NumResizingInterpolationPoints=%d))' % (bodyname, ca.get_path_name(), body_path(bodyname), job.get('interp', 1500))
    df.set_variable_default_value(d2, 'SizedOutfitSource', src)
    w('OA', BL.regenerate_asset_from_dataflow(oa, False)); e.save_loaded_asset(oa, False)
    for t in targets:
        try:
            r, _ = make(u.ChaosOutfitAsset, 'OA_%s_%s' % (outfit, t), '/ChaosOutfitAsset/ResizeOutfitTemplate.ResizeOutfitTemplate')
            df.set_variable_override(r, 'ResizableOutfit', oa.get_path_name()); df.set_variable_override(r, 'TargetBody', clean_body(t) if job.get('clean_targets', True) else body_path(t)); df.set_variable_override(r, 'TransferSkinWeights', 'False' if job.get('no_transfer_on_resize') else 'True')
            for vk, vv in job.get('resize_vars', {}).items(): df.set_variable_override(r, vk, str(vv))
            w('resize', t, BL.regenerate_asset_from_dataflow(r, False)); e.save_loaded_asset(r, False)
        except Exception: w('ERR resize', t, traceback.format_exc())


try:
    skm = build_skm(job['outfit'], job['body'])
    if job.get('resizable', True): resizable(job['outfit'], job['body'], skm, job.get('targets', []))
    w('DONE')
except Exception:
    w('ERR', traceback.format_exc())
