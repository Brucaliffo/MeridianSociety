# Period drafts (c.1900-1905, after the proportional systems of W.D.F. Vincent and the Tailor & Cutter):
# torso pieces are drafted in (u, y): y = inches down from the nape, u = fraction of the half girth from the centre
# front (0) to the centre back (1) at that level. Widths come from the body's girth at each level plus ease, as a
# cutter drafts from a customer's measures. Limb pieces are drafted in inches from girths along the arm / leg.
import math, numpy as np
import wlib
from wlib import IN, unit


def smooth(pts, n=6):
    """Catmull-Rom through control points (open) -> dense polyline"""
    P = np.array(pts, float); out = []
    for i in range(len(P) - 1):
        p0 = P[max(i - 1, 0)]; p1 = P[i]; p2 = P[i + 1]; p3 = P[min(i + 2, len(P) - 1)]
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-1]); return [tuple(p) for p in out]


class Torso:
    """maps (u, y) <-> inches and 3D for torso garments on a body, for one layer offset"""
    def __init__(self, body, off, ease, parts_below=None):
        self.b = body; self.M = body.M; self.off = off; self.ease = ease  # ease(y) -> inches added to the half girth
        self.ys = np.arange(-3.0, 48.0, 0.25); self.half = []
        for y in self.ys:
            z = self.z(y); pr = ('torso', 'leg_l', 'leg_r') if z < self.M['seat_z'] + 4 else ('torso',)
            if z < self.M['crotch_z'] + 1: pr = ('torso', 'leg_l', 'leg_r')
            r = body.ring_z(z, pr, off); self.half.append(r.L / 2 / IN)
        self.half = np.array(self.half)
        hc = float(np.interp(self.M['nc'], self.ys, self.half))  # across back / chest: no narrower than the chest above the armpit
        m = (self.ys > 1.0) & (self.ys < self.M['nc']); self.half[m] = np.maximum(self.half[m], hc * np.interp(self.ys[m], [1.0, 3.5, self.M['nc']], [0.85, 0.96, 1.0]))

    def z(self, y): return self.M['nape_z'] - y * IN

    def parts(self, z):
        return ('torso', 'leg_l', 'leg_r') if z < self.M['seat_z'] + 4 else ('torso',)

    def W(self, y):  # pattern half width (inches) at level y
        return float(np.interp(y, self.ys, self.half)) + self.ease(y)

    def to_in(self, poly):  # (u,y) -> inches
        return [(u * self.W(y), y) for u, y in poly]

    def placer(self, side, extra=0.0):
        """side +1 = character's left (+X), -1 = right. pattern x in inches from the centre front."""
        def place(x, y):
            z = self.z(y); r = self.b.ring_z(z, self.parts(z), self.off + extra)
            u = x / self.W(y)
            return r.walk(0.0, side, u * r.L / 2)
        return place


def span(poly, y):
    P = np.array(poly, float); xs = []
    for i in range(len(P)):
        a, c = P[i], P[(i + 1) % len(P)]
        if (a[1] - y) * (c[1] - y) <= 0 and a[1] != c[1]: xs.append(a[0] + (c[0] - a[0]) * (y - a[1]) / (c[1] - a[1]))
    if not xs:
        j = int(np.argmin(np.abs(P[:, 1] - y))); return P[j, 0], P[j, 0] + 1
    return min(xs), max(xs)


def seat_y(T): return (T.M['nape_z'] - T.M['seat_z']) / IN


# ------------------------------------------------------------------ shirt (body only; collar and cuffs separate)
def shirt(body, G, mat=3):
    M = body.M; T = Torso(body, 0.25, lambda y: 0.6 + 0.5 * max(0, min(1, (y - M['nc']) / 4)))
    yw = M['nw']; yh = M['ns'] - 1.6; yc = M['nc']
    front = [(0.17, 0.55), (0.33, 2.0), (0.36, 4.5), (0.40, 7.0), (0.5, yc + 0.3), (0.5, yw), (0.51, yh), (0.25, yh + 1.5), (-0.03, yh + 2.2),
             (-0.03, 2.6), (0.04, 2.2), (0.10, 1.4)]
    back = [(0.835, 0.0), (0.66, 1.5), (0.62, 4.0), (0.58, 7.0), (0.5, yc + 0.3), (0.5, yw), (0.49, yh), (0.75, yh + 1.5), (1.0, yh + 2.0), (1.0, 0.25)]
    for side in (1, -1):
        G.add('shirt_f%+d' % side, T.to_in(front), T.placer(side), flip=side < 0, mat=mat)
    # back as two mirrored halves sewn at CB (simplifies placement from CF)
    for side in (1, -1):
        G.add('shirt_b%+d' % side, T.to_in(back), T.placer(side), flip=side < 0, mat=mat)
    for side in (1, -1):
        s = '%+d' % side
        G.seam('shirt_f' + s, T.to_in([(0.5, yc + 0.3), (0.5, yw), (0.51, yh)]), 'shirt_b' + s, T.to_in([(0.5, yc + 0.3), (0.5, yw), (0.49, yh)]))
        G.seam('shirt_f' + s, T.to_in([(0.17, 0.55), (0.33, 2.0)]), 'shirt_b' + s, T.to_in([(0.835, 0.0), (0.66, 1.5)]))
    G.seam('shirt_b+1', T.to_in([(1.0, 0.25), (1.0, yh + 2.0)]), 'shirt_b-1', T.to_in([(1.0, 0.25), (1.0, yh + 2.0)]))
    # front closed by the button stand: left over right
    G.seam('shirt_f+1', T.to_in([(-0.03, 2.6), (-0.03, yh + 2.2)]), 'shirt_f-1', T.to_in([(0.03, 2.6), (0.03, yh + 2.2)]))
    return T


# ------------------------------------------------------------------ waistcoat (Vincent S.B. no collar, as the pilot)
def waistcoat(body, G, mat=2, lining=None, opening=6.6, points=True, off=0.75, double=False):
    M = body.M; T = Torso(body, off, lambda y: 0.75 + 0.25 * max(0, min(1, (y - M['nc']) / 6)))
    yw = M['nw']; yc = M['nc']; yh = yw + 4.6
    # pilot outline converted to (u,y): Arthur half girth ~17.4in at the chest
    k = 1 / 17.6
    F = [(3.0, 0.6), (6.1, 2.3), (6.55, 4.0), (6.85, 6.0), (7.3, 8.0), (8.2, 9.6), (None, yc), (None, yw), (None, yh - 2.5),
         (6.0, yh - 1.2), (3.0, yh), (0.8, yh + 1.1), (-0.75, yh - 0.3), (-0.75, yw), (-0.75, opening - 0.6), (0.15, opening - 2.4), (1.2, 3.8), (2.2, 2.0)]
    front = [(0.5, y) if x is None else (x * k, y) for x, y in F]
    if double:
        front = [(p[0] - 0.16, p[1]) if p[0] < 0 else p for p in front]
    back = [(1 - 2.9 * k, 0.0), (1 - 6.0 * k, 1.5), (1 - 6.85 * k, 3.5), (1 - 7.25 * k, 5.5), (1 - 7.6 * k, 7.5), (1 - 8.3 * k, 9.4), (0.5, yc), (0.5, yw), (0.5, yh - 2.7),
            (0.75, yh - 2.4), (1.0, yh - 2.3), (1.0, 0.8)]
    for side in (1, -1):
        G.add('wc_f%+d' % side, T.to_in(front), T.placer(side, 0.12 if side > 0 else 0.0), flip=side < 0, mat=mat)
        G.add('wc_b%+d' % side, T.to_in(back), T.placer(side), flip=side < 0, mat=lining if lining is not None else mat)
    for side in (1, -1):
        s = '%+d' % side
        G.seam('wc_f' + s, T.to_in([(0.5, yc), (0.5, yw), (0.5, yh - 2.5)]), 'wc_b' + s, T.to_in([(0.5, yc), (0.5, yw), (0.5, yh - 2.7)]))
        G.seam('wc_f' + s, T.to_in([(3.0 * k, 0.6), (6.1 * k, 2.3)]), 'wc_b' + s, T.to_in([(1 - 2.9 * k, 0.0), (1 - 6.0 * k, 1.5)]))
    G.seam('wc_b+1', T.to_in([(1.0, 0.8), (1.0, yh - 2.3)]), 'wc_b-1', T.to_in([(1.0, 0.8), (1.0, yh - 2.3)]))
    xb = -0.16 if double else 0.0
    btn = np.linspace(opening, yh - 1.0, 7 if not double else 4)
    for y in btn:
        G.sew.append((G.near('wc_f+1', xb * T.W(y), y), G.near('wc_f-1', -xb * T.W(y) if double else 0.0, y)))
    for y in btn: G.marks.append(('btn_wc', G.near('wc_f+1', xb * T.W(y), y), 0.62))
    return T


# ------------------------------------------------------------------ trousers (fork drafted from the seat, side seam straight)
def trousers(body, G, mat=1, off=0.3, width_knee=None, width_hem=None, cuffs=False):
    """front and back per leg, drafted in inches: x = across from the side seam toward the fork, y down from the waist line."""
    M = body.M; b = body; yw0 = M['nw'] - 0.5  # waistband slightly above the natural waist... 1905: braces, high rise
    z_top = M['nape_z'] - yw0 * IN; z_seat = M['seat_z']; z_cr = M['crotch_z']; z_floor = b.b('foot_l')[2] - 4.5
    L = (z_top - z_floor) / IN; ys = (z_top - z_seat) / IN; yc = (z_top - z_cr) / IN; yk = (z_top - b.b('calf_l')[2]) / IN
    Wq = b.girth(z_top) / 4 / IN; Sq = b.girth(z_seat, ('torso', 'leg_l', 'leg_r')) / 4 / IN
    FK = 0.12
    th = M['thigh']; kn = width_knee or max(9.0, M['knee'] / 2 + 3.0); hm = width_hem or 8.6
    # front (side seam on the left edge at x=0, fork on the right)
    fr = [(0, 0), (Wq + 0.6, 0), (Sq * 0.98 + 0.4, ys - 1.0), (Sq + 0.25 + Sq * 0.18, yc), (kn / 2 + (Sq + Sq * 0.18) / 2 - kn / 4, yk), (hm - 0.2, L),
          (0.2, L), (Sq * 0.18 * 0.5 - 0.6 + (Sq - kn) * 0.0, yk), (-0.2, ys), (0, 0)]
    fr = [(0.0, 0.0), (Wq + 0.75, 0.0), (Sq + 0.3, ys - 1.5), (Sq + 0.1 + Sq * FK, yc - 0.4), (Sq * 0.5 + kn * 0.5 + 0.3, yk), (Sq * 0.5 + hm * 0.5 + 0.3, L),
          (Sq * 0.5 - hm * 0.5 + 0.3, L), (Sq * 0.5 - kn * 0.5 + 0.3, yk), (-0.1, yc), (-0.35, ys)]
    bk = [(0.0, -0.6), (Wq + 1.5, -1.6), (Sq + 2.0, ys - 1.0), (Sq + 1.2 + Sq * 0.33, yc + 0.6), (Sq * 0.5 + kn * 0.5 + 1.4, yk), (Sq * 0.5 + hm * 0.5 + 1.3, L),
          (Sq * 0.5 - hm * 0.5 - 0.7, L), (Sq * 0.5 - kn * 0.5 - 0.6, yk), (-0.9, yc), (-0.9, ys)]
    zl = lambda y: z_top - y * IN
    def placer(side, front):
        poly = fr if front else bk; other = bk if front else fr
        def place(x, y):
            z = zl(y); x0, x1 = span(poly, y); o0, o1 = span(other, y)
            if z > z_cr + 1.5:
                r = b.ring_z(z, ('torso', 'leg_l', 'leg_r'), off); tot = 2 * ((x1 - x0) + (o1 - o0))
            else:
                r = b.ring_z(z, ('leg_l' if side > 0 else 'leg_r',), off); tot = (x1 - x0) + (o1 - o0)
            k = min(r.L / max(tot * IN, 1), 1.15); s0 = r.s_at(side * math.pi / 2)
            return r.at(s0 + (-side if front else side) * (x - x0) * IN * k)
        return place
    for side in (1, -1):
        s = '%+d' % side
        G.add('tr_f' + s, fr, placer(side, True), flip=side > 0, mat=mat)
        G.add('tr_b' + s, bk, placer(side, False), flip=side < 0, mat=mat)
        G.seam('tr_f' + s, [(0.0, 0.0), (-0.35, ys), (-0.1, yc), (Sq * 0.5 - kn * 0.5 + 0.3, yk), (Sq * 0.5 - hm * 0.5 + 0.3, L)],
               'tr_b' + s, [(0.0, -0.6), (-0.9, ys), (-0.9, yc), (Sq * 0.5 - kn * 0.5 - 0.6, yk), (Sq * 0.5 - hm * 0.5 - 0.7, L)])  # side seam
        G.seam('tr_f' + s, [(Sq + 0.1 + Sq * FK, yc - 0.4), (Sq * 0.5 + kn * 0.5 + 0.3, yk), (Sq * 0.5 + hm * 0.5 + 0.3, L)],
               'tr_b' + s, [(Sq + 1.2 + Sq * 0.33, yc + 0.6), (Sq * 0.5 + kn * 0.5 + 1.4, yk), (Sq * 0.5 + hm * 0.5 + 1.3, L)])  # inseam
    G.seam('tr_f+1', [(Wq + 0.75, 0.0), (Sq + 0.3, ys - 1.5), (Sq + 0.1 + Sq * FK, yc - 0.4)], 'tr_f-1', [(Wq + 0.75, 0.0), (Sq + 0.3, ys - 1.5), (Sq + 0.1 + Sq * FK, yc - 0.4)])
    G.seam('tr_b+1', [(Wq + 1.5, -1.6), (Sq + 2.0, ys - 1.0), (Sq + 1.2 + Sq * 0.33, yc + 0.6)], 'tr_b-1', [(Wq + 1.5, -1.6), (Sq + 2.0, ys - 1.0), (Sq + 1.2 + Sq * 0.33, yc + 0.6)])
    G.tr = dict(z_top=z_top, L=L, Wq=Wq)


# ------------------------------------------------------------------ sleeve (one-piece tube, crown set into the armhole)
def sleeve(body, G, side, T, arm_f, arm_b, tag, mat=0, off=1.2, ease_b=3.2, cuff=None, length_adj=0.0, tagf=None, tagb=None):
    """arm_f: front armhole (u,y) from the side seam up to the shoulder point; arm_b: back armhole from the shoulder point down to the side seam"""
    b = body; M = body.M; sd = 'l' if side > 0 else 'r'
    J = b.b('upperarm_' + sd); E = b.b('lowerarm_' + sd); Hd = b.b('hand_' + sd)
    Wb = M['bicep'] + ease_b; Wc = cuff or max(M['wrist'] + 3.6, 10.2); We = (Wb + Wc) / 2 + 0.4
    y0 = 2.4; Lup = np.linalg.norm(E - J) / IN; Ls = M['arm'] - y0 + 0.6 + length_adj; ye = Lup - y0
    # crown height from the armhole depth
    def L3(poly, fn):
        P = np.array([fn(u * T.W(y), y) for u, y in poly]); return np.linalg.norm(np.diff(P, axis=0), axis=1).sum() / IN
    ah = L3(arm_f, T.placer(side)) + L3(arm_b, T.placer(side))
    ch = max(3.8, min(6.0, (ah + 1.0 - Wb) * 0.55))
    crown = smooth([(0, 0), (0.1 * Wb, -0.30 * ch), (0.28 * Wb, -0.78 * ch), (0.5 * Wb, -ch), (0.72 * Wb, -0.86 * ch), (0.9 * Wb, -0.36 * ch), (Wb, 0)], 5)
    right = [(Wb, 0), (We, ye), (Wc, Ls)]
    poly = crown[:-1] + right + [(0, Ls), (0, ye * 0.5)]
    wid = lambda y: float(np.interp(y, [0, ye, Ls], [Wb, We, Wc]))
    axis = [J, E, Hd]; segL = [np.linalg.norm(E - J), np.linalg.norm(Hd - E)]
    def axpt(s):
        if s < segL[0]: t = unit(E - J); return J + t * s, t
        t = unit(Hd - E); return E + t * (s - segL[0]), t
    def place(x, y):
        s = (y + y0) * IN; s_cl = max(s, -3.0); p, t = axpt(s_cl)
        u = np.array([0, 0, -1.0]); u = unit(u - (u @ t) * t); w = np.cross(t, u)
        W = wid(max(y, 0)) if y >= 0 else Wb
        ang = side * (x / W) * 2 * math.pi
        r = W * IN / (2 * math.pi) + (max(0, -s) * 0.55 if s < 0 else 0) + off * 0.3
        return p + (math.cos(ang) * u + math.sin(ang) * w) * r
    G.add(tag, poly, place, mat=mat)
    G.seam(tag, [(0, 0), (0, ye), (0, Ls)], tag, [(Wb, 0), (We, ye), (Wc, Ls)])
    half = len(crown) // 2
    G.seam(tag, crown[:half + 1], tagf, T.to_in(arm_f))
    G.seam(tag, crown[half:], tagb, T.to_in(arm_b))
    for k in range(3): G.marks.append(('btn_cuff', G.near(tag, 0.74 * Wc, Ls - 1.3 - k * 0.75), 0.55))
    return dict(Ls=Ls, Wc=Wc, cuff_y=Ls)


# ------------------------------------------------------------------ coats
def coat(body, G, style='morning', mat=0, off=1.25, lapel_mat=None, collar_mat=None):
    """style: 'morning' (cutaway, 1 button, tails to the knee), 'frock' (double breasted, skirt to the knee),
    'lounge' (no waist seam, 4 buttons high, hip length)."""
    M = body.M; yw = M['nw']; yc = M['nc']
    knee = (M['nape_z'] - (body.b('calf_l')[2] + 4)) / IN
    if style == 'lounge': yhem = M['ns'] + 5.0
    elif style == 'frock': yhem = knee + 1.0
    else: yhem = knee + 0.5
    def ease(y):
        e = 1.7 + 0.5 * max(0, min(1, (y - 2) / 6))
        if y > yw: e += (y - yw) * (0.30 if style == 'morning' else 0.42 if style == 'frock' else 0.12)
        return e
    T = Torso(body, off, ease)
    us = 0.57; ya = yc + 0.7
    xf = -0.07 if style == 'frock' else -0.05                       # front edge (button stand past the centre front)
    ytop = 3.0 if style == 'lounge' else 3.4                          # gorge
    ybreak = {'morning': yw - 0.5, 'frock': yw - 3.0, 'lounge': 9.2}[style]   # where the lapel roll ends
    nf = (0.165, 0.75); sf = (0.37, 2.55); nb = (0.84, 0.0); sb = (0.64, 1.7)
    arm_f = smooth([(us, ya), (0.47, ya - 1.2), (0.40, 7.0), (0.385, 4.8), sf], 4)
    arm_b = smooth([sb, (0.62, 4.5), (0.61, 7.0), (0.63, ya - 1.6), (us, ya)], 4)
    gorge = (0.24 if style == 'morning' else 0.21, ytop)
    rollB = (xf, ybreak)
    if style == 'lounge':
        bodice_bottom = yhem
        front = [nf] + arm_f[::-1][:-1] + [(us, ya), (us + 0.005, yw), (us + 0.02, yhem - 0.5), (0.3, yhem), (0.06, yhem - 0.2), (xf + 0.03, yhem - 1.4), (xf, yhem - 2.6), (xf, ybreak), gorge]
    else:
        bodice_bottom = yw
        front = [nf] + arm_f[::-1][:-1] + [(us, ya), (us + 0.005, yw), (xf, yw), rollB, gorge]
    back = [nb, sb] + arm_b[1:-1] + [(us, ya), (us + 0.005, yw)] + ([(us + 0.02, yhem - 0.5), (1.0, yhem)] if style == 'lounge' else [(1.0, yw)]) + [(1.0, -0.15)]
    # lapel lying folded on the chest, outward of the roll line
    rl = lambda y: gorge[0] + (rollB[0] - gorge[0]) * (y - gorge[1]) / (rollB[1] - gorge[1])
    lw = {'morning': 0.17, 'frock': 0.19, 'lounge': 0.135}[style]
    ynotch = ytop + 1.9
    lapel = [rollB, (rl((ybreak + ynotch) / 2) + lw * 0.8, (ybreak + ynotch) / 2), (rl(ynotch) + lw, ynotch), (rl(ynotch) + lw * 0.55, ynotch - 0.9),
             (rl(ynotch - 0.6) + 0.02, ynotch - 0.6), gorge]
    for side in (1, -1):
        s = '%+d' % side; ex = 0.15 if side > 0 else 0.0
        G.add('co_f' + s, T.to_in(front), T.placer(side, ex + (0.25 if style == 'lounge' else 0.0)), mat=mat)
        G.add('co_b' + s, T.to_in(back), T.placer(side), mat=mat)
        G.add('co_l' + s, T.to_in(lapel), T.placer(side, ex + 0.6), mat=lapel_mat if lapel_mat is not None else mat)
        G.seam('co_f' + s, T.to_in([nf, sf]), 'co_b' + s, T.to_in([nb, sb]))                         # shoulder
        G.seam('co_f' + s, T.to_in([(us, ya), (us + 0.005, yw)] + ([(us + 0.02, yhem - 0.5)] if style == 'lounge' else [])),
               'co_b' + s, T.to_in([(us, ya), (us + 0.005, yw)] + ([(us + 0.02, yhem - 0.5)] if style == 'lounge' else [])))  # side
        G.seam('co_l' + s, T.to_in([rollB, gorge]), 'co_f' + s, T.to_in([rollB, gorge]))              # lapel fold
        if style != 'lounge':
            if style == 'morning':
                skirt = smooth([(0.03, yw), (0.30, yw), (0.62, yw), (1.0, yw)], 3) + [(1.0, yhem), (0.84, yhem), (0.70, yhem - 0.6), (0.58, yhem - 4.0), (0.46, yw + 7.5), (0.30, yw + 3.6), (0.14, yw + 1.3), (0.06, yw + 0.4)]
                f0 = 0.03
            else:
                skirt = [(0.0, yw), (0.3, yw), (0.62, yw), (1.0, yw), (1.0, yhem), (0.5, yhem + 0.2), (0.0, yhem)]
                f0 = 0.0
            G.add('co_s' + s, T.to_in(skirt), T.placer(side, ex * 0.5 + 0.05), mat=mat)
            G.seam('co_s' + s, T.to_in([(f0, yw), (us + 0.005, yw)]), 'co_f' + s, T.to_in([(f0, yw), (us + 0.005, yw)]))
            G.seam('co_s' + s, T.to_in([(us + 0.005, yw), (1.0, yw)]), 'co_b' + s, T.to_in([(us + 0.005, yw), (1.0, yw)]))
        sleeve(body, G, side, T, arm_f, arm_b, 'co_v' + s, mat=mat, off=off, tagf='co_f' + s, tagb='co_b' + s)
    if style == 'frock':
        G.seam('co_s+1', T.to_in([(0.0, yw), (0.0, yhem)]), 'co_s-1', T.to_in([(0.0, yw), (0.0, yhem)]))
    G.seam('co_b+1', T.to_in([(1.0, -0.15), (1.0, bodice_bottom if style != 'lounge' else yhem)]), 'co_b-1', T.to_in([(1.0, -0.15), (1.0, bodice_bottom if style != 'lounge' else yhem)]))
    # buttons: left front over right
    if style == 'morning': btn = [(xf + 0.035, yw - 0.45)]
    elif style == 'lounge': btn = [(xf + 0.035, y) for y in np.linspace(ybreak + 0.3, yw + 1.2, 4)]
    else: btn = [(xf + 0.035, y) for y in np.linspace(ybreak + 0.6, yw - 0.4, 3)]
    for u, y in btn:
        G.sew.append((G.near('co_f+1', u * T.W(y), y), G.near('co_f-1', -u * T.W(y), y)))
    for u, y in btn: G.marks.append(('btn_coat', G.near('co_f+1', u * T.W(y), y), 0.95))
    if style != 'lounge':
        for side in ('+1', '-1'): G.marks.append(('btn_coat', G.near('co_b' + side, 0.86 * T.W(yw), yw - 0.2), 0.95))
    G.stiff = {'co_f': 0.45, 'co_l': 0.6, 'co_c': 0.5}
    G.coat = dict(T=T, btn=btn, xf=xf, style=style, yw=yw, yhem=yhem, nf=nf, gorge=gorge, nb=nb, ynotch=ynotch)
    return T


def collar(body, G, coat_info, mat=0, off=1.25, depth=1.55):
    """turn-down collar lying on the coat: from the centre back to the gorge on each side, sewn to the neckline"""
    T = coat_info['T']; nf, gorge, nb = coat_info['nf'], coat_info['gorge'], coat_info['nb']
    for side in (1, -1):
        s = '%+d' % side; ex = (0.15 if side > 0 else 0.0) + 0.9
        pb = T.placer(side, ex)
        path = [((1.0) * T.W(-0.25), -0.25), (nb[0] * T.W(nb[1]), nb[1]), (nf[0] * T.W(nf[1]), nf[1]), (gorge[0] * T.W(gorge[1]), gorge[1])]
        P3 = np.array([pb(x, y) for x, y in path]); seg = np.linalg.norm(np.diff(P3, axis=0), axis=1); S = np.r_[0, np.cumsum(seg)]
        Ltot = S[-1] / IN
        poly = [(0, -0.35), (Ltot * 0.55, -0.35), (Ltot + 0.25, -0.1), (Ltot + 0.9, depth * 0.85), (Ltot * 0.6, depth), (0, depth)]
        def place(x, y, P3=P3, S=S):
            s_ = np.clip(x * IN, 0, S[-1]); i = min(int(np.searchsorted(S, s_)) - 1, len(S) - 2); i = max(i, 0)
            t = (s_ - S[i]) / max(S[i + 1] - S[i], 1e-6); base = P3[i] * (1 - t) + P3[i + 1] * t
            h, n, _ = body.nearest(base); n = unit(base - h) if np.linalg.norm(base - h) > 0.1 else n
            down = np.array([0, 0, -1.0]); down = unit(down - (down @ n) * n)
            ext = max(0.0, x * IN - S[-1])
            return base + down * (y * IN) + n * 0.25 + unit(P3[-1] - P3[-2]) * ext
        G.add('co_c' + s, poly, place, mat=mat)
        G.seam('co_c' + s, [(0, -0.35), (Ltot * 0.55, -0.35), (Ltot + 0.25, -0.1)], 'co_b' + s if False else 'co_f' + s,
               T.to_in([nf, gorge]), n=8) if False else None
        # sew the collar's top edge along the neckline: back part to the back panel, front part to the front panel
        cut = S[1] / IN + (S[2] - S[1]) / IN * 0.5
        G.seam('co_c' + s, [(0, -0.35), (cut, -0.35)], 'co_b' + s, T.to_in([(1.0, -0.15), nb]))
        G.seam('co_c' + s, [(cut, -0.35), (Ltot * 0.55, -0.35), (Ltot + 0.25, -0.1)], 'co_f' + s, T.to_in([nf, gorge]))
        G.seam('co_c' + s, [(Ltot + 0.25, -0.1), (Ltot + 0.9, depth * 0.85)], 'co_l' + s, T.to_in([gorge, (gorge[0] + 0.04, gorge[1] + 1.2)]))
    G.seam('co_c+1', [(0, -0.35), (0, depth)], 'co_c-1', [(0, -0.35), (0, depth)])


# ------------------------------------------------------------------ women's day dress c.1905 (fitted bodice, gored skirt)
def circle_placer(body, T, half_fn, side, off, y0):
    """skirts: a cone whose circumference at each level is the pattern width (no compression), never inside the body"""
    def place(x, y):
        z = T.z(y); hw = half_fn(y); u = x / hw
        r = body.ring_z(z, ('torso', 'leg_l', 'leg_r'), off)
        rr = max(hw * 2 * IN / (2 * math.pi), 0)
        p_hull = r.walk(0.0, side, u * r.L / 2)
        c = np.r_[r.c, z] * 0 + np.array([r.c[0], r.c[1], z]); c = r.origin + r.ea * r.c[0] + r.eb * r.c[1]
        d = p_hull - c; d[2] = 0; dl = np.linalg.norm(d) + 1e-9
        th = u * math.pi; dirc = np.array([side * math.sin(th), math.cos(th), 0])
        p_c = c + dirc * rr
        t = max(0.0, min(1.0, (y - y0) / 3.0))  # blend from the hull at the waist to the cone below
        p = p_hull * (1 - t) + p_c * t
        # never inside the hull
        if np.linalg.norm((p - c)[:2]) < dl: p = p_hull
        return p
    return place


def bodice(body, G, mat=0, off=0.35, ease_bust=0.7, ease_waist=0.35, collar_h=0.0):
    M = body.M; yw = M['nw']; yc = M['nc']
    T = Torso(body, off, lambda y: ease_bust if y < yc + 2 else ease_bust + (ease_waist - ease_bust) * min(1, (y - yc - 2) / max(yw - yc - 2, 1)))
    us = 0.5; ya = yc + 0.4
    nf = (0.15, 0.45); sf = (0.34, 2.1); nb = (0.86, -0.05); sb = (0.66, 1.4)
    arm_f = smooth([(us, ya), (0.44, ya - 1.0), (0.38, 6.5), (0.365, 4.3), sf], 4)
    arm_b = smooth([sb, (0.63, 4.3), (0.615, 6.5), (0.6, ya - 1.4), (us, ya)], 4)
    front = [nf, (0.06, 1.75), (0.0, 2.05)] + [(0.0, yw + 0.6), (0.25, yw + 0.75), (us, yw + 0.6), (us, ya)] + arm_f[::-1][1:-1] + [sf]
    front = [(0.0, 2.0), (0.0, yw + 0.6), (0.25, yw + 0.75), (us, yw + 0.6)] + arm_f[:-1] + [sf, nf, (0.11, 1.25), (0.045, 1.85)]
    back = [nb, sb] + arm_b[1:-1] + [(us, ya), (us, yw + 0.6), (0.75, yw + 0.5), (1.0, yw + 0.45), (1.0, -0.1)]
    for side in (1, -1):
        s = '%+d' % side
        G.add('bd_f' + s, T.to_in(front), T.placer(side), mat=mat)
        G.add('bd_b' + s, T.to_in(back), T.placer(side), mat=mat)
        G.seam('bd_f' + s, T.to_in([nf, sf]), 'bd_b' + s, T.to_in([nb, sb]))
        G.seam('bd_f' + s, T.to_in([(us, ya), (us, yw + 0.6)]), 'bd_b' + s, T.to_in([(us, ya), (us, yw + 0.6)]))
        sleeve(body, G, side, T, arm_f, arm_b, 'bd_v' + s, mat=mat, off=off, ease_b=2.8, cuff=max(M['wrist'] + 2.2, 8.0), length_adj=0.6, tagf='bd_f' + s, tagb='bd_b' + s)
    G.seam('bd_f+1', T.to_in([(0.0, 2.0), (0.0, yw + 0.6)]), 'bd_f-1', T.to_in([(0.0, 2.0), (0.0, yw + 0.6)]))
    G.seam('bd_b+1', T.to_in([(1.0, -0.1), (1.0, yw + 0.45)]), 'bd_b-1', T.to_in([(1.0, -0.1), (1.0, yw + 0.45)]))
    for y in np.linspace(3.0, yw - 0.5, 8): G.marks.append(('btn_dress', G.near('bd_f+1', 0.0, y), 0.42))
    G.bodice = dict(T=T, yw=yw, us=us)
    return T


def skirt(body, G, T, mat=0, off=0.6, hem_half=50.0, hip_ease=3.0, waist_gather=1.35, clear=1.6, gores=3, tag='sk', train=0.0):
    """gored walking skirt: smooth over the hips, flaring to the hem; left/right halves, CF and CB seams; sewn to the bodice waist"""
    M = body.M; yw = T.M['nw'] + 0.6; ys = (M['nape_z'] - M['seat_z']) / IN
    yh = (M['nape_z'] - (body.b('foot_l')[2] - 8.0 + clear * IN)) / IN
    wh = T.W(yw) * waist_gather if tag == 'ap' else T.W(yw)
    sh = float(np.interp(ys, T.ys, T.half)) + hip_ease
    half = lambda y: float(np.interp(y, [yw, ys, ys + 4, yh], [wh, sh, sh + 3.0, hem_half]))
    poly = [(0.0, yw), (0.5 * half(yw), yw), (1.0 * half(yw), yw)]
    ys_ = np.linspace(yw, yh, 12)
    right = [(half(y), y) for y in ys_]
    hem = [(half(yh) * t, yh + (train * t * t)) for t in np.linspace(1, 0, 9)]
    poly = [(0.0, yw), (half(yw) * 0.5, yw)] + right + hem[1:] + [(0.0, yh - 1.0), (0.0, (yw + yh) / 2)]
    poly = [(0.0, yw), (half(yw) * 0.5, yw)] + right + hem[1:-1] + [(0.0, yh), (0.0, (yw + yh) / 2)]
    # x is measured from CF: CF at x=0, CB at x=half(y)
    for side in (1, -1):
        s = '%+d' % side
        G.add(tag + s, poly, circle_placer(body, T, half, side, off, yw), mat=mat)
    G.seam(tag + '+1', [(0.0, yw), (0.0, yh)], tag + '-1', [(0.0, yw), (0.0, yh)])
    G.seam(tag + '+1', right, tag + '-1', right)
    return half, yw, yh


def apron(body, G, T, mat=8, off=1.3):
    """bib, waistband and gathered skirt of a parlourmaid's apron with shoulder straps"""
    M = body.M; yw = T.M['nw'] + 0.6
    yh = (M['nape_z'] - (body.b('calf_l')[2] - 6)) / IN
    hw = 0.30  # apron front covers about 0.3 of the half girth each side at the waist (gathered to it)
    # bib
    bib = [(0.0, 6.4), (0.17, 6.4), (0.19, yw - 0.6), (0.0, yw - 0.5)]
    for side in (1, -1):
        s = '%+d' % side
        G.add('ap_b' + s, T.to_in(bib), T.placer(side, off - T.off + 0.2), mat=mat)
        # waistband (front and round to the back)
        wb = [(0.0, yw - 0.5), (0.95, yw - 0.5), (0.95, yw + 0.9), (0.0, yw + 0.9)]
        G.add('ap_w' + s, T.to_in(wb), T.placer(side, 0.55), mat=mat)
        G.seam('ap_w' + s, T.to_in([(0.0, yw - 0.5), (0.2, yw - 0.5)]), 'ap_b' + s, T.to_in([(0.0, yw - 0.5), (0.19, yw - 0.6)]))
    G.seam('ap_b+1', T.to_in([(0.0, 6.4), (0.0, yw - 0.5)]), 'ap_b-1', T.to_in([(0.0, 5.6), (0.0, yw - 0.5)]))
    G.seam('ap_w+1', T.to_in([(0.0, yw - 0.5), (0.0, yw + 0.9)]), 'ap_w-1', T.to_in([(0.0, yw - 0.5), (0.0, yw + 0.9)]))
    # apron skirt: gathered into the waistband front
    W0 = T.W(yw); top = W0 * hw * 1.6; bot = W0 * hw * 2.1
    ask = [(0.0, yw + 0.9), (top, yw + 0.9), (bot, yh - 0.6), (bot * 0.6, yh), (0.0, yh)]
    half = lambda y: float(np.interp(y, [yw + 0.9, yh], [W0 * 1.2, W0 * 1.25 + (yh - yw) * 0.55]))
    for side in (1, -1):
        s = '%+d' % side
        G.add('ap_s' + s, ask, circle_placer(body, T, half, side, off + 0.6, yw + 0.9), mat=mat)
        G.seam('ap_s' + s, [(0.0, yw + 0.9), (top, yw + 0.9)], 'ap_w' + s, [(0.0, yw + 0.9), (W0 * hw, yw + 0.9)])
    G.seam('ap_s+1', [(0.0, yw + 0.9), (0.0, yh)], 'ap_s-1', [(0.0, yw + 0.9), (0.0, yh)])
    G.stiff = {'ap_w': 0.5, 'ap_b': 0.25}
