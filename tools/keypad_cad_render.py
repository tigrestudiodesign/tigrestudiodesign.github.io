"""PARAMETRIC KEYPAD · renders from the CAD solids (Dec 22 2026). Tigre Studio.
Reads parts.json and the placed per-part STLs (mm, Z up, front to -Y). The case is Henry's Rhino solid with its Voronoi grooves.
usage: python3.11 tools/keypad_cad_render.py <out_dir> <hero|exploded> <out.png> [W H spp]
"""
import sys, os, json, math
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
SRC, SHOT, OUT = sys.argv[1:4]
W, H, SPP = [int(v) for v in (sys.argv[4:7] or (2000, 1250, 64))]
MM = .001; EX = SHOT == 'exploded'
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene

def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]+[1]
def mat(n, col, rough=.5, metal=0, coat=0, spec=.4, grain=0, scale=2600):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .08; b.inputs['Specular IOR Level'].default_value = spec
    if grain:
        n1 = nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = scale; n1.inputs['Detail'].default_value = 4
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = grain; bp.inputs['Distance'].default_value = .0001
        nt.links.new(n1.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
STEEL = mat('steel', '#A9ADB3', .3, 1); BRASS = mat('brass', '#C9A45A', .3, 1); EPOXY = mat('epoxy', '#17181A', .45); PCB = mat('pcb', '#0F3A2C', .6, spec=.2)
ORANGE = mat('orange', '#FF4D12', .45, spec=.3, grain=.12); INK = mat('legend', '#26272A', .6)
DARK = mat('anodise', '#24262A', .42, .65, grain=.1)
M = dict(caja=mat('case', '#E4E1DA', .62, spec=.25, grain=.15), placa=DARK, base=DARK, pcb=PCB, placa_usb=PCB, interruptor=mat('switch', '#1E1F22', .4), zocalo=mat('socket', '#2B2D31', .6),
  led=mat('led', '#F4F1E6', .3), vastago=ORANGE, tecla=mat('pbt', '#F3F1EB', .5, spec=.3, grain=.15), tecla_encendido=ORANGE, encoder=mat('zinc', '#8D9197', .4, 1), eje=BRASS,
  perilla=mat('knob', '#1B1C1F', .34, .7), punto=ORANGE, usb=mat('shell', '#B9BDC3', .28, 1), usb_lengueta=EPOXY, conector_usb=mat('cream', '#EFE9D8', .5), controlador=EPOXY, memoria=EPOXY,
  regulador=EPOXY, cristal=STEEL, pasivo=mat('ceramic', '#C8B48A', .5), separador=BRASS, tornillo=STEEL, pata=mat('rubber', '#2A2B2E', .85))
M['conector_placa'] = M['conector_usb']
def pick(b):
    k = max((k for k in M if b.startswith(k)), key=len); return M[k]
# one vertical axis, lift per part in mm
LIFT = [(('perilla', 'punto'), 150), (('tecla',), 140), (('caja',), 105), (('placa_usb', 'usb', 'conector_usb', 'tornillo_usb'), 10), (('interruptor', 'vastago'), 71), (('placa',), 47), (('encoder', 'eje'), 30),
        (('separador',), 27), (('pcb', 'conector_placa', 'controlador', 'memoria', 'regulador', 'cristal', 'pasivo'), 18), (('zocalo', 'led'), 8), (('base',), -12), (('tornillo[',), -36), (('pata',), -46)]
def lift(b):
    if not EX: return 0
    for ks, z in LIFT:
        if any(b.startswith(k) for k in ks): return z
    raise SystemExit('no lift for '+b)
D = json.load(open(os.path.join(SRC, 'parts.json')))['parts']; parts = []
def load(e):
    bpy.ops.wm.stl_import(filepath=os.path.join(SRC, e['file'])); o = bpy.context.object; me = o.data; o.name = e['body']
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(me); bm.free()
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(28)); me.materials.clear(); me.materials.append(pick(e['body'])); return o
for e in D:
    if not EX and e['min'][2] < 1.4 and not e['body'].startswith(('pata', 'caja')): pass
    parts.append(load(e))
# legends: up-facing triangles that sit below the plain key profile (the power key has the same form, no number)
ref = next(o for o in parts if o.name == 'tecla_encendido'); t = BVHTree.FromPolygons([v.co.copy() for v in ref.data.vertices], [list(p.vertices) for p in ref.data.polygons])
RO = Vector(next(e for e in D if e['body'] == 'tecla_encendido')['origin'])
for e, o in zip(D, parts):
    if e['body'][:6] == 'tecla_' and e['body'][6:].isdigit():
        o.data.materials.append(INK); n = 0; d0 = RO-Vector(e['origin'])
        for p in o.data.polygons:
            c = p.center+d0; hit = t.ray_cast(Vector((c.x, c.y, 60)), Vector((0, 0, -1)))[0]
            if hit and p.normal.z > .5 and .03 < hit.z-c.z < 1.2 and c.z > 20: p.material_index = 1; n += 1
        print(e['body'], 'legend faces', n)
for o in parts:
    o.scale = (MM,)*3; o.location = (0, 0, lift(o.name)*MM)
bpy.context.view_layer.update()
zmin = min((o.matrix_world @ Vector(c)).z for o in parts for c in o.bound_box)-(.012 if EX else 0)

R = .25; Y0 = .2
prof = [(-2, 0)]+[(Y0+R*math.sin(a), R-R*math.cos(a)) for a in [i*math.pi/80 for i in range(41)]]+[(Y0+R, 2.5)]
bm = bmesh.new(); A = [bm.verts.new((-3, y, z+zmin)) for y, z in prof]; B = [bm.verts.new((3, y, z+zmin)) for y, z in prof]
for i in range(len(prof)-1): bm.faces.new((A[i], B[i], B[i+1], A[i+1]))
me = bpy.data.meshes.new('cove'); bm.to_mesh(me); bm.free(); cv = bpy.data.objects.new('cove', me); bpy.context.collection.objects.link(cv)
for f in me.polygons: f.use_smooth = True
me.materials.append(mat('cove', os.environ.get('COVE', '#BDB3A2' if not EX else '#BBB6AD'), .95, spec=.1)); cv.rotation_euler.z = math.radians(float(os.environ.get('TURN', 0)))
w = bpy.data.worlds.new('w'); w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = lin('#B9B6B0'); bg.inputs[1].default_value = float(os.environ.get('AMB', .2)); sc.world = w
prod = bpy.data.collections.new('product')
for o in parts: prod.objects.link(o)
def soft(loc, look, sx, sy, p, col='#FFFFFF', only=False):
    l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = lin(col)[:3]
    o = bpy.data.objects.new('l', l); bpy.context.collection.objects.link(o); o.location = loc; o.visible_camera = False
    o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if only: o.light_linking.receiver_collection = prod
mid = .055 if EX else .012; k = 1.5 if EX else 1
soft((-.30*k, .10*k, .24*k+mid), (0, 0, mid), .30, .34, 2.0*k*k, '#FFFAF3')     # low key from back left: grooves and key flanks read
soft((.34*k, -.30*k, .14*k+mid), (0, 0, mid), .4, .4, (1.1 if EX else .45)*k*k, '#EAF0FF')
soft((.08, .30, .09+mid), (0, 0, mid), .4, .05, .8*k, only=True)
soft((0, -.02, .42+mid), (0, 0, mid), .4, .25, .55*k*k)
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co; cam.clip_start = .005
def aim(loc, look, lens, f=None):
    co.location = loc; d = Vector(look)-Vector(loc); co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens
    if f: cam.dof.use_dof = True; cam.dof.focus_distance = d.length-.02; cam.dof.aperture_fstop = f
if EX: aim((-.27, -.56, .33), (0, 0, .061), 75)
else: aim((-.155, -.255, .185), (.004, -.002, .012), 80, 14)
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(os.environ.get('EXPO', -.6 if EX else -.25))
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
if EX:
    from bpy_extras.object_utils import world_to_camera_view as wv
    an = {}
    for o in parts:
        P = [wv(sc, co, o.matrix_world @ v.co) for v in o.data.vertices]
        an[o.name] = [round(v, 4) for v in (min(p.x for p in P), 1-max(p.y for p in P), max(p.x for p in P), 1-min(p.y for p in P))]
    json.dump(an, open(OUT+'.json', 'w'))
print('DONE', OUT)
