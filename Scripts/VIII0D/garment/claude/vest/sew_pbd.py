# Own sewing solver (position based): edge lengths come from the flat pattern, seams pull shut, the dress form pushes out.
import bpy, bmesh, os, sys, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUTD = os.path.abspath('Saved/ClaudeVest')
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUTD, 'vest_place.blend'))
vest = bpy.data.objects['Vest']; form = bpy.data.objects['DressForm']; me = vest.data
P = np.array([v.co for v in me.vertices]); n = len(P)
UV = np.zeros((n, 2)); uvl = me.uv_layers['Pattern']
for l in me.loops: UV[l.vertex_index] = uvl.data[l.index].uv
face_e = set(); 
for p in me.polygons:
    vs = list(p.vertices)
    for i in range(len(vs)): face_e.add(tuple(sorted((vs[i], vs[(i + 1) % len(vs)]))))
sew = np.array([tuple(e.vertices) for e in me.edges if tuple(sorted(e.vertices)) not in face_e])
E = np.array(sorted(face_e)); L0 = np.linalg.norm(UV[E[:, 0]] - UV[E[:, 1]], axis=1)
# bending: opposite vertices across each interior edge
from collections import defaultdict
ef = defaultdict(list)
for p in me.polygons:
    vs = list(p.vertices)
    for i in range(3): ef[tuple(sorted((vs[i], vs[(i + 1) % 3])))].append(vs[(i + 2) % 3])
Bn = np.array([v for v in ef.values() if len(v) == 2]); LB = np.linalg.norm(UV[Bn[:, 0]] - UV[Bn[:, 1]], axis=1)
fm = form.data; FV = [Vector(v.co) for v in fm.vertices]; bvh = BVHTree.FromPolygons(FV, [list(p.vertices) for p in fm.polygons])
cy = np.mean([v.y for v in FV]); TH = 0.0045
def solve(P, pairs, L, w):
    a, b = pairs[:, 0], pairs[:, 1]; d = P[b] - P[a]; l = np.linalg.norm(d, axis=1) + 1e-9
    c = (w * (1 - L / l) * 0.5)[:, None] * d
    D = np.zeros_like(P); cnt = np.zeros(len(P))
    np.add.at(D, a, c); np.add.at(D, b, -c); np.add.at(cnt, a, 1); np.add.at(cnt, b, 1)
    return P + 1.6 * D / np.maximum(cnt, 1)[:, None]
def collide(P):
    out = 0
    for i in range(len(P)):
        hit, nrm, _, _ = bvh.find_nearest(Vector(P[i]))
        if hit is None: continue
        nrm = np.array(nrm); r = np.array([P[i][0], P[i][1] - cy, 0])
        if nrm @ r < 0 and abs(nrm[2]) < 0.8: nrm = -nrm
        d = (P[i] - np.array(hit)) @ nrm
        if d < TH: P[i] = np.array(hit) + nrm * TH; out += 1
    return out
Prev = P.copy(); log = []
for it in range(220):
    seam_w = min(1.0, 0.15 + it / 80)
    g = 0.0 if it < 60 else 0.00015
    V = (P - Prev) * 0.6; Prev = P.copy(); P = P + V; P[:, 2] -= g
    for _ in range(30):
        P = solve(P, E, L0, 1.0)
        P = solve(P, Bn, LB, 0.08)
        P = solve(P, sew, np.zeros(len(sew)), seam_w)
    c = collide(P)
    if it % 40 == 0 or it == 219:
        gap = np.linalg.norm(P[sew[:, 0]] - P[sew[:, 1]], axis=1); st = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1) / L0
        log.append([it, round(gap.mean() * 1000, 1), round(gap.max() * 1000, 1), round(float(np.percentile(st, 99)), 3), round(float(st.min()), 3), c])
print('PBD', log)
for v, p in zip(me.vertices, P): v.co = Vector(p)
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); tm = {}
for i, j in sew:
    a, b = bm.verts[i], bm.verts[j]
    if a in tm or b in tm or a is b: continue
    b.co = (a.co + b.co) / 2; tm[a] = b
bmesh.ops.weld_verts(bm, targetmap=tm)
bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context='EDGES')
bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth = True
json.dump({'log': log, 'verts': len(me.vertices)}, open(os.path.join(OUTD, 'pbd_report.json'), 'w'))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUTD, 'vest_pbd.blend'))
