"""FOUND FORMS: seven of the eight objects on one table, at one scale, with a 300 mm steel ruler and an espresso cup.
Geometry: tools/ff_export.js runs the page's own live rules (coral growth, relaxed shell, vase, packed beads); the ripple plate, rods and
triangle plate use the same formulas here. Sizes are TARGET sizes chosen for this picture; colours and materials follow the page's CMF tables.
It is a new Blender Cycles render from those rules, not a Vizcom pass and not the original Rhino files. Nothing here has been made.
usage: python3.11 tools/ff_table_render.py GEOM.json OUT.png [W H SPP]   env VIEW table|low"""
import sys, os, math, json, numpy as np, bpy, bmesh
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont
G = json.load(open(sys.argv[1])); OUT = sys.argv[2]; W, H, SPP = (int(x) for x in (sys.argv[3:6] or (1000, 625, 24))); E = os.environ.get; VIEW = E('VIEW', 'table')
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; MM = .001*10     # 1 unit = 100 mm
def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]; return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]+[1]
def mat(n, col, rough=.5, metal=0., coat=0., trans=0., sss=0., ior=1.5, bump=0., bs=8):
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .06
    b.inputs['Transmission Weight'].default_value = trans; b.inputs['IOR'].default_value = ior
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (.12, .05, .03)
    if bump:
        x = t.nodes.new('ShaderNodeTexNoise'); x.inputs['Scale'].default_value = bs; x.inputs['Detail'].default_value = 8; g = t.nodes.new('ShaderNodeBump'); g.inputs['Strength'].default_value = bump; g.inputs['Distance'].default_value = .02
        tc = t.nodes.new('ShaderNodeTexCoord'); t.links.new(tc.outputs['Object'], x.inputs['Vector']); t.links.new(x.outputs['Fac'], g.inputs['Height']); t.links.new(g.outputs['Normal'], b.inputs['Normal'])
    return m
def obj(name, V, F, m, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F); me.update(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(m)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    if smooth: me.polygons.foreach_set('use_smooth', [True]*len(me.polygons))
    return o
def flat(name, polys, th, bev, m):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; c.extrude = th/2-bev; c.bevel_depth = bev; c.bevel_resolution = 2; c.offset = -bev
    for P in polys:
        s = c.splines.new('POLY'); s.points.add(len(P)-1); s.points.foreach_set('co', np.c_[np.array(P), np.zeros(len(P)), np.ones(len(P))].ravel()); s.use_cyclic_u = True
    o = bpy.data.objects.new(name, c); sc.collection.objects.link(o); c.materials.append(m); o.location.z = th/2; return o
def put(o, x, y, rot=0, z=None):
    o.location.x = x; o.location.y = y; o.rotation_euler.z = math.radians(rot)
    if z is not None: o.location.z = z
    return o
def smooth(P, k=2):                                                # the page draws quadratic curves through the points: Chaikin does the same
    P = np.array(P)
    for _ in range(k): Q = np.roll(P, -1, 0); P = np.stack([.75*P+.25*Q, .25*P+.75*Q], 1).reshape(-1, 2)
    return P

# 01 coral pair, 110 mm, 3 mm: orange acrylic, sky anodised
co = [smooth(c)*(.55/108) for c in G['coral']]
put(flat('coral a', [co[0]], .03, .004, mat('acrylic', '#FF5A1F', .12, coat=.6, sss=.15)), -.32, -1.22, 12)
put(flat('coral b', [co[1]], .015, .002, mat('sky', '#6FB3D9', .42, metal=.55)), .92, -1.42, -20)
# 02 shells, 180 mm long, 4.5 mm wall
def shell(col, x, y, r, s=.75, coat=.0, rough=.4, edge=None):
    S = G['shell']; m = mat('glaze '+col, col, rough, coat=coat); o = obj('shell', np.array(S['V'])*s, S['F'], m)
    so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .045; so.offset = -1; so.use_rim = True
    if edge: o.data.materials.append(mat('edge', edge, .35, coat=.4)); so.material_offset_rim = 1
    bv = o.modifiers.new('b', 'BEVEL'); bv.width = .008; bv.segments = 3; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(50)
    return put(o, x, y, r, .002)
shell('#F6B81E', -.10, 1.02, -200, coat=.9, rough=.25); shell('#9ED9B4', 1.72, 1.02, 24, rough=.45, edge='#FF5A1F')
# 05 ripple plate, 240 mm, cast resin
n = 150; ax = np.linspace(-1, 1, n+1); X, Y = np.meshgrid(ax, ax, indexing='ij'); d = np.hypot(X, Y); Z = np.cos(d*5*math.pi)*np.clip(1-d/1.45, 0, None)*.55*.26*.62
s = 1.2; rr = lambda a, b: a*(n+1)+b; top = np.c_[(X*s).ravel(), (Y*s).ravel(), (Z*s*.55+.085).ravel()]; bot = np.c_[(X*s).ravel(), (Y*s).ravel(), np.zeros((n+1)**2)]; k = len(top)
F = [(rr(i, j), rr(i+1, j), rr(i+1, j+1), rr(i, j+1)) for i in range(n) for j in range(n)]; F2 = [tuple(k+v for v in f[::-1]) for f in F]
rim = [rr(i, 0) for i in range(n)]+[rr(n, j) for j in range(n)]+[rr(i, n) for i in range(n, 0, -1)]+[rr(0, j) for j in range(n, 0, -1)]
side = [(rim[i], rim[(i+1) % len(rim)], k+rim[(i+1) % len(rim)], k+rim[i]) for i in range(len(rim))]
pl = obj('ripple', np.r_[top, bot], F+F2+side, mat('resin', '#FFA05A', .05, trans=.92, ior=1.49)); pl.data.set_sharp_from_angle(angle=math.radians(50)); put(pl, -2.35, -.05, 14, .002)
# 06 vase, 200 mm across
S = G['vase']; V = np.array(S['V']); V[:, 2] -= V[:84, 2].min(); F = [tuple(f) for f in S['F']]
vm = mat('vase', '#F0A0BF', .18, coat=.8); vo = obj('vase', V, F+[tuple(range(83, -1, -1))], vm); vo.data.materials.append(mat('lip', '#FF5A1F', .25, coat=.8))
for p in vo.data.polygons:
    if 84*29 <= p.index < 84*31: p.material_index = 1
sb = vo.modifiers.new('s', 'SUBSURF'); sb.levels = sb.render_levels = 1; put(vo, -1.85, 2.35, 30, .0)
# 04 bead tray, 300 x 180 mm, 10 mm beads
def box(x, y, z, sx, sy, sz, m, b=.01):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z)); o = bpy.context.object; o.scale = (sx, sy, sz); bpy.ops.object.transform_apply(location=False, scale=True); v = o.modifiers.new('b', 'BEVEL'); v.width = b; v.segments = 3; o.data.materials.append(m); return o
tr = bpy.data.objects.new('tray', None); sc.collection.objects.link(tr); wm = mat('powder', '#EDEBE4', .5); gl = mat('garnet', '#A3101F', .03, trans=.85, ior=1.47)
for a in (box(0, 0, .012, 3.0, 1.8, .024, wm), box(0, .89, .05, 3.0, .02, .10, wm, .006), box(0, -.89, .05, 3.0, .02, .10, wm, .006), box(1.49, 0, .05, .02, 1.8, .10, wm, .006), box(-1.49, 0, .05, .02, 1.8, .10, wm, .006)): a.parent = tr
bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, radius=.0495); b0 = bpy.context.object; bpy.ops.object.shade_smooth(); b0.data.materials.append(gl); b0.parent = tr
for i, (x, y) in enumerate(G['beads']):
    o = b0 if i == 0 else bpy.data.objects.new('bead', b0.data)
    if i: sc.collection.objects.link(o); o.parent = tr
    o.location = (x/100-1.5, .9-y/100, .024+.049)
put(tr, 3.04, -.60, -9, 0)
# 07 rods, 8 mm brass, first one 180 mm, orange caps
br = mat('brass', '#C9A24B', .22, metal=1.); cap = mat('cap', '#FF5A1F', .35, coat=.3); L, x, y, A = 1.8, 0., 0., 0.; ro = bpy.data.objects.new('rods', None); sc.collection.objects.link(ro)
for i in range(12):
    c = min(.10, L*.3)
    for a0, a1, m, r in ((0, L-c, br, .04), (L-c, L, cap, .042)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r, depth=a1-a0-.004, location=(x+(a0+a1)/2*math.cos(A), y+(a0+a1)/2*math.sin(A), .042), rotation=(0, math.pi/2, A)); o = bpy.context.object
        bv = o.modifiers.new('b', 'BEVEL'); bv.width = .008; bv.segments = 3; bv.limit_method = 'ANGLE'; o.data.materials.append(m); bpy.ops.object.shade_auto_smooth(angle=math.radians(35)) if hasattr(bpy.ops.object, 'shade_auto_smooth') else None; o.parent = ro
    x += L*.5; y += .24*.9*.8**(i*.3)*1.25; L *= .8; A += math.radians(5)
put(ro, .15, 2.7, -8, 0)
# 08 triangle plate, 240 mm, 2 mm black aluminium
def tri(a, b, c, n):
    if not n: return [[a, b, c]]
    m = lambda p, q: ((p[0]+q[0])/2, (p[1]+q[1])/2); ab, bc, ca = m(a, b), m(b, c), m(c, a); return tri(a, ab, ca, n-1)+tri(ab, b, bc, n-1)+tri(ca, bc, c, n-1)
T = [[(np.array(p)-np.mean(t, 0))*1.035+np.mean(t, 0) for p in t] for t in tri((-1.2, 0), (0, 1.17), (1.2, 0), 4)]
flat('sierpinski', T, .02, .002, mat('black', '#1C1C1F', .38, metal=.6))
put(bpy.data.objects['sierpinski'], 2.25, -2.95, 5)
# scale: 300 mm steel ruler and an espresso cup
f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf', 74); im = Image.new('RGB', (6200, 560), (190, 192, 196)); dr = ImageDraw.Draw(im)
for i in range(301):
    x = 100+i*20; h = 210 if i % 10 == 0 else 150 if i % 5 == 0 else 95; dr.rectangle((x-2, 0, x+2, h), fill=(18, 18, 20))
    if i % 10 == 0: dr.text((x+10 if i < 300 else x-60, 215), str(i), font=f, fill=(18, 18, 20))
dr.text((100, 430), 'MM  ·  TIGRE STUDIO', font=f, fill=(255, 90, 31)); im.save('/tmp/ff_ruler.png')
rm = mat('steel', '#FFFFFF', .34, metal=.75); t = rm.node_tree; tx = t.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load('/tmp/ff_ruler.png'); t.links.new(tx.outputs['Color'], t.nodes['Principled BSDF'].inputs['Base Color'])
ru = box(0, 0, .006, 3.1, .28, .012, rm, .002); uv = ru.data.uv_layers.new(name='u') if not ru.data.uv_layers else ru.data.uv_layers[0]
for p in ru.data.polygons:
    for li in p.loop_indices: v = ru.data.vertices[ru.data.loops[li].vertex_index].co; uv.data[li].uv = (v.x/3.1+.5, v.y/.28+.5)
put(ru, -1.75, -2.35, 5, .006)
def lathe(name, P, m, seg=96):
    V = [(r*math.cos(2*math.pi*i/seg), r*math.sin(2*math.pi*i/seg), z) for r, z in P for i in range(seg)]; F = [(j*seg+i, j*seg+(i+1) % seg, (j+1)*seg+(i+1) % seg, (j+1)*seg+i) for j in range(len(P)-1) for i in range(seg)]
    F += [tuple(range(seg-1, -1, -1)), tuple((len(P)-1)*seg+i for i in range(seg))]; o = obj(name, V, F, m); o.data.set_sharp_from_angle(angle=math.radians(40)); return o
cm = mat('china', '#F3F1EC', .2, coat=.6)                          # espresso cup: 64 mm across, 58 mm tall
lathe('cup', [(.17, 0), (.185, .015), (.19, .03), (.27, .16), (.31, .36), (.32, .57), (.314, .58), (.305, .57), (.295, .36), (.255, .17), (.15, .06)], cm); lathe('coffee', [(.27, .40), (.2965, .42)], mat('coffee', '#2A1207', .08))
bpy.ops.mesh.primitive_torus_add(major_radius=.125, minor_radius=.028, major_segments=64, minor_segments=20, location=(.35, 0, .34), rotation=(math.pi/2, 0, 0)); h = bpy.context.object; h.scale = (.9, 1.15, 1); bpy.ops.object.shade_smooth(); h.data.materials.append(cm)
cu = bpy.data.objects.new('cupset', None); sc.collection.objects.link(cu)
for n0 in ('cup', 'coffee'): bpy.data.objects[n0].parent = cu
h.parent = cu; put(cu, .92, -1.42, -38, .016)

# table, sweep, light: low sun-like key from the left through a window shape, big soft box behind for the glazes
tb = mat('table', '#D9D3C7', .62, bump=.05, bs=3); bm = bmesh.new(); pts = [(-40, 0)]+[(9+6*math.sin(math.radians(5*i)), 6-6*math.cos(math.radians(5*i))) for i in range(19)]+[(15, 40)]
rows = [[bm.verts.new((x, y, z)) for y, z in pts] for x in (-60, 60)]
for i in range(len(pts)-1): bm.faces.new((rows[0][i], rows[1][i], rows[1][i+1], rows[0][i+1]))
me = bpy.data.meshes.new('table'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('table', me); sc.collection.objects.link(o); me.materials.append(tb); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('#E9EDF2'); w.node_tree.nodes['Background'].inputs[1].default_value = .30
def area(loc, sx, sy, p, col='#FFFFFF', tgt=(0, 0, .2)):
    l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = lin(col)[:3]; o = bpy.data.objects.new('a', l); sc.collection.objects.link(o); o.visible_camera = False; o.location = loc; o.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
area((-11, 4.5, 7.5), 1.7, 1.7, 2050, '#FFF1DE'); area((2, 9, 7), 9, 2.4, 420, '#F2F6FF'); area((9, -6, 6), 5, 5, 160)
cam = bpy.data.cameras.new('c'); c = bpy.data.objects.new('c', cam); sc.collection.objects.link(c); sc.camera = c
if VIEW == 'table': loc, tgt, cam.lens, fs = Vector((.5, -10.6, 7.9)), Vector((.42, .10, .15)), 51.5, 11
else: loc, tgt, cam.lens, fs = Vector((-.6, -6.6, 2.1)), Vector((.25, -.6, .42)), 70, 5.6
c.location = loc; c.rotation_euler = (tgt-loc).to_track_quat('-Z', 'Y').to_euler(); cam.dof.use_dof = True; cam.dof.focus_distance = (Vector((.4, -1.1, .1))-loc).length; cam.dof.aperture_fstop = fs
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 14; sc.cycles.transmission_bounces = 12; sc.cycles.sample_clamp_indirect = 6; sc.cycles.adaptive_threshold = .015
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'Khronos PBR Neutral'; sc.view_settings.exposure = float(E('EXP', 0)); sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('DONE', OUT)
