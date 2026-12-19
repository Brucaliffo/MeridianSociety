"""Stage 2: re-tailor the outfit in Arthur's natural standing pose and make that pose the bind pose.

Sleeves and shoulders were cut for the MetaHuman A-pose; rotating the arms down 40 degrees with
linear skinning makes them balloon into a square box. Here the whole outfit is posed, the coat
sleeves/shoulders are re-fitted around the posed arms, and the posed shape becomes the rest shape
(armature rest = natural pose). Input tailor_v12.blend, output tailor_v12b.blend.
"""
import bpy, os, sys, json, math
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
sys.path.insert(0, os.path.dirname(__file__))
import tlib
from refit_lib import world_co, set_world_co, tris_of, bvh_from, smooth_field

OUT = tlib.OUT
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, 'tailor_v12.blend'))
group = json.load(open(os.path.join(OUT, 'groups_v12.json')))
tlib.natural_standing()
a = tlib.arm()
rigged = [o for o in bpy.data.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' and m.object == a for m in o.modifiers)]
muted = []
for o in rigged:
    for m in o.modifiers:
        if m.type != 'ARMATURE' and m.show_viewport: m.show_viewport = False; muted.append(m)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()

def posed(o):
    e = o.evaluated_get(dg); me = e.to_mesh()
    co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); e.to_mesh_clear()
    co = co.reshape(-1, 3); M = np.array(o.matrix_world)
    return co @ M[:3, :3].T + M[:3, 3]

PO = {o.name: posed(o) for o in rigged}
REPORT = {'rigged': len(rigged)}

# posed under-surface (body + MetaHuman base outfit) with arm masks
body = bpy.data.objects['Arthur body (full)']; under = bpy.data.objects['Arthur under outfit']
Bp = np.vstack([PO[body.name], PO[under.name]])
BT = np.vstack([tris_of(body), tris_of(under) + len(body.data.vertices)])
def armness(o):
    ids = [g.index for g in o.vertex_groups if g.name.startswith(('upperarm', 'lowerarm', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky'))]
    w = np.zeros(len(o.data.vertices))
    for v in o.data.vertices:
        for g in v.groups:
            if g.group in ids: w[v.index] += g.weight
    return w
AV = np.r_[armness(body), armness(under)]
# drop the loose T-shirt sleeves: they are not the arm and would keep the coat sleeves wide
nbv = len(body.data.vertices)
keep = ~((BT >= nbv).all(1) & (AV[BT].mean(1) > 0.4))
REPORT['tshirt_sleeve_tris_dropped'] = int((~keep).sum())
BT = BT[keep]
bvh = bvh_from(Bp, BT)

coat = bpy.data.objects['V6 | Redingote']
C0 = PO[coat.name]; D = np.zeros_like(C0)
def ease(z, arm_):
    if arm_ > 0.5: return 0.022
    return float(np.interp(z, [1.30, 1.40, 1.46], [0.026, 0.020, 0.016]))
for i, p in enumerate(C0):
    loc, nrm, fi, dist = bvh.find_nearest(Vector(p))
    if loc is None: continue
    armn = AV[BT[fi]].mean(); d = Vector(p) - loc; inside = d.dot(nrm) < 0
    sd = -dist if inside else dist
    upper = p[2] > 1.12 or armn > 0.5          # sleeves + shoulders + upper chest only
    e = ease(p[2], armn)
    if upper and sd > e:
        D[i] = -np.array(d.normalized()) * (sd - e)
    mn = 0.010
    if sd < mn:
        D[i] = np.array(nrm) * (mn - sd)
# sleeves: the MetaHuman base T-shirt hides the real upper arm, so fit the sleeve around the bone axis
# with tailoring radii (circumference ~40 cm at the bicep, 36 at the elbow, 33 at the cuff)
M = a.matrix_world
def hp(n): return np.array(M @ a.pose.bones[n].head)
sl_ids = [g.index for g in coat.vertex_groups if g.name.startswith(('upperarm', 'lowerarm', 'hand'))]
slw = np.zeros(len(C0))
for v in coat.data.vertices:
    for g in v.groups:
        if g.group in sl_ids: slw[v.index] += g.weight
nsl = 0
for s in ('l', 'r'):
    sh, el, wr = hp('upperarm_' + s), hp('lowerarm_' + s), hp('hand_' + s)
    segs = [(sh, el, 0.0), (el, wr, 1.0)]
    for i in np.where(slw > 0.35)[0]:
        p = C0[i]
        if np.sign(p[0] - a.matrix_world.translation.x) != (1 if s == 'l' else -1): continue
        best = None
        for A, Bq, base in segs:
            ab = Bq - A; t = np.clip(np.dot(p - A, ab) / np.dot(ab, ab), 0, 1); q = A + t * ab
            dd = np.linalg.norm(p - q)
            if best is None or dd < best[0]: best = (dd, q, base + t)
        dd, q, u = best
        if dd > 0.16: continue
        R = float(np.interp(u, [0.0, 0.12, 0.5, 1.0, 2.0], [0.078, 0.068, 0.064, 0.058, 0.052]))
        if dd > R:
            target = q + (p - q) / dd * R
            wgt = min(1.0, (slw[i] - 0.35) / 0.3)
            D[i] = D[i] * (1 - wgt) + (target - p) * wgt; nsl += 1
REPORT['sleeve_verts_fitted'] = nsl
D = smooth_field(coat, D, iters=20, fac=0.6)
C1 = C0 + D
# second pass: nothing inside the body after smoothing
for i, p in enumerate(C1):
    loc, nrm, fi, dist = bvh.find_nearest(Vector(p), 0.03)
    if loc is None: continue
    d = Vector(p) - loc
    if d.dot(nrm) < 0.008: C1[i] = np.array(loc + nrm * 0.008)
REPORT['coat_refit_mm'] = dict(mean=float(np.linalg.norm(C1 - C0, axis=1).mean() * 1000), max=float(np.linalg.norm(C1 - C0, axis=1).max() * 1000))

# carry the coat details
kd = KDTree(len(C0))
for i, p in enumerate(C0): kd.insert(Vector(p), i)
kd.balance(); DD = C1 - C0
NEW = {coat.name: C1}
for n, g in group.items():
    if g != 'coat' or n not in PO: continue
    W = PO[n]; out = W.copy()
    for j, p in enumerate(W):
        nn = kd.find_n(Vector(p), 6); ws = np.array([1 / (d + 1e-3) ** 2 for _, _, d in nn]); ids = [k for _, k, _ in nn]
        out[j] = p + (DD[ids] * ws[:, None]).sum(0) / ws.sum()
    NEW[n] = out

# trousers / waistcoat / shirt: only push out of the posed body (hands, thighs)
for o in rigged:
    if o.name in NEW or o in (body, under) or o.name == 'Arthur skin': continue
    if group.get(o.name, 'main') == 'coat': continue
    P = PO[o.name].copy(); moved = 0
    if o.name in ('Trousers',) or o.name.startswith(('Waistcoat', 'Shirt')):
        for i, p in enumerate(P):
            loc, nrm, fi, dist = bvh.find_nearest(Vector(p), 0.02)
            if loc is None: continue
            d = Vector(p) - loc
            if d.dot(nrm) < 0.004: P[i] = np.array(loc + nrm * 0.004); moved += 1
    NEW[o.name] = P
REPORT['pushed'] = {k: int(np.any(np.abs(NEW[k] - PO[k]) > 1e-6)) for k in ('Trousers',) if k in NEW}

# bake: every rigged mesh takes its posed shape, then the pose becomes the rest pose
for o in rigged:
    set_world_co(o, NEW.get(o.name, PO[o.name]))
for m in muted: m.show_viewport = True
bpy.context.view_layer.objects.active = a
for o in bpy.context.selected_objects: o.select_set(False)
a.select_set(True); bpy.ops.object.mode_set(mode='POSE'); bpy.ops.pose.select_all(action='SELECT')
bpy.ops.pose.armature_apply(selected=False)
bpy.ops.object.mode_set(mode='OBJECT')
tlib.reset_pose()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'tailor_v12b.blend'))
print('REPORT', json.dumps(REPORT))
