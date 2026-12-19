# Rigid accessories modelled directly on the body: shirt collars, cuffs, ties, buttons, shoes and boots, hats.
import math, numpy as np
import wlib
from wlib import IN, unit


def grid_mesh(nu, nv, fn, closed_u=False):
    """surface from fn(i/nu, j/nv) -> point; returns V, F, UV"""
    V = []; UV = []
    cu = nu if closed_u else nu + 1
    for j in range(nv + 1):
        for i in range(cu):
            V.append(fn(i / nu, j / nv)); UV.append((i / nu, j / nv))
    F = []
    for j in range(nv):
        for i in range(nu):
            a = j * cu + i; b = j * cu + (i + 1) % cu; c = (j + 1) * cu + (i + 1) % cu; d = (j + 1) * cu + i
            if not closed_u and i == nu: continue
            F += [[a, b, c], [a, c, d]]
    return np.array(V), F, np.array(UV)


def merge(parts):
    V = []; F = []; UV = []; M = []
    for (v, f, uv, m) in parts:
        o = len(V); V += list(v); F += [[i + o for i in t] for t in f]; UV += [list(uv[i]) for t in f for i in t]; M += [m] * len(f)
    return np.array(V), np.array(F), np.array(UV).reshape(-1, 3, 2), np.array(M)


def neck_frame(body):
    b = body.b; c0 = (b('neck_01') + b('neck_02')) / 2
    return c0


def standing_collar(body, mat=3, height=5.6, gap_deg=16, off=0.55, wings=True):
    """starched stand collar (with small wing tips) around the neck, front gap for the tie"""
    z0 = body.b('neck_01')[2] + 0.3
    def fn(u, v):
        z = z0 + v * height
        r = body.ring_z(min(z, body.b('neck_02')[2] + 2), ('torso',), off + 0.15 * v)
        th = math.radians(gap_deg / 2) + u * (2 * math.pi - math.radians(gap_deg))
        return r.walk(0.0, 1, r.s_at(th) - r.s_at(0)) + np.array([0, 0, z - r.origin[2]])
    V, F, UV = grid_mesh(64, 6, fn)
    parts = [(V, F, UV * [0.38, 0.056], mat)]
    if wings:
        for sgn in (1, -1):  # small folded-down wing tips
            def wfn(u, v, sgn=sgn):
                th = math.radians(gap_deg / 2 + u * 22) * sgn
                z = z0 + height - v * (2.2 - 1.6 * u)
                r = body.ring_z(z, ('torso',), off + 0.35)
                return r.at(r.s_at(th)) + np.array([0, 0, z - r.origin[2]])
            v, f, uv = grid_mesh(6, 4, wfn); parts.append((v, f, uv * 0.03, mat))
    return parts


def cuff(body, side, mat=3, length=6.5, off=0.9, reveal=1.6):
    sd = 'l' if side > 0 else 'r'; E = body.b('lowerarm_' + sd); Hd = body.b('hand_' + sd); t = unit(Hd - E)
    rw = body.M['wrist'] * IN / (2 * math.pi) + off
    def fn(u, v):
        p = Hd + t * (reveal - length * (1 - v)); ref = np.array([0, 0, -1.0]); a = unit(ref - (ref @ t) * t); w = np.cross(t, a)
        ang = u * 2 * math.pi; return p + (math.cos(ang) * a + math.sin(ang) * w) * (rw * (1.0 + 0.04 * v))
    V, F, UV = grid_mesh(40, 5, fn, closed_u=True)
    return [(V, F, UV * [0.24, 0.065], mat)]


def tie_four_in_hand(body, shirt_bvh, mat=4, collar_h=5.6, length_in=9.0):
    """knot in the collar gap and the blade lying on the shirt front down under the waistcoat"""
    z0 = body.b('neck_01')[2] + 0.3 + collar_h * 0.45
    r = body.ring_z(z0, ('torso',), 0.9); front = r.at(0.0)
    parts = []
    # knot: tapered rounded block
    def kfn(u, v):
        ang = u * 2 * math.pi; h = 1 - v
        wv = 1.7 * (0.45 + 0.55 * h); dv = 1.1 * (0.6 + 0.4 * h)
        return front + np.array([math.cos(ang) * wv, 0.4 + math.sin(ang) * dv * 0.6, (v - 0.5) * 3.0])
    V, F, UV = grid_mesh(20, 6, kfn, closed_u=True); parts.append((V, F, UV * 0.05, mat))
    # blade, conforming to the shirt
    from mathutils import Vector
    top = z0 - 1.4; nseg = 26
    def bfn(u, v):
        z = top - v * length_in * IN; wv = (1.7 + 2.4 * v) * (u - 0.5)
        q = np.array([wv, front[1] + 6, z])
        hit = shirt_bvh.ray_cast(Vector(q), Vector((0, -1, 0)), 20)
        if hit[0] is not None: return np.array(hit[0]) + np.array([0, 0.28, 0])
        return q - np.array([0, 6, 0])
    V, F, UV = grid_mesh(4, nseg, bfn); parts.append((V, F, UV * [0.08, 0.25], mat))
    return parts


def button(center, normal, radius=0.75, thick=0.28, mat=5, holes=True):
    n = unit(normal); a = unit(np.cross(n, [0, 0, 1.0]) if abs(n[2]) < 0.9 else np.cross(n, [1.0, 0, 0])); b = np.cross(n, a)
    def fn(u, v):
        ang = u * 2 * math.pi
        rr = radius * math.sin(v * math.pi * 0.5 + 0.0001) if v < 1 else radius
        prof = [(0.0, 1.0), (0.55, 0.92), (0.9, 0.8), (1.0, 0.45), (0.98, 0.0)]  # (radius, height) dome with rim
        t = v * (len(prof) - 1); i = min(int(t), len(prof) - 2); f = t - i
        pr = prof[i][0] * (1 - f) + prof[i + 1][0] * f; ph = prof[i][1] * (1 - f) + prof[i + 1][1] * f
        return center + n * (ph * thick) + (math.cos(ang) * a + math.sin(ang) * b) * pr * radius
    V, F, UV = grid_mesh(16, 4, fn, closed_u=True)
    return (V, F, UV * 0.02, mat)


def shoe(body, side, mat=6, sole_mat=7, boot_h=0.0, heel=2.4, toe_ext=1.6, puff=0.55):
    """last built from the foot: per-slice convex hull of the foot (plus ankle for boots), offset, with a sole and heel"""
    sd = 'l' if side > 0 else 'r'; b = body
    foot = b.b('foot_' + sd); ball = b.b('ball_' + sd)
    m = (b.V[:, 2] < foot[2] + 3.5 + boot_h) & (np.sign(b.V[:, 0]) == side) & (b.lab == 'leg_' + sd)
    P = b.V[m]
    fwd = unit(np.r_[(ball - foot)[:2], 0]); lat = np.cross([0, 0, 1.0], fwd)
    y = (P - foot) @ fwd; ymin, ymax = y.min() - 0.6, y.max() + toe_ext
    sole_z = P[:, 2].min() - 0.15
    ns = 48; nr = 28; rings = []
    for k in range(ns + 1):
        yy = ymin + (ymax - ymin) * (k / ns)
        sl = P[np.abs(y - yy) < (ymax - ymin) / ns * 1.2]
        if (len(sl) < 6 or yy > y.max()) and not rings: continue
        if len(sl) < 6 or yy > y.max():
            last = rings[-1]
            # toe: shrink the last ring toward a rounded tip
            f = (yy - y.max()) / max(toe_ext, 0.1) if yy > y.max() else 0
            c = last.mean(0); R = c + (last - c) * max(0.15, 1 - f * 0.85); R[:, 2] = np.maximum(R[:, 2], sole_z + 0.2)
            R = R + fwd * ((ymax - ymin) / ns)
            R[:, 2] = sole_z + (R[:, 2] - sole_z) * (1 - 0.35 * f)
            rings.append(R); continue
        Q = np.c_[(sl - foot) @ lat, sl[:, 2]]
        H = wlib.hull2d(Q)
        if len(H) < 3: rings.append(rings[-1] + fwd * ((ymax - ymin) / ns)); continue
        R2, L = wlib.resample_closed(H, nr)
        c = R2.mean(0); R2 = c + (R2 - c) * (1 + puff / max(np.linalg.norm(R2 - c, axis=1).mean(), 1))
        th = np.arctan2(R2[:, 1] - c[1], R2[:, 0] - c[0]); o = np.argsort(th); R2 = R2[o]
        R3 = np.array([foot + fwd * yy + lat * a + np.array([0, 0, zz - foot[2]]) for a, zz in R2])
        R3[:, 2] = np.maximum(R3[:, 2], sole_z)
        rings.append(R3)
    rings = np.array(rings); ns = len(rings) - 1
    V = rings.reshape(-1, 3); F = []
    for k in range(ns):
        for i in range(nr):
            a = k * nr + i; bq = k * nr + (i + 1) % nr; c = (k + 1) * nr + (i + 1) % nr; d = (k + 1) * nr + i
            F += [[a, bq, c], [a, c, d]]
    # cap the toe
    tip = len(V); V = np.vstack([V, rings[-1].mean(0)]); F += [[ns * nr + i, ns * nr + (i + 1) % nr, tip] for i in range(nr)]
    UV = np.c_[np.tile(np.arange(nr) / nr, ns + 1), np.repeat(np.arange(ns + 1) / ns, nr)]; UV = np.vstack([UV, [0.5, 1]]) * 0.25
    parts = [(V, F, UV, mat)]
    # sole slab under the whole print, heel block at the back
    outline = []
    for k in range(ns + 1):
        R = rings[k]; low = R[R[:, 2] < sole_z + 0.9]
        if len(low) < 2: low = R[np.argsort(R[:, 2])[:3]]
        l = (low - foot) @ lat; outline.append((foot + fwd * (ymin + (ymax - ymin) * k / ns), l.min() - 0.25, l.max() + 0.25))
    def slab(z0, z1, k0, k1, m):
        pts = []
        for (c, a, bb) in outline[k0:k1 + 1]: pts.append((c + lat * a, c + lat * bb))
        Vs = []; Fs = []
        for (p, q) in pts:
            for zz in (z0, z1): Vs += [np.r_[p[:2], zz], np.r_[q[:2], zz]]
        n = len(pts)
        for i in range(n - 1):
            a = i * 4; c = (i + 1) * 4
            for (x, yq) in ((0, 1), (1, 3), (3, 2), (2, 0)):
                Fs += [[a + x, a + yq, c + yq], [a + x, c + yq, c + x]]
        Fs += [[0, 1, 3], [0, 3, 2], [(n - 1) * 4, (n - 1) * 4 + 2, (n - 1) * 4 + 3], [(n - 1) * 4, (n - 1) * 4 + 3, (n - 1) * 4 + 1]]
        Vs = np.array(Vs); return (Vs, Fs, Vs[:, :2] * 0.01, m)
    floor = b.b('foot_' + sd)[2] - (foot[2] - sole_z)
    # the body cannot be lifted, so the sole is thin under the floor line and the heel rises around the foot's heel
    parts.append(slab(sole_z - 0.35, sole_z + 0.55, 0, ns, sole_mat))
    nheel = int(ns * 0.24)
    parts.append(slab(sole_z - 0.35, sole_z + heel * 0.6, 0, nheel, sole_mat))
    lift = 0.35
    return parts, dict(sole_z=sole_z, lift=lift)


def lathe(center, up, prof, nseg=48, mat=0, scale_xy=(1.0, 1.0), front=None):
    """surface of revolution; prof = [(r, h)], oval by scale_xy (x = side, y = front)"""
    up = unit(up); fr = unit(front if front is not None else np.array([0, 1.0, 0])); side = np.cross(fr, up)
    V = []; UV = []
    for j, (r, h) in enumerate(prof):
        for i in range(nseg):
            a = i / nseg * 2 * math.pi
            V.append(center + up * h + side * math.cos(a) * r * scale_xy[0] + fr * math.sin(a) * r * scale_xy[1]); UV.append((i / nseg, j / (len(prof) - 1)))
    F = []
    for j in range(len(prof) - 1):
        for i in range(nseg):
            a = j * nseg + i; b = j * nseg + (i + 1) % nseg; c = (j + 1) * nseg + (i + 1) % nseg; d = (j + 1) * nseg + i
            F += [[a, b, c], [a, c, d]]
    return (np.array(V), F, np.array(UV) * [0.6, 0.2], mat)


def head_fit(body):
    """head band level, its centre, and half axes (side, front) at the brow"""
    hd = body.b('head'); top = body.V[:, 2].max()
    z = top - 0.105 * (top - body.b('neck_01')[2]) * 2.2
    m = (np.abs(body.V[:, 2] - z) < 0.7) & (body.V[:, 2] > hd[2])
    P = body.V[m]; c = np.r_[(P[:, 0].max() + P[:, 0].min()) / 2, (P[:, 1].max() + P[:, 1].min()) / 2, z]
    return c, (P[:, 0].max() - P[:, 0].min()) / 2, (P[:, 1].max() - P[:, 1].min()) / 2, top


def coat_collar(body, coat_bvh, gorges, mat=0, off=2.2, fall=1.9, roll=0.5):
    """turn-down coat collar modelled on the finished coat: rolls over at the neck, falls onto the coat, ends at the gorges"""
    from mathutils import Vector
    nz = body.M['nape_z']
    ths = []
    for g in gorges:
        r = body.ring_z(g[2], ('torso',)); ths.append(abs(math.atan2(g[0] - r.c[0], g[1] - r.c[1])))
    thg = float(np.mean(ths)) + 0.06; gz = float(np.mean([g[2] for g in gorges]))
    def onto(p, axis_c):
        d = np.r_[axis_c[:2] - p[:2], 0]; d = d / (np.linalg.norm(d) + 1e-9)
        q = p - d * 6
        hit = coat_bvh.ray_cast(Vector(q), Vector(d), 14)
        return np.array(hit[0]) - d * 0.3 if hit[0] is not None else p
    def fn(u, v):
        th = thg + u * (2 * math.pi - 2 * thg)
        a = abs(((th + math.pi) % (2 * math.pi)) - math.pi)   # 0 front .. pi back
        f = max(0.0, min(1.0, (math.pi - a) / (math.pi - thg)))  # 0 at back, 1 at the gorge
        f = f * f * (3 - 2 * f)
        z_top = nz + roll * IN * (1 - f) + (gz + 1.4 - nz) * f * 0.85
        z_bot = nz - fall * IN * (1 - f) + (gz - nz) * f
        r_top = body.ring_z(z_top, ('torso',), off)
        top = r_top.at(r_top.s_at(th)); top[2] = z_top
        rb = body.ring_z(max(z_bot, gz - 2), ('torso',), off + 1.0)
        bot = onto(np.r_[rb.at(rb.s_at(th))[:2], z_bot], np.r_[rb.c, 0])
        # rolled profile: from the roll (top) bulging outward, down onto the coat
        p = top * (1 - v) + bot * v
        out = np.r_[p[:2] - r_top.c, 0]; out = out / (np.linalg.norm(out) + 1e-9)
        return p + out * math.sin(v * math.pi) * 0.45 + out * 0.15
    V, F, UV = grid_mesh(72, 6, fn)
    return [(V, F, UV * [0.5, 0.05], mat)]


def maid_cap(body, mat=8, r=4.6, frill=1.5):
    """goffered parlourmaid's cap sitting on the crown, tilted back"""
    c, ax, ay, top = head_fit(body)
    crown = np.array([c[0], c[1] + 1.5, top - 1.2])
    # find the head surface under the crown point
    h, n, _ = body.nearest(crown); up = unit(np.array([0, 0.55, 1.0]))
    base = np.array(h) + up * 0.25
    fr = np.array([0, 1.0, 0]); fr = unit(fr - (fr @ up) * up); side = np.cross(fr, up)
    V = []; UV = []; nseg = 96; rings = 9
    for j in range(rings + 1):
        t = j / rings; rr = r * t if t <= 0.6 else r * 0.6 + (r * 0.4 + frill) * (t - 0.6) / 0.4
        for i in range(nseg):
            a = i / nseg * 2 * math.pi
            hgt = 0.9 * (1 - t ** 2) if t <= 0.6 else -0.6 * (t - 0.6) / 0.4
            wav = 0.0 if t < 0.6 else 0.55 * ((t - 0.6) / 0.4) * math.sin(a * 24)
            p = base + up * (hgt + wav) + (side * math.cos(a) * 1.05 + fr * math.sin(a)) * rr
            # hug the head: never inside
            hh, nn, _ = body.nearest(p); d = (p - np.array(hh)) @ np.array(nn)
            if d < 0.25: p = p + np.array(nn) * (0.25 - d)
            V.append(p); UV.append((i / nseg, t))
    F = []
    for j in range(rings):
        for i in range(nseg):
            a = j * nseg + i; b = j * nseg + (i + 1) % nseg; cc = (j + 1) * nseg + (i + 1) % nseg; d = (j + 1) * nseg + i
            F += [[a, b, cc], [a, cc, d]]
    return [(np.array(V), F, np.array(UV) * 0.15, mat)]


def bow(center, normal, mat=8, w=7.0, tail=22.0):
    """apron bow at the back waist: two loops and two hanging tails"""
    n = unit(normal); up = np.array([0, 0, 1.0]); side = unit(np.cross(up, n))
    parts = []
    for sg in (1, -1):
        def lfn(u, v, sg=sg):
            a = u * 2 * math.pi; x = sg * (0.8 + (w / 2) * (1 - math.cos(a)) / 2 * 1.0)
            z = math.sin(a) * 2.2 * (0.3 + 0.7 * math.sin(math.pi * min(1, abs(x) / (w / 2 + 0.8))))
            return center + side * x + up * z + n * (0.6 + 0.8 * math.sin(a / 2)) + side * 0 + up * (v - 0.5) * 0.4
        v, f, uv = grid_mesh(24, 2, lfn); parts.append((v, f, uv * 0.1, mat))
        def tfn(u, v, sg=sg):
            return center + side * (sg * (0.6 + 1.6 * v) + (u - 0.5) * 3.4) - up * (v * tail) + n * (0.5 + 0.6 * math.sin(v * 3))
        v, f, uv = grid_mesh(3, 10, tfn); parts.append((v, f, uv * [0.05, 0.3], mat))
    def kfn(u, v):
        a = u * 2 * math.pi; return center + side * math.cos(a) * 1.0 + up * math.sin(a) * 1.6 + n * (0.9 + 0.3 * v)
    v, f, uv = grid_mesh(16, 1, kfn, closed_u=True); parts.append((v, f, uv * 0.05, mat))
    return parts
