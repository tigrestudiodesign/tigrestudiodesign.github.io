# TRES VUELTAS - product-light re-render of the day views (collection, chair, table) from TRES-VUELTAS.3dm.
# Uses Henry's fase4_final.py builders unchanged; only the Houdini cloth/mesh is read from the Rhino model
# (SILLA::TELA SIMULADA 96x30, LAMPARA::MALLA SIMULADA 96x60) instead of the OBJ exports. 1 unit = 100 mm.
# Light: one big soft key from the side, fill ~1/10, rim linked to the pieces only, a pool on the sweep linked
# to the sweep only, graded sweep a shade darker than the page paper, low-gloss floor for a contact shadow.
import bpy, math, sys
from mathutils import Vector as V
sys.path.insert(0, '/home/claude/tigrestudiodesign.github.io/tres-vueltas/files')
import rhino3dm, fase4_final as F
from vuelta_base import mat, lin, camara
ARGS = dict(a.split('=') for a in sys.argv[sys.argv.index('--') + 1:]) if '--' in sys.argv else {}
VIEW = ARGS.get('view', 'coleccion'); OUT = ARGS.get('out', '/tmp/tvl/%s.png' % VIEW)
SAMPLES = int(ARGS.get('s', 64)); RES = float(ARGS.get('res', .5)); K = float(ARGS.get('k', 1.))
M3 = rhino3dm.File3dm.Read('/home/claude/tigrestudiodesign.github.io/tres-vueltas/files/TRES-VUELTAS.3dm')
LY = {l.Index: l.FullPath for l in M3.Layers}
def malla3dm(capa):
    g = next(o.Geometry for o in M3.Objects if LY[o.Attributes.LayerIndex] == capa)
    return [(g.Vertices[i].X / 100, g.Vertices[i].Y / 100, g.Vertices[i].Z / 100) for i in range(len(g.Vertices))]
TELAS = {'silla_vacia.obj': malla3dm('SILLA::TELA SIMULADA'), 'lampara.obj': [(x - 13.3, y, z - 8.6) for x, y, z in malla3dm('LAMPARA::MALLA SIMULADA')]}
F.leer = lambda f, U, V_: TELAS[f]
def tejer(sc_, n, sup, hu, hv, gro, onda, mu, mv, cerrada=0):   # same as vuelta_base.tejer, Blender 4.2 modifier API
    t, ids = F.red_tejer(); me_ = bpy.data.meshes.new(n); o = bpy.data.objects.new(n, me_); sc_.collection.objects.link(o)
    m = o.modifiers.new('TEJER', 'NODES'); m.node_group = t
    for k, v_ in (('Superficie', sup), ('Hilos U', hu), ('Hilos V', hv), ('Grosor', gro), ('Onda', onda), ('Cerrada', cerrada), ('Material U', mu), ('Material V', mv)): m[ids[k]] = v_
    return o
F.tejer = tejer

for o in list(bpy.data.objects): bpy.data.objects.remove(o)
M = F.mats(); S = F.silla(M); T = F.mesa(M); LA = F.lampara(M, 0.04, 'LAMPARA DIA')
sc = bpy.data.scenes.new('LUZ ' + VIEW); bpy.context.window.scene = sc
pieces = bpy.data.collections.new('PIEZAS'); sc.collection.children.link(pieces)
def poner(col, p=(0, 0, 0), rz=0):
    e = bpy.data.objects.new('PIEZA ' + col.name, None); e.instance_type = 'COLLECTION'; e.instance_collection = col
    e.location = p; e.rotation_euler = (0, 0, math.radians(rz)); pieces.objects.link(e); return e
if VIEW == 'coleccion':
    poner(S, (-4.4, -.3, 0), 20); poner(T, (2.1, -1.5, 0), 10); poner(LA, (5.6, 1.6, 0), -28)
    sc['az'], sc['el'] = 0, 11; X, Y, lens, marg, foco, fst = 2400, 1800, 50, .11, (.5, -1.5, 3.2), .45
elif VIEW == 'silla':
    poner(S); sc['az'], sc['el'] = -34, 14; X, Y, lens, marg, foco, fst = 1600, 1600, 70, .13, (0, -2.8, 4.2), .45
else:
    poner(T); sc['az'], sc['el'] = -20, 15; X, Y, lens, marg, foco, fst = 1600, 1600, 70, .14, (0, -2, 4.), .4
az = math.radians(sc['az'])

# graded sweep: floor and wall a shade darker than the page paper #F2EEE6
N = 120; v = []
for i in range(N):
    t = i / (N - 1)
    if t < .5: y, z = -200 + 220 * t / .5, 0
    elif t < .85: a = (t - .5) / .35 * math.pi / 2; y, z = 20 + 45 * math.sin(a), 45 * (1 - math.cos(a))
    else: y, z = 65, 45 + 90 * (t - .85) / .15
    v += [(-260, y, z), (260, y, z)]
me = bpy.data.meshes.new('FONDO'); me.from_pydata(v, [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(N - 1)])
for p in me.polygons: p.use_smooth = True
fm = mat('FONDO LUZ', ARGS.get('bg', 'D9D3C9'), .92); b = next(x for x in fm.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
b.inputs['Specular IOR Level'].default_value = .12
fo = bpy.data.objects.new('FONDO', me); me.materials.append(fm); sc.collection.objects.link(fo)
fo.rotation_euler = (0, 0, az)   # sweep square to the camera

sweep_only = bpy.data.collections.new('SOLO FONDO'); sweep_only.objects.link(fo)
def area(n, p, e, s, c, tgt, sy=None, link=None, glossy=True):
    l = bpy.data.lights.new(n, 'AREA'); l.energy = e * K; l.color = c
    if sy: l.shape = 'RECTANGLE'; l.size = s; l.size_y = sy
    else: l.size = s
    o = bpy.data.objects.new(n, l); R = V(p); R.rotate(__import__('mathutils').Euler((0, 0, az)))
    T_ = V(tgt); T_.rotate(__import__('mathutils').Euler((0, 0, az)))
    o.location = R; o.rotation_euler = (T_ - R).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)
    if link: o.light_linking.receiver_collection = link
    o.visible_glossy = glossy; return o
cz = 5.5 if VIEW == 'coleccion' else 4.5
area('KEY', (-16, -8, 15), float(ARGS.get('ke', 9000)), 8, (1, .95, .9), (0, 0, cz), 6)
area('FILL', (15, -12, 5), float(ARGS.get('fe', 700)), 10, (.92, .95, 1), (0, 0, cz))
area('RIM', (9, 14, 13), float(ARGS.get('re', 3200)), 2.5, (1, .95, .88), (0, 0, cz), 14, link=pieces)
area('POOL', (0, 4, 30), float(ARGS.get('pe', 9000)), 22, (1, .97, .93), (0, 26, 0), link=sweep_only, glossy=False)
w = bpy.data.worlds.new('W'); w.use_nodes = True; bg = w.node_tree.nodes['Background']
bg.inputs[0].default_value = lin('E6E1D8'); bg.inputs[1].default_value = float(ARGS.get('wo', .12)); sc.world = w

r = sc.render; r.engine = 'CYCLES'; r.resolution_x = X; r.resolution_y = Y; r.resolution_percentage = int(RES * 100)
sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
sc.cycles.transparent_max_bounces = 16; sc.cycles.transmission_bounces = 16; sc.cycles.max_bounces = 12
sc.view_settings.view_transform = 'Khronos PBR Neutral'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(ARGS.get('ex', -.35))
camara(sc, foco, lens, marg, fst)
if 'border' in ARGS:
    x0, x1, y0, y1 = [float(q) for q in ARGS['border'].split(',')]; r.use_border = True; r.use_crop_to_border = True
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0, x1, y0, y1
r.image_settings.file_format = 'PNG'; r.filepath = OUT
bpy.ops.render.render(write_still=True, scene=sc.name); print('WROTE', OUT)
