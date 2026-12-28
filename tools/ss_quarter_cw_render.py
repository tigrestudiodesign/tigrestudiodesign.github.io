"""SOFT SYSTEMS CMF on the part: the APP-A quarter panel (Henry's APP-A_QUARTER_PANEL.3dm, downloads branch) in the page's three
colourways, with the camera, lights, stand and sweep of the page's quarter-panel render (tools/soft_systems_apps_render.py, branch 'a').
usage: python3.11 tools/ss_quarter_cw_render.py signal|glacier|oxide OUT.png W H SPP DIR   (DIR holds the unzipped a/ folder)
Colour rule (the page's COLOURWAY RULE): ACTIVE on the grip islands (bands 4-5), TRANSITION on bands 2-3 (the CIELAB midpoint
of ACTIVE and HOLD), HOLD on the flex islands, TULLE on the net. Only colour changes between colourways; shapes are the file's meshes.
C_PROJ=1 prints the pixel position of each zone marker (no render).
Page images soft-systems/img/ss_q_<name>.webp: rendered 1500 x 1000 at 128 samples, cropped to (240, 150, 1440, 950), webp q86."""
import bpy, sys, math, glob, os
import numpy as np, rhino3dm as r3
from mathutils import Vector, Matrix
CWN, OUT, RX, RY, SPP, DIR = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]; S = 'a'
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; K = .01   # 1 unit = 100 mm
def hexc(h): h = h.lstrip('#'); f = lambda c: c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4; return tuple(f(int(h[i:i+2], 16)/255) for i in (0, 2, 4)) + (1,)
def mat(n, col, rough=.5, coat=0, bump=0, scale=900, bev=0, sheen=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = hexc(col); b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = coat; b.inputs['Sheen Weight'].default_value = sheen
    src = None
    if bev: e = N.new('ShaderNodeBevel'); e.samples = 6; e.inputs['Radius'].default_value = bev*K; src = e.outputs[0]
    if bump:
        t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; c = N.new('ShaderNodeTexCoord'); L.new(c.outputs['Object'], t.inputs['Vector'])
        p = N.new('ShaderNodeBump'); p.inputs['Strength'].default_value = bump; p.inputs['Distance'].default_value = .002; L.new(t.outputs[0], p.inputs['Height'])
        if src: L.new(src, p.inputs['Normal'])
        src = p.outputs[0]
    if src: L.new(src, b.inputs['Normal'])
    return m
def load(want):
    """want: [(layer text, material)], first match wins; returns objects in mm, in file coordinates"""
    f = glob.glob(f'{DIR}/{S}/**/*.3dm', recursive=True)[0]; m = r3.File3dm.Read(f); B = {}
    for o in m.Objects:
        g = o.Geometry; p = m.Layers[o.Attributes.LayerIndex].FullPath
        if type(g).__name__ != 'Mesh': continue
        for k, (t, mt) in enumerate(want):
            if p.endswith(t):
                v = [(q.X, q.Y, q.Z) for q in g.Vertices]; V, F = B.setdefault(k, ([], [])); n = len(V); V += v
                for i in range(len(g.Faces)):
                    a = g.Faces[i]; F.append([a[0]+n, a[1]+n, a[2]+n] + ([a[3]+n] if a[3] != a[2] else []))
                break
    out = []
    for k, (V, F) in B.items():
        me = bpy.data.meshes.new(want[k][0]); me.from_pydata(V, [], F); me.update(); ob = bpy.data.objects.new(want[k][0], me); bpy.context.collection.objects.link(ob)
        import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-3); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        me.materials.append(want[k][1]); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(38)); out.append(ob)
    return out
def place(obs, M):
    for o in obs: o.matrix_world = M
def area(loc, look, sx, sy, p, col='#FFFFFF', only=None):
    l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = hexc(col)[:3]; o = bpy.data.objects.new('a', l); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if only: c = bpy.data.collections.new('lk'); [c.objects.link(x) for x in only]; o.light_linking.receiver_collection = c
    return o
def cam(loc, look, lens, f=None, focus=None):
    c = bpy.data.cameras.new('c'); c.lens = lens; o = bpy.data.objects.new('c', c); bpy.context.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = o
    if f: c.dof.use_dof = True; c.dof.aperture_fstop = f; c.dof.focus_distance = (Vector(focus or look)-Vector(loc)).length
def sweep(col, yb=2.6, R=1.6):
    P = [(y, 0) for y in np.linspace(-9, yb, 6)] + [(yb+R*math.sin(a), R-R*math.cos(a)) for a in np.linspace(0, math.pi/2, 30)][1:] + [(yb+R, z) for z in (4, 12)]
    V = [(x, y, z) for y, z in P for x in (-14, 14)]; F = [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(len(P)-1)]
    me = bpy.data.meshes.new('sw'); me.from_pydata(V, [], F); me.shade_smooth(); me.materials.append(mat('bg', col, .85)); o = bpy.data.objects.new('sw', me); bpy.context.collection.objects.link(o)
CW = {
    'signal':  dict(active='#E75A26', trans='#89462E', hold='#2E2E30', tulle='#37393D'),
    'glacier': dict(active='#86B4C6', trans='#596D77', hold='#2E2E30', tulle='#37393D'),
    'oxide':   dict(active='#9C4A2C', trans='#C18E75', hold='#DCD4C4', tulle='#D6CFC0'),
}[CWN]
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = hexc('#EDE6DA'); w.node_tree.nodes['Background'].inputs['Strength'].default_value = .10; sc.world = w
# finish targets (page CMF): grip TPU satin ~12 GU, transition/flex matte ~6 GU, polyester tulle matte with sheen
or_ = mat('grip', CW['active'], .52, coat=.0, bump=.10, bev=.25); mid = mat('mid', CW['trans'], .6, bump=.10, bev=.25); gr = mat('flex', CW['hold'], .64, bump=.12, bev=.22)
tu = mat('tulle', CW['tulle'], .9, sheen=.4); N = tu.node_tree.nodes; L = tu.node_tree.links; tc = N.new('ShaderNodeTexCoord'); vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = .95; vo.inputs['Randomness'].default_value = .12
L.new(tc.outputs['Object'], vo.inputs['Vector']); cr = N.new('ShaderNodeMath'); cr.operation = 'LESS_THAN'; cr.inputs[1].default_value = .13; L.new(vo.outputs[0], cr.inputs[0]); L.new(cr.outputs[0], N['Principled BSDF'].inputs['Alpha'])
T = '06 · ON THE FOOT + CARD::'
obs = load([(T+'A · result::band 5 high', or_), (T+'A · result::band 4', or_), (T+'A · result::band 3', mid), (T+'A · result::band 2', mid), (T+'A · result::band 1 low', gr), (T+'A · result', gr), (T+'B · helper', tu)])
M = Matrix.Translation((0, 0, .02)) @ Matrix.Rotation(math.radians(-10), 4, 'Z') @ Matrix.Rotation(math.radians(82), 4, 'X') @ Matrix.Scale(K, 4) @ Matrix.Translation((-1675, -6.2, 0)); place(obs, M)
pt = mat('stand', '#CDBFA9', .6); bpy.ops.mesh.primitive_cube_add(size=1, location=(0, .10, .0175)); b = bpy.context.object; b.scale = (1.7, .12, .035); b.rotation_euler[2] = math.radians(-10); b.data.materials.append(pt); bv = b.modifiers.new('b', 'BEVEL'); bv.width = .012; bv.segments = 4
sweep('#C9BBA6'); area((-2.4, -2.6, 2.7), (0, 0, .5), 1.1, .9, 185, '#FFF3E4'); area((2.8, -1.9, 1.0), (0, 0, .5), 1.6, 1.6, 22, '#FFE6D2'); area((1.6, 2.0, 2.2), (0, 0, .6), .3, 1.8, 120, '#FFFFFF', obs); area((-1.2, 1.9, 1.5), (0, 0, .5), .3, 1.4, 60, '#FFE2C8', obs)
cam((1.75, -4.1, 1.55), (.02, 0, .47), 56, 11, (.1, -.05, .5))
sc.render.resolution_x = RX; sc.render.resolution_y = RY
if os.environ.get('C_PROJ'):
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    for o in obs:
        v = np.array([(o.matrix_world @ x.co)[:] for x in o.data.vertices]); c = Vector(v[len(v)//2])
        p = world_to_camera_view(sc, sc.camera, c); print('PROJ', o.name, round(p.x*RX), round((1-p.y)*RY))
    sys.exit(0)
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 8; sc.cycles.transparent_max_bounces = 16
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(os.environ.get('EXP', '.15')); sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('DONE', OUT)
