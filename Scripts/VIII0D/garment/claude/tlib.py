"""Claude tailoring helpers: rendering and posing on Codex's V9 rig (copied, never edited in place)."""
import bpy, math, mathutils, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))
OUT = os.path.join(ROOT, 'Saved', 'ClaudeTailor')
ARM = 'root'

def arm():
    return bpy.data.objects[ARM]

def garment_objects():
    return [o for o in bpy.data.objects if o.type == 'MESH' and o.visible_get() and o.name != 'Arthur skin']

def natural_pose(drop=None, elbow=12):
    """Bring the arms down along the sides: rotate each upper arm so it points ~8° off vertical."""
    a = arm(); bpy.context.view_layer.objects.active = a
    a.data.pose_position = 'POSE'
    for pb in a.pose.bones:
        pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0)
    bpy.context.view_layer.update()
    M = a.matrix_world
    for s, sx in (('l', 1), ('r', -1)):
        pb = a.pose.bones['upperarm_' + s]
        h = M @ pb.head; t = M @ pb.tail
        cur = (t - h).normalized()
        want = mathutils.Vector((sx * math.sin(math.radians(8)), 0.02, -1)).normalized()
        q_world = cur.rotation_difference(want)
        # convert world rotation to bone-local
        bm = (M @ pb.bone.matrix_local).to_quaternion()
        pb.rotation_quaternion = bm.inverted() @ q_world @ bm
        bpy.context.view_layer.update()
        lb = a.pose.bones['lowerarm_' + s]
        lm = (M @ lb.matrix).to_quaternion()
        axis = (M @ lb.matrix).to_3x3() @ mathutils.Vector((1, 0, 0))
        # small natural elbow bend, forward
        qb = mathutils.Quaternion(mathutils.Vector((1, 0, 0)), 0)
        for ax in ((1,0,0),(0,0,1)):
            pass
    bpy.context.view_layer.update()
    return a

def setup_render(engine='BLENDER_WORKBENCH', res=(900, 1350)):
    sc = bpy.context.scene
    sc.render.engine = engine
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.film_transparent = False
    if engine == 'BLENDER_WORKBENCH':
        sh = sc.display.shading
        sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True
        sh.cavity_type = 'BOTH'; sh.show_specular_highlight = False
        sc.display.shading.show_shadows = False
    w = sc.world or bpy.data.worlds.new('W'); sc.world = w
    return sc

def camera(name='TailorCam'):
    cam = bpy.data.objects.get(name)
    if not cam:
        cd = bpy.data.cameras.new(name); cam = bpy.data.objects.new(name, cd); bpy.context.scene.collection.objects.link(cam)
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2.05
    bpy.context.scene.camera = cam
    return cam

def shoot(prefix, yaws=(0, 35, 90, 180), center=(0.0, 0.16, 0.93), dist=4.0, ortho=2.05, zoom=None):
    cam = camera(); cam.data.ortho_scale = zoom or ortho
    c = mathutils.Vector(center); files = []
    for y in yaws:
        r = math.radians(y)
        # front of character faces -Y in this file (check with yaw 0 image)
        cam.location = c + mathutils.Vector((dist * math.sin(r), -dist * math.cos(r), 0.05))
        d = c - cam.location
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        f = os.path.join(OUT, f'{prefix}_{y:03d}.png'); bpy.context.scene.render.filepath = f
        bpy.ops.render.render(write_still=True); files.append(f)
    return files

def mute_rig_constraints():
    for pb in arm().pose.bones:
        for c in pb.constraints: c.mute = True

def reset_pose():
    a = arm()
    for pb in a.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()

def aim(bone, child, want):
    a = arm(); bpy.context.view_layer.update()
    M = a.matrix_world; pb = a.pose.bones[bone]; cb = a.pose.bones[child]
    cur = ((M @ cb.head) - (M @ pb.head)).normalized()
    qw = cur.rotation_difference(want.normalized())
    Mb = (M @ pb.matrix).to_quaternion()
    pb.rotation_quaternion = (Mb.inverted() @ qw @ Mb) @ pb.rotation_quaternion
    bpy.context.view_layer.update()

def natural_standing():
    """Arms down along the sides, small elbow bend: Arthur's resting stance."""
    mute_rig_constraints(); reset_pose(); arm().data.pose_position = 'POSE'
    for s, sx in (('l', 1), ('r', -1)):
        aim('upperarm_' + s, 'lowerarm_' + s, mathutils.Vector((sx * 0.13, 0.03, -1)))
        aim('lowerarm_' + s, 'hand_' + s, mathutils.Vector((sx * 0.05, -0.22, -1)))
