"""JELLY BRICK family · renders from the CAD solids (Dec 23 2026). Tigre Studio.
Reads one STL per body (mm, Z up), exported from the 3D Builds design 'Jelly brick family' and split with tools/tg3_split_stl.py.
usage: python3.11 tools/jellybrick_render.py <stl_dir> <hero|clay> <out.png> [W H spp]
"""
import sys, os, math, glob
import bpy
from mathutils import Vector
SRC, SHOT, OUT = sys.argv[1:4]
W, H, SPP = [int(v) for v in (sys.argv[4:7] or (2400, 1500, 128))]
MM = .001; CLAY = SHOT == 'clay'
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene

def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]+[1]

def jelly(n, col):
    """Tinted translucent LSR: subsurface body, satin skin, a clear coat for the soft gloss."""
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col)
    b.inputs['Subsurface Weight'].default_value = .85
    b.inputs['Subsurface Radius'].default_value = (1.0, .55, .35)
    b.inputs['Subsurface Scale'].default_value = .006
    b.inputs['Roughness'].default_value = .32
    b.inputs['Specular IOR Level'].default_value = .45
    b.inputs['IOR'].default_value = 1.41
    b.inputs['Coat Weight'].default_value = .35; b.inputs['Coat Roughness'].default_value = .18
    return m

def plain(n, col, rough=.6, spec=.3):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = spec
    return m

COLS = dict(b24='#FF8A00', b22='#FF2D55', b11='#FFD60A', b13='#22C7E8', b32='#8BDB2A', b12='#A35CFF', b22u='#2D7BEF')
CLAYM = plain('clay', '#BDB8AE', .55)
BASE = plain('base', '#5E5A55', .62, .25)

prod = bpy.data.collections.new('product'); sc.collection.children.link(prod)
for f in sorted(glob.glob(os.path.join(SRC, '*.stl'))):
    name = os.path.basename(f)[:-4]
    bpy.ops.wm.stl_import(filepath=f)
    o = bpy.context.selected_objects[0]; o.name = name
    for c in o.users_collection: c.objects.unlink(o)
    prod.objects.link(o)
    o.scale = (MM, MM, MM)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=.000002); bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(32))
    o.select_set(False)
    o.data.materials.append(CLAYM if CLAY else (BASE if name == 'base' else jelly(name, COLS[name])))

# cove: floor that curves up into a back wall, one shade darker than the page paper
bpy.ops.mesh.primitive_plane_add(size=1)
cove = bpy.context.object; cove.name = 'cove'
me = cove.data
import bmesh
bm = bmesh.new()
prof = []
R = .35
for i in range(0, 25):
    a = math.radians(90 * i / 24)
    prof.append((-.4 + 0, .25 + R * math.sin(a), R - R * math.cos(a)))
pts = [(0, -1.2, 0)] + [(0, y, z) for _, y, z in prof] + [(0, .25 + R, 1.4)]
rows = []
for x in (-1.6, 1.6):
    rows.append([bm.verts.new((x, y, z)) for _, y, z in pts])
for i in range(len(pts) - 1):
    bm.faces.new((rows[0][i], rows[1][i], rows[1][i+1], rows[0][i+1]))
bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth = True
cm = bpy.data.materials.new('cove'); cm.use_nodes = True; nt = cm.node_tree; cb = nt.nodes['Principled BSDF']
cb.inputs['Roughness'].default_value = .85; cb.inputs['Specular IOR Level'].default_value = .15
# gradient: lighter behind the product, falling off toward the edges and the front
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
ramp = nt.nodes.new('ShaderNodeValToRGB'); mp = nt.nodes.new('ShaderNodeMapRange')
mp.inputs['From Min'].default_value = -1.0; mp.inputs['From Max'].default_value = .7
nt.links.new(sep.outputs['Y'], mp.inputs['Value']); nt.links.new(mp.outputs['Result'], ramp.inputs['Fac'])
ramp.color_ramp.elements[0].color = lin('#9C9387'); ramp.color_ramp.elements[1].color = lin('#CEC6B8')
ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .03
aom = nt.nodes.new('ShaderNodeMapRange'); aom.inputs['From Min'].default_value = 0; aom.inputs['From Max'].default_value = 1
aom.inputs['To Min'].default_value = .55; aom.inputs['To Max'].default_value = 1
mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
nt.links.new(ao.outputs['AO'], aom.inputs['Value'])
nt.links.new(ramp.outputs['Color'], mul.inputs[6]); nt.links.new(aom.outputs['Result'], mul.inputs[7])
nt.links.new(mul.outputs[2], cb.inputs['Base Color'])
cove.data.materials.append(cm)
cove.location = (.0, 0, 0)

def area(name, loc, look, size, energy, col='#FFFFFF', shape='RECTANGLE', sy=None, link=False):
    bpy.ops.object.light_add(type='AREA', location=loc); l = bpy.context.object; l.name = name
    l.data.shape = shape; l.data.size = size; l.data.energy = energy; l.data.color = lin(col)[:3]
    if sy: l.data.size_y = sy
    d = Vector(look) - Vector(loc); l.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    if link:
        l.light_linking.receiver_collection = prod
    return l

C = Vector((.02, -.005, .03))   # product centre (m)
# key: one large soft box, high camera-left; fill: weak, camera-right low; rim: behind-right, product only
area('key', (-.45, -.30, .42), C, .55, 24, sy=.35)
area('fill', (.55, -.45, .12), C, .6, 2.0)
area('rim', (.30, .42, .22), C + Vector((.03, 0, .02)), .5, 14, sy=.08, link=True)
area('top', (0, .05, .7), C, .5, 3.0)

bpy.ops.object.camera_add(location=(.40, -.52, .30)); cam = bpy.context.object
cam.data.lens = 62; cam.data.sensor_width = 36
tgt = Vector((.046, -.012, .028))
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.dof.use_dof = True; cam.data.dof.focus_distance = (tgt - cam.location).length; cam.data.dof.aperture_fstop = 11
sc.camera = cam

w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = lin('#CFC8BC'); w.node_tree.nodes['Background'].inputs['Strength'].default_value = .12

sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.cycles.device = 'CPU'
sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.view_settings.exposure = float(os.environ.get('EXPO', '-1.1'))
sc.render.film_transparent = False
sc.render.image_settings.file_format = 'PNG'
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print('wrote', OUT)
