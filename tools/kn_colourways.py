"""KNIT NODES: the two proposed colourways, PAPER and SLATE, on a rebuilt X-joint (full/#knit-nodes).
Same published rules as the film shot (tools/film/kn_xjoint_film.py): the page's loop equation, rib 1x1, 20 stitches a round, 84 rounds a
sleeve, 125 % stretch at the crown, rods at 60 degrees. What is new here is the join: a solid form fills the bulge under the knit, the two
sleeves are blended into each other (smooth union), the yarn is cut on the line where they meet, and a linked two-ply seam closes that line.
Cuffs get a finished edge. Yarn is real two-ply geometry. A new build from the page's rules, not Henry's Rhino mesh. Nothing here is knitted.
usage: python3.11 tools/kn_colourways.py OUT.png   env WAY paper|slate|strain  VIEW full|seam|cuff  W H SPP"""
import sys, os, math, numpy as np, bpy, bmesh
from mathutils import Vector
OUT = sys.argv[1]; E = os.environ.get
WAY = E('WAY', 'paper'); VIEW = E('VIEW', 'full'); W = int(E('W', 800)); H = int(E('H', 1000)); SPP = int(E('SPP', 32))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]; return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c] + [1]
YARNC = {'paper': '#F0EEE8', 'slate': '#5A5A64', 'strain': '#F0EEE8'}[WAY]; CUFFC = {'paper': '#F0EEE8', 'slate': '#D6564A', 'strain': '#F0EEE8'}[WAY]

ST, RD, SR = 20, 84, 125
R_ROD, HALF, OFF, AL = 1.0, 8.0, .45, math.radians(60)
RC = 1.16; RN = RC*(1+SR/100)*.92; SIG = 2.3; LS = 6.4; KB = .95
PLY, POFF, YR = .040, .037, .077; CUFF = 6
D = np.array([[math.cos(AL), 0, math.sin(AL)], [-math.cos(AL), 0, math.sin(AL)]]); O = np.array([[0, OFF, 0], [0, -OFF, 0]])
def rad(s): return RC+(RN-RC)*np.exp(-(s/SIG)**2)
def di(p, i, off=0.):
    v = p-O[i]; s = v@D[i]; return np.linalg.norm(v-s[..., None]*D[i], axis=-1)-rad(s)+off
def F(p, off=0.):
    a, b = di(p, 0, off), di(p, 1, off); h = np.clip(KB-np.abs(a-b), 0, None)/KB; return np.minimum(a, b)-h*h*KB/4
def grad(f, p, e=1e-3):
    g = np.stack([(f(p+e*np.eye(3)[k])-f(p-e*np.eye(3)[k]))/(2*e) for k in range(3)], -1); return g
def onto(p, n=6):
    for _ in range(n):
        g = grad(F, p); p = p-(F(p)/np.maximum((g*g).sum(-1), 1e-6))[..., None]*g
    return p
def unit(v): return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

def ply(P, closed, lay=.42, pr=PLY, po=POFF):
    """two strands twisted round a polyline"""
    if closed: Q = np.vstack([P, P[:1]])
    else: Q = P
    T = unit(np.gradient(Q, axis=0)); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
    n = max(8, int(L[-1]/.034)); t = np.linspace(0, L[-1], n)
    Q = np.stack([np.interp(t, L, Q[:, k]) for k in range(3)], -1); T = unit(np.stack([np.interp(t, L, T[:, k]) for k in range(3)], -1))
    N = unit(grad(F, Q)); B = unit(np.cross(T, N)); N = np.cross(B, T)
    turns = max(1, round(L[-1]/lay)) if closed else L[-1]/lay; a = 2*math.pi*turns*t/L[-1]
    return [Q+po*(np.cos(a+f)[:, None]*N+np.sin(a+f)[:, None]*B) for f in (0, math.pi)]

yarn, cuff, seam, ends = [], [], [], []
q = np.arange(ST*22)/22; j = np.floor(q); u = q-j; purl = (j % 2 == 1); hrow = 2*LS/RD
for i in range(2):
    d = D[i]; a = unit(np.cross([0, 1, 0], d)); b = np.cross(d, a)
    for k in range(RD):
        s0 = -LS+(k+.5)*hrow; x = j+u+.24*np.sin(2*np.pi*u); y = 1.75*hrow*(1-np.cos(2*np.pi*u))/2
        z = np.where(purl, -1, 1)*.085*np.cos(4*np.pi*u)-np.where(purl, .075, 0)
        s = s0+y-.45*hrow; th = 2*np.pi*x/ST; r = rad(s)
        P = O[i]+s[:, None]*d+r[:, None]*(np.cos(th)[:, None]*a+np.sin(th)[:, None]*b)
        P = onto(P); keep = di(P, i) < di(P, 1-i)-.02          # this sleeve owns the point
        P = P+(YR+z)[:, None]*unit(grad(F, P))
        tgt = cuff if (k < CUFF or k >= RD-CUFF) else yarn
        if keep.all(): tgt += ply(P, True); continue
        if not keep.any(): continue
        st = int(np.argmin(keep)); K = np.roll(keep, -st); PP = np.roll(P, -st, 0); run = []
        for m in range(len(K)+1):
            if m < len(K) and K[m]: run.append(PP[m]); continue
            if len(run) > 5: tgt += ply(np.array(run), False); ends += [run[0], run[-1]]
            run = []
    for e in (-1, 1):                                            # finished edge: a chained cord round each cuff
        th = np.linspace(0, 2*np.pi, 241)[:-1]; s = e*(LS+.05)+.0*th
        P = O[i]+s[:, None]*d+(rad(s)+.05+.022*np.cos(ST*th))[:, None]*(np.cos(th)[:, None]*a+np.sin(th)[:, None]*b)
        cuff += ply(P, True, .36, .054, .05)

# the seam: trace the line where both sleeves meet on the blended surface
diff = lambda p: di(p, 0)-di(p, 1)
def fix(p):
    for _ in range(8):
        for f in (F, diff):
            g = grad(f, p); p = p-(f(p)/max(float((g*g).sum()), 1e-6))*g
    return p
left = np.array(ends); loops = []
while len(left) > 6 and len(loops) < 6:
    p = fix(left[0]); p0 = p.copy(); path = [p]
    for n in range(4000):
        t = unit(np.cross(grad(F, p), grad(diff, p))); p = fix(p+.03*t); path.append(p)
        if n > 40 and np.linalg.norm(p-p0) < .035: break
    path = np.array(path); loops.append(path)
    left = left[np.min(np.linalg.norm(left[:, None]-path[None, ::4], axis=-1), 1) > .5]
print('seam loops', [round(float(np.linalg.norm(np.diff(l, axis=0), axis=1).sum()), 2) for l in loops], 'cut ends', len(ends))
for l in loops:
    N = unit(grad(F, l)); T = unit(np.gradient(l, axis=0)); B = np.cross(N, T); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(l, axis=0), axis=1))])
    n = round(L[-1]/.30); ph = 2*np.pi*n*L/L[-1]                 # linked chain: two cords crossing left and right over the cut line
    for f in (0, np.pi):
        P = l+(.085*np.sin(ph+f))[:, None]*B+(.10+.045*np.cos(2*ph+f))[:, None]*N
        seam += ply(P[:-1], True, .36, .043, .040)

def mat(n, col, rough, sheen=0., bump=0.):
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough
    if sheen: b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Sheen Roughness'].default_value = .45; b.inputs['Specular IOR Level'].default_value = .25
    if bump:
        x = t.nodes.new('ShaderNodeTexNoise'); x.inputs['Scale'].default_value = 38 if sheen else 60; x.inputs['Detail'].default_value = 5
        g = t.nodes.new('ShaderNodeBump'); g.inputs['Strength'].default_value = bump; g.inputs['Distance'].default_value = .02
        co = t.nodes.new('ShaderNodeTexCoord'); t.links.new(co.outputs['Object'], x.inputs['Vector']); t.links.new(x.outputs['Fac'], g.inputs['Height']); t.links.new(g.outputs['Normal'], b.inputs['Normal'])
    return m
Z0 = HALF*math.sin(AL)+R_ROD*math.cos(AL)
def curves(name, polys, r, m):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 2; cu.use_fill_caps = True
    for P in polys:
        sp = cu.splines.new('POLY'); sp.points.add(len(P)-1); sp.points.foreach_set('co', np.c_[P, np.ones(len(P))].ravel())
    o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o); cu.materials.append(m); o.location.z = Z0; return o
my = mat('yarn', YARNC, .72, .4, .35); mc = mat('cuff', CUFFC, .72, .4, .35)
CO = [curves('yarn', yarn, PLY, my), curves('cuff', cuff, .042, mc), curves('seam', seam, .043, my)]
if WAY == 'strain':                                              # Jan 1 2027 (b254): yarn coloured by stretch used, the page's knRamp.
    # stretch used = 78 % of rib 1x1 capacity (the page's number) x the bulge profile: 0 at the cuffs, 1 at the crown.
    RAMP = [(0, (40, 90, 200)), (.45, (60, 180, 120)), (.9, (240, 210, 60)), (1.05, (240, 160, 48)), (1.25, (220, 50, 40))]
    def ramp(u):
        xs = [r[0] for r in RAMP]; return np.stack([np.interp(u, xs, [r[1][k] for r in RAMP]) for k in range(3)], -1)/255
    ms = mat('strain', '#FFFFFF', .72, .4, .35); t = ms.node_tree; at = t.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'strain'
    t.links.new(at.outputs['Color'], t.nodes['Principled BSDF'].inputs['Base Color'])
    dg = bpy.context.evaluated_depsgraph_get()
    for o in CO:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); P = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3)
        own = (di(P, 1) < di(P, 0)).astype(int); s = np.einsum('ij,ij->i', P-O[own], D[own])
        u = .78*(rad(s)-RC)/(RN-RC); c = ramp(u); c = np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)
        ca = me.color_attributes.new('strain', 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set('color', np.c_[c, np.ones(len(c))].ravel())
        me.materials.clear(); me.materials.append(ms)
        for pg in me.polygons: pg.use_smooth = True
        n = bpy.data.objects.new(o.name+'_m', me); sc.collection.objects.link(n); n.location = o.location; bpy.data.objects.remove(o)
        print('strain', n.name, len(P), 'u max', round(float(u.max()), 3))

# form: the bulge from the same field, pulled in under the yarn
from skimage.measure import marching_cubes
g = .085; ax = np.arange(-4.6, 4.6, g); az = np.arange(-5.6, 5.6, g); ay = np.arange(-3.6, 3.6, g)
G = np.stack(np.meshgrid(ax, ay, az, indexing='ij'), -1); V = F(G, .13)
v, f, _, _ = marching_cubes(V, 0, spacing=(g, g, g)); v += [ax[0], ay[0], az[0]]
me = bpy.data.meshes.new('form'); me.from_pydata(v.tolist(), [], f[:, ::-1].tolist()); me.update()
for p in me.polygons: p.use_smooth = True
mr = mat('form', '#96989E', .42, 0, .05); fo = bpy.data.objects.new('form', me); sc.collection.objects.link(fo); me.materials.append(mr); fo.location.z = Z0
for i in range(2):                                              # rods: turned profile with chamfer, end recess and bore
    pr = [(0, HALF-.55), (.34, HALF-.55), (.34, HALF-.2), (.37, HALF-.17), (.60, HALF-.17), (.63, HALF-.14), (.63, HALF-.05), (.68, HALF), (.90, HALF), (.97, HALF-.035), (1.0, HALF-.11), (1.0, HALF-.62), (.985, HALF-.64), (.985, HALF-.70), (1.0, HALF-.72), (1.0, 3.6)]
    pr = pr+[(r, -h) for r, h in pr[::-1]]; bm = bmesh.new(); NS = 160
    R = [[bm.verts.new((r*math.cos(2*math.pi*n/NS), r*math.sin(2*math.pi*n/NS), h)) for n in range(NS)] for r, h in pr if r > 0]
    for A, B in zip(R[:-1], R[1:]):
        for n in range(NS): bm.faces.new((A[n], A[(n+1) % NS], B[(n+1) % NS], B[n]))
    bm.faces.new(R[0]); bm.faces.new(R[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new('rod'); bm.to_mesh(m); bm.free(); o = bpy.data.objects.new('rod', m); sc.collection.objects.link(o); m.materials.append(mr)
    for p in m.polygons: p.use_smooth = True
    m.set_sharp_from_angle(angle=math.radians(24)); o.rotation_euler = Vector((0, 0, 1)).rotation_difference(Vector(D[i])).to_euler(); o.location = O[i]+[0, 0, Z0]

if E('TURN'):                                                    # look at the back: turn the product, not the camera (the sweep has a wall)
    from mathutils import Matrix
    bpy.context.view_layer.update(); T_ = Matrix.Rotation(math.radians(float(E('TURN'))), 4, 'Z')
    for o in sc.objects: o.matrix_world = T_ @ o.matrix_world
# studio: warm paper sweep, one clear key from the left, strip rim right, soft top
bm = bmesh.new(); RR = 12.; pts = [(-90, 0)]+[(16+RR*math.sin(math.radians(3.75*n)), RR-RR*math.cos(math.radians(3.75*n))) for n in range(25)]+[(16+RR, 90)]
rows = [[bm.verts.new((x, y, z)) for y, z in pts] for x in (-140, 140)]
for n in range(len(pts)-1): bm.faces.new((rows[0][n], rows[1][n], rows[1][n+1], rows[0][n+1]))
m = bpy.data.meshes.new('cove'); bm.to_mesh(m); bm.free(); o = bpy.data.objects.new('cove', m); sc.collection.objects.link(o)
for p in m.polygons: p.use_smooth = True
m.materials.append(mat('cove', E('BACK', '#CFC8BB'), .9))
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = lin('#E8E4DC'); wd.node_tree.nodes['Background'].inputs[1].default_value = float(E('WORLD', .22))
C = Vector((0, 0, Z0))
def area(loc, sx, sy, p, col='#FFFFFF'):
    l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = lin(col)[:3]
    o = bpy.data.objects.new('a', l); sc.collection.objects.link(o); o.visible_camera = False; o.location = loc; o.rotation_euler = (C-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
K = float(E('KEY', .62))
if E('LIGHT', 'even') == 'product':                              # b227: product light. One big soft key from the left side, no top light,
    # fill = the dim world only, a thin rim from behind-right that only the product sees (light linking), the sweep falls off into shade.
    wd.node_tree.nodes['Background'].inputs[1].default_value = float(E('WORLD', .035))
    prod = bpy.data.collections.new('prod'); sc.collection.children.link(prod)
    for o in list(sc.collection.objects):
        if o.type in ('CURVE', 'MESH') and o.name.split('.')[0] != 'cove': prod.objects.link(o)
    def light(loc, sx, sy, p, col='#FFFFFF', link=False):
        l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = lin(col)[:3]
        o = bpy.data.objects.new('a', l); sc.collection.objects.link(o); o.visible_camera = False; o.location = loc
        o.rotation_euler = (C-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        if link: o.light_linking.receiver_collection = prod
        return o
    KP = float(E('KP', 9000)); RP = float(E('RP', 2600)); kx, ky, kz = (float(v) for v in E('KL', '-15,-6,6').split(','))
    light((kx, ky, Z0+kz), 9, 13, KP, '#FFF3E6')
    rx, ry, rz = (float(v) for v in E('RL', '13,11,5').split(','))
    light((rx, ry, Z0+rz), 1.2, 16, RP, '#F4F7FF', link=True)
else:
    area((-17, -11, Z0+13), 7, 7, 8200*K, '#FFF1E0'); area((17, 6, Z0+7), 3, 14, 3800*K, '#E4ECFF'); area((3, -3, Z0+24), 10, 10, 1500*K)

cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
V = {'full': (C+Vector((0, 0, -.25)), 40.5, -68, 13, 68, 11), 'seam': None, 'cuff': None}[VIEW]
if VIEW == 'seam': V = (C+Vector((.75, -1.5, 2.2)), 13, -70, 24, 85, 9)
if VIEW == 'cuff': V = (C+Vector(D[0]*6.35+O[0])+Vector((0, -.6, -.1)), 14, -72, 24, 85, 8)
look, dist, azi, el, lens, fs = V; azi = float(E('AZ', azi)); el = float(E('EL', el)); dist = float(E('DIST', dist)); az, e = math.radians(azi), math.radians(el)
co.location = look+Vector((math.cos(az)*math.cos(e), math.sin(az)*math.cos(e), math.sin(e)))*dist
co.rotation_euler = (look-co.location).to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens; cam.sensor_fit = 'VERTICAL'; cam.sensor_height = 30
cam.dof.use_dof = True; cam.dof.focus_distance = dist-(1.2 if VIEW == 'full' else .3); cam.dof.aperture_fstop = fs
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 4
sc.cycles.adaptive_threshold = .015
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(E('EXP', 0))
if E('EXR'): sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('DONE', OUT)
