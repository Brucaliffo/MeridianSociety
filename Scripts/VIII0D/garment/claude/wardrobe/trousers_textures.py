# Procedural detail textures for Arthur's dress trousers (trousers_arthur.py); no library textures.
#  - T_Trousers_Detail_N: seam grooves, pressed creases front and back, on-seam side pockets, fly, waistband seam, brace buttons
#  - T_Trousers_Mask: R unused (lining), G cavity, B unused (metal)
# Pattern coordinates as drafted: x outward from the centre line (front: +x = wearer's left; the left back is mirrored),
# z height from the floor; trousers_arthur.py places them at z - TZ. The weave itself comes from T_Wool_Twill_* (vest_textures.py).
# usage: python -I trousers_textures.py <outdir> <layout.json> <garment_thin.obj>
import sys, json
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
OUT, LAY, OBJ = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3]
G = LAY['extra']['Trousers']; AW, AH = G['atlas']; W, H = G['px']; CELLS = G['cells']
PX = W / (AW * 1000.0); TZ = 600
SX = {'TrouserFront_L': 1, 'TrouserFront_R': -1, 'TrouserBack_L': -1, 'TrouserBack_R': 1, 'Waistband': 1}
def to_px(name, x, z):
    du, dv = CELLS[name]
    zz = z if name == 'Waistband' else z - TZ
    return (SX[name] * x / 1000.0 + du) / AW * W, (1 - (zz / 1000.0 + dv) / AH) * H
def smooth(P, n=20):
    out = []
    for i in range(len(P) - 1):
        a, b = np.array(P[i], float), np.array(P[i + 1], float)
        for t in np.linspace(0, 1, n, endpoint=False): out.append(tuple(a + (b - a) * t))
    out.append(P[-1]); return out
cov = Image.new('L', (W, H), 0); dc = ImageDraw.Draw(cov); g = None; T_ = []
for line in open(OBJ):
    if line.startswith('g '):
        n_ = line.split()[1]; g = n_.rsplit('_', 1)[0] if n_.split('_')[-1].isdigit() else n_
    elif line.startswith('vt '): T_.append([float(q) for q in line.split()[1:3]])
    elif line.startswith('f ') and g in CELLS:
        du, dv = CELLS[g]
        tri = [T_[int(c.split('/')[1]) - 1] for c in line.split()[1:]]
        dc.polygon([((t[0] + du) / AW * W, (1 - (t[1] + dv) / AH) * H) for t in tri], fill=255)
ins = np.array(cov, np.float32) / 255 > 0.5
print('coverage px', int(ins.sum()))
groove = Image.new('L', (W, H), 0); dg = ImageDraw.Draw(groove)
stitch = Image.new('L', (W, H), 0); ds = ImageDraw.Draw(stitch)
crease = Image.new('L', (W, H), 0); dk = ImageDraw.Draw(crease)
btn = Image.new('L', (W, H), 0); db = ImageDraw.Draw(btn)
def line(d, name, P, width, n=20): d.line([to_px(name, x, z) for x, z in smooth(P, n)], fill=255, width=max(1, int(width * PX)))
def dashed(name, P, width=0.8):
    pts = [to_px(name, x, z) for x, z in smooth(P, 60)]
    for i in range(0, len(pts) - 1, 2): ds.line([pts[i], pts[i + 1]], fill=255, width=max(1, int(width * PX)))
# outlines (as drafted) of the seamed edges: a soft groove along each, so the welded seams read as seams
FRONT = {'side': [(22, 172), (240, 172), (245, 480), (234, 800), (228, 950), (222, 1060), (205, 1150)][1:],
         'inseam': [(-48, 848), (-15, 700), (25, 480), (22, 172)], 'cf': [(0, 1150), (0, 950), (-4, 880), (-48, 848)]}
BACK = {'side': [(260, 115), (255, 480), (262, 800), (258, 950), (250, 1060), (232, 1140)],
        'inseam': [(-122, 822), (-40, 680), (15, 480), (10, 115)], 'cb': [(25, 1185), (0, 950), (-20, 843), (-122, 822)]}
for side in ('L', 'R'):
    f, b = 'TrouserFront_' + side, 'TrouserBack_' + side
    for name, D in ((f, FRONT), (b, BACK)):
        for P in D.values(): line(dg, name, P, 2.0)
    # pressed crease: a sharp fold down the middle of the leg, front from the waist pleat line, back up to the seat
    line(dk, f, [(131, 172), (135, 480), (128, 800), (112, 1000)], 1.2)
    line(dk, b, [(135, 115), (135, 480), (145, 760), (160, 870)], 1.2)
    # on-seam side pocket: topstitch 6 mm inside the front side seam, bar tacks at both ends
    dashed(f, [(222 - 6, 1120), (226 - 6, 1060), (228 - 6, 980)])
    for z in (1120, 980): line(ds, f, [(208, z), (226, z)], 1.6, 2)
# fly on the wearer's left front: J-shaped topstitch 35 mm from the centre front, finishing at the crotch
dashed('TrouserFront_L', [(35, 1150), (35, 980), (28, 950), (0, 935)])
# waistband: seam to the trousers along its lower edge, topstitch just above; six brace buttons
WF, WB, WH = 195, 210, 40
line(dg, 'Waistband', [(-WF - WB, 1), (WF + WB, 1)], 2.0, 4)
dashed('Waistband', [(-WF - WB, 4), (WF + WB, 4)])
for x in (-150, -70, 70, 150, -(WF + WB - 45), WF + WB - 45):
    cx, cy = to_px('Waistband', x, 22); rp = 7 * PX
    db.ellipse([cx - rp, cy - rp, cx + rp, cy + rp], fill=255)
bt = np.array(btn, np.float32) / 255
dome = nd.distance_transform_edt(bt > 0.5) / PX
height = np.zeros((H, W), np.float32)
height -= nd.gaussian_filter(np.array(groove, np.float32) / 255, 0.6 * PX) * 1.0
height += nd.gaussian_filter(np.array(crease, np.float32) / 255, 0.7 * PX) * 1.4
s_ = nd.gaussian_filter(np.array(stitch, np.float32) / 255, 0.35 * PX)
height += s_ * 0.5 - nd.gaussian_filter(s_, 1.5 * PX) * 0.3
height += np.where(bt > 0.5, 1.0 + np.sqrt(np.clip(dome / 3.0, 0, 1)) * 0.8, 0)
height = np.where(ins, height, 0)
height = nd.gaussian_filter(height, 0.6)
gy, gx = np.gradient(height); s = 2.0
nx, ny = -gx * s, gy * s; nz = np.ones_like(nx); l = np.sqrt(nx * nx + ny * ny + nz * nz)
Image.fromarray(((np.stack([nx / l, ny / l, nz / l], -1) * 0.5 + 0.5) * 255).astype(np.uint8)).save(OUT + '/T_Trousers_Detail_N.png')
cav = np.clip(1.0 + (height - nd.gaussian_filter(height, 5)) * 0.6, 0.4, 1.0); cav = np.where(ins, cav, 1.0)
z8 = np.zeros((H, W), np.uint8)
Image.fromarray(np.stack([z8, (cav * 255).astype(np.uint8), z8], -1)).save(OUT + '/T_Trousers_Mask.png')
print('trousers textures written', OUT)
