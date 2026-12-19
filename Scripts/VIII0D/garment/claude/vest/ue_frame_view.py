# Debug view of the assembled outfit in UE frame (A-pose): claude12 parts kept by assemble_combo + vest.json, coloured by source.
import bpy, json, os, math
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
p = json.load(open('Saved/ClaudeTailor/claude12.json')); d = json.load(open('Saved/ClaudeVest/vest.json'))
def add(name, V, F, col):
    m = bpy.data.meshes.new(name); m.from_pydata([(x / 100, -y / 100, z / 100) for x, y, z in V], [], F); m.update()
    o = bpy.data.objects.new(name, m); sc.collection.objects.link(o); o.color = col
for mid, name, pos, faces, w, wear in p:
    if mid != 1 and min(pt[2] for pt in pos) < 30: continue
    if mid == 2 or name.startswith(('Watch chain', 'Buttonhole')): continue
    add(name, pos, faces, (0.2, 0.2, 0.8, 1) if mid == 0 else (0.9, 0.3, 0.2, 1) if mid in (3, 6) else (0.5, 0.5, 0.5, 1))
cols = {0: (0.1, 0.7, 0.2, 1), 2: (1, 1, 0, 1), 3: (1, 1, 0, 1), 4: (1, 1, 1, 1)}
for mi, c in cols.items():
    add('vest%d' % mi, d['pos'], [t for t, m in d['tris'] if m == mi], c)
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.color_type = 'OBJECT'; sc.render.resolution_x, sc.render.resolution_y = 700, 900
cam = bpy.data.objects.new('C', bpy.data.cameras.new('C')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = 0.8
cam.location = (0, -3, 1.25); cam.rotation_euler = (math.pi / 2, 0, 0)
sc.render.filepath = os.path.abspath('Saved/ClaudeVest/ueframe_front.png'); bpy.ops.render.render(write_still=True)
