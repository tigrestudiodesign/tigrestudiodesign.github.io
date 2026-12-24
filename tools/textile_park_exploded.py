"""Textile Park: one Space Ball exploded on its vertical axis (canopy, frame, deck), Blender Cycles.
Same geometry rules as tools/textile_park_studio.py. Writes OUT and OUT.json (call-out points in image fractions).
Geometry: the frame lines and recipe of a ball from textile-park/index.html (#park-data),
holes generated with the same rules as the page's genHoles (port of the Grasshopper C# script).
Usage: python3.11 tools/textile_park_exploded.py park.json BALL_INDEX out.png SPP W H
park.json = {"frame":[...], "balls":[...]} extracted from #park-data.
"""
import bpy, bmesh, json, sys, math, mathutils
J, BI, OUT, SPP, W, H = sys.argv[1], int(sys.argv[2]), sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
D = json.load(open(J)); B = D['balls'][BI]
HEX = ['#58BFE6', '#2D7BEF', '#0138F8', '#81176C', '#A30F47', '#E92100', '#FF3D00', '#FF8A5C', '#9AD9F0', '#0B0B0C'][BI]
SQ2 = math.sqrt(2)
clamp = lambda x, a, b: max(a, min(b, x))
def smooth(t): t = clamp(t, 0, 1); return t * t * (3 - 2 * t)

# ---------- recipe + generator (same rules as the page) ----------
def parse(line):
    c = [s.strip() for s in line.split(',')]
    n = lambda i, d: float(c[i]) if i < len(c) and c[i] not in ('',) else d
    return dict(grid='hex' if c[1].lower() == 'hex' else 'sq', spacing=n(2, .5), sides=round(n(3, 0)), rMin=min(.48, n(4, .3)), rMax=min(.48, n(5, .3)),
                attr=c[6].lower(), rot=n(7, 0), aspect=max(1, n(8, 1)), twist=n(9, 0), alt=n(10, 0) > .5, au=.35, av=.6, falloff=.7)
def feats(line):
    t = (line.split(':')[1] if ':' in line else line).lower().replace(',', ' ').replace('+', ' ').split()
    a = 'all' in t; s = set()
    if a or 'deck' in t: s.add('deck')
    if a or 'canopy' in t: s.add('canopy')
    if a or 'walla' in t or 'walls' in t: s.add('wallA')
    if a or 'wallb' in t or 'walls' in t: s.add('wallB')
    return s
def inside(poly, p):
    c = False; j = len(poly) - 1
    for i in range(len(poly)):
        a, b = poly[i], poly[j]
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]: c = not c
        j = i
    return c
def dseg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; L = dx * dx + dy * dy
    t = clamp(((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L if L > 0 else 0, 0, 1)
    return math.hypot(a[0] + t * dx - p[0], a[1] + t * dy - p[1])
def dpoly(poly, p): return min(dseg(p, poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly)))
def dline(l, p): return abs((p[0] - l['p'][0]) * l['d'][1] - (p[1] - l['p'][1]) * l['d'][0])
def holes(R, poly, seams, fr, margin=.06, seamClear=.06):
    us = [p[0] for p in poly]; vs = [p[1] for p in poly]; umin, umax, vmin, vmax = min(us), max(us), min(vs), max(vs)
    Wd, Hd = umax - umin, vmax - vmin; s = max(.05, R['spacing']); dy = s * math.sqrt(3) / 2 if R['grid'] == 'hex' else s
    nG = math.ceil(max(Wd, Hd) / min(s, dy)) + 2; fa = math.atan2(fr['ax'][1], fr['ax'][0]); out = []
    for b in range(-nG, nG + 1):
        for a in range(-nG, nG + 1):
            gu = (a + .5) * s + (s / 2 if R['grid'] == 'hex' and abs(b) % 2 == 1 else 0); gv = (b + .5) * dy
            p = (fr['o'][0] + fr['ax'][0] * gu + fr['ay'][0] * gv, fr['o'][1] + fr['ax'][1] * gu + fr['ay'][1] * gv)
            if p[0] < umin or p[0] > umax or p[1] < vmin or p[1] > vmax: continue
            un, vn = (p[0] - umin) / Wd, (p[1] - vmin) / Hd; d = math.hypot(un - R['au'], vn - R['av'])
            f = 1
            if R['attr'] == 'point': f = 1 - smooth(d / R['falloff'])
            elif R['attr'] == 'inverse': f = smooth(d / R['falloff'])
            elif R['attr'] == 'line': f = un
            r = (R['rMin'] + (R['rMax'] - R['rMin']) * f) * s
            if r < .02 or not inside(poly, p): continue
            r0 = r; r = min(r, dpoly(poly, p) - margin)
            for l in seams: r = min(r, dline(l, p) - seamClear)
            if r < max(.03, .35 * r0): continue
            ang = fa + (R['rot'] + R['twist'] * f + (180 if R['alt'] and ((a + b) % 2 + 2) % 2 == 1 else 0)) * math.pi / 180
            sides = 0 if R['sides'] < 3 else R['sides']; n = 28 if sides < 3 else sides
            ca, sa = math.cos(ang), math.sin(ang); pts = []
            for k in range(n):
                t = 2 * math.pi * k / n; x = r * math.cos(t); y = r / R['aspect'] * math.sin(t)
                pts.append((p[0] + x * ca - y * sa, p[1] + x * sa + y * ca))
            out.append(pts)
    return out

LIFT = float(sys.argv[7]) if len(sys.argv) > 7 else 1.6      # frame raised off the floor
DDECK = float(sys.argv[8]) if len(sys.argv) > 8 else -2.4     # deck moved down, below the frame
DCAN = float(sys.argv[9]) if len(sys.argv) > 9 else 1.45      # canopy moved up, above the apex
FRAME = [((l[0], l[1], l[2]), (l[3], l[4], l[5])) for l in D['frame']]
NODES = []
for l in FRAME:
    for p in l:
        if not any(math.dist(p, q) < 1e-3 for q in NODES): NODES.append(p)
LEVELS = sorted({round(p[2], 3) for p in NODES}); ZD, ZC = LEVELS[1], LEVELS[2]
def sortp(pts):
    cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
    return sorted(pts, key=lambda p: math.atan2(p[1] - cy, p[0] - cx))
P = {
    'deck': (sortp([(p[0], p[1]) for p in NODES if abs(p[2] - ZD) < 1e-3]), lambda u, v: (u, v, ZD), dict(o=(0, 0), ax=(1 / SQ2, 1 / SQ2), ay=(1 / SQ2, -1 / SQ2))),
    'canopy': (sortp([(p[0], p[1]) for p in NODES if abs(p[2] - ZC) < 1e-3]), lambda u, v: (u, v, ZC), dict(o=(0, 0), ax=(1 / SQ2, 1 / SQ2), ay=(1 / SQ2, -1 / SQ2))),
    'wallA': (sortp([((p[0] + p[1]) / SQ2, p[2]) for p in NODES if abs(p[0] - p[1]) < 1e-3]), lambda u, v: (u / SQ2, u / SQ2, v), dict(o=(0, ZD), ax=(1, 0), ay=(0, 1))),
    'wallB': (sortp([((p[0] - p[1]) / SQ2, p[2]) for p in NODES if abs(p[0] + p[1]) < 1e-3]), lambda u, v: (u / SQ2, -u / SQ2, v), dict(o=(0, ZD), ax=(1, 0), ay=(0, 1))),
}
def seams(name, act):
    L = []
    if name in ('deck', 'canopy'):
        if 'wallA' in act: L.append(dict(p=(0, 0), d=(1 / SQ2, 1 / SQ2)))
        if 'wallB' in act: L.append(dict(p=(0, 0), d=(1 / SQ2, -1 / SQ2)))
    else:
        if ('wallB' if name == 'wallA' else 'wallA') in act: L.append(dict(p=(0, 0), d=(0, 1)))
        if 'deck' in act: L.append(dict(p=(0, ZD), d=(1, 0)))
        if 'canopy' in act: L.append(dict(p=(0, ZC), d=(1, 0)))
    return L

# ---------- scene ----------
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def lin(h): c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]; return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)
def mat(n, h, r, spec=.5, metal=0, bump=0, bscale=400):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(h); b.inputs['Roughness'].default_value = r; b.inputs['Specular IOR Level'].default_value = spec; b.inputs['Metallic'].default_value = metal
    if bump:
        t = m.node_tree.nodes.new('ShaderNodeTexWave'); t.wave_type = 'BANDS'; t.inputs['Scale'].default_value = bscale; t.inputs['Distortion'].default_value = 0
        t2 = m.node_tree.nodes.new('ShaderNodeTexWave'); t2.wave_type = 'BANDS'; t2.bands_direction = 'Y'; t2.inputs['Scale'].default_value = bscale
        mx = m.node_tree.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY'
        m.node_tree.links.new(t.outputs['Fac'], mx.inputs[0]); m.node_tree.links.new(t2.outputs['Fac'], mx.inputs[1])
        bp = m.node_tree.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .0008
        m.node_tree.links.new(mx.outputs[0], bp.inputs['Height']); m.node_tree.links.new(bp.outputs[0], b.inputs['Normal'])
    return m
prod = bpy.data.collections.new('product'); sc.collection.children.link(prod)
frc = bpy.data.collections.new('framec'); prod.children.link(frc)   # frame only, for its own linked key
MF = mat('frame', '#F1EFF0', .30, .55)            # satin powder coat, off-white (CMF row)
MT = mat('textile', HEX, .78, .25, 0, .25)       # matte PVC-coated polyester, fine weave
TR = .035                                         # tube radius as in the page's 3D model
for a, b in FRAME:
    A, Bv = mathutils.Vector(a) + mathutils.Vector((0, 0, LIFT)), mathutils.Vector(b) + mathutils.Vector((0, 0, LIFT)); d = Bv - A
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=TR, depth=d.length, location=(A + Bv) / 2)
    o = bpy.context.object; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    bpy.ops.object.shade_smooth(); o.data.materials.append(MF)
    bv = o.modifiers.new('b', 'BEVEL'); bv.width = .004; bv.segments = 2
    for c in o.users_collection: c.objects.unlink(o)
    frc.objects.link(o)
for p in NODES:   # welded nodes
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=TR * 1.32, location=(p[0], p[1], p[2] + LIFT))
    o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(MF)
    for c in o.users_collection: c.objects.unlink(o)
    frc.objects.link(o)
R = parse(B['recipe']); act = feats(B['feature']); nh = 0
for name in act:
    poly, to3, fr = P[name]; hs = holes(R, poly, seams(name, act), fr); nh += len(hs)
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = .0035
    for loop in [poly] + hs:
        sp = cu.splines.new('POLY'); sp.points.add(len(loop) - 1)
        for i, q in enumerate(loop): sp.points[i].co = (q[0], q[1], 0, 1)
        sp.use_cyclic_u = True
    o = bpy.data.objects.new(name, cu); prod.objects.link(o); bpy.context.view_layer.objects.active = o
    o.select_set(True); bpy.ops.object.convert(target='MESH'); o = bpy.context.object; o.select_set(False)
    for v in o.data.vertices:
        x, y, z = v.co; q = to3(x, y); n = mathutils.Vector(to3(1, 0)) - mathutils.Vector(to3(0, 0)); m2 = mathutils.Vector(to3(0, 1)) - mathutils.Vector(to3(0, 0))
        v.co = mathutils.Vector(q) + n.cross(m2).normalized() * z + mathutils.Vector((0, 0, LIFT + (DDECK if name == 'deck' else DCAN if name == 'canopy' else 0)))
    o.data.materials.append(MT)
    for f in o.data.polygons: f.use_smooth = False
print('holes', nh, 'panels', sorted(act))
base = [p for p in NODES if abs(p[2]) < 1e-3]
# assembly guides: thin dashed lines on the explode axis (base nodes down to the plates, deck corners, canopy corners)
MG = mat('guide', '#FF5A1F', .6, .2)
def dash(a, b, on=.09, off=.07):
    A, Bv = mathutils.Vector(a), mathutils.Vector(b); d = Bv - A; L = d.length; t = 0
    while t < L:
        e = min(L, t + on); c = A + d * ((t + e) / 2 / L)
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=.006, depth=e - t, location=c)
        o = bpy.context.object; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y'); o.data.materials.append(MG)
        o.visible_shadow = False
        t += on + off
ZDk = ZD + LIFT + DDECK
for p in [q for q in NODES if abs(q[2] - ZD) < 1e-3 and abs(abs(q[0]) - abs(q[1])) < 1e-3]: dash((p[0], p[1], ZDk + .03), (p[0], p[1], ZD + LIFT - TR * 1.4))
ZCn = ZC + LIFT + DCAN
for p in [q for q in NODES if abs(q[2] - ZC) < 1e-3]: dash((p[0], p[1], ZC + LIFT + TR * 1.4), (p[0], p[1], ZCn - .03))
CALL = {'canopy': (1.0, 1.0, ZCn), 'frame': (2.0, 0, ZD + LIFT), 'deck': (0, -2.0, ZDk)}

# sweep: floor + cove, grey that falls off to dark behind the ball so rims draw a line
bm = bmesh.new(); Rc = 6.0; Wd = 40
prof = [(y, 0) for y in [-30, -6, -2, 2]] + [(2 + Rc * math.sin(t), Rc - Rc * math.cos(t)) for t in [i * math.pi / 2 / 16 for i in range(1, 17)]] + [(2 + Rc, Rc + 12)]
vs = [[bm.verts.new((x, y, z)) for (y, z) in prof] for x in (-Wd / 2, Wd / 2)]
for i in range(len(prof) - 1): bm.faces.new((vs[0][i], vs[1][i], vs[1][i + 1], vs[0][i + 1]))
me = bpy.data.meshes.new('sweep'); bm.to_mesh(me); sw = bpy.data.objects.new('sweep', me); sc.collection.objects.link(sw)
for f in me.polygons: f.use_smooth = True
ms = bpy.data.materials.new('sweep'); ms.use_nodes = True; nt = ms.node_tree; bs = nt.nodes['Principled BSDF']
bs.inputs['Roughness'].default_value = .92; bs.inputs['Specular IOR Level'].default_value = .1
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -3; mr.inputs['From Max'].default_value = 6; nt.links.new(sep.outputs['Y'], mr.inputs['Value'])
cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = lin('#B8B2A7'); cr.color_ramp.elements[1].color = lin('#3A3835'); cr.color_ramp.interpolation = 'EASE'
nt.links.new(mr.outputs['Result'], cr.inputs['Fac'])
ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .25; ao.only_local = False
am = nt.nodes.new('ShaderNodeMapRange'); am.inputs['From Min'].default_value = 0; am.inputs['To Min'].default_value = .25; nt.links.new(ao.outputs['AO'], am.inputs['Value'])
mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
nt.links.new(cr.outputs['Color'], mul.inputs[6]); nt.links.new(am.outputs['Result'], mul.inputs[7]); nt.links.new(mul.outputs[2], bs.inputs['Base Color'])
me.materials.append(ms)

w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('#8A857D'); w.node_tree.nodes['Background'].inputs[1].default_value = .08
def area(n, loc, size, sy, pw, look=(0, 0, 2.9), col=(1, 1, 1), link=False, recv=None):
    L = bpy.data.lights.new(n, 'AREA'); L.shape = 'RECTANGLE'; L.size = size; L.size_y = sy; L.energy = pw; L.color = col
    o = bpy.data.objects.new(n, L); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (mathutils.Vector(look) - mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if link: o.light_linking.receiver_collection = recv or prod
    return o
area('key', (-9.5, -4.5, 6.5), 4.5, 3.0, 2600, col=(1, .97, .93))       # large soft key, camera left, high
area('fill', (8, -7, 3.0), 6, 4, 300, col=(.93, .96, 1))                 # weak fill (<1/10 key)
area('rimR', (5.5, 7.5, 5.6), .8, 5.0, 2600, look=(0, 0, 3.2), link=True)  # rims behind, product only
area('rimL', (-6.5, 6.0, 6.4), .8, 5.0, 1700, look=(0, 0, 3.2), link=True)
area('fkey', (-9.5, -4.5, 6.5), 4.5, 3.0, float(sys.argv[12]) if len(sys.argv) > 12 else 2600, col=(1, .98, .95), link=True, recv=frc)  # extra key on the white frame only (exposure is set for the orange)
area('top', (0, 0, 9), 2.5, 2.5, 250, look=(0, 0, 0))                  # overhead: contact shadow under the ball

c = bpy.data.cameras.new('c'); c.lens = 62; co = bpy.data.objects.new('c', c); sc.collection.objects.link(co); sc.camera = co
CAM = [float(x) for x in (sys.argv[10] if len(sys.argv) > 10 else '7.6,-13.6,4.6,0,0,2.9,44').split(',')]
c.lens = CAM[6]; co.location = CAM[:3]; co.rotation_euler = (mathutils.Vector(CAM[3:6]) - co.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
sc.render.resolution_x = W; sc.render.resolution_y = H; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'Medium High Contrast'
sc.cycles.max_bounces = 4; sc.cycles.adaptive_threshold = .02; sc.view_settings.exposure = float(sys.argv[11]) if len(sys.argv) > 11 else -1.0; sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
from bpy_extras.object_utils import world_to_camera_view
bpy.context.view_layer.update()
pts = {k: [round(world_to_camera_view(sc, co, mathutils.Vector(v)).x, 4), round(1 - world_to_camera_view(sc, co, mathutils.Vector(v)).y, 4)] for k, v in CALL.items()}
json.dump(pts, open(OUT + '.json', 'w')); print('callouts', pts)
bpy.ops.render.render(write_still=True); print('done', OUT)
