# Marvelous Designer -> our wardrobe pieces.
# usage: python md_import.py <outfit> <body> <garment.obj>
#   The garment must have been simulated in MD on Saved/ClaudeWardrobe/marvelous/avatars/MH_<body>.obj
#   and exported as OBJ in centimetres (thin, welded, unified UVs). One piece per MD fabric:
#   the fabric name becomes the piece name; a keyword in it picks the fabric type (see KIND).
#   Writes Saved/ClaudeWardrobe/pieces/<outfit>_<body>_<piece>.json and outfit_<outfit>.py,
#   then the usual chain runs: finish.py -> ue_outfit.py (SKM, cloth asset, resizable outfit).
import os, sys, re, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', '..', 'Saved', 'ClaudeWardrobe'))
KIND = [('wool', 'wool'), ('lana', 'wool'), ('tweed', 'tweed'), ('serge', 'serge'), ('velvet', 'velvet'), ('velluto', 'velvet'),
        ('silk', 'silk'), ('seta', 'silk'), ('lining', 'lining'), ('fodera', 'lining'), ('linen', 'linen'), ('lino', 'linen'),
        ('leather', 'leather'), ('pelle', 'leather'), ('felt', 'felt'), ('feltro', 'felt'), ('cotton', 'cotton'), ('cotone', 'cotton')]
SKIRT_WORDS = ('skirt', 'gonna', 'coat', 'cappotto', 'frock', 'frack', 'tail', 'apron', 'grembiule', 'dress', 'abito')


def md_to_ue(V): return np.stack([V[:, 0], V[:, 2], V[:, 1]], 1)


def read_obj(path):
    # MD names materials FABRIC_<k>_FRONT_<id>; a sidecar <obj>.names.json {"FABRIC_<k>": "wool_skirt"} written by the MD job renames them
    side = os.path.splitext(path)[0] + '.names.json'
    names = json.load(open(side)) if os.path.exists(side) else {}
    def rename(m):
        for k, v in names.items():
            if m == k or m.startswith(k + '_'): return v
        return m
    V, VT, groups = [], [], {}
    cur = 'default'
    for line in open(path, encoding='utf-8', errors='replace'):
        if line.startswith('v '): V.append([float(x) for x in line.split()[1:4]])
        elif line.startswith('vt '): VT.append([float(x) for x in line.split()[1:3]])
        elif line.startswith('usemtl '): cur = rename(line.split(None, 1)[1].strip())
        elif line.startswith('f '):
            c = [p.split('/') for p in line.split()[1:]]
            vi = [int(p[0]) for p in c]; ti = [int(p[1]) if len(p) > 1 and p[1] else 0 for p in c]
            g = groups.setdefault(cur, ([], []))
            for k in range(1, len(c) - 1):           # fan triangulation of quads / n-gons
                g[0].append([vi[0], vi[k], vi[k + 1]]); g[1].append([ti[0], ti[k], ti[k + 1]])
    V = np.array(V, float); VT = np.array(VT, float) if VT else np.zeros((1, 2))
    fix = lambda a, n: np.where(np.array(a) > 0, np.array(a) - 1, n + np.array(a))   # OBJ negative indices
    return V, VT, {m: (fix(f, len(V)), fix(t, len(VT))) for m, (f, t) in groups.items()}


def weld(V, T, eps=0.01):
    key = np.round(V / eps).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel(); T = inv[T]; keep = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])
    return V[first], T, keep


def piece_name(m):
    n = re.sub(r'[^a-z0-9]+', '_', m.lower()).strip('_') or 'piece'
    return n[:24]


def main(outfit, body, obj):
    Vmd, VT, groups = read_obj(obj); V = md_to_ue(Vmd)
    bd = json.load(open(os.path.join(OUT, 'bodies', body + '.json'))); B = np.array(bd['v'])
    lo, hi = V.min(0), V.max(0)
    print('garment bounds (UE cm) min', lo.round(1), 'max', hi.round(1), '| body height', round(float(B[:, 2].max()), 1))
    if hi[2] < 20 or hi[2] > 400: print('WARNING: units look wrong: export from MD in centimetres')
    kinds, pieces, skirts = {}, [], []
    for m, (F, TI) in groups.items():
        name = piece_name(m)
        while name in pieces: name += '_b'
        used = np.unique(F); remap = -np.ones(len(V), int); remap[used] = np.arange(len(used))
        Vp, Tp, keep = weld(V[used], remap[F]); UV = VT[TI][keep]; Tp = Tp[keep]
        kind = next((k for w, k in KIND if w in m.lower()), 'cotton')
        mid = len(kinds) if kind not in kinds.values() else [i for i, k in kinds.items() if k == kind][0]
        kinds[mid] = kind
        # winding: UE import expects outward normals the way our own pieces are written
        fn = np.cross(Vp[Tp[:, 1]] - Vp[Tp[:, 0]], Vp[Tp[:, 2]] - Vp[Tp[:, 0]])
        axis = np.array([0, 0, 1.0]); c = Vp.mean(0)
        r = Vp[Tp].mean(1) - c; r[:, 2] = 0
        if np.mean(np.sum(fn * r, 1)) < 0: Tp = Tp[:, ::-1]; UV = UV[:, ::-1]
        d = {'v': np.round(Vp, 4).tolist(), 'f': Tp.tolist(), 'uv': np.round(UV, 5).tolist(), 'm': [mid] * len(Tp)}
        json.dump(d, open(os.path.join(OUT, 'pieces', '%s_%s_%s.json' % (outfit, body, name)), 'w'), separators=(',', ':'))
        pieces.append(name)
        if any(w in m.lower() for w in SKIRT_WORDS): skirts.append(name)
        print('piece', name, '<-', repr(m), kind, len(Vp), 'verts', len(Tp), 'tris')
    mod = os.path.join(HERE, 'outfit_%s.py' % outfit)
    open(mod, 'w').write('# generated by md_import.py from %s (Marvelous Designer, body %s)\nOUTFIT = %r\nPIECES = %r\nFABRICS = %r\nRIGID = ()\nSKIRTS = %r\nSKIRT_LEGBAND = (0.10, 0.88, 9.0, 0.97, 14.0)  # pelvis-bound skirt weights, see finish.py\n\n\ndef build(body, log, only=()):\n    log(\'pieces come from md_import.py\')\n'
                    % (os.path.basename(obj), body, outfit, pieces, kinds, tuple(skirts)))
    print('wrote', mod)


if __name__ == '__main__':
    main(*sys.argv[1:4])
