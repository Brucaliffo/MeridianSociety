"""Cycles comparison render. argv: prefix mode(rest|natural)"""
import bpy, sys, os, math, mathutils
sys.path.insert(0, os.path.dirname(__file__)); import tlib
args = sys.argv[sys.argv.index('--') + 1:]; prefix, mode = args[0], args[1]
a = tlib.arm()
if mode == 'natural': tlib.natural_standing()
else: tlib.mute_rig_constraints(); tlib.reset_pose(); a.data.pose_position = 'REST'
b = bpy.data.objects.get('Arthur body (full)')
if b: b.hide_render = True
for o in bpy.data.objects:
    if o.type == 'LIGHT': o.hide_render = True
sc = bpy.context.scene; sc.render.engine = 'CYCLES'
pr = bpy.context.preferences.addons['cycles'].preferences
for t in ('OPTIX', 'CUDA'):
    try:
        pr.compute_device_type = t; pr.get_devices(); [setattr(d, 'use', True) for d in pr.devices]; break
    except Exception: pass
sc.cycles.device = 'GPU'; sc.cycles.samples = 96; sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.resolution_x, sc.render.resolution_y = 800, 1200
w = bpy.data.worlds.new('Studio'); sc.world = w; w.use_nodes = True
bg = next((n for n in w.node_tree.nodes if n.type == 'BACKGROUND'), None) or w.node_tree.nodes.new('ShaderNodeBackground')
out = next((n for n in w.node_tree.nodes if n.type == 'OUTPUT_WORLD'), None) or w.node_tree.nodes.new('ShaderNodeOutputWorld')
w.node_tree.links.new(bg.outputs[0], out.inputs[0])
bg.inputs['Color'].default_value = (0.20, 0.20, 0.21, 1); bg.inputs['Strength'].default_value = 0.35
def light(name, loc, energy, size, color=(1, 0.95, 0.9)):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy; ld.size = size; ld.color = color
    lo = bpy.data.objects.new(name, ld); sc.collection.objects.link(lo); lo.location = loc
    lo.rotation_euler = (mathutils.Vector((0, 0.15, 1.0)) - mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
light('K', (-1.6, -2.2, 2.4), 420, 1.6); light('F', (2.0, -1.6, 1.4), 110, 2.0, (0.85, 0.9, 1)); light('R', (0.6, 2.2, 2.2), 380, 1.2)
cam = tlib.camera(); cam.data.type = 'PERSP'; cam.data.lens = 85
c = mathutils.Vector((0.0, 0.16, 0.86))
for yaw in (0, 35, 90, 180):
    r = math.radians(yaw); cam.location = c + mathutils.Vector((3.95 * math.sin(r), -3.95 * math.cos(r), 0.25))
    cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(tlib.OUT, f'{prefix}_{yaw:03d}.png'); bpy.ops.render.render(write_still=True)
