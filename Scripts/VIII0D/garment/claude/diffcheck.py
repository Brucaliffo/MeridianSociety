import bpy, sys, os, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); import tlib
from refit_lib import world_co, tris_of, bvh_from
from mathutils import Vector
def load(f):
    bpy.ops.wm.open_mainfile(filepath=f)
    return {o.name: world_co(o) for o in bpy.data.objects if o.type == 'MESH'}
A = load(os.path.join(tlib.OUT, 'tailor_v12b.blend'))
Bm = load(os.path.join(tlib.OUT, sys.argv[sys.argv.index('--')+1]))
for n in Bm:
    if n in A and A[n].shape == Bm[n].shape:
        d = np.linalg.norm(Bm[n] - A[n], axis=1)
        if d.max() > 1e-5:
            m = d > 1e-4
            print('CHG', n, 'verts', int(m.sum()), 'max_mm', round(d.max()*1000,1), 'mean_mm', round(d[m].mean()*1000,1), 'region', Bm[n][m].min(0).round(3).tolist(), Bm[n][m].max(0).round(3).tolist())
    elif n in A: print('TOPO-CHANGED', n, A[n].shape, Bm[n].shape)
# intersections: coat vs waistcoat, shirt, body (now file B is loaded)
coat = bpy.data.objects['V6 | Redingote']; C = world_co(coat)
for other in ['Waistcoat', 'Waistcoat.001', 'Arthur under outfit', 'Arthur body (full)']:
    o = bpy.data.objects.get(other)
    if not o: continue
    bv = bvh_from(world_co(o), tris_of(o)); inside = 0; close = 0
    for p in C:
        loc, nrm, fi, dist = bv.find_nearest(Vector(p), 0.03)
        if loc is None: continue
        s = (Vector(p) - loc).dot(nrm)
        if s < 0 and dist < 0.02: inside += 1
        elif s < 0.003: close += 1
    print('ISECT coat vs', other, 'inside', inside, 'closer_than_3mm', close)
