# Procedural textures for the shirt front (dickey) under Arthur's waistcoat; no library textures.
#  - detail atlas 1536x1024 (shirt_atlas 0.6 x 0.4 m in layout.json): collar-band seam, placket, studs -> normal;
#    mask R unused, G cavity, B studs
#  - T_Poplin_N: plain-weave cotton tile (one tile = 4 mm)
# Coordinates as in vest2_arthur.py (SF / SB): x from centre front (mm), z body height (mm).
# usage: python -I shirt_textures.py <outdir> <layout.json> <garment_thin.obj>
import sys, json, math
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
OUT, LAY, OBJ = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3]
AW, AH = LAY['shirt_atlas']; W, H = LAY.get('shirt_px', [1536, 1024])
PX = W / (AW * 1000.0); Z0 = 1056
def to_px(name, x, z):
    du, dv = LAY['shirt_cells'][name]
    zz = z if name.startswith(('Sleeve', 'Cuff')) else z - Z0  # sleeves and cuffs are in their own flat coordinates
    return (x / 1000.0 + du) / AW * W, (1 - (zz / 1000.0 + dv) / AH) * H
def smooth(P, n=10):
    out = []
    for i in range(len(P) - 1):
        a, b = np.array(P[i], float), np.array(P[i + 1], float)
        for t in np.linspace(0, 1, n, endpoint=False): out.append(tuple(a + (b - a) * t))
    out.append(P[-1]); return out
# exact coverage from the exported mesh
cov = Image.new('L', (W, H), 0); dc = ImageDraw.Draw(cov); g = None; T_ = []
for line in open(OBJ):
    if line.startswith('g '):
        n_ = line.split()[1]; g = n_.rsplit('_', 1)[0] if n_.split('_')[-1].isdigit() else n_
    elif line.startswith('vt '): T_.append([float(q) for q in line.split()[1:3]])
    elif line.startswith('f ') and g in LAY['shirt_cells']:
        du, dv = LAY['shirt_cells'][g]
        tri = [T_[int(c.split('/')[1]) - 1] for c in line.split()[1:]]
        dc.polygon([((t[0] + du) / AW * W, (1 - (t[1] + dv) / AH) * H) for t in tri], fill=255)
ins = np.array(cov, np.float32) / 255 > 0.5
print('coverage px', int(ins.sum()))
groove = Image.new('L', (W, H), 0); dg = ImageDraw.Draw(groove)
stitch = Image.new('L', (W, H), 0); ds = ImageDraw.Draw(stitch)
ridge = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(ridge)
studs = Image.new('L', (W, H), 0); dst = ImageDraw.Draw(studs)
# collar band seam: where the band meets the shirt body (front dips to the throat, back sits straight)
def bez(p0, p1, p2, p3, n=24):
    return [tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b_ + 3 * (1 - t) * t * t * c + t ** 3 * d for a, b_, c, d in zip(p0, p1, p2, p3)) for t in np.linspace(0, 1, n)]
# front neckline: level at the centre (no point), rising to the neck point, as drafted in shirt_arthur.py
_h = bez((82, 1562), (72, 1528), (30, 1495), (0, 1494))
fneck = [(-x, z) for x, z in _h] + list(reversed(_h))[1:]
bneck = smooth([(-82, 1562), (-40, 1554), (0, 1544 if 'CollarBack' in LAY['shirt_cells'] else 1552), (40, 1554), (82, 1562)])
# the band may be its own piece (front and back): the seam groove and the lower topstitch go on the body, the rest on the band
BANDS = {'ShirtFront': 'CollarFront' if 'CollarFront' in LAY['shirt_cells'] else 'ShirtFront',
         'ShirtBack': 'CollarBack' if 'CollarBack' in LAY['shirt_cells'] else 'ShirtBack'}
for name, P in (('ShirtFront', fneck), ('ShirtBack', bneck)):
    band = BANDS[name]
    for on in {name, band}: dg.line([to_px(on, x, z) for x, z in P], fill=255, width=max(2, int(1.4 * PX)))
    for off in (3.0, -3.0):  # topstitch either side of the band seam
        on = band if off > 0 else name
        Q = [(x, z + off) for x, z in P]; pts = [to_px(on, x, z) for x, z in Q]
        for i in range(0, len(pts) - 1, 2): ds.line([pts[i], pts[i + 1]], fill=255, width=max(1, int(0.8 * PX)))
    # band top edge: topstitch 3 mm below the collar top
    top = smooth([(-72, 1594), (-40, 1548), (0, 1524), (40, 1548), (72, 1594)]) if name == 'ShirtFront' else smooth([(-72, 1594), (0, 1586), (72, 1594)])
    pts = [to_px(band, x, z - 3.5) for x, z in top]
    for i in range(0, len(pts) - 1, 2): ds.line([pts[i], pts[i + 1]], fill=255, width=max(1, int(0.8 * PX)))
# front placket: a raised box 34 mm wide down the centre front, its fold edge on the wearer's left, stitched 2 mm in
dr.polygon([to_px('ShirtFront', x, z) for x, z in ((-17, 1010), (17, 1010), (17, 1496), (-17, 1496))], fill=255)
for x in (-17, 17): dg.line([to_px('ShirtFront', x, 1010), to_px('ShirtFront', x, 1496)], fill=255, width=max(2, int(1.0 * PX)))
for x in (-14.5, 14.5):
    for z in np.arange(1012, 1494, 3.2): ds.line([to_px('ShirtFront', x, z), to_px('ShirtFront', x, z + 2.1)], fill=255, width=max(1, int(0.8 * PX)))
def dashed(name, P, width=0.8):
    pts = [to_px(name, x, z) for x, z in smooth(P, 40)]
    for i in range(0, len(pts) - 1, 2): ds.line([pts[i], pts[i + 1]], fill=255, width=max(1, int(width * PX)))
BUTTONS = []  # (name, x, z, r): small shirt buttons / cufflinks, drawn into the stud channel
if 'ShirtBack' in LAY['shirt_cells']:
    # back yoke seam across the shoulder blades, topstitched on the yoke side
    yoke = [(-215, 1440), (0, 1448), (215, 1440)]
    dg.line([to_px('ShirtBack', x, z) for x, z in smooth(yoke, 40)], fill=255, width=max(2, int(1.2 * PX)))
    dashed('ShirtBack', [(x, z + 3) for x, z in yoke])
for side, sx in (('L', 1), ('R', -1)):
    sl, cf = 'Sleeve_' + side, 'Cuff_' + side
    if sl in LAY['shirt_cells']:
        # sleeve placket on the back of the sleeve (opening above the cuff), boxed and topstitched, one small button
        px0 = 70 * sx
        dr.polygon([to_px(sl, x, z) for x, z in ((px0 - 9, 0), (px0 + 9, 0), (px0 + 9, 118), (px0, 128), (px0 - 9, 118))], fill=255)
        dg.line([to_px(sl, px0 - 9, 0), to_px(sl, px0 - 9, 118), to_px(sl, px0, 128), to_px(sl, px0 + 9, 118), to_px(sl, px0 + 9, 0)], fill=255, width=max(2, int(1.0 * PX)))
        dashed(sl, [(px0 + 6.5, 2), (px0 + 6.5, 116), (px0, 124), (px0 - 6.5, 116), (px0 - 6.5, 2)])
        BUTTONS.append((sl, px0, 70, 3.5))
    if cf in LAY['shirt_cells']:
        # double row of topstitch 4 mm from the cuff edges, seam groove where the cuff meets the sleeve, cufflink by the cuff seam
        dg.line([to_px(cf, -120, 64), to_px(cf, 120, 64)], fill=255, width=max(2, int(1.4 * PX)))
        for z in (4, 61): dashed(cf, [(-118, z), (118, z)])
        for x in (-116, 116): dashed(cf, [(x, 4), (x, 61)])
        BUTTONS.append((cf, 106 * sx, 33, 5.5))
# shirt studs (mother of pearl) down the placket and the collar stud at the throat
for name, x, z, r in BUTTONS:
    cx, cy = to_px(name, x, z); rp = r * PX
    dst.ellipse([cx - rp, cy - rp, cx + rp, cy + rp], fill=255)
for z, r in ((1509, 4.5), (1440, 5.0), (1380, 5.0), (1320, 5.0), (1260, 5.0)):   # first stud clear of the sheared cloth under the collar
    cx, cy = to_px(BANDS['ShirtFront'] if z > 1494 else 'ShirtFront', 0, z); rp = r * PX
    dst.ellipse([cx - rp, cy - rp, cx + rp, cy + rp], fill=255)
st = np.array(studs, np.float32) / 255
yy, xx = np.indices((H, W)).astype(np.float32)
dome = nd.distance_transform_edt(st > 0.5) / PX
height = np.zeros((H, W), np.float32)
height += np.clip(nd.gaussian_filter(np.array(ridge, np.float32) / 255, 0.8 * PX), 0, 1) * 0.5
height -= nd.gaussian_filter(np.array(groove, np.float32) / 255, 0.5 * PX) * 1.0
s_ = nd.gaussian_filter(np.array(stitch, np.float32) / 255, 0.3 * PX)
height += s_ * 0.5 - nd.gaussian_filter(s_, 1.5 * PX) * 0.3
height += np.where(st > 0.5, 1.2 + np.sqrt(np.clip(dome / 2.5, 0, 1)) * 0.8, 0)
height = np.where(ins, height, 0)
height = nd.gaussian_filter(height, 0.6)
gy, gx = np.gradient(height); s = 2.0
nx, ny = -gx * s, gy * s; nz = np.ones_like(nx); l = np.sqrt(nx * nx + ny * ny + nz * nz)
Image.fromarray(((np.stack([nx / l, ny / l, nz / l], -1) * 0.5 + 0.5) * 255).astype(np.uint8)).save(OUT + '/T_Shirt_Detail_N.png')
cav = np.clip(1.0 + (height - nd.gaussian_filter(height, 5)) * 0.6, 0.4, 1.0); cav = np.where(ins, cav, 1.0)
m = np.stack([np.zeros((H, W), np.uint8), (cav * 255).astype(np.uint8), (st * 255).astype(np.uint8)], -1)
Image.fromarray(m).save(OUT + '/T_Shirt_Mask.png')
# poplin: plain weave, fine warp, slightly heavier weft ribs; one tile = 4 mm with 40 warp threads
T = 1024; yy, xx = np.indices((T, T)).astype(np.float32); rng = np.random.default_rng(1905)
def wrapblur(a, s): return nd.gaussian_filter(a, s, mode='wrap')
pw, pf = T / 40, T / 28
wi, fi = np.floor(xx / pw), np.floor(yy / pf)
up = ((wi + fi) % 2) == 0
fx, fy = (xx % pw) / pw, (yy % pf) / pf
h = np.where(up, np.sin(fx * math.pi) ** 0.7 * (0.7 + 0.3 * np.sin(fy * math.pi)), np.sin(fy * math.pi) ** 0.7 * (0.7 + 0.3 * np.sin(fx * math.pi)))
h += 0.06 * wrapblur(rng.standard_normal((T, T)), 4) / 0.05
gy, gx = np.gradient(wrapblur(h, 1.0)); nx, ny = -gx * 2.0, gy * 2.0; nz = np.ones_like(nx); l = np.sqrt(nx * nx + ny * ny + nz * nz)
Image.fromarray((np.stack([nx / l, ny / l, nz / l], -1) * 127.5 + 127.5).astype(np.uint8)).save(OUT + '/T_Poplin_N.png')
print('shirt textures written', OUT)
