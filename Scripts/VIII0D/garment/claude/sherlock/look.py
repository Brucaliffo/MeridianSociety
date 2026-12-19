import bpy, os, sys, math, numpy as np
sys.path.insert(0, os.path.abspath('Scripts/VIII0D/garment/claude')); import tlib
from refit_lib import world_co
bpy.ops.wm.open_mainfile(filepath=os.path.join(tlib.OUT, 'tailor_v12b.blend'))
rig = tlib.arm(); tlib.mute_rig_constraints(); tlib.reset_pose()
body = bpy.data.objects['Arthur body (full)']
B = world_co(body); print('LK body', B.min(0).round(3), B.max(0).round(3))
for n in ['upperarm_l','lowerarm_l','hand_l','pelvis','neck_01','head','spine_05','thigh_l','calf_l','foot_l']:
    b = rig.data.bones[n]; print('LK bone', n, np.array(rig.matrix_world @ b.head_local).round(3))
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o != body: o.hide_render = True
body.hide_render = False
for m in body.modifiers: m.show_render = (m.type == 'ARMATURE')
bpy.ops.import_scene.gltf(filepath=os.path.abspath('Saved/ClaudeSherlock/src/source/Sherlock Holmes.glb'))
sh = [o for o in bpy.context.selected_objects if o.type == 'MESH']
for o in sh:
    if o.name.split('.')[0] in ('Hat', 'Cloak'): o.hide_render = True
    else: o.location.x += 0.8
tlib.setup_render() if False else None
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.color_type = 'TEXTURE'; sc.display.shading.light = 'STUDIO'
sc.render.resolution_x, sc.render.resolution_y = 1000, 1100
cam = bpy.data.objects.new('LC', bpy.data.cameras.new('LC')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2.0
for yaw in (0, 90):
    r = math.radians(yaw); c = (0.4, 0.1, 0.95)
    cam.location = (c[0] + 5 * math.sin(r), c[1] - 5 * math.cos(r), c[2]); cam.rotation_euler = (math.pi / 2, 0, r)
    sc.render.filepath = os.path.join(os.path.abspath('Saved/ClaudeSherlock'), 'look_%03d.png' % yaw); bpy.ops.render.render(write_still=True)
