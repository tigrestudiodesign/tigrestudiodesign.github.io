"""TEXTILE PARK: one Space Ball as it would stand, late afternoon. Frame lines, node positions, hole recipe and colour come from the page's own
data (#park-data); 80 mm tube as in the Karamba model. New here, and proposed (not in the Grasshopper file): cast hubs with weld rings, base plates
with four bolts, a doubled hem with eyelets, rope lacing, rubber ring, bench and ball for scale. The deck hangs 60 mm slack, empty.
usage: python3.11 tools/textile_park_built.py park.json BALL_INDEX OUT.png [W H SPP]   env VIEW hero|hem|foot|probe (PROBE=camx,y,z,targetx,y,z,lens)"""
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
FR = mat('frame', '#F1EFF0', .34, coat=.25, bump=.04, scale=300, dist=.001); TX = mat('textile', HEX, .7, bump=.25, scale=900, dist=.001, trans=.35); HEM = mat('hem', HEX, .62, bump=.3, scale=500, dist=.001); ROPE = mat('rope', '#F4F0E6', .8, bump=.5, scale=260, dist=.002); ZN = mat('zinc', '#B9BDC1', .32, metal=1)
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
up = V3((0, 0, LIFT)); sys.path.insert(0, HERE); import textile_park_node as TN; WELD = TN.weld_mat(lin, '#EEECEB')
SOCK = {}                                                           # node -> sockets (dir, length, radius); hardware proposed, see textile_park_node.py
for a, b in FRAME:
    a3, b3 = V3(a) + up, V3(b) + up; d = (b3 - a3).normalized(); tube(a3, b3, TR, FR)
    for p, u in ((tuple(a), d), (tuple(b), -d)): SOCK.setdefault(p, []).append((tuple(u), TN.LS, TN.RS)); TN.bead(V3(p) + up, u, TN.LS, TR, WELD)
for p in NODES:
    ss = SOCK.get(tuple(p), [])
    foot = abs(p[2]) < 1e-3
    if foot and os.environ.get('FOOT', 'boss') != 'boss': ss = ss + [((0, 0, -1), LIFT - .027 if 'FE' not in globals() else .092, .052)]
    TN.node(V3(p) + up, ss, FR, boss=(-(LIFT - .027), .080, .098) if foot and os.environ.get('FOOT', 'boss') == 'boss' else None)
    if foot:                                                         # foot: cast boss (Dec 31; FOOT=post gives the Dec 30 post), plate, four bolts with washer and nut
        x, y = p[0], p[1]
        if os.environ.get('FOOT', 'boss') != 'boss': tube((x, y, .02), (x, y, LIFT), .045, FR)
        bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=.17, depth=.018, location=(x, y, .018)); o = bpy.context.object; bv = o.modifiers.new('b', 'BEVEL'); bv.width = .004; bv.segments = 3; bv.limit_method = 'ANGLE'; add(o, FR)
        for k in range(4):
            t = math.pi / 4 + k * math.pi / 2; bx, by = x + .125 * math.cos(t), y + .125 * math.sin(t); TN.bolt(bx, by, .027, ZN)
R = parse(B['recipe']); act = feats(B['feature']); INS = .105
def panel(name, slack):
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
    for v in bm.verts: x, y = v.co.x, v.co.y; q = to3(x, y); v.co = V3(q) + up + V3((0, 0, zf(x, y)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); o.data.materials.append(TX); so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .003; so.offset = 0
    for f in o.data.polygons: f.use_smooth = True
    z3 = lambda q: V3(to3(*q)) + up + V3((0, 0, zf(*q)))
    path([z3(q) for q in E], .013, HEM, True)
    # eyelets every ~160 mm and one rope laced round the tube, starting 300 mm from each node so the rope stays clear of the socket and bead
    for i in range(n):
        a, b = V3((*poly[i], 0)), V3((*poly[(i + 1) % n], 0)); L = (b - a).length; cnt = int((L - .60) / .15); pts = []; nrm = (V3((cx, cy, 0)) - (a + b) / 2); d2 = (b - a).normalized(); nrm = (nrm - d2 * nrm.dot(d2)).normalized(); seg = E[i * 24:(i + 1) * 24] + [E[((i + 1) * 24) % len(E)]]
        for j in range(cnt + 1):
            t = (.30 + j * (L - .60) / cnt) / L; w = seg[min(23, int(t * 24))]; w2 = seg[min(24, int(t * 24) + 1)]; f = t * 24 - int(t * 24); e = V3((w[0] + (w2[0] - w[0]) * f, w[1] + (w2[1] - w[1]) * f, 0)) + nrm * .032
            c = a.lerp(b, t); T = V3(to3(*c[:2])) + up; e3 = z3(e[:2]); inn = (V3(to3(*(c + nrm)[:2])) - V3(to3(*c[:2]))).normalized(); axs = (V3(to3(*b[:2])) - V3(to3(*a[:2]))).normalized(); upv = inn.cross(axs).normalized(); upv = upv if upv.z >= 0 else -upv
            bpy.ops.mesh.primitive_torus_add(major_radius=.012, minor_radius=.0035, major_segments=28, minor_segments=8, location=e3 + upv * .002); g = bpy.context.object; g.rotation_mode = 'QUATERNION'; g.rotation_quaternion = upv.to_track_quat('Z', 'Y'); add(g, ZN)
            stp = axs * (L - .60) / cnt; rr = TR + .0065
            pts.append(e3 - upv * .012); pts.append(e3 + upv * .012)
            for h in range(13): an = math.radians(35 + h * 24); pts.append(T + stp * (.12 + .60 * h / 12) + (inn * math.cos(an) + upv * math.sin(an)) * rr)
        path(pts[:-13], .006, ROPE)
    return len(hs)
print('holes', [panel(n, .06 if n == 'deck' else .02) for n in sorted(act)])
# ground: rubber ring in the ball's colour, pale centre, paving, lawn, soft trees
def disc(r, z, m, th=.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=256, radius=r, depth=.05, location=(0, 0, z - .025)); o = bpy.context.object; o.data.materials.append(m); return o
disc(3.55, .006, mat('rubber', HEX, .9, h2='#E8703E', scale=260, bump=.9, dist=.004)); disc(2.35, .010, mat('rubber pale', '#D8D2C6', .9, h2='#B9B2A5', scale=260, bump=.9, dist=.004))
PV = mat('paving', '#B9BDBB', .85, h2='#C6C9C6', scale=6, bump=.15, dist=.004)
for i in range(-9, 10):
    for j in range(-6, 9):
        x, y = i * 1.2, j * 1.2
        if abs(x) < 10 and y < 5.5: bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, -.03)); o = bpy.context.object; o.scale = (1.193, 1.193, .06); o.data.materials.append(PV); bv = o.modifiers.new('b', 'BEVEL'); bv.width = .004
bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, -.045)); bpy.context.object.data.materials.append(mat('lawn', '#4E6B2C', .95, h2='#77903F', scale=1.5, bump=.8, dist=.08))
LF = [mat('leaf%d' % i, a, .8, h2=b, scale=5, bump=1., dist=.25, trans=.25) for i, (a, b) in enumerate((('#3F5A26', '#6E8C3A'), ('#4B6A2E', '#8CA24A'), ('#33502A', '#5C7F3C')))]; BK = mat('bark', '#5B4A3A', .9)
base = []
for k in range(3):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=1, location=(0, -500, 0)); o = bpy.context.object; tx = bpy.data.textures.new('t%d' % k, 'CLOUDS'); tx.noise_scale = .34; d = o.modifiers.new('d', 'DISPLACE'); d.texture = tx; d.strength = .75; tx2 = bpy.data.textures.new('u%d' % k, 'CLOUDS'); tx2.noise_scale = .09; d2 = o.modifiers.new('d2', 'DISPLACE'); d2.texture = tx2; d2.strength = .28; add(o, LF[k]); base.append(o)
for i in range(34):
    x = -34 + i * 2.1 + random.uniform(-.7, .7); y = random.uniform(24, 36); s = random.uniform(1.8, 3.1); tube((x, y, 0), (x, y, 2.6), .14, BK, 12)
    for q in range(3): c = bpy.data.objects.new('tree', base[(i + q) % 3].data); [c.modifiers.new(m.name, m.type) and None for m in []]; c = base[(i + q) % 3].copy(); sc.collection.objects.link(c); c.location = (x + random.uniform(-.9, .9), y + random.uniform(-.6, .6), 3.2 + s * .55 + q * .7); c.scale = [s * random.uniform(.6, .85)] * 3; c.rotation_euler = (random.random() * 6, random.random() * 6, 0)
WD = mat('wood', '#A9774A', .6, h2='#8A5C36', scale=9, bump=.2, dist=.003)                    # bench, 450 mm high
for k in range(4): bpy.ops.mesh.primitive_cube_add(size=1, location=(-4.35, 3.05 + k * .105, .44)); o = bpy.context.object; o.scale = (1.8, .09, .035); o.data.materials.append(WD); bv = o.modifiers.new('b', 'BEVEL'); bv.width = .008; bv.segments = 3
for x in (-5.05, -3.65): bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 3.2, .21)); o = bpy.context.object; o.scale = (.06, .36, .42); o.data.materials.append(FR)
bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=.11, location=(2.75, -1.35, .12)); add(bpy.context.object, mat('ball', '#0138F8', .4, coat=.3))
# late sun and sky
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; sk = nt.nodes.new('ShaderNodeTexSky'); sk.sky_type = 'NISHITA' if 'NISHITA' in [i.identifier for i in sk.bl_rna.properties['sky_type'].enum_items] else 'HOSEK_WILKIE'
if sk.sky_type == 'NISHITA': sk.sun_disc = False; sk.sun_elevation = math.radians(24); sk.sun_rotation = math.radians(-62); sk.air_density = 1.1; sk.dust_density = 1.6
nt.links.new(sk.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = .16
s = bpy.data.lights.new('sun', 'SUN'); s.energy = 4.6; s.angle = math.radians(.9); s.color = lin('#FFE3BE')[:3]; so = bpy.data.objects.new('sun', s); sc.collection.objects.link(so); so.rotation_euler = (V3((0, 0, 0)) - V3((-6.2, -5.2, 5.0))).to_track_quat('-Z', 'Y').to_euler()
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
if VIEW == 'hero': co.location = (2.9, -8.1, 3.75); tg = V3((-.05, 0, 1.52)); cam.lens = 45; fs = 1.6; fd = 7.4
elif VIEW == 'probe': q = [float(x) for x in os.environ['PROBE'].split(',')]; co.location = q[:3]; tg = V3(q[3:6]); cam.lens = q[6]; fs = 64; fd = 3
elif VIEW == 'foot': co.location = (1.62, -1.98, .66); tg = V3((1.0, -1.0, .11)); cam.lens = 58; fs = 8; fd = (tg - V3(co.location)).length
else: co.location = (-.95, -4.05, 2.35); tg = V3((.42, -1.78, 1.50)); cam.lens = 60; fs = 5.6; fd = 2.55
co.rotation_euler = (tg - co.location).to_track_quat('-Z', 'Y').to_euler(); cam.dof.use_dof = True; cam.dof.focus_distance = fd; cam.dof.aperture_fstop = fs
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 7; sc.cycles.adaptive_threshold = .02
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(os.environ.get('EXP', .30)); sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('DONE', OUT)
