# collision avatar for Marvelous: MetaHuman body + the shoes with their openings closed (cloth must not fall into the shoe mouth)
import bpy, bmesh, json
B = 'C:/Users/User/Documents/ChatGPT/MeridianSociety/Saved/ClaudeWardrobe/'
sj = json.load(open(B + 'mdvest5/shoes_arthur.json'))
bm = bmesh.new()
vs = [bm.verts.new(v) for v in sj['verts']]
for f in sj['faces']:
    try: bm.faces.new([vs[i] for i in f])
    except ValueError: pass
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0002)
nb = sum(1 for e in bm.edges if e.is_boundary)
r = bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
bmesh.ops.triangulate(bm, faces=r['faces'])
print('CAP boundary', nb, '->', sum(1 for e in bm.edges if e.is_boundary), 'filled', len(r['faces']))
# fairing: the convex hull of each shoe's collar and the ankle 4-5 cm above it, so the trouser hem slides down outside
# the heel counter instead of hooking on its top edge
body = [tuple(map(float, l.split()[1:4])) for l in open('C:/Users/User/Documents/ChatGPT/MeridianSociety/Saved/Blender/arthur_body.obj') if l.startswith('v ')]
from mathutils import Vector
for s in (1, -1):
    sv = [v.co.copy() for v in bm.verts if s * v.co.x > 0]
    top = max(v.z for v in sv); cx = sum(v.x for v in sv) / len(sv)
    cy = sum(v.y for v in sv) / len(sv)
    ring = [v for v in sv if v.z > top - 0.015 or (v.y > cy and v.z > 0.025)]   # collar + the whole heel above the sole
    ank = [Vector(p) for p in body if top + 0.04 < p[2] < top + 0.05 and abs(p[0] - cx) < 0.08]
    hb = bmesh.new(); hv = [hb.verts.new(p) for p in ring + ank]
    bmesh.ops.convex_hull(hb, input=hv)
    for v in [v for v in hb.verts if not v.link_faces]: hb.verts.remove(v)
    m = {}
    for v in hb.verts: m[v] = bm.verts.new(v.co)
    for f in hb.faces: bm.faces.new([m[v] for v in f.verts])
    print('FAIR', s, 'top', round(top, 3), 'ring', len(ring), 'ankle', len(ank), 'faces', len(hb.faces)); hb.free()
bm.verts.index_update()
src = open(B + 'marvelous/avatars/MH_arthur.obj').read().splitlines()
nv = sum(1 for l in src if l.startswith('v '))
out = ['# Arthur MetaHuman body + the fitted Oxford shoes with closed openings (collision only). cm, Y up, facing +Z']
out += [l for l in src if not l.startswith('#')]
out.append('o Shoes')
for v in bm.verts: out.append('v %.4f %.4f %.4f' % (v.co.x * 100, v.co.z * 100, -v.co.y * 100))
for f in bm.faces: out.append('f ' + ' '.join(str(nv + 1 + v.index) for v in f.verts))
open(B + 'marvelous/avatars/MH_arthurshod.obj', 'w').write('\n'.join(out) + '\n')
