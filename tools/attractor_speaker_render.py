"""ATTRACTOR S-01 desk speaker: studio renders from the 3D Builds CAD assembly (artifact 94270435, STEP per part,
tessellated with OpenCascade, normals from the surfaces). Hero = assembled, 3/4 from front-left; explode = parts on one Z axis.

usage: /usr/bin/python3.11 tools/attractor_speaker_render.py <obj_dir> <hero|explode|top> <out.png> [W H spp]
Writes <out>.json with the projected pin positions of each part (explode) for the page's numbered callouts.
Standard view transform (lesson colour-transform) so the housing samples near #FF5A1F.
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

def mat(name, hexc, rough, metal=0.0, spec=0.3, aniso=0.0, coat=0.0, bump=0.0, brush=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(hexc); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; b.inputs['Specular IOR Level'].default_value = spec
    if aniso:
        b.inputs['Anisotropic'].default_value = aniso
        tg = nt.nodes.new('ShaderNodeTangent'); tg.direction_type = 'UV_MAP' if False else 'RADIAL'; tg.axis = 'Y'
        nt.links.new(tg.outputs[0], b.inputs['Tangent'])
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .2
    if bump:   # fine moulded texture (VDI-like)
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 900; n.inputs['Detail'].default_value = 2
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .00004
        nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    if brush:  # linear brush along X: noise stretched across Y
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (30, 6000, 30)
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = 4
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .06; bp.inputs['Distance'].default_value = .00002
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], n.inputs['Vector'])
        nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

M = {
 'housing': mat('PC/ABS Tigre orange', '#FF5A1F', .48, spec=.12, bump=.25),
 'grille':  mat('5052 brushed, clear anodised', '#CDCED0', .30, metal=1, brush=True),
 'knob':    mat('6061 bead-blast, clear anodised', '#D6D7D9', .42, metal=1),
 'baffle':  mat('PC/ABS black', '#1C1C1F', .62, spec=.25),
 'driver':  mat('driver, black cone and steel', '#26262A', .55, metal=.25),
 'board':   mat('FR4 green', '#1F5C3B', .45, spec=.4),
 'battery': mat('pouch cell', '#5A5C63', .38, metal=.5),
 'foot':    mat('silicone 60A', '#3B3C40', .72, spec=.2),
 'screws0': mat('304 stainless', '#A7A9AD', .3, metal=1),
}
SCREWS = [(38, 38, 52), (-38, 38, 52), (-48, -20, 52), (48, -20, 52)]
# exploded offsets along Z (mm): one axis, bottom to top
EXP = {'foot': 2, 'housing': 74, 'battery': 172, 'board': 216, 'baffle': 266, 'screws0': 290, 'driver': 326, 'grille': 376, 'knob': 426}
ORDER = ['foot', 'housing', 'battery', 'board', 'baffle', 'screws0', 'driver', 'grille', 'knob']
NUM = {n: i + 1 for i, n in enumerate(ORDER)}

objs = {}
for n in ORDER:
    # OBJ with normals from the CAD surfaces (OpenCascade per-face triangulation): exact shading, no slicer streaks
    bpy.ops.wm.obj_import(filepath=os.path.join(D, n + '.obj'), forward_axis='Y', up_axis='Z')
    o = bpy.context.selected_objects[0]; o.name = n
    o.scale = (.001, .001, .001); bpy.ops.object.transform_apply(scale=True)
    o.data.materials.clear(); o.data.materials.append(M[n])
    objs[n] = [o]
# four screw copies from one screw body (own axes = seat frame on the boss top)
s0 = objs['screws0'][0]; s0.location = Vector(SCREWS[0]) * .001
for p in SCREWS[1:]:
    c = s0.copy(); c.data = s0.data; bpy.context.collection.objects.link(c); c.location = Vector(p) * .001; objs['screws0'].append(c)
if SHOT == 'explode':
    for n, l in objs.items():
        for o in l: o.location.z += EXP[n] * .001

PROD = bpy.data.collections.new('prod')
for l in objs.values():
    for o in l: PROD.objects.link(o)

# seamless cove, a shade greyer than the page paper (lesson pale-sweep-contrast)
import bmesh
bpy.ops.mesh.primitive_plane_add(size=3, location=(0, .3, 0)); fl = bpy.context.object
bm = bmesh.new(); bm.from_mesh(fl.data); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=80, use_grid_fill=True)
for v in bm.verts:
    y = v.co.y + .3; d = max(0, y - .16); v.co.z += d * d * 2.2
bm.to_mesh(fl.data); bm.free(); bpy.ops.object.shade_smooth()
cm = bpy.data.materials.new('cove'); cm.use_nodes = True; nt = cm.node_tree; b = nt.nodes['Principled BSDF']
b.inputs['Roughness'].default_value = .92; b.inputs['Specular IOR Level'].default_value = .2
tc = nt.nodes.new('ShaderNodeTexCoord'); gr = nt.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.5, 1.5, 1.5); mp.inputs['Location'].default_value = (0, -.1, 0)
nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], gr.inputs['Vector'])
rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = lin('#8F8B85'); rp.color_ramp.elements[1].color = lin('#CFCAC2'); rp.color_ramp.elements[1].position = .6
ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .05
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0; mr.inputs['To Min'].default_value = .25
mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
nt.links.new(gr.outputs['Color'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], mx.inputs[6])
nt.links.new(ao.outputs['AO'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], mx.inputs[7])
nt.links.new(mx.outputs[2], b.inputs['Base Color'])
fl.data.materials.append(cm)

w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('#8A8782'); w.node_tree.nodes['Background'].inputs[1].default_value = .25; sc.world = w
ctr = Vector((0, 0, .04 if SHOT != 'explode' else .25))
def area(n, loc, sx, sy, e, col='#FFFFFF', tgt=None, link=False, glossy=True):
    l = bpy.data.lights.new(n, 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = e; l.color = lin(col)[:3]
    o = bpy.data.objects.new(n, l); bpy.context.collection.objects.link(o); o.location = loc
    o.rotation_euler = ((tgt or ctr) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_glossy = glossy; o.visible_camera = False
    if link: o.light_linking.receiver_collection = PROD
    return o
K = float(os.environ.get('KEY', '1'))
area('key', (-.55, -.35, .55), .7, .5, 60 * K, '#FFF6EC')            # big soft key, camera-left, high
area('top', (.05, -.05, .62), .6, .6, 22 * K, '#FFFFFF')               # overhead card: what the brushed grille reflects
area('fill', (.6, -.5, .12), .6, .4, 5 * K, '#E8EEF6')                 # weak fill (about 1:10)
area('rim', (.38, .42, .22), .08, .5, 55 * K, '#FFFFFF', link=True)    # thin rim behind-right, on the product only
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co
if SHOT == 'hero':
    co.location = (.20, -.46, .29); tg = Vector((-.004, .0, .036)); cam.lens = 82
elif SHOT == 'top':
    co.location = (0, -.02, .55); tg = Vector((0, 0, .06)); cam.lens = 100
else:
    co.location = (-.74, -1.12, .80); tg = Vector((0, 0, .245)); cam.lens = 76
co.rotation_euler = (tg - co.location).to_track_quat('-Z', 'Y').to_euler()
cam.dof.use_dof = SHOT == 'hero'; cam.dof.focus_distance = (Vector((0, -.02, .06)) - co.location).length; cam.dof.aperture_fstop = 11
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 8
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(os.environ.get('EXPO', '-1.0'))
sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True)
# projected pin points for callouts (part centre, as fraction of the frame from top-left)
from bpy_extras.object_utils import world_to_camera_view
pins = {}
for n, l in objs.items():
    o = l[0]; bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    c = sum(bb, Vector()) / 8
    if n in ('housing', 'grille', 'baffle', 'foot'):     # pin on the visible front-left edge, not the hidden centre
        c = Vector((min(v.x for v in bb) * .62, min(v.y for v in bb) * .62, c.z))
    p = world_to_camera_view(sc, co, c); pins[n] = {'n': NUM[n], 'x': round(p.x, 4), 'y': round(1 - p.y, 4)}
json.dump(pins, open(OUT[:-4] + '.json', 'w'), indent=1)
print('DONE', OUT)
