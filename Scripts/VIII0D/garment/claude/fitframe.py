import bpy, sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); import tlib
from refit_lib import world_co
bpy.ops.wm.open_mainfile(filepath=os.path.join(tlib.OUT, 'source_v9.blend'))
tlib.mute_rig_constraints(); a = tlib.arm(); a.data.pose_position = 'REST'
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
o = bpy.data.objects['Trousers']; e = o.evaluated_get(dg)
P = np.array([e.matrix_world @ v.co for v in e.to_mesh().vertices])
parts = json.load(open(os.path.join(tlib.ROOT, 'Saved/Blender/outfit9.json')))
T = np.array([p for p in parts if p[1] == 'Trousers'][0][2])
print('FIT shapes', P.shape, T.shape)
Q = P * [100, -100, 100]
d = T - Q; print('FIT offset mean', d.mean(0).round(3), 'std', d.std(0).round(3))
names = {p[1]: len(p[2]) for p in parts}
mine = {ob.name: len(ob.data.vertices) for ob in bpy.data.objects if ob.type == 'MESH'}
print('FIT missing in blend', [n for n in names if n not in mine][:20])
print('FIT vcount diff', [(n, names[n], mine[n]) for n in names if n in mine and names[n] != mine[n]][:20])
