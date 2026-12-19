import bpy, os, sys, numpy as np, math
sys.path.insert(0, os.path.abspath('Scripts/VIII0D/garment/claude')); import tlib
from refit_lib import world_co
bpy.ops.wm.open_mainfile(filepath=os.path.join(tlib.OUT, 'tailor_v12b.blend'))
rig = tlib.arm(); tlib.mute_rig_constraints(); tlib.reset_pose()
U = world_co(bpy.data.objects['Arthur under outfit']); B = world_co(bpy.data.objects['Arthur body (full)'])
S = world_co(bpy.data.objects['Shirt']); Wc = world_co(bpy.data.objects['Waistcoat'])
bone = {b.name: np.array(rig.matrix_world @ b.head_local) for b in rig.data.bones}
for n in ['pelvis','spine_01','spine_02','spine_03','spine_04','spine_05','neck_01','clavicle_l','upperarm_l']: print('MB', n, bone[n].round(3))
def girth(P, z, band=0.006, xmax=0.2):
    q = P[(np.abs(P[:, 2] - z) < band) & (np.abs(P[:, 0]) < xmax)][:, :2]
    if len(q) < 8: return None
    c = q.mean(0); a = np.arctan2(q[:, 1] - c[1], q[:, 0] - c[0]); r = np.hypot(*(q - c).T)
    bins = np.linspace(-math.pi, math.pi, 73); rr = []
    for i in range(72):
        m = (a >= bins[i]) & (a < bins[i + 1]); rr.append(r[m].max() if m.any() else np.nan)
    rr = np.array(rr); rr = np.where(np.isnan(rr), np.nanmean(rr), rr)
    pts = np.c_[np.cos(bins[:-1] + .0436) * rr, np.sin(bins[:-1] + .0436) * rr]
    return np.linalg.norm(np.diff(np.vstack([pts, pts[:1]]), axis=0), axis=1).sum(), c, q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max()
for z in np.arange(0.95, 1.52, 0.04):
    for tag, P in (('U', U), ('W', Wc), ('S', S)):
        g = girth(P, z)
        if g: print('MG', tag, round(z, 2), 'girth_cm', round(g[0] * 100, 1), 'x', round(g[2], 3), round(g[3], 3), 'y', round(g[4], 3), round(g[5], 3))
print('MZ under', U[:, 2].min().round(3), U[:, 2].max().round(3), 'waistcoat', Wc[:, 2].min().round(3), Wc[:, 2].max().round(3))
