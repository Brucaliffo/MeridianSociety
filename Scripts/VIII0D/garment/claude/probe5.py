import bpy, numpy as np, sys
for f in ['V7Body','V7Base']:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=f'Saved/Blender/{f}.fbx')
    for o in bpy.data.objects:
        if o.type=='MESH':
            co=np.array([o.matrix_world@v.co for v in o.data.vertices])
            print('FBX',f,o.name,'v',len(co),'vg',len(o.vertex_groups),'bb',co.min(0).round(3),co.max(0).round(3),'parent',o.parent.name if o.parent else None)
        elif o.type=='ARMATURE': print('FBX',f,'ARM',o.name,len(o.data.bones))
