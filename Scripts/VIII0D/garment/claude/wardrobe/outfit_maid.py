# Parlourmaid c.1905: black stuff dress (fitted bodice, high neck, long sleeves, gored skirt to the instep),
# white linen apron with bib and straps, goffered cap, white collar and cuffs, black buttoned boots.
import numpy as np, json
import wlib, drafts, common, acc
from wlib import Garment
OUTFIT = 'maid'
PIECES = ['dress', 'apron', 'collar', 'cap', 'boots', 'buttons', 'bow']
FABRICS = {0: 'stuff', 6: 'leather', 7: 'rubber', 8: 'linen', 5: 'horn'}
RIGID = ('collar', 'cap', 'boots', 'buttons', 'bow')
SKIRTS = ('dress', 'apron')


def build(body, log, only=()):
    want = lambda n: not only or n in only
    if want('dress'):
        G = Garment('dress', body); T = drafts.bodice(body, G, mat=0)
        half, yw, yh = drafts.skirt(body, G, T, mat=0, hem_half=44.0, clear=4.6)
        W = T.W(yw); us = G.bodice['us']; yb = T.M['nw'] + 0.6
        for s in ('+1', '-1'):
            G.seam('sk' + s, [(0.0, yw), (W * us, yw)], 'bd_f' + s, T.to_in([(0.0, yb), (0.25, yb + 0.15), (us, yb)]))
            G.seam('sk' + s, [(W * us, yw), (W, yw)], 'bd_b' + s, T.to_in([(us, yb), (0.75, yb - 0.1), (1.0, yb - 0.15)]))
        common.sew_piece(OUTFIT, body, G, 'dress', [], log, iters=320, gravity=0.012, bend=0.05)
    if want('apron'):
        G = Garment('apron', body); T = drafts.Torso(body, 0.35, lambda y: 0.7)
        drafts.apron(body, G, T, mat=8, off=1.2)
        common.sew_piece(OUTFIT, body, G, 'apron', ['dress'], log, iters=260, gravity=0.01, bend=0.05)
    if want('acc'):
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        parts = acc.standing_collar(body, 8, height=3.6, gap_deg=8, off=0.9, wings=False) + acc.cuff(body, 1, 8, length=5.0, off=1.4, reveal=0.4) + acc.cuff(body, -1, 8, length=5.0, off=1.4, reveal=0.4)
        V, F, UV, M = acc.merge(parts); wlib.save_piece('%s_%s_collar' % (OUTFIT, body.name), V, F, UV, M)
        V, F, UV, M = acc.merge(acc.maid_cap(body, 8)); wlib.save_piece('%s_%s_cap' % (OUTFIT, body.name), V, F, UV, M)
        sp = []
        for side in (1, -1): sp += acc.shoe(body, side, 6, 7, boot_h=11.0, toe_ext=1.4, puff=0.45)[0]
        V, F, UV, M = acc.merge(sp); wlib.save_piece('%s_%s_boots' % (OUTFIT, body.name), V, F, UV, M)
        bt = []
        d = json.load(open(common.piece_path(OUTFIT, body, 'dress')))
        for mk, p, n, r in d['marks']:
            if mk.startswith('btn'): bt.append(acc.button(np.array(p) + np.array(n) * 0.12, np.array(n), r, 0.2, 5))
        V, F, UV, M = acc.merge(bt); wlib.save_piece('%s_%s_buttons' % (OUTFIT, body.name), V, F, UV, M)
        ap = common.load_piece(OUTFIT, body, 'apron'); abvh = BVHTree.FromPolygons([Vector(v) for v in ap[0]], ap[1])
        z = body.M['nape_z'] - (body.M['nw'] + 0.9) * wlib.IN
        hit = abvh.ray_cast(Vector((0, -40, z)), Vector((0, 1, 0)), 80)
        c = np.array(hit[0]) if hit[0] is not None else np.array([0, -14, z])
        V, F, UV, M = acc.merge(acc.bow(c, np.array([0, -1.0, 0]), 8)); wlib.save_piece('%s_%s_bow' % (OUTFIT, body.name), V, F, UV, M)
        log('acc done')
