"""Node Kit '03 3D' card: one colourway as a lit product shot, from the real model (node-kit/data/nodekit.glb), Blender Cycles.
Colours come from the configurator's WAYS table in node-kit/nodekit.js (same as tools/nodekit_way_render.py).
The snack pod is left off (it is an accessory, not part of every build) so the top tube reads as one line.
Light: pale paper cove graded darker toward the top, one large soft key from the front left, a long thin strip
softbox in front and above that lays a line along each gloss tube, fill under a tenth of the key, contact shadows.
Standard view transform so the builder hex values read true.
usage: /usr/bin/python3.11 tools/nodekit_card_light.py OUT.png [W H SPP]   env WAY (Night shift)  EXP (0)
"""
import sys, os, math, re
import bpy
from mathutils import Vector

OUT = sys.argv[1]
W = int(sys.argv[2]) if len(sys.argv) > 2 else 1600
H = int(sys.argv[3]) if len(sys.argv) > 3 else 1000
SPP = int(sys.argv[4]) if len(sys.argv) > 4 else 64
E = os.environ.get
WAY = E('WAY', 'Night shift')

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
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.view_settings.exposure = float(E('EXP', '0'))

# the snack pod is an accessory: left off for this shot
for o in list(bpy.data.objects):
    if o.name.startswith('acc_pod'):
        bpy.data.objects.remove(o, do_unlink=True)

MAP = {'Frame · Bone': ('frame', .30), 'Lug · Graphite': ('joint', .32), 'Shoe · PA12-GF yellow': ('clip', .5),
       'Latch · Hot orange': ('latch', .45), 'Tan wall': ('touch', .6), 'Saddle': ('touch', .5),
       'Your bottle': ('acc', .3)}
for mt in bpy.data.materials:
    if not mt.node_tree: continue
    p = next((n for n in mt.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not p: continue
    if mt.name in MAP:
        part, r = MAP[mt.name]
        for l in list(p.inputs['Base Color'].links): mt.node_tree.links.remove(l)
        p.inputs['Base Color'].default_value = lin(WC[part]); p.inputs['Roughness'].default_value = r
        if part in ('frame', 'joint'):
            p.inputs['Coat Weight'].default_value = 1.0; p.inputs['Coat Roughness'].default_value = .04
    if mt.name == 'Tyre':
        for l in list(p.inputs['Base Color'].links): mt.node_tree.links.remove(l)
        p.inputs['Base Color'].default_value = lin('#161616'); p.inputs['Roughness'].default_value = .78
    if mt.name == 'Black parts':
        p.inputs['Roughness'].default_value = .35

for o in bpy.data.objects:
    if o.type == 'MESH':
        for poly in o.data.polygons: poly.use_smooth = True

objs = [o for o in bpy.data.objects if o.type == 'MESH']
lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
for o in objs:
    for c in o.bound_box:
        v = o.matrix_world @ Vector(c); lo = Vector(map(min, lo, v)); hi = Vector(map(max, hi, v))
ctr = (lo + hi) / 2; size = hi - lo; ground = lo.z

# pale paper cove: floor that bends up into a back wall, graded darker toward the top (object z)
bpy.ops.mesh.primitive_plane_add(size=1)
cove = bpy.context.active_object; me = cove.data
import bmesh
bm = bmesh.new()
R, X0, X1 = 1.1, ctr.x - 6, ctr.x + 6
prof = [(-6.0, 0.0)] + [(1.6 + R * math.sin(a), R - R * math.cos(a)) for a in [i * (math.pi / 2) / 16 for i in range(17)]] + [(1.6 + R, 5.0)]
rows = []
for y, z in prof:
    rows.append([bm.verts.new((x, ctr.y + y, ground + z)) for x in (X0, X1)])
for a, b in zip(rows, rows[1:]):
    bm.faces.new((a[0], a[1], b[1], b[0]))
bm.to_mesh(me); bm.free()
for poly in me.polygons: poly.use_smooth = True
mc = bpy.data.materials.new('cove'); mc.use_nodes = True; nt = mc.node_tree
pc = nt.nodes['Principled BSDF']; pc.inputs['Roughness'].default_value = .9; pc.inputs['Specular IOR Level'].default_value = .15
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); ramp = nt.nodes.new('ShaderNodeValToRGB')
mr = nt.nodes.new('ShaderNodeMapRange')
mr.inputs['From Min'].default_value = ground; mr.inputs['From Max'].default_value = ground + float(E('GRADTOP', '2.4'))
nt.links.new(tc.outputs['Object'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
nt.links.new(mr.outputs['Result'], ramp.inputs['Fac'])
ramp.color_ramp.elements[0].color = lin(E('PAPER', '#DCD6CB')); ramp.color_ramp.elements[1].color = lin(E('PAPER_TOP', '#A9A397'))
if E('WALL'):                                              # floor colour -> paler wall -> slightly darker top
    el = ramp.color_ramp.elements.new(float(E('WALLAT', '.3'))); el.color = lin(E('WALL'))
mr2 = nt.nodes.new('ShaderNodeMapRange')            # floor darkens toward the camera (front falloff)
mr2.inputs['From Min'].default_value = ctr.y - 1.3; mr2.inputs['From Max'].default_value = ctr.y + .2
mr2.inputs['To Min'].default_value = float(E('FRONT', '.55')); mr2.inputs['To Max'].default_value = 1.0
nt.links.new(sep.outputs['Y'], mr2.inputs['Value'])
mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
nt.links.new(ramp.outputs['Color'], mul.inputs[6]); nt.links.new(mr2.outputs['Result'], mul.inputs[7])
nt.links.new(mul.outputs[2], pc.inputs['Base Color'])
me.materials.append(mc)

w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = lin('#D8D2C6'); w.node_tree.nodes['Background'].inputs[1].default_value = float(E('WORLD', '.08'))

def area(name, e, sx, sy, loc, aim, col=(1, 1, 1), shape='RECTANGLE'):
    a = bpy.data.lights.new(name, 'AREA'); a.energy = e; a.shape = shape; a.size = sx; a.size_y = sy; a.color = col
    o = bpy.data.objects.new(name, a); bpy.context.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o

KEY = float(E('KEY', '1400'))
# key: large soft box front left, high
area('key', KEY, float(E('KEYS', '2.4')), float(E('KEYS', '2.4')), ctr + Vector((float(E('KX', '1.9')), float(E('KY', '-2.3')), float(E('KZ', '2.0')))), ctr + Vector((0, 0, -.1)), (1, .97, .92))
# long strip in front and above: one line along each gloss tube (runs along the bike's long axis)
st = area('strip', float(E('STRIP', '700')), 3.6, .12, ctr + Vector((0, -2.6, 1.7)), ctr + Vector((0, 0, .15)))
# second, lower strip for the down tube and fork
area('strip2', float(E('STRIP2', '300')), 3.0, .10, ctr + Vector((-.2, -2.8, .55)), ctr + Vector((0, 0, .2)))
# a soft glow on the wall behind the bike, so the black frame stands against pale paper
if float(E('GLOW', '0')) > 0:
    area('glow', float(E('GLOW')), 3.0, 1.2, ctr + Vector((0, .9, -.25)), ctr + Vector((0, 2.7, .5)))
# a third, high strip for the top tube line
if float(E('STRIP3', '0')) > 0:
    area('strip3', float(E('STRIP3')), 4.5, .22, ctr + Vector((.1, -1.6, 2.6)), ctr + Vector((.1, 0, .3)))
# the top-tube rail sat 4 mm above the tube in the model (a modelling gap): seat it on the tube
for o in bpy.data.objects:
    if o.name == 'frame_rail_top': o.location.z -= float(E('RAILDROP', '.0055'))
# fill from camera side, under a tenth of the key
area('fill', KEY * float(E('FILLK', '.08')), 3.0, 3.0, ctr + Vector((-2.4, -2.6, .7)), ctr, (.92, .95, 1))
# soft top bounce for the floor shadow shape
area('top', float(E('TOP', '250')), float(E('TOPS', '2.2')), float(E('TOPS', '1.2'))*.55, ctr + Vector((.2, .4, 3.2)), ctr + Vector((.2, .4, 0)))

cam = bpy.data.cameras.new('c'); cam.lens = float(E('LENS', '60'))
co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co
co.location = ctr + Vector((1.05, -3.6, .22))
tgt = ctr + Vector((0.02, 0, .0))
co.rotation_euler = (tgt - co.location).to_track_quat('-Z', 'Y').to_euler()
cam.shift_y = float(E('SHIFTY', '0.02'))
sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
print('ground', ground, 'lo', tuple(lo)); print('card', WAY, WC, 'size', tuple(round(x, 2) for x in size))
bpy.ops.render.render(write_still=True)
print('wrote', OUT)
