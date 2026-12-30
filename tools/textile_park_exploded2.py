"""TEXTILE PARK: ball 08 exploded on one vertical axis, v2 (Dec 29 2026). Same frame lines, node positions, hole recipe and colour as the page's
data (#park-data) and the same proposed hardware as tools/textile_park_built.py (cast hubs with weld rings, foot posts, 50 mm hem with eyelets):
canopy lifted highest, deck below it, the welded frame on its foot flanges, and the four anchor plates with bolts on the floor.
Rope lacing is not drawn (it only exists once a panel is on the frame). Studio sweep and lights as tools/textile_park_exploded.py.
usage: python3.11 tools/textile_park_exploded2.py park.json BALL_INDEX OUT.png [W H SPP]   env EXP FE DD DC CAM"""
import os, sys, math, json, random
HERE = os.path.dirname(os.path.abspath(__file__)); A = sys.argv[:]; src = open(os.path.join(HERE, 'textile_park_exploded.py')).read()
OUT = A[3]; W, H, SPP = (int(x) for x in (A[4:7] or (1000, 625, 24))); VIEW = os.environ.get('VIEW', 'hero')
sys.argv = ['x', A[1], A[2], OUT, '1', '1', '1']; exec(compile(src[:src.index('# ---------- scene ----------')], 'geo', 'exec'))
OUT = A[3]; W, H, SPP = (int(x) for x in (A[4:7] or (1000, 625, 24))); V3 = mathutils.Vector; random.seed(4); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; LIFT = .13; TR = .04; HUB = .078
def lin(h): c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]; return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)
def mat(n, h, r, metal=0, coat=0, h2=None, scale=20, bump=0, dist=.01, trans=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = lin(h); b.inputs['Roughness'].default_value = r; b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat
    if h2 or bump:
        tc = t.nodes.new('ShaderNodeTexCoord'); x = t.nodes.new('ShaderNodeTexNoise'); x.inputs['Scale'].default_value = scale; x.inputs['Detail'].default_value = 8; x.inputs['Roughness'].default_value = .65; t.links.new(tc.outputs['Object'], x.inputs['Vector'])
        if h2:
            q = t.nodes.new('ShaderNodeValToRGB'); q.color_ramp.elements[0].position = .36; q.color_ramp.elements[1].position = .64; q.color_ramp.elements[0].color = lin(h); q.color_ramp.elements[1].color = lin(h2); t.links.new(x.outputs['Fac'], q.inputs[0]); t.links.new(q.outputs[0], b.inputs['Base Color'])
        if bump: g = t.nodes.new('ShaderNodeBump'); g.inputs['Strength'].default_value = bump; g.inputs['Distance'].default_value = dist; t.links.new(x.outputs['Fac'], g.inputs['Height']); t.links.new(g.outputs[0], b.inputs['Normal'])
    if trans:
        out = t.nodes['Material Output']; tl = t.nodes.new('ShaderNodeBsdfTranslucent'); tl.inputs[0].default_value = lin(h); mx = t.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = trans; t.links.new(b.outputs[0], mx.inputs[1]); t.links.new(tl.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], out.inputs[0])
    return m
FR = mat('frame', '#F1EFF0', .34, coat=.25, bump=.04, scale=300, dist=.001); TX = mat('textile', HEX, .7, bump=.25, scale=900, dist=.001, trans=.35); HEM = mat('hem', HEX, .62, bump=.3, scale=500, dist=.001); ROPE = mat('rope', '#F4F0E6', .8, bump=.5, scale=260, dist=.002); ZN = mat('zinc', '#B9BDC1', .5, metal=1)
def add(o, m, smooth=True):
    o.data.materials.append(m)
    if smooth: bpy.ops.object.shade_smooth()
    return o
def tube(a, b, r, m, seg=40):
    a, b = V3(a), V3(b); d = b - a; bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=r, depth=d.length, location=(a + b) / 2); o = bpy.context.object; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y'); return add(o, m)
def path(pts, r, m, cyc=False):
    c = bpy.data.curves.new('p', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 4; s = c.splines.new('POLY'); s.points.add(len(pts) - 1)
    for i, p in enumerate(pts): s.points[i].co = (*p, 1)
    s.use_cyclic_u = cyc; o = bpy.data.objects.new('p', c); sc.collection.objects.link(o); c.materials.append(m); return o
FE = float(os.environ.get('FE', .55)); DD = float(os.environ.get('DD', 3.15)); DC = float(os.environ.get('DC', 2.75))
up = V3((0, 0, LIFT + FE)); sys.path.insert(0, HERE); import textile_park_node as TN; WELD = TN.weld_mat(lin, '#F1EFF0')
SOCK = {}                                                           # node -> sockets (dir, length, radius); hardware proposed, see textile_park_node.py
for a, b in FRAME:
    a3, b3 = V3(a) + up, V3(b) + up; d = (b3 - a3).normalized(); tube(a3, b3, TR, FR)
    for p, u in ((tuple(a), d), (tuple(b), -d)): SOCK.setdefault(p, []).append((tuple(u), TN.LS, TN.RS)); TN.bead(V3(p) + up, u, TN.LS, TR, WELD)
FEET = []
for p in NODES:
    ss = SOCK.get(tuple(p), [])
    if abs(p[2]) < 1e-3: ss = ss + [((0, 0, -1), LIFT - .027 if 'FE' not in globals() else .092, .052)]
    TN.node(V3(p) + up, ss, FR)
    if abs(p[2]) < 1e-3:                                             # foot: post + flange on the frame, plate + 4 bolts on the floor, washer + nut on each stud axis
        x, y = p[0], p[1]; tube((x, y, FE + .035), (x, y, LIFT + FE), .045, FR); bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=.15, depth=.016, location=(x, y, FE + .03)); o = bpy.context.object; bv = o.modifiers.new('b', 'BEVEL'); bv.width = .004; bv.segments = 3; bv.limit_method = 'ANGLE'; add(o, FR)
        bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=.17, depth=.018, location=(x, y, .009)); o = bpy.context.object; bv = o.modifiers.new('b', 'BEVEL'); bv.width = .004; bv.segments = 3; bv.limit_method = 'ANGLE'; add(o, ZN)
        for k in range(4):
            t = math.pi / 4 + k * math.pi / 2; bx, by = x + .125 * math.cos(t), y + .125 * math.sin(t); tube((bx, by, .015), (bx, by, .11), .009, ZN, 20); TN.nut(bx, by, .135, ZN)      # washer + nut exploded up the stud axis, between the plate and the flange
        FEET.append((x, y))
R = parse(B['recipe']); act = feats(B['feature']); INS = .105
def panel(name, slack, dz):
    up2 = up + V3((0, 0, dz))
    poly, to3, fr = P[name]; n = len(poly); cx = sum(p[0] for p in poly) / n; cy = sum(p[1] for p in poly) / n; ap = min(dpoly(poly, (cx, cy)), 9)
    k = (ap - INS) / ap; pin = [(cx + (p[0] - cx) * k, cy + (p[1] - cy) * k) for p in poly]; hs = [h for h in holes(R, poly, seams(name, act), fr) if all(inside(pin, q) and dpoly(pin, q) > .075 for q in h)]
    zf = lambda x, y: -slack * max(0, 1 - (math.hypot(x - cx, y - cy) / (ap * k)) ** 2) ** 1.0
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'
    def loop(L, dn):
        q = []
        for i in range(len(L)):
            a, b = L[i], L[(i + 1) % len(L)]; m = max(1, int(math.dist(a, b) / dn)); q += [(a[0] + (b[0] - a[0]) * j / m, a[1] + (b[1] - a[1]) * j / m) for j in range(m)]
        return q
    # panel edge between corners is cut slightly concave, as laced cloth is
    E = []
    for i in range(n):
        a, b = V3((*pin[i], 0)), V3((*pin[(i + 1) % n], 0)); mid = V3((cx, cy, 0)); L = (b - a).length
        for j in range(24): t = j / 24; p = a.lerp(b, t); E.append((p + (mid - p).normalized() * .05 * L * 4 * t * (1 - t) * .5)[:2])
    hs = [h for h in hs if all(inside(E, q) and dpoly(E, q) > .07 for q in h)]
    for L in [E] + hs:
        s = cu.splines.new('POLY'); s.points.add(len(L) - 1)
        for i, q in enumerate(L): s.points[i].co = (q[0], q[1], 0, 1)
        s.use_cyclic_u = True
    o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.convert(target='MESH'); o = bpy.context.object; o.select_set(False)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm, faces=bm.faces)
    for _ in range(4): bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > .11], cuts=1); bmesh.ops.triangulate(bm, faces=bm.faces)
    for v in bm.verts: x, y = v.co.x, v.co.y; q = to3(x, y); v.co = V3(q) + up2 + V3((0, 0, zf(x, y)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); o.data.materials.append(TX); so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .003; so.offset = 0
    for f in o.data.polygons: f.use_smooth = False                  # a panel off the frame lies flat: no slack, flat shading
    z3 = lambda q: V3(to3(*q)) + up2 + V3((0, 0, zf(*q)))
    path([z3(q) for q in E], .013, HEM, True)
    # eyelets every ~160 mm and one rope laced round the tube
    for i in range(n):
        a, b = V3((*poly[i], 0)), V3((*poly[(i + 1) % n], 0)); L = (b - a).length; cnt = int((L - .60) / .15); pts = []; nrm = (V3((cx, cy, 0)) - (a + b) / 2); d2 = (b - a).normalized(); nrm = (nrm - d2 * nrm.dot(d2)).normalized(); seg = E[i * 24:(i + 1) * 24] + [E[((i + 1) * 24) % len(E)]]
        for j in range(cnt + 1):
            t = (.30 + j * (L - .60) / cnt) / L; w = seg[min(23, int(t * 24))]; w2 = seg[min(24, int(t * 24) + 1)]; f = t * 24 - int(t * 24); e = V3((w[0] + (w2[0] - w[0]) * f, w[1] + (w2[1] - w[1]) * f, 0)) + nrm * .032
            c = a.lerp(b, t); T = V3(to3(*c[:2])) + up2; e3 = z3(e[:2]); inn = (V3(to3(*(c + nrm)[:2])) - V3(to3(*c[:2]))).normalized(); axs = (V3(to3(*b[:2])) - V3(to3(*a[:2]))).normalized(); upv = inn.cross(axs).normalized(); upv = upv if upv.z >= 0 else -upv
            bpy.ops.mesh.primitive_torus_add(major_radius=.012, minor_radius=.0035, major_segments=28, minor_segments=8, location=e3 + upv * .002); g = bpy.context.object; g.rotation_mode = 'QUATERNION'; g.rotation_quaternion = upv.to_track_quat('Z', 'Y'); add(g, ZN)
            stp = axs * (L - .60) / cnt; rr = TR + .0065
            pts.append(e3 - upv * .012); pts.append(e3 + upv * .012)
            for h in range(13): an = math.radians(35 + h * 24); pts.append(T + stp * (.12 + .60 * h / 12) + (inn * math.cos(an) + upv * math.sin(an)) * rr)
    return len(hs)

prod = bpy.data.collections.new('product'); sc.collection.children.link(prod)
for o in list(sc.collection.objects): sc.collection.objects.unlink(o); prod.objects.link(o)
print('holes', [panel(n, 0, DD if n == 'deck' else DC) for n in sorted(act)])
for o in list(sc.collection.objects): sc.collection.objects.unlink(o); prod.objects.link(o)
MG = mat('guide', '#FF5A1F', .6)
def dash(a, b, on=.09, off=.07):
    A_, B_ = V3(a), V3(b); d = B_ - A_; L = d.length; t = 0
    while t < L:
        e = min(L, t + on); c = A_ + d * ((t + e) / 2 / L)
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=.006, depth=e - t, location=c); o = bpy.context.object; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y'); o.data.materials.append(MG); o.visible_shadow = False
        t += on + off
Z0 = LIFT + FE
for p in [q for q in NODES if abs(q[2] - ZD) < 1e-3 and abs(abs(q[0]) - abs(q[1])) < 1e-3]: dash((p[0], p[1], ZD + Z0 + HUB + .02), (p[0], p[1], ZD + Z0 + DD - .03))
for p in [q for q in NODES if abs(q[2] - ZC) < 1e-3]: dash((p[0], p[1], ZC + Z0 + HUB + .02), (p[0], p[1], ZC + Z0 + DC - .03))
for x, y in FEET: dash((x, y, .13), (x, y, FE + .015), .05, .04)
CALL = {'canopy': (1.0, 1.0, ZC + Z0 + DC), 'deck': (0, -2.0, ZD + Z0 + DD), 'hub': (2.0, 0, ZD + Z0), 'anchor': (FEET[0][0], FEET[0][1], .02)}
print('feet', FEET)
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
area('top', (0, 0, 9), 2.5, 2.5, 250, look=(0, 0, 0))                  # overhead: contact shadow under the ball

c = bpy.data.cameras.new('c'); c.lens = 62; co = bpy.data.objects.new('c', c); sc.collection.objects.link(co); sc.camera = co
CAM = [float(x) for x in os.environ.get('CAM', '8.6,-15.4,5.6,0,0,3.0,44').split(',')]
c.lens = CAM[6]; co.location = CAM[:3]; co.rotation_euler = (mathutils.Vector(CAM[3:6]) - co.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
sc.render.resolution_x = W; sc.render.resolution_y = H; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'Medium High Contrast'
sc.cycles.max_bounces = 4; sc.cycles.adaptive_threshold = .02; sc.view_settings.exposure = float(os.environ.get('EXP', -1.0)); sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
if os.environ.get('EXR'): sc.view_settings.look = 'None'; sc.view_settings.exposure = 0; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'   # tone with tools/tg3_hero_tone.py (EXPO = EXP)
from bpy_extras.object_utils import world_to_camera_view
bpy.context.view_layer.update()
pts = {k: [round(world_to_camera_view(sc, co, mathutils.Vector(v)).x, 4), round(1 - world_to_camera_view(sc, co, mathutils.Vector(v)).y, 4)] for k, v in CALL.items()}
json.dump(pts, open(OUT + '.json', 'w')); print('callouts', pts)
bpy.ops.render.render(write_still=True); print('done', OUT)
