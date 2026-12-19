import bpy, os, sys, math
sys.path.insert(0, os.path.abspath('Scripts/VIII0D/garment/claude')); import tlib
fn = sys.argv[sys.argv.index('--') + 1]; tag = sys.argv[sys.argv.index('--') + 2]
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('Saved/ClaudeSherlock/' + fn))
tlib.mute_rig_constraints(); tlib.reset_pose()
for o in bpy.data.objects:
    if o.type == 'MESH':
        o.hide_render = o.name == 'Arthur under outfit'
        for m in o.modifiers: m.show_render = m.type == 'ARMATURE'
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.color_type = 'TEXTURE'; sc.display.shading.light = 'STUDIO'
sc.render.resolution_x, sc.render.resolution_y = 700, 1100
cam = bpy.data.objects.new('VC', bpy.data.cameras.new('VC')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 1.75
for yaw in (0, 35, 90, 180):
    r = math.radians(yaw); c = (0, 0.14, 0.82)
    cam.location = (c[0] + 5 * math.sin(r), c[1] - 5 * math.cos(r), c[2]); cam.rotation_euler = (math.pi / 2, 0, r)
    sc.render.filepath = os.path.abspath('Saved/ClaudeSherlock/%s_%03d.png' % (tag, yaw)); bpy.ops.render.render(write_still=True)
