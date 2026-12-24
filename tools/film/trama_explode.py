"""TRAMA saddle film shot (Dec 24 2026): the woven saddle on its display stand coming apart layer by layer, in Blender Cycles.
Geometry: the 3D Builds design 'TRAMA silla tejida' (artifact 08346082), exported with the CAD command's --built --fine (old kernel pieces).
Materials follow tools/trama_stager_set.py (fibre-normal yarns, PA66-CF rim, anodised ring, brass inserts). Only the explode distance and the
camera move. The layers lift in the page's order: long threads, cross threads and toe cap, purple backup straps, soft sleeve; the ring and its
screws drop below the rim.
usage: python3.11 tools/film/trama_explode.py built.json OUTDIR      env FN=48 FSPP=10 FW=1280 FH=720 F0=0 F1=FN ONLY=<i>
"""
import bpy, json, base64, sys, os, math, numpy as np
from mathutils import Matrix, Vector
SRC, OUT = sys.argv[1:3]
FN = int(os.environ.get('FN', 48)); SPP = int(os.environ.get('FSPP', 10)); W = int(os.environ.get('FW', 1280)); H = int(os.environ.get('FH', 720))
F0 = int(os.environ.get('F0', 0)); F1 = int(os.environ.get('F1', FN)); ONLY = os.environ.get('ONLY')
os.makedirs(OUT, exist_ok=True)
D = json.load(open(SRC)); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
lin = lambda h: [(lambda x: x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4)(int(h[i:i+2], 16)/255) for i in (1, 3, 5)]+[1]
n = 512; rng = np.random.default_rng(4)
def tile(name, h, s):
    dx = (np.roll(h, -1, 1)-np.roll(h, 1, 1))*s; dy = (np.roll(h, -1, 0)-np.roll(h, 1, 0))*s; l = np.sqrt(dx*dx+dy*dy+1)
    a = np.stack([-dx/l/2+.5, -dy/l/2+.5, 1/l/2+.5, np.ones_like(h)], -1).astype(np.float32)
    im = bpy.data.images.new(name, n, n); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(a.ravel()); im.pack(); return im
y, x = np.mgrid[0:n, 0:n]/n
f = lambda k: np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n)))*np.exp(-((np.fft.fftfreq(n)[None]*n/k)**2+(np.fft.fftfreq(n)[:, None]*n/(k*6))**2))))
nz = f(18); nz /= nz.std(); fib = np.abs(np.sin(math.pi*(12*x+12*y)))**.6+nz*.12
gr = f(120); gr /= gr.std(); FIB = tile('fibre', fib, 9); GRN = tile('grain', gr*.1, 3)
M = {}
def mat(k, c):
    if (k, c) in M: return M[(k, c)]
    q = k.lower(); m = bpy.data.materials.new(k+c); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; I = b.inputs
    I['Base Color'].default_value = lin(c); r, mt, tx, s = .45, 0, GRN, .25
    if any(w in q for w in ('yarn', 'webbing', 'aramid')): r, tx, s = .82, FIB, .9; I['Sheen Weight'].default_value = .4
    elif any(w in q for w in ('steel', 'stainless', '6061', 'brass')): mt = 1; r = .32
    elif 'tpu' in q: r = .6
    elif 'pa66' in q: r = .5; I['Specular IOR Level'].default_value = .35
    elif 'ink' in q: r, tx = .45, None
    elif 'ply' in q: r = .6
    if '6061' in q and c.lower() == '#ff5a1f': mt = .55; r = .38          # anodised ring: dyed, not chrome
    I['Roughness'].default_value = r; I['Metallic'].default_value = mt
    if tx:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = tx; nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = s
        nt.links.new(t.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], I['Normal'])
    M[(k, c)] = m; return m
# explode: mm along z, in the page's order from the top
OFF = {'urdimbre': 168, 'trama_firme': 112, 'trama_elastica': 112, 'trama_lisa': 112, 'puntera': 112, 'cintas': 64, 'funda': 30,
       'aro_tensor': -26, 'tornillos': -58}
objs = []
dec = lambda s, t: np.frombuffer(base64.b64decode(s), dtype=t)
for b in D['bodies']:
    nm = b['id'].split('#')[1].replace('silla.', ''); s = D['shapes'][b['shape']]
    P = dec(s['positions'], '<f4').reshape(-1, 3); F = dec(s['indices'], '<u4').reshape(-1, 3)
    me = bpy.data.meshes.new(nm); me.from_pydata(P.tolist(), [], F.tolist()); me.update()
    o = bpy.data.objects.new(nm, me); sc.collection.objects.link(o); me.materials.append(mat(b['material'], b['color']))
    A = np.array(b['matrix'], float).reshape(4, 4).T
    o.matrix_world = Matrix.Translation((0, 0, .168))@Matrix.Scale(.001, 4)@Matrix(A.tolist())
    yarn = any(w in b['material'].lower() for w in ('yarn',))
    if yarn:
        w = o.modifiers.new('w', 'WELD'); w.merge_threshold = .02; u = o.modifiers.new('s', 'SUBSURF'); u.levels = 1; u.render_levels = 1
        me.polygons.foreach_set('use_smooth', [True]*len(F))
    else:
        me.polygons.foreach_set('use_smooth', [True]*len(F))
        if len(s.get('normals', '')) == len(s['positions']): me.normals_split_custom_set_from_vertices(dec(s['normals'], '<f4').reshape(-1, 3).tolist())
    T = 6. if yarn else 20.; uv = me.uv_layers.new(name='UVMap'); co = P.astype(np.float32)
    vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi); pn = np.empty(len(me.polygons)*3, np.float32); me.polygons.foreach_get('normal', pn); pn = pn.reshape(-1, 3)
    lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt); ax = np.repeat(np.abs(pn).argmax(1), lt); c = co[vi]/T
    U = np.where(ax[:, None] == 0, c[:, [1, 2]], np.where(ax[:, None] == 1, c[:, [0, 2]], c[:, [0, 1]])); uv.data.foreach_set('uv', U.astype(np.float32).ravel())
    o['base'] = list(o.location); o['off'] = OFF.get(nm, 0); objs.append(o)
# set: ink cove like the page's exploded render, softboxes hidden from camera
def plain(nme, c, r, e=0):
    m = bpy.data.materials.new(nme); m.use_nodes = True; I = m.node_tree.nodes['Principled BSDF'].inputs; I['Base Color'].default_value = lin(c); I['Roughness'].default_value = r
    if e: I['Emission Color'].default_value = lin(c); I['Emission Strength'].default_value = e
    return m
v = []; fc = []; pr = [(-6, 0), (.9, 0)]+[(.9+.6*math.sin(a), .6-.6*math.cos(a)) for a in np.linspace(0, math.pi/2, 24)]+[(1.5, 4)]
for y_, z_ in pr: v += [(-8, y_, z_), (8, y_, z_)]
for i in range(len(pr)-1): fc.append((2*i, 2*i+1, 2*i+3, 2*i+2))
me = bpy.data.meshes.new('cove'); me.from_pydata(v, [], fc); me.polygons.foreach_set('use_smooth', [True]*len(fc)); me.materials.append(plain('cove', '#2A2A2D', .85))
cove = bpy.data.objects.new('cove', me); sc.collection.objects.link(cove); cove.rotation_euler = (0, 0, math.radians(-35))
def box(nme, p, w, h, c, e):
    me = bpy.data.meshes.new(nme); me.from_pydata([(-w/2, -h/2, 0), (w/2, -h/2, 0), (w/2, h/2, 0), (-w/2, h/2, 0)], [], [(0, 3, 2, 1)]); me.materials.append(plain(nme, c, .5, e))
    o = bpy.data.objects.new(nme, me); sc.collection.objects.link(o); o.location = p; o.rotation_euler = (Vector((0, 0, .17))-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = False; o.visible_glossy = True
box('key', (-.75, -.35, 1.0), .6, .6, '#FFF3E2', 9); box('rim', (.55, .75, .75), 1.0, .2, '#FFFFFF', 7); box('fill', (.95, -.95, .55), .9, .9, '#E6EFFF', .7)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (.012, .012, .014, 1)
cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
ease = lambda t: t*t*(3-2*t)
def cam_at(t):
    a = math.radians(-58+28*t); r = .78+.24*t; z = .36+.18*t
    p = Vector((r*math.cos(a), r*math.sin(a), z)); look = Vector((0, 0, .15+.085*t))
    cam.location = p; cam.rotation_euler = (look-p).to_track_quat('-Z', 'Y').to_euler(); cd.lens = 50; cd.shift_x = -.13
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.film_transparent = False
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.cycles.max_bounces = 6; sc.view_settings.exposure = -.3
frames = [int(ONLY)] if ONLY else range(F0, F1)
for i in frames:
    t = i/(FN-1); e = ease(min(1, t/0.85))
    for o in objs: o.location = Vector(o['base'])+Vector((0, 0, o['off']*.001*e))
    cam_at(ease(t))
    sc.render.filepath = os.path.join(OUT, f'tx_{i:03d}.png'); bpy.ops.render.render(write_still=True); print('frame', i, flush=True)
