# Export tailor_v12b (natural-pose bind) to the outfit9.json layout, re-posed to the MetaHuman A-pose bind.
import bpy, sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); import tlib
from refit_lib import bvh_from, tris_of
from mathutils import Vector
OFF = np.array([0.17, 15.891, 2.429]); FLIP = np.array([100, -100, 100])
parts9 = json.load(open(os.path.join(tlib.ROOT, 'Saved/Blender/outfit9.json')))
keep = {p[1]: p for p in parts9}
bpy.ops.wm.open_mainfile(filepath=os.path.join(tlib.OUT, 'tailor_v12.blend'))
A = {b.name: b.matrix_local.copy() for b in tlib.arm().data.bones}
bpy.ops.wm.open_mainfile(filepath=os.path.join(tlib.OUT, sys.argv[sys.argv.index('--') + 1]))
rig = tlib.arm(); tlib.mute_rig_constraints(); tlib.reset_pose(); rig.data.pose_position = 'POSE'
def order(b):
    yield b
    for c in b.children: yield from order(c)
for root in [b for b in rig.pose.bones if b.parent is None]:
    for pb in order(root):
        pb.matrix = A[pb.name]; bpy.context.view_layer.update()
muted = []
for o in bpy.data.objects:
    if o.type == 'MESH':
        for m in o.modifiers:
            if m.type != 'ARMATURE' and m.show_viewport: m.show_viewport = False; muted.append(m)
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
def posed(o):
    e = o.evaluated_get(dg); me = e.to_mesh(); M = np.array(e.matrix_world)
    co = np.empty(3 * len(me.vertices), np.float32); me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; e.to_mesh_clear(); return co
body = bpy.data.objects['Arthur body (full)']; outfit = bpy.data.objects['Arthur under outfit']
names = [n for n in keep if n in bpy.data.objects] + ['Cut binding']
parts = []; total = 0
for name in names:
    o = bpy.data.objects[name]; d = o.data
    p = posed(o) * FLIP + OFF
    if name in keep and len(keep[name][2]) == len(p): mid, wear = keep[name][0], keep[name][5]
    else:
        mid = 6 if name == 'Cut binding' else keep[name][0]
        src = np.array(keep[name][2]) if name in keep else None
        if src is not None and len(src):
            from mathutils.kdtree import KDTree
            kd = KDTree(len(src)); [kd.insert(v, i) for i, v in enumerate(src)]; kd.balance()
            wear = [keep[name][5][kd.find(v)[1]] for v in p]
        else: wear = [[0, 0, 0]] * len(p)
    weights = []
    for v in d.vertices:
        w = sorted([(o.vertex_groups[g.group].name, g.weight) for g in v.groups if g.weight > .002 and o.vertex_groups[g.group].name in rig.data.bones], key=lambda t: -t[1])[:6]
        s = sum(x for _, x in w)
        weights.append([(n, x / s) for n, x in w] if s > 0 else [('pelvis', 1.0)])
    d.calc_loop_triangles()
    faces = [list(map(int, t.vertices)) for t in d.loop_triangles if t.area > 1e-10]
    if not faces: continue
    total += len(faces)
    parts.append([mid, name, p.round(5).tolist(), faces, weights, wear])
print('EXP parts', len(parts), 'tris', total)
# penetration check of the coat against body + base outfit in the A-pose
C = [x for x in parts if x[1] == 'V6 | Redingote'][0]
for ref in (body, outfit):
    Pr = posed(ref) * FLIP + OFF
    bv = bvh_from(Pr, tris_of(ref)); inside = 0
    for q in C[2]:
        loc, nrm, fi, dist = bv.find_nearest(Vector(q), 2.0)
        if loc is not None and (Vector(q) - loc).dot(nrm) < 0: inside += 1
    print('EXP coat inside', ref.name, inside)
out = os.path.join(tlib.OUT, sys.argv[sys.argv.index('--') + 2])
json.dump(parts, open(out, 'w'), separators=(',', ':')); print('EXP saved', out)
