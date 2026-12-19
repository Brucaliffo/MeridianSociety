# Shared builder for gentlemen's suits (lord, commissario): shirt, trousers, waistcoat, coat of a given style,
# collar + cuffs, tie, shoes or boots, turn-down coat collar, buttons and a hat turned on a lathe.
import numpy as np, json
import wlib, drafts, common, acc
from wlib import Garment


def hat(body, kind, mat):
    c, ax, ay, top = acc.head_fit(body)
    up = acc.unit(np.array([0, -0.12, 1.0]))
    if kind == 'top':
        prof = [(1.0, 0.0), (1.30, 0.15), (1.55, 0.45), (1.60, 1.0), (1.50, 0.75), (1.04, 0.6), (0.99, 5.0), (0.98, 10.0), (1.03, 15.0), (1.02, 15.6), (0.5, 15.7), (0.0, 15.7)]
    else:  # bowler
        prof = [(1.0, 0.0), (1.30, 0.3), (1.40, 0.9), (1.42, 1.4), (1.30, 1.0), (1.03, 0.8), (1.05, 4.0), (0.97, 8.0), (0.80, 10.6), (0.50, 12.0), (0.0, 12.4)]
    base = c + np.array([0, -0.6, -0.6])
    band = [(r, h) for r, h in prof]
    parts = [acc.lathe(base, up, band, 72, mat, scale_xy=(ax + 0.45, ay + 0.45))]
    # hat band (grosgrain ribbon)
    rb = [(1.045 if kind == 'top' else 1.06, 0.6 + k * 0.6) for k in range(5)]
    v, f, uv, _ = acc.lathe(base, up, rb, 72, mat, scale_xy=(ax + 0.45, ay + 0.45)); parts.append((v, f, uv, 4))
    return parts


def build_suit(OUTFIT, body, log, only, style, trousers_kw, waistcoat_kw, hat_kind, boots=0.0):
    want = lambda n: not only or n in only
    if want('shirt'):
        G = Garment('shirt', body); drafts.shirt(body, G, mat=3)
        common.sew_piece(OUTFIT, body, G, 'shirt', [], log, iters=160)
    if want('trousers'):
        G = Garment('trousers', body); drafts.trousers(body, G, mat=1, **trousers_kw)
        common.sew_piece(OUTFIT, body, G, 'trousers', ['shirt'], log, iters=200, gravity=0.006)
    if want('waistcoat'):
        G = Garment('waistcoat', body); drafts.waistcoat(body, G, mat=2, lining=10, **waistcoat_kw)
        common.sew_piece(OUTFIT, body, G, 'waistcoat', ['shirt', 'trousers'], log, iters=200)
    if want('coat'):
        G = Garment('coat', body); drafts.coat(body, G, style, mat=0)
        for sd in ('+1', '-1'): G.marks.append(('gorge', G.near('co_f' + sd, G.coat['gorge'][0] * G.coat['T'].W(G.coat['gorge'][1]), G.coat['gorge'][1]), 0))
        common.sew_piece(OUTFIT, body, G, 'coat', ['shirt', 'trousers', 'waistcoat'], log, iters=300, gravity=0.008, bend=0.08)
    if want('acc'):
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        sh = common.load_piece(OUTFIT, body, 'shirt'); sbvh = BVHTree.FromPolygons([Vector(v) for v in sh[0]], sh[1])
        parts = acc.standing_collar(body, 3) + acc.cuff(body, 1, 3) + acc.cuff(body, -1, 3)
        V, F, UV, M = acc.merge(parts); wlib.save_piece('%s_%s_collar' % (OUTFIT, body.name), V, F, UV, M)
        V, F, UV, M = acc.merge(acc.tie_four_in_hand(body, sbvh, 4)); wlib.save_piece('%s_%s_tie' % (OUTFIT, body.name), V, F, UV, M)
        sp = []
        for side in (1, -1): sp += acc.shoe(body, side, 6, 7, boot_h=boots)[0]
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
        V, F, UV, M = acc.merge(hat(body, hat_kind, 9)); wlib.save_piece('%s_%s_hat' % (OUTFIT, body.name), V, F, UV, M)
        log('acc done')
