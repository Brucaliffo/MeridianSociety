# blender -b --python finish.py -- <outfit> <body> [render]
# Gives the sewn pieces cloth thickness and smoothing, assigns period fabrics, exports one JSON for Unreal (UE cm frame)
# and renders a Cycles check.
import bpy, bmesh, sys, os, json, math, importlib, numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wlib, fabrics
args = sys.argv[sys.argv.index('--') + 1:]; outfit, bodyname = args[0], args[1]
mod = importlib.import_module('outfit_' + outfit)
OUT = wlib.OUT; os.makedirs(os.path.join(OUT, 'export'), exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
FAB = mod.FABRICS  # material id -> fabric name
THICK = {'wool': 0.28, 'stripe': 0.22, 'cotton': 0.09, 'silk': 0.08, 'lining': 0.08, 'linen': 0, 'leather': 0, 'rubber': 0, 'horn': 0, 'gold': 0, 'felt': 0.15, 'velvet': 0.15, 'serge': 0.22, 'tweed': 0.3}
mats = {}
for mid, fname in FAB.items(): mats[mid] = fabrics.make(fname, mid)
objs = []
for p in mod.PIECES:
    path = os.path.join(OUT, 'pieces', '%s_%s_%s.json' % (outfit, bodyname, p))
    if not os.path.exists(path): continue
    d = json.load(open(path)); V = np.array(d['v']); F = d['f']; M = d['m']; UV = np.array(d['uv']).reshape(-1, 2)
    me = bpy.data.meshes.new(p); me.from_pydata((V * 0.01).tolist(), [], F); me.update()
    uvl = me.uv_layers.new(name='UV'); uvl.data.foreach_set('uv', UV.ravel())
    used = sorted(set(M)); [me.materials.append(mats[m]) for m in used]; idx = {m: i for i, m in enumerate(used)}
    me.polygons.foreach_set('material_index', [idx[m] for m in M]); me.polygons.foreach_set('use_smooth', [True] * len(F))
    o = bpy.data.objects.new(p, me); sc.collection.objects.link(o); objs.append(o)
    rigid = p in getattr(mod, 'RIGID', ())
    th = max(THICK.get(FAB[m], 0.1) for m in used)
    if not rigid:
        if th > 0:
            s = o.modifiers.new('thick', 'SOLIDIFY'); s.thickness = th * 0.01; s.offset = -1.0; s.use_even_offset = False; s.use_rim = True; s.thickness_clamp = 1.0; s.use_thickness_angle_clamp = True
            s.material_offset_rim = 0
    else:
        ss = o.modifiers.new('sub', 'SUBSURF'); ss.levels = 1; ss.render_levels = 1
# ---- export evaluated meshes in UE cm with UV per corner
BODY = wlib.Body(bodyname)
dg = bpy.context.evaluated_depsgraph_get(); allV = []; allT = []; allUV = []; allM = []; per = {}; allP = []
for o in objs:
    ev = o.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles()
    V = np.array([v.co for v in me.vertices]) * 100.0; uvl = me.uv_layers.active
    base = len(allV); allV += V.tolist()
    mlist = [int(o.data.materials[i].name.split('_')[0][1:]) for i in range(len(o.data.materials))]
    rigid_o = o.name in getattr(mod, 'RIGID', ())
    allP += [o.name] * len(V)
    for t in me.loop_triangles:
        tv = list(t.vertices)
        if rigid_o:
            a, b_, c = V[tv[0]], V[tv[1]], V[tv[2]]; n = np.cross(b_ - a, c - a); ctr = (a + b_ + c) / 3
            h, hn, _ = BODY.nearest(ctr); out = ctr - np.array(h)
            if n @ out < 0: tv = [tv[0], tv[2], tv[1]]
        allT.append([base + tv[0], base + tv[1], base + tv[2]])
        uvs = [list(uvl.data[l].uv) for l in t.loops]
        if rigid_o and tv[1] != t.vertices[1]: uvs = [uvs[0], uvs[2], uvs[1]]
        allUV.append(uvs); allM.append(mlist[t.material_index])
    per[o.name] = [len(V), len(me.loop_triangles)]; ev.to_mesh_clear()
# which garment vertices may follow the arm bones: only those hugging the arm (sleeves, cuffs), never skirts or tails near the hands
armv = np.array([str(l).startswith('arm') for l in BODY.lab])
from mathutils.kdtree import KDTree
def kd(P):
    t = KDTree(len(P)); [t.insert(Vector(p), i) for i, p in enumerate(P)]; t.balance(); return t
iA = np.where(armv)[0]; iN = np.where(~armv)[0]; kA = kd(BODY.V[iA]); kN = kd(BODY.V[iN])
elbow_z = min(BODY.b('lowerarm_l')[2], BODY.b('lowerarm_r')[2])
armok = []
for p in allV:
    _, _, dA = kA.find(Vector(p)); _, _, dN = kN.find(Vector(p))
    armok.append(1 if (dA < 3.5 and dA < dN) or (dA < dN and p[2] > elbow_z) else 0)
json.dump({'arm': iA.tolist()}, open(os.path.join(OUT, 'bodies', bodyname + '_arm.json'), 'w'))
print('ARMOK', sum(armok), len(armok))
SK = getattr(mod, 'SKIRTS', ()); zw = BODY.M['nape_z'] - BODY.M['nw'] * wlib.IN; zc = BODY.M['crotch_z']; zk = BODY.b('calf_l')[2]
skirtw = []
LEGBAND = getattr(mod, 'SKIRT_LEGBAND', None); xl, xr = BODY.b('calf_l')[0], BODY.b('calf_r')[0]
LB_BASE, LB_PEAK, LB_W, LB_MAX, LB_RAMP = (tuple(LEGBAND) + (14.0,))[:5] if LEGBAND else (0, 0, 1, 1, 1)
zh = (BODY.b('thigh_l')[2] + BODY.b('thigh_r')[2]) / 2
print('LEGBAND', LEGBAND, 'hip z', round(zh, 1), 'knee x', round(xl, 1), round(xr, 1), 'z crotch/knee', round(zc, 1), round(zk, 1))
for p, pn, ao in zip(allV, allP, armok):
    if LEGBAND and pn in SK and not ao:
        # whole skirt, waist to hem, one rule (no jump at the crotch): above the hip joints only the pelvis;
        # the thigh takes over within LB_RAMP cm below the hip joint, so mid-thigh cloth already follows the leg
        t = float(np.clip((zh - p[2]) / LB_RAMP, 0, 1))
        if True:
            # pelvis-bound skirt: the pelvis holds the sides, each thigh carries only the band of cloth in front of / behind it
            wl = t * (LB_BASE + LB_PEAK * float(np.exp(-((p[0] - xl) / LB_W) ** 2)))
            wr = t * (LB_BASE + LB_PEAK * float(np.exp(-((p[0] - xr) / LB_W) ** 2)))
            k = min(1.0, LB_MAX / max(wl + wr, 1e-6)); wl *= k; wr *= k
            skirtw.append([round(1 - wl - wr, 3), round(wl, 3), round(wr, 3)])
            continue
    if pn in SK and p[2] < zc + 6 and not ao:
        t = float(np.clip((zc + 6 - p[2]) / max(zc + 6 - zk, 1), 0, 1))          # 0 at the crotch, 1 at the knee and below
        a = t * 0.55     # thigh share grows toward the hem, max 55%
        sl = float(np.clip(0.5 + p[0] / 16.0, 0, 1))                               # left/right blend across the front and back
        skirtw.append([round(1 - a, 3), round(a * sl, 3), round(a * (1 - sl), 3)])
    else: skirtw.append(None)
print('SKIRTW', sum(1 for x in skirtw if x))
json.dump({'skirtw': skirtw, 'armok': armok, 'v': np.round(allV, 3).tolist(), 't': allT, 'uv': np.round(np.array(allUV), 5).tolist(), 'm': allM, 'fabrics': {str(k): v for k, v in FAB.items()}},
          open(os.path.join(OUT, 'export', '%s_%s.json' % (outfit, bodyname)), 'w'), separators=(',', ':'))
print('EXPORT', outfit, bodyname, len(allV), len(allT), per)
json.dump(per, open(os.path.join(OUT, 'export', '%s_%s_stats.json' % (outfit, bodyname)), 'w'))
if 'render' in args:
    d = json.load(open(os.path.join(OUT, 'bodies', bodyname + '.json')))
    me = bpy.data.meshes.new('body'); me.from_pydata((np.array(d['v']) * 0.01).tolist(), [], d['t']); me.update()
    bo = bpy.data.objects.new('body', me); sc.collection.objects.link(bo); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.materials.append(fabrics.make('skin', 99))
    fabrics.studio(sc)
    H = np.array(d['v'])[:, 2].max() * 0.01
    for tag, yaw, cz, dist, lens in (('front', 0, H * 0.52, 5.0, 50), ('three', 35, H * 0.52, 5.0, 50), ('side', 90, H * 0.52, 5.0, 50), ('back', 180, H * 0.52, 5.0, 50),
                                     ('bust', 18, H * 0.78, 3.2, 85), ('detail', -25, H * 0.62, 2.4, 85)):
        fabrics.shoot(sc, os.path.join(OUT, 'img', 'cy_%s_%s_%s.png' % (outfit, bodyname, tag)), yaw, cz, dist, lens)
