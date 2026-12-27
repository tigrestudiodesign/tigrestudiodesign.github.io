"""PARAMETRIC KEYPAD · COLOURWAYS from the CAD solids (Dec 27 2026). Tigre Studio. WAY=glacier|graphite|sand|signal (signal = the hero's launch colourway).
Same parts, camera and lights as tools/kp_hero_light.py (the hero); only the case, keycap, power key and legend materials change.
Same parts, materials and camera as keypad_cad_render.py 'hero'; new product-photography lighting: one large soft key from camera-left,
weak fill, thin rim, a softbox that mirrors in the keycaps and knob, a gradient cove and a grounded contact shadow.
Reads parts.json and the placed per-part STLs (mm, Z up, front to -Y). The case is Henry's Rhino solid with its Voronoi grooves.
usage: python3.11 tools/kp_hero_light.py <cad_dir> hero <out.png> [W H spp]   (CLAY=1 for a clay check)
"""
import sys, os, json, math
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
SRC, SHOT, OUT = sys.argv[1:4]
W, H, SPP = [int(v) for v in (sys.argv[4:7] or (2000, 1250, 64))]
MM = .001; EX = False; CLAY = os.environ.get('CLAY') == '1'
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene

def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]+[1]
def mat(n, col, rough=.5, metal=0, coat=0, spec=.4, grain=0, scale=2600):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    if CLAY and n != 'cove': col, rough, metal, coat, grain = '#C9C6C0', .6, 0, 0, 0
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .08; b.inputs['Specular IOR Level'].default_value = spec
    if grain:
        n1 = nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = scale; n1.inputs['Detail'].default_value = 4
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = grain; bp.inputs['Distance'].default_value = .0001
        nt.links.new(n1.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
STEEL = mat('steel', '#A9ADB3', .3, 1); BRASS = mat('brass', '#C9A45A', .3, 1); EPOXY = mat('epoxy', '#17181A', .45); PCB = mat('pcb', '#0F3A2C', .6, spec=.2)
ORANGE = mat('orange', '#FF4D12', .36, spec=.45, grain=.06); INK = mat('legend', '#26272A', .6)
DARK = mat('anodise', '#24262A', .42, .65, grain=.1)
CW = dict(glacier=dict(case=('#AEB2B8', .40, .85), keys='#1FA6D6', pwr='#8FE0BD', pr=.62, leg='#16181B'),
  graphite=dict(case=('#3A3C40', .42, .7), keys='#FF5A1F', pwr='#F2EFE8', pr=.46, leg='#16181B'),
  sand=dict(case=('#D8CBB3', .40, .85), keys='#1F3A6B', pwr='#E8B04A', pr=.46, leg='#F2EEE6'),
  signal=dict(case=('#E4E1DA', .62, 0), keys='#F3F1EB', pwr='#FF4D12', pr=.46, leg='#26272A'))[os.environ.get('WAY', 'graphite')]
INK = mat('legend', CW['leg'], .6)
M = dict(caja=mat('case', CW['case'][0], CW['case'][1], CW['case'][2], spec=.4, grain=.12), placa=DARK, base=DARK, pcb=PCB, placa_usb=PCB, interruptor=mat('switch', '#1E1F22', .4), zocalo=mat('socket', '#2B2D31', .6),
  led=mat('led', '#F4F1E6', .3), vastago=ORANGE, tecla=mat('pbt', CW['keys'], .52, spec=.4, grain=.1), tecla_encendido=mat('pbt_power', CW['pwr'], CW['pr'], spec=.3, grain=.06), encoder=mat('zinc', '#8D9197', .4, 1), eje=BRASS,
  perilla=mat('knob', '#1B1C1F', .14, 0, spec=.5), punto=ORANGE, usb=mat('shell', '#B9BDC3', .28, 1), usb_lengueta=EPOXY, conector_usb=mat('cream', '#EFE9D8', .5), controlador=EPOXY, memoria=EPOXY,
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


# cove: floor sweeping up into a wall behind, gradient from a warm paper centre behind the product to a darker sand at the edges
R = .25; Y0 = .2
prof = [(-2, 0)]+[(Y0+R*math.sin(a), R-R*math.cos(a)) for a in [i*math.pi/80 for i in range(41)]]+[(Y0+R, 2.5)]
bm = bmesh.new(); A = [bm.verts.new((-3, y, z+zmin)) for y, z in prof]; B = [bm.verts.new((3, y, z+zmin)) for y, z in prof]
for i in range(len(prof)-1): bm.faces.new((A[i], B[i], B[i+1], A[i+1]))
me = bpy.data.meshes.new('cove'); bm.to_mesh(me); bm.free(); cv = bpy.data.objects.new('cove', me); bpy.context.collection.objects.link(cv)
for f in me.polygons: f.use_smooth = True
E = lambda k, v: float(os.environ.get(k, v))
cm = mat('cove', '#C9BFAE', .95, spec=.08); nt = cm.node_tree; bs = nt.nodes['Principled BSDF']
tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); gd = nt.nodes.new('ShaderNodeTexGradient'); gd.gradient_type = 'SPHERICAL'; rp = nt.nodes.new('ShaderNodeValToRGB')
GX, GY, GS = E('GX', -.02), E('GY', .07), E('GS', 6.0)
mp.inputs['Location'].default_value = (-GX*GS, -GY*GS, 0); mp.inputs['Scale'].default_value = (GS, GS, GS*.6)   # centre behind-left of the product, falls off toward the frame edges
nt.links.new(tc.outputs['Object'], mp.inputs[0]); nt.links.new(mp.outputs[0], gd.inputs[0]); nt.links.new(gd.outputs['Color'], rp.inputs[0])
rp.color_ramp.elements[0].color = lin(os.environ.get('COVE0', '#ADA391')); rp.color_ramp.elements[1].color = lin(os.environ.get('COVE1', '#EEE7DA'))
ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = E('AOD', .0); ao.samples = 16
mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0 if E('AOD', 0) > 0 else 0.0
nt.links.new(rp.outputs[0], mx.inputs[6]); nt.links.new(ao.outputs['AO'], mx.inputs[7]); nt.links.new(mx.outputs[2], bs.inputs['Base Color']); me.materials.append(cm)   # AOD>0: contact darkening under the product
w = bpy.data.worlds.new('w'); w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = lin('#B9B6B0'); bg.inputs[1].default_value = float(os.environ.get('AMB', .05)); sc.world = w
prod = bpy.data.collections.new('product'); bpy.context.scene.collection.children.link(prod)
for o in parts:
    for c in o.users_collection: c.objects.unlink(o)
    prod.objects.link(o)
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co; cam.clip_start = .005
def aim(loc, look, lens, f=None):
    co.location = loc; d = Vector(look)-Vector(loc); co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens
    if f: cam.dof.use_dof = True; cam.dof.focus_distance = d.length-.02; cam.dof.aperture_fstop = f
CAM, LOOK = (-.155, -.255, .185), (.004, -.002, .012)    # the hero camera, unchanged
aim(CAM, LOOK, 80, 14)
T = Vector((0, 0, .012))
def grp(n, keys):   # receiver collection for light linking: a card that only one set of parts sees
    g = bpy.data.collections.new(n)
    for o in parts:
        if o.name.startswith(keys): g.objects.link(o)
    return g
CAPS, KNOB, PWR = grp('caps', tuple('tecla_%d' % i for i in range(10))), grp('knob', ('perilla', 'punto')), grp('power', ('tecla_encendido',))
# the knob must not mirror the orange power key (it read as a glowing core in the knurl): hide that key from glossy rays only
for o in parts:
    if o.name == 'tecla_encendido': o.visible_glossy = False
# knob: glossy top (35 GU target), rougher knurled side, switched by the surface normal
km = M['perilla']; kt = km.node_tree; kb = kt.nodes['Principled BSDF']
gn = kt.nodes.new('ShaderNodeNewGeometry'); sz = kt.nodes.new('ShaderNodeSeparateXYZ'); mr = kt.nodes.new('ShaderNodeMapRange')
mr.inputs['From Min'].default_value = .55; mr.inputs['From Max'].default_value = .85; mr.inputs['To Min'].default_value = E('KSIDE', .42); mr.inputs['To Max'].default_value = E('KTOP', .07)
kt.links.new(gn.outputs['Normal'], sz.inputs[0]); kt.links.new(sz.outputs['Z'], mr.inputs['Value']); kt.links.new(mr.outputs['Result'], kb.inputs['Roughness'])
def soft(loc, sx, sy, p, col='#FFFFFF', only=False, look=T, spread=None):
    l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = lin(col)[:3]
    if spread: l.spread = math.radians(spread)
    o = bpy.data.objects.new('l', l); bpy.context.collection.objects.link(o); o.location = loc; o.visible_camera = False
    o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if only: o.light_linking.receiver_collection = prod if only is True else only
    return o
E = lambda k, v: float(os.environ.get(k, v))
# KEY: one large soft box from camera-left (the -X side, a little behind), ~35 deg up: left wall bright, top mid, front wall in falloff
soft((-.40, .10, .26), .55, .40, E('KEY', 2.0), '#FFF9F2')
# FILL: weak and broad from camera-right, low, keeps the front wall and the shadow side readable
soft((.34, -.36, .10), .50, .50, E('FILL', .26), '#EEF2FF')
# RIM: thin strip behind-right, product only, draws the back and right top edges against the cove
RIMC = bpy.data.collections.new('rimset')   # everything but the power key: the rim mirrored as a blown hotspot on its top
for o in parts:
    if o.name != 'tecla_encendido': RIMC.objects.link(o)
soft((.22, .24, .045), .40, .025, E('RIM', 2.5), '#FFFFFF', only=RIMC, look=(0, 0, .016))
# TOP: a weak overhead box so the top face stays the lightest plane (top > left wall > front wall)
soft((0, -.02, .42), .40, .25, E('TOP', .22), '#FFFFFF')
# REFLECTOR softbox: placed on the mirror direction of the camera off a flat key top, so its hard-edged rectangle shows in caps and knob
# (two cards on that line: a broad one only the keycaps see, a thin strip only the knob sees, so the knob top keeps its black and its dot)
MIR = T+Vector((.155, .255, .173)).normalized()*.30
soft(MIR, E('BW', .30), E('BH', .05), E('BOX', .008), '#FFFFFF', only=CAPS, spread=40)
KT = Vector((.0245, .0125, .032)); kd = KT-Vector(CAM); kd.z = -kd.z   # knob top centre (from parts.json) and its mirror ray
soft(KT+kd.normalized()*.30+Vector((0, 0, E('KZ', .006))), .30, E('KH', .006), E('KBOX', .0025), '#FFFFFF', only=KNOB, look=KT, spread=40)
soft(MIR, E('BW', .30), E('BH', .05), E('PBOX', .02), '#FFFFFF', only=PWR, spread=40)   # power key: its own, dimmer card so the hotspot holds colour
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(os.environ.get('EXPO', .4))
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
print('DONE', OUT)
