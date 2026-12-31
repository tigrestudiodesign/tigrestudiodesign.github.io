"""SOFT SYSTEMS · APP-B shoulder cap V2 (b236, Dec 31 2026): the same draped SS01 mesh from APP-B_SHOULDER_CAP.3dm
(layer 04 · DRAPED, untouched) on the same dome shell, now with a LOW clamp bezel (an 8 mm ring at the rim, six M3 button screws),
a short tapered collar and a mounting flange, fitted to the side of a plain grey stand-in torso with a stand-in upper arm hanging
below the cap (stand-ins are not part of the design). The cap axis points sideways, as on a robot. V1 = ss_shoulder_cap_render.py.
usage: python3.11 ss_shoulder_cap_v2.py OUT.png W H SPP DIR   (DIR holds the unzipped b/ folder)   env CLAY=1 for a clay pass"""

import bpy, sys, math, glob, os, bmesh
import numpy as np, rhino3dm as r3
from mathutils import Vector, Matrix
OUT, RX, RY, SPP, DIR = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
CLAY = os.environ.get('CLAY') == '1'
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; K = .01   # 1 unit = 100 mm
def hexc(h): h = h.lstrip('#'); f = lambda c: c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4; return tuple(f(int(h[i:i+2], 16)/255) for i in (0, 2, 4)) + (1,)
def mat(n, col, rough=.5, coat=0, bump=0, scale=900, metal=0, spec=.5):
    if CLAY: col, coat, metal = '#D8D4CC', 0, 0
    m = bpy.data.materials.new(n); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = hexc(col); b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = coat
    b.inputs['Metallic'].default_value = metal; b.inputs['Specular IOR Level'].default_value = spec
    if bump:
        t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; c = N.new('ShaderNodeTexCoord'); L.new(c.outputs['Object'], t.inputs['Vector'])
        p = N.new('ShaderNodeBump'); p.inputs['Strength'].default_value = bump; p.inputs['Distance'].default_value = .002; L.new(t.outputs[0], p.inputs['Height']); L.new(p.outputs[0], b.inputs['Normal'])
    return m
f = glob.glob(f'{DIR}/b/**/*.3dm', recursive=True)[0]; m3 = r3.File3dm.Read(f)
def load(layer, mt, name):
    V, F = [], []
    for o in m3.Objects:
        g = o.Geometry
        if type(g).__name__ != 'Mesh' or not m3.Layers[o.Attributes.LayerIndex].FullPath.endswith(layer): continue
        n = len(V); V += [(q.X, q.Y, q.Z) for q in g.Vertices]
        for i in range(len(g.Faces)):
            a = g.Faces[i]; F.append([a[0]+n, a[1]+n, a[2]+n] + ([a[3]+n] if a[3] != a[2] else []))
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update(); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-3); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.materials.append(mt); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(38)); return ob
O, G = '#FF4A12', '#2A2C30'
ring = mat('ring', O, .40, coat=.15, bump=.10); stap = mat('staple', G, .55, bump=.12)
T = '04 · DRAPED::'
mesh = [load(T+'A · result', ring, 'rings'), load(T+'B · helper', stap, 'staples')]
rv = np.array([v.co for v in mesh[0].data.vertices]); A_ = np.c_[2*rv, np.ones(len(rv))]; sol = np.linalg.lstsq(A_, (rv**2).sum(1), rcond=None)[0]
ctr = Vector(sol[:3]); Rf = math.sqrt(sol[3]+sum(c*c for c in sol[:3])); rin = min((Vector(p)-ctr).length for p in rv); rout = max((Vector(p)-ctr).length for p in rv)
ang = max(math.degrees(math.acos(max(-1, min(1, (Vector(p)-ctr).normalized().z)))) for p in rv); print('FIT', ctr, Rf, rin, rout, ang)
# ---- added parts, built in mm around the drape's sphere centre (axis = +z), then moved with the mesh ----
def pol(th, rho): return (rho*math.sin(math.radians(th)), rho*math.cos(math.radians(th)))
def lathe(name, prof, mt, bev=.5, seg=256):
    """prof: closed list of (r, z) in mm, counter-clockwise; revolved about z"""
    V, F = [], []; n = len(prof)
    for k in range(seg):
        a = 2*math.pi*k/seg; V += [(r*math.cos(a), r*math.sin(a), z) for r, z in prof]
    for k in range(seg):
        k2 = (k+1) % seg
        for i in range(n): i2 = (i+1) % n; F.append((k*n+i, k*n+i2, k2*n+i2, k2*n+i))
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update(); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.materials.append(mt); me.shade_smooth()
    if bev: b = ob.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 4; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(30); b.use_clamp_overlap = True; b.harden_normals = True
    return ob
RS = rin - .05                        # shell outer radius: the rings' inner faces rest on it
TH_LIP0, TH_LIP1, TH_END = ang - 6.5, ang + 1.6, ang + 4.0
RL0, RL1 = rout + .8, rout + 3.6      # lip underside clears the outer ring row by 0.8 mm
arc = lambda t0, t1, rho, n=24: [pol(t0+(t1-t0)*i/n, rho) for i in range(n+1)]
shell_p = [(0, RS)] + arc(0, TH_END, RS, 64)[1:] + arc(TH_END, 0, RS-2.5, 64)[:-1] + [(0, RS-2.5)]
ZC = pol(TH_END, RL1)[1]; RWALL = pol(TH_END, RL1)[0] + 1.0; BAND = float(os.environ.get('BAND', '8')); ZB = ZC - BAND
under = arc(TH_LIP0, TH_LIP1, RL0, 10)
bez_p = [pol(TH_LIP1, RS+.1), pol(TH_END, RS+.1), (RWALL-4.0, ZB), (RWALL, ZB), (RWALL, ZC)] + arc(TH_END, TH_LIP0, RL1, 16) + under
sh = mat('shell', '#E9E4DA', .36, coat=.2, bump=.03, scale=500)
bz = mat('bezel', os.environ.get('BEZCOL', '#3B3D42'), .48, bump=.18, scale=1400, spec=.35)        # PA12 MJF bead texture (graphite by default)
hs = mat('housing', '#E9E4DA', .40, coat=.15, bump=.03, scale=500)
sa = mat('stand-in', '#9C968C', .75, spec=.3)
mtl = mat('screw', '#8E8A84', .32, metal=1)
shell = lathe('shell', shell_p, sh, .6)
bez = lathe('bezel', bez_p, bz, .5)
GAP = .7
Z1 = ZB - GAP; Z2 = Z1 - float(os.environ.get('COL', '7')); ZF = Z2 - 3          # short collar tapering 3 mm, 3 mm flange; torso face at ZF
TAP = float(os.environ.get('TAP', '12'))
hous = lathe('collar', [(0, Z1)] + [(RWALL - TAP*t*t, Z1 - (Z1-Z2)*t) for t in np.linspace(0, 1, 14)] + [(0, Z2)], hs, 1.0)   # bell-shaped collar, tapering TAP mm into the torso
flange = lathe('flange', [(0, Z2), (RWALL-TAP+float(os.environ.get('FL', '4')), Z2), (RWALL-TAP+float(os.environ.get('FL', '4')), ZF), (0, ZF)], bz if os.environ.get('FLBZ') == '1' else hs, .8)
def box(name, x0, x1, y0, y1, z0, z1, mt, bev):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.name = name
    o.scale = ((x1-x0), (y1-y0), (z1-z0)); o.location = ((x0+x1)/2, (y0+y1)/2, (z0+z1)/2); bpy.ops.object.transform_apply(scale=True, location=True)
    b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 6; o.data.materials.append(mt); bpy.ops.object.shade_smooth(); return o
HW = float(os.environ.get('HW', '400'))                   # cap centre height above the floor, mm
torso = box('torso stand-in', -HW, float(os.environ.get('TTOP', '110')), -125, 125, ZF-float(os.environ.get('TD', '220')), ZF, sa, 14)
# upper arm stand-in: hangs along local -x (world down) just under the cap rim, outboard of the torso
ZA = ZF + 6 + 34; AR0, AR1, AX0, AX1 = 34, 30, -(RWALL + 3) - 34, -(RWALL + 3) - 300
prof = [(0, AX1)] + [(AR1, AX1)] + [(AR0, AX0 - AR0*.0)] + [(AR0*math.cos(t), AX0 + AR0*math.sin(t)) for t in np.linspace(0, math.pi/2, 12)][1:]
arm = lathe('arm stand-in', prof, sa, 0)
arm.matrix_world = Matrix.Translation((0, 0, ZA)) @ Matrix.Rotation(math.radians(90), 4, 'Y')   # lathe axis z -> local x (arm hangs along -x)
screws = []
for k in range(6):
    a = 2*math.pi*k/6 + math.pi/6; zc = (ZB+ZC)/2 - .5
    bpy.ops.mesh.primitive_cylinder_add(radius=2.6, depth=1.4, vertices=48, location=(0, 0, 0)); s = bpy.context.object
    bv = s.modifiers.new('b', 'BEVEL'); bv.width = .5; bv.segments = 3
    s.data.materials.append(mtl); bpy.ops.object.shade_smooth()
    hx = bpy.data.meshes.new('hex'); r_ = .95; hv = [(r_*math.cos(i*math.pi/3), r_*math.sin(i*math.pi/3), z) for z in (.71, .15) for i in range(6)]
    hf = [(i, (i+1) % 6, 6+(i+1) % 6, 6+i) for i in range(6)] + [tuple(range(5, -1, -1))]; hx.from_pydata(hv, [], hf); ho = bpy.data.objects.new('hex', hx); bpy.context.collection.objects.link(ho)
    hm = bpy.data.materials.new('hole'); hm.use_nodes = True; hm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.01, .01, .01, 1); hx.materials.append(hm)
    for o_ in (s, ho):
        o_.matrix_world = Matrix.Translation((RWALL*math.cos(a), RWALL*math.sin(a), zc)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(math.radians(90), 4, 'Y') @ Matrix.Translation((0, 0, .35))
    screws += [s, ho]
added = [shell, bez, hous, flange, torso, arm] + screws
# local +z (cap axis) -> world -x via Ry(-90); local +x -> world +z (up). Then yaw toward the camera.
YAW = float(os.environ.get('YAW', '38'))
MA = Matrix.Translation((0, 0, HW*K)) @ Matrix.Rotation(math.radians(YAW), 4, 'Z') @ Matrix.Rotation(math.radians(-90), 4, 'Y') @ Matrix.Scale(K, 4)
for o in added: o.matrix_world = MA @ o.matrix_world
for o in mesh: o.matrix_world = MA @ Matrix.Translation(-ctr)
prod = mesh + [shell, bez, hous, flange] + screws
def area(loc, look, sx, sy, p, col='#FFFFFF', only=None):
    l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = hexc(col)[:3]; o = bpy.data.objects.new('a', l); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if only: c = bpy.data.collections.new('lk'); [c.objects.link(x) for x in only]; o.light_linking.receiver_collection = c
    return o
def sweep(col, yb=3.2, R=2):
    P = [(y, 0) for y in np.linspace(-9, yb, 6)] + [(yb+R*math.sin(a), R-R*math.cos(a)) for a in np.linspace(0, math.pi/2, 30)][1:] + [(yb+R, z) for z in (4, 12)]
    V = [(x, y, z) for y, z in P for x in (-14, 14)]; F = [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(len(P)-1)]
    me = bpy.data.meshes.new('sw'); me.from_pydata(V, [], F); me.shade_smooth(); me.materials.append(mat('bg', col, .9, spec=.15)); o = bpy.data.objects.new('sw', me); bpy.context.collection.objects.link(o); return o
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = hexc('#EDE6DA'); w.node_tree.nodes['Background'].inputs['Strength'].default_value = .08; sc.world = w
sw = sweep('#C3B5A0')
CC = MA @ Vector((0, 0, 0)); AXW = (MA.to_3x3() @ Vector((0, 0, 1))).normalized(); ZT = CC.z
E_ = lambda k, d: float(os.environ.get(k, d))
def rel(x, y, z): return tuple(CC + Vector((x, y, z)))
FACE = CC + AXW*RS*K
area(rel(E_('KX', '-2.4'), E_('KY', '-1.0'), E_('KZ', '2.0')), tuple(FACE), 1.4, 1.1, E_('KEY', '300'), '#FFF3E4', prod if os.environ.get('KLINK') == '1' else None)     # key, large and soft, camera left, high
area(rel(-1.0, -4.0, 2.6), tuple(CC + Vector((.4, 0, -.8))), 3.0, 2.0, E_('AMB', '120'), '#FFF6EC', [torso, arm, sw])   # soft top-front light for the stand-ins
area(rel(2.4, -3.2, -.2), tuple(CC), 2.0, 2.0, E_('FILL', '22'), '#FFE6D2')                                          # fill
area(rel(E_('RX_', '1.2'), E_('RY_', '2.2'), E_('RZ_', '1.4')), tuple(CC), .5, 2.0, E_('RIM', '150'), '#FFFFFF', prod) # rim, product only
area((0, 3.0, ZT-1.5), (0, 5, ZT-1.5), 3, 2, E_('POOL', '60'), '#FFF0E0', [sw])                                         # backdrop pool, sweep only
c = bpy.data.cameras.new('c'); c.lens = E_('LENS', '62'); co = bpy.data.objects.new('c', c); bpy.context.collection.objects.link(co)
LOOK = Vector(rel(E_('LX', '-.35'), E_('LY', '-.2'), E_('LZ', '-.75'))); co.location = Vector(rel(E_('CX', '-3.0'), E_('CY', '-4.8'), E_('CZ', '1.1')))
co.rotation_euler = (LOOK-co.location).to_track_quat('-Z', 'Y').to_euler(); sc.camera = co
c.dof.use_dof = True; c.dof.aperture_fstop = 11; c.dof.focus_distance = (FACE-co.location).length
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 8; sc.render.resolution_x = RX; sc.render.resolution_y = RY
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(os.environ.get('EXP', '.15'))
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('DONE', OUT)
