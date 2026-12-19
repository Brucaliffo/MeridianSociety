# preview renders of an outfit's pieces on its body (Blender, metres = cm * 0.01)
import bpy, os, json, math, numpy as np
from mathutils import Vector
import wlib

COLORS = {0: (0.05, 0.05, 0.06, 1), 1: (0.25, 0.25, 0.27, 1), 2: (0.08, 0.08, 0.09, 1), 3: (0.85, 0.84, 0.8, 1), 4: (0.03, 0.03, 0.035, 1),
          5: (0.06, 0.04, 0.03, 1), 6: (0.02, 0.02, 0.02, 1), 7: (0.5, 0.5, 0.5, 1), 8: (0.9, 0.9, 0.88, 1), 9: (0.6, 0.45, 0.2, 1), 10: (0.12, 0.12, 0.14, 1)}


def load_piece(name, coll):
    p = os.path.join(wlib.OUT, 'pieces', name + '.json')
    if not os.path.exists(p): return None
    d = json.load(open(p)); V = np.array(d['v']) * 0.01
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], d['f']); me.update()
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    mats = sorted(set(d['m']))
    for m in mats:
        mt = bpy.data.materials.get('m%d' % m) or bpy.data.materials.new('m%d' % m); mt.diffuse_color = COLORS.get(m, (0.5, 0.5, 0.5, 1)); me.materials.append(mt)
    idx = {m: i for i, m in enumerate(mats)}
    for poly, m in zip(me.polygons, d['m']): poly.material_index = idx[m]; poly.use_smooth = True
    return o


def preview(outfit, bodyname, pieces, tag=''):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    d = json.load(open(os.path.join(wlib.OUT, 'bodies', bodyname + '.json')))
    me = bpy.data.meshes.new('body'); me.from_pydata((np.array(d['v']) * 0.01).tolist(), [], d['t']); me.update()
    bo = bpy.data.objects.new('body', me); sc.collection.objects.link(bo)
    for p in me.polygons: p.use_smooth = True
    mt = bpy.data.materials.new('skin'); mt.diffuse_color = (0.75, 0.6, 0.52, 1); me.materials.append(mt)
    for p in pieces: load_piece('%s_%s_%s' % (outfit, bodyname, p), sc.collection)
    sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'
    sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_shadows = False
    sc.render.resolution_x, sc.render.resolution_y = 700, 1100
    cam = bpy.data.objects.new('C', bpy.data.cameras.new('C')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 60
    H = np.array(d['v'])[:, 2].max() * 0.01
    out = []
    for yaw in (0, 40, 90, 180):
        r = math.radians(yaw); dd = 3.6; c = Vector((0, 0.05, H * 0.55))
        cam.location = (c.x + dd * math.sin(r), c.y + dd * math.cos(r), c.z + 0.1)
        cam.rotation_euler = (math.radians(88.4), 0, math.radians(180) - r)
        f = os.path.join(wlib.OUT, 'img', 'pv_%s_%s%s_%03d.png' % (outfit, bodyname, tag, yaw)); sc.render.filepath = f
        bpy.ops.render.render(write_still=True); out.append(f)
    for tag2, yaw, cz, lens in (('chest', 20, H * 0.75, 130), ('feet', 30, 0.12, 120), ('back', 160, H * 0.7, 110)):
        r = math.radians(yaw); dd = 3.6; c = Vector((0, 0.05, cz))
        cam.data.lens = lens; cam.location = (c.x + dd * math.sin(r), c.y + dd * math.cos(r), c.z + 0.05)
        cam.rotation_euler = (math.radians(89.2), 0, math.radians(180) - r)
        f = os.path.join(wlib.OUT, 'img', 'pv_%s_%s%s_%s.png' % (outfit, bodyname, tag, tag2)); sc.render.filepath = f
        bpy.ops.render.render(write_still=True); out.append(f)
    return out
