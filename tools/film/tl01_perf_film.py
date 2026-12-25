"""TEXTURE LAB film shot: recipe 01 CAMPO PERFORADO, the perforated nappa seat panel from Henry's TIGRE_LAB_01_CAMPO_PERFORADO.3dm (Drive),
in Blender Cycles (Dec 25 2026). Tigre Studio. The file holds the curved panel with its 657 holes (one mesh), the backing and the stitch
segments of the two seams. Camera eases from a high 3/4 down to a low raking view along the seam, where the holes close up, while the key
light swings round so the holes and the leather grain catch it. Colours follow the page's own renders (orange nappa, graphite backing,
yellow thread).
usage: python3.11 tools/film/tl01_perf_film.py LAB01.3dm OUTDIR      env FN (48) F0 F1 FILM_W FILM_H FILM_SPP (1280 720 10)"""
import sys, os, math
import bpy, bmesh, mathutils, rhino3dm
SRC, OUTD = sys.argv[1], sys.argv[2]; os.makedirs(OUTD, exist_ok=True)
FN = int(os.environ.get('FN', 48)); F0 = int(os.environ.get('F0', 0)); F1 = int(os.environ.get('F1', FN))
W = int(os.environ.get('FILM_W', 1280)); H = int(os.environ.get('FILM_H', 720)); SPP = int(os.environ.get('FILM_SPP', 10))
S = .01                                                     # mm -> Blender units (1 unit = 10 cm)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]; return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c] + [1]
def mat(n, col, rough, grain=0, sheen=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough
    if sheen: b.inputs['Sheen Weight'].default_value = sheen
    if grain:
        tc = nt.nodes.new('ShaderNodeTexCoord'); vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 900
        nt.links.new(tc.outputs['Object'], vo.inputs['Vector']); bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = grain; bp.inputs['Distance'].default_value = .0004
        nt.links.new(vo.outputs['Distance'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
NAPPA, BACK, THREAD = mat('nappa', '#E8592A', .55, grain=.25), mat('backing', '#2B2C30', .8), mat('thread', '#FFB000', .5, sheen=.4)
m3 = rhino3dm.File3dm.Read(SRC); objs = []
for i, ob in enumerate(m3.Objects):
    g = ob.Geometry
    if type(g).__name__ != 'Mesh': continue
    V = [(g.Vertices[k].X*S, g.Vertices[k].Y*S, g.Vertices[k].Z*S) for k in range(len(g.Vertices))]
    F = []
    for k in range(len(g.Faces)):
        f = g.Faces[k]; F.append((f[0], f[1], f[2]) if f[2] == f[3] else (f[0], f[1], f[2], f[3]))
    me = bpy.data.meshes.new('m%d' % i); me.from_pydata(V, [], F); me.update()
    o = bpy.data.objects.new('o%d' % i, me); sc.collection.objects.link(o); objs.append(o)
    nf = len(F); o.data.materials.append(NAPPA if nf > 100000 else BACK if nf > 1000 else THREAD)
    for p in me.polygons: p.use_smooth = True
    if nf > 1000:
        bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40)); o.select_set(False)
bb = [o.matrix_world @ mathutils.Vector(v) for o in objs for v in o.bound_box]
lo = mathutils.Vector([min(p[i] for p in bb) for i in range(3)]); hi = mathutils.Vector([max(p[i] for p in bb) for i in range(3)]); ctr = (lo + hi) / 2
L = max(hi.x - lo.x, hi.y - lo.y); print('bounds', lo, hi)
bpy.ops.mesh.primitive_plane_add(size=L*400, location=(ctr.x, ctr.y, lo.z - .002)); fl = bpy.context.object
fl.data.materials.append(mat('floor', os.environ.get('FLOOR', '#A9A49B'), .9))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('#BEBAB2'); w.node_tree.nodes['Background'].inputs[1].default_value = .5
def area(name, sx, sy, p, col='#FFFFFF'):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size = sx*L; l.size_y = sy*L; l.energy = p*L*L; l.color = lin(col)[:3]
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.visible_camera = False; return o
key = area('key', 1.6, .35, float(os.environ.get('KEY', 34)), '#FFF3E4'); rim = area('rim', 1.8, .25, float(os.environ.get('RIM', 22)), '#DDE8FF'); fill = area('fill', 1.2, 1.2, 6)
def place(o, loc, look=ctr):
    o.location = loc; o.rotation_euler = (mathutils.Vector(look) - mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
place(rim, ctr + mathutils.Vector((.2*L, 1.5*L, .7*L))); place(fill, ctr + mathutils.Vector((1.3*L, -.9*L, 1.4*L)))
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
cam.lens = float(os.environ.get('LENS', 62)); cam.clip_start = .001; cam.dof.use_dof = True; cam.dof.aperture_fstop = float(os.environ.get('FSTOP', 8))
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'Standard'
ease = lambda t: t*t*(3-2*t)
LOOKZ = float(os.environ.get('LOOKZ', 0))
for f in range(F0, F1):
    t = ease(f / (FN - 1))
    az = math.radians(-125 + 30*t); el = math.radians(42 - 24*t); d = L*(3.3 - 1.0*t)
    look = ctr + mathutils.Vector((-.08*L*t, .04*L*t, LOOKZ*L))
    pos = look + mathutils.Vector((math.cos(az)*math.cos(el), math.sin(az)*math.cos(el), math.sin(el)))*d
    co.location = pos; co.rotation_euler = (look - pos).to_track_quat('-Z', 'Y').to_euler(); cam.dof.focus_distance = (look - pos).length
    ka = math.radians(150 - 70*t); place(key, ctr + mathutils.Vector((math.cos(ka)*1.3*L, math.sin(ka)*1.3*L, .9*L)))
    sc.render.filepath = os.path.join(OUTD, 'x_%03d.png' % f); bpy.ops.render.render(write_still=True); print('FRAME', f, flush=True)
print('DONE')
