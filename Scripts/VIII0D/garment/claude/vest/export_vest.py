# A-pose waistcoat -> Saved/ClaudeVest/vest.json in UE cm (same frame as outfit9), weights from the base outfit/body.
import bpy, bmesh, os, sys, json, numpy as np
sys.path.insert(0, os.path.abspath('Scripts/VIII0D/garment/claude'))
OUTD = os.path.abspath('Saved/ClaudeVest')
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUTD, 'vest_final.blend'))
sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
FLIP = np.array([100, -100, 100]); OFF = np.array([0.17, 15.891, 2.429])
src = bpy.data.objects['Arthur under outfit']; body = bpy.data.objects['Arthur body (full)']
# reload the untouched base shirt weights source (finish.py tucked its shape): use the body for arms + shirt for torso
parts = [('Vest', None), ('Vest trims', 0), ('Vest buttons', 2), ('Albert chain', 3)]
objs = []
for name, mat in parts:
    o = bpy.data.objects[name]; e = o.evaluated_get(dg); m = bpy.data.meshes.new_from_object(e)
    n = bpy.data.objects.new(name + ' X', m); sc.collection.objects.link(n); n.matrix_world = o.matrix_world
    objs.append(n)
# shirt front (bib) seen in the waistcoat opening: the tucked stand-in shirt, front only
sh = bpy.data.objects['Arthur under outfit']; m = sh.data.copy(); n = bpy.data.objects.new('Shirt front X', m); sc.collection.objects.link(n); n.matrix_world = sh.matrix_world
bm = bmesh.new(); bm.from_mesh(m); MWs = n.matrix_world
cyS = np.mean([(MWs @ v.co).y for v in bm.verts])
kill = []
for f in bm.faces:
    c = MWs @ f.calc_center_median()
    if not (c.y < cyS - 0.02 and abs(c.x) < 0.12 and c.z > 1.0 and c.z < 1.50): kill.append(f)
bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(m); bm.free()
m.materials.clear(); m.materials.append(bpy.data.materials['Shirt cotton'])
for g in list(n.vertex_groups): n.vertex_groups.remove(g)
objs.append(n)
for o in objs: o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
with bpy.context.temp_override(active_object=objs[0], selected_editable_objects=objs, selected_objects=objs):
    bpy.ops.object.join()
X = objs[0]
ID = {'Wool': 0, 'Silk lining': 1, 'Horn': 2, 'Gold': 3, 'Shirt cotton': 4}
slot = [ID[m.name] for m in X.data.materials]
for g in src.vertex_groups: X.vertex_groups.new(name=g.name)
dt = X.modifiers.new('DT', 'DATA_TRANSFER'); dt.object = src; dt.use_vert_data = True; dt.data_types_verts = {'VGROUP_WEIGHTS'}
dt.vert_mapping = 'POLYINTERP_NEAREST'; dt.layers_vgroup_select_src = 'ALL'; dt.layers_vgroup_select_dst = 'NAME'
with bpy.context.temp_override(object=X, active_object=X): bpy.ops.object.modifier_apply(modifier='DT')
bpy.context.view_layer.objects.active = X; X.select_set(True)
bpy.ops.object.mode_set(mode='WEIGHT_PAINT')
bpy.ops.object.vertex_group_smooth(group_select_mode='ALL', factor=0.5, repeat=4)
bpy.ops.object.mode_set(mode='OBJECT')
rig = bpy.data.objects['root']; bones = set(b.name for b in rig.data.bones)
me = X.data; me.calc_loop_triangles()
M = np.array(X.matrix_world); P = np.array([v.co for v in me.vertices]) @ M[:3, :3].T + M[:3, 3]
uvl = me.uv_layers.get('Pattern')
UV = np.zeros((len(P), 2))
if uvl:
    for l in me.loops: UV[l.vertex_index] = uvl.data[l.index].uv
W = []
for v in me.vertices:
    w = sorted([(X.vertex_groups[g.group].name, g.weight) for g in v.groups if g.weight > .003 and X.vertex_groups[g.group].name in bones], key=lambda t: -t[1])[:6]
    s = sum(x for _, x in w); W.append([(n, round(x / s, 4)) for n, x in w] if s > 0 else [('spine_03', 1.0)])
T = [[list(map(int, t.vertices)), slot[t.material_index]] for t in me.loop_triangles if t.area > 1e-12]
out = {'pos': (P * FLIP + OFF).round(4).tolist(), 'uv': UV.round(5).tolist(), 'tris': T, 'w': W}
json.dump(out, open(os.path.join(OUTD, 'vest.json'), 'w'), separators=(',', ':'))
print('VX', len(P), len(T), np.bincount([t[1] for t in T]).tolist(), sum(1 for w in W if w[0][0] == 'spine_03' and w[0][1] == 1.0))
