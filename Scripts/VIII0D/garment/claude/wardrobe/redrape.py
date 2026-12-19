# Re-drape a ready-made garment (FBX/GLB made on another mannequin) onto a MetaHuman body:
#   1. bring it into the UE frame (cm, +Y front, +X character's left)
#   2. map heights (floor, crotch, seat, waist, nape) and girths of the source mannequin onto the body
#   3. turn the sleeves from the mannequin's arm angle to the MetaHuman A-pose and match arm length
#   4. let the cloth settle on the body with the position-based solver (rest lengths = mapped garment)
#   5. save every garment mesh as a wardrobe piece (v, f, per-corner uv, material ids)
import bpy, numpy as np, math
from mathutils import Vector
import wlib, common
from wlib import Collider, hull2d, unit


def load_source(path, mannequin, pieces):
    """pieces: {piece name: (source object name, {source material name: our material id} or a single id)}"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path) if path.lower().endswith('.fbx') else bpy.ops.import_scene.gltf(filepath=path)
    dg = bpy.context.evaluated_depsgraph_get()
    def grab(o):
        ev = o.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles()
        V = np.array([(o.matrix_world @ v.co) for v in me.vertices]) * 100.0
        V = V * np.array([-1.0, -1.0, 1.0])           # source faces -Y: turn 180 degrees about Z (keeps winding)
        T = np.array([t.vertices[:] for t in me.loop_triangles]); uvl = me.uv_layers.active
        UV = np.array([[list(uvl.data[l].uv) for l in t.loops] for t in me.loop_triangles]) if uvl else np.zeros((len(T), 3, 2))
        mn = [o.material_slots[t.material_index].name if o.material_slots else '' for t in me.loop_triangles]
        ev.to_mesh_clear(); return V, T, UV, mn
    man = grab(bpy.data.objects[mannequin])
    src = {}
    for pn, (oname, mats) in pieces.items():
        V, T, UV, mn = grab(bpy.data.objects[oname])
        M = np.array([mats if isinstance(mats, int) else mats.get(m, list(mats.values())[0]) for m in mn])
        V, T, UV, M = weld_close(V, T, UV, M)
        src[pn] = [V, T, UV, M]
    return man, src


def weld_close(V, T, UV, M, eps=0.02):
    """FBX splits vertices at UV seams: merge coincident ones so the cloth holds together (UVs stay per corner)"""
    key = np.round(V / eps).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel(); T2 = inv[T]
    ok = (T2[:, 0] != T2[:, 1]) & (T2[:, 1] != T2[:, 2]) & (T2[:, 0] != T2[:, 2])
    return V[first], T2[ok], UV[ok], M[ok]


class Mannequin:
    """landmarks of the source mannequin (UE frame, cm)"""
    def __init__(self, V):
        self.V = V; z0 = V[:, 2].min(); self.floor = z0; H = V[:, 2].max() - z0; self.H = H
        zs = np.arange(z0 + 0.3 * H, z0 + 0.95 * H, 0.5)
        # arms stick out: the torso at each level is the connected run of points around x = 0
        self.ring = {}
        def torso_pts(z, slab=0.6):
            P = V[np.abs(V[:, 2] - z) < slab][:, :2]
            if len(P) < 10: return None
            xs = np.sort(P[:, 0]); gaps = np.where(np.diff(xs) > 2.5)[0]
            lo, hi = xs[0], xs[-1]
            for g in gaps:
                if xs[g] < 0 < xs[g + 1]: return None              # gap at the centre: legs
                if xs[g + 1] <= 0: lo = xs[g + 1]
                elif xs[g] >= 0: hi = min(hi, xs[g]); break
            P = P[(P[:, 0] >= lo) & (P[:, 0] <= hi)]
            return P if len(P) >= 10 else None
        self.torso_pts = torso_pts
        g = {}
        for z in zs:
            P = torso_pts(z)
            if P is not None and len(P) > 10:
                h = hull2d(P); g[round(z, 1)] = (np.sum(np.linalg.norm(np.roll(h, -1, 0) - h, axis=1)), P.mean(0), P[:, 0].max() - P[:, 0].min())
        self.g = g; Z = np.array(sorted(g)); G = np.array([g[z][0] for z in Z]); Wd = np.array([g[z][2] for z in Z])
        self.Z, self.G = Z, G
        crotch = Z.min()                                            # lowest level that is still one piece
        if crotch < z0 + 0.42 * H: crotch = z0 + 0.47 * H           # legs touching: no visible fork, use the usual proportion
        self.crotch = crotch
        # shoulders: width jumps where the arms join
        jump = np.where((Z > z0 + 0.7 * H) & (np.r_[0, np.diff(Wd)] > 6))[0]
        self.armpit = Z[jump[0]] - 1 if len(jump) else z0 + 0.74 * H
        hips = (Z > crotch) & (Z < crotch + 0.12 * H); self.seat = Z[hips][np.argmax(G[hips])]
        wz = (Z > self.seat + 0.05 * H) & (Z < self.armpit - 0.08 * H); self.waist = Z[wz][np.argmin(G[wz])]
        nz = (Z > self.armpit) & (Z < z0 + 0.93 * H); self.neck = Z[nz][np.argmin(G[nz])] if nz.any() else self.armpit + 0.08 * H
        print('MANNEQUIN H %.1f crotch %.1f seat %.1f waist %.1f armpit %.1f neck %.1f' % (H, crotch - z0, self.seat - z0, self.waist - z0, self.armpit - z0, self.neck - z0))

    def girth(self, z):
        k = min(self.g, key=lambda q: abs(q - z)); return self.g[k][0], self.g[k][1]


def body_center(body, z):
    r = body.ring_z(z, ('torso',)); return r.P.mean(0) if hasattr(r, 'P') else np.array([0.0, 0.0])


def fit(body, man, src, log, arm_pieces=('blouse',), sleeve_x=None):
    M = body.M; A = man
    zs = [A.floor, A.seat, A.waist, A.neck]
    zt = [0.0, M['seat_z'], M['waist_z'], body.b('neck_01')[2]]
    zmap = lambda z: np.interp(z, zs, zt, left=None, right=None) + np.where(z > zs[-1], (z - zs[-1]) * (zt[-1] - zt[-2]) / (zs[-1] - zs[-2]), 0) + np.where(z < zs[0], z - zs[0], 0)
    # girth ratio at the landmark levels (torso only), constant below the seat
    lv_s = [A.seat, A.waist, (A.waist + A.armpit) / 2, A.armpit - 2, A.neck]
    lv_t = [M['seat_z'], M['waist_z'], (M['waist_z'] + body.b('upperarm_l')[2] - 4) / 2, body.b('upperarm_l')[2] - 6, body.b('neck_01')[2]]
    ks, cs, ct = [], [], []
    for a, b in zip(lv_s, lv_t):
        gs, c = A.girth(a)
        parts = ('torso', 'leg_l', 'leg_r') if a == A.seat else ('torso',)
        gt = body.girth(b, parts); ks.append(float(np.clip(gt / gs, 0.85, 1.25))); cs.append(c)
        ct.append(np.array(body.ring_z(b, parts).c))
    log('girth ratios', [round(k, 3) for k in ks])
    ks = np.array(ks); cs = np.array(cs); ct = np.array(ct)
    def mapped(V):
        z = V[:, 2]; k = np.interp(z, lv_s, ks); cx = np.interp(z, lv_s, cs[:, 0]); cy = np.interp(z, lv_s, cs[:, 1])
        tx = np.interp(z, lv_s, ct[:, 0]); ty = np.interp(z, lv_s, ct[:, 1])
        out = V.copy(); out[:, 0] = tx + (V[:, 0] - cx) * k; out[:, 1] = ty + (V[:, 1] - cy) * k; out[:, 2] = zmap(z)
        return out, k
    res = {}
    for pn, (V, T, UV, Mt) in src.items():
        P, k = mapped(V); rest = P.copy()
        if pn in arm_pieces: P = turn_sleeves(body, A, V, P, mapped, log)
        res[pn] = P; res[pn + '_rest'] = rest
    return res


def turn_sleeves(body, A, V0, P, mapped, log):
    """rotate each sleeve about the shoulder from the mannequin's arm direction onto the body's upper arm -> hand line"""
    for side in (1, -1):
        S = body.b('upperarm_' + ('l' if side > 0 else 'r')); Hd = body.b('hand_' + ('l' if side > 0 else 'r'))
        dt = unit(Hd - S); Lt = np.linalg.norm(Hd - S)
        # source arm: blouse points beyond the torso width at the armpit, on this side
        _, c = A.girth(A.armpit - 2); half = A.g[min(A.g, key=lambda q: abs(q - (A.armpit - 2)))][2] / 2
        arm = (V0[:, 0] * side > half + 3) & (V0[:, 2] > A.waist)
        if arm.sum() < 20: log('no sleeve', side); continue
        Q = V0[arm]; far = Q[np.argmax(Q[:, 0] * side)]
        piv0 = np.array([side * (half - 3.0), c[1], A.armpit + 7.0])
        ds = unit(far - piv0); Ls = np.linalg.norm(far - piv0)
        piv = mapped(piv0[None])[0][0]
        ax = np.cross(ds, dt); ang = math.asin(min(1.0, np.linalg.norm(ax))); ax = unit(ax)
        scale = (Lt - 1.0) / Ls                          # cuff at the wrist
        log('sleeve', side, 'src angle %.1f' % math.degrees(math.atan2(-ds[2], abs(ds[0]))), 'dst %.1f' % math.degrees(math.atan2(-dt[2], abs(dt[0]))), 'scale %.2f' % scale)
        t = (V0 - piv0) @ ds                             # distance along the source arm
        w = np.clip((t + 2.0) / 10.0, 0, 1); w = w * w * (3 - 2 * w)
        w[(V0[:, 0] * side) < half - 4] = 0
        for i in np.where(w > 0)[0]:
            r = P[i] - piv
            a = ang * w[i]; c_, s_ = math.cos(a), math.sin(a)
            rr = r * c_ + np.cross(ax, r) * s_ + ax * (ax @ r) * (1 - c_)
            along = rr @ dt; rr = rr + dt * along * (scale - 1) * w[i] * (along > 0)
            P[i] = piv + rr
        # centre the sleeve on the body's arm line: per 2 cm band along the arm, remove the mean sideways offset
        sel = np.where(w > 0)[0]; R = P[sel] - S; t2 = R @ dt; perp = R - np.outer(t2, dt)
        bins = np.floor(t2 / 2.0).astype(int)
        for bb in np.unique(bins):
            m = bins == bb
            if m.sum() < 5 or bb * 2.0 < -2: continue
            o = perp[m].mean(0); P[sel[m]] -= o[None] * w[sel[m]][:, None]
    return P


def settle(body, P, T, inner, log, iters=120, gravity=0.004, bend=0.08, thick=0.45, rest=None, pins=None):
    """position-based relaxation: keep the garment's own edge lengths, push it out of the body (and inner layers)"""
    G = type('G', (), {})(); G.name = 'redrape'; G.P = P.tolist(); G.V2 = ((rest if rest is not None else P) / wlib.IN).tolist()
    G.F = T.tolist() + [[a, b, b] for a, b in ties(P if rest is None else rest, T)]
    G.part = ['x'] * len(P); G.sew = []; G.stiff = {}
    meshes = [(body.V, body.T.tolist())] + list(inner)
    coll = Collider(meshes, thick)
    wlib.sim(G, coll, iters=iters, inner=12, gravity=gravity, bend=bend, seam_ramp=1, damp=0.5, log=log, pins=pins)
    return np.array(G.P)


def ties(P, T, r=1.2):
    """separate panels lying on each other (button plackets, waistbands): tie each vertex to the nearest one of another
    panel within r, as a stretch constraint at the starting distance (degenerate triangle a-b-b)"""
    from mathutils.kdtree import KDTree
    comp = components(T, len(P)); kd = KDTree(len(P))
    for i, p in enumerate(P): kd.insert(Vector(p), i)
    kd.balance(); out = []
    for i, p in enumerate(P):
        best = None
        for (co, j, d) in kd.find_range(Vector(p), r):
            if comp[j] != comp[i] and (best is None or d < best[1]): best = (j, d)
        if best and i < best[0]: out.append((i, best[0]))
    return out


def components(T, n):
    parent = np.arange(n)
    def find(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for a, b, c in T:
        for x, y in ((a, b), (b, c)):
            rx, ry = find(x), find(y)
            if rx != ry: parent[ry] = rx
    return np.array([find(i) for i in range(n)])


def save(outfit, body, name, P, T, UV, Mt):
    wlib.save_piece('%s_%s_%s' % (outfit, body.name, name), P, T, UV.reshape(len(T), 3, 2), Mt)
