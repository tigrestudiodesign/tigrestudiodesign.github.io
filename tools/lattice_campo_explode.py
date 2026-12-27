"""LATTICE TEXTILES · 01 CAMPO PERFORADO exploded layer view (Dec 27 2026). Tigre Studio.
Renders Henry's TIGRE_LAB_01_CAMPO_PERFORADO.3dm (Drive, read only): the curved perforated nappa panel (657 holes, one mesh),
the spacer backing and the 94 stitch segments of the two seams, lifted apart on one vertical axis, in Blender Cycles.
Writes the render plus proj.json (2D positions of layer anchors and corners, for call-outs and explode guides).
usage: python3.11 tools/lattice_campo_explode.py LAB01.3dm OUTDIR   env W H SPP GAP(mm) EL AZ LENS"""
import sys, os, math, json
import bpy, mathutils, rhino3dm
from bpy_extras.object_utils import world_to_camera_view
SRC, OUTD = sys.argv[1], sys.argv[2]; os.makedirs(OUTD, exist_ok=True)
W = int(os.environ.get('W', 1800)); H = int(os.environ.get('H', 1350)); SPP = int(os.environ.get('SPP', 96))
GAP = float(os.environ.get('GAP', 62)); S = .01
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]; return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c] + [1]
def mat(n, col, rough, grain=0, sheen=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough
    if sheen: b.inputs['Sheen Weight'].default_value = sheen
    if grain:
        tc = nt.nodes.new('ShaderNodeTexCoord'); vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 900
        nt.links.new(tc.outputs['Object'], vo.inputs['Vector']); bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = grain; bp.inputs['Distance'].default_value = .0004
        nt.links.new(vo.outputs['Distance'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
NAPPA, BACK, THREAD = mat('nappa', '#E8592A', .55, grain=.25), mat('backing', '#2B2C30', .8), mat('thread', '#FFB000', .5, sheen=.4)
m3 = rhino3dm.File3dm.Read(SRC); layers = {'nappa': [], 'back': [], 'thread': []}
for i, ob in enumerate(m3.Objects):
    g = ob.Geometry
    if type(g).__name__ != 'Mesh': continue
    nf = len(g.Faces); key = 'nappa' if nf > 100000 else 'back' if nf > 1000 else 'thread'
    lift = {'back': 0, 'nappa': GAP, 'thread': 2*GAP}[key]
    V = [(g.Vertices[k].X*S, g.Vertices[k].Y*S, (g.Vertices[k].Z + lift)*S) for k in range(len(g.Vertices))]
    F = []
    for k in range(nf):
        f = g.Faces[k]; F.append((f[0], f[1], f[2]) if f[2] == f[3] else (f[0], f[1], f[2], f[3]))
    me = bpy.data.meshes.new('m%d' % i); me.from_pydata(V, [], F); me.update()
    o = bpy.data.objects.new('%s%d' % (key, i), me); sc.collection.objects.link(o); layers[key].append(o)
    o.data.materials.append({'nappa': NAPPA, 'back': BACK, 'thread': THREAD}[key])
    for p in me.polygons: p.use_smooth = True
    if nf > 1000:
        bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40)); o.select_set(False)
allo = [o for v in layers.values() for o in v]
bb = [o.matrix_world @ mathutils.Vector(v) for o in allo for v in o.bound_box]
lo = mathutils.Vector([min(p[i] for p in bb) for i in range(3)]); hi = mathutils.Vector([max(p[i] for p in bb) for i in range(3)]); ctr = (lo + hi) / 2
L = max(hi.x - lo.x, hi.y - lo.y); print('bounds', lo, hi)
# backdrop: floor + curved cove for a graded studio sweep
bpy.ops.mesh.primitive_plane_add(size=L*30, location=(ctr.x, ctr.y, lo.z - .3*S)); fl = bpy.context.object
fl.data.materials.append(mat('floor', os.environ.get('FLOOR', '#CFCAC0'), .92))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('#D8D3CA'); w.node_tree.nodes['Background'].inputs[1].default_value = .5
def area(name, sx, sy, p, col='#FFFFFF'):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size = sx*L; l.size_y = sy*L; l.energy = p*L*L; l.color = lin(col)[:3]
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.visible_camera = False; return o
def place(o, loc, look=ctr):
    o.location = loc; o.rotation_euler = (mathutils.Vector(look) - mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
key = area('key', 1.6, 1.0, float(os.environ.get('KEY', 30)), '#FFF3E4'); rim = area('rim', 1.8, .5, float(os.environ.get('RIM', 16)), '#DDE8FF'); fill = area('fill', 1.4, 1.4, float(os.environ.get('FILL', 5)))
place(key, ctr + mathutils.Vector((-1.4*L, -.6*L, 1.6*L))); place(rim, ctr + mathutils.Vector((.3*L, 1.6*L, .9*L))); place(fill, ctr + mathutils.Vector((1.5*L, -1.0*L, .8*L)))
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
cam.lens = float(os.environ.get('LENS', 70)); cam.clip_start = .001
az = math.radians(float(os.environ.get('AZ', -118))); el = math.radians(float(os.environ.get('EL', 24))); d = L*float(os.environ.get('DIST', 3.9))
look = ctr + mathutils.Vector((0, 0, float(os.environ.get('LOOKZ', 0))*L))
pos = look + mathutils.Vector((math.cos(az)*math.cos(el), math.sin(az)*math.cos(el), math.sin(el)))*d
co.location = pos; co.rotation_euler = (look - pos).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'Standard'
sc.render.film_transparent = False
bpy.context.view_layer.update()
def P(v):
    c = world_to_camera_view(sc, co, mathutils.Vector(v)); return [round(c.x, 4), round(1 - c.y, 4)]
out = {'W': W, 'H': H}
for k, obs in layers.items():
    pts = [o.matrix_world @ mathutils.Vector(v) for o in obs for v in o.bound_box]
    a = mathutils.Vector([min(p[i] for p in pts) for i in range(3)]); b = mathutils.Vector([max(p[i] for p in pts) for i in range(3)])
    out[k] = {'center': P((a + b)/2), 'corners': [P((x, y, (a.z+b.z)/2)) for x in (a.x, b.x) for y in (a.y, b.y)], 'min': list(a), 'max': list(b)}
# vertical explode guides at two panel corners: real surface heights from each layer's own mesh near that corner
import bmesh
def zat(obs, x, y):
    best = None
    for o in obs:
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            dd = (p.x - x)**2 + (p.y - y)**2
            if best is None or dd < best[0]: best = (dd, p.z)
    return best[1]
gl = []
for (x, y) in [(lo.x + .002, lo.y + .002), (hi.x - .002, lo.y + .002), (lo.x + .002, hi.y - .002)]:
    zb = zat(layers['back'], x, y); zn = zat(layers['nappa'], x, y)
    gl.append([P((x, y, zb)), P((x, y, zn - .3*S))]); gl.append([P((x, y, zn)), P((x, y, zn + GAP*S))])
out['guides'] = gl
json.dump(out, open(os.path.join(OUTD, 'proj.json'), 'w'), indent=1)
if os.environ.get('NORENDER'): sys.exit()
sc.render.filepath = os.path.join(OUTD, 'explode.png'); bpy.ops.render.render(write_still=True); print('DONE')
