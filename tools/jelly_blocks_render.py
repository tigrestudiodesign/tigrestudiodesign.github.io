"""JELLY BLOCKS B-01: studio renders of the 3D Builds CAD family (artifact d3c2b3c1, STEP per body,
tessellated with OpenCascade). Six blocks, one rule (40 mm grid, 24 mm height, plus key and socket).

usage: /usr/bin/python3.11 tools/jelly_blocks_render.py <obj_dir> <hero|family> <out.png> [W H spp]
family also writes <out>.json: each block's centre in the frame, for the page's labels.
"""
import sys, os, math, json
import bpy
from mathutils import Vector
D, SHOT, OUT = sys.argv[1:4]
W = int(sys.argv[4]) if len(sys.argv) > 4 else 1280
H = int(sys.argv[5]) if len(sys.argv) > 5 else 720
SPP = int(sys.argv[6]) if len(sys.argv) > 6 else 32
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (1,)
def jelly(name, hexc):
    # tinted translucent silicone: subsurface glow under a satin-gloss skin
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(hexc); b.inputs['Roughness'].default_value = .22
    b.inputs['Subsurface Weight'].default_value = .65; b.inputs['Subsurface Radius'].default_value = (1, .6, .4)
    b.inputs['Subsurface Scale'].default_value = .006; b.inputs['Specular IOR Level'].default_value = .45
    b.inputs['Coat Weight'].default_value = .25; b.inputs['Coat Roughness'].default_value = .15
    return m
COL = {'base': '#8BDB2A', 'bar': '#FF8A00', 'cube': '#FFD60A', 'dome': '#A35CFF', 'plate': '#FF2D55', 'long': '#22C7E8'}
# positions in mm (part origin = centre of its base): hero = the stack from the CAD assembly, family = a row
if SHOT == 'hero':
    P = {'base': ((0, 0, 0), 0), 'bar': ((0, -20, 24), 0), 'cube': ((-20, 20, 24), 0), 'dome': ((-20, 20, 48), 0),
         'plate': ((20, -20, 48), 0), 'long': ((96, 10, 0), 90)}
else:
    P = {'cube': ((-150, 0, 0), 0), 'plate': ((-98, 0, 0), 0), 'dome': ((-46, 0, 0), 0), 'bar': ((26, 0, 0), 0),
         'base': ((128, 0, 0), 0), 'long': ((0, 0, 0), 0)}
    P['long'] = ((-30, -78, 0), 0)
objs = {}
for n, (loc, rz) in P.items():
    # OBJ with normals taken from the CAD surfaces (tools: OpenCascade per-face triangulation), so shading is exact
    bpy.ops.wm.obj_import(filepath=os.path.join(D, n + '.obj'), forward_axis='Y', up_axis='Z')
    o = bpy.context.selected_objects[0]; o.name = n
    o.scale = (.001, .001, .001); bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(jelly(n, COL[n])); o.location = Vector(loc) * .001; o.rotation_euler.z = math.radians(rz)
    objs[n] = o
PROD = bpy.data.collections.new('prod')
for o in objs.values(): PROD.objects.link(o)
import bmesh
bpy.ops.mesh.primitive_plane_add(size=3, location=(0, .3, 0)); fl = bpy.context.object
bm = bmesh.new(); bm.from_mesh(fl.data); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=80, use_grid_fill=True)
for v in bm.verts:
    y = v.co.y + .3; d = max(0, y - .2); v.co.z += d * d * 2.0
bm.to_mesh(fl.data); bm.free(); bpy.ops.object.shade_smooth()
cm = bpy.data.materials.new('cove'); cm.use_nodes = True; nt = cm.node_tree; b = nt.nodes['Principled BSDF']
b.inputs['Roughness'].default_value = .92; b.inputs['Specular IOR Level'].default_value = .2
tc = nt.nodes.new('ShaderNodeTexCoord'); gr = nt.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.4, 1.4, 1.4)
nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], gr.inputs['Vector'])
rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = lin('#8C8984'); rp.color_ramp.elements[1].color = lin('#D2CDC5'); rp.color_ramp.elements[1].position = .6
ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .04
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = .3
mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
nt.links.new(gr.outputs['Color'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], mx.inputs[6])
nt.links.new(ao.outputs['AO'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
fl.data.materials.append(cm)
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('#8A8782'); w.node_tree.nodes['Background'].inputs[1].default_value = .25; sc.world = w
ctr = Vector((.02, 0, .03))
def area(n, loc, sx, sy, e, col='#FFFFFF', link=False):
    l = bpy.data.lights.new(n, 'AREA'); l.size = sx; l.shape = 'RECTANGLE'; l.size_y = sy; l.energy = e; l.color = lin(col)[:3]
    o = bpy.data.objects.new(n, l); bpy.context.collection.objects.link(o); o.location = loc
    o.rotation_euler = (ctr - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False
    if link: o.light_linking.receiver_collection = PROD
    return o
K = float(os.environ.get('KEY', '0.25'))
area('key', (-.55, -.35, .55), .7, .5, 60 * K, '#FFF6EC')
area('top', (.05, -.05, .62), .6, .6, 18 * K)
area('fill', (.6, -.5, .12), .6, .4, 5 * K, '#E8EEF6')
area('back', (.1, .45, .25), .6, .2, 45 * K, '#FFFFFF', link=True)   # backlight: lets the jelly glow at the edges
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co
if SHOT == 'hero':
    co.location = (-.26, -.46, .30); tg = Vector((.034, .004, .03)); cam.lens = 74
else:
    co.location = (-.05, -.62, .42); tg = Vector((-.01, -.03, .01)); cam.lens = 58
co.rotation_euler = (tg - co.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 8
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(os.environ.get('EXPO', '-1.0'))
sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True)
from bpy_extras.object_utils import world_to_camera_view
pins = {}
for n, o in objs.items():
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]; c = sum(bb, Vector()) / 8
    p = world_to_camera_view(sc, co, c); pins[n] = {'x': round(p.x, 4), 'y': round(1 - p.y, 4)}
json.dump(pins, open(OUT[:-4] + '.json', 'w'), indent=1)
print('DONE', OUT)
