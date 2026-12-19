import bpy
for o in bpy.data.objects:
    if o.type=='ARMATURE':
        a=o.data
        print('ARM',o.name,'bones',len(a.bones),'action',o.animation_data.action.name if o.animation_data and o.animation_data.action else None,'pose_pos',a.pose_position)
        print('  roots',[b.name for b in a.bones if not b.parent][:5],'sample',[b.name for b in a.bones][:40])
    if o.type=='EMPTY': print('EMPTY',o.name,'children',len(o.children))
for n in ['V6 | Redingote','Trousers','Waistcoat','Arthur skin','Bodice front L','Waistband']:
    o=bpy.data.objects.get(n)
    if not o: continue
    arm=[m.object.name for m in o.modifiers if m.type=='ARMATURE' and m.object]
    print('MESH',n,'armmod->',arm,'vgroups',[g.name for g in o.vertex_groups][:12], 'loc',tuple(round(x,3) for x in o.matrix_world.translation))
    for m in o.modifiers: print('   mod',m.type, getattr(m,'vertex_group',''), getattr(m,'invert_vertex_group',''))
print('frames',bpy.context.scene.frame_start,bpy.context.scene.frame_end,'cur',bpy.context.scene.frame_current)
print('actions',[ (a.name, tuple(a.frame_range)) for a in bpy.data.actions])
print('texts',[t.name for t in bpy.data.texts])
