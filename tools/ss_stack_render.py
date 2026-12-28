"""SOFT SYSTEMS APP-A build stack: the quarter panel's pause-print sandwich pulled apart on one axis, from Henry's
APP-A_QUARTER_PANEL.3dm (downloads branch, soft-systems/files/apps/APP-A_QUARTER_PANEL.zip), step 05 GRADED ISLANDS (flat, as printed).
Layer 1 = every island cut at Z 0.40 mm (printed on the bed), layer 2 = the tulle (the step-05 outline as a sheet), layer 3 = the rest of
each island above Z 0.40 (printed through the tulle). Only the cut and the vertical spacing are added; the shapes are the file's meshes.
SIGNAL colours and the finishes of tools/ss_quarter_cw_render.py.
usage: python3.11 tools/ss_stack_render.py OUT.png W H SPP DIR   (DIR holds the unzipped a/ folder)
C_PROJ=1 prints marker pixel positions and the volume split (no render).
Page image soft-systems/img/ss_stack.webp: rendered 1800 x 1100 at 160 samples, webp q86."""
import bpy, bmesh, sys, math, glob, os
import numpy as np, rhino3dm as r3
from mathutils import Vector
OUT, RX, RY, SPP, DIR = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; K = .01   # 1 unit = 100 mm
ZCUT = .40; GAP = float(os.environ.get('GAP', '55'))   # mm
def hexc(h): h = h.lstrip('#'); f = lambda c: c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4; return tuple(f(int(h[i:i+2], 16)/255) for i in (0, 2, 4)) + (1,)
def mat(n, col, rough=.5, bump=0, scale=900, bev=0, sheen=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = hexc(col); b.inputs['Roughness'].default_value = rough; b.inputs['Sheen Weight'].default_value = sheen
    src = None
    if bev: e = N.new('ShaderNodeBevel'); e.samples = 6; e.inputs['Radius'].default_value = bev*K; src = e.outputs[0]
    if bump:
        t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; c = N.new('ShaderNodeTexCoord'); L.new(c.outputs['Object'], t.inputs['Vector'])
        p = N.new('ShaderNodeBump'); p.inputs['Strength'].default_value = bump; p.inputs['Distance'].default_value = .002; L.new(t.outputs[0], p.inputs['Height'])
        if src: L.new(src, p.inputs['Normal'])
        src = p.outputs[0]
    if src: L.new(src, b.inputs['Normal'])
    return m
or_ = mat('grip', '#E75A26', .52, bump=.10, bev=.25); mid = mat('mid', '#89462E', .6, bump=.10, bev=.25); gr = mat('flex', '#2E2E30', .64, bump=.12, bev=.22)
f3 = glob.glob(f'{DIR}/**/*.3dm', recursive=True)[0]; m3 = r3.File3dm.Read(f3)
T = 'APP-A QUARTER PANEL::05 · GRADED ISLANDS::A · result'
BANDS = [(T+'::band 5 high', or_), (T+'::band 4', or_), (T+'::band 3', mid), (T+'::band 2', mid), (T+'::band 1 low', gr), (T, gr)]
X0 = 1240.0; W = 250.0; H = 107.3   # step-05 cell origin in the file
def bm_of(meshes):
    bm = bmesh.new()
    for g in meshes:
        vs = [bm.verts.new((q.X - X0 - W/2, q.Y - H/2, q.Z)) for q in g.Vertices]
        for i in range(len(g.Faces)):
            a = g.Faces[i]; idx = [a[0], a[1], a[2]] + ([a[3]] if a[3] != a[2] else [])
            try: bm.faces.new([vs[j] for j in idx])
            except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-3); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
groups = {}
for o in m3.Objects:
    g = o.Geometry; p = m3.Layers[o.Attributes.LayerIndex].FullPath
    if type(g).__name__ != 'Mesh': continue
    for k, (t, mt) in enumerate(BANDS):
        if p == t: groups.setdefault(k, []).append(g); break
def half(bm, keep_below):
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    r = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, ZCUT), plane_no=(0, 0, 1), clear_outer=keep_below, clear_inner=not keep_below)
    cut = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
    if cut: bmesh.ops.holes_fill(bm, edges=cut, sides=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def obj(name, bm, mt, z):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mt); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(38))
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); ob.scale = (K, K, K); ob.location = (0, 0, z*K); return ob
vol = {'lo': 0, 'hi': 0}; lo_obs = []; hi_obs = []
for k, gs in groups.items():
    mt = BANDS[k][1]
    a = half(bm_of(gs), True); vol['lo'] += a.calc_volume(signed=False); lo_obs.append(obj(f'lo{k}', a, mt, 0))
    b = half(bm_of(gs), False); vol['hi'] += b.calc_volume(signed=False); hi_obs.append(obj(f'hi{k}', b, mt, 2*GAP - ZCUT))
# tulle: the step-05 outline (B helper polyline) as a 0.12 mm sheet with the tulle net of the CMF render, laid at the pause
pl = [o.Geometry for o in m3.Objects if m3.Layers[o.Attributes.LayerIndex].FullPath == 'APP-A QUARTER PANEL::05 · GRADED ISLANDS::B · helper'][0]
pts = [(pl.Point(i).X - X0 - W/2, pl.Point(i).Y - H/2) for i in range(pl.PointCount)]
if pts[0] == pts[-1]: pts = pts[:-1]
bm = bmesh.new(); vs = [bm.verts.new((x, y, 0)) for x, y in pts]; f = bm.faces.new(vs); bmesh.ops.triangulate(bm, faces=[f])
bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=.12)
tu = mat('tulle', '#37393D', .9, sheen=.4); N = tu.node_tree.nodes; L = tu.node_tree.links; tc = N.new('ShaderNodeTexCoord'); vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'
vo.inputs['Scale'].default_value = .95; vo.inputs['Randomness'].default_value = .12; L.new(tc.outputs['Object'], vo.inputs['Vector'])
cr = N.new('ShaderNodeMath'); cr.operation = 'LESS_THAN'; cr.inputs[1].default_value = .13; L.new(vo.outputs[0], cr.inputs[0]); L.new(cr.outputs[0], N['Principled BSDF'].inputs['Alpha'])
tob = obj('tulle', bm, tu, GAP + .0); tob.data.shade_flat()
# dashed assembly lines at four outline points
lm = mat('line', '#8A8478', .6)
pick = [pts[int(i)] for i in np.linspace(0, len(pts)-1, 5)[:4]]
for x, y in pick:
    for s in range(0, int(2*GAP), 4):
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=.25*K, depth=2.0*K, location=(x*K, y*K, (s+1.5)*K)); bpy.context.object.data.materials.append(lm)
# stage: graded sweep a shade darker than the page, soft side key, low fill, rim linked to the parts
def sweep(col, yb=2.6, R=1.6):
    P = [(y, 0) for y in np.linspace(-9, yb, 6)] + [(yb+R*math.sin(a), R-R*math.cos(a)) for a in np.linspace(0, math.pi/2, 30)][1:] + [(yb+R, z) for z in (4, 12)]
    V = [(x, y, z) for y, z in P for x in (-14, 14)]; F = [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(len(P)-1)]
    me = bpy.data.meshes.new('sw'); me.from_pydata(V, [], F); me.shade_smooth(); me.materials.append(mat('bg', col, .85)); o = bpy.data.objects.new('sw', me); bpy.context.collection.objects.link(o); o.location.z = -.25
def area(loc, look, sx, sy, p, col='#FFFFFF', only=None):
    l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = hexc(col)[:3]; o = bpy.data.objects.new('a', l); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if only: c = bpy.data.collections.new('lk'); [c.objects.link(x) for x in only]; o.light_linking.receiver_collection = c
    return o
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = hexc('#EDE6DA'); w.node_tree.nodes['Background'].inputs['Strength'].default_value = .10; sc.world = w
sweep('#C9BBA6'); parts = lo_obs + hi_obs + [tob]
c0 = (0, 0, GAP*K)
area((-2.6, -2.2, 2.9), c0, 1.3, 1.0, 230, '#FFF3E4'); area((2.9, -1.6, 1.1), c0, 1.6, 1.6, 20, '#FFE6D2'); area((1.4, 2.4, 1.6), c0, .3, 2.0, 140, '#FFFFFF', parts)
cm = bpy.data.cameras.new('c'); cm.lens = 62; co = bpy.data.objects.new('c', cm); bpy.context.collection.objects.link(co); co.location = (2.8, -5.8, 3.3)
look = (0.06, 0.05, GAP*K*.86); co.rotation_euler = (Vector(look)-co.location).to_track_quat('-Z', 'Y').to_euler(); sc.camera = co
cm.dof.use_dof = True; cm.dof.aperture_fstop = 14; cm.dof.focus_distance = (Vector(look)-co.location).length
sc.render.resolution_x = RX; sc.render.resolution_y = RY
if os.environ.get('C_PROJ'):
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    tot = vol['lo'] + vol['hi']; print('VOL mm3 lo', round(vol['lo']), 'hi', round(vol['hi']), 'share below cut', round(100*vol['lo']/tot, 1), '%')
    for nm, z in (('L1', 0), ('L2', GAP), ('L3', 2*GAP)):
        for x, y in ((W/2-6, 0), (-W/2+10, 0), (40, H/2-8)):
            p = world_to_camera_view(sc, co, Vector((x*K, y*K, z*K))); print('PROJ', nm, (x, y), round(100*p.x, 1), round(100*(1-p.y), 1))
    sys.exit(0)
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 8; sc.cycles.transparent_max_bounces = 16
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(os.environ.get('EXP', '.15'))
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('DONE', OUT)
