"""NODE LAB film shot: V01 CROMO LUG, the study's champion joint (most stiffness per gram), from the page's own viewer model
node-lab/models/V01.glb, orbited close in Blender Cycles (Dec 25 2026). Tigre Studio. Finishes follow the page's CMF table for V01:
cast 4130 lug in satin clear powder (25-35 GU), 4130 tubes in gloss green enamel #175B43 (>= 85 GU), gloss-black seat tube #121416.
The viewer's PASS badge is left out; the white analysis supports at the tube ends stay out of frame.
usage: python3.11 tools/film/nl_v01_orbit.py OUTDIR      env FN (48) F0 F1 FILM_W FILM_H FILM_SPP (1280 720 10) ARC (degrees, 44)"""
import sys, os, math
import bpy, bmesh, mathutils
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
OUTD = sys.argv[1]; os.makedirs(OUTD, exist_ok=True)
FN = int(os.environ.get('FN', 48)); F0 = int(os.environ.get('F0', 0)); F1 = int(os.environ.get('F1', FN))
W = int(os.environ.get('FILM_W', 1280)); H = int(os.environ.get('FILM_H', 720)); SPP = int(os.environ.get('FILM_SPP', 10))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=os.path.join(REPO, 'node-lab', 'models', 'V01.glb'))
o = [x for x in sc.objects if x.type == 'MESH'][0]; me = o.data
def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]; return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c] + [1]
def mat(n, col, rough, metal=0, coat=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .05; return m
# badge (material 0) out
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == 0], context='FACES'); bm.to_mesh(me); bm.free()
new = [None, mat('support', '#D9D6D0', .6), mat('tube', '#175B43', .14, coat=1), mat('seat', '#121416', .12, coat=1), mat('lug', '#A5A5A7', .32, metal=1)]
for i in range(1, 5): me.materials[i] = new[i]
for p in me.polygons: p.use_smooth = True
bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35)); o.select_set(False)
NODE = mathutils.Vector((-.015, 0, .0))                     # the lug sits at the origin of the model (material 4 bounds)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = lin(os.environ.get('BG', '#C9B3A8')); w.node_tree.nodes['Background'].inputs[1].default_value = float(os.environ.get('BGS', .9))
def area(name, loc, sx, sy, p, col='#FFFFFF'):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = lin(col)[:3]
    ob = bpy.data.objects.new(name, l); sc.collection.objects.link(ob); ob.visible_camera = False; ob.location = loc
    ob.rotation_euler = (NODE - mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return ob
area('key', (-.9, -1.0, 1.0), 1.2, .25, float(os.environ.get('KEY', 60)), '#FFF4E8')        # long strip: one clean highlight down the tubes
area('rim', (.8, 1.0, .5), 1.0, .2, float(os.environ.get('RIM', 35)), '#DCE7FF')
area('fill', (1.0, -.9, -.2), .8, .8, float(os.environ.get('FILL', 10)))
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
cam.lens = float(os.environ.get('LENS', 85)); cam.clip_start = .01; cam.dof.use_dof = True; cam.dof.aperture_fstop = float(os.environ.get('FSTOP', 4))
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 8
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'Standard'
ease = lambda t: t*t*(3-2*t)
D = float(os.environ.get('DIST', .9)); EL = math.radians(float(os.environ.get('ELEV', 8))); ARC = math.radians(float(os.environ.get('ARC', 44)))
A0 = math.radians(float(os.environ.get('AZ0', -110))); LOOK = NODE + mathutils.Vector((0, 0, float(os.environ.get('LOOKZ', .02))))
for f in range(F0, F1):
    t = ease(f / (FN - 1)); az = A0 + ARC * t
    pos = LOOK + mathutils.Vector((math.cos(az) * math.cos(EL), math.sin(az) * math.cos(EL), math.sin(EL))) * D
    co.location = pos; co.rotation_euler = (LOOK - pos).to_track_quat('-Z', 'Y').to_euler(); cam.dof.focus_distance = (LOOK - pos).length
    sc.render.filepath = os.path.join(OUTD, 'x_%03d.png' % f); bpy.ops.render.render(write_still=True); print('FRAME', f, flush=True)
print('DONE')
