import bpy, os, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath('Saved/ClaudeSherlock/src/source/Sherlock Holmes.glb'))
for o in bpy.data.objects:
    if o.type == 'MESH':
        M = np.array(o.matrix_world); co = np.array([M[:3,:3] @ v.co + M[:3,3] for v in o.data.vertices])
        print('SH', o.name, len(o.data.vertices), len(o.data.polygons), [m.name for m in o.data.materials], co.min(0).round(3), co.max(0).round(3), [m.type for m in o.modifiers], o.parent.name if o.parent else None)
    else: print('SH', o.type, o.name)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('Saved/ClaudeSherlock/sherlock_raw.blend'))
