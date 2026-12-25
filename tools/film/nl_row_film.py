"""NODE LAB film shot: the ten seat-cluster joints from the page's own viewer models (node-lab/models/V01..V10.glb, exported from the
Grasshopper + Karamba3D study), stood in one row in a studio and passed by a slow tracking camera from V01 to V10, in Blender Cycles
(Dec 25 2026). Tigre Studio. The models keep the materials they carry on the page. Each glb already sits at its own place on one line
(0.8 m apart), so the row is the study's own layout.
usage: python3.11 tools/film/nl_row_film.py OUTDIR      env FN (60) F0 F1 FILM_W FILM_H FILM_SPP (1280 720 10)"""
import sys, os, math, glob
import bpy, mathutils
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
OUTD = sys.argv[1]; os.makedirs(OUTD, exist_ok=True)
FN = int(os.environ.get('FN', 60)); F0 = int(os.environ.get('F0', 0)); F1 = int(os.environ.get('F1', FN))
W = int(os.environ.get('FILM_W', 1280)); H = int(os.environ.get('FILM_H', 720)); SPP = int(os.environ.get('FILM_SPP', 10))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
for k in range(1, 11):
    bpy.ops.import_scene.gltf(filepath=os.path.join(REPO, 'node-lab', 'models', 'V%02d.glb' % k))
objs = [o for o in sc.objects if o.type == 'MESH']
for o in objs:
    for p in o.data.polygons: p.use_smooth = True
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35)); o.select_set(False)
bb = [o.matrix_world @ mathutils.Vector(v) for o in objs for v in o.bound_box]
lo = mathutils.Vector([min(p[i] for p in bb) for i in range(3)]); hi = mathutils.Vector([max(p[i] for p in bb) for i in range(3)])
print('bounds', lo, hi)
def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]; return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c] + [1]
bpy.ops.mesh.primitive_plane_add(size=400, location=((lo.x+hi.x)/2, 0, lo.z - .001)); fl = bpy.context.object
m = bpy.data.materials.new('floor'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = lin('#B8B3AA'); b.inputs['Roughness'].default_value = .85
fl.data.materials.append(m)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('#C9C4BB'); w.node_tree.nodes['Background'].inputs[1].default_value = .45
def area(name, loc, look, sx, sy, p, col='#FFFFFF'):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = lin(col)[:3]
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.visible_camera = False; o.location = loc
    o.rotation_euler = (mathutils.Vector(look) - mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
cx = (lo.x + hi.x) / 2; zc = (lo.z + hi.z) / 2; span = hi.x - lo.x
area('key', (cx - 1, -3.2, zc + 3.4), (cx, 0, zc), span * 1.1, 1.2, float(os.environ.get('KEY', 900)), '#FFF4E8')
area('rim', (cx + .5, 3.0, zc + 2.4), (cx, 0, zc), span * 1.1, .6, float(os.environ.get('RIM', 500)), '#DCE7FF')
area('fill', (cx, -4.5, zc + .6), (cx, 0, zc), span, 2.0, float(os.environ.get('FILL', 120)))
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
cam.lens = float(os.environ.get('LENS', 50)); cam.dof.use_dof = True; cam.dof.aperture_fstop = float(os.environ.get('FSTOP', 5.6))
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'Standard'
ease = lambda t: t*t*(3-2*t)
D = float(os.environ.get('DIST', 2.6)); EL = math.radians(float(os.environ.get('ELEV', 14))); AZ = math.radians(float(os.environ.get('AZ', -62)))
XA, XB = lo.x + .55, hi.x - .55; ZL = float(os.environ.get('LOOKZ', 0.0))
for f in range(F0, F1):
    t = ease(f / (FN - 1)); look = mathutils.Vector((XA + (XB - XA) * t, 0, zc + ZL))
    pos = look + mathutils.Vector((math.cos(AZ) * math.cos(EL), math.sin(AZ) * math.cos(EL), math.sin(EL))) * D
    co.location = pos; co.rotation_euler = (look - pos).to_track_quat('-Z', 'Y').to_euler(); cam.dof.focus_distance = (look - pos).length
    sc.render.filepath = os.path.join(OUTD, 'x_%03d.png' % f); bpy.ops.render.render(write_still=True); print('FRAME', f, flush=True)
print('DONE')
