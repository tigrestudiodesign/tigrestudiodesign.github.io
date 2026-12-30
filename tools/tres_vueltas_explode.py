# TRES VUELTAS - chair exploded on one vertical axis, from TRES-VUELTAS.3dm (tube axis, seat ropes)
# and the lashing layout of fase4_final.py. 1 unit = 100 mm, like the project scripts.
import bpy, json, math, sys, os
from mathutils import Vector as V
sys.path.insert(0, '/home/claude/tigrestudiodesign.github.io/tres-vueltas/files')
from vuelta_base import mat, lin
pi = math.pi; sin, cos = math.sin, math.cos
ARGS = dict(a.split('=') for a in sys.argv[sys.argv.index('--') + 1:]) if '--' in sys.argv else {}
OUT = ARGS.get('out', '/tmp/tvx/explode.png'); SAMPLES = int(ARGS.get('s', 64)); RES = float(ARGS.get('res', .5))
D = [float(x) for x in ARGS.get('d', '0,4.2,7.4,10.4').split(',')]   # lift per level (units)
AZ = float(ARGS.get('az', -32)); EL = float(ARGS.get('el', 14))
J = json.load(open(ARGS.get('json', '/tmp/tvx/chair.json')))
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene

def rope_mat(n, h, esc=26.):
    m = mat(n, h, .82); t = m.node_tree; b = next(x for x in t.nodes if x.type == 'BSDF_PRINCIPLED'); b.inputs['Sheen Weight'].default_value = .35
    c = t.nodes.new('ShaderNodeTexCoord'); w = t.nodes.new('ShaderNodeTexNoise'); w.inputs['Scale'].default_value = esc; w.inputs['Detail'].default_value = 3
    t.links.new(c.outputs['Object'], w.inputs['Vector']); u = t.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .45; u.inputs['Distance'].default_value = .02
    t.links.new(w.outputs[0], u.inputs['Height']); t.links.new(u.outputs[0], b.inputs['Normal']); return m
M = dict(T=mat('TUBO TINTA', '121214', .32, .5), P=rope_mat('CUERDA PAPEL', 'EFE8DA'), P2=rope_mat('CUERDA ARENA', 'D8CCB6'), L=rope_mat('CORDON NARANJA', 'FF6318', 40))

def curve_obj(n, L, r, m, cyclic=False, res=4, z=0.):
    c = bpy.data.curves.new(n, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = res; c.use_fill_caps = True
    for P, cy in L:
        s = c.splines.new('POLY'); s.points.add(len(P) - 1); s.use_cyclic_u = cy; s.use_smooth = True
        for q, p in zip(s.points, P): q.co = (p[0], p[1], p[2] + z, 1)
    o = bpy.data.objects.new(n, c); sc.collection.objects.link(o); c.materials.append(m); return o

mm = lambda P: [[x / 100, y / 100, z / 100] for x, y, z in P]
# 01 frame: the tube axis from the Rhino model, 28 mm tube
ax = J['SILLA::EJE'][0]; curve_obj('01 FRAME', [(mm(ax[0]), True)], .14, M['T'], res=10, z=D[0])
# 02 spokes (64, sand) and 03 turns (20, paper): the seat ropes from the Rhino model, 15 mm
curve_obj('02 SPOKES', [(mm(P), False) for P, c in J['SILLA::CUERDA RAYOS']], .075, M['P2'], z=D[1])
curve_obj('03 TURNS', [(mm(P), False) for P, c in J['SILLA::CUERDA VUELTAS']], .075, M['P'], z=D[2])
# 04 lashing: same layout as fase4_final.silla(): 62 wraps round the rim, 11 at the crossing
def pastilla(a, b, r, eje, n=9):
    a, b = V(a), V(b); u = b - a
    if u.length < 1e-4: u = V((0, 0, 1)).cross(eje)
    u.normalize(); w = eje.normalized().cross(u)
    return [b + r * (u * cos(t) + w * sin(t)) for t in [-pi / 2 + pi * i / n for i in range(n + 1)]] + [a + r * (u * cos(t) + w * sin(t)) for t in [pi / 2 + pi * i / n for i in range(n + 1)]]
pl = lambda a, R: V((R * sin(a), -R * cos(a), 5.7 - 1.75 * cos(a)))
def adentro(a):
    s = 1 - a / pi
    if a < .5: q = a / .5; q = q * q * (3 - 2 * q); s = -1 + (s + 1) * q
    return 3 + .155 * s - .215
W = []
for i in range(64):
    a = 2 * pi * (i + .5) / 64; e = pl(a + .01, 3) - pl(a - .01, 3); s0 = 1 - a / pi
    if .13 < a < 2 * pi - .13: W.append(pastilla(pl(a, 3 + .155 * s0), pl(a, adentro(a) + .05), .166, e))
for k in range(11):
    x = -.36 + k * .072; W.append(pastilla((x, -3.155, 3.95), (x, -2.845, 3.95), .17, V((1, 0, 0))))
NW = len(W)
curve_obj('04 LASHING', [([list(p) for p in P], True) for P in W], .03, M['L'], z=D[3])
print('lashing wraps', NW)

# set: graded sweep a shade darker than the page paper
N = 48; v = []
for i in range(N):
    t = i / (N - 1)
    if t < .55: y, z = -60 + 100 * t / .55, 0
    elif t < .8: a = (t - .55) / .25 * pi / 2; y, z = 40 + 16 * sin(a), 16 * (1 - cos(a))
    else: y, z = 56, 16 + 90 * (t - .8) / .2
    v += [(-260, y + float(ARGS.get('wy', -28)), z), (260, y + float(ARGS.get('wy', -28)), z)]
me = bpy.data.meshes.new('FONDO'); me.from_pydata(v, [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(N - 1)])
for p in me.polygons: p.use_smooth = True
me.materials.append(mat('FONDO', ARGS.get('bg', 'E4DFD6'), .8)); fo = bpy.data.objects.new('FONDO', me); sc.collection.objects.link(fo)

def area(n, p, e, s, c, tgt=(0, 0, 9), sy=None):
    l = bpy.data.lights.new(n, 'AREA'); l.energy = e; l.color = c
    if sy: l.shape = 'RECTANGLE'; l.size = s; l.size_y = sy
    else: l.size = s
    o = bpy.data.objects.new(n, l); o.location = p; o.rotation_euler = (V(tgt) - V(p)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); return o
K = float(ARGS.get('k', 1.))
area('KEY', (-14, -9, 16), 5200 * K, 7, (1, .95, .9), (0, 0, 7), 10)           # big soft key, side
area('FILL', (14, -10, 6), 380 * K, 10, (.9, .94, 1), (0, 0, 7))             # fill about a tenth of the key
rim = area('RIM', (8, 16, 14), 2600 * K, 2.2, (1, .96, .9), (0, 0, 8), 12)  # strip behind for the silhouette
w = bpy.data.worlds.new('W'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('ECE8DF'); w.node_tree.nodes['Background'].inputs[1].default_value = float(ARGS.get('wo', .25)); sc.world = w

# camera: all four levels in frame
az, el = math.radians(AZ), math.radians(EL); d = V((sin(az) * cos(el), -cos(az) * cos(el), sin(el)))
ce = V((0, 0, (D[3] + 7.6) / 2 + float(ARGS.get('cz', .2)))); cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = float(ARGS.get('lens', 85)); cam.location = ce + d * float(ARGS.get('dist', 62)); cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
cam.data.shift_y = float(ARGS.get('sy', 0)); cam.data.shift_x = float(ARGS.get('sx', 0))
r = sc.render; r.engine = 'CYCLES'; r.resolution_x = int(1600 * RES); r.resolution_y = int(2000 * RES); r.film_transparent = False
sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
sc.view_settings.view_transform = 'Khronos PBR Neutral'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(ARGS.get('ex', -.35))
r.image_settings.file_format = 'PNG'; r.filepath = OUT
bpy.ops.render.render(write_still=True)
# label anchors (fraction of the frame, from top-left) for the HTML call-outs
from bpy_extras.object_utils import world_to_camera_view as wcv
A = {'01': V((3.3, 0, 1.6 + D[0])), '02': V((2.6, .6, 5.2 + D[1])), '03': V((2.4, .4, 5.6 + D[2])), '04': V((2.9, .2, 6.2 + D[3]))}
dg = bpy.context.evaluated_depsgraph_get(); out = {}
for k, p in A.items():
    q = wcv(sc, cam, p); out[k] = [round(q.x, 4), round(1 - q.y, 4)]
# extremes of every part on screen, to check margins and gaps
for o in sc.objects:
    if o.type != 'CURVE': continue
    m = o.evaluated_get(dg).to_mesh(); P = [wcv(sc, cam, o.matrix_world @ vv.co) for vv in list(m.vertices)[::7]]
    out[o.name] = [round(min(p.x for p in P), 3), round(max(p.x for p in P), 3), round(1 - max(p.y for p in P), 3), round(1 - min(p.y for p in P), 3)]
json.dump(out, open(OUT.rsplit('.', 1)[0] + '.json', 'w'), indent=1); print(out)
