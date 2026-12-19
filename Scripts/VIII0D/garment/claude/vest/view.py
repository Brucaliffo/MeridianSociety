import bpy, os, sys, math
fn = sys.argv[sys.argv.index('--') + 1]; tag = sys.argv[sys.argv.index('--') + 2]
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('Saved/ClaudeVest/' + fn))
for o in bpy.data.objects:
    if o.type == 'MESH': o.hide_render = o.name not in ('Vest', 'DressForm', 'Arms', 'Vest final', 'Vest buttons', 'Vest trims')
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'OBJECT'
for o in bpy.data.objects:
    if o.name == 'DressForm': o.color = (0.75, 0.72, 0.68, 1)
    elif o.name == 'Arms': o.color = (0.8, 0.7, 0.62, 1)
    elif o.type == 'MESH': o.color = (0.35, 0.36, 0.40, 1)
sc.render.resolution_x, sc.render.resolution_y = 600, 700
cam = bpy.data.objects.new('VC', bpy.data.cameras.new('VC')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 0.85
for yaw in (0, 40, 90, 180):
    r = math.radians(yaw); c = (0, 0.15, 1.22)
    cam.location = (c[0] + 4 * math.sin(r), c[1] - 4 * math.cos(r), c[2]); cam.rotation_euler = (math.pi / 2, 0, r)
    sc.render.filepath = os.path.abspath('Saved/ClaudeVest/%s_%03d.png' % (tag, yaw)); bpy.ops.render.render(write_still=True)
