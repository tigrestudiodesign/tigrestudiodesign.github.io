"""VUELTA 02 exploded view, rendered in Blender Cycles from the real model.

Usage (python 3.11 with bpy 4.2 + rhino3dm):
  python3.11 tools/vuelta_explode_render.py /path/VUELTA_02.3dm OUT.png [--preview]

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
LIFT = {'lash': 0.38, 'coil': 0.84}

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

M_FRAME = mat('frame', '#0E0E10', 0.32, spec=0.5)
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

# ---- set: floor + cove (graded backdrop)
bpy.ops.mesh.primitive_plane_add(size=1)
cove = bpy.context.object; C_SET.objects.link(cove); scn.collection.objects.unlink(cove)
me = bpy.data.meshes.new('cove'); vs, fs = [], []
W, R, D, H = 24.0, 1.8, 9.0, 9.0   # width, bend radius, floor depth in front, wall height
prof = [(-D, 0.0)] + [(1.2 + R*math.sin(a), R - R*math.cos(a)) for a in [i*math.pi/2/24 for i in range(25)]] + [(1.2 + R, H)]
for y, z in prof:
    vs += [(-W/2, y, z), (W/2, y, z)]
for i in range(len(prof)-1):
    a = 2*i; fs.append([a, a+1, a+3, a+2])
me.from_pydata(vs, [], fs); me.update()
for p in me.polygons: p.use_smooth = True
cove.data = me
cm = mat('cove', '#D6D1C8', 0.9, spec=0.2); cove.data.materials.append(cm)
# contact shadow: ambient occlusion darkens the floor where the tubes touch it
nt = cm.node_tree; bsdf = nt.nodes['Principled BSDF']
ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.12; ao.samples = 16
rng = nt.nodes.new('ShaderNodeMapRange'); rng.inputs['To Min'].default_value = 0.08
nt.links.new(ao.outputs['AO'], rng.inputs['Value'])
mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
mix.inputs['Factor'].default_value = 1.0
mix.inputs[6].default_value = bsdf.inputs['Base Color'].default_value[:]
nt.links.new(rng.outputs['Result'], mix.inputs[7])
nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])


# ---- camera
cam_d = bpy.data.cameras.new('cam'); cam_d.lens = 78
cam = bpy.data.objects.new('cam', cam_d); scn.collection.objects.link(cam); scn.camera = cam
cam.location = (-5.35, -3.55, 2.75)
target = Vector((0.0, 0.08, 0.80))
cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()

# ---- lights: big soft side key, weak fill, rim linked to the product only
def area(name, loc, size, power, aim, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'AREA'); ld.shape = 'RECTANGLE'
    ld.size, ld.size_y = size if isinstance(size, tuple) else (size, size)
    ld.energy = power; ld.color = color
    ob = bpy.data.objects.new(name, ld); scn.collection.objects.link(ob); ob.location = loc
    ob.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return ob
key = area('key', (-2.7, -1.5, 3.3), (0.9, 0.7), 240, (0, 0.1, 0.7))
fill = area('fill', (3.6, -3.2, 1.4), (2.0, 2.0), 20, (0, 0, 0.7))
rim = area('rim', (1.6, 2.6, 2.6), (1.2, 0.5), 110, (0, 0.2, 0.8))
top = area('top', (0.0, 0.3, 4.0), (2.0, 2.0), 12, (0, 0.2, 0.6))
over = area('over', (-0.35, -0.25, 1.9), (0.3, 0.3), 70, (0, 0.0, 0))
try: over.light_linking.receiver_collection = C_SET   # floor only: a soft footprint shadow under every part
except Exception as e: print('light linking unavailable', e)
for L in (rim, top):
    try: L.light_linking.receiver_collection = C_PROD
    except Exception as e: print('light linking unavailable', e)

w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.02, 0.02, 0.021, 1)

# ---- render
scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'
scn.cycles.samples = 16 if preview else 96
scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = (1000, 750) if preview else (2400, 1800)
scn.render.resolution_percentage = 100
scn.view_settings.view_transform = 'Standard'; scn.view_settings.look = 'None'
scn.view_settings.exposure = float(next((a.split('=')[1] for a in sys.argv if a.startswith('--exp=')), -0.95))
scn.render.image_settings.file_format = 'PNG'; scn.render.filepath = out

# callout anchors (model mm, before lift) -> screen fractions
anchors = {
    '1': ((-359, 470, 560), 0.0),        # side loop, back upright
    '2': ((150, -248, 11), 0.0),         # floor cross tube, front
    '3s': ((80, -60, 332), LIFT['coil']),  # seat coil
    '3b': ((40, 380, 620), LIFT['coil']),  # back coil
    '4': ((372, -60, 356), LIFT['lash']),  # seat lashing at the right rail
}
bpy.context.view_layer.update()
pos = {}
for k, ((x, y, z), dz) in anchors.items():
    v = world_to_camera_view(scn, cam, Vector((x*S, y*S, z*S + dz)))
    pos[k] = [round(v.x, 4), round(1 - v.y, 4)]
json.dump(pos, open(out.rsplit('.', 1)[0] + '.json', 'w'), indent=1)
bpy.ops.render.render(write_still=True)
print('done', out, pos)
