# Blender: split a relayout FBX into two FBX files by object name, so each part can get its own skin-weight transfer in Unreal.
# Both files carry the same material slot list in the same order: the outfit asset matches the parts' materials by slot index.
# usage: blender -b --python split_fbx.py -- in.fbx out_a.fbx out_b.fbx Name1,Name2   (named objects -> out_b, the rest -> out_a)
import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=a[0])
names = a[3].split(',')
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
order = []
for o in meshes:
    for m in o.data.materials:
        if m and m.name not in [x.name for x in order]: order.append(m)
for o in meshes:
    old = [m.name if m else None for m in o.data.materials]
    idx = [[x.name for x in order].index(n) if n else 0 for n in old]
    mi = [idx[p.material_index] for p in o.data.polygons]
    o.data.materials.clear()
    for m in order: o.data.materials.append(m)
    for p, k in zip(o.data.polygons, mi): p.material_index = k
print('ORDER', [m.name for m in order])
# Unreal drops material slots no face uses: each part gets a pad of 0.5 mm triangles, one per material, hidden inside the pelvis
def pad(tag):
    vs, fs = [], []
    for k in range(len(order)):
        x = (k - 2) * 0.002; b = len(vs)
        vs += [(x, 0.0, 1.0), (x + 0.0005, 0.0, 1.0), (x, 0.0, 1.0005)]; fs.append((b, b + 1, b + 2))
    me = bpy.data.meshes.new('APad' + tag); me.from_pydata(vs, [], fs); me.update()
    for m in order: me.materials.append(m)
    for k, poly in enumerate(me.polygons): poly.material_index = k
    me.uv_layers.new(name='UVMap')
    ob = bpy.data.objects.new('APad' + tag, me); bpy.context.scene.collection.objects.link(ob); return ob
pads = [pad('A'), pad('B')]
for path, pick, pd in ((a[1], lambda o: o.name.split('.')[0] not in names, pads[0]), (a[2], lambda o: o.name.split('.')[0] in names, pads[1])):
    for o in bpy.context.scene.objects: o.select_set(o.type == 'MESH' and o not in pads and pick(o))
    pd.select_set(True)
    print('SPLIT', path, len(bpy.context.selected_objects))
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, mesh_smooth_type='FACE', add_leaf_bones=False, bake_anim=False)
