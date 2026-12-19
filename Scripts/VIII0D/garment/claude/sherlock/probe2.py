import bpy, os, sys, numpy as np
sys.path.insert(0, os.path.abspath('Scripts/VIII0D/garment/claude')); import tlib
from refit_lib import world_co
bpy.ops.wm.open_mainfile(filepath=os.path.join(tlib.OUT, 'tailor_v12b.blend'))
A = {n: world_co(bpy.data.objects[n]) for n in ('V6 | Redingote', 'Trousers', 'Shirt', 'Waistcoat')}
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath('Saved/ClaudeSherlock/src/source/Sherlock Holmes.glb'))
S = {o.name: world_co(o) for o in bpy.data.objects if o.type == 'MESH'}
def clusters(P, z, band=0.006):
    q = P[(np.abs(P[:, 2] - z) < band) & (P[:, 0] > 0)]
    if not len(q): return []
    q = q[np.argsort(q[:, 0])]; out = []; start = 0
    for i in range(1, len(q) + 1):
        if i == len(q) or q[i, 0] - q[i - 1, 0] > 0.008:
            c = q[start:i]; out.append('[%.3f..%.3f y %.3f..%.3f]' % (c[:, 0].min(), c[:, 0].max(), c[:, 1].min(), c[:, 1].max())); start = i
    return out
for tag, J, T in (('S', S['Jacket'], S['Trousers']), ('A', A['V6 | Redingote'], A['Trousers'])):
    for z in np.arange(0.84, 1.75, 0.04): print('P2', tag, 'J', round(z, 2), ' '.join(clusters(J, z)))
    for z in np.arange(0.5, 1.25, 0.04): print('P2', tag, 'T', round(z, 2), ' '.join(clusters(T, z)))
