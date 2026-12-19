# Fits the Fab "Sherlock Holmes" outfit (CC-BY, a9908244) to Arthur, without hat and cloak.
# 1) thin-plate warp from landmarks of the Sherlock suit to the same landmarks of my refit suit on Arthur (natural pose)
# 2) push every layer out of the body, in layer order  3) skin weights from the MetaHuman body.
import bpy, os, sys, json, numpy as np
sys.path.insert(0, os.path.abspath('Scripts/VIII0D/garment/claude')); import tlib
from refit_lib import world_co, set_world_co, tris_of, bvh_from, smooth_field
from mathutils import Vector
OUTD = os.path.abspath('Saved/ClaudeSherlock'); R = {}
bpy.ops.wm.open_mainfile(filepath=os.path.join(tlib.OUT, 'tailor_v12b.blend'))
rig = tlib.arm(); tlib.mute_rig_constraints(); tlib.reset_pose()
body = bpy.data.objects['Arthur body (full)']; under = bpy.data.objects['Arthur under outfit']
Y = {n: world_co(bpy.data.objects[n]) for n in ('V6 | Redingote', 'Trousers', 'Shirt', 'Waistcoat')}
for o in list(bpy.data.objects):
    if o.type in ('MESH', 'CURVE') and o not in (body, under): bpy.data.objects.remove(o)
for o in bpy.context.selected_objects: o.select_set(False)
bpy.ops.import_scene.gltf(filepath=os.path.join(OUTD, 'src/source/Sherlock Holmes.glb'))
parts = {}
for o in list(bpy.context.selected_objects):
    if o.type != 'MESH': continue
    if o.name.split('.')[0] in ('Hat', 'Cloak'): bpy.data.objects.remove(o); continue
    W = world_co(o); o.parent = None; o.matrix_world = rig.matrix_world.copy() if False else o.matrix_world
    o.matrix_world = __import__('mathutils').Matrix.Identity(4); set_world_co(o, W); o.name = 'SH ' + o.name.split('.')[0]; parts[o.name] = o
X = {n: world_co(o) for n, o in parts.items()}

bone = {b.name: np.array(rig.matrix_world @ b.head_local) for b in rig.data.bones}
B0 = np.vstack([world_co(body), world_co(under)])
def cen(Pts, z, sel, band=0.01):
    q = Pts[(np.abs(Pts[:, 2] - z) < band) & sel(Pts)]; return q.mean(0)
ST, SJ, SS, SW = X['SH Trousers'], X['SH Jacket'], X['SH Shirt'], X['SH Waistcoat']
LP = []
def ring(ps, pa, r, axes=(0, 1)):
    LP.append((ps, pa))
    for k in axes:
        for sgn in (1, -1):
            d = np.zeros(3); d[k] = sgn * r; LP.append((ps + d, pa + d))
for sd in (1, -1):
    side = lambda P, sd=sd: P[:, 0] * sd > 0.01
    L = 'l' if sd > 0 else 'r'
    # legs: ankle, shin, knee, thigh, hip; Sherlock heights from its hem and crotch
    for zs, za in ((0.14, None), (0.32, None), (0.50, None), (0.66, None)):
        c = cen(ST, zs, side); t = (zs - 0.14) / (0.84 - 0.14)
        a0, a1 = bone['foot_' + L] + [0, 0, 0.01], bone['thigh_' + L] - [0, 0, 0.07]
        k = bone['calf_' + L]
        pa = a0 + (k - a0) * (t / 0.5) if t <= 0.5 else k + (a1 - k) * ((t - 0.5) / 0.5)
        ring(c, pa, 0.07)
    ring(cen(ST, 0.86, side), bone['thigh_' + L] + [0, 0, -0.03], 0.07)
    # arm: cuff (wrist), forearm, elbow, upper arm; sleeve points are the jacket beyond |x| 0.215
    sl = lambda P, sd=sd: (P[:, 0] * sd > 0.215) & (np.abs(P[:, 1]) < 0.12)
    for zs, (b0, b1, t) in ((0.95, ('hand_', 'hand_', 0)), (1.08, ('lowerarm_', 'hand_', 0.5)), (1.22, ('lowerarm_', 'lowerarm_', 0)), (1.36, ('upperarm_', 'lowerarm_', 0.5))):
        c = cen(SJ, zs, sl, 0.012); pa = bone[b0 + L] + (bone[b1 + L] - bone[b0 + L]) * t
        ring(c, pa, 0.045)
    # shoulder tip
    q = SJ[(SJ[:, 2] > 1.47) & (SJ[:, 2] < 1.53) & (SJ[:, 0] * sd > 0)]; ps = q[np.argmax(np.abs(q[:, 0]))]
    LP.append((ps, bone['upperarm_' + L] + [sd * 0.075, -0.01, 0.045]))
# torso centre line and front/back from the base T-shirt (+ ease)
mid = lambda P: np.abs(P[:, 0]) < 0.03
def fb(Pts, z):
    q = Pts[(np.abs(Pts[:, 2] - z) < 0.01) & mid(Pts)]; return q[:, 1].min(), q[:, 1].max()
SALL = np.vstack([SS, SW, SJ, ST])
for zs, za, front_e, back_e in ((0.95, 1.00, .020, .022), (1.15, 1.14, .022, .024), (1.35, 1.32, .022, .026)):
    yf, yb = fb(np.vstack([SS, SW, ST]), zs); yjb = fb(SJ, zs)[1]
    af, ab = fb(B0, za)
    LP.append((np.array([0, yf, zs]), np.array([0, af - front_e, za])))
    LP.append((np.array([0, max(yb, yjb), zs]), np.array([0, ab + back_e, za])))
    LP.append((np.array([0, (yf + yb) / 2, zs]), np.array([0, (af + ab) / 2, za])))
# neck: collar base and top
for zs, za, r in ((1.60, 1.50, 0.06), (1.70, 1.565, 0.06)):
    q = SS[(np.abs(SS[:, 2] - zs) < 0.01) & (np.abs(SS[:, 0]) < 0.1)]
    ring(q.mean(0), bone['neck_01'] + [0, -0.005, za - bone['neck_01'][2]], r)
R['landmarks'] = len(LP)
P = np.array([p for p, q in LP]); Q = np.array([q for p, q in LP])
# thin plate spline in 3D, phi(r) = r, small regularisation
n = len(P); K = np.linalg.norm(P[:, None] - P[None], axis=2) + 1e-4 * np.eye(n)
A = np.zeros((n + 4, n + 4)); A[:n, :n] = K; A[:n, n:] = np.c_[np.ones(n), P]; A[n:, :n] = A[:n, n:].T
coef = np.linalg.solve(A, np.r_[Q, np.zeros((4, 3))])
def warp(V):
    out = np.empty_like(V)
    for s in range(0, len(V), 20000):
        v = V[s:s + 20000]; Kv = np.linalg.norm(v[:, None] - P[None], axis=2)
        out[s:s + 20000] = Kv @ coef[:n] + np.c_[np.ones(len(v)), v] @ coef[n:]
    return out
R['fit_err_mm'] = float(np.abs(warp(P) - Q).max() * 1000)
for nm, o in parts.items(): set_world_co(o, warp(X[nm]))
# push out of the body, inner layers first; each outer layer clears the one below
BT = np.vstack([tris_of(body), tris_of(under) + len(body.data.vertices)])
surf = [np.vstack([world_co(body), world_co(under)])]; tri = [BT]
order = [('SH Trousers', .005), ('SH Shirt', .003), ('SH Waistcoat', .004), ('SH Scarf', .003), ('SH Jacket', .005)]
def push(o, co, T, gap):
    bv = bvh_from(co, T); W = world_co(o); D = np.zeros_like(W)
    for j, p in enumerate(W):
        loc, nrm, fi, dist = bv.find_nearest(Vector(p), 0.06)
        if loc is None: continue
        s = (Vector(p) - loc).dot(nrm)
        if s < gap: D[j] = np.array(nrm) * (gap - s)
    m = np.linalg.norm(D, axis=1) > 0
    D = smooth_field(o, D, iters=6, fac=0.5); D2 = np.zeros_like(D)
    # keep at least the push of the pushed vertices after smoothing
    D = np.where(m[:, None] & (np.linalg.norm(D, axis=1) < np.linalg.norm(D2 + D, axis=1))[:, None], D, D)
    set_world_co(o, W + D); return int(m.sum()), float(np.linalg.norm(D, axis=1).max() * 1000)
# tighten: nothing may stand further from the body than its ease (Sherlock's suit is cut for a bigger man)
EASE = {'SH Trousers': .035, 'SH Shirt': .018, 'SH Waistcoat': .022, 'SH Scarf': .03, 'SH Jacket': .040}
bvB = bvh_from(B0, BT)
for name, e in EASE.items():
    o = parts[name]; W = world_co(o); D = np.zeros_like(W); hit = 0
    for j, p in enumerate(W):
        loc, nrm, fi, dist = bvB.find_nearest(Vector(p), 0.14)
        if loc is None: continue
        d = np.array(p) - np.array(loc); s_ = d.dot(np.array(nrm))
        lim = e * (1.6 if name == 'SH Jacket' and p[2] < 1.0 else 1.0)
        if s_ > lim: D[j] = -d / max(dist, 1e-6) * (dist - lim); hit += 1
    D = smooth_field(o, D, iters=15, fac=0.6); set_world_co(o, W + D); R['tight_' + name] = [hit, float(np.linalg.norm(D, axis=1).max() * 1000)]
for name, gap in order:
    o = parts[name]; r = push(o, B0, BT, gap + (0.006 if name in ('SH Waistcoat', 'SH Jacket') else 0))
    R['push_' + name] = r
# second pass: jacket clears waistcoat + shirt + scarf, waistcoat clears shirt
def stack(names):
    co = []; T = []; off = 0
    for nm in names:
        o = parts[nm]; c = world_co(o); co.append(c); T.append(tris_of(o) + off); off += len(c)
    return np.vstack(co), np.vstack(T)
R['push2_waistcoat'] = push(parts['SH Waistcoat'], *stack(['SH Shirt']), .003)
R['push2_jacket'] = push(parts['SH Jacket'], *stack(['SH Shirt', 'SH Waistcoat', 'SH Scarf']), .004)
def hard(o, co, T, gap):
    bv = bvh_from(co, T); W = world_co(o); n = 0
    for j, p in enumerate(W):
        loc, nrm, fi, dist = bv.find_nearest(Vector(p), 0.05)
        if loc is None: continue
        s_ = (Vector(p) - loc).dot(nrm)
        if s_ < gap: W[j] = np.array(p) + np.array(nrm) * (gap - s_); n += 1
    set_world_co(o, W); return n
for name, gap in order: R['hard_' + name] = hard(parts[name], B0, BT, gap * 0.6)
R['hard2_waistcoat'] = hard(parts['SH Waistcoat'], *stack(['SH Shirt']), .002)
R['hard2_jacket'] = hard(parts['SH Jacket'], *stack(['SH Shirt', 'SH Waistcoat', 'SH Scarf']), .003)
# buttons ride on their garment: move with the nearest garment vertex's displacement
def carry(btn, base, base0):
    from mathutils.kdtree import KDTree
    kd = KDTree(len(base0)); [kd.insert(v, i) for i, v in enumerate(base0)]; kd.balance()
    D = world_co(base) - base0; W = world_co(btn)
    W0 = X[btn.name]
    new = np.array([W[i] + sum((D[j] for _, j, _ in kd.find_n(W0[i] if False else warp(W0[i:i+1])[0], 4)), np.zeros(3)) / 4 * 0 for i in range(len(W))])
    return new
# (buttons were warped with the same field; only add the push of their garment)
for btn, gar in (('SH Jacket buttons', 'SH Jacket'), ('SH Waistcoat buttons', 'SH Waistcoat'), ('SH Shirt buttons', 'SH Shirt')):
    g = parts[gar]; G1 = world_co(g); G0 = warp(X[gar]); D = G1 - G0
    from mathutils.kdtree import KDTree
    kd = KDTree(len(G0)); [kd.insert(v, i) for i, v in enumerate(G0)]; kd.balance()
    Wb = world_co(parts[btn]); add = np.array([np.mean([D[j] for _, j, _ in kd.find_n(Vector(p), 6)], 0) for p in Wb])
    set_world_co(parts[btn], Wb + add)
# weights from body + base outfit
def weights_of(o):
    names = [g.name for g in o.vertex_groups]; Wt = np.zeros((len(o.data.vertices), len(names)), np.float32)
    for v in o.data.vertices:
        for g in v.groups: Wt[v.index, g.group] = g.weight
    return names, Wt
nb, wb = weights_of(body); nu, wu = weights_of(under)
names = sorted(set(nb) | set(nu) & set(b.name for b in rig.data.bones))
names = [x for x in names if x in rig.data.bones]
def remap(nm, Wt):
    out = np.zeros((len(Wt), len(names)), np.float32)
    for i, x in enumerate(nm):
        if x in names: out[:, names.index(x)] = Wt[:, i]
    return out
BW = np.vstack([remap(nb, wb), remap(nu, wu)])
from mathutils.geometry import barycentric_transform
bv = bvh_from(B0, BT)
for o in parts.values():
    W = world_co(o); out = np.zeros((len(W), len(names)), np.float32)
    for j, p in enumerate(W):
        loc, nrm, fi, dist = bv.find_nearest(Vector(p))
        a, b, c = (Vector(B0[i]) for i in BT[fi])
        bc = np.clip(np.array(barycentric_transform(loc, a, b, c, Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))), 0, None)
        bc /= bc.sum() if bc.sum() > 0 else 1
        out[j] = (BW[BT[fi]] * bc[:, None]).sum(0)
    out = smooth_field(o, out, iters=4, fac=0.5)
    out /= np.maximum(out.sum(1, keepdims=True), 1e-6)
    o.vertex_groups.clear()
    for gi in np.where(out.max(0) > 1e-3)[0]:
        g = o.vertex_groups.new(name=names[gi])
        for j in np.where(out[:, gi] > 1e-3)[0]: g.add([int(j)], float(out[j, gi]), 'REPLACE')
    m = o.modifiers.new('Armature', 'ARMATURE'); m.object = rig
R['verts'] = {k: len(o.data.vertices) for k, o in parts.items()}
json.dump(R, open(os.path.join(OUTD, 'fit_report.json'), 'w'), indent=1); print('SHFIT', json.dumps(R))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUTD, 'sherlock_fit.blend'))
