import bpy, math
from mathutils import Vector
# ---- materials
def bsdf(m):
    nt = m.node_tree; b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if b is None:
        b = nt.nodes.new('ShaderNodeBsdfPrincipled')
        out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None) or nt.nodes.new('ShaderNodeOutputMaterial')
        nt.links.new(b.outputs[0], out.inputs['Surface'])
    return b
def sock(node, ident, out=False):
    coll = node.outputs if out else node.inputs
    return next(x for x in coll if x.identifier == ident)
def mat_wool():
    m = bpy.data.materials.new('Wool'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links
    bs = bsdf(m); tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); Lk.new(tc.outputs['UV'], sep.inputs[0])
    # twill: diagonal ribs, 2.2 mm pitch
    add = N.new('ShaderNodeMath'); add.operation = 'ADD'; Lk.new(sep.outputs[0], add.inputs[0]); Lk.new(sep.outputs[1], add.inputs[1])
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 2 * math.pi / 0.0022; Lk.new(add.outputs[0], mul.inputs[0])
    sn = N.new('ShaderNodeMath'); sn.operation = 'SINE'; Lk.new(mul.outputs[0], sn.inputs[0])
    # chalk stripe every 14 mm along the grain (pattern x)
    ms = N.new('ShaderNodeMath'); ms.operation = 'MULTIPLY'; ms.inputs[1].default_value = 2 * math.pi / 0.014; Lk.new(sep.outputs[0], ms.inputs[0])
    cs = N.new('ShaderNodeMath'); cs.operation = 'COSINE'; Lk.new(ms.outputs[0], cs.inputs[0])
    st = N.new('ShaderNodeMapRange'); st.inputs[1].default_value = 0.985; st.inputs[2].default_value = 1.0; Lk.new(cs.outputs[0], st.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900; nz.inputs['Detail'].default_value = 6; Lk.new(tc.outputs['UV'], nz.inputs['Vector'])
    base = N.new('ShaderNodeMix'); base.data_type = 'RGBA'; sock(base, 'A_Color').default_value = (0.030, 0.031, 0.036, 1); sock(base, 'B_Color').default_value = (0.045, 0.046, 0.052, 1)
    Lk.new(nz.outputs['Fac'], sock(base, 'Factor_Float'))
    col = N.new('ShaderNodeMix'); col.data_type = 'RGBA'; sock(col, 'B_Color').default_value = (0.16, 0.16, 0.17, 1)
    Lk.new(sock(base, 'Result_Color', True), sock(col, 'A_Color')); fac = N.new('ShaderNodeMath'); fac.operation = 'MULTIPLY'; fac.inputs[1].default_value = 0.55
    Lk.new(st.outputs[0], fac.inputs[0]); Lk.new(fac.outputs[0], sock(col, 'Factor_Float')); Lk.new(sock(col, 'Result_Color', True), bs.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.25; bp.inputs['Distance'].default_value = 0.0004
    hh = N.new('ShaderNodeMath'); hh.operation = 'ADD'; Lk.new(sn.outputs[0], hh.inputs[0]); Lk.new(nz.outputs['Fac'], hh.inputs[1])
    Lk.new(hh.outputs[0], bp.inputs['Height']); Lk.new(bp.outputs['Normal'], bs.inputs['Normal'])
    bs.inputs['Roughness'].default_value = 0.88; bs.inputs['Sheen Weight'].default_value = 0.25; bs.inputs['Sheen Tint'].default_value = (0.6, 0.6, 0.65, 1)
    return m
def mat_simple(name, col, rough, metal=0.0, sheen=0.0, aniso=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = bsdf(m)
    b.inputs['Base Color'].default_value = col; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Anisotropic'].default_value = aniso; return m
WOOL = mat_wool(); SILK = mat_simple('Silk lining', (0.10, 0.075, 0.06, 1), 0.32, aniso=0.6)
HORN = mat_simple('Horn', (0.035, 0.022, 0.016, 1), 0.28); GOLD = mat_simple('Gold', (0.85, 0.62, 0.32, 1), 0.22, metal=1.0)
COTTON = mat_simple('Shirt cotton', (0.78, 0.77, 0.74, 1), 0.7, sheen=0.4); SKIN = mat_simple('Clay', (0.45, 0.36, 0.30, 1), 0.6)
# ---- render
sc.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences
for t in ('OPTIX', 'CUDA'):
    try:
        pr.compute_device_type = t; pr.get_devices(); [setattr(d, 'use', True) for d in pr.devices]; break
    except Exception: pass
sc.cycles.device = 'GPU'; sc.cycles.samples = 128; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 800, 1000; sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (0.32, 0.31, 0.30, 1); bg.inputs[1].default_value = 0.3
def light(name, loc, energy, size):
    L = bpy.data.lights.new(name, 'AREA'); L.energy = energy; L.size = size; o = bpy.data.objects.new(name, L); sc.collection.objects.link(o)
    o.location = loc; d = Vector((0, 0.15, 1.25)) - Vector(loc); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
light('Key', (-1.6, -2.2, 2.2), 140, 1.6); light('Fill', (2.0, -1.4, 1.4), 35, 2.0); light('Rim', (0.6, 2.4, 2.0), 110, 1.2)
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 85
def shoot(tag, yaw, d=3.0, cz=1.2):
    r = math.radians(yaw); c = Vector((0, 0.15, cz))
    cam.location = (c.x + d * math.sin(r), c.y - d * math.cos(r), c.z + 0.05); cam.rotation_euler = (math.radians(88.5), 0, r)
    sc.render.filepath = os.path.join(OUTD, 'cy_%s_%03d%s.png' % (tag, yaw, '' if d == 3.0 else 'c')); bpy.ops.render.render(write_still=True)
body = bpy.data.objects['Arthur body (full)']; shirt = bpy.data.objects['Arthur under outfit']
for o, mt in ((body, SKIN), (shirt, COTTON)):
    o.data.materials.clear(); o.data.materials.append(mt)
