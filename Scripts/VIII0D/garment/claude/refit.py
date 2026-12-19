"""Refit Codex's V9 outfit (a COPY: Saved/ClaudeTailor/source_v9.blend) to Arthur's MetaHuman body.

- coat: waist suppression, shoulders and sleeves closer to the body, straighter skirt,
  morning-coat front cut-away and a centre-back vent between the tails
- trousers: slimmer legs, straight from knee to hem
- every garment re-skinned from the full MetaHuman body weights (V7Body.fbx)
Writes Saved/ClaudeTailor/tailor_v12.blend. Never touches Codex's files.
"""
import bpy, bmesh, math, os, sys, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

sys.path.insert(0, os.path.dirname(__file__))
import tlib

ROOT = tlib.ROOT
OUT = tlib.OUT
P = dict(
    coat_ease_chest=0.026, coat_ease_waist=0.019, coat_ease_hip=0.026, coat_ease_shoulder=0.016,
    sleeve_ease=0.024, coat_min=0.010, skirt_flare=0.07, skirt_ease=0.030,
    tr_ease_seat=0.016, tr_ease_thigh=0.020, tr_knee=(0.076, 0.074), tr_hem=(0.072, 0.070),
    cut_top=0.995, cut_side_deg=122.0, vent_top=0.90, vent_open=0.004,
)
REPORT = {}

def world_co(o):
    me = o.data; co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3); M = np.array(o.matrix_world)
    return co @ M[:3, :3].T + M[:3, 3]

def set_world_co(o, W):
    M = np.array(o.matrix_world.inverted())
    L = W @ M[:3, :3].T + M[:3, 3]
    o.data.vertices.foreach_set('co', L.ravel()); o.data.update()

def tris_of(o):
    me = o.data; me.calc_loop_triangles()
    t = np.zeros(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('vertices', t)
    return t.reshape(-1, 3)

def bvh_from(co, tris):
    return BVHTree.FromPolygons([tuple(map(float, v)) for v in co], [tuple(map(int, t)) for t in tris])

def adjacency(o):
    n = len(o.data.vertices); e = np.zeros(len(o.data.edges) * 2, int); o.data.edges.foreach_get('vertices', e)
    e = e.reshape(-1, 2); return n, e

def smooth_field(o, D, iters=12, fac=0.5, mask=None):
    n, e = adjacency(o)
    for _ in range(iters):
        acc = np.zeros_like(D); cnt = np.zeros(n)
        np.add.at(acc, e[:, 0], D[e[:, 1]]); np.add.at(acc, e[:, 1], D[e[:, 0]])
        np.add.at(cnt, e[:, 0], 1); np.add.at(cnt, e[:, 1], 1)
        avg = acc / np.maximum(cnt, 1)[:, None]
        Dn = D + fac * (avg - D)
        D = Dn if mask is None else np.where(mask[:, None], Dn, D)
    return D

# ---------------------------------------------------------------- scene
src = os.path.join(OUT, 'source_v9.blend')
bpy.ops.wm.open_mainfile(filepath=src)
arm = tlib.arm(); arm.data.pose_position = 'REST'
for pb in arm.pose.bones:
    pb.location = (0, 0, 0); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
bpy.context.view_layer.update()
skin = bpy.data.objects['Arthur skin']

# Under-surface = MetaHuman body (MHC collapses the faces hidden by its outfit, so those are dropped)
# + the MetaHuman base outfit (T-shirt / shorts) that covered them. Positions from my UE dump (same
# vertex order), bone weights from Codex's FBX exports of the same meshes.
def import_mesh(fn):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(ROOT, 'Saved', 'Blender', fn))
    new = [o for o in bpy.data.objects if o not in before]
    m = [o for o in new if o.type == 'MESH'][0]
    for o in new:
        if o is not m: bpy.data.objects.remove(o, do_unlink=True)
    m.parent = None; m.matrix_world = skin.matrix_world.copy(); m.modifiers.clear()
    if m.data.shape_keys: m.shape_key_clear()
    return m
dump = np.fromfile(os.path.join(ROOT, 'Saved', 'Garment', 'body_ref_verts.bin'), '<f4').reshape(-1, 3)
off = np.array(skin.matrix_world.translation)
body = import_mesh('V7Body.fbx'); nb_ = len(body.data.vertices)
outfit = import_mesh('V7Base.fbx'); no_ = len(outfit.data.vertices)
REPORT['dump_counts'] = [len(dump), nb_, no_]
Bpos = dump[:nb_] * np.array([0.01, -0.01, 0.01]) + off
Opos = dump[nb_:nb_ + no_] * np.array([0.01, -0.01, 0.01]) + off
REPORT['outfit_order_err_mm'] = float(np.abs(world_co(outfit) - Opos).max() * 1000)
if REPORT['outfit_order_err_mm'] > 5: Opos = world_co(outfit)
collapsed = np.linalg.norm(dump[:nb_], axis=1) < 1.0
REPORT['collapsed_body_verts'] = int(collapsed.sum())
S = world_co(skin)
names = sorted({g.name for g in body.vertex_groups} | {g.name for g in outfit.vertex_groups})
ni = {n: i for i, n in enumerate(names)}
def weights_of(o):
    W = np.zeros((len(o.data.vertices), len(names)), np.float32); gm = {g.index: ni[g.name] for g in o.vertex_groups}
    for v in o.data.vertices:
        for g in v.groups: W[v.index, gm[g.group]] = g.weight
    return W
bt = tris_of(body); bt = bt[~collapsed[bt].any(1)]
ot = tris_of(outfit) + nb_
B = np.vstack([Bpos, Opos]); BT = np.vstack([bt, ot]); BW = np.vstack([weights_of(body), weights_of(outfit)])
bvg = names
body_bvh = bvh_from(B, BT)
REPORT['under_bbox'] = [B[~np.r_[collapsed, np.zeros(no_, bool)]].min(0).round(3).tolist(), B.max(0).round(3).tolist()]
set_world_co(body, Bpos)
set_world_co(outfit, Opos); outfit.name = 'Arthur under outfit'; outfit.hide_render = True
mo = outfit.modifiers.new('Armature', 'ARMATURE'); mo.object = arm; print('DBGMOD', outfit.name, [m.type for m in outfit.modifiers], mo.object)
body.name = 'Arthur body (full)'
arm_bones = [i for i, n in enumerate(bvg) if n.startswith(('upperarm', 'lowerarm', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky'))]
armness_v = BW[:, arm_bones].sum(1)
valid = np.r_[~collapsed, np.ones(no_, bool)]
armness_v = np.where(valid, armness_v, 9)

coat = bpy.data.objects['V6 | Redingote']
trousers = bpy.data.objects['Trousers']
mains_other = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(('Waistcoat', 'Shirt'))]
visible = [o for o in bpy.data.objects if o.type == 'MESH' and o.visible_get() and o not in (skin, body) and not o.name.startswith('Arthur under')]

# body centre line (for the radial work on hips / skirt / legs)
def body_center(z, band=0.012):
    s = B[(np.abs(B[:, 2] - z) < band) & (np.abs(B[:, 0]) < 0.24) & (armness_v[:] < 0.3)]
    return np.array([s[:, 0].mean(), (s[:, 1].min() + s[:, 1].max()) / 2]) if len(s) > 20 else None
C_hip = body_center(0.93); REPORT['hip_center'] = C_hip.round(4).tolist()

# ---------------------------------------------------------------- assign detail objects to coat / trousers / other
C0 = world_co(coat); T0 = world_co(trousers)
coat_bvh0 = bvh_from(C0, tris_of(coat)); tr_bvh0 = bvh_from(T0, tris_of(trousers))
other_bvhs = [bvh_from(world_co(o), tris_of(o)) for o in mains_other]
group = {}
for o in visible:
    if o in (coat, trousers) or o in mains_other: continue
    W = world_co(o)
    if len(W) == 0: continue
    smp = W[np.linspace(0, len(W) - 1, min(len(W), 40)).astype(int)]
    def md(bv): return np.median([bv.find_nearest(Vector(p))[3] or 9 for p in smp])
    dc, dt = md(coat_bvh0), md(tr_bvh0); do = min([md(b) for b in other_bvhs] + [9])
    group[o.name] = 'coat' if dc <= min(dt, do) else ('trousers' if dt <= do else 'other')
REPORT['groups'] = {k: sum(1 for v in group.values() if v == k) for k in ('coat', 'trousers', 'other')}

# ---------------------------------------------------------------- COAT torso + sleeves: conform with ease
def coat_ease(z, armn):
    if armn > 0.5: return P['sleeve_ease']
    # z (bind pose): shoulder 1.40+, chest 1.22-1.36, waist ~1.05-1.10, hip 0.93-0.98
    pts = [(0.90, P['coat_ease_hip']), (0.97, P['coat_ease_hip']), (1.07, P['coat_ease_waist']),
           (1.12, P['coat_ease_waist']), (1.24, P['coat_ease_chest']), (1.36, P['coat_ease_chest']), (1.44, P['coat_ease_shoulder'])]
    zs, es = zip(*pts); return float(np.interp(z, zs, es))

D = np.zeros_like(C0); torso = C0[:, 2] > 0.93
armn_c = np.zeros(len(C0))
for i, p in enumerate(C0):
    loc, nrm, fi, dist = body_bvh.find_nearest(Vector(p))
    if loc is None: continue
    tri = BT[fi]; armn_c[i] = armness_v[tri].mean()
    if not torso[i]: continue
    d = Vector(p) - loc
    inside = d.dot(nrm) < 0
    dist = -dist if inside else dist
    e = coat_ease(p[2], armn_c[i])
    dirv = nrm if inside or d.length < 1e-6 else d.normalized()
    if dist > e: D[i] = -np.array(dirv) * (dist - e)
    elif dist < P['coat_min']: D[i] = np.array(dirv) * (P['coat_min'] - dist) if not inside else np.array(nrm) * (P['coat_min'] - dist)
# fade into the skirt so the hip line has no step
fade = np.clip((C0[:, 2] - 0.90) / 0.06, 0, 1)
D *= fade[:, None]
D = smooth_field(coat, D, iters=25, fac=0.6)
C1 = C0 + D

# ---------------------------------------------------------------- COAT skirt: straight hang from the hip line
def polar(Pt, c):
    dx, dy = Pt[:, 0] - c[0], Pt[:, 1] - c[1]
    return np.hypot(dx, dy), np.arctan2(dx, -dy)   # theta 0 = front (-Y)
r_all, th_all = polar(C1, C_hip)
band = (C1[:, 2] > 0.93) & (C1[:, 2] < 0.98) & (armn_c < 0.3)
nb = 36; bins = ((th_all + np.pi) / (2 * np.pi) * nb).astype(int) % nb
rh = np.full(nb, np.nan)
for b in range(nb):
    s = r_all[band & (bins == b)]
    if len(s): rh[b] = np.percentile(s, 90)
ok = ~np.isnan(rh); idx = np.arange(nb)
rh = np.interp(idx, idx[ok], rh[ok], period=nb)
rh = np.convolve(np.r_[rh[-2:], rh, rh[:2]], np.ones(5) / 5, 'valid')
sk_mask = C1[:, 2] < 0.97
thf = (th_all + np.pi) / (2 * np.pi) * nb
R_allow = np.interp(thf, np.arange(nb + 1), np.r_[rh, rh[0]]) + P['skirt_flare'] * np.clip(0.95 - C1[:, 2], 0, None)
w = np.clip((0.97 - C1[:, 2]) / 0.05, 0, 1) * sk_mask
scale = np.where(r_all > R_allow, R_allow / np.maximum(r_all, 1e-6), 1.0)
scale = 1 + (scale - 1) * w
C2 = C1.copy()
C2[:, 0] = C_hip[0] + (C1[:, 0] - C_hip[0]) * scale
C2[:, 1] = C_hip[1] + (C1[:, 1] - C_hip[1]) * scale
# keep the skirt clear of seat and thighs
for i in np.where(sk_mask)[0]:
    loc, nrm, fi, dist = body_bvh.find_nearest(Vector(C2[i]))
    if loc is None: continue
    d = Vector(C2[i]) - loc
    if d.dot(nrm) < 0 or dist < P['skirt_ease'] * 0.5:
        C2[i] = np.array(loc + nrm * P['skirt_ease'] * 0.5)
D2 = smooth_field(coat, C2 - C0, iters=6, fac=0.5)
C2 = C0 + D2
# keep coat outside waistcoat / shirt
for bv in other_bvhs:
    for i in range(len(C2)):
        loc, nrm, fi, dist = bv.find_nearest(Vector(C2[i]), 0.02)
        if loc is None: continue
        d = Vector(C2[i]) - loc
        if d.dot(nrm) < 0.006: C2[i] = np.array(loc + nrm * 0.006)
set_world_co(coat, C2)
REPORT['coat_shift_mm'] = dict(mean=float(np.linalg.norm(C2 - C0, axis=1).mean() * 1000), max=float(np.linalg.norm(C2 - C0, axis=1).max() * 1000))

# ---------------------------------------------------------------- TROUSERS: radial scaling (keeps the cloth thickness)
def body_leg_section(z, side):
    s = B[(np.abs(B[:, 2] - z) < 0.01) & (side * B[:, 0] > 0.005) & (np.abs(B[:, 0]) < 0.26) & (armness_v < 0.3)]
    return s
T1 = T0.copy()
crotch = 0.80
for side in (1, -1):
    m = (side * T0[:, 0] > 0) & (T0[:, 2] < crotch + 0.02)
    zs = np.arange(0.0, crotch + 0.03, 0.01)
    cx, cy, ax, ay = [], [], [], []
    for z in zs:
        s = body_leg_section(min(max(z, 0.12), crotch - 0.02), side)
        cx.append((s[:, 0].min() + s[:, 0].max()) / 2); cy.append((s[:, 1].min() + s[:, 1].max()) / 2)
        ax.append((s[:, 0].max() - s[:, 0].min()) / 2 + P['tr_ease_thigh']); ay.append((s[:, 1].max() - s[:, 1].min()) / 2 + P['tr_ease_thigh'])
    cx, cy, ax, ay = map(np.array, (cx, cy, ax, ay))
    knee = 0.50; k = np.argmin(np.abs(zs - knee))
    # straight leg from knee to hem: centre line and radii linear
    low = zs < knee
    t = (knee - zs[low]) / (knee - 0.05)
    cx[low] = cx[k] + (np.interp(0.12, zs, cx) - cx[k]) * t
    cy[low] = cy[k] + (np.interp(0.12, zs, cy) - cy[k]) * t
    ax[low] = P['tr_knee'][0] + (P['tr_hem'][0] - P['tr_knee'][0]) * t
    ay[low] = P['tr_knee'][1] + (P['tr_hem'][1] - P['tr_knee'][1]) * t
    ax[k:] = np.maximum(ax[k:], P['tr_knee'][0]); ay[k:] = np.maximum(ay[k:], P['tr_knee'][1])
    ax = np.convolve(np.r_[ax[:3], ax, ax[-3:]], np.ones(7) / 7, 'valid'); ay = np.convolve(np.r_[ay[:3], ay, ay[-3:]], np.ones(7) / 7, 'valid')
    ii = np.where(m)[0]; p = T0[ii]
    c_x = np.interp(p[:, 2], zs, cx); c_y = np.interp(p[:, 2], zs, cy)
    a = np.interp(p[:, 2], zs, ax); b = np.interp(p[:, 2], zs, ay)
    dx, dy = p[:, 0] - c_x, p[:, 1] - c_y; r = np.hypot(dx, dy); th = np.arctan2(dy, dx)
    R = a * b / np.sqrt((b * np.cos(th)) ** 2 + (a * np.sin(th)) ** 2)
    # outer radius per (z, theta) cell so inner and outer cloth layers scale together
    zb = np.clip((p[:, 2] / 0.01).astype(int), 0, len(zs) - 1); tb = ((th + np.pi) / (2 * np.pi) * 24).astype(int) % 24
    key = zb * 24 + tb; rmax = np.zeros(len(zs) * 24)
    np.maximum.at(rmax, key, r)
    s = np.minimum(1.0, R / np.maximum(rmax[key], 1e-6))
    blend = np.clip((crotch + 0.02 - p[:, 2]) / 0.06, 0, 1)
    s = 1 + (s - 1) * blend
    T1[ii, 0] = c_x + dx * s; T1[ii, 1] = c_y + dy * s
# seat / hips: gentle conform toward the body
for i in np.where(T0[:, 2] >= crotch - 0.02)[0]:
    loc, nrm, fi, dist = body_bvh.find_nearest(Vector(T1[i]))
    if loc is None: continue
    d = Vector(T1[i]) - loc
    if d.dot(nrm) > P['tr_ease_seat'] + 0.004:
        T1[i] = T1[i] - np.array(d.normalized()) * (dist - P['tr_ease_seat']) * 0.6 * min(1, (T0[i, 2] - crotch + 0.02) / 0.06)
DT = smooth_field(trousers, T1 - T0, iters=8, fac=0.5)
T1 = T0 + DT
for i in range(len(T1)):
    loc, nrm, fi, dist = body_bvh.find_nearest(Vector(T1[i]))
    if loc is None: continue
    d = Vector(T1[i]) - loc
    if d.dot(nrm) < 0.006: T1[i] = np.array(loc + nrm * 0.006)
set_world_co(trousers, T1)
REPORT['trouser_shift_mm'] = dict(mean=float(np.linalg.norm(T1 - T0, axis=1).mean() * 1000), max=float(np.linalg.norm(T1 - T0, axis=1).max() * 1000))

# ---------------------------------------------------------------- carry the details along with their garment
def carry(base0, base1, objs):
    kd = KDTree(len(base0))
    for i, p in enumerate(base0): kd.insert(Vector(p), i)
    kd.balance(); D = base1 - base0
    for o in objs:
        W = world_co(o); out = W.copy()
        for j, p in enumerate(W):
            nn = kd.find_n(Vector(p), 6)
            ws = np.array([1 / (d + 1e-3) ** 2 for _, _, d in nn]); ids = [i for _, i, _ in nn]
            out[j] = p + (D[ids] * ws[:, None]).sum(0) / ws.sum()
        set_world_co(o, out)
carry(C0, C2, [bpy.data.objects[n] for n, g in group.items() if g == 'coat'])
carry(T0, T1, [bpy.data.objects[n] for n, g in group.items() if g == 'trousers'])

# ---------------------------------------------------------------- morning-coat cut-away and back vent
def zcut(phi_deg):
    if phi_deg <= 10: return P['cut_top']
    if phi_deg >= P['cut_side_deg']: return -1
    t = (phi_deg - 10) / (P['cut_side_deg'] - 10)
    return P['cut_top'] - (P['cut_top'] - 0.56) * t ** 1.3

def front_phi(p):
    dx, dy = p[0] - C_hip[0], p[1] - C_hip[1]
    return abs(math.degrees(math.atan2(dx, -dy)))

def removed(p, margin=0.0):
    return p[2] < zcut(front_phi(p)) - margin and p[2] < 1.05

bm = bmesh.new(); bm.from_mesh(coat.data); Mw = coat.matrix_world
kill = [f for f in bm.faces if removed(Mw @ f.calc_center_median())]
bmesh.ops.delete(bm, geom=kill, context='FACES')
loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
# snap the new cut edge onto the smooth curve
bm.verts.ensure_lookup_table()
cut_edge_verts = [v for v in bm.verts if v.is_boundary and (Mw @ v.co).z < 1.06 and front_phi(Mw @ v.co) < P['cut_side_deg'] + 3]
for v in cut_edge_verts:
    w = Mw @ v.co; zc = zcut(front_phi(w))
    if zc > 0 and abs(w.z - zc) < 0.05: w.z = zc; v.co = Mw.inverted() @ w
# vent: bisect the back skirt on the centre plane, split, open slightly
back = [f for f in bm.faces if (Mw @ f.calc_center_median()).z < P['vent_top'] and (Mw @ f.calc_center_median()).y > C_hip[1]]
geom = list({e for f in back for e in f.edges}) + back + list({v for f in back for v in f.verts})
Minv = Mw.inverted()
res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=Minv @ Vector((C_hip[0], 0, 0)), plane_no=(Minv.to_3x3() @ Vector((1, 0, 0))).normalized())
cut_edges = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge)
             and all((Mw @ v.co).z < P['vent_top'] - 0.005 and (Mw @ v.co).y > C_hip[1] for v in e.verts)]
bmesh.ops.split_edges(bm, edges=cut_edges)
for v in bm.verts:
    w = Mw @ v.co
    if w.z < P['vent_top'] and w.y > C_hip[1] + 0.02:
        open_ = P['vent_open'] * min(1, (P['vent_top'] - w.z) / 0.08)
        if abs(w.x - C_hip[0]) < 0.0005: pass
        sgn = 1 if any((Mw @ f.calc_center_median()).x > C_hip[0] for f in v.link_faces) else -1
        if abs(w.x - C_hip[0]) < 0.015: w.x += sgn * open_; v.co = Minv @ w
bm.to_mesh(coat.data); bm.free(); coat.data.update()
REPORT['coat_after_cut'] = dict(verts=len(coat.data.vertices), faces=len(coat.data.polygons), removed_faces=len(kill), vent_edges=len(cut_edges))

# details that hung on the removed front skirt
dropped = []
for n, g in list(group.items()):
    if g != 'coat': continue
    o = bpy.data.objects[n]; W = world_co(o)
    rm = np.array([removed(p, 0.004) for p in W])
    if rm.all():
        dropped.append(n); bpy.data.objects.remove(o, do_unlink=True); del group[n]
    elif rm.any():
        bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.where(rm)[0]], context='VERTS')
        bm.to_mesh(o.data); bm.free()
REPORT['dropped_details'] = dropped

# bound edge along the new cut: a thin round cord
bm = bmesh.new(); bm.from_mesh(coat.data)
edges = [e for e in bm.edges if e.is_boundary and all((coat.matrix_world @ v.co).z < 1.0 and front_phi(coat.matrix_world @ v.co) < P['cut_side_deg'] + 3 for v in e.verts)]
cu = bpy.data.curves.new('CutBinding', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0022; cu.bevel_resolution = 2
# chain edges into polylines
adj = {}
for e in edges:
    a, b = e.verts; adj.setdefault(a.index, []).append(b.index); adj.setdefault(b.index, []).append(a.index)
seen = set(); co_ = {v.index: coat.matrix_world @ v.co for v in bm.verts}
for s in [k for k, v in adj.items() if len(v) == 1] + list(adj):
    if s in seen: continue
    chain = [s]; seen.add(s); cur = s
    while True:
        nx = [n for n in adj[cur] if n not in seen]
        if not nx: break
        cur = nx[0]; seen.add(cur); chain.append(cur)
    if len(chain) < 3: continue
    sp = cu.splines.new('POLY'); sp.points.add(len(chain) - 1)
    for k, vi in enumerate(chain): sp.points[k].co = (*co_[vi], 1)
bm.free()
cobj = bpy.data.objects.new('Cut binding', cu); bpy.context.scene.collection.objects.link(cobj)
mat = bpy.data.materials.get('Silk grosgrain')
if mat: cu.materials.append(mat)
for _o in bpy.context.selected_objects: _o.select_set(False)
bpy.context.view_layer.objects.active = cobj; cobj.select_set(True)
bpy.ops.object.convert(target='MESH'); cobj = bpy.context.active_object; cobj.name = 'Cut binding'
group['Cut binding'] = 'coat'

# ---------------------------------------------------------------- skinning from the full MetaHuman body
def transfer(src_co, src_tris, src_W, src_names, dst, adjust=None):
    bv = bvh_from(src_co, src_tris); W = world_co(dst); out = np.zeros((len(W), len(src_names)), np.float32)
    for j, p in enumerate(W):
        loc, nrm, fi, dist = bv.find_nearest(Vector(p))
        if loc is None: continue
        a, b, c = (Vector(src_co[i]) for i in src_tris[fi])
        from mathutils.geometry import barycentric_transform
        bc = barycentric_transform(loc, a, b, c, Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
        bc = np.clip(np.array(bc), 0, None); bc /= bc.sum() if bc.sum() > 0 else 1
        out[j] = (src_W[src_tris[fi]] * bc[:, None]).sum(0)
    if adjust is not None: out = adjust(W, out)
    out /= np.maximum(out.sum(1, keepdims=True), 1e-6)
    dst.vertex_groups.clear()
    used = np.where(out.max(0) > 1e-3)[0]
    for gi in used:
        g = dst.vertex_groups.new(name=src_names[gi])
        for j in np.where(out[:, gi] > 1e-3)[0]: g.add([int(j)], float(out[j, gi]), 'REPLACE')
    for m in dst.modifiers:
        if m.type == 'ARMATURE': m.object = arm
    if not any(m.type == 'ARMATURE' for m in dst.modifiers):
        m = dst.modifiers.new('Armature', 'ARMATURE'); m.object = arm
    return out

def skirt_adjust(W, w):
    pel = bvg.index('pelvis'); th = [bvg.index(n) for n in ('thigh_l', 'thigh_r') if n in bvg]
    th += [i for i, n in enumerate(bvg) if n.startswith(('thigh_', 'calf_'))]
    th = sorted(set(th))
    f = np.clip((W[:, 2] - 0.62) / 0.33, 0.30, 1.0)       # the lower the tail, the less it follows the thigh
    moved = w[:, th] * (1 - f[:, None]); w[:, th] -= moved; w[:, pel] += moved.sum(1)
    return w

bodyW = (B, BT, BW, bvg)
CW = transfer(B, BT, BW, bvg, coat, skirt_adjust)
TW = transfer(B, BT, BW, bvg, trousers)
for o in mains_other: transfer(B, BT, BW, bvg, o)
C3 = world_co(coat); CT = tris_of(coat); T3 = world_co(trousers); TT = tris_of(trousers)
for n, g in group.items():
    o = bpy.data.objects.get(n)
    if not o or len(o.data.vertices) == 0: continue
    if g == 'coat': transfer(C3, CT, CW, bvg, o)
    elif g == 'trousers': transfer(T3, TT, TW, bvg, o)
    else: transfer(B, BT, BW, bvg, o)

# body for previews: full mesh on the same rig, hidden where clothed is fine
m = body.modifiers.new('Armature', 'ARMATURE'); m.object = arm
body.hide_render = True   # Codex's masked skin (hands, feet) is the visible body
mat = skin.data.materials[0] if skin.data.materials else None
if mat: body.data.materials.clear(); body.data.materials.append(mat)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'tailor_v12.blend'))
json.dump(REPORT, open(os.path.join(OUT, 'refit_report.json'), 'w'), indent=1)
json.dump(group, open(os.path.join(OUT, 'groups_v12.json'), 'w'), indent=0)
print('REPORT', json.dumps(REPORT))
print('DBGEND', [(o.name,[m.type for m in o.modifiers]) for o in bpy.data.objects if o.name.startswith('Arthur')])
