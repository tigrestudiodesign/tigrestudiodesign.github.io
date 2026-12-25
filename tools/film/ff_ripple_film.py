"""FOUND FORMS film shot: 05 RIPPLE PLATE, built in Blender from the page's own ripple rule (found-forms/live.js, the same field as the
Grasshopper definition: every vertex measures its distance to a drop, the distance goes through a cosine that fades with distance,
and the vertex moves in Z). The plate turns while the rule changes from ONE DROP to TWO DROPS, so the two interfering fields form
on screen. Cast translucent orange resin, gloss, in a studio cove, Blender Cycles (Dec 25 2026). Tigre Studio.
Plate size is not stated on the page; the render is unitless.
usage: python3.11 tools/film/ff_ripple_film.py OUTDIR      env FN (48) F0 F1 FILM_W FILM_H FILM_SPP (1280 720 12) FREQ (5) AMP (55)"""
import sys, os, math
import bpy, bmesh, mathutils
OUTD = sys.argv[1]; os.makedirs(OUTD, exist_ok=True)
FN = int(os.environ.get('FN', 48)); F0 = int(os.environ.get('F0', 0)); F1 = int(os.environ.get('F1', FN))
W = int(os.environ.get('FILM_W', 1280)); H = int(os.environ.get('FILM_H', 720)); SPP = int(os.environ.get('FILM_SPP', 12))
FREQ = float(os.environ.get('FREQ', 5)); AMP = float(os.environ.get('AMP', 55)); N = int(os.environ.get('GRID', 180))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def field(x, y, drops):                                  # live.js ripple rule
    z = 0.0
    for ax, ay in drops:
        d = math.hypot(x - ax, y - ay); z += math.cos(d * FREQ * math.pi) * max(0.0, 1 - d / 1.45)
    return z * AMP / 100 * .26 / len(drops)
ONE, TWO = [(0, 0)], [(-.55, -.4), (.6, .45)]
me = bpy.data.meshes.new('plate'); V = []; Fc = []
for i in range(N + 1):
    for j in range(N + 1):
        V.append((i / N * 2 - 1, j / N * 2 - 1, 0))
for i in range(N):
    for j in range(N):
        a = i * (N + 1) + j; Fc.append((a, a + N + 1, a + N + 2, a + 1))
me.from_pydata(V, [], Fc); me.update()
plate = bpy.data.objects.new('plate', me); sc.collection.objects.link(plate)
for p in me.polygons: p.use_smooth = True
sol = plate.modifiers.new('t', 'SOLIDIFY'); sol.thickness = .05; sol.offset = -1; sol.use_even_offset = True
bev = plate.modifiers.new('b', 'BEVEL'); bev.width = .012; bev.segments = 3; bev.limit_method = 'ANGLE'
def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]; return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c] + [1]
m = bpy.data.materials.new('resin'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = lin('#FF6A1A'); b.inputs['Roughness'].default_value = .08
b.inputs['Transmission Weight'].default_value = .55; b.inputs['IOR'].default_value = 1.5
b.inputs['Subsurface Weight'].default_value = .25; b.inputs['Subsurface Radius'].default_value = (1, .4, .2); b.inputs['Subsurface Scale'].default_value = .05
plate.data.materials.append(m)
plate.location.z = .21
# cove
bm = bmesh.new(); R = 3.0
pts = [(-30, 0)] + [(4 + R * math.sin(math.radians(90 * i / 24)), R - R * math.cos(math.radians(90 * i / 24))) for i in range(25)] + [(4 + R, 30)]
rows = [[bm.verts.new((x, y, z)) for y, z in pts] for x in (-40, 40)]
for i in range(len(pts) - 1): bm.faces.new((rows[0][i], rows[1][i], rows[1][i+1], rows[0][i+1]))
cm = bpy.data.meshes.new('cove'); bm.to_mesh(cm); bm.free()
for p in cm.polygons: p.use_smooth = True
cove = bpy.data.objects.new('cove', cm); sc.collection.objects.link(cove)
mc = bpy.data.materials.new('cove'); mc.use_nodes = True; bc = mc.node_tree.nodes['Principled BSDF']; bc.inputs['Base Color'].default_value = lin('#BDB6AA'); bc.inputs['Roughness'].default_value = .9
cove.data.materials.append(mc)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('#E4DED2'); w.node_tree.nodes['Background'].inputs[1].default_value = .2
def area(name, loc, sx, sy, p, col='#FFFFFF'):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = lin(col)[:3]
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.visible_camera = False; o.location = loc
    o.rotation_euler = (mathutils.Vector((0, 0, .35)) - mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
area('key', (-3.2, -2.6, 4.2), 3.5, 1.0, float(os.environ.get('KEY', 380)), '#FFF4E6')
area('rim', (2.2, 3.4, 2.2), 3.0, .6, float(os.environ.get('RIM', 300)), '#DCE7FF')
area('fill', (3.4, -2.4, 1.5), 2.4, 2.4, float(os.environ.get('FILL', 50)))
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
cam.lens = float(os.environ.get('LENS', 50)); cam.dof.use_dof = True; cam.dof.aperture_fstop = 8
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 8
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'Standard'
ease = lambda t: t * t * (3 - 2 * t)
for f in range(F0, F1):
    t = f / (FN - 1); k = ease(min(1, max(0, (t - .2) / .6)))
    for v in me.vertices:
        x, y = v.co.x, v.co.y; v.co.z = field(x, y, ONE) * (1 - k) + field(x, y, TWO) * k
    me.update()
    plate.rotation_euler.z = math.radians(-20 + 50 * ease(t))
    look = mathutils.Vector((0, .1, .3)); el = math.radians(float(os.environ.get('ELEV', 34))); az = math.radians(-100); D = float(os.environ.get('DIST', 6.3))
    co.location = look + mathutils.Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))) * D
    co.rotation_euler = (look - co.location).to_track_quat('-Z', 'Y').to_euler(); cam.dof.focus_distance = D
    sc.render.filepath = os.path.join(OUTD, 'x_%03d.png' % f); bpy.ops.render.render(write_still=True); print('FRAME', f, flush=True)
print('DONE')
