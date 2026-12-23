"""WIRED · product-photo views from the 3D Builds CAD kit (Dec 23 2026). Tigre Studio.
Reads parts.json (body, stl in world mm, material, colour) split from the CAD assembly export.
Studio set: seamless gradient cove, large soft key from the side, weak fill, thin rim, contact shadows.
usage: python3.11 tools/wired_cad_views.py <export_dir> <hero|jack|section|tray> <out.png> [W H spp] [clay]
"""
import sys, os, json, math, re
import bpy, bmesh
from mathutils import Vector, Matrix
SRC, SHOT, OUT = sys.argv[1:4]
W, H, SPP = [int(v) for v in (sys.argv[4:7] or (1600, 900, 64))]; CLAY = 'clay' in sys.argv[7:]; MM = .001
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]+[1]
mats = {}
def mat(kind, col):
    if CLAY and kind not in ('cove',): kind, col = 'clay', '#D8D4CC'
    key = (kind, col)
    if key in mats: return mats[key]
    m = bpy.data.materials.new(kind+col); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; mats[key] = m
    N = lambda t: nt.nodes.new(t); L = nt.links.new
    b.inputs['Base Color'].default_value = lin(col); r, met, spec, coat = .5, 0, .4, 0
    def bump(scale, st, dist, det=6, vec=None):
        n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = det
        if vec: L(vec, n.inputs['Vector'])
        bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = st; bp.inputs['Distance'].default_value = dist
        L(n.outputs['Fac'], bp.inputs['Height']); L(bp.outputs['Normal'], b.inputs['Normal']); return n
    if kind == 'Hard maple':
        # hard-wax oil: satin, a soft coat; grain runs along the tile (x)
        r = .5; coat = .06; g = N('ShaderNodeNewGeometry'); oi = N('ShaderNodeObjectInfo'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (18, 260, 260)
        ad = N('ShaderNodeVectorMath'); L(g.outputs['Position'], ad.inputs[0]); cb = N('ShaderNodeCombineXYZ'); ml = N('ShaderNodeMath'); ml.operation = 'MULTIPLY'; ml.inputs[1].default_value = 7
        L(oi.outputs['Random'], ml.inputs[0]); L(ml.outputs[0], cb.inputs[1]); L(cb.outputs[0], ad.inputs[1]); L(ad.outputs[0], mp.inputs['Vector'])
        n = bump(1.0, .05, .0002, 8, mp.outputs['Vector']); rp = N('ShaderNodeValToRGB')
        d, l = ('#EE3600', '#FF4A12') if col.upper() == '#FF3D00' else ('#D2AC7A', '#EAD3AE')
        rp.color_ramp.elements[0].color = lin(d); rp.color_ramp.elements[1].color = lin(l); rp.color_ramp.elements[0].position = .36; rp.color_ramp.elements[1].position = .62
        L(n.outputs['Fac'], rp.inputs['Fac']); L(rp.outputs['Color'], b.inputs['Base Color'])
    elif kind == 'Charred maple': r = .7
    elif kind == 'Wool felt': r, spec = .95, .1; b.inputs['Sheen Weight'].default_value = .35; bump(900, .5, .0006, 10)
    elif kind in ('430 stainless', '6061-T6'): r, met = (.22 if kind[0] == '4' else .3), 1
    elif kind == 'NdFeB N42': r, met = .18, 1
    elif kind == 'Silicone': r, spec = .45, .35
    elif kind == 'PA12': r, spec = .55, .35; bump(3000, .15, .0001)   # SLS: fine matte grain
    elif kind == 'Moulded pulp': r, spec = .95, .1; bump(420, .5, .0005, 8)
    elif kind.startswith('Greyboard'): r, spec = (.95, 0) if SHOT == 'hero' else (.6, .3); bump(2400, .08, .0002)   # hero: the lid top faces the sweep, keep it black
    elif kind == 'UV varnish': r, coat, spec = (.9, 0, 0) if SHOT == 'hero' else (.2, .6, .4)
    elif kind == 'clay': r, spec = .6, .3
    elif kind == 'cove': r, spec = .9, .2
    else: r = .5
    b.inputs['Roughness'].default_value = r; b.inputs['Metallic'].default_value = met; b.inputs['Specular IOR Level'].default_value = spec
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .2
    return m
P = json.load(open(os.path.join(SRC, 'parts.json')))
def grp(b): return b['body'].split('.')[0]
STORED = lambda g: g.startswith('stored_')
BOX = {'base', 'tray', 'coil_num', 'coil_pt', 'coil_crv', 'coil_brep', 'deck', 'deck_face', 'lid', 'lid_print', 'spine_print'}
if SHOT == 'hero':   keep = lambda b: not STORED(grp(b)) and grp(b) not in {'base', 'tray', 'coil_num', 'coil_pt', 'coil_crv', 'coil_brep', 'deck', 'deck_face', 'rulebook', 'rulebook_print'} and not grp(b).startswith('spare_dials')
elif SHOT == 'jack': keep = lambda b: grp(b) == 'stored_12'
elif SHOT == 'section': keep = lambda b: b['max'][0] > -170 and b['min'][0] < -20 and b['min'][1] < 150 and b['max'][1] > 20 and b['max'][2] < 40
elif SHOT == 'tray': keep = lambda b: STORED(grp(b)) or grp(b) in BOX or grp(b).startswith('spare_dials')
objs = []
for e in P:
    if not keep(e): continue
    bpy.ops.wm.stl_import(filepath=os.path.join(SRC, e['stl'])); o = bpy.context.object; me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(me); bm.free()
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(30)); me.materials.clear(); me.materials.append(mat(e['material'], e['color']))
    o.name = e['body']; o.scale = (MM, MM, MM); objs.append(o)
if SHOT == 'jack':   # lift the stored CIRCLE tile out of the tray onto the set (pure translation)
    for o in objs: o.location = (60.5*MM, -486*MM, -18*MM)
if SHOT == 'section':
    # cut on the plane through the circle tile's two left sockets (x = -106 mm): everything in front (x < -106) is removed
    X = -106*MM; bpy.ops.mesh.primitive_cube_add(size=1, location=(X-.5, 0, 0)); cut = bpy.context.object; cut.scale = (1, 2, 2); cut.hide_render = True; cut.hide_viewport = True
    secm = mat('PA12', '#F2EEE6')
    for o in list(objs):
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]; lo = min(v.x for v in bb); hi = max(v.x for v in bb)
        if hi <= X: bpy.data.objects.remove(o); objs.remove(o); continue
        if lo < X:
            md = o.modifiers.new('cut', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cut; md.solver = 'EXACT'
            bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='cut')
bpy.context.view_layer.update()
# ── studio cove: floor + 1 m radius sweep + wall, warm paper grey, darker toward the wall
def cove(cx, cy, y0, wide, col_lo, col_hi, z0=-.0002, R=.9):
    bm = bmesh.new(); prof = [(y0 - 4, 0)] + [(y0 + R*math.sin(t), R - R*math.cos(t)) for t in [i/24*math.pi/2 for i in range(25)]] + [(y0 + R, 3)]
    rows = [[bm.verts.new((cx + s*wide/2, y, z + z0)) for s in (-1, 1)] for y, z in prof]
    for a, b in zip(rows, rows[1:]): bm.faces.new((a[0], a[1], b[1], b[0]))
    me = bpy.data.meshes.new('cove'); bm.to_mesh(me); o = bpy.data.objects.new('cove', me); bpy.context.collection.objects.link(o)
    for p in me.polygons: p.use_smooth = True
    m = mat('cove', col_lo); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    g = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(g.outputs['Object'], sp.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0; mr.inputs['From Max'].default_value = 1.2
    nt.links.new(sp.outputs['Z'], mr.inputs['Value']); rp = nt.nodes.new('ShaderNodeValToRGB')
    rp.color_ramp.elements[0].color = lin(col_lo); rp.color_ramp.elements[1].color = lin(col_hi)
    nt.links.new(mr.outputs['Result'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], b.inputs['Base Color'])
    me.materials.append(m); return o
w = bpy.data.worlds.new('w'); w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = lin('#E6E1D8'); bg.inputs[1].default_value = .12; sc.world = w
def soft(loc, look, sx, sy, p, col='#FFFFFF'):
    l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = lin(col)[:3]
    o = bpy.data.objects.new('l', l); bpy.context.collection.objects.link(o); o.location = loc; o.visible_camera = False
    o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co; cam.clip_start = .005
def aim(loc, look, lens, f=None, foc=None):
    co.location = loc; d = Vector(look)-Vector(loc); co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens
    if f: cam.dof.use_dof = True; cam.dof.focus_distance = ((Vector(foc) if foc else Vector(look))-Vector(loc)).length; cam.dof.aperture_fstop = f
K = float(os.environ.get('KEY', 1))
if SHOT == 'hero':
    cove(0, 0, .62, 3.2, '#CFC8BC', '#E4DED3')
    soft((-1.1, .25, .38), (-.05, .02, .02), 1.0, .6, 48*K, '#FFF3E2')       # key: big softbox, camera left, low side light
    soft((.95, -.85, .55), (0, 0, 0), 1.1, 1.1, 12*K, '#EEF3FF')            # fill: right front, weak
    soft((.55, .75, .35), (-.05, 0, .02), 1.2, .08, 26*K, '#FFFFFF')        # rim: thin strip behind right
    aim(eval(os.environ.get('CAM', '(-.50, -.46, .26)')), eval(os.environ.get('LOOK', '(-.04, .01, .0)')), float(os.environ.get('LENS', 50)), 6.3, eval(os.environ.get('FOC', '(-.12, .0, .02)')))
elif SHOT == 'jack':
    cove(0, 0, .25, 1.6, '#C9C2B6', '#E2DCD1')
    soft((-.60, .12, .22), (0, 0, .01), .5, .35, 10*K, '#FFF3E2')
    soft((.45, -.5, .3), (0, 0, 0), .6, .6, 1.4*K, '#EEF3FF')
    soft((.25, .45, .12), (0, 0, .01), .6, .04, 5*K, '#FFFFFF')
    aim((.14, -.24, .19), (-.003, -.002, .008), 96, 16, (-.012, -.014, .016))
elif SHOT == 'section':
    cove(-.08, 0, .42, 2.4, '#D9D3C8', '#ECE7DE')
    soft((-.55, -.35, .40), (-.106, .07, .015), .7, .5, 16*K, '#FFF3E2')
    soft((-.45, .55, .25), (-.106, .07, 0), .9, .9, 3*K, '#EEF3FF')
    soft((.3, .6, .3), (-.106, .07, .015), 1.0, .06, 8*K, '#FFFFFF')
    aim((-.33, -.03, .12), (-.100, .074, .012), 92, 16, (-.106, .07, .014))
elif SHOT == 'tray':
    cove(-.155, .385, .62, 2.4, '#D9D3C8', '#ECE7DE')
    soft((-1.0, .40, .60), (-.155, .385, .03), 1.0, .7, 34*K, '#FFF3E2')
    soft((.55, -.35, .7), (-.155, .385, 0), 1.0, 1.0, 5*K, '#EEF3FF')
    soft((.45, 1.0, .35), (-.08, .385, .05), 1.4, .08, 12*K, '#FFFFFF')
    aim(eval(os.environ.get('CAM', '(.12, -.20, .62)')), eval(os.environ.get('LOOK', '(-.06, .385, .02)')), float(os.environ.get('LENS', 44)), 14, (-.155, .385, .045))
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(os.environ.get('EXPO', -.5))
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('DONE', OUT)
