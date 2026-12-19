# Details + procedural cloth (no downloads): wool twill with chalk stripe in pattern grain, silk-lined back,
# horn buttons, welt pockets, watch pocket and an Albert chain. Then Cycles renders of the new and the old waistcoat.
import bpy, bmesh, os, sys, math, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.abspath('Scripts/VIII0D/garment/claude')); import tlib
OUTD = os.path.abspath('Saved/ClaudeVest'); IN = 0.0254
OLD = '--old' in sys.argv
if OLD:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(tlib.OUT, 'tailor_v12b.blend'))
    sc = bpy.context.scene
    for o in bpy.data.objects:
        if o.type in ('MESH', 'CURVE'): o.hide_render = o.name not in ('Arthur body (full)', 'Arthur under outfit', 'Waistcoat')
        if o.type == 'LIGHT': o.hide_render = True
    exec(open(os.path.join(os.path.dirname(__file__), 'look.py'), encoding='utf-8').read())
    old = bpy.data.objects['Waistcoat']; old.data.materials.clear(); old.data.materials.append(WOOL)
    if not old.data.uv_layers: old.data.uv_layers.new(name='UV')
    ol = old.data.uv_layers.active
    for l in old.data.loops:
        c = old.data.vertices[l.vertex_index].co; ol.data[l.index].uv = (c.x + c.y * 0.3, -c.z)
    for y in (0, 35, 180): shoot('old', y)
    print('FINISH old ok'); raise SystemExit
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUTD, 'vest_pbd.blend'))
sc = bpy.context.scene; vest = bpy.data.objects['Vest']; me = vest.data
for n in ('DressForm', 'Arms'): bpy.data.objects.remove(bpy.data.objects[n])
for o in bpy.data.objects:
    if o.type == 'MESH': o.hide_render = False
# body + base shirt from the tailor file (A-pose), and the old waistcoat for comparison
with bpy.data.libraries.load(os.path.join(tlib.OUT, 'tailor_v12.blend')) as (src, dst):
    dst.objects = []
body = bpy.data.objects['Arthur body (full)']; shirt = bpy.data.objects['Arthur under outfit']
# ---- per-face part (0 front_l, 1 front_r, 2 back)
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
pl = bm.verts.layers.int.get('part'); uvl = bm.loops.layers.uv['Pattern']; bm.faces.ensure_lookup_table()
fpart = [int(np.bincount([v[pl] for v in f.verts]).argmax()) for f in bm.faces]
cen = np.array([f.calc_center_median() for f in bm.faces]); nrm = np.array([f.normal for f in bm.faces])
cy = cen[:, 1].mean(); flip = (nrm[:, 0] * cen[:, 0] + nrm[:, 1] * (cen[:, 1] - cy)) < 0
if flip.mean() > 0.5: bmesh.ops.reverse_faces(bm, faces=bm.faces)
for f, p in zip(bm.faces, fpart): f.material_index = 1 if p == 2 else 0; f.smooth = True
bm.to_mesh(me)
# UV-space triangle lookup per part for placing details in pattern coordinates (inches)
TR = []
for f in bm.faces:
    TR.append((fpart[bm.faces.index(f)] if False else None))
tri = [(fpart[i], [Vector(l[uvl].uv) for l in f.loops], [l.vert.co.copy() for l in f.loops], f.normal.copy()) for i, f in enumerate(bm.faces)]
bm.free()
from mathutils.geometry import barycentric_transform, intersect_point_tri_2d
def at(part, x_in, y_in, lift=0.0):
    q = Vector((x_in * IN, -y_in * IN)); best = None
    for p, uv, co, n in tri:
        if p != part: continue
        if intersect_point_tri_2d(q, uv[0], uv[1], uv[2]):
            P = barycentric_transform(q.to_3d(), uv[0].to_3d(), uv[1].to_3d(), uv[2].to_3d(), co[0], co[1], co[2])
            return P + n * lift, n
        d = (q - (uv[0] + uv[1] + uv[2]) / 3).length
        if best is None or d < best[0]: best = (d, co, n)
    c = (best[1][0] + best[1][1] + best[1][2]) / 3; return c + best[2] * lift, best[2]
# ---- thickness
so = vest.modifiers.new('Wool', 'SOLIDIFY'); so.thickness = 0.0028; so.offset = 1; so.use_rim = True; so.material_offset_rim = 0
sb = vest.modifiers.new('Smooth', 'SUBSURF'); sb.levels = 1; sb.render_levels = 1
def obj(name, verts, faces, mat):
    m = bpy.data.meshes.new(name); m.from_pydata(verts, [], faces); m.update()
    for p in m.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, m); sc.collection.objects.link(o); o.data.materials.append(mat); return o
exec(open(os.path.join(os.path.dirname(__file__), 'look.py'), encoding='utf-8').read())
me.materials.clear(); me.materials.append(WOOL); me.materials.append(SILK)
# ---- buttons (6, horn, on the centre front of the left forepart)
bv, bf = [], []
btn_y = np.linspace(8.0, 22.2, 7)
def disc(c, n, r, h, seg=20):
    n = n.normalized(); t = n.orthogonal().normalized(); b = n.cross(t); o = len(bv)
    for k in range(seg):
        a = 2 * math.pi * k / seg; d = t * math.cos(a) + b * math.sin(a)
        bv.append(c + d * r); bv.append(c + d * r * 0.9 + n * h)
    bv.append(c + n * (h * 0.7))
    for k in range(seg):
        i, j = o + 2 * k, o + 2 * ((k + 1) % seg); bf.append([i, j, j + 1, i + 1]); bf.append([i + 1, j + 1, o + 2 * seg])
BTN = []
for y in btn_y:
    c, n = at(0, 0.0, y, 0.0032); disc(c, n, 0.0072, 0.0026); BTN.append((c, n))
obj('Vest buttons', bv, bf, HORN)
# ---- welts (raised strips) for two lower pockets and the watch pocket
tv, tf = [], []
def welt(part, x0, y0, x1, y1, w=0.55, seg=10):
    o = len(tv)
    for k in range(seg + 1):
        t = k / seg; x = x0 + (x1 - x0) * t; y = y0 + (y1 - y0) * t
        for dy, lift in ((-w / 2, 0.0025), (w / 2, 0.0025)):
            p, n = at(part, x, y + dy, lift); tv.append(p)
        for dy in (w / 2, -w / 2):
            p, n = at(part, x, y + dy, 0.0045); tv.append(p)
    for k in range(seg):
        a = o + 4 * k; b = a + 4
        for i in range(4): tf.append([a + i, b + i, b + (i + 1) % 4, a + (i + 1) % 4])
for part in (0, 1):
    welt(part, 2.6, 18.0, 6.9, 17.4)
welt(0, 3.6, 11.4, 6.6, 11.0, w=0.45)
obj('Vest trims', tv, tf, WOOL)
# ---- Albert chain: bar at the 3rd button, drooping to the lower pocket on the right forepart
a, na = BTN[3]; b, nb = at(1, 4.6, 17.7, 0.004)
pts = []
for k in range(25):
    t = k / 24; p = a.lerp(b, t); p.z -= 0.035 * math.sin(math.pi * t); n = na.lerp(nb, t).normalized()
    pts.append(p + n * (0.004 + 0.012 * math.sin(math.pi * t)))
cu = bpy.data.curves.new('Albert', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0017; cu.bevel_resolution = 3
spl = cu.splines.new('POLY'); spl.points.add(len(pts) - 1)
for sp, p in zip(spl.points, pts): sp.co = (p.x, p.y, p.z, 1)
ch = bpy.data.objects.new('Albert chain', cu); sc.collection.objects.link(ch); cu.materials.append(GOLD)
NEW = [vest, bpy.data.objects['Vest buttons'], bpy.data.objects['Vest trims'], ch]
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUTD, 'vest_final.blend'))
# the stand-in shirt is a loose T-shirt: tuck it to the dress-form shape the waistcoat was sewn on
for m in list(shirt.modifiers): shirt.modifiers.remove(m)
for m in list(body.modifiers): body.modifiers.remove(m)
MW = np.array(shirt.matrix_world); SV = np.array([v.co for v in shirt.data.vertices]) @ MW[:3, :3].T + MW[:3, 3]; cyS = SV[:, 1][(SV[:, 2] > 1.1) & (SV[:, 2] < 1.3)].mean()
k = np.interp(SV[:, 2], [0.90, 0.98, 1.06, 1.12, 1.22, 1.32, 2], [0.93, 0.91, 0.88, 0.88, 0.94, 1.0, 1.0])
SV[:, 0] *= k; SV[:, 1] = cyS + (SV[:, 1] - cyS) * k
SV = (SV - MW[:3, 3]) @ np.linalg.inv(MW[:3, :3]).T
for v, c in zip(shirt.data.vertices, SV): v.co = c
for y in (0, 35, 180): shoot('new', y)
shoot('new', 20, d=1.45, cz=1.2)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUTD, 'vest_final.blend'))
print('FINISH ok')
