"""VUELTA 02 studio hero (assembled), rendered in Blender Cycles from the real model.

Usage (python 3.11 with bpy 4.2 + rhino3dm):
  python3.11 tools/vuelta_studio_render.py /path/VUELTA_02.3dm OUT.png [--preview]

Reads VUELTA_02.3dm (Drive: 2026-12-20_TIGRE_VUELTA-Chair-A01). One explode axis (world Z):
frame weldment on the floor (parts 1 + 2), lashing lifted (part 4), coils + tacks lifted (part 3).
Writes OUT.png and OUT.json with the screen position (0-1) of each numbered callout anchor.
"""
import sys, json, math
import bpy, rhino3dm as r
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

src, out = sys.argv[1], sys.argv[2]
preview = '--preview' in sys.argv
S = 0.001                       # mm -> m
LIFT = {'lash': 0.0, 'coil': 0.0}

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
m = r.File3dm.Read(src)

def col(name):
    c = bpy.data.collections.new(name); scn.collection.children.link(c); return c
C_PROD = col('PRODUCT'); C_SET = col('SET')

def mat(name, hexs, rough, sheen=0.0, spec=0.5):
    h = hexs.lstrip('#'); rgb = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    lin = [c/12.92 if c <= 0.04045 else ((c+0.055)/1.055)**2.4 for c in rgb]
    mt = bpy.data.materials.new(name); mt.use_nodes = True
    b = mt.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = spec
    if sheen: b.inputs['Sheen Weight'].default_value = sheen
    return mt

M_FRAME = mat('frame', '#0E0E10', 0.22, spec=0.6)
M_BRAID = mat('braid', '#FF5A1F', 0.62, sheen=0.08, spec=0.05)
M_CORD = mat('cord', '#FF5A1F', 0.7, spec=0.05)

def add_mesh(name, meshes, material, dz, smooth=True):
    verts, faces = [], []
    for g in meshes:
        o = len(verts)
        for i in range(len(g.Vertices)):
            v = g.Vertices[i]; verts.append((v.X*S, v.Y*S, v.Z*S + dz))
        for i in range(len(g.Faces)):
            f = g.Faces[i]
            faces.append([o+f[0], o+f[1], o+f[2]] if f[2] == f[3] else [o+f[0], o+f[1], o+f[2], o+f[3]])
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    for p in me.polygons: p.use_smooth = smooth
    ob = bpy.data.objects.new(name, me); C_PROD.objects.link(ob); ob.data.materials.append(material)
    return ob

def add_pipe(name, crv, radius, material, dz, n=1400):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = radius*S; cu.bevel_resolution = 4; cu.use_fill_caps = True
    sp = cu.splines.new('POLY')
    d = crv.Domain; pts = [crv.PointAt(d.T0 + (d.T1-d.T0)*i/(n-1)) for i in range(n)]
    sp.points.add(len(pts)-1)
    for i, p in enumerate(pts): sp.points[i].co = (p.X*S, p.Y*S, p.Z*S + dz, 1)
    ob = bpy.data.objects.new(name, cu); C_PROD.objects.link(ob); ob.data.materials.append(material)
    return ob

layer = lambda o: m.Layers[o.Attributes.LayerIndex].FullPath
frame, lash, tacks = [], [], []
for o in m.Objects:
    L, g, nm = layer(o), o.Geometry, (o.Attributes.Name or '')
    if L.endswith('02 FRAME'): frame.append(g)
    elif L.endswith('07 LASHING'): lash.append(g)
    elif L.endswith('06 TACKS'): tacks.append(g)
    elif L.endswith('01 CURVES') and 'STRAND' in nm:
        rad = 2.4 if '3-PLY' in nm else 3.0
        add_pipe(nm, g, rad, M_BRAID, LIFT['coil'])
fr = add_mesh('frame', frame, M_FRAME, 0.0)
import bmesh
bm = bmesh.new(); bm.from_mesh(fr.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0008)
holes = bmesh.ops.holes_fill(bm, edges=bm.edges, sides=40)
bm.to_mesh(fr.data); bm.free()
for pg in fr.data.polygons: pg.use_smooth = True
add_mesh('lashing', lash, M_CORD, LIFT['lash'])
add_mesh('tacks', tacks, M_CORD, LIFT['coil'])


def arg(k, d):
    return float(next((a.split('=')[1] for a in sys.argv if a.startswith('--'+k+'=')), d))

# ---- set: floor + cove, graded: mid grey floor falling to a dark wall so rims draw an edge
me = bpy.data.meshes.new('cove'); vs, fs = [], []
W, R, D, H = 24.0, 1.6, 9.0, 9.0
prof = [(-D, 0.0)] + [(1.0 + R*math.sin(a), R - R*math.cos(a)) for a in [i*math.pi/2/24 for i in range(25)]] + [(1.0 + R, H)]
for y, z in prof:
    vs += [(-W/2, y, z), (W/2, y, z)]
for i in range(len(prof)-1):
    a = 2*i; fs.append([a, a+1, a+3, a+2])
me.from_pydata(vs, [], fs); me.update()
for p in me.polygons: p.use_smooth = True
cove = bpy.data.objects.new('cove', me); C_SET.objects.link(cove)
cm = mat('cove', '#B9B3A9', 0.85, spec=0.15); cove.data.materials.append(cm)
nt = cm.node_tree; bsdf = nt.nodes['Principled BSDF']
# floor tone -> darker toward the back wall (geometry position y)
geo = nt.nodes.new('ShaderNodeNewGeometry')
sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['Position'], sep.inputs[0])
ramp = nt.nodes.new('ShaderNodeMapRange'); ramp.inputs['From Min'].default_value = -1.5; ramp.inputs['From Max'].default_value = 2.6
nt.links.new(sep.outputs['Y'], ramp.inputs['Value'])
cmix = nt.nodes.new('ShaderNodeMix'); cmix.data_type = 'RGBA'
lin = lambda h: [ (c/12.92 if c <= 0.04045 else ((c+0.055)/1.055)**2.4) for c in [int(h[i:i+2],16)/255 for i in (0,2,4)] ]
cmix.inputs[6].default_value = (*lin('B4AEA4'), 1); cmix.inputs[7].default_value = (*lin('3A3836'), 1)
nt.links.new(ramp.outputs['Result'], cmix.inputs['Factor'])
ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.10; ao.samples = 16
rng = nt.nodes.new('ShaderNodeMapRange'); rng.inputs['To Min'].default_value = 0.06
nt.links.new(ao.outputs['AO'], rng.inputs['Value'])
mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
nt.links.new(cmix.outputs[2], mul.inputs[6]); nt.links.new(rng.outputs['Result'], mul.inputs[7])
nt.links.new(mul.outputs[2], bsdf.inputs['Base Color'])

# ---- camera: three-quarter from front left, a little above seat height
cam_d = bpy.data.cameras.new('cam'); cam_d.lens = arg('lens', 70)
cam = bpy.data.objects.new('cam', cam_d); scn.collection.objects.link(cam); scn.camera = cam
cam.location = (arg('cx', -3.9), arg('cy', -4.6), arg('cz', 1.75))
target = Vector((arg('tx', 0.0), arg('ty', 0.1), arg('tz', 0.42)))
cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()

def area(name, loc, size, power, aim, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'AREA'); ld.shape = 'RECTANGLE'
    ld.size, ld.size_y = size if isinstance(size, tuple) else (size, size)
    ld.energy = power; ld.color = color
    ob = bpy.data.objects.new(name, ld); scn.collection.objects.link(ob); ob.location = loc
    ob.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return ob
# key: tall softbox from the side (camera left), draws a long reflection down every tube
key = area('key', (-2.6, -0.6, 1.6), (0.6, 1.6), arg('key', 300), (0, 0.1, 0.45))
# fill: about a tenth of the key, from camera right
fill = area('fill', (2.8, -3.0, 1.0), (1.5, 1.5), arg('fill', 18), (0, 0, 0.5))
# rims behind the chair, product only, so the tube edges read against the dark wall
rimR = area('rimR', (1.9, 2.2, 1.5), (0.4, 1.4), arg('rim', 180), (0, 0.2, 0.55))
rimL = area('rimL', (-1.6, 2.4, 1.9), (0.4, 1.2), arg('rim', 180)*0.7, (0, 0.2, 0.6))
# top strip: a softbox line on the top of the rails and coils
top = area('top', (0.2, 0.0, 2.6), (2.2, 0.35), arg('top', 60), (0, 0.15, 0.4))
for L in (rimR, rimL, top):
    L.light_linking.receiver_collection = C_PROD

w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.01, 0.01, 0.011, 1)

scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'
scn.cycles.samples = int(arg('spp', 16 if preview else 64))
scn.cycles.use_denoising = True
scn.cycles.max_bounces = 4; scn.cycles.diffuse_bounces = 2; scn.cycles.glossy_bounces = 2
scn.cycles.transmission_bounces = 0; scn.cycles.transparent_max_bounces = 2
scn.cycles.adaptive_threshold = 0.04
scn.cycles.denoising_input_passes = 'RGB_ALBEDO'; scn.render.use_persistent_data = False
rx, ry = (1000, 700) if preview else (2000, 1400)
scn.render.resolution_x, scn.render.resolution_y = rx, ry
scn.render.resolution_percentage = int(arg('pct', 100))
scn.view_settings.view_transform = 'Standard'; scn.view_settings.look = 'None'
scn.view_settings.exposure = arg('exp', -0.6)
scn.render.image_settings.file_format = 'PNG'; scn.render.filepath = out
bpy.ops.render.render(write_still=True)
print('done', out)
