"""SOFT SYSTEMS finish macro: a close-up of Henry's APP-A quarter panel (APP-A_QUARTER_PANEL.3dm, downloads branch,
soft-systems/files/apps/APP-A_QUARTER_PANEL.zip), step 05 GRADED ISLANDS (flat, as printed), SIGNAL colourway, so the
three finish targets of the page's CMF table read side by side: satin-matte ironed grip tops (zone 1), matte transition and
flex islands with their layer lines (zones 2, 3), and the open-knit tulle at the Z 0.40 mm pause (zone 4).
The shapes are the file's meshes (a 44 x 30 mm window around file point x 1440, y 60). Added for the render only: the tulle as a
hexagonal net of 0.16 mm threads at Z 0.40, and the 0.2 mm layer lines as a bump texture on the island walls (the print's
layer height), the ironed tops left smooth.
usage: python3.11 tools/ss_finish_macro.py OUT.png W H SPP DIR   (DIR holds the unzipped APP-A_QUARTER_PANEL folder)
C_PROJ=1 prints the pixel position of sample points per zone (no render).
Page images soft-systems/img/ss_finish_macro.webp (1800 x 1200) and ss_finish_macro_sq.webp (square crop), webp q88."""
import bpy, bmesh, sys, math, glob, os
import numpy as np, rhino3dm as r3
from mathutils import Vector, Matrix
OUT, RX, RY, SPP, DIR = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; K = .01   # 1 unit = 100 mm
CX, CY, WX, WY = 1440., 60., 30., 21.   # window centre and half sizes, file mm
def hexc(h): h = h.lstrip('#'); f = lambda c: c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4; return tuple(f(int(h[i:i+2], 16)/255) for i in (0, 2, 4)) + (1,)
def mat(n, col, rough, layers=0., grain=0.):
    """layers: bump strength of the 0.2 mm layer lines on walls (object Z is file mm); grain: fine noise on every face"""
    m = bpy.data.materials.new(n); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = hexc(col); b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = .5
    tc = N.new('ShaderNodeTexCoord'); src = None
    e = N.new('ShaderNodeBevel'); e.samples = 8; e.inputs['Radius'].default_value = .12*K; src = e.outputs[0]
    if layers:
        w = N.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'Z'; w.wave_profile = 'SIN'
        w.inputs['Scale'].default_value = 2*math.pi/(20*.2)   # period 0.2 mm in object (file mm) space
        L.new(tc.outputs['Object'], w.inputs['Vector'])
        sx = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Normal'], sx.inputs[0])
        ab = N.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; L.new(sx.outputs[2], ab.inputs[0])
        wall = N.new('ShaderNodeMapRange'); wall.inputs[1].default_value = .55; wall.inputs[2].default_value = .25; L.new(ab.outputs[0], wall.inputs[0])  # 1 on walls, 0 on tops
        mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L.new(w.outputs['Color'], mu.inputs[0]); L.new(wall.outputs[0], mu.inputs[1])
        p = N.new('ShaderNodeBump'); p.inputs['Strength'].default_value = layers; p.inputs['Distance'].default_value = .04*K
        L.new(mu.outputs[0], p.inputs['Height']); L.new(src, p.inputs['Normal']); src = p.outputs[0]
    if grain:
        t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 6; t.inputs['Detail'].default_value = 4; L.new(tc.outputs['Object'], t.inputs['Vector'])
        p = N.new('ShaderNodeBump'); p.inputs['Strength'].default_value = grain; p.inputs['Distance'].default_value = .02*K
        L.new(t.outputs[0], p.inputs['Height']); L.new(src, p.inputs['Normal']); src = p.outputs[0]
    L.new(src, b.inputs['Normal'])
    return m
def chaikin(P, n=3):
    for _ in range(n):
        Q = np.roll(P, -1, 0); P = np.stack([.75*P+.25*Q, .25*P+.75*Q], 1).reshape(-1, 2)
    return P
def island(top, h, r=.22, seg=6):
    """rebuild one island from its top outline (file points, ordered by angle) as a smooth prism with a filleted top edge"""
    c = top.mean(0); a = np.arctan2(top[:, 1]-c[1], top[:, 0]-c[0]); P = top[np.argsort(a)]
    keep = [0]
    for i in range(1, len(P)):
        if np.linalg.norm(P[i]-P[keep[-1]]) > 1e-3: keep.append(i)
    P = chaikin(P[keep], 4)
    T = np.roll(P, -1, 0)-np.roll(P, 1, 0); Nn = np.stack([T[:, 1], -T[:, 0]], 1); Nn /= np.linalg.norm(Nn, axis=1)[:, None]
    if np.mean(np.sum((P-c)*Nn, 1)) < 0: Nn = -Nn   # outward
    rings = [(0., 0.), (h-r, 0.)] + [(h-r+r*math.sin(t), r*(1-math.cos(t))) for t in np.linspace(0, math.pi/2, seg+1)[1:]]
    V = []; F = []; n = len(P)
    for z, ins in rings: V += [(x, y, z) for x, y in (P - Nn*ins)]
    for k in range(len(rings)-1):
        for i in range(n): j = (i+1) % n; F.append([k*n+i, k*n+j, (k+1)*n+j, (k+1)*n+i])
    F.append(list(range((len(rings)-1)*n, len(rings)*n))); F.append(list(range(n))[::-1])
    me = bpy.data.meshes.new('i'); me.from_pydata(V, [], F); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    return me
# SIGNAL, finish targets of the page table: grip satin-matte 8-12 GU ironed; transition + flex matte 4-8 GU; tulle < 3 GU
grip = mat('grip', '#E75A26', .38, layers=.55, grain=.03)
trans = mat('trans', '#89462E', .62, layers=.65, grain=.10)
flex = mat('flex', '#2E2E30', .62, layers=.65, grain=.10)
T = 'APP-A QUARTER PANEL::05 · GRADED ISLANDS::A · result'
WANT = [(T+'::band 5 high', grip, 1), (T+'::band 4', grip, 1), (T+'::band 3', trans, 2), (T+'::band 2', trans, 2), (T+'::band 1 low', flex, 3), (T, flex, 3)]
f3 = glob.glob(f'{DIR}/**/*.3dm', recursive=True)[0]; m3 = r3.File3dm.Read(f3)
obs = []; zpts = {1: [], 2: [], 3: []}
for o in m3.Objects:
    g = o.Geometry; p = m3.Layers[o.Attributes.LayerIndex].FullPath
    if type(g).__name__ != 'Mesh': continue
    hit = next((w for w in WANT if p == w[0]), None)
    if not hit: continue
    V = np.array([(q.X, q.Y, q.Z) for q in g.Vertices])
    c = V.mean(0)
    if abs(c[0]-CX) > WX+8 or abs(c[1]-CY) > WY+8: continue
    me = island(V[V[:, 2] > V[:, 2].max()-1e-3][:, :2] - [CX, CY], V[:, 2].max())
    me.materials.append(hit[1]); me.shade_smooth()
    ob = bpy.data.objects.new('i', me); bpy.context.collection.objects.link(ob)
    ob.matrix_world = Matrix.Rotation(math.radians(-90), 4, 'Z') @ Matrix.Scale(K, 4); obs.append(ob)
    zpts[hit[2]].append((c[0]-CX, c[1]-CY, V[:, 2].max()))
print('islands', len(obs), {k: len(v) for k, v in zpts.items()})
# tulle material (polyester, matte with sheen)
tu = bpy.data.materials.new('tulle'); tu.use_nodes = True; N = tu.node_tree.nodes; L = tu.node_tree.links; b = N['Principled BSDF']
b.inputs['Base Color'].default_value = hexc('#37393D'); b.inputs['Roughness'].default_value = .9; b.inputs['Sheen Weight'].default_value = .5; b.inputs['Specular IOR Level'].default_value = .2
# the net as real threads: a hexagonal mesh (cells 1.0 mm across flats), wireframe 0.16 mm, sitting at Z 0.40
R0 = float(os.environ.get('HEXR', '.58')); hw = R0*math.sqrt(3); E = {}; VV = []
def vid(p):
    k = (round(p[0], 4), round(p[1], 4))
    if k not in E: E[k] = len(VV); VV.append((p[0], p[1], .40))
    return E[k]
ED = []; X0, Y0 = WY+5, WX+5   # world x spans file y, world y spans file x
for j in range(int(2*Y0/(1.5*R0))+2):
    for i in range(int(2*X0/hw)+2):
        cx = -X0 + i*hw + (hw/2 if j % 2 else 0); cy = -Y0 + j*1.5*R0
        pts = [vid((cx+R0*math.cos(math.radians(30+60*k)), cy+R0*math.sin(math.radians(30+60*k)))) for k in range(6)]
        ED.append(pts)
mt = bpy.data.meshes.new('tulle'); mt.from_pydata(VV, [], ED); mt.update()
t = bpy.data.objects.new('tulle', mt); bpy.context.collection.objects.link(t); t.scale = (K, K, K)
wm = t.modifiers.new('wf', 'WIREFRAME'); wm.thickness = float(os.environ.get('THR', '.16')); wm.use_even_offset = True; wm.use_relative_offset = False; wm.offset = 0; mt.shade_smooth()
t.data.materials.append(tu); print('tulle edges', len(ED))
# bed / table: neutral mid grey under the net, so the tulle zone reads as the table's charcoal
bd = bpy.data.materials.new('bed'); bd.use_nodes = True; bb = bd.node_tree.nodes['Principled BSDF']; bb.inputs['Base Color'].default_value = hexc(os.environ.get('BED', '#525458')); bb.inputs['Roughness'].default_value = .8; bb.inputs['Specular IOR Level'].default_value = .25
bpy.ops.mesh.primitive_plane_add(size=4, location=(0, 0, -.0002)); bpy.context.object.data.materials.append(bd)
def area(loc, look, sx, sy, p, col='#FFFFFF', only=None):
    l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = hexc(col)[:3]
    o = bpy.data.objects.new('a', l); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if only: c = bpy.data.collections.new('lk'); [c.objects.link(x) for x in only]; o.light_linking.receiver_collection = c
    return o
KE = float(os.environ.get('KEY', '9'))
area((-.75, -.35, .32), (0, 0, 0), .22, .16, KE, '#FFF2E2')            # key: low raking from the left (flex side), front-ish
area((.6, -.9, .55), (0, 0, 0), .8, .8, KE*.09, '#FFE9D8')               # fill ~ a tenth, front right
area((.35, .8, .14), (0, .05, 0), .5, .05, KE*.3, '#FFFFFF', obs)       # rim behind, islands only
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = hexc('#EDE6DA'); w.node_tree.nodes['Background'].inputs['Strength'].default_value = .04; sc.world = w
c = bpy.data.cameras.new('c'); c.lens = 108; co = bpy.data.objects.new('c', c); bpy.context.collection.objects.link(co)
co.location = (.05, -1.0, .86); look = Vector((.035, .0, .005)); co.rotation_euler = (look-co.location).to_track_quat('-Z', 'Y').to_euler(); sc.camera = co
c.dof.use_dof = True; c.dof.aperture_fstop = float(os.environ.get('FSTOP', '9')); c.dof.focus_distance = (look-co.location).length
sc.render.resolution_x = RX; sc.render.resolution_y = RY
if os.environ.get('C_PROJ'):
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update(); R = Matrix.Rotation(math.radians(-90), 4, 'Z')
    for z, pts in zpts.items():
        for x, y, h in pts:
            v = R @ Vector((x*K, y*K, h*K)); p = world_to_camera_view(sc, co, v)
            if 0 < p.x < 1 and 0 < p.y < 1: print('PROJ', z, round(p.x*RX), round((1-p.y)*RY), round(h, 2))
    sys.exit(0)
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 8; sc.cycles.transparent_max_bounces = 24
sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = float(os.environ.get('EXP', '0')); sc.render.filepath = OUT
bpy.ops.render.render(write_still=True); print('DONE', OUT)
