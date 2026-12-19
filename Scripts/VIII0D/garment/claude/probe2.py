import bpy, sys, os
sys.path.insert(0, os.path.dirname(__file__)); import tlib
a = tlib.arm(); a.data.pose_position = 'REST'; bpy.context.view_layer.update()
M=a.matrix_world
for n in ['upperarm_l','lowerarm_l','hand_l','thigh_l','calf_l','foot_l','upperarm_r']:
    b=a.data.bones[n]; c=[ch for ch in b.children if ch.name.startswith(('lowerarm','hand','calf','foot','ball'))]
    print('REST',n, tuple(round(x,3) for x in M@b.head_local), 'child', [(ch.name, tuple(round(x,3) for x in M@ch.head_local)) for ch in c])
tlib.setup_render(); tlib.shoot('v9_bind', yaws=(0, 90, 180))
