# Tailoring materials for Marvelous garments, built from the procedural textures of vest_textures.py.
#   M_MDTailor: wool (Cloth shading, tiling twill), lining satin and buckle metal, all driven by a per-garment mask atlas
#   M_MDHorn: horn buttons
# Called from ue_md_outfit.py: make(J, w) returns {slot_name: material_instance}.
import unreal as u

AT = u.AssetToolsHelpers.get_asset_tools(); ML = u.MaterialEditingLibrary; E = u.EditorAssetLibrary


J_REIMPORT = False
TWO_SIDED = False
REBUILD_MASTER = False


def import_textures(tex_dir, dest, names, w):
    out = {}
    for n in names:
        p = dest + '/' + n
        if J_REIMPORT or not E.does_asset_exist(p):
            t = u.AssetImportTask(); t.filename = tex_dir + '/' + n + '.png'; t.destination_path = dest; t.automated = True; t.save = True; t.replace_existing = True
            AT.import_asset_tasks([t])
        tx = u.load_asset(p)
        if n.endswith('_N'):
            tx.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_NORMALMAP); tx.set_editor_property('srgb', False)
        elif 'Mask' in n:
            tx.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_MASKS); tx.set_editor_property('srgb', False)
        E.save_loaded_asset(tx, False); out[n] = tx; w('tex', n, tx.blueprint_get_size_x(), tx.blueprint_get_size_y())
    return out


def _node(m, cls, x, y, **props):
    n = ML.create_material_expression(m, cls, x, y)
    for k, v in props.items(): n.set_editor_property(k, v)
    return n


def _tex(m, name, tex, x, y, sampler, uv=None):
    n = _node(m, u.MaterialExpressionTextureSampleParameter2D, x, y, parameter_name=name, texture=tex, sampler_type=sampler)
    if uv is not None: ML.connect_material_expressions(uv, '', n, 'UVs')
    return n


def master(dest, T, w, mname='M_MDTailor', atlas=(0.65, 1.25), det_tex='T_Vest_Detail_N', mask_tex='T_Vest_Mask'):
    p = dest + '/' + mname
    if E.does_asset_exist(p) and not REBUILD_MASTER:
        # keep the existing graph (it may be open in the editor); only update the flags that a garment needs
        m = u.load_asset(p); m.set_editor_property('two_sided', TWO_SIDED)
        try: ML.recompile_material(m)
        except Exception as ex: w('no compile here:', ex)
        E.save_loaded_asset(m, False); w('master kept', m); return m
    if E.does_asset_exist(p): E.delete_asset(p)
    m = AT.create_asset(mname, dest, u.Material, u.MaterialFactoryNew())
    m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_CLOTH); m.set_editor_property('two_sided', TWO_SIDED)
    m.set_editor_property('used_with_skeletal_mesh', True)
    NRM, MSK, COL = u.MaterialSamplerType.SAMPLERTYPE_NORMAL, u.MaterialSamplerType.SAMPLERTYPE_MASKS, u.MaterialSamplerType.SAMPLERTYPE_GRAYSCALE
    uv0 = _node(m, u.MaterialExpressionTextureCoordinate, -1800, 0)
    # weave tiles: the atlas is atlas[0] x atlas[1] m, one weave tile is 8 mm of cloth
    uvw = _node(m, u.MaterialExpressionTextureCoordinate, -1800, 300, u_tiling=atlas[0] * 1000.0 / 8.0, v_tiling=atlas[1] * 1000.0 / 8.0)
    det = _tex(m, 'DetailNormal', T[det_tex], -1500, -200, NRM, uv0)
    msk = _tex(m, 'Mask', T[mask_tex], -1500, 0, MSK, uv0)
    wn = _tex(m, 'WoolNormal', T['T_Wool_Twill_N'], -1500, 300, NRM, uvw)
    wa = _tex(m, 'WoolAlbedo', T['T_Wool_Twill_A'], -1500, 550, u.MaterialSamplerType.SAMPLERTYPE_COLOR, uvw)
    sn = _tex(m, 'SatinNormal', T['T_Satin_N'], -1500, 800, NRM, uvw)
    lin = _node(m, u.MaterialExpressionComponentMask, -1200, 0, r=True, g=False, b=False, a=False); ML.connect_material_expressions(msk, '', lin, '')
    cav = _node(m, u.MaterialExpressionComponentMask, -1200, 100, r=False, g=True, b=False, a=False); ML.connect_material_expressions(msk, '', cav, '')
    cav_p = _node(m, u.MaterialExpressionPower, -1080, 100); ML.connect_material_expressions(cav, '', cav_p, 'Base')
    met = _node(m, u.MaterialExpressionComponentMask, -1200, 200, r=False, g=False, b=True, a=False); ML.connect_material_expressions(msk, '', met, '')

    def vp(name, c, x, y): return _node(m, u.MaterialExpressionVectorParameter, x, y, parameter_name=name, default_value=u.LinearColor(*c, 1))
    def sp(name, v, x, y): return _node(m, u.MaterialExpressionScalarParameter, x, y, parameter_name=name, default_value=v)
    def op(cls, a, b, x, y, pa='A', pb='B'):
        n = _node(m, cls, x, y); ML.connect_material_expressions(a, '', n, pa); ML.connect_material_expressions(b, '', n, pb); return n
    def lerp(a, b, t, x, y):
        n = _node(m, u.MaterialExpressionLinearInterpolate, x, y)
        ML.connect_material_expressions(a, '', n, 'A'); ML.connect_material_expressions(b, '', n, 'B'); ML.connect_material_expressions(t, '', n, 'Alpha'); return n

    # weave contrast: albedo = 1 + (tile - 0.86) * WeaveContrast
    wc = op(u.MaterialExpressionSubtract, wa, sp('WeaveMid', 0.86, -1300, 650), -1100, 550)
    wc = op(u.MaterialExpressionMultiply, wc, sp('WeaveContrast', 1.2, -1300, 720), -950, 550)
    wc = op(u.MaterialExpressionAdd, wc, _node(m, u.MaterialExpressionConstant, -1100, 650, r=1.0), -800, 550)
    wool = op(u.MaterialExpressionMultiply, vp('WoolColor', (0.020, 0.017, 0.015), -1000, 400), wc, -650, 450)
    base = lerp(wool, vp('LiningColor', (0.045, 0.030, 0.016), -800, 200), lin, -450, 300)
    base = lerp(base, vp('MetalColor', (0.42, 0.33, 0.20), -600, 120), met, -300, 250)
    ML.connect_material_expressions(sp('CavityPower', 2.5, -1200, 160), '', cav_p, 'Exp'); cav = cav_p
    base = op(u.MaterialExpressionMultiply, base, cav, -150, 250)
    # noise in cloth space (UV in 10 cm units), so it moves with the garment instead of swimming in world space
    nuv = _node(m, u.MaterialExpressionTextureCoordinate, -900, 400, u_tiling=atlas[0] * 10, v_tiling=atlas[1] * 10)
    npos = op(u.MaterialExpressionAppendVector, nuv, _node(m, u.MaterialExpressionConstant, -900, 480, r=0.0), -750, 400)
    nz = _node(m, u.MaterialExpressionNoise, -500, 400, scale=1.0, levels=3, output_min=0.88, output_max=1.08, noise_function=u.NoiseFunction.NOISEFUNCTION_GRADIENT_ALU)
    ML.connect_material_expressions(npos, '', nz, 'Position')
    base = op(u.MaterialExpressionMultiply, base, nz, -50, 300)
    ML.connect_material_property(base, '', u.MaterialProperty.MP_BASE_COLOR)
    # normals: detail atlas over the weave (wool or satin), Reoriented-like blend by adding xy
    weave_n = lerp(wn, sn, lin, -1100, 800)
    wxy = _node(m, u.MaterialExpressionComponentMask, -950, 800, r=True, g=True, b=False, a=False); ML.connect_material_expressions(weave_n, '', wxy, '')
    wxy = op(u.MaterialExpressionMultiply, wxy, sp('WeaveNormal', 0.8, -950, 900), -800, 800)
    dxy = _node(m, u.MaterialExpressionComponentMask, -950, -200, r=True, g=True, b=False, a=False); ML.connect_material_expressions(det, '', dxy, '')
    dz = _node(m, u.MaterialExpressionComponentMask, -950, -100, r=False, g=False, b=True, a=False); ML.connect_material_expressions(det, '', dz, '')
    dxy = op(u.MaterialExpressionMultiply, dxy, sp('DetailStrength', 2.0, -950, -280), -800, -200)
    sxy = op(u.MaterialExpressionAdd, dxy, wxy, -650, -100)
    nn = op(u.MaterialExpressionAppendVector, sxy, dz, -500, -100)
    nrm = _node(m, u.MaterialExpressionNormalize, -350, -100); ML.connect_material_expressions(nn, '', nrm, '')
    ML.connect_material_property(nrm, '', u.MaterialProperty.MP_NORMAL)
    rough = lerp(sp('WoolRoughness', 0.93, -600, 1000), sp('SatinRoughness', 0.62, -600, 1080), lin, -400, 1000)
    rough = lerp(rough, sp('MetalRoughness', 0.45, -600, 1160), met, -250, 1050)
    ML.connect_material_property(rough, '', u.MaterialProperty.MP_ROUGHNESS)
    ML.connect_material_property(met, '', u.MaterialProperty.MP_METALLIC)
    spec = lerp(sp('WoolSpecular', 0.25, -600, 1500), sp('SatinSpecular', 0.35, -600, 1570), lin, -400, 1500)
    ML.connect_material_property(spec, '', u.MaterialProperty.MP_SPECULAR)
    # cloth sheen: wool gets a fuzz layer, the satin lining much less
    fuzz = op(u.MaterialExpressionMultiply, vp('FuzzColor', (0.022, 0.020, 0.018), -600, 1250), cav, -400, 1250)
    ML.connect_material_property(fuzz, '', u.MaterialProperty.MP_SUBSURFACE_COLOR)
    cloth = lerp(sp('WoolCloth', 0.55, -600, 1350), sp('SatinCloth', 0.30, -600, 1420), lin, -400, 1350)
    ML.connect_material_property(cloth, '', u.MaterialProperty.MP_CUSTOM_DATA0)
    E.save_loaded_asset(m, False)  # no renderer under -nullrhi: the editor compiles on load; w('master', m)
    return m


def shirt_master(dest, T, w, atlas=(0.6, 0.4)):
    """M_MDShirt: white cotton poplin with a detail atlas (collar band, placket, studs); studs are mother of pearl."""
    p = dest + '/M_MDShirt'
    if E.does_asset_exist(p):
        m = u.load_asset(p); ML.delete_all_material_expressions(m)
    else:
        m = AT.create_asset('M_MDShirt', dest, u.Material, u.MaterialFactoryNew())
    m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_CLOTH); m.set_editor_property('two_sided', True)
    m.set_editor_property('used_with_skeletal_mesh', True)
    NRM, MSK = u.MaterialSamplerType.SAMPLERTYPE_NORMAL, u.MaterialSamplerType.SAMPLERTYPE_MASKS
    def vp(name, c, x, y): return _node(m, u.MaterialExpressionVectorParameter, x, y, parameter_name=name, default_value=u.LinearColor(*c, 1))
    def sp(name, v, x, y): return _node(m, u.MaterialExpressionScalarParameter, x, y, parameter_name=name, default_value=v)
    def op(cls, a, b, x, y, pa='A', pb='B'):
        n = _node(m, cls, x, y); ML.connect_material_expressions(a, '', n, pa); ML.connect_material_expressions(b, '', n, pb); return n
    def lerp(a, b, t, x, y):
        n = _node(m, u.MaterialExpressionLinearInterpolate, x, y)
        ML.connect_material_expressions(a, '', n, 'A'); ML.connect_material_expressions(b, '', n, 'B'); ML.connect_material_expressions(t, '', n, 'Alpha'); return n
    def ch(src, c, x, y):
        n = _node(m, u.MaterialExpressionComponentMask, x, y, r=c == 'r', g=c == 'g', b=c == 'b', a=False); ML.connect_material_expressions(src, '', n, ''); return n
    uv0 = _node(m, u.MaterialExpressionTextureCoordinate, -1600, 0)
    uvw = _node(m, u.MaterialExpressionTextureCoordinate, -1600, 400, u_tiling=atlas[0] * 1000.0 / 4.0, v_tiling=atlas[1] * 1000.0 / 4.0)  # atlas in m, tile 4 mm
    det = _tex(m, 'DetailNormal', T['T_Shirt_Detail_N'], -1300, -200, NRM, uv0)
    msk = _tex(m, 'Mask', T['T_Shirt_Mask'], -1300, 50, MSK, uv0)
    wn = _tex(m, 'WeaveNormal', T['T_Poplin_N'], -1300, 400, NRM, uvw)
    cav = op(u.MaterialExpressionPower, ch(msk, 'g', -1050, 50), sp('CavityPower', 1.6, -1050, 130), -900, 50, 'Base', 'Exp')
    stud = ch(msk, 'b', -1050, 220)
    nuv = _node(m, u.MaterialExpressionTextureCoordinate, -1100, 600, u_tiling=atlas[0] * 10.0, v_tiling=atlas[1] * 10.0)
    npos = op(u.MaterialExpressionAppendVector, nuv, _node(m, u.MaterialExpressionConstant, -1100, 680, r=0.0), -950, 600)
    nz = _node(m, u.MaterialExpressionNoise, -800, 600, scale=1.0, levels=2, output_min=0.94, output_max=1.03, noise_function=u.NoiseFunction.NOISEFUNCTION_GRADIENT_ALU)
    ML.connect_material_expressions(npos, '', nz, 'Position')
    cloth_c = op(u.MaterialExpressionMultiply, vp('ShirtColor', (0.62, 0.60, 0.55), -900, -50), nz, -700, -50)
    base = lerp(cloth_c, vp('StudColor', (0.70, 0.68, 0.64), -700, 150), stud, -500, 0)
    base = op(u.MaterialExpressionMultiply, base, cav, -300, 0)
    ML.connect_material_property(base, '', u.MaterialProperty.MP_BASE_COLOR)
    wxy = op(u.MaterialExpressionMultiply, ch(wn, 'r', -1050, 400), sp('WeaveNormal', 0.6, -1050, 480), -900, 400)
    wxy2 = op(u.MaterialExpressionMultiply, ch(wn, 'g', -1050, 540), sp('WeaveNormal', 0.6, -1050, 480), -900, 540)
    w2 = op(u.MaterialExpressionAppendVector, wxy, wxy2, -750, 450)
    dxy = op(u.MaterialExpressionAppendVector, ch(det, 'r', -1050, -250), ch(det, 'g', -1050, -170), -900, -220)
    sxy = op(u.MaterialExpressionAdd, dxy, w2, -600, -150)
    nn = op(u.MaterialExpressionAppendVector, sxy, ch(det, 'b', -1050, -90), -450, -150)
    nrm = _node(m, u.MaterialExpressionNormalize, -300, -150); ML.connect_material_expressions(nn, '', nrm, '')
    ML.connect_material_property(nrm, '', u.MaterialProperty.MP_NORMAL)
    ML.connect_material_property(lerp(sp('Roughness', 0.78, -500, 800), sp('StudRoughness', 0.22, -500, 870), stud, -300, 800), '', u.MaterialProperty.MP_ROUGHNESS)
    ML.connect_material_property(sp('Specular', 0.35, -300, 950), '', u.MaterialProperty.MP_SPECULAR)
    ML.connect_material_property(op(u.MaterialExpressionMultiply, vp('FuzzColor', (0.10, 0.10, 0.09), -500, 1050), cav, -300, 1050), '', u.MaterialProperty.MP_SUBSURFACE_COLOR)
    ML.connect_material_property(op(u.MaterialExpressionMultiply, sp('Cloth', 0.35, -500, 1150), op(u.MaterialExpressionSubtract, _node(m, u.MaterialExpressionConstant, -650, 1230, r=1.0), stud, -500, 1230), -300, 1150), '', u.MaterialProperty.MP_CUSTOM_DATA0)
    try: ML.recompile_material(m)
    except Exception as ex: w('no compile here:', ex)
    E.save_loaded_asset(m, False); w('shirt master', m)
    return m


def horn(dest, w):
    p = dest + '/M_MDHorn'
    if E.does_asset_exist(p): return u.load_asset(p)
    m = AT.create_asset('M_MDHorn', dest, u.Material, u.MaterialFactoryNew()); m.set_editor_property('used_with_skeletal_mesh', True)
    c = _node(m, u.MaterialExpressionVectorParameter, -400, 0, parameter_name='Color', default_value=u.LinearColor(0.018, 0.011, 0.007, 1))
    r = _node(m, u.MaterialExpressionScalarParameter, -400, 200, parameter_name='Roughness', default_value=0.28)
    ML.connect_material_property(c, '', u.MaterialProperty.MP_BASE_COLOR); ML.connect_material_property(r, '', u.MaterialProperty.MP_ROUGHNESS)
    E.save_loaded_asset(m, False)  # no renderer under -nullrhi: the editor compiles on load; return m


def gold(dest, w):
    # watch chain: polished, slightly worn 18ct gold
    p = dest + '/M_MDGold'
    if E.does_asset_exist(p): return u.load_asset(p)
    m = AT.create_asset('M_MDGold', dest, u.Material, u.MaterialFactoryNew()); m.set_editor_property('used_with_skeletal_mesh', True)
    c = _node(m, u.MaterialExpressionVectorParameter, -400, 0, parameter_name='Color', default_value=u.LinearColor(0.85, 0.62, 0.30, 1))
    k = _node(m, u.MaterialExpressionScalarParameter, -400, 150, parameter_name='Metallic', default_value=1.0)
    r = _node(m, u.MaterialExpressionScalarParameter, -400, 300, parameter_name='Roughness', default_value=0.32)
    ML.connect_material_property(c, '', u.MaterialProperty.MP_BASE_COLOR); ML.connect_material_property(k, '', u.MaterialProperty.MP_METALLIC)
    ML.connect_material_property(r, '', u.MaterialProperty.MP_ROUGHNESS)
    E.save_loaded_asset(m, False); w('gold master', m); return m


def instance(dest, name, parent, vectors, scalars, w):
    p = dest + '/' + name
    if E.does_asset_exist(p):
        mi = u.load_asset(p)
    else:
        mi = AT.create_asset(name, dest, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property('parent', parent)
    for k, v in vectors.items(): ML.set_material_instance_vector_parameter_value(mi, k, u.LinearColor(*v, 1))
    for k, v in scalars.items(): ML.set_material_instance_scalar_parameter_value(mi, k, v)
    E.save_loaded_asset(mi, False); w('mi', name); return mi


def make(J, w):
    global J_REIMPORT, TWO_SIDED, REBUILD_MASTER; J_REIMPORT = J.get('reimport_tex', False); TWO_SIDED = J.get('two_sided', False); REBUILD_MASTER = J.get('rebuild_master', False)
    dest = J['dest'] + '/Materials'
    T = import_textures(J['tex_dir'], dest + '/Textures', ['T_Vest_Detail_N', 'T_Vest_Mask', 'T_Wool_Twill_N', 'T_Wool_Twill_A', 'T_Satin_N'], w)
    m = master(dest, T, w)
    look = J.get('look', {})
    cloth = instance(dest, 'MI_' + J['name'], m, look.get('vectors', {}), look.get('scalars', {}), w)
    btn = instance(dest, 'MI_' + J['name'] + '_Buttons', horn(dest, w), {}, {}, w)
    out = {'M_Cloth': cloth, 'M_Button': btn}
    if J.get('shirt'):
        TS = import_textures(J['tex_dir'], dest + '/Textures', ['T_Shirt_Detail_N', 'T_Shirt_Mask', 'T_Poplin_N'], w)
        out['M_Shirt'] = instance(dest, 'MI_' + J['name'] + '_Shirt', shirt_master(dest, TS, w, J.get('shirt_atlas', (0.6, 0.4))), {}, {}, w)
    if J.get('trousers'):
        TT = import_textures(J['tex_dir'], dest + '/Textures', ['T_Trousers_Detail_N', 'T_Trousers_Mask', 'T_Wool_Twill_N', 'T_Wool_Twill_A', 'T_Satin_N'], w)
        tm = master(dest, TT, w, 'M_MDTrousers', tuple(J['trousers_atlas']), 'T_Trousers_Detail_N', 'T_Trousers_Mask')
        tl = J.get('trousers_look', {})
        out['M_Trousers'] = instance(dest, 'MI_' + J['name'] + '_Trousers', tm, tl.get('vectors', {}), tl.get('scalars', {}), w)
    if J.get('shoes_material'):   # a child of Epic's shoe material (left untouched) with our own leather colours
        sl_ = J.get('shoes_look', {})
        out['M_Shoes'] = instance(dest, 'MI_' + J['name'] + '_Shoes', u.load_asset(J['shoes_material']), sl_.get('vectors', {}), sl_.get('scalars', {}), w)
    if J.get('chain'):
        out['M_Chain'] = instance(dest, 'MI_' + J['name'] + '_Chain', gold(dest, w), {}, {}, w)
    return out
