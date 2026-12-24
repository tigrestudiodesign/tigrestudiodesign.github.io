"""TG-3 gripper · renders from the CAD solids (Dec 22 2026). Tigre Studio.
Reads parts.json and the per-part STLs exported in assembled position (mm, +Z to the wrist, fingertips at -Z).
usage: python3.11 tools/tg3_cad_render.py <out_dir_of_cad> <product|exploded|macro|hero|wrist|og> <out.png> [W H spp]   env CLAY=1
og: the share card (tg-3/img/og.jpg): the CAD gripper on its Ø38 test bar against a dark ink wall, no robot mesh.
env SUBD=1 rounds the robot forearm's decimated web mesh with one subdivision level (hero / wrist).
hero / wrist: the CAD gripper on the Asimov 1 left forearm (tg-3/data/asimov.glb, env ROBOT=path), wrist flange bottom at CAD z = +4 mm
(the plate top: the split adapter clamps the Ø38 wrist from z 4 to 21). Parts split from the CAD STL by tools/tg3_split_stl.py.
"""
import sys, os, json, math, re
import bpy, bmesh
from mathutils import Vector, Matrix
SRC, SHOT, OUT = sys.argv[1:4]
W, H, SPP = [int(v) for v in (sys.argv[4:7] or (2000, 1250, 64))]
CLAY = os.environ.get('CLAY') == '1'; EX = SHOT == 'exploded'; MM = .001
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]+[1]
def mat(n, col, rough=.5, metal=0, coat=0, spec=.5, grain=0, emit=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .15; b.inputs['Specular IOR Level'].default_value = spec
    if emit: b.inputs['Emission Color'].default_value = lin(col); b.inputs['Emission Strength'].default_value = emit
    if grain:
        n1 = nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 3200; n1.inputs['Detail'].default_value = 5
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = grain; bp.inputs['Distance'].default_value = .0002
        nt.links.new(n1.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
M = dict(graphite=mat('graphite', '#303136', .45, coat=.2, grain=.08), amber=mat('amber', '#E08A2E', .38, .55, grain=.06), black=mat('silicone', '#121214', .75, spec=.3),
         steel=mat('steel', '#B9BDC4', .24, 1), light=mat('light', '#FFB25A', .3, emit=2.2))
if CLAY: M = {k: mat('clay '+k, '#C9C6C0', .7) for k in M}
Zs = [(r'clamp_bolt', 100), (r'adapter', 78), (r'plate_bolts', 60), (r'lock_ring|ring_mark', 50), (r'plate$', 32), (r'neck_bolts', 0), (r'neck$', 16), (r'upper_shell|light|gland|right_|left_', 0),
      (r'seal', -9), (r'lower_shell', -19), (r'case_bolts', -36), (r'palm$', -40), (r'palm_screws', -49), (r'f\d_clevis|f\d_foot', -58), (r'f\d_pin', -58), (r'f\d_(outer|inner)', -72), (r'f\d_(low|clip)', -72), (r'f\d_(block|screw)', -90), (r'f\d_(insert)', -90), (r'f\d_pad', -90)]
FD = {'1': Vector((50, 6, 0)), '2': Vector((19, 6, 0)), '3': Vector((-54, -6, 0))}   # three rows, so no finger hides another
def off(b, mn, mx):
    if not EX: return Vector()
    v = Vector((0, 0, next((z for p, z in Zs if re.match(p, b)), 0)))
    if b.startswith('right_'): v.x += 20 if 'cover' in b else 34
    if b.startswith('left_'): v.x -= 20 if 'cover' in b else 34
    if b.startswith('gland'): v.y += 16
    f = re.match(r'f(\d)_(\w+)', b)
    if f:
        i, k = f.groups(); v += FD[i]; s = 1 if i != '3' else -1
        if k == 'outer': v.y += 9*s
        if k == 'pad': v.y -= 13*s
        if k == 'insert': v.y -= 7*s
        if k.startswith('screw'): v.y += 15*s
        if k.startswith('foot'): v.z += 12
        if k.startswith(('pin', 'low')): v.x += 22
    return v
ROT = Matrix.Rotation(math.radians(-90), 4, 'Y') if EX else Matrix.Identity(4)   # exploded: the axis lies flat, wrist left, fingertips right
objs = []
for p in json.load(open(os.path.join(SRC, 'parts.json')))['parts']:
    bpy.ops.wm.stl_import(filepath=os.path.join(SRC, p['file'])); o = bpy.context.object; o.name = p['body']; me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(me); bm.free()
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(28)); me.materials.clear(); me.materials.append(M[p['role']])
    o.matrix_world = ROT @ Matrix.Translation(off(p['body'], p['min'], p['max'])*MM) @ Matrix.Scale(MM, 4); objs.append(o)
ON_ROBOT = SHOT in ('hero', 'wrist') and os.environ.get('NOROBOT') != '1'   # NOROBOT=1: the CAD gripper on its smooth Ø38 test bar instead of the decimated robot mesh
# the robot's own covers and frame are painted plastic: matte, so the decimated web mesh's small dents don't catch hot highlights
M_RC = mat('robot cover', '#E08A2E', .62, spec=.25); M_RF = mat('robot frame', '#303136', .55, spec=.35)
if ON_ROBOT:   # the robot's own left forearm (elbow link + wrist link), moved into the gripper's frame
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.environ.get('ROBOT', os.path.join(os.path.dirname(__file__), '..', 'tg-3', 'data', 'asimov.glb')))
    new = [o for o in bpy.data.objects if o not in before]
    keep = [o for o in new if o.type == 'MESH' and re.match(r'left_(elbow_link|wrist_yaw_link)', o.name)]
    for o in new:
        if o not in keep and o.type == 'MESH': bpy.data.objects.remove(o, do_unlink=True)
    # web glb is Y-up in Blender: -90 deg about X gives Z-up; left wrist flange bottom sits at (-.0284, .1624, .6125)
    T = (Matrix.Translation((0, 0, .004)) @ Matrix.Rotation(math.radians(float(os.environ.get('ARM_ROT', -100))), 4, 'Z')
         @ Matrix.Translation((.0284, -.1624, -.6125)) @ Matrix.Rotation(math.radians(-90), 4, 'X'))
    for o in keep:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = T @ mw
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        for pg in o.data.polygons: pg.use_smooth = True
        if os.environ.get('SUBD') == '1': sd = o.modifiers.new('sd', 'SUBSURF'); sd.levels = sd.render_levels = 1
        wn = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); wn.keep_sharp = True; wn.weight = 50   # smooth its facets, keep its edges
        o.data.materials.clear(); o.data.materials.append(M['graphite'] if CLAY else {'dark': M['black'], 'cover': M_RC}.get(o.name.split('__')[-1].split('.')[0], M_RF))
        objs.append(o)
if not EX and not ON_ROBOT:   # Ø38 test bar in the clamp, runs out of frame
    bpy.ops.mesh.primitive_cylinder_add(radius=.019, depth=.4, vertices=128, location=(0, 0, .2075)); o = bpy.context.object; bpy.ops.object.shade_smooth_by_angle(angle=.5)
    o.data.materials.append(mat('bar', '#1B1C1F' if not CLAY else '#C9C6C0', .35, coat=.4)); objs.append(o)
bpy.context.view_layer.update()
allc = [o.matrix_world @ Vector(c) for o in objs if o.name != 'Cylinder' and not o.name.startswith('left_') for c in o.bound_box]
lo = Vector(min(c[i] for c in allc) for i in range(3)); hi = Vector(max(c[i] for c in allc) for i in range(3)); ctr = (lo+hi)/2; print('bounds', lo, hi)
prod = bpy.data.collections.new('product')
for o in objs: prod.objects.link(o)
# backdrop: one wall, amber, falling off to the corners
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, .55, 0), rotation=(math.radians(90), 0, 0)); wl = bpy.context.object
wm = mat('wall', ('#2A2A2E' if SHOT == 'og' else '#C9691B') if not CLAY else '#8E8B86', .95, spec=.05); wl.data.materials.append(wm)
w = bpy.data.worlds.new('w'); w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = lin('#C9A98A' if not CLAY else '#BBBBBB'); bg.inputs[1].default_value = .22; sc.world = w
if SHOT == 'og':   # a soft warm glow on the wall right behind the gripper (where the camera ray meets the wall), so the dark product separates
    nt = wm.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); gr = nt.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
    S = 3.2; mp.inputs['Scale'].default_value = (S, S, S); mp.inputs['Location'].default_value = (-.34 * S, .17 * S, 0)   # Mapping scales, then adds: centre = -Location/Scale (lesson cove-gradient-mapping)
    rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = lin('#1C1C1F'); rp.color_ramp.elements[1].color = lin('#6A5442'); rp.color_ramp.elements[1].position = .9
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], gr.inputs['Vector']); nt.links.new(gr.outputs['Color'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], b.inputs['Base Color'])
def soft(loc, look, sx, sy, p, col='#FFFFFF', only=False, spread=180):
    l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = lin(col)[:3]; l.spread = math.radians(spread)
    o = bpy.data.objects.new('l', l); bpy.context.collection.objects.link(o); o.location = loc; o.visible_camera = False
    o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if only: o.light_linking.receiver_collection = prod
k = 1.7 if EX else 1; c = ctr
soft(c+Vector((-.34, -.36, .34))*k, c, .34*k, .34*k, 11*k*k, '#FFF6EA', only=True)
soft(c+Vector((.42, -.30, .02))*k, c, .16*k, .5*k, 5*k*k, '#FFFFFF', only=True)
soft(c+Vector((-.30, .22, .10))*k, c, .08*k, .5*k, 7*k*k, '#FFE6C8', only=True)
soft(c+Vector((.30, .24, .16))*k, c, .08*k, .5*k, 7*k*k, '#FFFFFF', only=True)
soft(c+Vector((-.1, -.1, .5))*k, c+Vector((0, .5, 0)), .5, .3, 9*k*k, '#FFFFFF')
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co; cam.clip_start = .005
def aim(loc, look, lens, f=None):
    co.location = loc; d = Vector(look)-Vector(loc); co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens
    if f: cam.dof.use_dof = True; cam.dof.focus_distance = d.length-.02; cam.dof.aperture_fstop = f
if SHOT == 'product': aim(Vector((-.29, -.55, .02)), (.004, 0, -.056), 84, 16)
if SHOT == 'macro': aim(Vector((-.13, -.21, -.055)), (.002, 0, -.088), 85, 14)
if SHOT == 'hero': aim(Vector((.36, -.60, .045)), (.001, 0, -.057), 96, 7)
if SHOT == 'og': aim(Vector((-.30, -.50, .04)), (.004, 0, -.068), 76, 11)
if SHOT == 'wrist': aim(Vector((-.15, -.26, .030)), (.002, 0, -.007), 90, 4)
if EX: aim(c+Vector((-.16, -.86, .30)), c, 84)
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(os.environ.get('EXPO', -.75))
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
from bpy_extras.object_utils import world_to_camera_view as wv
an = {}
for o in objs:
    q = sum((o.matrix_world @ Vector(v) for v in o.bound_box), Vector())/8; p = wv(sc, co, q); an[o.name] = [round(p.x*100, 2), round(100-p.y*100, 2)]
json.dump(an, open(OUT+'.json', 'w')); print('DONE', OUT)
