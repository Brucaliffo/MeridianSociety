# Export our MetaHuman bodies (A-pose, UE cm) as OBJ avatars for Marvelous Designer:
# Y up, character facing +Z, centimetres. md_import.py applies the inverse mapping.
import json, os, sys, numpy as np
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', '..', 'Saved', 'ClaudeWardrobe')
def ue_to_md(V): return np.stack([V[:, 0], V[:, 2], V[:, 1]], 1)
for name in sys.argv[1:]:
    d = json.load(open(os.path.join(OUT, 'bodies', name + '.json'))); V = ue_to_md(np.array(d['v'], float)); T = np.array(d['t'])
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); c = V.mean(0)
    if np.mean(np.sum(fn * (V[T].mean(1) - c), 1)) < 0: T = T[:, ::-1]
    p = os.path.join(OUT, 'marvelous', 'avatars', 'MH_%s.obj' % name)
    with open(p, 'w') as f:
        f.write('# MetaHuman body %s for Marvelous Designer: cm, Y up, facing +Z\no MH_%s\n' % (name, name))
        f.writelines('v %.4f %.4f %.4f\n' % tuple(v) for v in V)
        f.writelines('f %d %d %d\n' % tuple(t + 1) for t in T)
    print(p, len(V), 'height %.1f cm' % np.ptp(V[:, 1]))
