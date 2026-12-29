"""ATTRACTOR S-01: FORM UP CLOSE. Three macro shots of the edges, rendered in the launch light of
tools/attractor_speaker_launch.py, straight from the 3D Builds CAD export (artifact 94270435):
  model.export {"file": "built.json", "fine": true}  -> meshes at about 0.01 mm WITH the CAD's own surface normals,
so fillets, chamfers and flutes render without facets or smoothing streaks.

usage: python3.11 tools/attractor_edges_render.py built.json <knob|section|base|rim> out.png [W H spp]
Shipped Dec 29 2026 (1600 x 1200):  CARD=7 EXPO=-3.25 ... knob 48 spp · EXPO=-3.3 ... section 64 · RIM=55 EXPO=-3.05 ... base 64
'section' cuts every body on x = 0.4 mm (off the centre plane, where coplanar faces streak) (bmesh bisect + flat caps) through the knob and the USB-C port.
"""
import sys, os, math, json, base64
import numpy as np
import bpy
from mathutils import Vector
SRC, SHOT, OUT = sys.argv[1:4]
W = int(sys.argv[4]) if len(sys.argv) > 4 else 1600
H = int(sys.argv[5]) if len(sys.argv) > 5 else 1200
SPP = int(sys.argv[6]) if len(sys.argv) > 6 else 96
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (1,)


def mat(name, hexc, rough, metal=0.0, spec=0.3, bump=0.0, brush=False, radial=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(hexc); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; b.inputs['Specular IOR Level'].default_value = spec
    if bump:   # fine moulded texture (VDI-like)
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 900; n.inputs['Detail'].default_value = 2
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .00004
        nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    if brush:  # linear brush along X: noise stretched across Y
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (30, 6000, 30)
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = 4
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .08; bp.inputs['Distance'].default_value = .00002
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], n.inputs['Vector'])
        nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


M = {
 'housing': mat('PC/ABS housing', '#FF5A1F', .48, spec=.12, bump=.25),
 'grille':  mat('5052 brushed, clear anodised', '#CDCED0', .30, metal=1, brush=True),
 'knob':    mat('6061 bead-blast, clear anodised', '#D6D7D9', .5, metal=1),
 'foot':    mat('silicone 60A', '#2E2F33', .86, spec=.08),
 'dark':    mat('PC/ABS black', '#1C1C1F', .62, spec=.25),
 'steel':   mat('304 stainless', '#A7A9AD', .3, metal=1),
}
d = json.load(open(SRC))
ROLE = {'housing': 'housing', 'grille': 'grille', 'knob': 'knob', 'foot': 'foot', 'grub': 'steel', 'encoder_shaft': 'steel', 'screws': 'steel', 'driver_screws': 'steel', 'tray_screws': 'steel'}
# only the outside parts show in these macros; the inside parts (driver, boards, baffle) sit dark behind the grille holes
SHOW = ('housing', 'grille', 'knob', 'foot', 'baffle', 'driver', 'charger')
if SHOT == 'section':   # every body, cut on the x = 0 plane through the knob and the charge port
    SHOW = tuple(b['id'].split('#', 1)[1] for b in d['bodies'])

PROD = bpy.data.collections.new('prod'); sc.collection.children.link(PROD)
objs = {}
for b in d['bodies']:
    name = b['id'].split('#', 1)[1]
    if name not in SHOW: continue
    s = d['shapes'][b['shape']]
    P = np.frombuffer(base64.b64decode(s['positions']), '<f4').reshape(-1, 3).astype(np.float64)
    N = np.frombuffer(base64.b64decode(s['normals']), '<f4').reshape(-1, 3).astype(np.float64)
    I = np.frombuffer(base64.b64decode(s['indices']), '<u4').reshape(-1, 3)
    Mx = np.array(b['matrix'], float).reshape(4, 4).T
    P = (P @ Mx[:3, :3].T + Mx[:3, 3]) * .001
    N = N @ Mx[:3, :3].T
    me = bpy.data.meshes.new(name)
    me.from_pydata(P.tolist(), [], I.tolist()); me.update()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    nn = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
    if SHOT != 'section': me.normals_split_custom_set_from_vertices(nn.tolist())
    me.materials.append(M[ROLE.get(name.split('[')[0], 'dark')])
    o = bpy.data.objects.new(name, me); PROD.objects.link(o); objs[name] = o
print('bodies', list(objs))
if SHOT == 'section':
    import bmesh as _bm
    # cut faces: one tone darker than the skin for metals (a flat cap facing the key clips otherwise), lighter than the skin
    # for the dark inner parts, so what is cut reads apart from what is behind it
    CAP = {'housing': mat('cut PC/ABS', '#E8541C', .85, spec=.05), 'grille': mat('cut 5052', '#7C7E82', .55, metal=.6, spec=.2, brush=True),
           'knob': mat('cut 6061', '#7C7E82', .55, metal=.6, spec=.2, brush=True), 'steel': mat('cut steel', '#6E7074', .55, metal=.6, spec=.2),
           'foot': mat('cut silicone', '#45464B', .9, spec=.05), 'dark': mat('cut dark', '#5C5E64', .75, spec=.1),
           'foam': mat('cut foam', '#B9B2A4', .95, spec=.05), 'fr4': mat('cut FR4', '#9C8E66', .8, spec=.1)}
    CUTROLE = {'baffle_seal': 'foam', 'driver_seal': 'foam', 'encoder_seal': 'foam', 'switch_seal': 'foam', 'pads': 'foam',
               'controller': 'fr4', 'charger': 'fr4', 'amp': 'fr4', 'encoder': 'fr4', 'thermistor': 'fr4'}   # each part's cut reads apart from its neighbour
    for n, o in objs.items():
        bm = _bm.new(); bm.from_mesh(o.data)
        _bm.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
        r = _bm.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(float(os.environ.get('CUTX', '.0004')), 0, 0), plane_no=(1, 0, 0), clear_inner=True)
        cut = [e for e in r['geom_cut'] if isinstance(e, _bm.types.BMEdge)]
        if cut:
            f = _bm.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=cut, normal=(-1, 0, 0))
            rk = CUTROLE.get(n.split('[')[0]) or ROLE.get(n.split('[')[0], 'dark'); o.data.materials.append(CAP[rk]); ci = len(o.data.materials) - 1
            for fa in f['geom']:
                if isinstance(fa, _bm.types.BMFace): fa.smooth = False; fa.material_index = ci
        bm.to_mesh(o.data); bm.free()
        if len(o.data.vertices) == 0: o.hide_render = True; continue
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(30)); o.select_set(False)
NOKNOB = bpy.data.collections.new('noknob')
for n, o in objs.items():
    if n != 'knob': NOKNOB.objects.link(o)
NOGRILLE = bpy.data.collections.new('nogrille')   # the tall rims mirror in the flat grille as a white wash in the top-down macros
for n, o in objs.items():
    if n != 'grille': NOGRILLE.objects.link(o)
RIMLINK = NOGRILLE if SHOT == 'rim' else PROD
if SHOT == 'knob':   # the rims are very bright small strips: off the flat knob top too, or it clips
    RIMLINK = bpy.data.collections.new('rimk')
    for n, o in objs.items():
        if n not in ('grille', 'knob'): RIMLINK.objects.link(o)

# seamless cove that falls off to dark behind (same as the launch hero)
import bmesh
bpy.ops.mesh.primitive_plane_add(size=3, location=(0, .3, 0)); fl = bpy.context.object
bm = bmesh.new(); bm.from_mesh(fl.data); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=80, use_grid_fill=True)
for v in bm.verts:
    y = v.co.y + .3; dd = max(0, y - .16); v.co.z += dd * dd * 2.2
bm.to_mesh(fl.data); bm.free(); bpy.ops.object.shade_smooth()
cm = bpy.data.materials.new('cove'); cm.use_nodes = True; nt = cm.node_tree; b = nt.nodes['Principled BSDF']
b.inputs['Roughness'].default_value = .92; b.inputs['Specular IOR Level'].default_value = .2
tc = nt.nodes.new('ShaderNodeTexCoord'); gr = nt.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (2.1,) * 3; mp.inputs['Location'].default_value = (0, -.33, 0)
nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], gr.inputs['Vector'])
rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = lin('#1F1E1D'); rp.color_ramp.elements[1].color = lin('#A39D95'); rp.color_ramp.elements[1].position = .85
ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .02
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0; mr.inputs['To Min'].default_value = .2
mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
nt.links.new(gr.outputs['Color'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], mx.inputs[6])
nt.links.new(ao.outputs['AO'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], mx.inputs[7])
nt.links.new(mx.outputs[2], b.inputs['Base Color'])
fl.data.materials.append(cm)
SETC = bpy.data.collections.new('set'); sc.collection.children.link(SETC)
for c in fl.users_collection: c.objects.unlink(fl)
SETC.objects.link(fl)

w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('#5A5856'); w.node_tree.nodes['Background'].inputs[1].default_value = .08; sc.world = w
ctr = Vector((0, 0, .04))


def area(n, loc, sx, sy, e, col='#FFFFFF', tgt=None, link=None, glossy=True):
    l = bpy.data.lights.new(n, 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = e; l.color = lin(col)[:3]
    o = bpy.data.objects.new(n, l); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = ((tgt or ctr) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_glossy = glossy; o.visible_camera = False
    if link is not None: o.light_linking.receiver_collection = link
    return o


K = float(os.environ.get('KEY', '1'))
KEYC = PROD
if SHOT == 'knob':   # the flat bead-blast knob top faces the big key and clips to white: it gets its own, weaker copy of the key
    KEYC = NOKNOB; KN = bpy.data.collections.new('kn'); KN.objects.link(objs['knob'])
    area('keyknob', (-.62, -.28, .42), .9, .6, 85 * K * float(os.environ.get('KNOBKEY', '1.6')), '#FFF6EC', link=KN)
kk = area('key', (-.62, -.28, .42), .9, .6, 85 * K, '#FFF6EC', link=KEYC)
if os.environ.get('KEYGLOSS') == '0': kk.visible_glossy = False
area('keyset', (-.62, -.28, .42), .9, .6, 20 * K, '#FFF6EC', glossy=False)
area('strip', (-.22, .52, .36), 1.0, .07, float(os.environ.get('STRIP', '0' if SHOT == 'knob' else '.4' if SHOT == 'rim' else '5')) * K, '#FFFFFF', tgt=Vector((0, 0, .066)), link=NOKNOB)
area('fill', (.6, -.5, .12), .6, .4, 3 * K, '#E8EEF6', link=PROD)
RIM = float(os.environ.get('RIM', '90'))
area('rimR', (.30, .36, .17), .05, .45, RIM * K, '#FFFFFF', tgt=Vector((0, 0, .05)), link=RIMLINK)
area('rimL', (-.34, .30, .15), .05, .45, RIM * .8 * K, '#FFF1E4', tgt=Vector((0, 0, .05)), link=RIMLINK)
area('pool', (.05, -.34, .30), .25, .25, 40 * K, '#FFF8F0', tgt=Vector((0, -.06, 0)), glossy=False, link=SETC)

for _n in os.environ.get('DIS', '').split(','):
    if _n and _n in bpy.data.objects: bpy.data.objects[_n].hide_render = True
if os.environ.get('NOBRUSH'):
    _b = M['grille'].node_tree.nodes['Principled BSDF']; _l = _b.inputs['Normal'].links
    if _l: M['grille'].node_tree.links.remove(_l[0])
if SHOT in ('knob', 'rim'):   # a big dim card where the flat grille mirrors it from these high views: brushed aluminium reads light, not black
    GR = bpy.data.collections.new('gr'); GR.objects.link(objs['grille'])
    cd = area('card', (-.22, .42, .36), .9, .5, float(os.environ.get('CARD', '14')) * K, '#FFFFFF', tgt=Vector((0, -.03, .066)), link=GR)
    cd.visible_diffuse = False
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
cam.clip_start = .005
if SHOT == 'knob':      # the knob from front-right, above: flutes, top chamfer, dish and index mark, its seat in the grille
    tg = Vector((0, -.036, .076)); co.location = tg + Vector((.075, -.14, .095)); cam.lens = 105; fs = 32
elif SHOT == 'rim':     # grazing along the front-left rim: the grille sits 1.2 mm under the housing lip in a 0.2 mm gap
    a = math.radians(int(os.environ.get('RIMA', '278'))); r = .0595
    tg = Vector((r * math.cos(a), r * math.sin(a), .0645))
    co.location = tg + Vector((math.cos(a) * .036, math.sin(a) * .036, .072)); cam.lens = 135; fs = 22
elif SHOT == 'section':   # the cut face, from the key side
    tg = Vector((0, -.040, .042)); co.location = tg + Vector((-.17, -.06, .045)); cam.lens = 56; fs = 22
else:                   # base: the 12 mm radius rolls under into the dark silicone foot ring, USB-C port above
    tg = Vector((-.012, -.048, .018)); co.location = tg + Vector((.11, -.20, .004)); cam.lens = 100; fs = 22
co.rotation_euler = (tg - co.location).to_track_quat('-Z', 'Y').to_euler()
cam.dof.use_dof = True; cam.dof.focus_distance = (tg - co.location).length; cam.dof.aperture_fstop = float(os.environ.get('FSTOP', fs))
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .02
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(os.environ.get('EXPO', '-2.8'))
if os.environ.get('BORDER'):
    x0, y0, x1, y1 = map(float, os.environ['BORDER'].split(',')); sc.render.use_border = True; sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_min_y, sc.render.border_max_x, sc.render.border_max_y = x0, y0, x1, y1
sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True)
print('DONE', OUT)
