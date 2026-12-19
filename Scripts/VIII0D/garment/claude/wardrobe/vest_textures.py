# Procedural textures for Arthur's waistcoat (all generated here, no library textures).
#  - detail atlas (2048x4096) in the relayout UV space: height -> normal, plus a mask (R lining, G cavity/AO, B metal)
#  - tiling weave textures: wool twill (normal + albedo variation), silk satin lining (normal)
# Pattern coordinates are the ones in Saved/ClaudeWardrobe/marvelous/vest2_arthur.py: x from centre (mm), z body height (mm).
# usage: python -I vest_textures.py <outdir> <layout.json>
import sys, json, math
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

OUT, LAY = sys.argv[1], json.load(open(sys.argv[2]))
AW, AH = LAY['atlas']; W, H = 2048, 4096
PX = W / (AW * 1000.0)  # pixels per mm
Z0, EXT = 1056, 20

# ---- pattern outlines (keep in step with vest2_arthur.py) ----
FZ = [(-EXT, 1295), (-EXT, 975), (-EXT + 4, 930), (60, 960), (112, 978), (115, 1150), (126, 1262), (137, 1150), (140, 980),
      (196, 986), (252, 990), (232, 1150), (258, 1228), (240, 1268), (200, 1335), (172, 1405), (158, 1470), (152, 1522),
      (88, 1555), (70, 1490), (38, 1390)]
BZ = [(0, 984), (214, 992), (195, 1150), (218, 1230), (206, 1272), (182, 1370), (166, 1450), (158, 1528), (78, 1556),
      (38, 1540), (0, 1535), (6, 1300), (12, 1150)]
# which outline edges are seams (sunk) versus finished free edges (rolled, topstitched)
F_SEAMS = {(4, 5), (5, 6), (6, 7), (7, 8), (10, 11), (11, 12), (17, 18)}   # dart legs, side seam, shoulder
B_SEAMS = {(1, 2), (2, 3), (7, 8), (10, 11), (11, 12), (12, 0)}           # side, shoulder, centre back

def cell(name):
    du, dv = LAY['cells'][name]
    return du, dv

def to_px(name, x, z, mirror):
    du, dv = cell(name)
    u = ((-x if mirror else x) / 1000.0 + du) / AW
    v = ((z - Z0) / 1000.0 + dv) / AH
    return u * W, (1 - v) * H

def smooth_poly(P, n=8):
    # Catmull-Rom through the points so edges follow the curved pattern lines closely enough for stitching
    P = np.array(P, float); out = []
    for i in range(len(P)):
        p0, p1, p2, p3 = P[i - 1], P[i], P[(i + 1) % len(P)], P[(i + 2) % len(P)]
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    return np.array(out)

height = np.zeros((H, W), np.float32)
lining = Image.new('L', (W, H), 0)
inside = Image.new('L', (W, H), 0)
metal = Image.new('L', (W, H), 0)
seam_img = Image.new('L', (W, H), 0)
stitch = Image.new('L', (W, H), 0)
raised = Image.new('L', (W, H), 0)
slit = Image.new('L', (W, H), 0)

def poly_px(name, pts, mirror): return [to_px(name, x, z, mirror) for x, z in pts]

def dashed(draw, pts, dash=3.2, gap=1.6, width=0.9, val=255):
    # running stitch along a polyline of pixel points
    pts = np.array(pts, float); seg = np.diff(pts, axis=0); L = np.hypot(seg[:, 0], seg[:, 1])
    total = L.sum(); s = 0.0; period = (dash + gap) * PX
    cum = np.concatenate([[0], np.cumsum(L)])
    def at(d):
        i = min(np.searchsorted(cum, d, side='right') - 1, len(L) - 1)
        t = (d - cum[i]) / max(L[i], 1e-6); return pts[i] + seg[i] * t
    while s + dash * PX < total:
        a, b = at(s), at(s + dash * PX)
        draw.line([tuple(a), tuple(b)], fill=val, width=max(1, int(round(width * PX))))
        s += period

def offset_inward(name, P, mirror, d_mm):
    # offset a closed outline inward by d_mm using a distance field of the filled polygon (robust on concave shapes)
    return None

def panel(name, outline, seams, mirror, is_lining):
    pts = smooth_poly(outline, 10)
    pp = poly_px(name, pts, mirror)
    ImageDraw.Draw(inside).polygon(pp, fill=255)
    if is_lining: ImageDraw.Draw(lining).polygon(pp, fill=255)
    # seams sink, free edges get a rolled edge plus topstitching ~5 mm in
    n = len(outline); dS = ImageDraw.Draw(seam_img)
    for i in range(n):
        j = (i + 1) % n
        a = [p for p in smooth_poly(outline, 10)[i * 10:(i + 1) * 10 + 1]] if j else None
        seg = smooth_poly(outline, 10)[i * 10: i * 10 + 11] if i < n - 1 else np.vstack([smooth_poly(outline, 10)[i * 10:], smooth_poly(outline, 10)[:1]])
        spx = poly_px(name, seg, mirror)
        if (i, j) in seams: dS.line(spx, fill=255, width=max(2, int(1.2 * PX)))
    return pts

# ---------------- fronts ----------------
for name, mirror in (('VestFront_L', False), ('VestFront_R', True)):
    panel(name, FZ, F_SEAMS, mirror, False)
for name, mirror in (('VestBack_L', True), ('VestBack_R', False)):
    panel(name, BZ, B_SEAMS, mirror, True)

# exact panel coverage from the exported mesh UVs (the drafted outline above is only used for seam classification)
if len(sys.argv) > 3:
    inside = Image.new('L', (W, H), 0); lining = Image.new('L', (W, H), 0); di = ImageDraw.Draw(inside); dl = ImageDraw.Draw(lining)
    g = None; T_ = []
    for line in open(sys.argv[3]):
        if line.startswith('g '):
            n_ = line.split()[1]; g = n_.rsplit('_', 1)[0] if n_.split('_')[-1].isdigit() else n_
        elif line.startswith('vt '): T_.append([float(q) for q in line.split()[1:3]])
        elif line.startswith('f ') and g in LAY['cells']:
            du, dv = LAY['cells'][g]
            tri = [T_[int(c.split('/')[1]) - 1] for c in line.split()[1:]]
            pp = [((t[0] + du) / AW * W, (1 - (t[1] + dv) / AH) * H) for t in tri]
            di.polygon(pp, fill=255)
            if g.startswith('VestBack'): dl.polygon(pp, fill=255)
ins = np.array(inside, np.float32) / 255
dist_in = nd.distance_transform_edt(ins > 0.5) / PX        # mm to the nearest outline
# seams: the part of the exact mesh border that lies near a drafted seam line
border = (ins > 0.5) & ~nd.binary_erosion(ins > 0.5, iterations=2)
near_seam = nd.distance_transform_edt(np.array(seam_img) < 128) / PX < 11.0
seam_border = border & near_seam
seam_d = nd.distance_transform_edt(~seam_border) / PX         # mm to the nearest seam edge
free_edge = (dist_in < 12) & (seam_d > 4)

# rolled edge on free edges: fabric folds over itself, so the last 3 mm round off
height += np.where(free_edge, np.clip(dist_in / 3.0, 0, 1) ** 0.5 - 1, 0) * 0.9
# seams sink in a soft groove, the pressed allowances make a faint ridge beside it
height += np.where(ins > 0.5, -0.6 * np.exp(-(seam_d / 0.8) ** 2) + 0.3 * np.exp(-((seam_d - 3.5) / 1.8) ** 2), 0)

# topstitch 5 mm in from free edges, on the fronts only (backs are plain lining)
dst = ImageDraw.Draw(stitch)
ring = (np.abs(dist_in - 5.0) < 0.5 / PX + 0.35) & free_edge & (np.array(lining) == 0)
# convert the ring into dashes by modulating along an arc-length proxy: use a sawtooth of the pixel's angle along the edge
ys, xs = np.nonzero(ring)
gy, gx = np.gradient(nd.gaussian_filter(dist_in, 2))
tang = np.arctan2(gx[ys, xs], -gy[ys, xs])
phase = ((xs * np.cos(tang) + ys * np.sin(tang)) / PX) % 4.8
st = np.zeros((H, W), np.float32); st[ys[phase < 3.2], xs[phase < 3.2]] = 1
st = nd.gaussian_filter(st, 0.6) * 1.6
height += np.clip(st, 0, 1) * 0.55 - nd.gaussian_filter(np.clip(st, 0, 1), 2.0) * 0.25

# ---------------- welt pockets, watch pocket, buttonholes ----------------
def quad(name, mirror, x0, z0, x1, z1, h):
    return poly_px(name, [(x0, z0), (x1, z1), (x1, z1 + h), (x0, z0 + h)], mirror)
dR = ImageDraw.Draw(raised); dL = ImageDraw.Draw(slit)
welts = [('VestFront_L', False, 70, 1048, 196, 1060, 16), ('VestFront_R', True, 70, 1048, 196, 1060, 16), ('VestFront_L', False, 92, 1196, 172, 1204, 14)]
for name, m, x0, z0, x1, z1, h in welts:
    dR.polygon(quad(name, m, x0, z0, x1, z1, h), fill=255)
    a, b = to_px(name, x0, z0 + h, m), to_px(name, x1, z1 + h, m)
    dL.line([a, b], fill=255, width=max(2, int(1.0 * PX)))
    for xe, ze in ((x0 + 2, z0), (x1 - 2, z1)):   # bar tacks at the welt ends
        p, q = to_px(name, xe, ze, m), to_px(name, xe, ze + h, m)
        dst.line([p, q], fill=255, width=max(2, int(1.6 * PX)))
r = np.array(raised, np.float32) / 255
rd = nd.distance_transform_edt(r > 0.5) / PX
height = np.where(nd.binary_dilation(r > 0.5, iterations=4), 0, height)  # the welt is sewn on over the dart: nothing of the dart shows on it
height += np.where(r > 0.5, np.clip(rd / 1.5, 0, 1) * 1.1, 0)       # welt strip stands proud with a rounded edge
sl = nd.gaussian_filter(np.array(slit, np.float32) / 255, 0.8)
height -= sl * 1.6                                                    # pocket mouth

# keyhole buttonholes on the wearer's left front (buttons sit on the right front at x = 0)
bh = Image.new('L', (W, H), 0); dB = ImageDraw.Draw(bh)
for k in range(6):
    z = 1295 - (20 + 52 * k)
    c = to_px('VestFront_L', 0.0, z, False); e = to_px('VestFront_L', 17.0, z, False)
    rr = 1.9 * PX
    dB.line([c, e], fill=255, width=max(2, int(3.4 * PX)))
    dB.ellipse([c[0] - rr, c[1] - rr, c[0] + rr, c[1] + rr], fill=255)
bhm = np.array(bh, np.float32) / 255
bd = nd.distance_transform_edt(bhm > 0.5) / PX
purl = np.where(bhm > 0.5, np.exp(-((bd - 0.9) / 0.6) ** 2), 0)
height += purl * 0.9
cut = nd.distance_transform_edt(bhm > 0.5)
height -= np.where((bhm > 0.5) & (bd > 1.4), 1.2, 0)                  # the cut itself
stitch_extra = np.where(bhm > 0.5, (np.sin(np.indices((H, W))[1] / PX * 2 * math.pi / 0.7) > 0) * purl, 0)
height += stitch_extra * 0.25

# ---------------- back half-belt and buckle ----------------
for name, m in (('VestBack_L', True), ('VestBack_R', False)):
    dR.polygon(poly_px(name, [(8, 1128), (115, 1130), (115, 1158), (8, 1156)], m), fill=255)
belt = np.array(raised, np.float32) / 255 - r
belt = np.clip(belt, 0, 1)
bdd = nd.distance_transform_edt(belt > 0.5) / PX
height += np.where(belt > 0.5, np.clip(bdd / 1.0, 0, 1) * 1.6, 0)
ring2 = (np.abs(bdd - 2.5) < 0.45) & (belt > 0.5)
height += ring2 * 0.4
dM = ImageDraw.Draw(metal)
bx = poly_px('VestBack_R', [(6, 1120), (36, 1120), (36, 1166), (6, 1166)], False)
dM.polygon(bx, fill=255)
inner = poly_px('VestBack_R', [(11, 1126), (31, 1126), (31, 1160), (11, 1160)], False)
dM.polygon(inner, fill=0)
dM.line([to_px('VestBack_R', 8, 1143, False), to_px('VestBack_R', 30, 1143, False)], fill=255, width=max(2, int(2.2 * PX)))  # prong bar
mt = np.array(metal, np.float32) / 255
height += mt * 1.6

# ---------------- write detail maps ----------------
height = nd.gaussian_filter(height, 0.7)
gy, gx = np.gradient(height * (PX * 0.0 + 1.0))
strength = 2.2
nx, ny = -gx * strength, gy * strength
nz = np.ones_like(nx); l = np.sqrt(nx * nx + ny * ny + nz * nz)
N = np.stack([nx / l, ny / l, nz / l], -1)
Image.fromarray(((N * 0.5 + 0.5) * 255).astype(np.uint8)).save(OUT + '/T_Vest_Detail_N.png')
cav = np.clip(1.0 + (height - nd.gaussian_filter(height, 6)) * 0.55, 0.35, 1.0)
cav = np.where(ins > 0.5, cav, 1.0)
mask = np.stack([np.array(lining), (cav * 255).astype(np.uint8), np.array(metal)], -1)
Image.fromarray(mask.astype(np.uint8)).save(OUT + '/T_Vest_Mask.png')
Image.fromarray(((np.clip(height, -2, 2) + 2) / 4 * 255).astype(np.uint8)).save(OUT + '/debug_height.png')

# ---------------- tiling weave textures (1024, one tile = 8 mm) ----------------
T = 1024; yy, xx = np.indices((T, T)).astype(np.float32)
def tile_normal(h, s):
    gy, gx = np.gradient(h); nx, ny = -gx * s, gy * s; nz = np.ones_like(nx); l = np.sqrt(nx * nx + ny * ny + nz * nz)
    return Image.fromarray((np.stack([nx / l, ny / l, nz / l], -1) * 127.5 + 127.5).astype(np.uint8))
def wrapblur(a, s): return nd.gaussian_filter(a, s, mode='wrap')
rng = np.random.default_rng(1905)
# 2/2 twill, 32 threads per tile (8 mm) -> 0.25 mm per thread: diagonal ribs, wool fuzz and slub noise
nthr = 32; p = T / nthr
warp = np.floor(xx / p); weft = np.floor(yy / p)
up = ((warp + weft) % 4) < 2
fx = (xx % p) / p; fy = (yy % p) / p
yarn_w = np.sin(fx * math.pi) ** 0.6; yarn_f = np.sin(fy * math.pi) ** 0.6
h = np.where(up, yarn_w * (0.75 + 0.25 * np.sin(fy * math.pi)), yarn_f * (0.75 + 0.25 * np.sin(fx * math.pi)))
slub = wrapblur(rng.standard_normal((T, T)), 6); slub /= slub.std()
fuzz = wrapblur(rng.standard_normal((T, T)), 1.2); fuzz /= fuzz.std()
h = h + 0.10 * slub + 0.12 * fuzz
tile_normal(wrapblur(h, 1.0), 3.0).save(OUT + '/T_Wool_Twill_N.png')
alb = 0.86 + 0.08 * (h - h.mean()) / h.std() * 0.5 + 0.05 * slub + 0.03 * wrapblur(rng.standard_normal((T, T)), 25) / 0.02 * 0.002
mel = wrapblur(rng.random((T, T)), 0.8) > 0.62                     # a few lighter fibres for a heathered wool
alb = np.clip(alb + mel * 0.06, 0, 1)
Image.fromarray((alb * 255).astype(np.uint8)).save(OUT + '/T_Wool_Twill_A.png')
# satin: long floats along the warp, very fine
nthr = 96; p = T / nthr
warp = np.floor(xx / p); weft = np.floor(yy / p)
fl = ((warp * 3 + weft) % 8) == 0
hs = np.sin(((xx % p) / p) * math.pi) ** 0.4 * 0.6 + np.where(fl, 0.4 * np.sin(((yy % p) / p) * math.pi), 0)
tile_normal(wrapblur(hs, 0.6), 1.2).save(OUT + '/T_Satin_N.png')
print('textures written', OUT)
