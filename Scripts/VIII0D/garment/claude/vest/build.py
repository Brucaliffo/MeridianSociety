# Pilot waistcoat: S.B. collarless (Vincent 1903, Diagram 41 style), drafted in inches on Arthur's measures,
# wrapped around a dress form and sewn with Blender cloth sewing springs. A-pose (MetaHuman bind pose).
import bpy, bmesh, os, sys, json, math, numpy as np
sys.path.insert(0, os.path.abspath('Scripts/VIII0D/garment/claude')); import tlib
from refit_lib import world_co, tris_of
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
OUTD = os.path.abspath('Saved/ClaudeVest'); IN = 0.0254; R = {}
bpy.ops.wm.open_mainfile(filepath=os.path.join(tlib.OUT, 'tailor_v12.blend'))
rig = tlib.arm(); tlib.mute_rig_constraints(); tlib.reset_pose()
body = bpy.data.objects['Arthur body (full)']; under = bpy.data.objects['Arthur under outfit']
for o in list(bpy.data.objects):
    if o.type in ('MESH', 'CURVE') and o not in (body, under): bpy.data.objects.remove(o)
for o in (body, under):
    for m in list(o.modifiers): o.modifiers.remove(m)
bone = {b.name: np.array(rig.matrix_world @ b.head_local) for b in rig.data.bones}
def armness(o):
    ids = [g.index for g in o.vertex_groups if g.name.startswith(('upperarm', 'lowerarm', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky'))]
    w = np.zeros(len(o.data.vertices))
    for v in o.data.vertices:
        for g in v.groups:
            if g.group in ids: w[v.index] += g.weight
    return w
# ---- dress form: base T-shirt torso, sleeves removed, waist taken in (the T-shirt hangs straight)
U = world_co(under); UT = tris_of(under); au = armness(under)
UT = UT[au[UT].mean(1) < 0.35]
cy = U[:, 1][(U[:, 2] > 1.1) & (U[:, 2] < 1.3)].mean()
def s_of(z):  # radial scale by height
    return np.interp(z, [0.90, 0.98, 1.06, 1.12, 1.22, 1.32, 2], [0.95, 0.93, 0.90, 0.90, 0.95, 1.0, 1.0])
F = U.copy(); F[:, 0] *= s_of(U[:, 2]); F[:, 1] = cy + (U[:, 1] - cy) * s_of(U[:, 2])
me = bpy.data.meshes.new('DressForm'); me.from_pydata(F.tolist(), [], UT.tolist()); me.update()
form = bpy.data.objects.new('DressForm', me); bpy.context.scene.collection.objects.link(form)
form.modifiers.new('Collision', 'COLLISION'); form.collision.thickness_outer = 0.004; form.collision.cloth_friction = 8
# arms of the body also collide
Bw = world_co(body); BT = tris_of(body); ab = armness(body); BT = BT[ab[BT].mean(1) > 0.6]
me2 = bpy.data.meshes.new('Arms'); me2.from_pydata(Bw.tolist(), [], BT.tolist()); me2.update()
arms = bpy.data.objects.new('Arms', me2); bpy.context.scene.collection.objects.link(arms); arms.modifiers.new('Collision', 'COLLISION')
# ---- section of the dress form at height z (offset outward), as r(theta), theta 0 = front (-y), +pi/2 = +x
def section(z, off):
    q = FT[np.abs(FT[:, 2] - z) < 0.008]
    q = q[np.abs(q[:, 0]) < 0.24]
    a = np.arctan2(q[:, 0], -(q[:, 1] - cy)); r = np.hypot(q[:, 0], q[:, 1] - cy)
    th = np.linspace(-math.pi, math.pi, 145); rr = np.full(145, np.nan)
    for i, t in enumerate(th):
        m = np.abs((a - t + math.pi) % (2 * math.pi) - math.pi) < 0.06
        if m.any(): rr[i] = r[m].max()
    ok = ~np.isnan(rr); rr = np.interp(th, th[ok], rr[ok], period=2 * math.pi)
    rr = np.convolve(np.r_[rr[-3:], rr, rr[:3]], np.ones(7) / 7, 'valid')
    return th, rr + off
FT = F[np.unique(UT)]
SEC = {}
def girth_in(z):
    th, rr = section(z, 0.0); P_ = np.c_[rr * np.sin(th), rr * np.cos(th)]
    return np.linalg.norm(np.diff(np.vstack([P_, P_[:1]]), axis=0), axis=1).sum() / IN
def wrap(z, s, start, sign, off):
    """point at arc length s (m) from the front (start=0) or back (start=pi) centre, going toward sign*x"""
    k = round(z, 3)
    if k not in SEC: SEC[k] = section(z, off)
    th, rr = SEC[k]
    P = np.c_[rr * np.sin(th), cy - rr * np.cos(th)]
    i0 = int(np.argmin(np.abs(th - (start if start == 0 else math.pi))))
    order = list(range(i0, len(th))) + list(range(0, i0)) if sign * (1 if start == 0 else -1) > 0 else list(range(i0, -1, -1)) + list(range(len(th) - 1, i0, -1))
    acc = 0.0; prev = P[order[0]]
    if s < 0:  # past the centre (button stand): go the other way
        return wrap(z, -s, start, -sign, off)
    for j in order[1:]:
        d = np.linalg.norm(P[j] - prev)
        if acc + d >= s:
            t = (s - acc) / d; xy = prev + (P[j] - prev) * t; return np.array([xy[0], xy[1], z])
        acc += d; prev = P[j]
    return np.array([prev[0], prev[1], z])
# ---- the draft (inches; x from centre front / centre back toward the side, y down from nape level)
nape0 = bone['neck_01'][2] + 0.005
B = girth_in(nape0 - 10.3 * IN) + 1.5; Wt = girth_in(nape0 - 17.0 * IN) + 2.0
R['form_chest_in'] = round(B - 1.5, 1); R['form_waist_in'] = round(Wt - 2.0, 1)
side_chest = B / 4 + 1 / 8; side_waist = Wt / 4 + 1 / 8
FRONT = [(3.0, 0.6), (6.1, 2.3), (6.55, 4.0), (6.85, 6.0), (7.3, 8.0), (8.2, 9.6), (side_chest, 10.3), (9.35, 13.5), (8.8, 16.0), (side_waist, 17.0), (9.0, 21.1),
         (6.0, 22.4), (3.0, 23.7), (0.8, 24.8), (-0.75, 23.4), (-0.75, 17.0), (-0.75, 7.4), (0.15, 5.6), (1.2, 3.8), (2.2, 2.0)]
BACKH = [(0.0, 0.8), (2.9, 0.0), (6.0, 1.5), (6.85, 3.5), (7.25, 5.5), (7.6, 7.5), (8.3, 9.4), (side_chest, 10.3), (9.35, 13.5), (8.8, 16.0), (side_waist, 17.0), (9.0, 20.9), (4.5, 21.2), (0.35, 21.3), (0.4, 17.0), (0.25, 13.0), (0.0, 8.0)]
BACK = [(x, y) for x, y in BACKH[1:13]] + [(0.35, 18.4)] + [(-x, y) for x, y in reversed(BACKH[1:13])] + [(0.0, 0.8)]
BACK = [p for p in BACK if not (p == (0.35, 18.4))]
BACK = [(x, y) for x, y in BACKH[1:13]] + [(0.0, 21.35)] + [(-x, y) for x, y in reversed(BACKH[1:13])] + [(0.0, 0.8)]
def resample(poly, step):
    P = np.array(poly + [poly[0]], float); out = []
    for a, b in zip(P[:-1], P[1:]):
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / step)))
        for k in range(n): out.append(a + (b - a) * k / n)
    return np.array(out)
def panel(name, poly, step=0.45):
    bnd = resample(poly, step); xs = np.arange(bnd[:, 0].min(), bnd[:, 0].max(), step); ys = np.arange(bnd[:, 1].min(), bnd[:, 1].max(), step)
    inner = []
    PP = np.array(poly)
    def inside(p):
        x, y = p; c = False; n = len(PP)
        for i in range(n):
            x1, y1 = PP[i]; x2, y2 = PP[(i + 1) % n]
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
        return c
    for i, x in enumerate(xs):
        for y in ys:
            p = (x + (0.5 * step if int(round((y - ys[0]) / step)) % 2 else 0), y)
            if inside(p) and np.min(np.linalg.norm(bnd - p, axis=1)) > 0.6 * step: inner.append(p)
    pts = [Vector((p[0], p[1])) for p in np.vstack([bnd, np.array(inner)])]
    nb = len(bnd); edges = [(i, (i + 1) % nb) for i in range(nb)]
    out = delaunay_2d_cdt(pts, edges, [], 1, 1e-6)  # output type 1: inside constraint boundary
    V2 = np.array([[v.x, v.y] for v in out[0]]); faces = [list(f) for f in out[2]]
    return V2, faces
FRONT_M = panel('front', FRONT); BACK_M = panel('back', BACK)
R['tris'] = [len(FRONT_M[1]), len(BACK_M[1])]
nape = bone['neck_01'][2] + 0.005
def place(V2, kind, side):
    out = []
    for x, y in V2:
        z = nape - y * IN
        if kind == 'front':
            off = 0.016 + (0.003 if side > 0 else 0.0)  # left front laps over the right
            out.append(wrap(z, x * IN, 0, side, off))
        else:
            out.append(wrap(z, abs(x) * IN, math.pi, 1 if x >= 0 else -1, 0.016))
    return np.array(out)
verts = []; faces = []; uv = []; part = []; coords2d = []
def add(V2, F_, P3, tag):
    o = len(verts); verts.extend(P3.tolist()); faces.extend([[i + o for i in f] for f in F_]); part.extend([tag] * len(P3)); coords2d.extend(V2.tolist()); return o
oL = add(FRONT_M[0], FRONT_M[1], place(FRONT_M[0], 'front', +1), 'front_l')
Rv = FRONT_M[0].copy(); oR = add(Rv, [f[::-1] for f in FRONT_M[1]], place(Rv, 'front', -1), 'front_r')
oB = add(BACK_M[0], BACK_M[1], place(BACK_M[0], 'back', 0), 'back')
C2 = np.array(coords2d); PT = np.array(part)
def near(tag, x, y):
    idx = np.where(PT == tag)[0]; d = np.hypot(C2[idx, 0] - x, C2[idx, 1] - y); return idx[np.argmin(d)]
def seam_pts(tag, a, b, n, mirror=1):
    return [near(tag, mirror * (a[0] + (b[0] - a[0]) * t), a[1] + (b[1] - a[1]) * t) for t in np.linspace(0, 1, n)]
sew = []
def seam(ta, tb, poly_a, poly_b, n, ma=1, mb=1):
    A = []; Bq = []
    for (a0, a1), (b0, b1) in zip(zip(poly_a[:-1], poly_a[1:]), zip(poly_b[:-1], poly_b[1:])):
        A += seam_pts(ta, a0, a1, n, ma); Bq += seam_pts(tb, b0, b1, n, mb)
    for i, j in zip(A, Bq):
        if i != j: sew.append((int(i), int(j)))
side_f = [(side_chest, 10.3), (9.35, 13.5), (8.8, 16.0), (side_waist, 17.0), (9.0, 21.1)]
side_b = [(side_chest, 10.3), (9.35, 13.5), (8.8, 16.0), (side_waist, 17.0), (9.0, 20.9)]
for sgn, tf in ((1, 'front_l'), (-1, 'front_r')):
    seam(tf, 'back', side_f, side_b, 8, 1, sgn)
    seam(tf, 'back', [(3.0, 0.6), (6.1, 2.3)], [(2.9, 0.0), (6.0, 1.5)], 9, 1, sgn)
btn_y = np.linspace(8.0, 22.2, 7)
for y in btn_y: sew.append((int(near('front_l', 0.0, y)), int(near('front_r', 0.0, y))))
R['sew_pairs'] = len(sew)
me3 = bpy.data.meshes.new('Vest'); me3.from_pydata(verts, sew, faces); me3.update()
vest = bpy.data.objects.new('Vest', me3); bpy.context.scene.collection.objects.link(vest)
# remember the 2D pattern coordinates as UV and part ids as an attribute
uvl = me3.uv_layers.new(name='Pattern')
for poly in me3.polygons:
    for li in poly.loop_indices:
        vi = me3.loops[li].vertex_index; uvl.data[li].uv = (C2[vi, 0] * IN, -C2[vi, 1] * IN)
pa = me3.attributes.new('part', 'INT', 'POINT'); pa.data.foreach_set('value', [ {'front_l': 0, 'front_r': 1, 'back': 2}[t] for t in PT])
P0 = np.array(verts); g0 = [float(np.linalg.norm(P0[i] - P0[j])) for i, j in sew]
R['initial_gap_mm'] = [round(np.mean(g0) * 1000, 1), round(np.max(g0) * 1000, 1)]
if '--place-only' in sys.argv:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUTD, 'vest_place.blend')); print('VEST', json.dumps(R)); raise SystemExit
mod = vest.modifiers.new('Cloth', 'CLOTH'); cs = mod.settings
cs.quality = 10; cs.mass = 0.004; cs.air_damping = 5
cs.tension_stiffness = 30; cs.compression_stiffness = 30; cs.shear_stiffness = 10; cs.bending_stiffness = 1.5
cs.use_sewing_springs = True; cs.sewing_force_max = 0
cs.shrink_min = 0.0
mod.collision_settings.distance_min = 0.003; mod.collision_settings.use_self_collision = False; mod.collision_settings.self_distance_min = 0.002
mod.collision_settings.collision_quality = 3
sc = bpy.context.scene; sc.frame_start = 1; sc.frame_end = 100; mod.point_cache.frame_end = 100
ew = cs.effector_weights
ew.gravity = 0.0; ew.keyframe_insert('gravity', frame=1); ew.keyframe_insert('gravity', frame=45)
ew.gravity = 1.0; ew.keyframe_insert('gravity', frame=70)
for f in range(1, 101):
    sc.frame_set(f)
    if f in (45, 100):
        ev_ = vest.evaluated_get(bpy.context.evaluated_depsgraph_get()); Pf = np.array([ev_.matrix_world @ v.co for v in ev_.data.vertices])
        R['gap_f%d_mm' % f] = round(float(np.mean([np.linalg.norm(Pf[i] - Pf[j]) for i, j in sew])) * 1000, 1)
dg = bpy.context.evaluated_depsgraph_get(); ev = vest.evaluated_get(dg)
Pfin = np.array([ev.matrix_world @ v.co for v in ev.data.vertices])
gaps = [float(np.linalg.norm(Pfin[i] - Pfin[j])) for i, j in sew]
R['sew_gap_mm'] = [round(np.mean(gaps) * 1000, 1), round(np.max(gaps) * 1000, 1)]
vest.modifiers.remove(mod)
for v, p in zip(me3.vertices, Pfin): v.co = Vector(p)
# weld sewn pairs
bm = bmesh.new(); bm.from_mesh(me3); bm.verts.ensure_lookup_table()
targetmap = {}
for i, j in sew:
    a, b = bm.verts[i], bm.verts[j]
    if a in targetmap or b in targetmap: continue
    mid = (a.co + b.co) / 2; b.co = mid; targetmap[a] = b
loose = [e for e in bm.edges if not e.link_faces]
bmesh.ops.weld_verts(bm, targetmap=targetmap)
bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context='EDGES')
bm.to_mesh(me3); bm.free()
R['verts'] = len(me3.vertices)
json.dump(R, open(os.path.join(OUTD, 'build_report.json'), 'w'), indent=1); print('VEST', json.dumps(R))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUTD, 'vest_sim.blend'))
