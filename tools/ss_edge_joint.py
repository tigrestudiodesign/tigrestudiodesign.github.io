"""SOFT SYSTEMS APP-A quarter panel: the edge joint to the upper (proposed design, Dec 30 2026), rendered in Cycles.
Shapes from Henry's APP-A_QUARTER_PANEL.3dm (downloads branch, soft-systems/files/apps/APP-A_QUARTER_PANEL.zip), step 05
GRADED ISLANDS (flat, as printed) and its outline (B helper polyline). Added here, as the proposed joint:
  - EDGE BEAD: a continuous printed rail on the outline offset +0.8 .. +2.8 mm, 1.6 mm tall, printed in the same two halves
    as the islands (below and above the Z 0.40 pause), so it locks the tulle edge the way the islands lock the middle;
  - TULLE MARGIN: the net runs on to +8.0 mm, hot-cut, its last 1.1 mm fused into a flat sealed band;
  - LAP: the upper's quarter (1.0 mm, shown as a bone microfibre for contrast) starts at +3.0 mm, right against the bead;
    the margin lies on it and one row of lockstitch at +5.5 mm (3.2 mm stitch length) joins them, flat, before lasting.
usage: python3.11 tools/ss_edge_joint.py OUT.png W H SPP DIR   (DIR holds the unzipped APP-A_QUARTER_PANEL folder)
Page image soft-systems/img/ss_edge_joint.webp: rendered 1800 x 1200 at 140 samples; ss_edge_joint_sq.webp = the 1000 x 1000 crop at x 480, y 0; webp q88."""
import bpy, bmesh, sys, math, glob, os
import numpy as np, rhino3dm as r3
from mathutils import Vector, Matrix
from shapely.geometry import Polygon, Point, box
OUT, RX, RY, SPP, DIR = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
V2 = os.environ.get('V2', '1') == '1'   # v2 (Dec 30, b224): flat fused band, flattened thread, needle holes; V2=0 gives the first render
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; K = .01   # 1 unit = 100 mm
CX, CY = float(os.environ.get('CX', '1418')), float(os.environ.get('CY', '86'))   # window centre, file mm
WIN = 50.   # half size of the modelled window, mm
B0, B1, BH = .8, 2.8, 1.6        # bead from outline offset B0 to B1, height BH
LAP0, TEDGE, STI = 3.0, 8.0, 5.5  # backer edge, tulle edge, stitch row (offsets from the outline, mm)
BT = 1.0                          # backer thickness
SL = 3.2                          # stitch length
def hexc(h): h = h.lstrip('#'); f = lambda c: c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4; return tuple(f(int(h[i:i+2], 16)/255) for i in (0, 2, 4)) + (1,)
def mat(n, col, rough, layers=0., grain=0., gscale=6., sheen=0., bev=.12):
    m = bpy.data.materials.new(n); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = hexc(col); b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = .5
    b.inputs['Sheen Weight'].default_value = sheen
    tc = N.new('ShaderNodeTexCoord'); e = N.new('ShaderNodeBevel'); e.samples = 8; e.inputs['Radius'].default_value = bev*K*float(os.environ.get('BEVK', '1')); src = e.outputs[0]
    if layers:
        w = N.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'Z'; w.wave_profile = 'SIN'
        w.inputs['Scale'].default_value = 2*math.pi/(20*.2); L.new(tc.outputs['Object'], w.inputs['Vector'])
        sx = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Normal'], sx.inputs[0])
        ab = N.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; L.new(sx.outputs[2], ab.inputs[0])
        wall = N.new('ShaderNodeMapRange'); wall.inputs[1].default_value = .55; wall.inputs[2].default_value = .25; L.new(ab.outputs[0], wall.inputs[0])
        mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L.new(w.outputs['Color'], mu.inputs[0]); L.new(wall.outputs[0], mu.inputs[1])
        p = N.new('ShaderNodeBump'); p.inputs['Strength'].default_value = layers; p.inputs['Distance'].default_value = .04*K
        L.new(mu.outputs[0], p.inputs['Height']); L.new(src, p.inputs['Normal']); src = p.outputs[0]
    if grain:
        t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = gscale; t.inputs['Detail'].default_value = 6; L.new(tc.outputs['Object'], t.inputs['Vector'])
        p = N.new('ShaderNodeBump'); p.inputs['Strength'].default_value = grain; p.inputs['Distance'].default_value = .02*K
        L.new(t.outputs[0], p.inputs['Height']); L.new(src, p.inputs['Normal']); src = p.outputs[0]
    L.new(src, b.inputs['Normal']); return m
def chaikin(P, n=3, closed=True):
    for _ in range(n):
        if closed: Q = np.roll(P, -1, 0); P = np.stack([.75*P+.25*Q, .25*P+.75*Q], 1).reshape(-1, 2)
        else: Q = P[1:]; R = P[:-1]; P = np.vstack([P[:1], np.stack([.75*R+.25*Q, .25*R+.75*Q], 1).reshape(-1, 2), P[-1:]])
    return P
def island(top, h, r=.22, seg=6):
    from shapely.geometry import MultiPoint
    top = np.array(MultiPoint([tuple(q) for q in top]).convex_hull.exterior.coords)[:-1]   # top outline (cells are convex Voronoi cells)
    c = top.mean(0); a = np.arctan2(top[:, 1]-c[1], top[:, 0]-c[0]); P = top[np.argsort(a)]
    keep = [0]
    for i in range(1, len(P)):
        if np.linalg.norm(P[i]-P[keep[-1]]) > 1e-3: keep.append(i)
    P = chaikin(P[keep], 4)
    from shapely.geometry import LinearRing
    lr = LinearRing(P); P = np.array([lr.interpolate(i*lr.length/96).coords[0] for i in range(96)])   # even spacing: clean normals, no slivers
    T = np.roll(P, -1, 0)-np.roll(P, 1, 0); Nn = np.stack([T[:, 1], -T[:, 0]], 1); Nn /= np.linalg.norm(Nn, axis=1)[:, None]
    if np.mean(np.sum((P-c)*Nn, 1)) < 0: Nn = -Nn
    rings = [(0., 0.), (h-r, 0.)] + [(h-r+r*math.sin(t), r*(1-math.cos(t))) for t in np.linspace(0, math.pi/2, seg+1)[1:]]
    V = []; F = []; n = len(P)
    for z, ins in rings: V += [(x, y, z) for x, y in (P - Nn*ins)]
    for k in range(len(rings)-1):
        for i in range(n): j = (i+1) % n; F.append([k*n+i, k*n+j, (k+1)*n+j, (k+1)*n+i])
    F.append(list(range((len(rings)-1)*n, len(rings)*n))); F.append(list(range(n))[::-1])
    me = mesh_of('i', V, F); bm = bmesh.new(); bm.from_mesh(me)
    caps = [f for f in bm.faces if len(f.verts) > 4]
    for f in caps:
        for e in f.edges: e.smooth = False   # flat cap: the fillet ends tangent, so a sharp rim costs nothing
    bmesh.ops.poke(bm, faces=caps)            # fan the caps from their centre: no long sliver triangles, no streaks
    bm.to_mesh(me); bm.free(); return me
def mesh_of(n, V, F):
    me = bpy.data.meshes.new(n); me.from_pydata(V, [], F); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return me
def put(name, me, mt, smooth=True):
    me.materials.append(mt)
    if smooth: me.shade_smooth()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); ob.scale = (K, K, K); return ob
# SIGNAL finishes from the page's CMF table (grip satin-matte, transition and flex matte), bead in the flex graphite
grip = mat('grip', '#E75A26', .38, layers=.55, grain=.03); trans = mat('trans', '#89462E', .62, layers=.65, grain=.10)
flex = mat('flex', '#2E2E30', .62, layers=.65, grain=.10); bead = mat('bead', '#2E2E30', .55, layers=.6, grain=.06)
f3 = glob.glob(f'{DIR}/**/*.3dm', recursive=True)[0]; m3 = r3.File3dm.Read(f3)
T = 'APP-A QUARTER PANEL::05 · GRADED ISLANDS::A · result'
WANT = [(T+'::band 5 high', grip), (T+'::band 4', grip), (T+'::band 3', trans), (T+'::band 2', trans), (T+'::band 1 low', flex), (T, flex)]
pl = [o.Geometry for o in m3.Objects if m3.Layers[o.Attributes.LayerIndex].FullPath == T.replace('A · result', 'B · helper')][0]
OUTL = np.array([(pl.Point(i).X - CX, pl.Point(i).Y - CY) for i in range(pl.PointCount)])
if np.allclose(OUTL[0], OUTL[-1]): OUTL = OUTL[:-1]
POLY = Polygon(OUTL)
obs = []
for o in m3.Objects:
    g = o.Geometry; p = m3.Layers[o.Attributes.LayerIndex].FullPath
    if type(g).__name__ != 'Mesh': continue
    hit = next((w for w in WANT if p == w[0]), None)
    if not hit: continue
    V = np.array([(q.X - CX, q.Y - CY, q.Z) for q in g.Vertices]); c = V.mean(0)
    if abs(c[0]) > WIN+6 or abs(c[1]) > WIN+6: continue
    # some file meshes hold two islands: split by face connectivity, rebuild each piece on its own
    par = list(range(len(V)))
    def fd(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for i in range(len(g.Faces)):
        a = g.Faces[i]
        for j in (a[1], a[2], a[3]): par[fd(a[0])] = fd(j)
    # weld coincident vertices too (rhino meshes split normals at the walls)
    key = {}
    for i, q in enumerate(np.round(V, 4)):
        k = tuple(q)
        if k in key: par[fd(i)] = fd(key[k])
        else: key[k] = i
    roots = np.array([fd(i) for i in range(len(V))])
    for rt in np.unique(roots):
        W = V[roots == rt]
        if len(W) < 6: continue
        obs.append(put('i', island(W[W[:, 2] > W[:, 2].max()-1e-3][:, :2], W[:, 2].max()), hit[1]))
print('islands', len(obs))
WBOX = box(-WIN-30, -WIN-30, WIN+30, WIN+30)
def ring_pts(off, res=0.4):
    """outline offset by off mm (outward), as an ordered point list clipped loosely to the window"""
    r = POLY.buffer(off, join_style=1, quad_segs=24).exterior
    n = int(r.length/res); P = np.array([r.interpolate(i*r.length/n).coords[0] for i in range(n)])
    inwin = (np.abs(P[:, 0]) < WIN+8) & (np.abs(P[:, 1]) < WIN+8)
    idx = np.where(inwin)[0]
    if len(idx) == 0: return P[:0]
    # longest run of consecutive indices (the ring is closed: roll so the run does not wrap)
    shift = np.where(~inwin)[0][0] if (~inwin).any() else 0
    P = np.roll(P, -shift, 0); inwin = np.roll(inwin, -shift)
    return P[inwin]
def frame(P):
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; Nn = np.stack([T[:, 1], -T[:, 0]], 1)
    mid = P[len(P)//2]
    if POLY.contains(Point(*(mid + Nn[len(P)//2]*.5))): Nn = -Nn   # outward
    return T, Nn
# EDGE BEAD: profile swept along the outline offset (B0+B1)/2; slightly drafted walls, full round top
CL = ring_pts((B0+B1)/2); TT, NN = frame(CL); hw = (B1-B0)/2
prof = [(-hw*1.04, 0.)] + [(-hw + .02*BH*0, z) for z in (BH*.45,)] + [(-hw*math.cos(t)*.98, BH - hw*.9 + hw*.9*math.sin(t)) for t in np.linspace(0, math.pi, 13)] + [(hw*1.04, 0.)]
prof = [(-hw*1.04, 0.), (-hw, BH*.45)] + [(-hw*math.cos(t), BH - hw*.85 + hw*.85*math.sin(t)) for t in np.linspace(0, math.pi, 15)] + [(hw, BH*.45), (hw*1.04, 0.)]
V = []; F = []; m = len(prof)
for p, nv in zip(CL, NN):
    for s, z in prof: V.append((p[0] + nv[0]*s, p[1] + nv[1]*s, z))
for i in range(len(CL)-1):
    for j in range(m-1): F.append([i*m+j, i*m+j+1, (i+1)*m+j+1, (i+1)*m+j])
F.append(list(range(m))[::-1]); F.append(list(range((len(CL)-1)*m, len(CL)*m)))
bo = put('bead', mesh_of('bead', V, F), bead); obs.append(bo)
# BACKER (the upper's quarter): from offset LAP0 to +40 mm, 1.0 mm thick, rounded cut edge
sh = POLY.buffer(70, join_style=1).difference(POLY.buffer(LAP0, join_style=1, quad_segs=24)).intersection(WBOX)
ext = np.array(sh.exterior.coords)[:-1]
bm = bmesh.new(); vs = [bm.verts.new((x, y, 0)) for x, y in ext]; f = bm.faces.new(vs)
r = bmesh.ops.extrude_face_region(bm, geom=[f]); top = [v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)]
bmesh.ops.translate(bm, verts=top, vec=(0, 0, BT)); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new('backer'); bm.to_mesh(me); bm.free()
bk = mat('backer', os.environ.get('BKC', '#CBBFAC'), .82, grain=.35, gscale=40, sheen=.35, bev=.25)
bko = put('backer', me, bk, smooth=False); bv = bko.modifiers.new('bv', 'BEVEL'); bv.width = .3; bv.segments = 4; bv.limit_method = 'ANGLE'
# TULLE: hexagonal net, 1.0 mm cells, 0.16 mm threads; Z 0.40 inside, rising over the backer edge to BT, trimmed at TEDGE
tu = bpy.data.materials.new('tulle'); tu.use_nodes = True; b = tu.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = hexc('#37393D'); b.inputs['Roughness'].default_value = .9; b.inputs['Sheen Weight'].default_value = .5; b.inputs['Specular IOR Level'].default_value = .2
def sd(x, y):
    q = Point(x, y); d = POLY.exterior.distance(q); return -d if POLY.contains(q) else d
R0 = .58; hx = R0*math.sqrt(3); E = {}; VV = []; ED = []
def vid(p, z):
    k = (round(p[0], 4), round(p[1], 4))
    if k not in E: E[k] = len(VV); VV.append((p[0], p[1], z))
    return E[k]
SDC = {}
def zof(x, y):
    k = (round(x, 3), round(y, 3))
    if k not in SDC:
        d = sd(x, y); SDC[k] = (d, .40 if d < LAP0-.2 else (BT + .03 if d > LAP0+.6 else .40 + (BT+.03-.40)*(.5-.5*math.cos(math.pi*(d-(LAP0-.2))/.8))))
    return SDC[k]
for j in range(int(2*(WIN+4)/(1.5*R0))+2):
    for i in range(int(2*(WIN+4)/hx)+2):
        cx = -WIN-4 + i*hx + (hx/2 if j % 2 else 0); cy = -WIN-4 + j*1.5*R0
        corners = [(cx+R0*math.cos(math.radians(30+60*k)), cy+R0*math.sin(math.radians(30+60*k))) for k in range(6)]
        info = [zof(*c) for c in corners]
        if max(d for d, z in info) > TEDGE: continue
        ED.append([vid(c, z) for c, (d, z) in zip(corners, info)])
mt = bpy.data.meshes.new('tulle'); mt.from_pydata(VV, [], ED); mt.update()
t = bpy.data.objects.new('tulle', mt); bpy.context.collection.objects.link(t); t.scale = (K, K, K)
wm = t.modifiers.new('wf', 'WIREFRAME'); wm.thickness = .16; wm.use_even_offset = True; wm.use_relative_offset = False; wm.offset = 0; mt.shade_smooth(); t.data.materials.append(tu)
# sealed (hot-cut) tulle edge: a 0.35 mm fused rim on the TEDGE line
def tube(P, Z, rad, mt_, name, nseg=8, flat=1.):
    V = []; F = []
    T_, N_ = frame(P)
    if flat != 1.: nseg = 12
    for p, tv, nv, z in zip(P, T_, N_, Z):
        for k in range(nseg):
            a = 2*math.pi*k/nseg; V.append((p[0] + nv[0]*rad*math.cos(a), p[1] + nv[1]*rad*math.cos(a), z + rad*flat*math.sin(a)))
    for i in range(len(P)-1):
        for k in range(nseg): k2 = (k+1) % nseg; F.append([i*nseg+k, i*nseg+k2, (i+1)*nseg+k2, (i+1)*nseg+k])
    F.append(list(range(nseg))[::-1]); F.append(list(range((len(P)-1)*nseg, len(P)*nseg)))
    return put(name, mesh_of(name, V, F), mt_)
# sealed (hot-cut) edge band: the last 1.1 mm of net fused flat, so the cut line is clean and no cell end sticks out
EG = ring_pts(TEDGE - .55, .3); _, EN = frame(EG); V = []; F = []
for p_, n_ in zip(EG, EN):
    if V2: prof_s = ((-.60, BT+.015), (-.45, BT+.05), (-.2, BT+.065), (.2, BT+.065), (.45, BT+.05), (.55, BT+.03), (.58, BT+.01))   # v2: fused FLAT, 0.05 mm proud, feathered into the net
    else: prof_s = ((-.55, BT+.04), (-.50, BT+.17), (.50, BT+.17), (.55, BT+.04))
    for off, z in prof_s: V.append((p_[0]+n_[0]*off, p_[1]+n_[1]*off, z))
ns_ = len(prof_s)
for i in range(len(EG)-1):
    for k in range(ns_-1): F.append([i*ns_+k, i*ns_+k+1, (i+1)*ns_+k+1, (i+1)*ns_+k])
F.append(list(range(ns_))[::-1]); F.append([(len(EG)-1)*ns_+k for k in range(ns_)])
seal = mat('seal', '#37393D', .78 if V2 else .55, grain=.25 if V2 else .4, gscale=90, sheen=.45 if V2 else .3, bev=.02 if V2 else .05); so_ = put('seal', mesh_of('seal', V, F), seal)
# LOCKSTITCH ROW at STI: 2.6 mm stitches, 0.6 mm gaps (needle holes), thread 0.42 mm, ends dipping into the lap
th = mat('thread', os.environ.get('THC', '#FF5A1F'), .5, grain=.2, gscale=120, sheen=.3, bev=.05)
holes = []
SR = ring_pts(STI, .1); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(SR, axis=0), axis=1))])
nst = 0
for a in np.arange(s[0] + .8, s[-1] - SL, SL):
    a0, a1 = (a - .26, a + SL - .34) if V2 else (a, a + SL - .6)   # v2: each stitch runs hole to hole
    seg = (s >= a0) & (s <= a1)
    P = SR[seg]
    if len(P) < 4: continue
    u = (s[seg] - a0)/(a1 - a0)
    if V2:
        Z = BT + .02 + .03*np.sin(np.pi*u)**.5 - .55*(1-np.sin(np.pi*u)**.2)   # v2: pulled flat, ends drop into the needle holes
        tube(P, Z, .23, th, 'st', flat=.62)
        holes.append(SR[np.argmin(np.abs(s - (a + SL - .3)))])
    else:
        Z = BT + .04 + .05*np.sin(np.pi*u)**.5 - .40*(1-np.sin(np.pi*u)**.25)   # pulled tight: the crown sits in the net, the ends go down into the lap
        tube(P, Z, .21, th, 'st')
    nst += 1
print('stitches', nst)
if V2 and holes:
    # needle holes: one 0.5 mm hole per gap, punched through the quarter, rim rounded by the backer's bevel
    cut = bpy.data.meshes.new('holes'); bmh = bmesh.new()
    for hp in holes + [SR[np.argmin(np.abs(s - (s[0] + .8 - .3)))]]:
        r_ = bmesh.ops.create_cone(bmh, cap_ends=True, segments=20, radius1=.38, radius2=.38, depth=3.0)
        bmesh.ops.translate(bmh, verts=r_['verts'], vec=(hp[0], hp[1], BT))
    bmh.to_mesh(cut); bmh.free(); co_ = bpy.data.objects.new('holes', cut); bpy.context.collection.objects.link(co_); co_.scale = (K, K, K); co_.hide_render = True
    bo_ = bko.modifiers.new('holes', 'BOOLEAN'); bo_.operation = 'DIFFERENCE'; bo_.object = co_; bo_.solver = 'EXACT'
    bpy.context.view_layer.objects.active = bko
    bpy.ops.object.modifier_move_to_index(modifier='holes', index=0)
    # a dark recess under each hole so it reads as a hole at page size
    hm = mat('hole', '#141414', .9, bev=.0)
    for hp in holes:
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=.37*K, depth=.05*K, location=(hp[0]*K, hp[1]*K, .2*K)); bpy.context.object.data.materials.append(hm)
# bed: neutral graded stage under everything
bd = bpy.data.materials.new('bed'); bd.use_nodes = True; bb = bd.node_tree.nodes['Principled BSDF']; bb.inputs['Base Color'].default_value = hexc('#525458'); bb.inputs['Roughness'].default_value = .8; bb.inputs['Specular IOR Level'].default_value = .25
bpy.ops.mesh.primitive_plane_add(size=4, location=(0, 0, -.00002)); bpy.context.object.data.materials.append(bd)
# camera: from inside the panel, looking out across the edge, the bead running across the frame
mid = CL[len(CL)//2]; nv = NN[len(CL)//2]; tv = TT[len(CL)//2]
OUTF = float(os.environ.get('OUTF', '3')); tgt = Vector(((mid[0] + nv[0]*OUTF)*K, (mid[1] + nv[1]*OUTF)*K, .6*K))
back = Vector((-nv[0], -nv[1], 0)); side = Vector((tv[0], tv[1], 0))
D = float(os.environ.get('DIST', '1.45')); EL = float(os.environ.get('ELEV', '.58')); SW = float(os.environ.get('SWING', '.55'))
loc = tgt + (back*math.cos(SW) + side*math.sin(SW))*D*math.cos(EL) + Vector((0, 0, D*math.sin(EL)))
c = bpy.data.cameras.new('c'); c.lens = float(os.environ.get('LENS', '100')); co = bpy.data.objects.new('c', c); bpy.context.collection.objects.link(co)
co.location = loc; co.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler(); sc.camera = co
c.dof.use_dof = True; c.dof.aperture_fstop = float(os.environ.get('FSTOP', '11')); c.dof.focus_distance = (tgt - loc).length
def area(loc, look, sx, sy, p, col='#FFFFFF', only=None):
    l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = hexc(col)[:3]
    o = bpy.data.objects.new('a', l); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if only: cc = bpy.data.collections.new('lk'); [cc.objects.link(x) for x in only]; o.light_linking.receiver_collection = cc
    return o
KE = float(os.environ.get('KEY', '9'))
kdir = (back*math.cos(SW+1.9) + side*math.sin(SW+1.9)); kl = tgt + kdir*.75 + Vector((0, 0, .32))
area(kl, tgt, .22, .16, KE, '#FFF2E2')                                                     # key: low, raking from the side
fl = tgt + (back*math.cos(SW-.9) + side*math.sin(SW-.9))*.9 + Vector((0, 0, .6)); area(fl, tgt, .8, .8, KE*.09, '#FFE9D8')   # fill ~ a tenth
rl = tgt - back*.8 + Vector((0, 0, .14)); area(rl, tgt, .5, .05, KE*.3, '#FFFFFF', obs)          # rim from beyond the edge, panel parts only
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = hexc('#EDE6DA'); w.node_tree.nodes['Background'].inputs['Strength'].default_value = .04; sc.world = w
sc.render.resolution_x = RX; sc.render.resolution_y = RY
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 8; sc.cycles.transparent_max_bounces = 24
sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = float(os.environ.get('EXP', '0')); sc.render.filepath = OUT
if os.environ.get('SAVE'): bpy.ops.wm.save_as_mainfile(filepath=os.environ['SAVE'])
bpy.ops.render.render(write_still=True); print('DONE', OUT)
