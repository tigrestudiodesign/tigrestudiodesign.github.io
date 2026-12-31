"""SOFT SYSTEMS · APP-B shoulder cap as a part: the draped SS01 mesh from APP-B_SHOULDER_CAP.3dm (layer 04 · DRAPED, untouched)
on a designed hard cap: dome shell (sphere R 88 under the rings, to 50 deg), a separate clamp bezel whose lip covers the outer ring row,
six M3 button screws, a split line to the joint housing, and a plain stand-in arm below (not part of the design).
usage: python3.11 ss_shoulder_cap_render.py OUT.png W H SPP DIR   (DIR holds the unzipped b/ folder)"""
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
ZC = pol(TH_END, RL1)[1]; RWALL = pol(TH_END, RL1)[0] + 1.0; ZB = ZC - 17
under = arc(TH_LIP0, TH_LIP1, RL0, 10)               # lip underside, from the outer edge in
bez_p = [pol(TH_LIP1, RS+.1), pol(TH_END, RS+.1), (RWALL-5.5, ZB), (RWALL, ZB), (RWALL, ZC)] + arc(TH_END, TH_LIP0, RL1, 16) + under
sh = mat('shell', '#E9E4DA', .36, coat=.2, bump=.03, scale=500)
bz = mat('bezel', '#3B3D42', .48, bump=.18, scale=1400, spec=.35)        # PA12 MJF, dyed graphite, bead texture
hs = mat('housing', '#E9E4DA', .40, coat=.15, bump=.03, scale=500)
sa = mat('stand-in', '#9C968C', .75, spec=.3)
mtl = mat('screw', '#8E8A84', .32, metal=1)
shell = lathe('shell', shell_p, sh, .6)
bez = lathe('bezel', bez_p, bz, .5)
GAP = .7
hous = lathe('housing', [(0, ZB-GAP), (RWALL, ZB-GAP), (RWALL, ZB-GAP-24), (RWALL-6, ZB-GAP-30), (0, ZB-GAP-30)], hs, 1.2)
ZH = ZB-GAP-30
arm = lathe('arm stand-in', [(0, ZH-.2), (34, ZH-.2), (34, ZH-70), (0, ZH-70)], sa, 2.0)
base = lathe("base stand-in", [(0, ZH-70), (66, ZH-70), (66, ZH-80), (0, ZH-80)], sa, 2.0)
screws = []
for k in range(6):
    a = 2*math.pi*k/6 + math.pi/6; zc = (ZB+ZC)/2 - 1
    bpy.ops.mesh.primitive_cylinder_add(radius=2.8, depth=1.6, vertices=48, location=(0, 0, 0)); s = bpy.context.object
    bv = s.modifiers.new('b', 'BEVEL'); bv.width = .55; bv.segments = 3
    s.data.materials.append(mtl); bpy.ops.object.shade_smooth()
    hx = bpy.data.meshes.new('hex'); r_ = 1.0; hv = [(r_*math.cos(i*math.pi/3), r_*math.sin(i*math.pi/3), z) for z in (.81, .2) for i in range(6)]
    hf = [(i, (i+1) % 6, 6+(i+1) % 6, 6+i) for i in range(6)] + [tuple(range(5, -1, -1))]; hx.from_pydata(hv, [], hf); ho = bpy.data.objects.new('hex', hx); bpy.context.collection.objects.link(ho)
    hm = bpy.data.materials.new('hole'); hm.use_nodes = True; hm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.01, .01, .01, 1); hx.materials.append(hm)
    for o_ in (s, ho):
        o_.matrix_world = Matrix.Translation((RWALL*math.cos(a), RWALL*math.sin(a), zc)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(math.radians(90), 4, 'Y') @ Matrix.Translation((0, 0, .4))
    screws += [s, ho]
added = [shell, bez, hous, arm, base] + screws
Z0 = -(ZH-80)*K
MA = Matrix.Translation((0, 0, Z0)) @ Matrix.Rotation(math.radians(20), 4, 'Z') @ Matrix.Scale(K, 4)
for o in added: o.matrix_world = MA @ o.matrix_world
for o in mesh: o.matrix_world = MA @ Matrix.Translation(-ctr)
prod = mesh + [shell, bez, hous]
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
ZT = Z0 + (RS)*K   # cap top height
area((-2.6, -2.2, ZT+2.2), (0, 0, ZT-.5), 1.4, 1.1, float(os.environ.get('KEY', '300')), '#FFF3E4')          # key, large and soft, camera left, high
area((3.2, -2.0, ZT-.2), (0, 0, ZT-.6), 2.0, 2.0, float(os.environ.get('FILL', '22')), '#FFE6D2')              # fill
area((1.9, 2.3, ZT+1.0), (0, 0, ZT-.4), .5, 2.0, float(os.environ.get('RIM', '150')), '#FFFFFF', prod)         # rim, product only
area((0, 3.0, 1.2), (0, 5, 1.2), 3, 2, 60, '#FFF0E0', [sw])                                                  # backdrop pool, sweep only
c = bpy.data.cameras.new('c'); c.lens = 62; co = bpy.data.objects.new('c', c); bpy.context.collection.objects.link(co)
LOOK = Vector((0, 0, float(os.environ.get('LOOKZ', '0.95')))); co.location = Vector((float(os.environ.get('CX', '-1.9')), float(os.environ.get('CY', '-4.6')), float(os.environ.get('CZ', '3.6'))))
co.rotation_euler = (LOOK-co.location).to_track_quat('-Z', 'Y').to_euler(); sc.camera = co
c.dof.use_dof = True; c.dof.aperture_fstop = 11; c.dof.focus_distance = (Vector((0, -.3, ZT-.2))-co.location).length
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 8; sc.render.resolution_x = RX; sc.render.resolution_y = RY
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(os.environ.get('EXP', '.15'))
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('DONE', OUT)
