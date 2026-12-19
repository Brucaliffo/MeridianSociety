# Blender: take a Marvelous FBX and replace one garment object with the same object from another export (e.g. keep the
# trousers the user fixed by hand in Marvelous while the shirt and waistcoat are re-simulated).
# usage: blender -b --python md_swap_part.py -- base.fbx donor.fbx out.fbx Trousers
import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]
base, donor, out, names = a[0], a[1], a[2], a[3].split(',')   # names: object name prefixes, e.g. Trouser,Waistband
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=base)
for o in list(bpy.context.scene.objects):
    if o.type == 'MESH' and any(o.name.startswith(n) for n in names): bpy.data.objects.remove(o)
keep = set(bpy.context.scene.objects)
bpy.ops.import_scene.fbx(filepath=donor)
for o in bpy.context.scene.objects:      # keep world placement when the donor's parents are removed
    if o not in keep and o.parent: mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
for o in list(bpy.context.scene.objects):
    if o in keep: continue
    if o.type == 'MESH' and any(o.name.startswith(n) for n in names): o.name = o.name.split('.')[0]; continue
    bpy.data.objects.remove(o)
print('SWAP', sorted(o.name for o in bpy.context.scene.objects))
bpy.ops.export_scene.fbx(filepath=out, use_selection=False, apply_scale_options='FBX_SCALE_NONE', bake_anim=False)
