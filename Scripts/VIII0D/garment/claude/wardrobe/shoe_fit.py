# Fit Epic's MetaHuman Oxford shoe (exported from CA_oxfords_m_med_nrw as text: x y z u v [bone weight]..., then 'faces')
# to the feet of a Marvelous avatar OBJ. Each shoe is aligned to its foot in plan (principal axis), scaled so the foot fits
# inside with toe room, and written in Blender world coordinates (m, Z up, -Y forward) for md_relayout.py.
# usage: python -I shoe_fit.py <FabOxford0.txt> <avatar.obj> <out.json> [toe_room_mm=22] [sink_mm=10]
import sys, json
import numpy as np
src, avatar, out = sys.argv[1:4]
TOE = float(sys.argv[4]) if len(sys.argv) > 4 else 22.0
SINK = float(sys.argv[5]) if len(sys.argv) > 5 else 10.0
head, tail = open(src).read().split('faces\n')
rows = [l.split() for l in head.strip().split('\n')]
S = np.array([[float(t) for t in r[:3]] for r in rows]) * 10.0            # UE cm -> mm: x lateral (+ = left), y forward, z up
UV = np.array([[float(r[3]), float(r[4])] for r in rows])
F = np.array([[int(t) for t in l.split()] for l in tail.strip().split('\n')])
A = np.array([[float(t) for t in l.split()[1:4]] for l in open(avatar) if l.startswith('v ')]) * 10.0  # mm: x, y up, z forward
A = np.stack([A[:, 0], A[:, 2], A[:, 1]], 1)                                # -> x lateral, y forward, z up (as the shoe)
def frame(P):
    q = P[:, :2]; c = q.mean(0); u, s, vt = np.linalg.svd(q - c, full_matrices=False)
    d = vt[0] if vt[0][1] > 0 else -vt[0]                                     # length axis, pointing to the toes
    n = np.array([d[1], -d[0]])
    a = (q - c) @ d; b = (q - c) @ n
    return c, d, n, a.min(), a.max(), b.min(), b.max()
V = np.zeros_like(S); report = {}
for side, sgn in (('L', 1), ('R', -1)):
    sm = S[:, 0] * sgn > 0
    foot = A[(A[:, 0] * sgn > 0) & (A[:, 2] < 75)]                             # the foot below the ankle
    cs, ds, ns, sa0, sa1, sb0, sb1 = frame(S[sm])
    cf, df, nf, fa0, fa1, fb0, fb1 = frame(foot)
    sl = (fa1 - fa0 + TOE + 12) / (sa1 - sa0)                                   # 12 mm behind the heel, TOE in front
    sw = (fb1 - fb0 + 12) / (sb1 - sb0)
    sh = (sl + sw) / 2
    P = S[sm]; q = P[:, :2] - cs
    a = (q @ ds - sa0) * sl + (fa0 - 12); b = (q @ ns - (sb0 + sb1) / 2) * sw + (fb0 + fb1) / 2
    xy = cf + np.outer(a, df) + np.outer(b, nf)
    z = (P[:, 2] - P[:, 2].min()) * sh - SINK
    V[sm] = np.column_stack([xy, z])
    report[side] = dict(scale_len=round(sl, 3), scale_w=round(sw, 3), foot_len=round(fa1 - fa0), shoe_len=round((sa1 - sa0) * sl),
                        angle_foot=round(float(np.degrees(np.arctan2(df[0], df[1]))), 1), angle_shoe=round(float(np.degrees(np.arctan2(ds[0], ds[1]))), 1))
B = np.column_stack([V[:, 0], -V[:, 1], V[:, 2]]) / 1000.0                    # Blender: X lateral, -Y forward, Z up, metres
json.dump({'verts': B.round(6).tolist(), 'faces': F.tolist(), 'uvs': UV.round(7).tolist()}, open(out, 'w'))
print('SHOES', json.dumps(report))
