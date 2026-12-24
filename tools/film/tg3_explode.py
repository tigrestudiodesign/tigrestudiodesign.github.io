"""TG-3 film shot: the 91 CAD parts of the gripper come apart along the assembly axis while the camera eases back, Blender Cycles.
Same materials, lights, amber wall and explode offsets as the page's exploded view (tools/tg3_cad_render.py, shot 'exploded').
Geometry: TG-3_gripper.fbx (Drive, the CAD's per-body export, 91 bodies, metres). That export predates the 48 x 40 mm collar,
so its round neck is replaced here by the collar at the page's numbers: 48 x 40 mm rounded square, 8 mm tall (z -14 to -6),
Ø13 cable bore and four Ø3.4 bolt holes on the 12 mm radius where the FBX's neck bolts sit.
Run: python3 tools/film/tg3_explode.py TG-3_gripper.fbx   Env: FW FH FSPP FN FONLY FOUT (frame path with %03d)"""
import bpy, bmesh, math, os, re, sys
from mathutils import Vector, Matrix
FBX = sys.argv[-1]
W = int(os.environ.get('FW', 1280)); H = int(os.environ.get('FH', 720)); SPP = int(os.environ.get('FSPP', 10))
NF = int(os.environ.get('FN', 48)); ONLY = os.environ.get('FONLY'); OUT = os.environ.get('FOUT', '/tmp/tg3film/fr/x_%03d.png')
MM = .001
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.fbx(filepath=FBX)
for o in list(sc.objects):
    if o.type != 'MESH': bpy.data.objects.remove(o, do_unlink=True)
for o in sc.objects:   # bake each part's transform into its mesh (metres, +Z to the wrist, fingertips at -Z)
    o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4)

# the collar at the page's size replaces the export's round neck
old = bpy.data.objects['neck']; bpy.data.objects.remove(old, do_unlink=True)
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1.0)
bmesh.ops.scale(bm, vec=(48*MM, 40*MM, 8*MM), verts=bm.verts)
bmesh.ops.translate(bm, vec=(0, 0, -10*MM), verts=bm.verts)
vert_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1e-6]
bmesh.ops.bevel(bm, geom=vert_edges, offset=7*MM, segments=12, affect='EDGES', profile=.5)
me = bpy.data.meshes.new('neck'); bm.to_mesh(me); bm.free()
neck = bpy.data.objects.new('neck', me); sc.collection.objects.link(neck)
def cutter(x, y, r):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=20*MM, vertices=48, location=(x, y, -10*MM)); return bpy.context.object
cuts = [cutter(0, 0, 6.5*MM)] + [cutter(12*MM*math.cos(a), 12*MM*math.sin(a), 1.7*MM) for a in (0, math.pi/2, math.pi, 3*math.pi/2)]
for c in cuts:
    b = neck.modifiers.new('cut', 'BOOLEAN'); b.object = c; b.operation = 'DIFFERENCE'; b.solver = 'EXACT'
    bpy.context.view_layer.objects.active = neck; bpy.ops.object.modifier_apply(modifier=b.name)
    bpy.data.objects.remove(c, do_unlink=True)
bv = neck.modifiers.new('edge', 'BEVEL'); bv.width = .8*MM; bv.segments = 3; bv.limit_method = 'ANGLE'
bpy.context.view_layer.objects.active = neck; bpy.ops.object.modifier_apply(modifier=bv.name)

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
def role(b):   # tools/tg3_built_parts.py
    if re.match(r'plate$|ring_mark|adapter_mark|f\d_clevis', b): return 'amber'
    if b == 'light': return 'light'
    if re.match(r'seal|palm$|gland|f\d_pad', b): return 'black'
    if re.search(r'bolt|screw|lock_ring|f\d_pin|f\d_clip|f\d_low|f\d_foot', b): return 'steel'
    return 'graphite'
# explode offsets, mm: tools/tg3_cad_render.py
Zs = [(r'clamp_bolt', 100), (r'adapter', 78), (r'plate_bolts', 60), (r'lock_ring|ring_mark', 50), (r'plate$', 32), (r'neck_bolts', 0), (r'neck$', 16), (r'upper_shell|light|gland|right_|left_', 0),
      (r'seal', -9), (r'lower_shell', -19), (r'case_bolts', -36), (r'palm$', -40), (r'palm_screws', -49), (r'f\d_clevis|f\d_foot', -58), (r'f\d_pin', -58), (r'f\d_(outer|inner)', -72), (r'f\d_(low|clip)', -72), (r'f\d_(block|screw)', -90), (r'f\d_(insert)', -90), (r'f\d_pad', -90)]
FD = {'1': Vector((50, 6, 0)), '2': Vector((19, 6, 0)), '3': Vector((-54, -6, 0))}
def off(b):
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
ROT = Matrix.Rotation(math.radians(-90), 4, 'Y')   # the axis lies flat: wrist left, fingertips right
objs = []
for o in list(sc.objects):
    if o.type != 'MESH': continue
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7); bm.to_mesh(me); bm.free()
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(28)); o.select_set(False)
    me.materials.clear(); me.materials.append(M[role(o.name)]); objs.append((o, off(o.name)))
print('parts', len(objs))
def place(e):
    for o, v in objs: o.matrix_world = ROT @ Matrix.Translation(v*e*MM)
def bounds(e):
    place(e); bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o, _ in objs for c in o.bound_box]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])
lo0, hi0 = bounds(0); lo1, hi1 = bounds(1); C0 = (lo0+hi0)/2; C1 = (lo1+hi1)/2
print('assembled', lo0, hi0, 'exploded', lo1, hi1)
prod = bpy.data.collections.new('product'); sc.collection.children.link(prod)
for o, _ in objs: prod.objects.link(o)
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, .55, 0), rotation=(math.radians(90), 0, 0)); wl = bpy.context.object
wl.data.materials.append(mat('wall', '#C9691B', .95, spec=.05))
w = bpy.data.worlds.new('w'); w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = lin('#C9A98A'); bg.inputs[1].default_value = .22; sc.world = w
def soft(loc, look, sx, sy, p, col='#FFFFFF', only=False):
    l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = lin(col)[:3]
    o = bpy.data.objects.new('l', l); sc.collection.objects.link(o); o.location = loc; o.visible_camera = False
    o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if only: o.light_linking.receiver_collection = prod
k = 1.7; c = C1
soft(c+Vector((-.34, -.36, .34))*k, c, .34*k, .34*k, 11*k*k, '#FFF6EA', only=True)
soft(c+Vector((.42, -.30, .02))*k, c, .16*k, .5*k, 5*k*k, '#FFFFFF', only=True)
soft(c+Vector((-.30, .22, .10))*k, c, .08*k, .5*k, 7*k*k, '#FFE6C8', only=True)
soft(c+Vector((.30, .24, .16))*k, c, .08*k, .5*k, 7*k*k, '#FFFFFF', only=True)
soft(c+Vector((-.1, -.1, .5))*k, c+Vector((0, .5, 0)), .5, .3, 9*k*k, '#FFFFFF')
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.clip_start = .005; cam.lens = 84
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(os.environ.get('EXPO', -.75))
D0 = Vector((-.16, -.86, .30)).normalized(); D1 = Vector((-.05, -.86, .22)).normalized()   # from the wrist-side 3/4 swinging toward the front
R0 = float(os.environ.get('FR0', .42)); R1 = float(os.environ.get('FR1', .93))
frames = [int(ONLY)] if ONLY else range(NF)
for i in frames:
    t = i/max(1, NF-1)
    u = min(1, max(0, (t-.14)/.66)); e = u*u*(3-2*u)          # hold assembled, come apart, hold exploded
    s = t*t*(3-2*t)
    place(e); ct = C0*(1-e)+C1*e
    d = (D0*(1-s)+D1*s).normalized(); R = R0*(1-e)+R1*e
    lk = ct+Vector((0, 0, R*(float(os.environ.get('FUP0', .024))*(1-e)+float(os.environ.get('FUP1', .008))*e)))   # frame the part low, clear of the headline
    co.location = lk+d*R; co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = OUT % i; bpy.ops.render.render(write_still=True)
    print('frame', i, 'explode', round(e, 3), flush=True)
