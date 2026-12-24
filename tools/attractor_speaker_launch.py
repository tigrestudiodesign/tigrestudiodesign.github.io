"""ATTRACTOR S-01 desk speaker, LAUNCH LIGHT variant of tools/attractor_speaker_render.py (cove falls off to dark behind, light-linked twin rims, strip softbox read in the brushed grille). Studio renders from the 3D Builds CAD assembly (artifact 94270435, one fine STL per part). Hero = assembled, 3/4 from front-left; explode = parts on one Z axis.

usage: python3 tools/attractor_speaker_render.py <stl_dir> <hero|detail|explode|top> <out.png> [W H spp]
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
 'housing': mat('PC/ABS housing', os.environ.get('HOUSING', '#FF5A1F'), float(os.environ.get('HROUGH', '.48')), spec=float(os.environ.get('HSPEC', '.12')), bump=.25),   # HOUSING=#hex renders a second colourway with everything else unchanged
 'grille':  mat('5052 brushed, clear anodised', '#CDCED0', .30, metal=1, brush=True),
 'knob':    mat('6061 bead-blast, clear anodised', '#D6D7D9', .42, metal=1),
 'baffle':  mat('PC/ABS black', '#1C1C1F', .62, spec=.25),
 'driver':  mat('driver, black cone and steel', '#26262A', .55, metal=.25),
 'carrier': mat('PC/ABS light grey', '#D9DBDE', .55, spec=.2),
 'battery': mat('pouch cell', '#B4B7BC', .38, metal=.6),
 'foot':    mat('silicone 60A', '#3B3C40', .72, spec=.2),
 'steel':   mat('304 stainless', '#A7A9AD', .3, metal=1),
 'pcb':     mat('FR4 black solder mask', '#17181C', .4, spec=.45),
 'socket':  mat('nylon socket', '#E9E4D6', .55, spec=.25),
 'block':   mat('terminal block', '#2F6FB5', .5, spec=.3),
 'magnet':  mat('ferrite magnet', '#3A3A3E', .7, spec=.2),
 'foam':    mat('silicone foam', '#E8E3D8', .9, spec=.05),
 'pad':     mat('foam pad', '#55565B', .95, spec=.05),
}
for k in ('controller', 'charger', 'amp', 'encoder', 'thermistor', 'power_switch'): M[k] = M['pcb']
M['shield'] = M['carrier']
M['encoder_shaft'] = M['screws'] = M['driver_screws'] = M['tray_screws'] = M['steel']; M['pads0'] = M['pad']
for k in ('baffle_seal', 'driver_seal', 'encoder_seal'): M[k] = M['foam']
# second materials by position (mm, part axes): the CAD export has one body per part
def zone(n, c):
    x, y, z = c
    if n == 'charger' and z > 29.62: return 'socket' if abs(x) > 9 else 'steel'
    if n == 'controller' and z > 22.62: return 'steel' if y < -20 else 'socket'
    if n == 'amp' and z > 22.62: return 'block' if y > -21.3 else 'pcb'
    if n == 'encoder':
        if z < 43.88: return 'socket'
        if z > 45.52: return 'steel'
    if n == 'driver':
        r = math.hypot(x, y - 10)
        if z < 21.7: return 'steel'
        if z < 31.85 and r > 27: return 'magnet'
    return n
SEATS = {'screws': [(38, 38, 52), (-38, 38, 52), (-48, -20, 52), (48, -20, 52)],
         'driver_screws': [(30.4, 40.4, 55), (-30.4, 40.4, 55), (-30.4, -20.4, 55), (30.4, -20.4, 55)],
         'tray_screws': [(40, 6, 14.5), (-40, 6, 14.5), (11, -46, 14.5), (-11, -46, 14.5)]}
SEATS = json.loads(os.environ['SEATS']) if os.environ.get('SEATS') else SEATS
# exploded offsets along Z (mm): one axis, bottom to top
EXP = {'foot': 0, 'housing': 24, 'battery': 96, 'thermistor': 96, 'pads0': 90, 'power_switch': 84, 'carrier': 128, 'tray_screws': 162,
       'controller': 168, 'amp': 168, 'charger': 190, 'shield': 204, 'encoder': 214, 'encoder_shaft': 214, 'encoder_seal': 222,
       'baffle_seal': 226, 'baffle': 238, 'screws': 256, 'driver_seal': 246, 'driver': 286, 'driver_screws': 308, 'grille': 318, 'knob': 338}
SIDE = {'power_switch': (.092, -.05), 'controller': (-.016, -.012), 'amp': (.010, 0)}   # small sideways moves so nothing hides (m)
ORDER = list(EXP)
NUM = {n: i + 1 for i, n in enumerate(['foot', 'housing', 'power_switch', 'battery', 'carrier', 'controller', 'amp', 'charger', 'shield', 'encoder', 'baffle', 'driver', 'grille', 'knob'])}
import bmesh
objs = {}
for n in ORDER:
    bpy.ops.wm.stl_import(filepath=os.path.join(D, ('screws0' if n in SEATS else n) + '.stl'), forward_axis='Y', up_axis='Z')
    o = bpy.context.selected_objects[0]; o.name = n
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=.001); bm.to_mesh(o.data); bm.free()
    names = []; o.data.materials.clear()
    for p in o.data.polygons:
        k = zone(n, p.center)
        if k not in names: names.append(k); o.data.materials.append(M[k])
        p.material_index = names.index(k)
    o.scale = (.001, .001, .001); bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(24))
    objs[n] = [o]
    if n in SEATS:
        o.location = Vector(SEATS[n][0]) * .001
        for q in SEATS[n][1:]:
            c = o.copy(); bpy.context.collection.objects.link(c); c.location = Vector(q) * .001; objs[n].append(c)
if SHOT == 'explode':
    for n, l in objs.items():
        for o in l: o.location += Vector((*SIDE.get(n, (0, 0)), EXP[n] * .001))

PROD = bpy.data.collections.new('prod')
for l in objs.values():
    for o in l: PROD.objects.link(o)
NOKNOB = bpy.data.collections.new('noknob')   # the strip softbox skips the knob so its bead-blast top does not clip to white
for n, l in objs.items():
    if n != 'knob':
        for o in l: NOKNOB.objects.link(o)

# seamless cove, a shade greyer than the page paper (lesson pale-sweep-contrast)
bpy.ops.mesh.primitive_plane_add(size=3, location=(0, .3, 0)); fl = bpy.context.object
bm = bmesh.new(); bm.from_mesh(fl.data); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=80, use_grid_fill=True)
for v in bm.verts:
    y = v.co.y + .3; d = max(0, y - .16); v.co.z += d * d * 2.2
bm.to_mesh(fl.data); bm.free(); bpy.ops.object.shade_smooth()
cm = bpy.data.materials.new('cove'); cm.use_nodes = True; nt = cm.node_tree; b = nt.nodes['Principled BSDF']
b.inputs['Roughness'].default_value = .92; b.inputs['Specular IOR Level'].default_value = .2
tc = nt.nodes.new('ShaderNodeTexCoord'); gr = nt.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (float(os.environ.get('GS', '2.1')),) * 3; mp.inputs['Location'].default_value = (0, float(os.environ.get('GY', '-.33')), 0)
nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], gr.inputs['Vector'])
rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = lin(os.environ.get('FAR', '#1F1E1D')); rp.color_ramp.elements[1].color = lin(os.environ.get('NEAR', '#A39D95')); rp.color_ramp.elements[1].position = .85; rp.color_ramp.elements[0].position = .0
ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .05
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0; mr.inputs['To Min'].default_value = .25
mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
nt.links.new(gr.outputs['Color'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], mx.inputs[6])
nt.links.new(ao.outputs['AO'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], mx.inputs[7])
nt.links.new(mx.outputs[2], b.inputs['Base Color'])
fl.data.materials.append(cm)

w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('#5A5856'); w.node_tree.nodes['Background'].inputs[1].default_value = .08; sc.world = w
ctr = Vector((0, 0, .04 if SHOT != 'explode' else .21))
def area(n, loc, sx, sy, e, col='#FFFFFF', tgt=None, link=False, glossy=True):
    l = bpy.data.lights.new(n, 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = e; l.color = lin(col)[:3]
    o = bpy.data.objects.new(n, l); bpy.context.collection.objects.link(o); o.location = loc
    o.rotation_euler = ((tgt or ctr) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_glossy = glossy; o.visible_camera = False
    if link: o.light_linking.receiver_collection = PROD if link is True else link
    return o
K = float(os.environ.get('KEY', '1'))
area('key', (-.62, -.28, .42), .9, .6, 85 * K, '#FFF6EC', link=True)             # big soft key, camera-left, on the product only
area('keyset', (-.62, -.28, .42), .9, .6, float(os.environ.get('SET', '20')) * K, '#FFF6EC', glossy=False)       # the same key, weaker, for the set: a pool round the product
area('strip', (-.22, .52, .36), 1.0, .07, float(os.environ.get('STRIP', '5')) * K, '#FFFFFF', tgt=Vector((0, 0, .066)), link=NOKNOB)  # long strip softbox: the band in the brushed grille
area('fill', (.6, -.5, .12), .6, .4, 3 * K, '#E8EEF6', link=True)               # weak fill (under 1:10)
area('rimR', (.30, .36, .17), .05, .45, float(os.environ.get('RIM', '90')) * K, '#FFFFFF', tgt=Vector((0, 0, .05)), link=True)    # thin rims behind, product only:
area('rimL', (-.34, .30, .15), .05, .45, float(os.environ.get('RIM', '90')) * .8 * K, '#FFF1E4', tgt=Vector((0, 0, .05)), link=True)  # they draw the far edge against the dark cove
SETC = bpy.data.collections.new('set'); SETC.objects.link(fl)
pl = area('pool', (.05, float(os.environ.get('PY', '-.34')), .30), .25, .25, float(os.environ.get('POOL', '40')) * K, '#FFF8F0', tgt=Vector((0, -.06, 0)), glossy=False)  # small overhead light on the floor only: a pool and a tight contact shadow
pl.light_linking.receiver_collection = SETC
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co
if SHOT == 'hero':
    co.location = (.20, -.46, .29); tg = Vector((-.004, .0, .036)); cam.lens = 82
elif SHOT == 'top':
    co.location = (0, -.02, .55); tg = Vector((0, 0, .06)); cam.lens = 100
elif SHOT == 'detail':   # grille and knob, long lens
    co.location = (.17, -.30, .235); tg = Vector((.004, -.012, .066)); cam.lens = 135
else:                    # USB port and knob face the camera, front right
    co.location = (.62, -1.22, .74); tg = Vector((.004, 0, .214)); cam.lens = 98
co.rotation_euler = (tg - co.location).to_track_quat('-Z', 'Y').to_euler()
cam.dof.use_dof = SHOT in ('hero', 'detail'); cam.dof.focus_distance = (Vector((0, -.02, .066)) - co.location).length; cam.dof.aperture_fstop = 11
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .03
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(os.environ.get('EXPO', '-2.8'))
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
    p = world_to_camera_view(sc, co, c); pins[n] = {'n': NUM.get(n, 0), 'x': round(p.x, 4), 'y': round(1 - p.y, 4)}
json.dump(pins, open(OUT[:-4] + '.json', 'w'), indent=1)
print('DONE', OUT)
