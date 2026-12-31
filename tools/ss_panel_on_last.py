"""SOFT SYSTEMS APP-A quarter panel laid on a shoe last (Dec 31 2026), rendered in Blender Cycles.
Panel: Henry's APP-A_QUARTER_PANEL.3dm (downloads branch, soft-systems/files/apps/APP-A_QUARTER_PANEL.zip), step 05 GRADED
ISLANDS (flat, as printed) and its outline (B helper polyline); the islands' shapes and heights are the file's meshes.
Stand-in (context, not part of the design): the last surface in LAST_8742a.3dm (a reference last rebuilt from a published
spec sheet, UK 5.5; in Henry's Drive, 2026-12-04_REF_framas_Last-8742a), shown as a plain grey last.
How the panel goes on: the panel's straight edge starts where the last's bottom has turned FEATHER degrees (8 for the page hero, so
the edge turns just under the bottom as a lasting margin) and the
panel is wrapped up the side section by section: panel x -> the last's length 1:1, starting 6 mm in from the heel (the last's sections are planes of constant x),
panel y -> arc length up the section from the feather line, island height -> along the surface normal at the island's centre (one direction per island). Lengths along and up the side
are kept. The last is scaled x1.12 (253 -> 283 mm, about a men's UK 9) so the 250 mm panel ends short of the toe as a quarter does. The tulle is the outline filled as a sheet.
usage: python3.11 tools/ss_panel_on_last.py OUT.png W H SPP PANEL_DIR LAST.3dm
Page images soft-systems/img/ss_hero_last.webp: FEATHER=8 XOFF=12 LASTCOL=#7F7B75 CAM=1.6,5.0,1.95 LOOK=0,0,.37 LENS=55, 2400 x 1600, 128 spp, webp q86;
ss_hero_last_sq.webp: the same with LOOK=0,0,.33 LENS=62, 1200 x 1200.
Env: CAM, LOOK, LENS, KEY, FILL, RIM, EXP, LASTSCALE, XOFF, FEATHER (deg), LASTCOL, SIDE (+1 or -1: which side of the last), FLIP (1 = panel's x reversed)."""
import bpy, bmesh, sys, math, glob, os
import numpy as np, rhino3dm as r3
from mathutils import Vector
from matplotlib.path import Path
from scipy.spatial import Delaunay
OUT, RX, RY, SPP, PDIR, LASTF = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5], sys.argv[6]
E = lambda k, d: tuple(float(x) for x in os.environ.get(k, d).split(','))
SIDE = E('SIDE', '1')[0]; FLIP = E('FLIP', '0')[0] > 0
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; K = .01   # 1 unit = 100 mm

# ---------- the last: sections at constant x ----------
L = r3.File3dm.Read(LASTF); S = [o.Geometry for o in L.Objects if type(o.Geometry).__name__ == 'NurbsSurface'][0]
du, dv = S.Domain(0), S.Domain(1); NU, NV = 260, 720
UU = np.linspace(du.T0, du.T1, NU); VV = np.linspace(dv.T0, dv.T1, NV)
G = np.array([[(lambda p: (p.X, p.Y, p.Z))(S.PointAt(u, v)) for v in VV] for u in UU]) * E('LASTSCALE', '1.12')[0]   # NU x NV x 3 (closed in v)
XU = G[:, 0, 0]
def ring_arcs(R):
    """R: NV x 3 ring (v=0 at the bottom centre). Returns (arc length from the feather line on SIDE, going up and over), feather index"""
    n = len(R) - 1; R = R[:n]
    if SIDE < 0: R = np.r_[R[:1], R[1:][::-1]]
    d = np.roll(R, -1, 0) - R; t = d / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-9)
    # outward normal in the section plane (y, z): rotate the tangent; sign so that the bottom points down
    nrm = np.c_[np.zeros(n), t[:, 2], -t[:, 1]]
    if nrm[0, 2] > 0: nrm = -nrm
    half = n // 2
    ang = np.degrees(np.arccos(np.clip(-nrm[:half, 2], -1, 1)))          # 0 = facing down (bottom), 90 = facing sideways
    f = int(np.argmax(ang > E('FEATHER', '62')[0]))                      # feather line: bottom has turned into the side (lower angle = panel sits lower, its edge wrapping under as lasting margin)
    seg = np.linalg.norm(d, axis=1); s = np.zeros(n); s[f+1:] = np.cumsum(seg[f:n-1])
    return R, s, f
RINGS = [ring_arcs(G[i]) for i in range(NU)]
x0, x1 = XU.min(), XU.max(); px0, px1 = None, None
def onlast(P):
    """P: (n,3) panel points in mm (x along, y up from the straight edge, z height) -> world mm"""
    out = np.zeros_like(P)
    XO = E('XOFF', '6')[0]                                   # panel laid 1:1 along the last, its end XOFF mm in from the heel
    X = x0 + XO + (P[:, 0] - px0)
    if FLIP: X = x0 + XO + (px1 - P[:, 0])
    for k, (x, y, z) in enumerate(zip(X, P[:, 1], P[:, 2])):
        i = int(np.clip(np.searchsorted(XU, x) - 1, 0, NU - 2)); w = (x - XU[i]) / (XU[i+1] - XU[i] + 1e-9)
        q = []
        for j in (i, i + 1):
            R, s, f = RINGS[j]; m = int(np.clip(np.searchsorted(s, y, 'right') - 1, f, len(s) - 2)); a = (y - s[m]) / (s[m+1] - s[m] + 1e-9)
            q.append(R[m] * (1 - a) + R[m+1] * a)
        p = q[0] * (1 - w) + q[1] * w
        out[k] = p
    return out
def frame_normals(P, W):
    """outward unit normals at panel points P via finite differences of onlast"""
    ex = onlast(P + [.6, 0, 0]) - onlast(P - [.6, 0, 0]); ey = onlast(P + [0, .6, 0]) - onlast(P - [0, .6, 0])
    n = np.cross(ex, ey); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    CEN = G[:, :-1, :].mean(1)                                            # centre of each section
    c = W - np.array([np.interp(W[:, 0], XU, CEN[:, k]) for k in range(3)]).T; c[:, 0] = 0
    sgn = np.sign((n * c).sum(1)); sgn[sgn == 0] = 1
    return n * sgn[:, None]

# ---------- materials ----------
def hexc(h): h = h.lstrip('#'); f = lambda c: c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4; return tuple(f(int(h[i:i+2], 16)/255) for i in (0, 2, 4)) + (1,)
def mat(n, col, rough=.5, coat=0, bump=0, scale=900, bev=0, sheen=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; N = m.node_tree.nodes; Lk = m.node_tree.links; b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = hexc(col); b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = coat; b.inputs['Sheen Weight'].default_value = sheen
    src = None
    if bev: e = N.new('ShaderNodeBevel'); e.samples = 6; e.inputs['Radius'].default_value = bev*K; src = e.outputs[0]
    if bump:
        t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; c = N.new('ShaderNodeTexCoord'); Lk.new(c.outputs['Object'], t.inputs['Vector'])
        p = N.new('ShaderNodeBump'); p.inputs['Strength'].default_value = bump; p.inputs['Distance'].default_value = .002; Lk.new(t.outputs[0], p.inputs['Height'])
        if src: Lk.new(src, p.inputs['Normal'])
        src = p.outputs[0]
    if src: Lk.new(src, b.inputs['Normal'])
    return m
# SIGNAL colourway, the page's COLOURWAY RULE (tools/ss_quarter_cw_render.py): ACTIVE grip bands 4-5, TRANSITION 2-3, HOLD flex, TULLE net
or_ = mat('grip', '#E75A26', .42, coat=.15, bump=.10, bev=.25); mid = mat('mid', '#89462E', .48, bump=.10, bev=.25); gr = mat('flex', '#2E2E30', .55, bump=.12, bev=.22)
tu = mat('tulle', '#37393D', .9, sheen=.4); N = tu.node_tree.nodes; Lk = tu.node_tree.links; tc = N.new('ShaderNodeTexCoord'); vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 95; vo.inputs['Randomness'].default_value = .12
Lk.new(tc.outputs['Object'], vo.inputs['Vector']); cr = N.new('ShaderNodeMath'); cr.operation = 'LESS_THAN'; cr.inputs[1].default_value = .13; Lk.new(vo.outputs[0], cr.inputs[0]); Lk.new(cr.outputs[0], N['Principled BSDF'].inputs['Alpha'])
lastm = mat('last (stand-in)', os.environ.get('LASTCOL', '#B9B4AB'), .62, bump=.03, scale=300)

# ---------- panel from the file ----------
m = r3.File3dm.Read(glob.glob(f'{PDIR}/**/*.3dm', recursive=True)[0]); T = '05 · GRADED ISLANDS::'
outl = [o.Geometry for o in m.Objects if m.Layers[o.Attributes.LayerIndex].FullPath.endswith(T + 'B · helper')][0]
OL = np.array([(outl.Point(i).X, outl.Point(i).Y) for i in range(outl.PointCount)])
px0, px1 = OL[:, 0].min(), OL[:, 0].max(); py0 = OL[:, 1].min()
print('PANEL', px1 - px0, OL[:, 1].max() - py0)
def link(name, V, F, mt, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F); me.update(); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.materials.append(mt)
    if smooth: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(38))
    return ob
want = [(T+'A · result::band 5 high', or_), (T+'A · result::band 4', or_), (T+'A · result::band 3', mid), (T+'A · result::band 2', mid), (T+'A · result::band 1 low', gr), (T+'A · result', gr)]
TUL = .5     # tulle sits 0.5 mm off the last; islands stand on it
B = {}; ISL = {}
for o in m.Objects:
    g = o.Geometry; p = m.Layers[o.Attributes.LayerIndex].FullPath
    if type(g).__name__ != 'Mesh': continue
    for k, (t, mt) in enumerate(want):
        if p.endswith(t):
            V, F = B.setdefault(k, ([], [])); n = len(V); V += [(q.X, q.Y - py0, q.Z) for q in g.Vertices]; ISL.setdefault(k, []).append((n, len(V)))
            for i in range(len(g.Faces)):
                a = g.Faces[i]; F.append([a[0]+n, a[1]+n, a[2]+n] + ([a[3]+n] if a[3] != a[2] else []))
            break
parts = []
for k, (V, F) in B.items():
    P = np.array(V); base = onlast(np.c_[P[:, :2], np.zeros(len(P))]); nr = frame_normals(np.c_[P[:, :2], np.zeros(len(P))], base)
    # each island stands up along ONE normal (its own centre's), so its walls stay parallel and neighbours never lean into each other
    for a, b in ISL[k]: c = nr[a:b].mean(0); nr[a:b] = c / np.linalg.norm(c)
    W = (base + nr * (P[:, 2:3] + TUL)) * K
    parts.append(link(want[k][0], W, F, want[k][1]))
# tulle: the outline filled with a 1.5 mm triangle sheet
OLs = OL - [0, py0]; path = Path(OLs); gx, gy = np.meshgrid(np.arange(px0, px1, 1.5), np.arange(0, OLs[:, 1].max(), 1.5)); Q = np.c_[gx.ravel(), gy.ravel()]
Q = np.r_[Q[path.contains_points(Q, radius=-.4)], OLs]; tri = Delaunay(Q); cen = Q[tri.simplices].mean(1); keep = path.contains_points(cen)
P = np.c_[Q, np.zeros(len(Q))]; base = onlast(P); nr = frame_normals(P, base); W = (base + nr * E('TULNET', '.5')[0]) * K
net = link('tulle', W, [list(s) for s in tri.simplices[keep]], tu); parts.append(net)
# the last (stand-in), as a mesh from the surface grid, capped at both ends
GV = G[:, :-1, :].reshape(-1, 3) * K; nv = NV - 1; F = []
for i in range(NU - 1):
    for j in range(nv): F.append([i*nv + j, i*nv + (j+1) % nv, (i+1)*nv + (j+1) % nv, (i+1)*nv + j])
last = link('last', GV, F, lastm); bpy.context.view_layer.objects.active = last
sub = last.modifiers.new('ws', 'WEIGHTED_NORMAL')
# rest the last on the floor: lowest point at z 0
allz = min(v.co.z for v in last.data.vertices); [setattr(o, 'location', (0, 0, -allz)) for o in parts + [last]]
cx = (x0 + x1) / 2 * K; [setattr(o, 'location', (-cx, 0, -allz)) for o in parts + [last]]

# ---------- set ----------
def area(loc, look, sx, sy, p, col='#FFFFFF', only=None):
    l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = hexc(col)[:3]; o = bpy.data.objects.new('a', l); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if only: c = bpy.data.collections.new('lk'); [c.objects.link(x) for x in only]; o.light_linking.receiver_collection = c
    return o
def sweep(col, yb=2.6, R=1.6):
    Pp = [(y, 0) for y in np.linspace(-9, yb, 6)] + [(yb+R*math.sin(a), R-R*math.cos(a)) for a in np.linspace(0, math.pi/2, 30)][1:] + [(yb+R, z) for z in (4, 12)]
    V = [(x, y, z) for y, z in Pp for x in (-14, 14)]; F = [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(len(Pp)-1)]
    V = [(x, -y*SIDE, z) for x, y, z in V] if SIDE > 0 else V
    me = bpy.data.meshes.new('sw'); me.from_pydata(V, [], F); me.shade_smooth(); me.materials.append(mat('bg', col, .85)); o = bpy.data.objects.new('sw', me); bpy.context.collection.objects.link(o)
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = hexc('#EDE6DA'); w.node_tree.nodes['Background'].inputs['Strength'].default_value = .10; sc.world = w
sweep(os.environ.get('SWEEP', '#C9BBA6'))
ys = SIDE   # the panel is on the +y*SIDE side of the last: camera and key on that side
area(( -1.6, 2.4*ys, 2.2), (0, 0, .4), *E('KS', '1.4,1.1'), E('KEY', '200')[0], '#FFF3E4')
area(( 2.6, 1.8*ys, .9), (0, 0, .4), 1.6, 1.6, E('FILL', '14')[0], '#FFE6D2')
area(( 1.4, -2.0*ys, 2.0), (0, 0, .5), .3, 1.8, E('RIM', '120')[0], '#FFFFFF', parts + [last])
c = bpy.data.cameras.new('c'); c.lens = E('LENS', '60')[0]; co = bpy.data.objects.new('c', c); bpy.context.collection.objects.link(co)
co.location = E('CAM', f'1.2,{3.4*ys},1.5'); co.rotation_euler = (Vector(E('LOOK', '0,0,.45'))-Vector(co.location)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = co
c.dof.use_dof = True; c.dof.aperture_fstop = 11; c.dof.focus_distance = (Vector(E('LOOK', '0,0,.45'))-Vector(co.location)).length
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 8; sc.cycles.transparent_max_bounces = 16; sc.render.resolution_x = RX; sc.render.resolution_y = RY
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = E('EXP', '.15')[0]; sc.render.filepath = OUT
if os.environ.get('BORDER'): b = E('BORDER', '0,1,0,1'); sc.render.use_border = True; sc.render.use_crop_to_border = True; sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = b
if os.environ.get('HIDE'): [setattr(bpy.data.objects[n], 'hide_render', True) for n in os.environ['HIDE'].split(',')]
if os.environ.get('NORENDER'): print('BUILT'); sys.exit()
bpy.ops.render.render(write_still=True); print('DONE', OUT)
