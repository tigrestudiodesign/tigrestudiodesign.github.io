"""TALUS HP-01 renders from the site model (talus/talus.glb, decoded with gltf-transform) and talus/geo.json.
Zones the web export lost are rebuilt from geometry: every upper vertex gets its height above the bite line
(midsole top profile zt(x) from geo.json), which drives the TPU rand, toe bumper and the forefoot perforation fade.
usage: python3 tools/talus_render.py <raw.glb> <shot> <out.png> [W H spp] [cw=basalt|glacier|alpenglow]
shots: hero, lateral, medial, toe, heel, bottom, detail, rock, explode, clay
"""
import sys, json, math, os
import bpy, bmesh
from mathutils import Vector
GLB, SHOT, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
W = int(sys.argv[4]) if len(sys.argv) > 4 else 2400
H = int(sys.argv[5]) if len(sys.argv) > 5 else 1500
SPP = int(sys.argv[6]) if len(sys.argv) > 6 else 64
CW = sys.argv[7] if len(sys.argv) > 7 else 'basalt'
G = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'talus', 'geo.json')))
WAYS = {  # mesh, mesh2 (heather), tpu, foam, rubber, lace, collar
    'basalt':    dict(mesh='#5A5E62', mesh2='#3E4246', tpu='#17181A', foam='#A3B07C', rubber='#F26A1B', lace='#F26A1B', collar='#1C1D1F'),
    'glacier':   dict(mesh='#CFD9DE', mesh2='#AFBEC6', tpu='#1F2E4A', foam='#F3F4F2', rubber='#2A9AA8', lace='#2A9AA8', collar='#1F2E4A'),
    'alpenglow': dict(mesh='#E2A08F', mesh2='#C9826F', tpu='#4A2560', foam='#F6E6D4', rubber='#6A3A86', lace='#F6E6D4', collar='#4A2560')}
C = WAYS[CW]; CLAY = SHOT == 'clay'

bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=GLB)
parts = [o for o in bpy.data.objects if o.type == 'MESH']


def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)


def newmat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes['Principled BSDF']


def plain(name, col, rough=.5, coat=0., sheen=0., spec=.5):
    m, nt, b = newmat(name); b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Specular IOR Level'].default_value = spec
    return m


# ---- bite-line height attribute on the upper
zt = [z / 100 for z in G['zt']]; xs = [x / 100 for x in G['xs']]
def zt_at(x):
    if x <= xs[0]: return zt[0]
    if x >= xs[-1]: return zt[-1]
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            k = (x - xs[i]) / (xs[i + 1] - xs[i]); return zt[i] * (1 - k) + zt[i + 1] * k
up = bpy.data.objects['up']; mw = up.matrix_world
att = up.data.attributes.new('bite', 'FLOAT', 'POINT'); attx = up.data.attributes.new('ux', 'FLOAT', 'POINT')
for v in up.data.vertices:
    p = mw @ v.co; att.data[v.index].value = p.z - zt_at(p.x); attx.data[v.index].value = p.x / 2.72


def upper_mat():
    m, nt, b = newmat('upper engineered mesh')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    # knit: fine directional wave + heather noise
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 160; wv.inputs['Distortion'].default_value = 1.5; wv.bands_direction = 'Z'
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    hz = nt.nodes.new('ShaderNodeTexNoise'); hz.inputs['Scale'].default_value = 40; hz.inputs['Detail'].default_value = 6; nt.links.new(tc.outputs['Object'], hz.inputs['Vector'])
    knit = nt.nodes.new('ShaderNodeMix'); knit.data_type = 'RGBA'; knit.inputs['A'].default_value = lin(C['mesh']); knit.inputs['B'].default_value = lin(C['mesh2'])
    km = nt.nodes.new('ShaderNodeMath'); km.operation = 'MULTIPLY'; nt.links.new(wv.outputs['Fac'], km.inputs[0]); nt.links.new(hz.outputs['Fac'], km.inputs[1])
    nt.links.new(km.outputs[0], knit.inputs['Factor'])
    # perforation fade in the forefoot (vent zone): dots by voronoi, density by x
    vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 42; vor.inputs['Randomness'].default_value = 0; nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
    ax = nt.nodes.new('ShaderNodeAttribute'); ax.attribute_name = 'ux'
    dr = nt.nodes.new('ShaderNodeMapRange'); dr.inputs['From Min'].default_value = .5; dr.inputs['From Max'].default_value = .85; dr.inputs['To Min'].default_value = 0; dr.inputs['To Max'].default_value = .3
    nt.links.new(ax.outputs['Fac'], dr.inputs['Value'])
    dot = nt.nodes.new('ShaderNodeMath'); dot.operation = 'LESS_THAN'; nt.links.new(vor.outputs['Distance'], dot.inputs[0]); nt.links.new(dr.outputs['Result'], dot.inputs[1])
    perf = nt.nodes.new('ShaderNodeMix'); perf.data_type = 'RGBA'; perf.inputs['B'].default_value = lin('#101112')
    nt.links.new(dot.outputs[0], perf.inputs['Factor']); nt.links.new(knit.outputs['Result'], perf.inputs['A'])
    # TPU rand: bite + 0..16 mm, rising to 26 mm around the toe bumper and 22 mm at the heel counter
    bt = nt.nodes.new('ShaderNodeAttribute'); bt.attribute_name = 'bite'
    lim = nt.nodes.new('ShaderNodeFloatCurve'); cm = lim.mapping; cm.clip_min_y = 0; cm.clip_max_y = 1
    pts = cm.curves[0].points; pts[0].location = (0, .22); pts[1].location = (1, .30); pts.new(.25, .12); pts.new(.78, .15)
    cm.update(); nt.links.new(ax.outputs['Fac'], lim.inputs['Value'])
    sc_ = nt.nodes.new('ShaderNodeMath'); sc_.operation = 'MULTIPLY'; sc_.inputs[1].default_value = 1.0; nt.links.new(lim.outputs['Value'], sc_.inputs[0])
    rand = nt.nodes.new('ShaderNodeMath'); rand.operation = 'LESS_THAN'; nt.links.new(bt.outputs['Fac'], rand.inputs[0]); nt.links.new(sc_.outputs[0], rand.inputs[1])
    col = nt.nodes.new('ShaderNodeMix'); col.data_type = 'RGBA'; col.inputs['B'].default_value = lin(C['tpu'])
    nt.links.new(rand.outputs[0], col.inputs['Factor']); nt.links.new(perf.outputs['Result'], col.inputs['A'])
    nt.links.new(col.outputs['Result'], b.inputs['Base Color'])
    rg = nt.nodes.new('ShaderNodeMapRange'); rg.inputs['To Min'].default_value = .78; rg.inputs['To Max'].default_value = .32
    nt.links.new(rand.outputs[0], rg.inputs['Value']); nt.links.new(rg.outputs['Result'], b.inputs['Roughness'])
    b.inputs['Sheen Weight'].default_value = .35; b.inputs['Sheen Tint'].default_value = (1, 1, 1, 1)
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .6; bp.inputs['Distance'].default_value = .004
    kb = nt.nodes.new('ShaderNodeMath'); kb.operation = 'MULTIPLY'; nt.links.new(wv.outputs['Fac'], kb.inputs[0])
    nr = nt.nodes.new('ShaderNodeMath'); nr.operation = 'SUBTRACT'; nr.inputs[0].default_value = 1; nt.links.new(rand.outputs[0], nr.inputs[1]); nt.links.new(nr.outputs[0], kb.inputs[1])
    nt.links.new(kb.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def foam_mat():
    m, nt, b = newmat('foam'); b.inputs['Base Color'].default_value = lin(C['foam']); b.inputs['Roughness'].default_value = .7
    b.inputs['Subsurface Weight'].default_value = .08; b.inputs['Subsurface Radius'].default_value = (1, .8, .6)
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1400; n.inputs['Detail'].default_value = 4
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .12; bp.inputs['Distance'].default_value = .0008
    nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


M = {'mesh': upper_mat(), 'foam': foam_mat(), 'plate': plain('plate', '#16171A', .35, coat=.4),
     'rubber': plain('rubber', C['rubber'], .72, spec=.3), 'lace': plain('flat lace', C['lace'], .6, sheen=.4),
     'collar': plain('collar tricot', C['collar'], .85, sheen=.5), 'overlay': plain('eyelet TPU', C['tpu'], .35, coat=.3),
     'tab': plain('tab', C['rubber'], .4), 'web': plain('pull loop webbing', C['lace'], .7, sheen=.3), 'tongue': plain('tongue', C['collar'], .85, sheen=.4)}
CLAYM = plain('clay', '#CFCBC4', .7)
for o in parts:
    for i, ms in enumerate(o.data.materials):
        o.data.materials[i] = CLAYM if CLAY else M.get(ms.name, ms)
    for p in o.data.polygons: p.use_smooth = True

# ---- explode: lift parts along Z in build order
if SHOT == 'explode':
    off = {'lugs': -.55, 'mid': -.25, 'up': .25, 'collar_roll': .45, 'tongue': .75, 'bow1': 1.05, 'pull_loop': .45, 'Cylinder': .75}
    for o in parts:
        o.location.z += off.get(o.name, .9 if o.name.startswith('Torus') else 0) + .62

# ---- set
def area(name, loc, look, size, power, col='#FFFFFF', sy=None):
    l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.energy = power; l.color = lin(col)[:3]
    if sy: l.shape = 'RECTANGLE'; l.size_y = sy
    o = bpy.data.objects.new(name, l); bpy.context.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

ctr = Vector((1.33, 0, .5))
if SHOT == 'rock':
    # wet basalt: a displaced slab, dark and glossy where water pools, moss in the cracks
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=260, y_subdivisions=200, size=1, location=(1.3, .2, -.02)); r = bpy.context.object; r.scale = (9, 7, 1)
    d = r.modifiers.new('d', 'DISPLACE'); t = bpy.data.textures.new('basalt', 'VORONOI'); t.noise_scale = .9; t.distance_metric = 'DISTANCE'; d.texture = t; d.strength = .45; d.mid_level = .6
    d2 = r.modifiers.new('d2', 'DISPLACE'); t2 = bpy.data.textures.new('grit', 'CLOUDS'); t2.noise_scale = .25; d2.texture = t2; d2.strength = .05
    bpy.ops.object.shade_smooth()
    m, nt, b = newmat('wet basalt'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3; n.inputs['Detail'].default_value = 8
    wet = nt.nodes.new('ShaderNodeMapRange'); wet.inputs['From Min'].default_value = .45; wet.inputs['From Max'].default_value = .55; wet.inputs['To Min'].default_value = .62; wet.inputs['To Max'].default_value = .05
    nt.links.new(n.outputs['Fac'], wet.inputs['Value']); nt.links.new(wet.outputs['Result'], b.inputs['Roughness'])
    g = nt.nodes.new('ShaderNodeTexNoise'); g.inputs['Scale'].default_value = 60; g.inputs['Detail'].default_value = 10
    rr = nt.nodes.new('ShaderNodeValToRGB'); rr.color_ramp.elements[0].color = lin('#0C0D0E'); rr.color_ramp.elements[1].position = .7; rr.color_ramp.elements[1].color = lin('#222325')
    mo = rr.color_ramp.elements.new(.97); mo.color = lin('#2F3A1C')
    nt.links.new(g.outputs['Fac'], rr.inputs['Fac']); nt.links.new(rr.outputs['Color'], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .4; nt.links.new(g.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    r.data.materials.append(m)
    bpy.context.view_layer.update()
    # sit the shoe on the rock: raise it to the rock height under it, tilt a touch forward like mid-stride
    dg = bpy.context.evaluated_depsgraph_get(); re = r.evaluated_get(dg); rmi = r.matrix_world.inverted()
    lg = bpy.data.objects['lugs']; lgw = lg.matrix_world; lift = -1e9
    for v in list(lg.data.vertices)[::25]:
        p = lgw @ v.co
        ok, loc, n, i = re.ray_cast(rmi @ Vector((p.x, p.y, 5)), Vector((0, 0, -1)))
        if ok: lift = max(lift, (r.matrix_world @ loc).z - p.z)
    for o in parts: o.location.z += lift - .004
    print('lift', round(lift, 3))
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('#6E7C88'); w.node_tree.nodes['Background'].inputs[1].default_value = .55; sc.world = w
    area('sky', (1, -2.5, 4), (1.3, 0, .4), 5, 260, '#DCE6F0')
    area('rim', (-2.8, 2, 1.6), (1.3, 0, .5), 2, 420, '#FFB27A')
    area('kick', (4.5, -1, .8), (1.3, 0, .4), 2.5, 70, '#FFFFFF')
    import random; random.seed(3)
    for k in range(9):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=random.uniform(.5, 1.3), location=(random.uniform(-3, 6), random.uniform(1.8, 6), random.uniform(-.3, .1)))
        bo = bpy.context.object; bo.scale = (1.3, 1, .55)
        dd = bo.modifiers.new('d', 'DISPLACE'); dd.texture = t; dd.strength = .35
        bpy.ops.object.shade_smooth(); bo.data.materials.append(m)
    mist = bpy.data.materials.new('mist'); mist.use_nodes = True; nt2 = mist.node_tree; nt2.nodes.remove(nt2.nodes['Principled BSDF'])
    vs = nt2.nodes.new('ShaderNodeVolumeScatter'); vs.inputs['Density'].default_value = .045; vs.inputs['Color'].default_value = lin('#B8C4CE')
    nt2.links.new(vs.outputs[0], nt2.nodes['Material Output'].inputs['Volume'])
    bpy.ops.mesh.primitive_cube_add(location=(1.3, 3, 1.5)); fog = bpy.context.object; fog.scale = (14, 7, 4); fog.data.materials.append(mist)
    bpy.ops.object.volume_add(align='WORLD', location=(1.3, 0, 1)) if False else None
else:
    bpy.ops.mesh.primitive_plane_add(size=40); fl = bpy.context.object
    cyc = '#D8D6D1' if CW != 'basalt' and not CLAY else ('#C9C6C0' if CLAY else '#2B2D30')
    fl.data.materials.append(plain('sweep', cyc, .55))
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin(cyc); w.node_tree.nodes['Background'].inputs[1].default_value = .15; sc.world = w
    area('key', (2.6, -3.2, 3.4), ctr, 3.2, 260, '#FFF5EA', sy=2)
    area('fill', (-2.5, -2.8, 1.2), ctr, 3.5, 60, '#E4ECF6')
    area('rim', (-1.4, 3.2, 2.6), ctr, 2.2, 220, '#FFFFFF')
    area('top', (1.3, 0, 4.5), ctr, 3, 50)
    if SHOT == 'bottom':
        for o in parts: o.rotation_euler.x += math.pi; o.location.z += 1.25
        bpy.context.view_layer.update()

cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co
V = {'hero': ((4.1, -4.4, 1.9), (1.32, 0, .42), 50, 8), 'lateral': ((1.35, -6.2, .62), (1.35, 0, .5), 50, 11), 'medial': ((1.35, 6.2, .62), (1.35, 0, .5), 50, 11),
     'toe': ((4.6, -1.6, .9), (2.2, 0, .45), 70, 5.6), 'heel': ((-2.2, -2.2, 1.3), (.3, 0, .6), 70, 5.6), 'bottom': ((1.35, -.01, 5.6), (1.35, 0, .2), 50, 11),
     'detail': ((3.5, -2.3, 1.05), (1.95, -.2, .5), 85, 5), 'rock': ((4.4, -3.6, 1.3), (1.25, 0, .75), 45, 5.6), 'explode': ((5.2, -6.0, 2.9), (1.35, 0, 1.05), 40, 11),
     'clay': ((4.1, -4.4, 1.9), (1.32, 0, .42), 50, 8)}[SHOT]
co.location = V[0]; tg = Vector(V[1]); cam.lens = V[2]
co.rotation_euler = (tg - co.location).to_track_quat('-Z', 'Y').to_euler()
cam.dof.use_dof = True; cam.dof.focus_distance = (tg - co.location).length; cam.dof.aperture_fstop = V[3]
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True); print('DONE', OUT)
