"""LATTICE TEXTILES form close-up, rebuilt from Henry's Rhino master TIGRE_LAB_07_LATTICE_GRADIENTE.3dm (Drive): 3,456 strut meshes
(hexagonal prisms) are read with rhino3dm, each becomes a 32-sided round tube on its own axis and radius, every node gets a ball of
1.15 x the largest strut radius meeting there (a modelled node fillet), and the base plate mesh is used as is. SIGNAL colours from the
CMF glb, interpolated by strut radius. Blender Cycles; light set-up as tools/film/lt07_lattice_film.py.
usage: python3 tools/lt07_form_macro.py LAB07.3dm OUT.png   env M_VIEW (side|macro) M_W M_H M_SPP M_LENS M_FSTOP M_CX.. M_TX.."""
import sys, os, math, collections
import numpy as np, rhino3dm, bpy, bmesh, mathutils
SRC, OUT = sys.argv[1], sys.argv[2]
E = lambda k, d: float(os.environ.get('M_' + k, d))
S_ = 0.00075527                      # same frame as the CMF glb export (181.4 mm plate)
def T(p): return mathutils.Vector((-.3127 + S_ * (p[0] + .09), S_ * (p[1] - 45), S_ * (p[2] + 1.2)))
m = rhino3dm.File3dm.Read(SRC); struts = []; plate = None
for o in m.Objects:
    g = o.Geometry; v = np.array([[p.X, p.Y, p.Z] for p in g.Vertices])
    if len(v) != 14: plate = g; continue
    c = v.mean(0); _, _, vt = np.linalg.svd(v - c); ax = vt[0]; t = (v - c) @ ax
    r = np.linalg.norm((v - c) - np.outer(t, ax), axis=1); e = v[r < 1e-3]
    struts.append((e[0], e[1], r.max() * math.cos(math.pi / 6) * 0.5 + r.max() * 0.5))   # mean of the hexagon apothem and corner radius
R = np.array([s[2] for s in struts]); rmin, rmax = R.min(), R.max()
import time; print(time.time(), flush=True); print('struts', len(struts), 'radius mm', round(rmin, 3), round(rmax, 3))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]; return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c] + [1]
ZC = [(1.0, .102, .012), (1.0, .184, .008), (1.0, .267, .004), (1.0, .349, 0.0), (1.0, .435, 0.0)]   # SIGNAL_CORD 000..100 from the glb
NB = 10; mats = []
for i in range(NB):
    f = i / (NB - 1) * 4; a = int(min(3, f)); w = f - a
    col = [ZC[a][j] * (1 - w) + ZC[a + 1][j] * w for j in range(3)]
    mt = bpy.data.materials.new('cord%d' % i); mt.use_nodes = True; b = mt.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = col + [1]; b.inputs['Roughness'].default_value = .32
    mats.append(mt)
NS = 24
node_r = collections.defaultdict(float)
for p0, p1, r in struts:
    for p in (p0, p1): k = tuple(np.round(p, 2)); node_r[k] = max(node_r[k], r)
V = []; F = []; MI = []
ang = np.linspace(0, 2 * math.pi, NS, endpoint=False); cs, sn = np.cos(ang), np.sin(ang)
def tube(a, b_, rr, mi):
    d = b_ - a; z = d / np.linalg.norm(d); x = np.cross(z, [0, 0, 1.0]) if abs(z[2]) < .9 else np.cross(z, [1.0, 0, 0]); x /= np.linalg.norm(x); y = np.cross(z, x)
    ring = rr * (np.outer(cs, x) + np.outer(sn, y)); base = len(V)
    V.extend(list(a + ring)); V.extend(list(b_ + ring))
    for i in range(NS):
        j = (i + 1) % NS; F.append((base + i, base + j, base + NS + j, base + NS + i)); MI.append(mi)
UV_U, UV_V = 24, 12
def ball(c, rr, mi):
    base = len(V); V.append(c + [0, 0, rr])
    for i in range(1, UV_V):
        th = math.pi * i / UV_V
        for j in range(UV_U):
            ph = 2 * math.pi * j / UV_U; V.append(c + rr * np.array([math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)]))
    V.append(c + [0, 0, -rr]); bot = len(V) - 1
    for j in range(UV_U):
        jj = (j + 1) % UV_U; F.append((base, base + 1 + j, base + 1 + jj)); MI.append(mi)
    for i in range(UV_V - 2):
        r0 = base + 1 + i * UV_U; r1 = r0 + UV_U
        for j in range(UV_U):
            jj = (j + 1) % UV_U; F.append((r0 + j, r1 + j, r1 + jj, r0 + jj)); MI.append(mi)
    r0 = base + 1 + (UV_V - 2) * UV_U
    for j in range(UV_U):
        jj = (j + 1) % UV_U; F.append((r0 + j, bot, r0 + jj)); MI.append(mi)
idx = lambda r: int(round((rmax - r) / (rmax - rmin) * (NB - 1)))
for p0, p1, r in struts: tube(np.array(T(p0)), np.array(T(p1)), r * S_, idx(r))
for k, r in node_r.items(): ball(np.array(T(k)), r * S_ * 1.15, idx(r))
print('built', len(V), len(F), time.time(), flush=True)
me = bpy.data.meshes.new('lattice'); me.from_pydata([tuple(v) for v in V], [], F); me.update()
me.polygons.foreach_set('material_index', MI); me.polygons.foreach_set('use_smooth', [True] * len(F))
ob = bpy.data.objects.new('lattice', me); sc.collection.objects.link(ob)
for mt in mats: me.materials.append(mt)
pm = bpy.data.meshes.new('plate'); pv = [T((p.X, p.Y, p.Z)) for p in plate.Vertices]
pf = [tuple(f[:3]) if f[2] == f[3] else tuple(f) for f in [plate.Faces[i] for i in range(plate.Faces.Count)]]
pm.from_pydata(pv, [], pf); pm.update(); po = bpy.data.objects.new('plate', pm); sc.collection.objects.link(po)
gm = bpy.data.materials.new('graphite'); gm.use_nodes = True; b = gm.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.027, .027, .031, 1); b.inputs['Roughness'].default_value = .82
pm.materials.append(gm)
for p in pm.polygons: p.use_smooth = False
objs = [ob, po]
bb = [o.matrix_world @ mathutils.Vector(v) for o in objs for v in o.bound_box]
lo = mathutils.Vector([min(p[i] for p in bb) for i in range(3)]); hi = mathutils.Vector([max(p[i] for p in bb) for i in range(3)]); ctr = (lo + hi) / 2
L = max(hi.x - lo.x, hi.y - lo.y)
bpy.ops.mesh.primitive_plane_add(size=L*40, location=(ctr.x, ctr.y, lo.z - .0002)); fl = bpy.context.object
fm = bpy.data.materials.new('floor'); fm.use_nodes = True; b = fm.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = lin('#BDB6A9'); b.inputs['Roughness'].default_value = .85
fl.data.materials.append(fm)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('#CFC9BD'); w.node_tree.nodes['Background'].inputs[1].default_value = E('WORLD', .2)
k = L
def strip(loc, look, sx, sy, p, col='#FFFFFF'):
    l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p * k * k; l.color = lin(col)[:3]
    o = bpy.data.objects.new('l', l); sc.collection.objects.link(o); o.location = loc; o.visible_camera = False
    o.rotation_euler = (mathutils.Vector(look) - mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
strip((ctr.x - .2*k, ctr.y - 1.4*k, ctr.z + 1.1*k), ctr, 2.2*k, .25*k, E('KEY', 22), '#FFF4E6')
strip((ctr.x + .3*k, ctr.y + 1.6*k, ctr.z + .7*k), ctr, 2.0*k, .2*k, E('RIM', 18), '#DCE8FF')
strip((ctr.x + 1.2*k, ctr.y - .8*k, ctr.z + 1.6*k), ctr, 1.2*k, 1.2*k, E('FILL', 4))
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
cam.lens = E('LENS', 100); cam.clip_start = .001
tgt = mathutils.Vector((E('TX', -.21), E('TY', -.033), E('TZ', .005))); pos = mathutils.Vector((E('CX', -.17), E('CY', -.12), E('CZ', .05)))
co.location = pos; co.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler()
cam.dof.use_dof = True; cam.dof.aperture_fstop = E('FSTOP', 40); cam.dof.focus_distance = (tgt - pos).length
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(E('SPP', 48)); sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = int(E('W', 1920)), int(E('H', 1200)); sc.view_settings.view_transform = 'Standard'
if os.environ.get('M_PROJ'):
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    for tok in os.environ['M_PROJ'].split(';'):
        x, y, z = [float(t) for t in tok.split(',')]; v = world_to_camera_view(sc, co, T((x, y, z)))
        print('PROJ', tok, round(v.x * sc.render.resolution_x), round((1 - v.y) * sc.render.resolution_y))
    if os.environ.get('M_NORENDER'): sys.exit(0)
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('DONE')
