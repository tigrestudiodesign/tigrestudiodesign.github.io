"""LATTICE TEXTILES film shot: 07 LATTICE GRADIENTE, the recipe's own sample mesh (TIGRE_LAB_07_LATTICE_GRADIENTE_CMF.glb, Drive), in Blender
Cycles (Dec 25 2026). Tigre Studio. The glb holds the sample in all three colourways (SIGNAL / GLACIER / OXIDE) with their own materials;
the camera slides low along the sample from the support end to the flex end while the colourway steps SIGNAL -> GLACIER -> OXIDE, one
camera for all three, lit the way the page describes its renders: one long key strip across the surface, one cool strip behind, 62 mm lens.
usage: python3.11 tools/film/lt07_lattice_film.py LAB07.glb OUTDIR      env FN (48) F0 F1 FILM_W FILM_H FILM_SPP (1280 720 10)"""
import sys, os, math
import bpy, mathutils
GLB, OUTD = sys.argv[1], sys.argv[2]; os.makedirs(OUTD, exist_ok=True)
FN = int(os.environ.get('FN', 48)); F0 = int(os.environ.get('F0', 0)); F1 = int(os.environ.get('F1', FN))
W = int(os.environ.get('FILM_W', 1280)); H = int(os.environ.get('FILM_H', 720)); SPP = int(os.environ.get('FILM_SPP', 10))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=GLB)
CW = ('SIGNAL', 'GLACIER', 'OXIDE'); G = {c: [o for o in sc.objects if o.name.startswith(c + '_')] for c in CW}
for c in CW:
    for o in G[c]:
        bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35)); o.select_set(False)
def bounds(objs):
    bb = [o.matrix_world @ mathutils.Vector(v) for o in objs for v in o.bound_box]
    return mathutils.Vector([min(p[i] for p in bb) for i in range(3)]), mathutils.Vector([max(p[i] for p in bb) for i in range(3)])
l0, h0 = bounds(G['SIGNAL'])
for c in CW[1:]:                                    # the glb lays the colourways side by side: put each one where SIGNAL sits
    l1, h1 = bounds(G[c]); d = (l0 + h0) / 2 - (l1 + h1) / 2; d.z = l0.z - l1.z
    for o in G[c]: o.location += d
bb = [o.matrix_world @ mathutils.Vector(v) for o in G['SIGNAL'] for v in o.bound_box]
lo = mathutils.Vector([min(p[i] for p in bb) for i in range(3)]); hi = mathutils.Vector([max(p[i] for p in bb) for i in range(3)]); ctr = (lo + hi) / 2
print('bounds', lo, hi)
def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]; return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c] + [1]
# cove under the sample
L = max(hi.x - lo.x, hi.y - lo.y)
bpy.ops.mesh.primitive_plane_add(size=L*40, location=(ctr.x, ctr.y, lo.z - .0002)); fl = bpy.context.object
m = bpy.data.materials.new('floor'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = lin('#BDB6A9'); b.inputs['Roughness'].default_value = .85
fl.data.materials.append(m)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('#CFC9BD'); w.node_tree.nodes['Background'].inputs[1].default_value = .2
def strip(loc, look, sx, sy, p, col='#FFFFFF'):
    l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p * k * k; l.color = lin(col)[:3]
    o = bpy.data.objects.new('l', l); sc.collection.objects.link(o); o.location = loc; o.visible_camera = False
    o.rotation_euler = (mathutils.Vector(look) - mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
k = L
strip((ctr.x - .2*k, ctr.y - 1.4*k, ctr.z + 1.1*k), ctr, 2.2*k, .25*k, float(os.environ.get('KEY', 22)), '#FFF4E6')      # long key strip across
strip((ctr.x + .3*k, ctr.y + 1.6*k, ctr.z + .7*k), ctr, 2.0*k, .2*k, float(os.environ.get('RIM', 18)), '#DCE8FF')        # cool strip behind
strip((ctr.x + 1.2*k, ctr.y - .8*k, ctr.z + 1.6*k), ctr, 1.2*k, 1.2*k, float(os.environ.get('FILL', 4)))                # soft fill
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
cam.lens = float(os.environ.get('LENS', 62)); cam.clip_start = .001; cam.dof.use_dof = True; cam.dof.aperture_fstop = float(os.environ.get('FSTOP', 11))
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'Standard'
ease = lambda t: t*t*(3-2*t)
D = float(os.environ.get('DIST', 2.4)); EL = math.radians(float(os.environ.get('ELEV', 24))); ZL = float(os.environ.get('LOOKZ', 0))
for f in range(F0, F1):
    t = f / (FN - 1); s = ease(t)
    cw = CW[min(2, int(t * 3 - 1e-9))] if t < 1 else 'OXIDE'
    for c in CW:
        for o in G[c]: o.hide_render = (c != cw)
    look = mathutils.Vector((lo.x + (hi.x - lo.x) * (.38 + .24 * s), ctr.y, ctr.z + ZL*L))       # slide from the support end to the flex end
    az = math.radians(-118 + 16 * s)
    pos = look + mathutils.Vector((math.cos(az) * math.cos(EL), math.sin(az) * math.cos(EL), math.sin(EL))) * D * L
    co.location = pos; co.rotation_euler = (look - pos).to_track_quat('-Z', 'Y').to_euler(); cam.dof.focus_distance = (look - pos).length
    sc.render.filepath = os.path.join(OUTD, 'x_%03d.png' % f); bpy.ops.render.render(write_still=True); print('FRAME', f, cw, flush=True)
print('DONE')
