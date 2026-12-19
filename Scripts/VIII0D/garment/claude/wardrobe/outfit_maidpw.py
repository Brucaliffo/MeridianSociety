# Parlourmaid from a ready-made period garment (CC-BY "Dress of a poor woman - Victorian era", TijerinArt, Fab):
# white blouse + long skirt re-draped onto the MetaHuman body, recoloured; our apron, cap and boots on top.
import os, numpy as np, json
import wlib, drafts, common, acc, redrape
from wlib import Garment
OUTFIT = 'maidpw'
SRC = os.path.join(wlib.OUT, 'src', 'dress-of-a-poor-woman-victorian-era', 'source', 'Dress.fbx')
PIECES = ['blouse', 'skirt', 'apron', 'cap', 'boots']
FABRICS = {0: 'stuff', 3: 'cotton', 6: 'leather', 7: 'rubber', 8: 'linen'}
RIGID = ('cap', 'boots')
SKIRTS = ('skirt', 'apron')


def build(body, log, only=()):
    want = lambda n: not only or n in only
    if want('blouse') or want('skirt'):
        man, src = redrape.load_source(SRC, '_Group62649', {'blouse': ('Definitive', 3), 'skirt': ('Faldaa:Group15822', 0)})
        for k, v in src.items(): log('src', k, len(v[0]), len(v[1]))
        A = redrape.Mannequin(man[0]); log('mannequin', A.H, A.crotch - A.floor, A.seat - A.floor, A.waist - A.floor, A.armpit - A.floor, A.neck - A.floor)
        P = redrape.fit(body, A, src, log)
        for k in [q for q in P if not q.endswith('_rest')]: np.save(os.path.join(wlib.OUT, 'pieces', 'raw_%s_%s_%s.npy' % (OUTFIT, body.name, k)), P[k])
        # tuck: the bottom 15 cm of the blouse lengthened by 8 cm, measured from the local hem all round
        q0 = P['blouse_rest']; ang = np.round(np.degrees(np.arctan2(q0[:, 1], q0[:, 0])) / 10).astype(int)
        torso = np.hypot(q0[:, 0], q0[:, 1]) < 30
        hem = {a: q0[(ang == a) & torso][:, 2].min() for a in np.unique(ang[torso])}
        h = np.array([hem.get(a, q0[:, 2].min()) for a in ang])
        f = np.clip(1 - (q0[:, 2] - h) / 15.0, 0, 1) * torso
        for k in ('blouse', 'blouse_rest'): P[k][:, 2] -= 8.0 * f
        bl = src['blouse']; Pb = redrape.settle(body, P['blouse'], bl[1], [], log, iters=int(os.environ.get('IT', 100)), rest=P['blouse_rest'], pins=np.where(f > 0.6)[0])
        redrape.save(OUTFIT, body, 'blouse', Pb, bl[1], bl[2], bl[3])
        sk = src['skirt']; Ps = redrape.settle(body, P['skirt'], sk[1], [], log, iters=int(os.environ.get('IT', 100)), rest=P['skirt_rest'], pins=np.where(P['skirt'][:, 2] > body.M['waist_z'] + 4)[0])
        redrape.save(OUTFIT, body, 'skirt', Ps, sk[1], sk[2], sk[3])
    if want('apron'):
        G = Garment('apron', body); T = drafts.Torso(body, 0.35, lambda y: 0.7)
        drafts.apron(body, G, T, mat=8, off=1.2)
        common.sew_piece(OUTFIT, body, G, 'apron', ['blouse', 'skirt'], log, iters=260, gravity=0.01, bend=0.05)
    if want('layers'):
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        def bvh(n):
            v, f = common.load_piece(OUTFIT, body, n); return BVHTree.FromPolygons([Vector(x) for x in v], f)
        out_of_torso(body, log)
        tuck(body, log)
        for inner, outer, gap in (('blouse', 'apron', 0.3), ('skirt', 'apron', 0.3)):
            path = common.piece_path(OUTFIT, body, inner); d = json.load(open(path))
            V, moved = wlib.layer_push(d['v'], bvh(outer), gap=gap, reach=3.0); d['v'] = np.round(V, 4).tolist()
            json.dump(d, open(path, 'w'), separators=(',', ':')); log('layer push', inner, 'under', outer, moved)
    if want('acc'):
        V, F, UV, M = acc.merge(acc.maid_cap(body, 8)); wlib.save_piece('%s_%s_cap' % (OUTFIT, body.name), V, F, UV, M)
        sp = []
        for side in (1, -1): sp += acc.shoe(body, side, 6, 7, boot_h=11.0, toe_ext=1.4, puff=0.45)[0]
        V, F, UV, M = acc.merge(sp); wlib.save_piece('%s_%s_boots' % (OUTFIT, body.name), V, F, UV, M)
        log('acc done')


def tuck(body, log):
    """blouse tucked into the skirt band: drop what the band hides, keep the rest just inside the band's inner face"""
    pb = common.piece_path(OUTFIT, body, 'blouse'); d = json.load(open(pb)); V = np.array(d['v']); F = np.array(d['f'])
    S = np.array(json.load(open(common.piece_path(OUTFIT, body, 'skirt')))['v'])
    ab = lambda X: np.round(np.degrees(np.arctan2(X[:, 1], X[:, 0])) / 4).astype(int) % 90
    from mathutils import Vector
    def lab(p):
        h, n, fi, dd = body.bvh.find_nearest(Vector(p)); return body.lab[body.T[fi][0]]
    torso = np.array([lab(p) == 'torso' for p in V]) & (np.hypot(V[:, 0], V[:, 1]) < 32); band = S[S[:, 2] > body.M['waist_z'] - 4]
    top0 = {a: band[ab(band) == a][:, 2].max() for a in np.unique(ab(band))}
    top = {a: min(top0.get((a + k) % 90, 1e9) for k in (-2, -1, 0, 1, 2)) for a in top0}
    av = ab(V); t = np.array([top.get(a, 1e9) for a in av])
    hidden = torso & (V[:, 2] < t - 5.0)
    keepf = ~hidden[F].all(1); F = F[keepf]
    # radius: blouse inside the band's inner surface over the band height
    rS = np.hypot(band[:, 0], band[:, 1]); aS = ab(band); zS = band[:, 2]; moved = 0
    for i in np.where(torso & (V[:, 2] < t + 4.0) & ~hidden)[0]:
        zq = min(V[i, 2], t[i] - 0.5)
        m = (aS == av[i]) & (np.abs(zS - zq) < 2.0)
        if not m.any(): continue
        rmax = rS[m].min() - 0.35; r = np.hypot(V[i, 0], V[i, 1])
        k = float(np.clip((t[i] + 4.0 - V[i, 2]) / 3.5, 0, 1))
        if r > rmax: V[i, :2] *= 1 + (rmax / r - 1) * k; moved += 1
    uv = np.array(d['uv']).reshape(-1, 3, 2)[keepf]; m_ = np.array(d['m'])[keepf]
    used = np.unique(F); remap = -np.ones(len(V), int); remap[used] = np.arange(len(used))
    d.update(v=np.round(V[used], 4).tolist(), f=remap[F].tolist(), uv=np.round(uv, 5).tolist(), m=m_.tolist())
    json.dump(d, open(pb, 'w'), separators=(',', ':')); log('tuck: removed faces', int((~keepf).sum()), 'moved', moved)


def out_of_torso(body, log, gap=0.5, reach=5.0):
    """push the blouse out of the torso alone (in the arm/torso crease the nearest surface can be the arm)"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    tor = np.array([all(body.lab[i] == 'torso' for i in t) for t in body.T])
    bvh = BVHTree.FromPolygons([Vector(v) for v in body.V], body.T[tor].tolist())
    pb = common.piece_path(OUTFIT, body, 'blouse'); d = json.load(open(pb)); V = np.array(d['v']); moved = 0
    for i in range(len(V)):
        h, n, _, dd = bvh.find_nearest(Vector(V[i]), reach)
        if h is None: continue
        h = np.array(h); n = np.array(n)
        if (V[i] - h) @ n < gap: V[i] = h + n * gap; moved += 1
    d['v'] = np.round(V, 4).tolist(); json.dump(d, open(pb, 'w'), separators=(',', ':')); log('out of torso', moved)
