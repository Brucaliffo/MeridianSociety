# Blender: take the Marvelous FBX (UVs = pattern mm/1000, panels overlapping), move each panel to its own atlas cell,
# give cloth and buttons their own material slots, export a clean FBX for Unreal.
# usage: blender -b --python md_relayout.py -- in.fbx out.fbx layout.json
import bpy, bmesh, sys, json
a = sys.argv[sys.argv.index('--') + 1:]
src, dst, lay = a[0], a[1], json.load(open(a[2]))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)
AW, AH = lay['atlas']
mc = bpy.data.materials.new('M_Cloth'); mb = bpy.data.materials.new('M_Button'); ms = bpy.data.materials.new('M_Shirt')
SW, SH = lay.get('shirt_atlas', [1, 1]); SC = lay.get('shirt_cells', {})
# further garments with their own atlas and material, e.g. {"Trousers": {"atlas": [w, h], "cells": {...}}} -> material M_Trousers
EX = lay.get('extra', {}); EXM = {g: bpy.data.materials.new('M_' + g) for g in EX}
report = {}
for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
    base = o.name.split('.')[0]
    key = next((k for k in lay['cells'] if base.startswith(k)), None)
    skey = next((k for k in SC if base.startswith(k)), None)
    xg = next((g for g in EX if any(base.startswith(k) for k in EX[g]['cells'])), None)
    o.data.materials.clear()
    uv = o.data.uv_layers[0].data
    if xg:
        xk = next(k for k in EX[xg]['cells'] if base.startswith(k)); du, dv = EX[xg]['cells'][xk]; XW, XH = EX[xg]['atlas']
        for l in uv: l.uv = ((l.uv[0] + du) / XW, (l.uv[1] + dv) / XH)
        o.data.materials.append(EXM[xg]); report[o.name] = xg + ':' + xk; continue
    if key:
        du, dv = lay['cells'][key]
        for l in uv: l.uv = ((l.uv[0] + du) / AW, (l.uv[1] + dv) / AH)
        o.data.materials.append(mc)
    elif skey:
        du, dv = SC[skey]
        for l in uv: l.uv = ((l.uv[0] + du) / SW, (l.uv[1] + dv) / SH)
        o.data.materials.append(ms)
    else:
        o.data.materials.append(mb)
    report[o.name] = key or (skey and 'shirt:' + skey) or 'button'
# weld the panels along their seams into one cloth mesh, so seams cannot open under skinning and normals stay continuous
if lay.get('weld', True):
    groups = {'Cloth': lambda r: r != 'button' and ':' not in r, 'Shirt': lambda r: r.startswith('shirt:')}
    for g in EX: groups[g] = (lambda g: lambda r: r.startswith(g + ':'))(g)
    for gname, f in groups.items():
        cloth = [o for o in bpy.context.scene.objects if o.type == 'MESH' and o.name in report and f(report[o.name])]
        if not cloth: continue
        bpy.ops.object.select_all(action='DESELECT')
        for o in cloth: o.select_set(True)
        bpy.context.view_layer.objects.active = cloth[0]; bpy.ops.object.join()
        c = bpy.context.view_layer.objects.active; c.name = gname
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        n0 = len(c.data.vertices); bpy.ops.mesh.remove_doubles(threshold=lay.get('weld_m', 0.0002) / max(c.matrix_world.to_scale()[0], 1e-9))
        bpy.ops.object.mode_set(mode='OBJECT'); report['welded_' + gname] = [n0, len(c.data.vertices)]
# buttons: after a layered simulation a button can end up under the cloth it is sewn to; lift each one along the surface normal
# until its back sits just on the cloth
if lay.get('button_snap', True) and 'Cloth' in bpy.data.objects:
    from mathutils.bvhtree import BVHTree
    cl = bpy.data.objects['Cloth']; dg = bpy.context.evaluated_depsgraph_get()
    tree = BVHTree.FromObject(cl, dg); inv = cl.matrix_world.inverted()
    lifts = {}
    from mathutils import Vector
    bb = [cl.matrix_world @ Vector(v) for v in cl.bound_box]; axis = sum(bb, Vector()) / 8  # garment centre line
    for o in [o for o in bpy.context.scene.objects if o.type == 'MESH' and report.get(o.name) == 'button']:
        ws = [o.matrix_world @ v.co for v in o.data.vertices]
        c = sum(ws, ws[0] * 0) / len(ws)
        hit = tree.find_nearest(inv @ c)
        if hit[0] is None: continue
        p = cl.matrix_world @ hit[0]; n = (cl.matrix_world.to_3x3() @ hit[1]).normalized()
        out = c - Vector((axis.x, axis.y, c.z))
        if n.dot(out) < 0: n = -n   # outward, away from the body's centre line
        # the outermost cloth layer under the button (the fronts overlap there): first hit of a ray shot back in from outside
        o_l = inv @ (c + n * 0.03); d_l = (inv.to_3x3() @ -n).normalized()
        hit2 = tree.ray_cast(o_l, d_l, 0.06 / max(cl.matrix_world.to_scale()[0], 1e-9))  # distance in local units
        if hit2[0] is not None: p = cl.matrix_world @ hit2[0]
        back = min(n.dot(w - p) for w in ws)
        d = lay.get('button_clear_m', 0.0004) - back
        if d > 0:
            o.matrix_world.translation += n * d; lifts[o.name] = round(d * 1000, 2)
    report['button_lift_mm'] = lifts
# local refinement where a fold casts a shadow (e.g. the trouser crotch): subdivide the faces inside a world box and relax them,
# so the shadow edge follows a smooth fold instead of the 6 mm triangles
for R in lay.get('refine', []):
    if R['group'] not in bpy.data.objects: continue
    o = bpy.data.objects[R['group']]; Mw = o.matrix_world; x0, x1, y0, y1, z0, z1 = R['box']
    def inside(v):
        p = Mw @ v.co; return x0 <= p.x <= x1 and y0 <= p.y <= y1 and z0 <= p.z <= z1
    bm = bmesh.new(); bm.from_mesh(o.data)
    n0 = len(bm.faces)
    for _ in range(R.get('levels', 1)):
        es = [e for e in bm.edges if all(inside(v) for v in e.verts)]
        bmesh.ops.subdivide_edges(bm, edges=es, cuts=1, use_grid_fill=True, smooth=R.get('smooth', 1.0))
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    vs = [v for v in bm.verts if inside(v) and not v.is_boundary]
    for _ in range(R.get('relax', 3)):
        bmesh.ops.smooth_vert(bm, verts=vs, factor=R.get('relax_factor', 0.5), use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    for p in o.data.polygons: p.use_smooth = True
    report['refine_' + R['group']] = [n0, len(o.data.polygons)]
# keep an inner layer clear of the outer one (e.g. the shirt under the vest): skinning in Unreal moves the two a little
# differently, so an inner vertex closer than `gap` to the outer layer is pulled back along its normal to that distance
for G in lay.get('layer_gap', []):
    if G['inner'] not in bpy.data.objects or G['outer'] not in bpy.data.objects: continue
    from mathutils.bvhtree import BVHTree
    oi, oo = bpy.data.objects[G['inner']], bpy.data.objects[G['outer']]
    bo = bmesh.new(); bo.from_mesh(oo.data); bo.transform(oo.matrix_world); tree = BVHTree.FromBMesh(bo)
    Mi = oi.matrix_world; Mn = Mi.inverted(); gap = G['gap']; moved = 0
    near = []
    for v in oi.data.vertices:
        p = Mi @ v.co; hit = tree.find_nearest(p, gap * 3)
        if hit[0] is not None: near.append((v, p, hit[0], hit[1]))
    # the outer layer's face normals may point in or out (Marvelous): most inner vertices lie behind it, so that side is "inside"
    side = -1.0 if sum((p - q).dot(n) < 0 for _, p, q, n in near) >= len(near) / 2 else 1.0
    for v, p, q, n in near:
        n = n.normalized() * side              # n now points from the outer layer towards the inner side
        d = (p - q).dot(n)                      # depth behind the outer layer (negative: poking through)
        if d < gap:
            v.co = Mn @ (p + n * (gap - d)); moved += 1
    bo.free(); oi.data.update(); report['gap_' + G['inner']] = moved
# hidden inner layer: faces of `inner` lying within `depth` behind `outer` and at least `margin` from its free edges are
# never seen, but the two layers skin a little differently and those faces poke through (shirt through the vest under the
# arm). Delete them, as game outfits do.
for HC in lay.get('hide_covered', []):
    if HC['inner'] not in bpy.data.objects or HC['outer'] not in bpy.data.objects: continue
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    oi, oo = bpy.data.objects[HC['inner']], bpy.data.objects[HC['outer']]
    bo = bmesh.new(); bo.from_mesh(oo.data); bo.transform(oo.matrix_world); tree = BVHTree.FromBMesh(bo)
    rim = [v.co.copy() for v in bo.verts if v.is_boundary]
    from mathutils.kdtree import KDTree
    kd = KDTree(len(rim))
    for i, c in enumerate(rim): kd.insert(c, i)
    kd.balance()
    Mi = oi.matrix_world; bi = bmesh.new(); bi.from_mesh(oi.data); bi.verts.ensure_lookup_table()
    cov = {}
    for v in bi.verts:
        p = Mi @ v.co; q, n, _, d = tree.find_nearest(p, HC['depth'])
        ok = q is not None and kd.find(p)[2] > HC['margin']
        if ok:
            ray = tree.ray_cast(p + (q - p) * 0.0, (q - p).normalized() if d > 1e-6 else n, HC['depth'] * 1.5)
            ok = ray[0] is not None
        cov[v.index] = ok
    gone = [f for f in bi.faces if all(cov[v.index] for v in f.verts)]
    bmesh.ops.delete(bi, geom=gone, context='FACES')
    bi.to_mesh(oi.data); bi.free(); bo.free(); oi.data.update()
    report['hidden_' + HC['inner']] = len(gone)
# longer sleeves: in Marvelous the cuff stops against the avatar's hand, so extra pattern length only folds up on the forearm.
# Slide the forearm part of the sleeve down the arm axis (0 at `from_x`, `dist` at the cuff edge), then push any vertex that
# ends up inside the body (the hand) back out by `clear`
SS = lay.get('sleeve_slide')
if SS and SS.get('group') in bpy.data.objects:
    from mathutils import Vector, Matrix
    from mathutils.bvhtree import BVHTree
    o = bpy.data.objects[SS['group']]; Mw = o.matrix_world; Mn = Mw.inverted()
    body = BVHTree.FromPolygons(*(lambda V, F: (V, F))(*(lambda L: ([Vector(tuple(map(float, l.split()[1:4]))) for l in L if l.startswith('v ')],
                                [[int(t.split('/')[0]) - 1 for t in l.split()[1:]] for l in L if l.startswith('f ')]))(open(SS['body']).read().splitlines())))
    P = {v.index: Mw @ v.co for v in o.data.vertices}; slid = 0; pushed = 0
    for s in (1, -1):
        arm = [p for p in P.values() if s * p.x > SS['from_x']]
        c = sum(arm, Vector()) / len(arm)
        C = Matrix(((0, 0, 0), (0, 0, 0), (0, 0, 0)))
        for p in arm:
            d = p - c
            for i in range(3):
                for j in range(3): C[i][j] += d[i] * d[j]
        ax = Vector((1, 0, 0))
        for _ in range(50): ax = (C @ ax).normalized()       # principal axis of the forearm sleeve
        if ax.x * s < 0: ax = -ax                             # pointing towards the hand
        t = {k: (p - c).dot(ax) for k, p in P.items() if s * p.x > SS['from_x']}
        t0, t1 = min(t.values()), max(t.values())
        dist = SS['dist']
        if 'target_x' in SS:   # slide each cuff to the same place, whatever the simulation left
            end = [P[k] for k, tk in t.items() if tk > t1 - 0.01]
            ex = s * sum(p.x for p in end) / len(end)
            dist = max(0.0, (SS['target_x'] - ex) / max(abs(ax.x), 0.2))
        report.setdefault('sleeve_slide_mm', []).append(round(dist * 1000))
        for k, tk in t.items():
            f = (tk - t0) / max(t1 - t0, 1e-6)
            P[k] = P[k] + ax * (dist * f); slid += 1
            q, n, _, dd = body.find_nearest(P[k], 0.03)
            if q is not None:
                inside = (P[k] - q).dot(n) < 0
                if inside or dd < SS['clear']:
                    P[k] = q + n * SS['clear']; pushed += 1
    for v in o.data.vertices: v.co = Mn @ P[v.index]
    o.data.update(); report['sleeve_slide'] = [slid, pushed]
# gold watch chain (Albert): from the watch pocket mouth to a buttonhole, hanging a little, lying on the vest; a T-bar
# through the buttonhole. Points are pattern mm on a panel, found on the mesh through the relayout UVs
WC = lay.get('watch_chain')
if WC and 'Cloth' in bpy.data.objects:
    import math
    from mathutils import Vector, Matrix
    from mathutils.bvhtree import BVHTree
    co = bpy.data.objects['Cloth']; Mw = co.matrix_world
    bmc = bmesh.new(); bmc.from_mesh(co.data); bmc.transform(Mw); bmc.faces.ensure_lookup_table()
    tree = BVHTree.FromBMesh(bmc); uvl = bmc.loops.layers.uv.active
    du, dv = lay['cells'][WC['panel']]; AW_, AH_ = lay['atlas']
    def on_vest(x, z):
        t = Vector((((-x if WC.get('mirror') else x) / 1000 + du) / AW_, ((z - WC.get('z0', 1056)) / 1000 + dv) / AH_))
        for f in bmc.faces:
            ls = f.loops
            for i in range(1, len(ls) - 1):
                a, b, c = ls[0][uvl].uv, ls[i][uvl].uv, ls[i + 1][uvl].uv
                den = (b.y - c.y) * (a.x - c.x) + (c.x - b.x) * (a.y - c.y)
                if abs(den) < 1e-12: continue
                l1 = ((b.y - c.y) * (t.x - c.x) + (c.x - b.x) * (t.y - c.y)) / den
                l2 = ((c.y - a.y) * (t.x - c.x) + (a.x - c.x) * (t.y - c.y)) / den
                if l1 >= 0 and l2 >= 0 and l1 + l2 <= 1:
                    return ls[0].vert.co * l1 + ls[i].vert.co * l2 + ls[i + 1].vert.co * (1 - l1 - l2)
        return None
    A, B = on_vest(*WC['from']), on_vest(*WC['to'])
    report['watch_chain_ends'] = [list(map(lambda q: round(q, 4), A)) if A else None, list(map(lambda q: round(q, 4), B)) if B else None]
    if A and B:
        def surf(p, lift):
            q, n, _, _ = tree.find_nearest(p)
            if n.y > 0: n = -n                              # the front of the vest faces -y
            return q + n * lift, n
        # hang: straight line A→B dropped by a parabola of `sag`, then laid back on the vest surface
        N = 400; path = []
        for i in range(N + 1):
            t = i / N; p = A.lerp(B, t); p.z -= WC.get('sag', 0.02) * 4 * t * (1 - t)
            path.append(surf(p, 0.0)[0])
        L = [0.0]
        for i in range(1, len(path)): L.append(L[-1] + (path[i] - path[i - 1]).length)
        def at(s):
            for i in range(1, len(L)):
                if L[i] >= s:
                    k = (s - L[i - 1]) / max(L[i] - L[i - 1], 1e-9); return path[i - 1].lerp(path[i], k), (path[i] - path[i - 1]).normalized()
            return path[-1], (path[-1] - path[-2]).normalized()
        verts, faces = [], []
        def torus(c, X, Y, Z, ra, rb, rw, nu=10, nv=6):
            b0 = len(verts)
            for i in range(nu):
                a = 2 * math.pi * i / nu; ring = X * (ra * math.cos(a)) + Y * (rb * math.sin(a)); rd = (X * (math.cos(a) / ra) + Y * (math.sin(a) / rb)).normalized()
                for j in range(nv):
                    b = 2 * math.pi * j / nv; verts.append(c + ring + rd * (rw * math.cos(b)) + Z * (rw * math.sin(b)))
            for i in range(nu):
                for j in range(nv):
                    faces.append((b0 + i * nv + j, b0 + ((i + 1) % nu) * nv + j, b0 + ((i + 1) % nu) * nv + (j + 1) % nv, b0 + i * nv + (j + 1) % nv))
        def cyl(c, ax, r, h, n=10):
            ax = ax.normalized(); u_ = ax.orthogonal().normalized(); v_ = ax.cross(u_); b0 = len(verts)
            for e in (-0.5, 0.5):
                for i in range(n):
                    a = 2 * math.pi * i / n; verts.append(c + ax * (h * e) + (u_ * math.cos(a) + v_ * math.sin(a)) * r)
            for i in range(n): faces.append((b0 + i, b0 + (i + 1) % n, b0 + n + (i + 1) % n, b0 + n + i))
            faces.append(tuple(b0 + i for i in range(n))[::-1]); faces.append(tuple(b0 + n + i for i in range(n)))
        pitch = WC.get('pitch', 0.0042); wire = WC.get('wire', 0.00065); k = 0; s = pitch * 0.5
        while s < L[-1] - pitch * 0.3:
            c, T = at(s); q, n = surf(c, 0.0); c = q + n * (wire + 0.0012)
            X = T; Z = n if k % 2 == 0 else T.cross(n).normalized(); Y = Z.cross(X).normalized()
            torus(c, X, Y, Z, pitch * 0.62, pitch * 0.38, wire); s += pitch; k += 1
        # T-bar across the buttonhole, lying on the vest
        q, n = surf(B, 0.0); side = Vector((1, 0, 0)); side = (side - n * side.dot(n)).normalized()
        cyl(q + n * 0.0018, side, 0.0011, 0.020)
        for e in (-1, 1): cyl(q + n * 0.0018 + side * (0.0105 * e), side, 0.0014, 0.0018)
        # swivel ring where the chain goes into the watch pocket
        qa, na = surf(A, 0.0); Ta = at(0.0)[1]
        torus(qa + na * 0.0016, Ta, Ta.cross(na).normalized(), na, 0.0035, 0.0035, 0.0007)
        me = bpy.data.meshes.new('WatchChain'); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
        me.uv_layers.new(name='UVMap')
        for p in me.polygons: p.use_smooth = True
        ch = bpy.data.objects.new('WatchChain', me); bpy.context.scene.collection.objects.link(ch)
        me.materials.append(bpy.data.materials.new('M_Chain')); report['watch_chain'] = [k, len(me.polygons), round(L[-1], 3)]
    bmc.free()
# shoes fitted by shoe_fit.py (world metres, Epic's UVs): their own object and material slot, skinned with the rest in Unreal
if lay.get('shoes'):
    sj = json.load(open(lay['shoes']))
    me = bpy.data.meshes.new('Shoes'); me.from_pydata(sj['verts'], [], sj['faces']); me.update()
    uvl = me.uv_layers.new(name='UVMap')
    for poly in me.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            u_, v_ = sj['uvs'][me.loops[li].vertex_index]; uvl.data[li].uv = (u_, 1.0 - v_)   # Unreal V runs down
    if lay.get('shoes_flip'): me.flip_normals()
    so = bpy.data.objects.new('Shoes', me); bpy.context.scene.collection.objects.link(so)
    me.materials.append(bpy.data.materials.new('M_Shoes')); report['shoes'] = [len(me.vertices), len(me.polygons)]
    # Marvelous simulated the trousers without the shoes: lift the hem vertices that sank into the shoe back out of it
    # (along the shoe's surface normal, `shoes_clear` metres clear of the leather)
    tro = bpy.data.objects.get(lay.get('shoes_clear_group', 'Trousers'))
    if tro and lay.get('shoes_clear'):
        from mathutils.bvhtree import BVHTree
        clear = lay['shoes_clear']; bs = bmesh.new(); bs.from_mesh(me); tree = BVHTree.FromBMesh(bs)   # shoes are in world metres
        Mt = tro.matrix_world; Mn = Mt.inverted(); near = []
        for v in tro.data.vertices:
            p = Mt @ v.co
            if p.z > 0.2: continue
            hit = tree.find_nearest(p, 0.03)
            if hit[0] is not None: near.append((v, p, hit[0], hit[1].normalized()))
        # whatever way Epic's normals point, most hem vertices are outside the leather
        side = 1.0 if sum((p - q).dot(n) > 0 for _, p, q, n in near) >= len(near) / 2 else -1.0
        moved = 0
        for v, p, q, n in near:
            n = n * side; d = (p - q).dot(n)
            if d < clear: v.co = Mn @ (p + n * (clear - d)); moved += 1
        # at the heel the hem must hang behind the heel counter, outside the shoe, not inside the shoe opening: slice the
        # shoe at the vertex height and push rear hem vertices out past the shoe's outline in their direction
        import math
        from mathutils import Vector
        sv = [v.co.copy() for v in me.vertices]; heel = 0
        for v in (tro.data.vertices if lay.get('heel_slice') else []):   # off when Marvelous simulated with the shoes on
            p = Mt @ v.co
            if p.z > 0.16: continue
            sl_ = [q for q in sv if abs(q.z - p.z) < 0.006 and (q.x > 0) == (p.x > 0)]
            if len(sl_) < 8: continue
            c = sum(sl_, Vector()) / len(sl_)
            if p.y < c.y: continue                               # front half: the hem rests on the instep there
            a = math.atan2(p.y - c.y, p.x - c.x); r = math.hypot(p.x - c.x, p.y - c.y)
            rs = [math.hypot(q.x - c.x, q.y - c.y) for q in sl_ if abs((math.atan2(q.y - c.y, q.x - c.x) - a + math.pi) % (2 * math.pi) - math.pi) < 0.25]
            if rs and r < max(rs) + clear:
                k = (max(rs) + clear) / max(r, 1e-6); p.x = c.x + (p.x - c.x) * k; p.y = c.y + (p.y - c.y) * k
                v.co = Mn @ p; heel += 1
        bs.free(); tro.data.update(); report['shoes_clear'] = [len(near), moved, heel]
# (after the shoe clearance, so the facing is built on the final hem and is not pushed out through the leg)
# turned-up hem: Marvelous gives a single sheet with a knife-thin edge. Extrude the hem loop 2 mm inward (the fold) and then
# `depth` up inside the leg (the hem allowance), so the edge has a thickness and a facing shows from below
HF = lay.get('hem_facing')
if HF and HF.get('group') in bpy.data.objects:
    from mathutils import Vector
    o = bpy.data.objects[HF['group']]; Mw = o.matrix_world; Mn = Mw.inverted()
    bm = bmesh.new(); bm.from_mesh(o.data); uvl = bm.loops.layers.uv.active
    hem = [e for e in bm.edges if e.is_boundary and all((Mw @ v.co).z < HF.get('below', 0.3) for v in e.verts)]
    hv = {v for e in hem for v in e.verts}
    uv_of = {}
    for v in hv:
        for l in v.link_loops: uv_of[v.index] = l[uvl].uv.copy(); break
    cen = {}
    for s in (1, -1):
        ps = [Mw @ v.co for v in hv if s * (Mw @ v.co).x > 0]
        if ps: cen[s] = sum(ps, ps[0] * 0) / len(ps)
    def inward(p):
        c = cen[1 if p.x > 0 else -1]; d = (c - p); d.z = 0; return d.normalized() if d.length > 1e-6 else d
    from mathutils.bvhtree import BVHTree
    bw = bm.copy(); bw.transform(Mw); leg = BVHTree.FromBMesh(bw); bw.free()   # the leg as simulated, before the facing
    edges, src = hem, {v: v for v in hv}
    for step, (inw, up) in enumerate(((HF.get('fold', 0.002), 0.0), (0.0005, HF.get('depth', 0.035)))):
        ret = bmesh.ops.extrude_edge_only(bm, edges=edges)
        nv = [g for g in ret['geom'] if isinstance(g, bmesh.types.BMVert)]
        ne = [g for g in ret['geom'] if isinstance(g, bmesh.types.BMEdge) and all(v in nv for v in g.verts)]
        nf = [g for g in ret['geom'] if isinstance(g, bmesh.types.BMFace)]
        for v in nv:
            # the vertex it came from: the old boundary vertex at the same place
            orig = min((w for w in src if (w.co - v.co).length < 1e-7), key=lambda w: 0, default=None)
            p = Mw @ v.co; p = p + inward(p) * inw
            if up:
                # follow the inside of the leg up, not the vertical: above a break the cloth leans back towards the shin
                q, n, _, _ = leg.find_nearest(p + Vector((0, 0, up)))
                c = cen[1 if q.x > 0 else -1]; h = c - q; h.z = 0
                if n.dot(h) < 0: n = -n
                p = q + n * 0.0025
            v.co = Mn @ p
            if orig is not None: src[v] = src[orig]
        for f in nf:
            for l in f.loops:
                ov = src.get(l.vert)
                if ov is not None and ov.index in uv_of: l[uvl].uv = uv_of[ov.index]
        edges = ne; src = {v: src[v] for v in nv if v in src}
    bm.normal_update(); bm.to_mesh(o.data); bm.free(); o.data.update()
    for p in o.data.polygons: p.use_smooth = True
    report['hem_facing'] = len(hem)
for o in bpy.context.scene.objects: o.select_set(o.type == 'MESH')
bpy.ops.export_scene.fbx(filepath=dst, use_selection=True, mesh_smooth_type='FACE', add_leaf_bones=False, bake_anim=False)
print('RELAYOUT', json.dumps(report))
