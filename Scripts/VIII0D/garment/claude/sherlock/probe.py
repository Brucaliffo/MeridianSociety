import bpy, os, sys, numpy as np
sys.path.insert(0, os.path.abspath('Scripts/VIII0D/garment/claude')); import tlib
from refit_lib import world_co
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath('Saved/ClaudeSherlock/src/source/Sherlock Holmes.glb'))
O = {o.name: world_co(o) for o in bpy.data.objects if o.type == 'MESH'}
T = O['Trousers']; J = O['Jacket']; S = O['Shirt']
def sec(P, z, sel=None, band=0.01):
    m = np.abs(P[:, 2] - z) < band
    if sel is not None: m &= sel(P)
    return P[m]
for z in np.arange(0.12, 1.2, 0.08):
    for s in (1, -1):
        q = sec(T, z, lambda P: P[:, 0] * s > 0.0)
        if len(q): print('PT leg', s, round(z, 2), q.mean(0).round(3), (q.max(0) - q.min(0)).round(3))
for z in np.arange(0.9, 1.75, 0.06):
    q = sec(J, z); print('PJ', round(z, 2), 'x', q[:, 0].min().round(3), q[:, 0].max().round(3), 'y', q[:, 1].min().round(3), q[:, 1].max().round(3)) if len(q) else None
    q = sec(S, z); print('PS', round(z, 2), 'x', q[:, 0].min().round(3), q[:, 0].max().round(3), 'y', q[:, 1].min().round(3), q[:, 1].max().round(3)) if len(q) else None
# crotch: lowest z where the trousers have material at x=0
for z in np.arange(0.6, 1.0, 0.02):
    q = T[(np.abs(T[:, 2] - z) < 0.01) & (np.abs(T[:, 0]) < 0.015)]
    if len(q): print('PCROTCH', round(z, 2), len(q)); break
