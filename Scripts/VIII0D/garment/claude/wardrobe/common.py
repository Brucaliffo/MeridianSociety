# shared build steps: sew a garment against the body + finished inner layers, then store it as a piece
import os, json, numpy as np
import wlib
from wlib import Garment, Collider, sim, weld, save_piece


def piece_path(outfit, body, name): return os.path.join(wlib.OUT, 'pieces', '%s_%s_%s.json' % (outfit, body.name, name))


def load_piece(outfit, body, name):
    p = piece_path(outfit, body, name)
    if not os.path.exists(p): return None
    d = json.load(open(p)); return np.array(d['v']), d['f']


def crotch_curtain(body, above=14.0, below=9.0, halfw=8.0):
    """body copy whose front crotch is filled like a curtain: cloth falls straight from the lower belly instead of hugging the groin"""
    V = body.V.copy(); zc = body.M['crotch_z']; cy = np.median(V[(np.abs(V[:, 2] - zc - 5) < 3) & (np.abs(V[:, 0]) < 12)][:, 1])
    m = (np.abs(V[:, 0]) < halfw) & (V[:, 2] > zc - below) & (V[:, 2] < zc + above) & (V[:, 1] > cy - 2)
    idx = np.where(m)[0]; xb = np.round(V[idx, 0]).astype(int)
    for b in np.unique(xb):
        ii = idx[xb == b]; ii = ii[np.argsort(-V[ii, 2])]
        run = -1e9
        for i in ii:
            run = max(run - 0.0, V[i, 1]); fade = min(1.0, (V[i, 2] - (zc - below)) / 4.0)
            V[i, 1] = V[i, 1] + (run - 0.15 - V[i, 1]) * max(0.0, fade) if run - 0.15 > V[i, 1] else V[i, 1]
    return V


def collider(outfit, body, inner, thick=0.35, shrink_body=0.0, curtain=False):
    BV = crotch_curtain(body) if curtain else body.V
    meshes = [(BV - body.VN * shrink_body, body.T.tolist())]
    for n in inner:
        m = load_piece(outfit, body, n)
        if m is not None: meshes.append(m)
    return Collider(meshes, thick)


def finish(outfit, body, G, name, log, extra=None):
    P = np.array(G.P); marks = []
    for (mk, idx, r) in G.marks:
        h, n, _ = body.nearest(P[idx]); nn = P[idx] - h; nn = nn / (np.linalg.norm(nn) + 1e-9)
        marks.append([mk, P[idx].tolist(), nn.tolist(), r])
    extra = dict(extra or {}); extra['marks'] = marks
    V, F, UVc, mats = weld(G)
    save_piece('%s_%s_%s' % (outfit, body.name, name), V, F, UVc, mats, extra)
    wlib.svg_pattern(G, os.path.join(wlib.OUT, 'img', 'pattern_%s_%s_%s.svg' % (outfit, body.name, name)), '%s - %s' % (name, body.name))
    log(name, 'weld_rejected', getattr(G, 'weld_rejected', None), 'sew', len(G.sew)); log(name, 'verts', len(V), 'faces', len(F), 'report', G.report[-1] if getattr(G, 'report', None) else None)
    return V, F


def sew_piece(outfit, body, G, name, inner, log, iters=180, gravity=0.01, bend=0.06, thick=0.35, extra=None, curtain=None, **kw):
    G.orient_out()
    coll = collider(outfit, body, inner, thick, curtain=(name in ('trousers', 'coat', 'waistcoat')) if curtain is None else curtain)
    sim(G, coll, iters=iters, gravity=gravity, bend=bend, log=log, **kw)
    return finish(outfit, body, G, name, log, extra)
