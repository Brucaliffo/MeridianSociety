# Arthur, butler c.1905: morning coat, black waistcoat, striped cashmere trousers, white shirt with standing collar,
# black silk tie, black oxford shoes.
import numpy as np
import wlib, drafts, common
from wlib import Garment
import wlib, numpy as np
OUTFIT = 'arthur'
PIECES = ['shirt', 'trousers', 'waistcoat', 'coat', 'coatcollar', 'collar', 'tie', 'shoes', 'buttons']


def build(body, log, only=()):
    want = lambda n: not only or n in only
    if want('shirt'):
        G = Garment('shirt', body); drafts.shirt(body, G, mat=3)
        common.sew_piece(OUTFIT, body, G, 'shirt', [], log, iters=160)
    if want('trousers'):
        G = Garment('trousers', body); drafts.trousers(body, G, mat=1)
        common.sew_piece(OUTFIT, body, G, 'trousers', ['shirt'], log, iters=200, gravity=0.006)
    if want('waistcoat'):
        G = Garment('waistcoat', body); drafts.waistcoat(body, G, mat=2, lining=10)
        common.sew_piece(OUTFIT, body, G, 'waistcoat', ['shirt', 'trousers'], log, iters=200)
    if want('coat'):
        G = Garment('coat', body); drafts.coat(body, G, 'morning', mat=0)
        for sd in ('+1', '-1'): G.marks.append(('gorge', G.near('co_f' + sd, G.coat['gorge'][0] * G.coat['T'].W(G.coat['gorge'][1]), G.coat['gorge'][1]), 0))
        common.sew_piece(OUTFIT, body, G, 'coat', ['shirt', 'trousers', 'waistcoat'], log, iters=300, gravity=0.008, bend=0.08)
    if want('acc'):
        import acc, json, os
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        sh = common.load_piece(OUTFIT, body, 'shirt'); sbvh = BVHTree.FromPolygons([Vector(v) for v in sh[0]], sh[1])
        parts = acc.standing_collar(body, 3) + acc.cuff(body, 1, 3) + acc.cuff(body, -1, 3)
        V, F, UV, M = acc.merge(parts); wlib.save_piece('%s_%s_collar' % (OUTFIT, body.name), V, F, UV, M)
        V, F, UV, M = acc.merge(acc.tie_four_in_hand(body, sbvh, 4)); wlib.save_piece('%s_%s_tie' % (OUTFIT, body.name), V, F, UV, M)
        sp = []
        for side in (1, -1): sp += acc.shoe(body, side, 6, 7)[0]
        V, F, UV, M = acc.merge(sp); wlib.save_piece('%s_%s_shoes' % (OUTFIT, body.name), V, F, UV, M)
        co = common.load_piece(OUTFIT, body, 'coat'); cbvh = BVHTree.FromPolygons([Vector(v) for v in co[0]], co[1])
        cd = json.load(open(common.piece_path(OUTFIT, body, 'coat'))); gorges = [np.array(p) for mk, p, n, r in cd['marks'] if mk == 'gorge']
        V, F, UV, M = acc.merge(acc.coat_collar(body, cbvh, gorges, 0)); wlib.save_piece('%s_%s_coatcollar' % (OUTFIT, body.name), V, F, UV, M)
        bt = []
        for pc in ('waistcoat', 'coat'):
            d = json.load(open(common.piece_path(OUTFIT, body, pc)))
            for mk, p, n, r in d['marks']:
                if mk.startswith('btn'): bt.append(acc.button(np.array(p) + np.array(n) * 0.15, np.array(n), r, 0.26, 5))
        V, F, UV, M = acc.merge(bt); wlib.save_piece('%s_%s_buttons' % (OUTFIT, body.name), V, F, UV, M)
        log('acc done')


FABRICS = {0: 'wool', 1: 'stripe', 2: 'wool', 3: 'cotton', 4: 'silk', 5: 'horn', 6: 'leather', 7: 'rubber', 10: 'lining'}
RIGID = ('collar', 'tie', 'shoes', 'buttons', 'coatcollar')
SKIRTS = ('coat',)
