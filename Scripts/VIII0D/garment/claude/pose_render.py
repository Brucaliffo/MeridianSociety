"""Render a tailor .blend in bind pose and in a natural standing pose (arms down). argv: blend prefix"""
import bpy, sys, os, math, mathutils
sys.path.insert(0, os.path.dirname(__file__)); import tlib
args = sys.argv[sys.argv.index('--') + 1:]; prefix = args[0]; mode = args[1] if len(args) > 1 else 'both'
a = tlib.arm()

for pb in a.pose.bones:
    for c in pb.constraints: c.mute = True   # Codex's rig copies a running clip from root.001
def reset():
    for pb in a.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0)
    bpy.context.view_layer.update()

def aim(bone, child, want):
    """rotate pose bone so that bone.head -> child.head points along world vector want"""
    bpy.context.view_layer.update()
    M = a.matrix_world; pb = a.pose.bones[bone]; cb = a.pose.bones[child]
    cur = ((M @ cb.head) - (M @ pb.head)).normalized()
    qw = cur.rotation_difference(want.normalized())
    Mb = (M @ pb.matrix).to_quaternion()
    pb.rotation_quaternion = (Mb.inverted() @ qw @ Mb) @ pb.rotation_quaternion
    bpy.context.view_layer.update()

def natural():
    reset(); a.data.pose_position = 'POSE'
    for s, sx in (('l', 1), ('r', -1)):
        aim('upperarm_' + s, 'lowerarm_' + s, mathutils.Vector((sx * 0.13, 0.03, -1)))
        aim('lowerarm_' + s, 'hand_' + s, mathutils.Vector((sx * 0.05, -0.22, -1)))
    # weight slightly on the right leg is not needed for a garment check: legs straight, feet as bound

tlib.setup_render()
body = bpy.data.objects.get('Arthur body (full)')
if body: body.hide_render = True
if mode in ('both', 'bind'):
    a.data.pose_position = 'REST'; bpy.context.view_layer.update()
    tlib.shoot(prefix + '_bind', yaws=(0, 90, 180))
if mode in ('both', 'pose'):
    natural()
    tlib.shoot(prefix + '_pose', yaws=(0, 35, 90, 180))
