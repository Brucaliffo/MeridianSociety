# Period fabrics. SPEC is shared with the Unreal material builder (plain data, no bpy at import time).
#   base: linear RGB, stripe: (rgb, pitch_m, width_frac) or None, rough, sheen, metal, twill: weave bump pitch (m) or 0
SPEC = {
    'wool':    dict(base=(0.018, 0.018, 0.021), stripe=None, rough=0.82, sheen=0.35, metal=0.0, twill=0.0018),      # black vicuna / barathea coating
    'wool_ch': dict(base=(0.030, 0.031, 0.036), stripe=((0.16, 0.16, 0.17), 0.014, 0.04), rough=0.86, sheen=0.25, metal=0.0, twill=0.0022),  # the pilot waistcoat
    'stripe':  dict(base=(0.055, 0.055, 0.058), stripe=((0.20, 0.20, 0.21), 0.009, 0.28), rough=0.8, sheen=0.25, metal=0.0, twill=0.0016),   # cashmere striped trousers
    'cotton':  dict(base=(0.80, 0.79, 0.76), stripe=None, rough=0.55, sheen=0.2, metal=0.0, twill=0.0),               # starched white shirting
    'silk':    dict(base=(0.012, 0.012, 0.014), stripe=None, rough=0.32, sheen=0.5, metal=0.0, twill=0.0008),          # black silk (ties, facings)
    'silk_grey': dict(base=(0.20, 0.20, 0.22), stripe=None, rough=0.30, sheen=0.5, metal=0.0, twill=0.0008),
    'lining':  dict(base=(0.045, 0.040, 0.038), stripe=None, rough=0.4, sheen=0.4, metal=0.0, twill=0.0),
    'leather': dict(base=(0.010, 0.009, 0.009), stripe=None, rough=0.18, sheen=0.0, metal=0.0, twill=0.0),         # polished calf
    'rubber':  dict(base=(0.025, 0.020, 0.018), stripe=None, rough=0.7, sheen=0.0, metal=0.0, twill=0.0),          # leather sole edge, dark
    'horn':    dict(base=(0.035, 0.022, 0.016), stripe=None, rough=0.28, sheen=0.0, metal=0.0, twill=0.0),
    'gold':    dict(base=(0.85, 0.62, 0.32), stripe=None, rough=0.22, sheen=0.0, metal=1.0, twill=0.0),
    'felt':    dict(base=(0.015, 0.015, 0.016), stripe=None, rough=0.75, sheen=0.6, metal=0.0, twill=0.0),         # hats
    'plush':   dict(base=(0.008, 0.008, 0.009), stripe=None, rough=0.25, sheen=0.8, metal=0.0, twill=0.0),         # silk plush top hat
    'linen':   dict(base=(0.86, 0.86, 0.84), stripe=None, rough=0.7, sheen=0.15, metal=0.0, twill=0.0),             # apron, cap
    'serge':   dict(base=(0.012, 0.013, 0.020), stripe=None, rough=0.85, sheen=0.2, metal=0.0, twill=0.0012),        # navy/black serge
    'stuff':   dict(base=(0.016, 0.016, 0.018), stripe=None, rough=0.8, sheen=0.2, metal=0.0, twill=0.0012),         # maid's black stuff dress
    'tweed':   dict(base=(0.045, 0.040, 0.034), stripe=((0.07, 0.06, 0.05), 0.006, 0.5), rough=0.92, sheen=0.1, metal=0.0, twill=0.0025),
    'worsted_grey': dict(base=(0.045, 0.046, 0.050), stripe=((0.09, 0.09, 0.095), 0.012, 0.06), rough=0.84, sheen=0.25, metal=0.0, twill=0.0018),
    'velvet':  dict(base=(0.010, 0.010, 0.012), stripe=None, rough=0.9, sheen=1.0, metal=0.0, twill=0.0),
    'skin':    dict(base=(0.45, 0.34, 0.28), stripe=None, rough=0.55, sheen=0.0, metal=0.0, twill=0.0),
}


def make(name, mid):
    import bpy, math
    sp = SPEC[name]; m = bpy.data.materials.new('m%d_%s' % (mid, name)); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links
    b = next((n for n in N if n.type == 'BSDF_PRINCIPLED'), None)
    if b is None:
        b = N.new('ShaderNodeBsdfPrincipled'); out = next((n for n in N if n.type == 'OUTPUT_MATERIAL'), None) or N.new('ShaderNodeOutputMaterial')
        Lk.new(b.outputs[0], out.inputs['Surface'])
    def sock(node, ident, o=False): return next(x for x in (node.outputs if o else node.inputs) if x.identifier == ident)
    col = (*sp['base'], 1)
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); Lk.new(tc.outputs['UV'], sep.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 700; nz.inputs['Detail'].default_value = 6; Lk.new(tc.outputs['UV'], nz.inputs['Vector'])
    base = N.new('ShaderNodeMix'); base.data_type = 'RGBA'; sock(base, 'A_Color').default_value = col
    sock(base, 'B_Color').default_value = tuple(min(1, c * 1.35) for c in sp['base']) + (1,); Lk.new(nz.outputs['Fac'], sock(base, 'Factor_Float'))
    last = sock(base, 'Result_Color', True)
    if sp['stripe']:
        (sc, pitch, wf) = sp['stripe']
        ms = N.new('ShaderNodeMath'); ms.operation = 'MULTIPLY'; ms.inputs[1].default_value = 1 / pitch; Lk.new(sep.outputs[0], ms.inputs[0])
        fr = N.new('ShaderNodeMath'); fr.operation = 'FRACT'; Lk.new(ms.outputs[0], fr.inputs[0])
        lt = N.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = wf; Lk.new(fr.outputs[0], lt.inputs[0])
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; Lk.new(last, sock(mx, 'A_Color')); sock(mx, 'B_Color').default_value = (*sc, 1)
        Lk.new(lt.outputs[0], sock(mx, 'Factor_Float')); last = sock(mx, 'Result_Color', True)
    Lk.new(last, b.inputs['Base Color'])
    if sp['twill']:
        add = N.new('ShaderNodeMath'); add.operation = 'ADD'; Lk.new(sep.outputs[0], add.inputs[0]); Lk.new(sep.outputs[1], add.inputs[1])
        mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 2 * math.pi / sp['twill']; Lk.new(add.outputs[0], mul.inputs[0])
        sn = N.new('ShaderNodeMath'); sn.operation = 'SINE'; Lk.new(mul.outputs[0], sn.inputs[0])
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.2; bp.inputs['Distance'].default_value = 0.0003
        hh = N.new('ShaderNodeMath'); hh.operation = 'ADD'; Lk.new(sn.outputs[0], hh.inputs[0]); Lk.new(nz.outputs['Fac'], hh.inputs[1])
        Lk.new(hh.outputs[0], bp.inputs['Height']); Lk.new(bp.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = sp['rough']; b.inputs['Metallic'].default_value = sp['metal']
    b.inputs['Sheen Weight'].default_value = sp['sheen']; b.inputs['Sheen Tint'].default_value = (0.7, 0.7, 0.75, 1)
    return m


def studio(sc):
    import bpy
    from mathutils import Vector
    sc.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA'):
        try:
            pr.compute_device_type = t; pr.get_devices(); [setattr(d, 'use', True) for d in pr.devices]; break
        except Exception: pass
    sc.cycles.device = 'GPU'; sc.cycles.samples = 96; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 800, 1100; sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = -0.4
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (0.30, 0.29, 0.28, 1); bg.inputs[1].default_value = 0.2
    def light(name, loc, energy, size):
        L = bpy.data.lights.new(name, 'AREA'); L.energy = energy; L.size = size; o = bpy.data.objects.new(name, L); sc.collection.objects.link(o)
        o.location = loc; d = Vector((0, 0.0, 1.1)) - Vector(loc); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    light('Key', (-1.8, 2.4, 2.4), 220, 1.8); light('Fill', (2.2, 1.6, 1.5), 50, 2.2); light('Rim', (0.8, -2.6, 2.2), 220, 1.4)
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam


def shoot(sc, path, yaw, cz, dist, lens):
    import bpy, math
    from mathutils import Vector
    cam = sc.camera; cam.data.lens = lens; r = math.radians(yaw)
    cam.location = (dist * math.sin(r), dist * math.cos(r), cz + 0.03); cam.rotation_euler = (math.radians(89.5), 0, math.radians(180) - r)
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)
