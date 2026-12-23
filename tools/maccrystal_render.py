#!/usr/bin/env python3.11
"""Render the MacCrystal lattice midsole (meshes from tools/maccrystal_midsole.py) in Cycles.

usage: /usr/bin/python3.11 tools/maccrystal_render.py MESHDIR OUT.png MODE W H SPP
MODE: hero | exploded | clay | macro
Writes OUT.png and, for exploded, OUT.json with the image positions of the part call-outs.
"""
import sys, json, math
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

MD, OUT, MODE = sys.argv[1], sys.argv[2], sys.argv[3]
W, H, SPP = int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = SPP
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 8
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.film_transparent = False
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'None'
sc.view_settings.exposure = -1.0

def hexrgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1,)

def mat(name, hexc, rough, spec=0.5, sss=0.0, coat=0.0, bump=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = hexrgb(hexc)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = spec
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = (1.0, 0.35, 0.2)
        b.inputs['Subsurface Scale'].default_value = 0.6
    if coat:
        b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.25
    if bump:
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 900; n.inputs['Detail'].default_value = 2
        bm = nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = bump; bm.inputs['Distance'].default_value = 0.0004
        nt.links.new(n.outputs['Fac'], bm.inputs['Height']); nt.links.new(bm.outputs['Normal'], b.inputs['Normal'])
    return m

clay = MODE == 'clay'
M_MID = mat('mid', '#B8B4AC' if clay else '#FF5A1F', 0.42, 0.45, sss=0 if clay else 0.06)
M_OUT = mat('out', '#B8B4AC' if clay else '#1B1B1D', 0.72, 0.4, bump=0 if clay else 0.25)
M_SOCK = mat('sock', '#B8B4AC' if clay else '#B3AB9E', 0.88, 0.3, bump=0 if clay else 0.35)

def load(fn, m, dz=0.0):
    bpy.ops.wm.ply_import(filepath=f'{MD}/{fn}')
    o = bpy.context.selected_objects[0]
    o.scale = (0.001, 0.001, 0.001)          # mm -> m
    o.location.z += dz * 0.001
    bpy.ops.object.transform_apply(location=True, scale=True)
    bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    return o

ex = MODE == 'exploded'
mid = load('midsole.ply', M_MID)
out = load('outsole.ply', M_OUT, -46 if ex else 0)
sock = load('sockliner.ply', M_SOCK, 62 if ex else 0)
parts = [mid, out, sock]

# centre the product on the origin in plan
cx, cy = 0.140, 0.0
for o in parts:
    o.location.x -= cx; o.location.y -= cy
zmin = min((o.matrix_world @ Vector(v)).z for o in [out] for v in o.bound_box)
for o in parts:
    o.location.z -= zmin

# ---------- set: dark graphite sweep ----------
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0))
floor = bpy.context.active_object
bpy.ops.object.modifier_add(type='SOLIDIFY')
fm = bpy.data.materials.new('sweep'); fm.use_nodes = True
fb = fm.node_tree.nodes['Principled BSDF']
fb.inputs['Base Color'].default_value = hexrgb('#E7E2D9' if clay else '#18181A')
fb.inputs['Roughness'].default_value = 0.9
floor.data.materials.append(fm)
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 1.2, 1.5), rotation=(math.radians(90), 0, 0))
wall = bpy.context.active_object; wall.data.materials.append(fm)
# bend between floor and wall is hidden by a long lens and a low camera
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.004, 0.004, 0.005, 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0

def area(name, loc, rot, size, energy, color=(1, 1, 1), sx=None):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = energy; l.color = color
    l.shape = 'RECTANGLE'; l.size = size; l.size_y = sx or size
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    return o

def aim(o, tgt=(0, 0, 0.02)):
    d = Vector(tgt) - o.location
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

prod = bpy.data.collections.new('prod'); sc.collection.children.link(prod)
for o in parts:
    for c in o.users_collection: c.objects.unlink(o)
    prod.objects.link(o)

# key: big soft box high camera-left, front
k = area('key', (-0.95, -0.55, 0.42), (0, 0, 0), 0.9, 55, sx=0.6); aim(k)
# fill: weak, camera-right, low
f = area('fill', (0.9, -0.6, 0.25), (0, 0, 0), 1.2, 6); aim(f)
# rims: behind, linked to the product only
r1 = area('rim', (0.35, 0.85, 0.35), (0, 0, 0), 0.25, 40, sx=1.0); aim(r1, (0, 0, 0.03))
r2 = area('rim2', (-0.6, 0.6, 0.18), (0, 0, 0), 0.2, 20, sx=0.8); aim(r2, (0, 0, 0.02))
for r in (r1, r2):
    try:
        r.light_linking.receiver_collection = prod
    except Exception:
        pass
# top strip for a softbox line on the sockliner / skin
t = area('top', (0.0, -0.1, 1.1), (0, 0, 0), 1.4, 2.5, sx=0.25); aim(t)

# ---------- camera ----------
cam = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
cam.sensor_width = 36
if MODE in ('hero', 'clay', 'herotop'):
    cam.lens = 105; co.location = (0.40, -0.86, 0.27); aim(co, (0.0, 0.0, 0.026))
    if MODE == 'herotop':   # desktop hero: product in the upper part of the frame, type sits below
        cam.lens = 92; cam.shift_y = -0.13
elif MODE == 'herom':       # phone hero, 6:5
    cam.lens = 132; co.location = (0.62, -0.80, 0.30); aim(co, (0.0, 0.0, 0.024)); cam.shift_x = 0.05
elif MODE == 'exploded':
    cam.lens = 115; co.location = (0.60, -1.15, 0.62); aim(co, (0.0, 0.0, 0.055))
elif MODE == 'macro':
    cam.lens = 100; co.location = (0.02, -0.40, 0.09); aim(co, (0.05, -0.03, 0.02))
cam.dof.use_dof = MODE == 'macro'
if MODE == 'macro':
    cam.dof.focus_distance = 0.40; cam.dof.aperture_fstop = 8

sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)

if ex:
    # call-out anchors: right end of each part, in image pixels (y from top)
    pts = {}
    dg = bpy.context.evaluated_depsgraph_get()
    for key, o, frac in (('1', sock, 0.30), ('2', mid, 0.30), ('3', out, 0.30)):
        vs = [o.matrix_world @ Vector(v) for v in o.bound_box]
        x = min(v.x for v in vs) + frac * (max(v.x for v in vs) - min(v.x for v in vs))
        z = max(v.z for v in vs)
        p = world_to_camera_view(sc, co, Vector((x, min(v.y for v in vs) + 0.02, z)))
        pts[key] = [p.x * W, (1 - p.y) * H]
    json.dump(pts, open(OUT.rsplit('.', 1)[0] + '.json', 'w'))
print('done', OUT)
