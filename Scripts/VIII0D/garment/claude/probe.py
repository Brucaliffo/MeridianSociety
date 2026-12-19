import bpy, sys, os
sys.path.insert(0, os.path.dirname(__file__)); import tlib
a = tlib.arm(); M = a.matrix_world
for n in ['pelvis','spine_05','neck_01','head','clavicle_l','upperarm_l','lowerarm_l','hand_l','thigh_l','calf_l','foot_l']:
    b = a.data.bones[n]; print('BONE', n, tuple(round(x,3) for x in M @ b.head_local), tuple(round(x,3) for x in M @ b.tail_local))
sk = bpy.data.objects['Arthur skin']
import numpy as np
dg = bpy.context.evaluated_depsgraph_get(); me = sk.evaluated_get(dg).to_mesh()
co = np.array([sk.matrix_world @ v.co for v in me.vertices]); print('SKIN bbox', co.min(0).round(3), co.max(0).round(3))
for n in ['V6 | Redingote','Trousers','Waistcoat']:
    o = bpy.data.objects[n]; me = o.evaluated_get(dg).to_mesh(); co = np.array([o.matrix_world @ v.co for v in me.vertices]); print('BBOX', n, co.min(0).round(3), co.max(0).round(3))
print('vis', len(tlib.garment_objects()))
tlib.setup_render(); tlib.shoot('v9_rest', yaws=(0, 90, 180))
