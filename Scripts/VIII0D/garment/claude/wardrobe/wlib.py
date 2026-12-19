# Wardrobe toolkit (Claude): period pattern drafts graded to a MetaHuman body, wrapped around it and sewn with a
# position-based cloth solver. Everything is in the Unreal component frame, centimetres: +X = character's left,
# +Y = front, +Z = up, A-pose (MetaHuman bind pose). Runs inside Blender's Python (numpy + mathutils).
import json, math, os, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
ROOT = os.path.abspath('.')
OUT = os.path.join(ROOT, 'Saved', 'ClaudeWardrobe'); os.makedirs(OUT, exist_ok=True)
IN = 2.54

CHAINS = {
    'torso': ['pelvis', 'spine_01', 'spine_02', 'spine_03', 'spine_04', 'spine_05', 'neck_01', 'neck_02', 'head'],
    'clav_l': ['spine_05', 'clavicle_l', 'upperarm_l'], 'clav_r': ['spine_05', 'clavicle_r', 'upperarm_r'],
    'arm_l': ['upperarm_l', 'lowerarm_l', 'hand_l', 'middle_01_l'], 'arm_r': ['upperarm_r', 'lowerarm_r', 'hand_r', 'middle_01_r'],
    'leg_l': ['thigh_l', 'calf_l', 'foot_l', 'ball_l'], 'leg_r': ['thigh_r', 'calf_r', 'foot_r', 'ball_r'],
}


def seg_dist(P, a, b):
    ab = b - a; t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-9), 0, 1)
    return np.linalg.norm(P - (a + t[:, None] * ab), axis=1), t


def hull2d(P):
    P = np.unique(np.round(P, 3), axis=0)
    if len(P) < 3: return P
    P = P[np.lexsort((P[:, 1], P[:, 0]))]
    def cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in P:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in P[::-1]:
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return np.array(lo[:-1] + up[:-1])  # counter-clockwise


def resample_closed(P, n):
    Q = np.vstack([P, P[:1]]); d = np.linalg.norm(np.diff(Q, axis=0), axis=1); s = np.r_[0, np.cumsum(d)]
    t = np.linspace(0, s[-1], n, endpoint=False)
    return np.c_[np.interp(t, s, Q[:, 0]), np.interp(t, s, Q[:, 1])], s[-1]


class Ring:
    """Closed convex cross-section (2D in a local frame), parametrised by arc length, theta 0 = local +b axis."""
    def __init__(self, P2, off, origin, ea, eb, n=288):
        H = hull2d(P2)
        if len(H) < 3:  # degenerate: tiny circle
            H = np.c_[np.cos(np.linspace(0, 6.28, 12)), np.sin(np.linspace(0, 6.28, 12))] * 2 + (P2.mean(0) if len(P2) else 0)
        c = H.mean(0)
        if off:
            Hn = []
            for i in range(len(H)):
                a, b, cc = H[i - 1], H[i], H[(i + 1) % len(H)]
                n1 = np.array([(b - a)[1], -(b - a)[0]]); n2 = np.array([(cc - b)[1], -(cc - b)[0]])
                nn = n1 / (np.linalg.norm(n1) + 1e-9) + n2 / (np.linalg.norm(n2) + 1e-9); nn /= np.linalg.norm(nn) + 1e-9
                if nn @ (b - c) < 0: nn = -nn
                Hn.append(b + nn * off)
            H = np.array(Hn)
        R, self.L = resample_closed(H, n)
        self.c = R.mean(0)
        th = np.arctan2(R[:, 0] - self.c[0], R[:, 1] - self.c[1])  # from +b (local 'front') toward +a
        if np.mean(np.diff(np.unwrap(th))) < 0: R = R[::-1]; th = th[::-1]
        i0 = int(np.argmin(np.abs(th))); R = np.roll(R, -i0, axis=0)
        self.R = R; self.th = np.unwrap(np.arctan2(R[:, 0] - self.c[0], R[:, 1] - self.c[1]))
        self.step = self.L / n; self.origin, self.ea, self.eb = origin, ea, eb

    def s_at(self, theta):
        th = (theta - self.th[0]) % (2 * math.pi) + self.th[0]
        return float(np.interp(th, np.r_[self.th, self.th[0] + 2 * math.pi], np.r_[np.arange(len(self.R)), len(self.R)])) * self.step

    def at(self, s):
        n = len(self.R); f = (s / self.step) % n; i = int(f); t = f - i; p = self.R[i] * (1 - t) + self.R[(i + 1) % n] * t
        return self.origin + self.ea * p[0] + self.eb * p[1]

    def walk(self, theta0, direction, dist):
        return self.at(self.s_at(theta0) + direction * dist)


class Body:
    def __init__(self, name):
        d = json.load(open(os.path.join(OUT, 'bodies', name + '.json')))
        self.name = name; self.path = d['path']; self.V = np.array(d['v'], float); self.T = np.array(d['t'], int)
        self.bones = {k: np.array(v, float) for k, v in d['bones'].items()}
        self.H = self.V[:, 2].max()
        self._label(); self._normals()
        tor = self.lab == 'torso'; c = self.V[tor].mean(0)
        if np.mean(np.sum(self.VN[tor][:, :2] * (self.V[tor][:, :2] - c[:2]), axis=1)) < 0:
            self.T = self.T[:, ::-1].copy(); self._normals()
        self.bvh = BVHTree.FromPolygons([Vector(v) for v in self.V], self.T.tolist())
        self.cache = {}; self._measure()

    def b(self, k): return self.bones[k]

    def _label(self):
        V = self.V; k = self.H / 180.0; lab = np.empty(len(V), object); lab[:] = 'torso'
        self.crotch = float(self.b('pelvis')[2] - 0.052 * self.H)
        legs = V[:, 2] < self.crotch
        lab[legs & (V[:, 0] >= 0)] = 'leg_l'; lab[legs & (V[:, 0] < 0)] = 'leg_r'
        for side, sg in (('l', 1), ('r', -1)):
            S = self.b('upperarm_' + side); t = unit(self.b('lowerarm_' + side) - S); t[1] = 0; t = unit(t)
            n = unit(t + np.array([0, 0, 1.0])); Q = S + np.array([-sg * 2.5 * k, 0, 0])
            m = ((V - Q) @ n > 0) & (V[:, 0] * sg > 0) & (V[:, 2] < S[2] + 10 * k) & (V[:, 2] > self.crotch - 20 * k) & ~legs
            lab[m] = 'arm_' + side
        self.lab = lab

    def _normals(self):
        V, T = self.V, self.T; fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        vn = np.zeros_like(V)
        for k in range(3): np.add.at(vn, T[:, k], fn)
        self.VN = vn / (np.linalg.norm(vn, axis=1)[:, None] + 1e-12)

    # ---- sections
    def ring_z(self, z, parts=('torso',), off=0.0, slab=0.8, xlim=None):
        key = ('z', round(z, 1), parts, round(off, 2), xlim)
        if key in self.cache: return self.cache[key]
        m = (np.abs(self.V[:, 2] - z) < slab) & np.isin(self.lab, parts)
        if xlim is not None: m &= (self.V[:, 0] * xlim[0] > xlim[1])
        P = self.V[m][:, :2]
        if len(P) < 3:
            m = (np.abs(self.V[:, 2] - z) < 3 * slab) & np.isin(self.lab, parts); P = self.V[m][:, :2]
        r = Ring(P, off, np.array([0, 0, z]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]))
        self.cache[key] = r; return r

    def girth(self, z, parts=('torso',)):
        return self.ring_z(z, parts).L

    def ring_axis(self, a, t, ref, parts, off=0.0, slab=0.9):
        """section perpendicular to unit t through point a, of the given body parts; theta 0 = ref projected."""
        u = ref - (ref @ t) * t; u /= np.linalg.norm(u); w = np.cross(t, u)
        m = np.isin(self.lab, parts) & (np.abs((self.V - a) @ t) < slab)
        Q = self.V[m] - a; P2 = np.c_[Q @ w, Q @ u]
        return Ring(P2, off, a, w, u)

    def _measure(self):
        b = self.b; M = {}
        M['nape_z'] = b('neck_01')[2] + 0.5
        M['chest_z'] = b('upperarm_l')[2] - 0.098 * self.H
        M['waist_z'] = float(M['nape_z'] - 0.245 * self.H)
        zb = np.arange(M['chest_z'] - 10, M['chest_z'] + 0.1, 1.0); gb = [self.girth(z) for z in zb]; M['bust_z'] = float(zb[int(np.argmax(gb))])
        zs2 = np.arange(b('pelvis')[2] - 14, b('pelvis')[2] + 3, 0.5)
        g2 = [self.girth(z, ('torso', 'leg_l', 'leg_r')) for z in zs2]; M['seat_z'] = float(zs2[int(np.argmax(g2))])
        M['crotch_z'] = self.crotch
        M['B'] = self.girth(M['bust_z']) / IN; M['W'] = self.girth(M['waist_z']) / IN
        M['S'] = self.girth(M['seat_z'], ('torso', 'leg_l', 'leg_r')) / IN
        M['N'] = self.girth(b('neck_01')[2] + 2.5) / IN
        M['nw'] = (M['nape_z'] - M['waist_z']) / IN; M['ns'] = (M['nape_z'] - M['seat_z']) / IN
        M['nc'] = (M['nape_z'] - M['chest_z']) / IN
        M['leg'] = (M['crotch_z'] - b('foot_l')[2]) / IN; M['floor_from_nape'] = M['nape_z'] / IN
        M['arm'] = (np.linalg.norm(b('lowerarm_l') - b('upperarm_l')) + np.linalg.norm(b('hand_l') - b('lowerarm_l'))) / IN
        M['shoulder'] = np.linalg.norm(b('upperarm_l') - b('upperarm_r')) / IN
        M['thigh'] = self.ring_z(M['crotch_z'] - 4, ('leg_l',)).L / IN
        M['knee'] = self.ring_z(b('calf_l')[2], ('leg_l',)).L / IN
        M['wrist'] = self.ring_axis(b('hand_l'), unit(b('hand_l') - b('lowerarm_l')), np.array([0, 0, -1.0]), ('arm_l',)).L / IN
        M['bicep'] = self.ring_axis((b('upperarm_l') + b('lowerarm_l')) / 2, unit(b('lowerarm_l') - b('upperarm_l')), np.array([0, 0, -1.0]), ('arm_l',)).L / IN
        M['H'] = self.H / IN
        self.M = M

    # point on body surface nearest p, with outward normal
    def nearest(self, p):
        h, n, i, d = self.bvh.find_nearest(Vector(p)); return np.array(h), np.array(n), d


def unit(v): return v / (np.linalg.norm(v) + 1e-12)


# ---------------------------------------------------------------- grading
REF = None  # Arthur's measures, the reference the drafts are written for


def ref_measures():
    global REF
    if REF is None:
        p = os.path.join(OUT, 'measures_arthur.json')
        if os.path.exists(p): REF = json.load(open(p))
        else:
            REF = Body('arthur').M; json.dump(REF, open(p, 'w'), indent=1)
    return REF


class Grade:
    """maps a draft written on Arthur (inches) to body M: y piecewise by nape-chest-waist-seat-crotch-floor, x by girth ratio at that height."""
    def __init__(self, M):
        R = ref_measures(); self.M = M; self.R = R
        ry = [0, R['nc'], R['nw'], R['ns'], (R['nape_z'] - R['crotch_z']) / IN, R['floor_from_nape']]
        my = [0, M['nc'], M['nw'], M['ns'], (M['nape_z'] - M['crotch_z']) / IN, M['floor_from_nape']]
        self.ry, self.my = ry, my
        self.kx = [M['N'] / R['N'], M['B'] / R['B'], M['W'] / R['W'], M['S'] / R['S'], M['thigh'] / R['thigh'], M['knee'] / R['knee']]
        self.kyx = [-1.5] + ry[1:]

    def y(self, y):
        if y <= 0: return y * self.my[1] / self.ry[1]
        if y >= self.ry[-1]: return self.my[-1] + (y - self.ry[-1])
        return float(np.interp(y, self.ry, self.my))

    def x(self, x, y):
        return x * float(np.interp(y, [-1.5, 2.5] + self.ry[1:], [self.kx[0], self.kx[0]] + self.kx[1:]))

    def pt(self, p): return (self.x(p[0], p[1]), self.y(p[1]))

    def poly(self, P): return [self.pt(p) for p in P]


# ---------------------------------------------------------------- panels
def resample_poly(poly, step):
    P = np.array(list(poly) + [poly[0]], float); out = []
    for a, b in zip(P[:-1], P[1:]):
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / step)))
        for k in range(n): out.append(a + (b - a) * k / n)
    return np.array(out)


def inside_poly(PP, pts):
    x, y = pts[:, 0], pts[:, 1]; c = np.zeros(len(pts), bool); n = len(PP)
    for i in range(n):
        x1, y1 = PP[i]; x2, y2 = PP[(i + 1) % n]
        m = (y1 > y) != (y2 > y)
        with np.errstate(divide='ignore', invalid='ignore'):
            xi = (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1
        c ^= m & (x < xi)
    return c


def mesh_panel(poly, step):
    bnd = resample_poly(poly, step); PP = np.array(poly, float)
    xs = np.arange(bnd[:, 0].min(), bnd[:, 0].max() + step, step); ys = np.arange(bnd[:, 1].min(), bnd[:, 1].max() + step, step * 0.866)
    G = np.array([(x + (0.5 * step if j % 2 else 0), y) for j, y in enumerate(ys) for x in xs])
    G = G[inside_poly(PP, G)]
    if len(G):
        from mathutils.kdtree import KDTree
        kd = KDTree(len(bnd))
        for i, p in enumerate(bnd): kd.insert((p[0], p[1], 0), i)
        kd.balance(); G = np.array([g for g in G if kd.find((g[0], g[1], 0))[2] > 0.55 * step])
    pts = [Vector((p[0], p[1])) for p in (np.vstack([bnd, G]) if len(G) else bnd)]
    nb = len(bnd); out = delaunay_2d_cdt(pts, [(i, (i + 1) % nb) for i in range(nb)], [], 1, 1e-7)
    return np.array([[v.x, v.y] for v in out[0]]), [list(f) for f in out[2]]


class Garment:
    """panels drafted in inches (x across, y down), placed in 3D by a function, joined by seams."""
    def __init__(self, name, body):
        self.name, self.body = name, body
        self.V2 = []; self.P = []; self.F = []; self.part = []; self.parts = []; self.sew = []; self.layer = []
        self.polys = {}; self.mat = []; self.marks = []

    def add(self, tag, poly, place, step=0.5, flip=False, mat=0):
        V2, F = mesh_panel(poly, step)
        P3 = np.array([place(x, y) for x, y in V2])
        o = len(self.V2); self.V2 += V2.tolist(); self.P += P3.tolist()
        F = [f[::-1] for f in F] if flip else F
        self.F += [[i + o for i in f] for f in F]; self.part += [tag] * len(V2); self.parts.append(tag); self.polys[tag] = (poly, place)
        self.mat += [mat] * len(F)
        return o

    def idx(self, tag):
        return np.where(np.array(self.part) == tag)[0]

    def near(self, tag, x, y):
        I = self.idx(tag); C = np.array(self.V2)[I]; return int(I[np.argmin(np.hypot(C[:, 0] - x, C[:, 1] - y))])

    def bverts(self, tag):
        if not hasattr(self, '_bv'): self._bv = {}
        if tag not in self._bv:
            from collections import Counter
            I = set(self.idx(tag).tolist()); F = [f for f in self.F if f[0] in I]
            ec = Counter(tuple(sorted((f[k], f[(k + 1) % 3]))) for f in F for k in range(3))
            self._bv[tag] = np.array(sorted({v for e, c in ec.items() if c == 1 for v in e}))
        return self._bv[tag]

    def _along(self, tag, poly, tol):
        """boundary vertices of panel tag lying on the polyline, with their normalised position along it"""
        A = np.array(poly, float); seg = np.linalg.norm(np.diff(A, axis=0), axis=1); cum = np.r_[0, np.cumsum(seg)]
        B = self.bverts(tag); C = np.array(self.V2)[B]; best = np.full(len(B), 1e9); par = np.zeros(len(B))
        for i in range(len(A) - 1):
            ab = A[i + 1] - A[i]; t = np.clip(((C - A[i]) @ ab) / max(ab @ ab, 1e-12), 0, 1)
            d = np.linalg.norm(C - (A[i] + t[:, None] * ab), axis=1); m = d < best; best[m] = d[m]; par[m] = (cum[i] + t * seg[i])[m] / max(cum[-1], 1e-9)
        m = best < tol; o = np.argsort(par[m]); return B[m][o], par[m][o]

    def seam(self, ta, pa, tb, pb, n=None, step=0.45, tol=0.3):
        """sew polyline pa on panel ta to polyline pb on panel tb: every boundary vertex along either side is paired with the
        point at the same normalised arc length on the other (monotonic, so no crossings); the longer side is eased/gathered."""
        IA, tA = self._along(ta, pa, tol); IB, tB = self._along(tb, pb, tol)
        if len(IA) < 2 or len(IB) < 2:  # fall back to nearest sampling
            A = np.array(pa, float); B = np.array(pb, float)
            la = np.r_[0, np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))]; lb = np.r_[0, np.cumsum(np.linalg.norm(np.diff(B, axis=0), axis=1))]
            n = n or max(3, int(max(la[-1], lb[-1]) / step))
            for t in np.linspace(0, 1, n):
                i = self.near(ta, np.interp(t * la[-1], la, A[:, 0]), np.interp(t * la[-1], la, A[:, 1]))
                j = self.near(tb, np.interp(t * lb[-1], lb, B[:, 0]), np.interp(t * lb[-1], lb, B[:, 1]))
                if i != j: self.sew.append((i, j))
            return
        for i, t in zip(IA, tA):
            j = IB[int(np.argmin(np.abs(tB - t)))]
            if i != j: self.sew.append((int(i), int(j)))
        for j, t in zip(IB, tB):
            i = IA[int(np.argmin(np.abs(tA - t)))]
            if i != j: self.sew.append((int(i), int(j)))

    def orient_out(self, centre_fn=None):
        """flip faces so normals point away from the body"""
        P = np.array(self.P); F = np.array(self.F)
        fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); c = P[F].mean(1)
        out = np.zeros(len(F))
        for k in range(len(F)):
            h, n, _ = self.body.nearest(c[k]); out[k] = fn[k] @ (c[k] - h) if np.linalg.norm(c[k] - h) > 0.05 else fn[k] @ n
        # per panel majority (panels are consistently wound)
        part_f = np.array(self.part)[F[:, 0]]
        for tag in self.parts:
            m = part_f == tag
            if m.any() and np.sum(out[m] < 0) > np.sum(out[m] > 0): F[m] = F[m][:, ::-1]
        self.F = F.tolist()


# ---------------------------------------------------------------- solver
class Collider:
    def __init__(self, meshes, thick=0.35):
        V = []; T = []
        for (Vm, Tm) in meshes:
            o = len(V); V += [Vector(v) for v in Vm]; T += [[i + o for i in t] for t in Tm]
        self.bvh = BVHTree.FromPolygons(V, T); self.th = thick

    def apply(self, P, Prev, reach=6.0, friction=True):
        hit = 0
        for i in range(len(P)):
            h, n, _, d = self.bvh.find_nearest(Vector(P[i]), reach)
            if h is None: continue
            n = np.array(n); dd = (P[i] - np.array(h)) @ n
            if dd < self.th:
                P[i] = np.array(h) + n * self.th; hit += 1
                if friction: Prev[i] = P[i] * 0.7 + Prev[i] * 0.3
        return hit


def sim(G, coll, iters=200, inner=24, gravity=0.012, bend=0.06, seam_ramp=70, damp=0.6, log=None, pins=None, shrink=1.0):
    P = np.array(G.P, float); V2 = np.array(G.V2, float) * IN * shrink
    F = np.array(G.F); E = set()
    for f in F:
        for k in range(3): E.add(tuple(sorted((f[k], f[(k + 1) % 3]))))
    E = np.array(sorted(E)); L0 = np.linalg.norm(V2[E[:, 0]] - V2[E[:, 1]], axis=1)
    from collections import defaultdict
    ef = defaultdict(list)
    for f in F:
        for k in range(3): ef[tuple(sorted((f[k], f[(k + 1) % 3])))].append(f[(k + 2) % 3])
    Bn = np.array([v for v in ef.values() if len(v) == 2]); LB = np.linalg.norm(V2[Bn[:, 0]] - V2[Bn[:, 1]], axis=1)
    part = np.array(G.part); BW = np.full(len(Bn), bend)
    for pre, wgt in getattr(G, 'stiff', {}).items():
        m = np.char.startswith(part[Bn[:, 0]].astype(str), pre); BW[m] = wgt
    S = np.array(G.sew) if G.sew else np.zeros((0, 2), int); n = len(P)
    def solve(P, pairs, L, w):
        if not len(pairs): return P
        a, b = pairs[:, 0], pairs[:, 1]; d = P[b] - P[a]; l = np.linalg.norm(d, axis=1) + 1e-9
        c = (w * (1 - L / l) * 0.5)[:, None] * d
        D = np.zeros_like(P)
        for k in range(3): D[:, k] = np.bincount(a, c[:, k], n) - np.bincount(b, c[:, k], n)
        cnt = np.bincount(a, None, n) + np.bincount(b, None, n)
        return P + 1.6 * D / np.maximum(cnt, 1)[:, None]
    Prev = P.copy(); rep = []
    pinned = np.array(pins if pins is not None else [], int); P0 = P.copy()
    for it in range(iters):
        sw = min(1.0, 0.1 + it / seam_ramp); g = 0.0 if it < seam_ramp * 0.7 else gravity
        Vel = (P - Prev) * damp; Prev = P.copy(); P = P + Vel; P[:, 2] -= g
        for _ in range(inner):
            P = solve(P, E, L0, 1.0); P = solve(P, Bn, LB, BW)
            if len(S): P = solve(P, S, np.zeros(len(S)), sw)
            if len(pinned): P[pinned] = P0[pinned]
        c = coll.apply(P, Prev)
        if it % 25 == 0 or it == iters - 1:
            gap = np.linalg.norm(P[S[:, 0]] - P[S[:, 1]], axis=1) if len(S) else np.zeros(1)
            st = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1) / L0
            rep.append([it, round(float(gap.mean()), 2), round(float(gap.max()), 2), round(float(np.percentile(st, 99)), 3), c])
            if log: log(G.name, rep[-1])
    G.P = P.tolist(); G.report = rep
    return G


def weld(G):
    """merge sewn pairs; returns V, F, UV(pattern metres), part per vertex"""
    P = np.array(G.P); n = len(P); parent = list(range(n))
    def find(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return i
    rej = 0
    for i, j in G.sew:
        if np.linalg.norm(P[i] - P[j]) > 1.0: rej += 1; continue
        a, b = find(i), find(j)
        if a != b: parent[b] = a
    G.weld_rejected = rej
    # zip: open boundary vertices lying on another panel's sewn edge get pulled in (closes slits between sparse seam pairs)
    F0 = np.array(G.F); from collections import Counter
    ec = Counter(tuple(sorted((f[k], f[(k + 1) % 3]))) for f in F0 for k in range(3))
    bverts = sorted({v for e, c in ec.items() if c == 1 for v in e})
    sewn = {i for p in G.sew for i in p}; part = np.array(G.part)
    if bverts:
        from mathutils.kdtree import KDTree
        kd = KDTree(len(bverts))
        for k, i in enumerate(bverts): kd.insert(P[i], k)
        kd.balance()
        for i in bverts:
            for (co, k, d) in kd.find_range(P[i], getattr(G, 'zip_r', 0.7)):
                j = bverts[k]
                if j != i and part[j] != part[i] and (i in sewn or j in sewn or d < 0.35) and d < 0.7:
                    a, b = find(i), find(j)
                    if a != b: parent[b] = a
    root = np.array([find(i) for i in range(n)])
    acc = np.zeros((n, 3)); cnt = np.zeros(n)
    np.add.at(acc, root, P); np.add.at(cnt, root, 1)
    Pn = acc[root] / cnt[root][:, None]
    far = np.linalg.norm(P - Pn, axis=1) > 1.2
    root[far] = np.arange(n)[far]; acc = np.zeros((n, 3)); cnt = np.zeros(n); np.add.at(acc, root, P); np.add.at(cnt, root, 1)
    Pn = acc[root] / cnt[root][:, None]
    keep = np.unique(root); remap = -np.ones(n, int); remap[keep] = np.arange(len(keep))
    F = remap[root[np.array(G.F)]]; ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    # UV per corner (seams split UVs): keep original vertex UV per face corner
    UVc = (np.array(G.V2) * IN / 100.0)[np.array(G.F)][ok]
    return Pn[keep], F[ok], UVc, np.array(G.mat)[ok]


def layer_push(Pin, outer_bvh, gap=0.25, reach=2.5):
    """push inner garment vertices that poke through an outer garment back under it"""
    Pin = np.array(Pin); moved = 0
    for i in range(len(Pin)):
        h, n, _, d = outer_bvh.find_nearest(Vector(Pin[i]), reach)
        if h is None: continue
        n = np.array(n); dd = (Pin[i] - np.array(h)) @ n
        if dd > -gap: Pin[i] = np.array(h) - n * gap; moved += 1
    return Pin, moved


def save_piece(name, V, F, UVc, mats, extra=None):
    d = {'v': np.round(V, 4).tolist(), 'f': np.array(F).tolist(), 'uv': np.round(UVc, 5).tolist(), 'm': np.array(mats).tolist()}
    if extra: d.update(extra)
    json.dump(d, open(os.path.join(OUT, 'pieces', name + '.json'), 'w'), separators=(',', ':'))


def svg_pattern(G, path, title=''):
    """flat pattern sheet (inches) for documentation"""
    polys = [(t, np.array(p, float)) for t, (p, _) in G.polys.items()]
    x0 = 0; out = []; H = 0
    for t, P in polys:
        mn = P.min(0); P2 = P - mn + [x0 + 1, 2]; w = np.ptp(P[:, 0]) + 2
        out.append('<polygon points="%s" fill="#f4efe6" stroke="#222" stroke-width="0.05"/>' % ' '.join('%.2f,%.2f' % (a, b) for a, b in P2))
        out.append('<text x="%.1f" y="1.4" font-size="0.9" font-family="Georgia">%s</text>' % (x0 + 1, t))
        x0 += w; H = max(H, np.ptp(P[:, 1]) + 4)
    s = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -1 %.1f %.1f" width="%d" height="%d"><rect x="0" y="-1" width="100%%" height="100%%" fill="#fff"/><text x="1" y="0" font-size="1.2" font-family="Georgia">%s (inches)</text>%s</svg>' % (x0 + 1, H + 1, int((x0 + 1) * 30), int((H + 1) * 30), title, ''.join(out))
    open(path, 'w').write(s)
