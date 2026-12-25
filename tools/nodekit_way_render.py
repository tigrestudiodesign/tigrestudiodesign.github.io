"""Node Kit: colourway studio render from the real model (node-kit/data/nodekit.glb), Cycles.
Colours come from the configurator's WAYS table in node-kit/nodekit.js, so a render matches the builder.
usage: python3 tools/nodekit_way_render.py "<Way name>" <out.png> [W H spp dark|light]
"""
import sys, math, re, json
import bpy
from mathutils import Vector

WAY = sys.argv[1]; OUT = sys.argv[2]
W = int(sys.argv[3]) if len(sys.argv) > 3 else 2560
H = int(sys.argv[4]) if len(sys.argv) > 4 else 1440
SPP = int(sys.argv[5]) if len(sys.argv) > 5 else 96
BG = sys.argv[6] if len(sys.argv) > 6 else 'dark'

js = open('node-kit/nodekit.js').read()
m = re.search(r"'" + re.escape(WAY) + r"':\{([^}]*)\}", js)
WC = dict(re.findall(r"(\w+):'(#[0-9A-Fa-f]{6})'", m.group(1)))

def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='node-kit/data/nodekit.glb')
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = W, H
import os
if os.environ.get('NK_VIEW') == 'Standard':   # CMF sheet: brand hex read true (AgX bleaches orange)
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    sc.view_settings.exposure = float(os.environ.get('NK_EXP', '0'))
else:
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'

# material -> configurator part (roughness tuned per material)
MAP = {'Frame · Bone': ('frame', .32), 'Lug · Graphite': ('joint', .35), 'Shoe · PA12-GF yellow': ('clip', .55),
       'Latch · Hot orange': ('latch', .45), 'Tan wall': ('touch', .6), 'Saddle': ('touch', .55),
       'Your bottle': ('acc', .3)}
for mt in bpy.data.materials:
    if not mt.node_tree: continue
    p = next((n for n in mt.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not p: continue
    if mt.name in MAP:
        part, r = MAP[mt.name]
        for l in list(p.inputs['Base Color'].links): mt.node_tree.links.remove(l)
        p.inputs['Base Color'].default_value = lin(WC[part]); p.inputs['Roughness'].default_value = r
        if part in ('frame', 'joint'): p.inputs['Coat Weight'].default_value = .6; p.inputs['Coat Roughness'].default_value = .08
    if mt.name == 'Snack pod':                # builder rule: pod follows the clip colour, yellow when clips are black
        for l in list(p.inputs['Base Color'].links): mt.node_tree.links.remove(l)
        p.inputs['Base Color'].default_value = lin('#F2C14E' if WC['clip'].upper() == '#0B0B0C' else WC['clip'])
    if mt.name == 'Tyre':
        for l in list(p.inputs['Base Color'].links): mt.node_tree.links.remove(l)
        p.inputs['Base Color'].default_value = lin('#141414'); p.inputs['Roughness'].default_value = .8

# tyre wall band (the builder draws it as a thin torus inside the tyre: WR-.03, r .006, colour 'wall')
if os.environ.get('NK_WALL') == '1':
    mw = bpy.data.materials.new('wall'); mw.use_nodes = True
    pw = mw.node_tree.nodes['Principled BSDF']; pw.inputs['Base Color'].default_value = lin(WC['wall']); pw.inputs['Roughness'].default_value = .75
    for t in [o for o in bpy.data.objects if o.name.startswith('wheel_') and o.name.endswith('_tyre')]:
        ps = [t.matrix_world @ Vector(c) for c in t.bound_box]
        lo_ = Vector(map(min, *ps)); hi_ = Vector(map(max, *ps)); dim = hi_ - lo_; c = (lo_ + hi_) / 2
        thin = min(range(3), key=lambda i: dim[i]); WRr = max(dim) / 2
        rot = {0: (0, math.pi / 2, 0), 1: (math.pi / 2, 0, 0), 2: (0, 0, 0)}[thin]
        for sgn in (-1, 1):
            off = Vector((0, 0, 0)); off[thin] = sgn * .0105
            bpy.ops.mesh.primitive_torus_add(major_radius=WRr - .027, minor_radius=.0075, major_segments=160, minor_segments=24, location=c + off, rotation=rot)
            bpy.context.active_object.data.materials.append(mw); bpy.ops.object.shade_smooth()

objs = [o for o in bpy.data.objects if o.type == 'MESH']
lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
for o in objs:
    for c in o.bound_box:
        v = o.matrix_world @ Vector(c); lo = Vector(map(min, lo, v)); hi = Vector(map(max, hi, v))
ctr = (lo + hi) / 2; size = hi - lo
up_z = size.z > size.y * .9            # glTF import gives Z-up
ground = lo.z

# cyclorama: floor + curved back
bg = lin('#0E0E10') if BG == 'dark' else lin('#E9E4DA')
bpy.ops.mesh.primitive_plane_add(size=40, location=(ctr.x, ctr.y, ground))
fl = bpy.context.active_object
mf = bpy.data.materials.new('floor'); mf.use_nodes = True
pf = mf.node_tree.nodes['Principled BSDF']; pf.inputs['Base Color'].default_value = bg; pf.inputs['Roughness'].default_value = .38
fl.data.materials.append(mf)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = bg; w.node_tree.nodes['Background'].inputs[1].default_value = float(os.environ.get('NK_WORLD', '.35'))

L = max(size.x, size.y)
def area(name, e, s, loc, col=(1, 1, 1)):
    a = bpy.data.lights.new(name, 'AREA'); a.energy = e; a.size = s; a.color = col
    o = bpy.data.objects.new(name, a); bpy.context.collection.objects.link(o); o.location = loc
    o.rotation_euler = (ctr - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

# long axis of the bike
ax = Vector((1, 0, 0)) if size.x >= size.y else Vector((0, 1, 0))
side = Vector((0, 1, 0)) if size.x >= size.y else Vector((1, 0, 0))
area('key', float(os.environ.get('NK_KEY', '900')), 2.2, ctr + side * -2.4 + ax * 1.2 + Vector((0, 0, 2.2)), (1, .96, .9))
area('fill', 220, 3.0, ctr + side * -2.0 + ax * -2.2 + Vector((0, 0, .9)), (.9, .95, 1))
area('rim', 520, 1.2, ctr + side * 2.4 + ax * -1.4 + Vector((0, 0, 1.9)), (1, .55, .3) if BG == 'dark' and os.environ.get('NK_VIEW') != 'Standard' else (1, 1, 1))
area('top', 300, 3.0, ctr + Vector((0, 0, 3.0)))

cam = bpy.data.cameras.new('c'); cam.lens = float(os.environ.get('NK_LENS', '58'))
co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co
co.location = ctr + side * -3.55 + ax * 1.35 + Vector((0, 0, .32))
tgt = ctr + Vector((0, 0, .02))
co.rotation_euler = (tgt - co.location).to_track_quat('-Z', 'Y').to_euler()
cam.dof.use_dof = True; cam.dof.focus_distance = (tgt - co.location).length; cam.dof.aperture_fstop = 8
sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
print('way', WAY, WC, 'size', tuple(round(x, 2) for x in size))
bpy.ops.render.render(write_still=True)
print('wrote', OUT)
