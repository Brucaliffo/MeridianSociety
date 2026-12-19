import bpy, sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); import tlib
from refit_lib import world_co
OFF = np.array([0.17, 15.891, 2.429]); FLIP = np.array([100, -100, 100])
bpy.ops.wm.open_mainfile(filepath=os.path.join(tlib.OUT, 'tailor_v12.blend'))
A = {b.name: np.array(b.matrix_local) for b in tlib.arm().data.bones}
bpy.ops.wm.open_mainfile(filepath=os.path.join(tlib.OUT, 'tailor_v12b.blend'))
rig = tlib.arm(); W = np.array(rig.matrix_world); Wi = np.linalg.inv(W)
N = {b.name: np.array(b.matrix_local) for b in rig.data.bones}
S = {n: W @ N[n] @ np.linalg.inv(A[n]) @ Wi for n in N}
parts = json.load(open(os.path.join(tlib.OUT, 'claude12.json')))
for name in ['V6 | Redingote', 'Trousers', 'Waistcoat', 'Shirt']:
    p = [x for x in parts if x[1] == name][0]
    X = (np.array(p[2]) - OFF) / FLIP
    Y = np.zeros_like(X)
    for i, (x, w) in enumerate(zip(X, p[4])):
        h = np.append(x, 1)
        Y[i] = sum(wt * (S[b] @ h)[:3] for b, wt in w)
    R = world_co(bpy.data.objects[name])
    d = np.linalg.norm(Y - R, axis=1) * 1000
    print('RT', name, 'mean_mm', d.mean().round(2), 'p99', np.percentile(d, 99).round(1), 'max', d.max().round(1))
