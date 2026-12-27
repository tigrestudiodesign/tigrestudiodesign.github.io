"""SOFT SYSTEMS applications, product renders from the meshes in Henry's own Rhino files (APP-A/B/C .3dm, downloads branch).
usage: python3.11 soft_systems_apps_render.py a|b|c OUT.png W H SPP DIR   (DIR holds the unzipped a/ b/ c/ folders)
Shapes are the file's meshes, untouched. Added for the picture only: materials, light, the tulle weave, and the stand or dome under the part."""
import bpy, sys, math, glob, os
import numpy as np, rhino3dm as r3
from mathutils import Vector, Matrix
S, OUT, RX, RY, SPP, DIR = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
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
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = hexc('#EDE6DA'); w.node_tree.nodes['Background'].inputs['Strength'].default_value = .10; sc.world = w
O, G = '#FF4A12', '#2A2C30'
if S == 'a':
    or_ = mat('grip', O, .42, coat=.15, bump=.10, bev=.25); mid = mat('mid', '#B83A14', .48, bump=.10, bev=.25); gr = mat('flex', G, .55, bump=.12, bev=.22)
    # tulle: thin, see-through net
    tu = mat('tulle', '#D8D2C6', .9, sheen=.4); N = tu.node_tree.nodes; L = tu.node_tree.links; tc = N.new('ShaderNodeTexCoord'); vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = .95; vo.inputs['Randomness'].default_value = .12
    L.new(tc.outputs['Object'], vo.inputs['Vector']); cr = N.new('ShaderNodeMath'); cr.operation = 'LESS_THAN'; cr.inputs[1].default_value = .13; L.new(vo.outputs[0], cr.inputs[0]); L.new(cr.outputs[0], N['Principled BSDF'].inputs['Alpha'])
    T = '06 · ON THE FOOT + CARD::'
    obs = load([(T+'A · result::band 5 high', or_), (T+'A · result::band 4', or_), (T+'A · result::band 3', mid), (T+'A · result::band 2', mid), (T+'A · result::band 1 low', gr), (T+'A · result', gr), (T+'B · helper', tu)])
    # stand it up like the side of a shoe: file x stays x, y goes up, the bent ends go away from the camera
    M = Matrix.Translation((0, 0, .02)) @ Matrix.Rotation(math.radians(-10), 4, 'Z') @ Matrix.Rotation(math.radians(82), 4, 'X') @ Matrix.Scale(K, 4) @ Matrix.Translation((-1675, -6.2, 0)); place(obs, M)
    pt = mat('stand', '#CDBFA9', .6); bpy.ops.mesh.primitive_cube_add(size=1, location=(0, .10, .0175)); b = bpy.context.object; b.scale = (1.7, .12, .035); b.rotation_euler[2] = math.radians(-10); b.data.materials.append(pt); bv = b.modifiers.new('b', 'BEVEL'); bv.width = .012; bv.segments = 4
    sweep('#C9BBA6'); area((-2.4, -2.6, 2.7), (0, 0, .5), 1.1, .9, 185, '#FFF3E4'); area((2.8, -1.9, 1.0), (0, 0, .5), 1.6, 1.6, 22, '#FFE6D2'); area((1.6, 2.0, 2.2), (0, 0, .6), .3, 1.8, 120, '#FFFFFF', obs); area((-1.2, 1.9, 1.5), (0, 0, .5), .3, 1.4, 60, '#FFE2C8', obs)
    cam((1.75, -4.1, 1.55), (.02, 0, .47), 56, 11, (.1, -.05, .5))
if S == 'b':
    or_ = mat('ring', O, .40, coat=.15, bump=.10, bev=.22); gr = mat('staple', G, .55, bump=.12, bev=.2); T = '04 · DRAPED::'
    obs = load([(T+'A · result', or_), (T+'B · helper', gr)])
    al = np.vstack([np.array([v.co for v in o.data.vertices]) for o in obs]); c0 = (al[:, :2].min(0)+al[:, :2].max(0))/2; z0 = al[:, 2].max()
    # sphere under the rings: fit to the lowest ring points so the mesh rests on it
    rp = np.array([v.co for v in obs[0].data.vertices]); A_ = np.c_[2*rp, np.ones(len(rp))]; sol = np.linalg.lstsq(A_, (rp**2).sum(1), rcond=None)[0]; ctr = sol[:3]; Rf = math.sqrt(sol[3]+(ctr**2).sum()); rmin = np.linalg.norm(rp-ctr, axis=1).min(); print('FIT', ctr, Rf, rmin)
    M = Matrix.Translation((0, 0, 1.36)) @ Matrix.Rotation(math.radians(-14), 4, 'Y') @ Matrix.Rotation(math.radians(34), 4, 'X') @ Matrix.Rotation(math.radians(20), 4, 'Z') @ Matrix.Scale(K, 4) @ Matrix.Translation(-Vector(ctr)); place(obs, M)
    sh = mat('shell', '#E9E4DA', .38, coat=.25); dk = mat('joint', '#1B1C1F', .5); ch = mat('ring metal', '#B9B4AA', .3); ch.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 1
    r = (rmin-.15)*K; bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=160, ring_count=80, location=(0, 0, 1.36)); s = bpy.context.object; s.data.materials.append(sh); bpy.ops.object.shade_smooth()
    def cyl(rad, d, z, m, bw=.02):
        bpy.ops.mesh.primitive_cylinder_add(radius=rad, depth=d, vertices=128, location=(0, 0, z)); o = bpy.context.object; o.data.materials.append(m); v = o.modifiers.new('b', 'BEVEL'); v.width = bw; v.segments = 5; v.limit_method = 'ANGLE'; bpy.ops.object.shade_smooth(); return o
    cyl(.50, .10, .60, ch, .012); cyl(.46, .30, .42, dk); cyl(.56, .30, .15, sh, .05)
    sweep('#C9BBA6', 3.2, 2); area((-2.7, -2.8, 3.6), (0, 0, 1.4), 1.2, 1.0, 330, '#FFF3E4'); area((3.0, -2.2, 1.4), (0, 0, 1.3), 1.8, 1.8, 34, '#FFE6D2'); area((2.0, 2.2, 2.8), (0, 0, 1.5), .3, 2, 190, '#FFFFFF', obs+[s]); area((-1.6, 2.2, 2.0), (0, 0, 1.4), .3, 1.6, 80, '#FFE2C8', obs+[s])
    cam((-1.5, -4.9, 3.0), (0, 0, 1.27), 58, 11, (-.2, -.6, 1.8))
if S == 'c':
    T = '06 · PRINT CHECK + CARD::'; ram = ['#3A3C41', '#7A3A24', '#C2431A', '#F0480F', '#FF5A1F']
    bd = [mat(f'b{i}', c, .46, bump=.06, scale=600) for i, c in enumerate(ram)]; tr = mat('tray', '#F0EADF', .5, bump=.10, scale=700); fl = mat('floor', '#2A2C30', .7)
    obs = load([(T+f'A · result::band {i}{x}', bd[i-1]) for i, x in ((1, ' low'), (2, ''), (3, ''), (4, ''), (5, ' high'))] + [(T+'A · result', tr), (T+'B · helper', fl)])
    M = Matrix.Rotation(math.radians(24), 4, 'Z') @ Matrix.Scale(K, 4) @ Matrix.Translation((-1620, -40, 0)); place(obs, M)
    sweep('#9C8B74'); area((-2.5, -1.4, 2.4), (0, 0, .1), 1.0, .8, 170, '#FFF3E4'); area((2.8, -2.2, 1.3), (0, 0, .1), 1.8, 1.4, 22, '#FFE6D2'); area((1.0, 2.4, 1.6), (0, 0, .1), .3, 2, 130, '#FFFFFF', obs)
    cam((-1.4, -3.5, 2.15), (0.02, .0, .06), 55, 11, (-.5, -.25, .19))
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 8; sc.cycles.transparent_max_bounces = 16; sc.render.resolution_x = RX; sc.render.resolution_y = RY
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(os.environ.get('EXP', '.15')); sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('DONE', OUT)
