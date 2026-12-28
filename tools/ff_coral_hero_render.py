"""FOUND FORMS · CORAL PAIR as a lit product shot (Blender Cycles).
Geometry: the two closed growth curves from the page's own coral rule (tools/ff_export.js runs found-forms/live.js,
seeds 0 and 1, width 8.5, 4000 steps), smoothed the way the page draws them, scaled to the 110 mm TARGET size and
extruded to the CMF table's gauges: A = 3 mm cast acrylic, Tigre Orange, polished edge; B = 1.5 mm aluminium,
bead-blast + Sky anodise. Edges get a 0.3 mm / 0.2 mm round. Nothing here has been cut: it is a render of the rule.

Light: one large soft key from camera-left, a large dim overhead panel for the metal to reflect, a weak fill (about a tenth), a rim from behind-right linked to the two
parts only, a graded sweep that darkens toward the back, contact shadows from the key.
usage: /usr/bin/python3.11 tools/ff_coral_hero_render.py GEOM.json OUT.png [W H SPP]
GEOM: tools/ff_coral_make/coral.js output (the full solve the nest drawing uses), as {"coral":[circle, free]}.
Shipped look: KEY=7 RIM=5 DIST=.63 CAM_EL=55, 1800x1200 128 spp, dithered to webp.   env CAM_EL CAM_AZ LENS KEY RIM EXPO
"""
import sys, os, math, json, numpy as np, bpy
from mathutils import Vector

G = json.load(open(sys.argv[1])); OUT = sys.argv[2]
W, H, SPP = (int(x) for x in (sys.argv[3:6] or (1800, 1200, 96)))
E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene

def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]+[1]

def smooth(P, k=2):
    P = np.array(P, float)
    for _ in range(k):
        Q = np.roll(P, -1, 0); P = np.stack([.75*P+.25*Q, .25*P+.75*Q], 1).reshape(-1, 2)
    return P

# ---------- materials
def acrylic():
    m = bpy.data.materials.new('acrylic orange'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin('#FF5A1F'); b.inputs['Roughness'].default_value = .06
    b.inputs['Subsurface Weight'].default_value = .35; b.inputs['Subsurface Radius'].default_value = (.004, .0012, .0006)
    b.inputs['Subsurface Scale'].default_value = 1.0
    b.inputs['Coat Weight'].default_value = .7; b.inputs['Coat Roughness'].default_value = .03; b.inputs['IOR'].default_value = 1.49
    return m

def anodised():
    m = bpy.data.materials.new('alu sky blast'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin('#7EC3E6'); b.inputs['Metallic'].default_value = 1.0
    b.inputs['Roughness'].default_value = .34; b.inputs['Anisotropic'].default_value = 0.0
    n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 9000; n.inputs['Detail'].default_value = 0
    bm = t.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = .35; bm.inputs['Distance'].default_value = .00002
    t.links.new(n.outputs['Fac'], bm.inputs['Height']); t.links.new(bm.outputs['Normal'], b.inputs['Normal'])
    return m

def sweep_mat():
    m = bpy.data.materials.new('sweep'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = .85
    tc = t.nodes.new('ShaderNodeTexCoord'); sep = t.nodes.new('ShaderNodeSeparateXYZ'); ramp = t.nodes.new('ShaderNodeValToRGB')
    t.links.new(tc.outputs['Generated'], sep.inputs['Vector']); t.links.new(sep.outputs['Y'], ramp.inputs['Fac'])
    ramp.color_ramp.elements[0].position = .25; ramp.color_ramp.elements[0].color = lin('#5E5A54')
    ramp.color_ramp.elements[1].position = .95; ramp.color_ramp.elements[1].color = lin('#1C1B19')
    t.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    return m

# ---------- parts
def part(name, P, th, bev, m):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'
    c.extrude = th/2-bev; c.bevel_depth = bev; c.bevel_resolution = 3; c.offset = -bev; c.resolution_u = 1
    s = c.splines.new('POLY'); s.points.add(len(P)-1)
    s.points.foreach_set('co', np.c_[P, np.zeros(len(P)), np.ones(len(P))].ravel()); s.use_cyclic_u = True
    o = bpy.data.objects.new(name, c); sc.collection.objects.link(o); c.materials.append(m); o.location.z = th/2
    return o

TARGET = .110  # 110 mm across, the page's TARGET size
parts = []
for i, C in enumerate(G['coral']):
    P = smooth(C); P -= (P.max(0)+P.min(0))/2; P *= TARGET/(P.max(0)-P.min(0)).max(); P[:, 1] *= -1
    parts.append(P)
A = part('coral A acrylic', parts[0], .003, .0003, acrylic())
B = part('coral B alu', parts[1], .0015, .0002, anodised())
A.location.x, A.location.y, A.rotation_euler.z = -.062, .012, math.radians(10)
B.location.x, B.location.y, B.rotation_euler.z = .062, -.014, math.radians(-24)

# ---------- sweep (floor curving up into a wall behind)
bpy.ops.mesh.primitive_plane_add(size=1); sw = bpy.context.object; sw.name = 'sweep'
sw.scale = (1.2, .9, 1); bpy.ops.object.transform_apply(scale=True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=60); bpy.ops.object.mode_set(mode='OBJECT')
for v in sw.data.vertices:
    y = v.co.y
    if y > .12:
        d = y-.12; R = .25
        a = min(d/R, math.pi/2); v.co.y = .12+R*math.sin(a); v.co.z = R*(1-math.cos(a)) + max(0, d-R*math.pi/2)
sw.data.materials.append(sweep_mat()); bpy.ops.object.shade_smooth()

# ---------- lights
def area(name, size, energy, loc, aim, col=(1, 1, 1), shape='DISK'):
    L = bpy.data.lights.new(name, 'AREA'); L.size = size; L.energy = energy; L.color = col; L.shape = shape
    if shape == 'RECTANGLE': L.size_y = size*.5
    o = bpy.data.objects.new(name, L); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(aim)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o

key = area('key', .45, E('KEY', 32), (-.42, -.10, .30), (0, 0, 0), (1, .97, .93), 'RECTANGLE')
fill = area('fill', .6, E('KEY', 32)*.08, (.30, -.55, .25), (0, 0, 0), (.93, .96, 1))
rim = area('rim', .12, E('RIM', 9), (.22, .34, .10), (0, 0, .002), (1, 1, 1))
top = area('top', .9, E('KEY', 7)*.12, (-.05, .10, .55), (0, 0, 0), (1, 1, 1), 'RECTANGLE')
col = bpy.data.collections.new('parts'); col.objects.link(A); col.objects.link(B)
rim.light_linking.receiver_collection = col

w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (.02, .02, .021, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = .3

# ---------- camera
EL, AZ = math.radians(E('CAM_EL', 34)), math.radians(E('CAM_AZ', -8)); D = E('DIST', .62)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
tgt = Vector((0.003, -.004, 0))
cam.location = tgt + Vector((D*math.cos(EL)*math.sin(AZ), -D*math.cos(EL)*math.cos(AZ), D*math.sin(EL)))
cam.rotation_euler = (tgt-cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.lens = E('LENS', 85); cam.data.sensor_width = 36
cam.data.dof.use_dof = True; cam.data.dof.focus_distance = (tgt-cam.location).length; cam.data.dof.aperture_fstop = E('FSTOP', 8)

# ---------- render
r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = W, H; r.resolution_percentage = 100
sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
sc.cycles.max_bounces = 8; sc.cycles.transmission_bounces = 8
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = E('EXPO', 0)
r.image_settings.file_format = 'PNG'; r.image_settings.color_depth = '16'; r.filepath = OUT
bpy.ops.render.render(write_still=True)
print('wrote', OUT)
