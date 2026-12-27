"""LATTICE TEXTILES · 01 CAMPO PERFORADO as a formed part, v2 host (b142, Dec 27 2026). Tigre Studio.
v2: the headrest is a bevelled solid with flat sides, a rounder back, a back-cover part line with piping;
the seat-back top has its own side profile and a boxing seam with piping. Panel wrap unchanged from v1.
Takes the perforated nappa panel (657 holes), the spacer backing and the 94 stitch segments from Henry's
TIGRE_LAB_01_CAMPO_PERFORADO.3dm (Drive, read only) and wraps them onto a modelled headrest front:
concave across (R 350 mm), convex top to bottom (R 300 mm), with a 4.5 mm foam crown, a 2.2 mm welt
around the insert, graphite nappa surround, chrome posts and a display plinth. Rendered in Blender Cycles.
Every panel vertex keeps its own place on the sample (u = x, v = y); only the base surface changes.
usage: python3 tools/lattice_campo_formed.py LAB01.3dm OUT.png   env W H SPP AZ EL LENS DIST"""
import sys, os, math
import numpy as np, bpy, bmesh, mathutils, rhino3dm
from scipy.interpolate import LinearNDInterpolator
SRC, OUT = sys.argv[1], sys.argv[2]
W = int(os.environ.get('W', 2000)); H = int(os.environ.get('H', 1250)); SPP = int(os.environ.get('SPP', 96))
S = .001                     # mm -> m
RH = float(os.environ.get('RH', 240)); RV = float(os.environ.get('RV', 300))   # front: concave across, convex top to bottom (mm)
BW, BD, BH, BEV = 290., 105., 200., 30.   # headrest body (mm)
TAPER = 0.0  # body narrows towards the bottom
SEATH, POST = 150., 62.   # seat-back top section height, post showing (mm)
ZC = SEATH + POST + BH/2
Y0 = -BD/2                   # front face before shaping
CROWN = float(os.environ.get('CROWN', 6.0)); PROUD = 1.0
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]; return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c] + [1]
def mat(n, col, rough, grain=0, sheen=0, metal=0, coat=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if sheen: b.inputs['Sheen Weight'].default_value = sheen
    if coat: b.inputs['Coat Weight'].default_value = coat
    if grain:
        tc = nt.nodes.new('ShaderNodeTexCoord'); vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 1400
        nt.links.new(tc.outputs['Object'], vo.inputs['Vector']); bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = grain; bp.inputs['Distance'].default_value = .00025
        nt.links.new(vo.outputs['Distance'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
NAPPA = mat('nappa', os.environ.get('NAPPA', '#E8592A'), .5, grain=.3, sheen=.15)
SPACER = mat('spacer', '#1E1F22', .85)
THREAD = mat('thread', '#FFB000', .45, sheen=.5)
SURR = mat('surround', '#2B2C30', .52, grain=.35, sheen=.1)
WELT = mat('welt', '#232427', .45, grain=.2)
CHROME = mat('chrome', '#E6E8EA', .07, metal=1)
CAP = mat('cap', '#141416', .35)
PLINTH = mat('plinth', '#3A3B3F', .32, metal=.85)

def F(x, z):                 # front surface depth (mm), z measured from the headrest centre
    return Y0 - x*x/(2*RH) + z*z/(2*RV)
def nrm(x, z):               # outward unit normal: tangents (1, Fx, 0) x (0, Fz, 1) = (Fx, -1, Fz)
    v = np.stack([-x/RH, -np.ones_like(x), z/RV], -1)
    return v/np.linalg.norm(v, axis=-1, keepdims=True)
def crown(u, v):
    return CROWN*np.clip(1-np.abs(u/100.)**4, 0, 1)*np.clip(1-np.abs(v/65.)**4, 0, 1)
def place(u, v, d):          # sample coords (u across, v up, d off the base surface) -> world mm
    n = nrm(u, v); y = F(u, v); off = (PROUD + crown(u, v) + d)[..., None]
    p = np.stack([u, y, v], -1) + n*off; p[..., 2] += ZC; return p

# ---- panel from the Rhino master
m3 = rhino3dm.File3dm.Read(SRC); L = {'nappa': [], 'back': [], 'thread': []}
for ob in m3.Objects:
    g = ob.Geometry
    if type(g).__name__ != 'Mesh': continue
    nf = len(g.Faces); key = 'nappa' if nf > 100000 else 'back' if nf > 1000 else 'thread'
    V = np.array([(g.Vertices[k].X, g.Vertices[k].Y, g.Vertices[k].Z) for k in range(len(g.Vertices))])
    Fc = [(f[0], f[1], f[2]) if f[2] == f[3] else (f[0], f[1], f[2], f[3]) for f in (g.Faces[k] for k in range(nf))]
    L[key].append((V, Fc))
B = L['back'][0][0]; zb = LinearNDInterpolator(B[:, :2], B[:, 2])
def zbase(xy):
    z = zb(xy); bad = np.isnan(z)
    if bad.any():
        from scipy.interpolate import NearestNDInterpolator; z[bad] = NearestNDInterpolator(B[:, :2], B[:, 2])(xy[bad])
    return z
def mk(name, V, Fc, m, dfix=None, smooth=40, solid=0):
    d = V[:, 2] - zbase(V[:, :2]) if dfix is None else np.full(len(V), dfix)
    P = place(V[:, 0]-100, V[:, 1]-65, d)*S
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in P], [], Fc); me.update()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.data.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    if solid:
        s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = solid*S; s.offset = -1; s.use_even_offset = True
    if smooth:
        bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(smooth)); o.select_set(False)
    return o
V, Fc = L['nappa'][0]; mk('nappa', V, Fc, NAPPA, solid=1.1)
V, Fc = L['back'][0]; mk('spacer', V, Fc, SPACER, dfix=0.0, solid=2.5)
for i, (V, Fc) in enumerate(L['thread']): mk('thread%d' % i, V, Fc, THREAD, smooth=0)

# ---- v2 host (b142): bevelled solids with a real side profile, a back-cover part line and piping
def rbox(name, X, Y, Z, rfront, rback, rside, seam_y, bevel_bottom=True, step=8.):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = mathutils.Vector((v.co.x*X, v.co.y*Y, v.co.z*Z))
    def xedges(sign_y, zs):
        out = []
        for e in bm.edges:
            a, b = e.verts
            if abs(a.co.x - b.co.x) > 1 and all(abs(v.co.y - sign_y*Y/2) < 1e-3 for v in (a, b)) and any(abs(a.co.z - z) < 1e-3 and abs(b.co.z - z) < 1e-3 for z in zs):
                out.append(e)
        return out
    zs = (Z/2, -Z/2) if bevel_bottom else (Z/2,)
    bmesh.ops.bevel(bm, geom=xedges(1, zs), offset=rback, offset_type='OFFSET', segments=18, profile=.5, affect='EDGES', clamp_overlap=True)
    bmesh.ops.bevel(bm, geom=xedges(-1, zs), offset=rfront, offset_type='OFFSET', segments=18, profile=.5, affect='EDGES', clamp_overlap=True)
    sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > math.radians(30)]
    if not bevel_bottom:
        sharp = [e for e in sharp if not all(abs(v.co.z + Z/2) < 1e-3 for v in e.verts)]
    bmesh.ops.bevel(bm, geom=sharp, offset=rside, offset_type='OFFSET', segments=10, profile=.5, affect='EDGES', clamp_overlap=True)
    for ax, n in ((0, X), (1, Y), (2, Z)):
        for t in np.arange(-n/2 + step, n/2 - step/2, step):
            no = [0, 0, 0]; no[ax] = 1; co = [0, 0, 0]; co[ax] = float(t)
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, seam_y, 0), plane_no=(0, 1, 0))
    bm.verts.ensure_lookup_table()
    sv = [v for v in bm.verts if abs(v.co.y - seam_y) < 1e-4]
    sset = set(sv); adj = {v: [e.other_vert(v) for e in v.link_edges if e.other_vert(v) in sset] for v in sv}
    start = min(sv, key=lambda v: (v.co.z, v.co.x)) if not bevel_bottom else max(sv, key=lambda v: v.co.z)
    chain = [start]; prev = None; cur = start
    while True:
        nx = [w for w in adj[cur] if w is not prev and w not in chain[1:]]
        if not nx: break
        prev, cur = cur, nx[0]
        if cur is start: break
        chain.append(cur)
    seam = np.array([tuple(v.co) for v in chain])
    back = [f.calc_center_median().y > seam_y for f in bm.faces]
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    return o, back, seam
def deform(o, fn):
    me = o.data; co = np.array([tuple(v.co) for v in me.vertices]); co = fn(co)
    for v, c in zip(me.vertices, co): v.co = c*S
    for p in me.polygons: p.use_smooth = True
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35)); o.select_set(False)
def piping(name, pts, rad, m, cyclic=True):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = rad*S; cu.bevel_resolution = 6
    sp = cu.splines.new('POLY'); sp.points.add(len(pts)-1)
    for p, c in zip(sp.points, pts): p.co = (*(c*S), 1)
    sp.use_cyclic_u = cyclic; o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o); o.data.materials.append(m); return o
BACKC = mat('backcover', os.environ.get('BACKC', '#1B1C1F'), .62, grain=.5)
SEAT_SIDE = mat('seatside', '#2A2B2F', .58, grain=.25)
SEAM_Y = BD/2 - float(os.environ.get('BACKD', 38))
body, bback, bseam = rbox('body', BW, BD, BH, 30., 46., 13., SEAM_Y)
def hfield(c):
    x, z = c[:, 0], c[:, 2]; c = c.copy(); wf = np.clip((BD/2 - c[:, 1])/BD, 0, 1)  # top-to-bottom crown fades out towards the back: D-shaped side profile
    c[:, 1] += -x*x/(2*RH) + wf*z*z/(2*RV); c[:, 2] += ZC; return c
deform(body, hfield)
body.data.materials.append(SURR); body.data.materials.append(BACKC)
for p, bk in zip(body.data.polygons, bback): p.material_index = 1 if bk else 0
piping('bodyseam', hfield(bseam), 2.0, WELT)
# ---- welt around the insert
cu = bpy.data.curves.new('welt', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 2.2*S; cu.bevel_resolution = 6
sp = cu.splines.new('POLY'); r = 4.0; pts = []
def rr(t):                   # rounded rectangle 200 x 130 mm, corner radius r, perimeter param t in [0,1)
    a, b = 100-r, 65-r; segs = [2*a, math.pi*r/2, 2*b, math.pi*r/2, 2*a, math.pi*r/2, 2*b, math.pi*r/2]; s = t*sum(segs)
    corners = [(a, -b, -90), (a, b, 0), (-a, b, 90), (-a, -b, 180)]
    lines = [((-a, -65), (a, -65)), ((100, -b), (100, b)), ((a, 65), (-a, 65)), ((-100, b), (-100, -b))]
    for k in range(4):
        if s <= segs[2*k]: (x0, y0), (x1, y1) = lines[k]; f = s/segs[2*k]; return x0+(x1-x0)*f, y0+(y1-y0)*f
        s -= segs[2*k]
        if s <= segs[2*k+1]: cx, cy, a0 = corners[k]; ang = math.radians(a0 + 90*s/segs[2*k+1]); return cx+r*math.cos(ang), cy+r*math.sin(ang)
        s -= segs[2*k+1]
    return lines[0][0]
N = 900; uv = np.array([rr(i/N) for i in range(N)])
P = place(uv[:, 0], uv[:, 1], np.full(N, 0.4))*S
sp.points.add(N-1)
for p, c in zip(sp.points, P): p.co = (*c, 1)
sp.use_cyclic_u = True
wo = bpy.data.objects.new('welt', cu); sc.collection.objects.link(wo); wo.data.materials.append(WELT)
# ---- posts, guide caps, and the top of a seat back (context, modelled for this view)
for xp in (-70, 70):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=7*S, depth=(POST+30)*S, location=(xp*S, 0, (SEATH+POST/2-5)*S)); o = bpy.context.object
    o.data.materials.append(CHROME); bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=13*S, depth=14*S, location=(xp*S, 0, (SEATH+POST-3)*S)); o = bpy.context.object
    o.data.materials.append(CAP); b2 = o.modifiers.new('b', 'BEVEL'); b2.width = 1.5*S; b2.segments = 4; bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=14*S, depth=7*S, location=(xp*S, 0, (SEATH+2.0)*S)); o = bpy.context.object
    o.data.materials.append(CAP); b2 = o.modifiers.new('b', 'BEVEL'); b2.width = 1.2*S; b2.segments = 4; bpy.ops.object.shade_smooth()
SH = SEATH + 120; SEAT_SEAM = -125/2 + 26
st, sback, sseam = rbox('seattop', 480., 125., SH, 46., 46., 22., SEAT_SEAM, bevel_bottom=False, step=10.)
def sfield(c):
    c = c.copy(); x = c[:, 0]; c[:, 2] += SEATH - SH/2; c[:, 1] += -x*x/(2*900) + 10; return c
deform(st, sfield)
SEATF = mat('seatfront', '#27282C', .64, grain=.35)   # rougher than the headrest so the broad top does not flare white
st.data.materials.append(SEATF); st.data.materials.append(SEAT_SIDE)
for p, bk in zip(st.data.polygons, sback): p.material_index = 1 if bk else 0
piping('seatseam', sfield(sseam), 2.2, WELT, cyclic=False)
# ---- studio: floor + cove
R = .45; mesh = bpy.data.meshes.new('cove'); verts = []; faces = []
prof2 = [(-3.0, 0.0), (0.0, 0.0)] + [(R*math.sin(a), R - R*math.cos(a)) for a in np.linspace(0, math.pi/2, 28)][1:] + [(R, 2.0)]
for xx in (-3, 3):
    for (yy, zz) in prof2: verts.append((xx, yy + float(os.environ.get('COVEY', 1.1)), zz))
n2 = len(prof2)
for k in range(n2-1): faces.append((k, k+1, n2+k+1, n2+k))
mesh.from_pydata(verts, [], faces); mesh.update(); cove = bpy.data.objects.new('cove', mesh); sc.collection.objects.link(cove)
for p in mesh.polygons: p.use_smooth = True
cove.data.materials.append(mat('floor', os.environ.get('FLOOR', '#CFCAC0'), .9))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin(os.environ.get('WORLDC', '#D8D3CA')); w.node_tree.nodes['Background'].inputs[1].default_value = float(os.environ.get('WORLD', .25))
ctr = mathutils.Vector((0, 0, ZC*S*.86)); Lm = .3
def area(name, sx, sy, p, loc, col='#FFFFFF', look=None):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = lin(col)[:3]
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.visible_camera = False
    o.location = loc; o.rotation_euler = ((look or ctr) - mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
KLOOK = mathutils.Vector(tuple(float(x) for x in os.environ.get('KLOOK', '0,0,0').split(','))) if os.environ.get('KLOOK') else None
area('key', float(os.environ.get('KSX', .9)), float(os.environ.get('KSY', .6)), float(os.environ.get('KEY', 260)), tuple(float(x) for x in os.environ.get('KPOS', '-.75,-.55,.75').split(',')), '#FFF3E4', KLOOK).data.spread = math.radians(float(os.environ.get('KSPREAD', 180)))
area('rim', float(os.environ.get('RSX', .9)), .25, float(os.environ.get('RIM', 160)), tuple(float(x) for x in os.environ.get('RPOS', '.55,.45,.55').split(',')), '#DDE8FF').data.spread = math.radians(float(os.environ.get('RSPREAD', 180)))
area('fill', .8, .8, float(os.environ.get('FILL', 40)), tuple(float(x) for x in os.environ.get('FPOS', '.8,-.7,.25').split(',')))
if float(os.environ.get('WALL', 0)) > 0:   # soft glow on the cove wall behind the product, light hidden from camera
    area('wall', 1.2, .8, float(os.environ.get('WALL', 0)), tuple(float(x) for x in os.environ.get('WPOS', '-.2,.3,1.0').split(',')), '#E8ECF2', mathutils.Vector(tuple(float(x) for x in os.environ.get('WLOOK', '-.3,1.6,.55').split(','))))
area('top', .6, .2, float(os.environ.get('TOP', 60)), (0, -.15, .9))
cam = bpy.data.cameras.new('c'); co_ = bpy.data.objects.new('c', cam); sc.collection.objects.link(co_); sc.camera = co_
cam.lens = float(os.environ.get('LENS', 85)); cam.clip_start = .001
az = math.radians(float(os.environ.get('AZ', -120))); el = math.radians(float(os.environ.get('EL', 12))); d = float(os.environ.get('DIST', 1.25))
look = mathutils.Vector((float(os.environ.get('LX', 0)), 0, float(os.environ.get('LZ', .15))))
pos = look + mathutils.Vector((math.cos(az)*math.cos(el), math.sin(az)*math.cos(el), math.sin(el)))*d
co_.location = pos; co_.rotation_euler = (look - pos).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 8
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'Standard'
from bpy_extras.object_utils import world_to_camera_view
import json
bpy.context.view_layer.update()
def PJ(p):
    c = world_to_camera_view(sc, co_, mathutils.Vector(p)); return [round(c.x*W, 1), round((1-c.y)*H, 1)]
T0 = L['thread'][0][0]; tm = T0.mean(0)
mk_ = {'1': place(np.array([-78.]), np.array([-46.]), np.array([1.9]))[0], '2': place(np.array([tm[0]-100]), np.array([tm[1]-65]), np.array([2.0]))[0],
       '3': place(np.array([92.]), np.array([20.]), np.array([1.9]))[0], '4': place(np.array([10.]), np.array([65.]), np.array([0.4]))[0]}
hb = hfield(bseam); sb = sfield(sseam)
i5 = np.argmin(np.abs(hb[:, 2] - (ZC + 35)) + 1000*(hb[:, 0] > -BW/2 + 5)); mk_['5'] = hb[i5]
i6 = np.argmin(np.abs(sb[:, 0] + 190) + 1000*(sb[:, 2] < SEATH - 30)); mk_['6'] = sb[i6]
json.dump({k: PJ(v*S) for k, v in mk_.items()}, open(OUT + '.json', 'w'))
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('DONE', OUT)
