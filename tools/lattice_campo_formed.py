"""LATTICE TEXTILES · 01 CAMPO PERFORADO as a formed part (Dec 27 2026). Tigre Studio.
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
TAPER = float(os.environ.get('TAPER', .05))  # body narrows towards the bottom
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

# ---- headrest body (surround), same surface field as the insert
bpy.ops.mesh.primitive_cube_add(size=1); body = bpy.context.object; body.name = 'body'
body.scale = (BW*S, BD*S, BH*S); bpy.ops.object.transform_apply(scale=True)
bv = body.modifiers.new('b', 'BEVEL'); bv.width = BEV*S; bv.segments = 10; bv.limit_method = 'NONE'
bpy.ops.object.modifier_apply(modifier='b')
sd = body.modifiers.new('sd', 'SUBSURF'); sd.levels = 2; sd.render_levels = 2; bpy.ops.object.modifier_apply(modifier='sd')
# subdivision pulls the faces in; scale back to the stated size, then shape
me = body.data; co = np.array([v.co for v in me.vertices]); ext = co.max(0) - co.min(0)
co *= np.array([BW, BD, BH])*S/ext
x, z = co[:, 0]/S, co[:, 2]/S
co[:, 0] *= (1 - TAPER) + TAPER*(z/(BH/2))
x = co[:, 0]/S
co[:, 1] += (-x*x/(2*RH) + z*z/(2*RV))*S
co[:, 2] += ZC*S
for v, c in zip(me.vertices, co): v.co = c
for p in me.polygons: p.use_smooth = True
body.data.materials.append(SURR)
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
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=11*S, depth=8*S, location=(xp*S, 0, (SEATH+POST-1)*S)); o = bpy.context.object
    o.data.materials.append(CAP); b2 = o.modifiers.new('b', 'BEVEL'); b2.width = 1.5*S; b2.segments = 4; bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=12*S, depth=5*S, location=(xp*S, 0, (SEATH+1.5)*S)); o = bpy.context.object
    o.data.materials.append(CAP); b2 = o.modifiers.new('b', 'BEVEL'); b2.width = 1.2*S; b2.segments = 4; bpy.ops.object.shade_smooth()
bpy.ops.mesh.primitive_cube_add(size=1); st = bpy.context.object; st.name = 'seattop'
st.scale = (480*S, 125*S, (SEATH+120)*S); bpy.ops.object.transform_apply(scale=True)
b3 = st.modifiers.new('b', 'BEVEL'); b3.width = 45*S; b3.segments = 10; bpy.ops.object.modifier_apply(modifier='b')
s3 = st.modifiers.new('s', 'SUBSURF'); s3.levels = 2; bpy.ops.object.modifier_apply(modifier='s')
me3 = st.data; c3 = np.array([v.co for v in me3.vertices]); e3 = c3.max(0) - c3.min(0); c3 *= np.array([480, 125, SEATH+120])*S/e3
c3[:, 2] += (SEATH - (SEATH+120)/2)*S          # top of the seat back at SEATH, the rest runs out of frame
xx3 = c3[:, 0]/S; c3[:, 1] += (-xx3*xx3/(2*900))*S + 10*S   # seat back wraps a little too
for v, c in zip(me3.vertices, c3): v.co = c
for p_ in me3.polygons: p_.use_smooth = True
st.data.materials.append(SURR)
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
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('#D8D3CA'); w.node_tree.nodes['Background'].inputs[1].default_value = float(os.environ.get('WORLD', .25))
ctr = mathutils.Vector((0, 0, ZC*S*.86)); Lm = .3
def area(name, sx, sy, p, loc, col='#FFFFFF', look=None):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = lin(col)[:3]
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.visible_camera = False
    o.location = loc; o.rotation_euler = ((look or ctr) - mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
area('key', .9, .6, float(os.environ.get('KEY', 260)), (-.75, -.55, .75), '#FFF3E4')
area('rim', .9, .25, float(os.environ.get('RIM', 160)), (.55, .45, .55), '#DDE8FF')
area('fill', .8, .8, float(os.environ.get('FILL', 40)), (.8, -.7, .25))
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
json.dump({k: PJ(v*S) for k, v in mk_.items()}, open(OUT + '.json', 'w'))
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('DONE', OUT)
