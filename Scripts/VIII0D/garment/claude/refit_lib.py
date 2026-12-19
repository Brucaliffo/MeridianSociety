"""Shared mesh helpers (copied from refit.py)."""
import numpy as np
from mathutils.bvhtree import BVHTree
def world_co(o):
    me = o.data; co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3); M = np.array(o.matrix_world)
    return co @ M[:3, :3].T + M[:3, 3]

def set_world_co(o, W):
    M = np.array(o.matrix_world.inverted())
    L = W @ M[:3, :3].T + M[:3, 3]
    o.data.vertices.foreach_set('co', L.ravel()); o.data.update()

def tris_of(o):
    me = o.data; me.calc_loop_triangles()
    t = np.zeros(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('vertices', t)
    return t.reshape(-1, 3)

def bvh_from(co, tris):
    return BVHTree.FromPolygons([tuple(map(float, v)) for v in co], [tuple(map(int, t)) for t in tris])

def adjacency(o):
    n = len(o.data.vertices); e = np.zeros(len(o.data.edges) * 2, int); o.data.edges.foreach_get('vertices', e)
    e = e.reshape(-1, 2); return n, e

def smooth_field(o, D, iters=12, fac=0.5, mask=None):
    n, e = adjacency(o)
    for _ in range(iters):
        acc = np.zeros_like(D); cnt = np.zeros(n)
        np.add.at(acc, e[:, 0], D[e[:, 1]]); np.add.at(acc, e[:, 1], D[e[:, 0]])
        np.add.at(cnt, e[:, 0], 1); np.add.at(cnt, e[:, 1], 1)
        avg = acc / np.maximum(cnt, 1)[:, None]
        Dn = D + fac * (avg - D)
        D = Dn if mask is None else np.where(mask[:, None], Dn, D)
    return D

