"""WORLD LOGOS 3D · T-01 desk light: Henry's own T mark (the 24 x 28 nav mark,
path M0 0H20.75A3.25 3.25 0 0 1 24 3.25V7H15.75V28H8.25V7H0Z) built as a product
with the page's 3D-type method (extrude, inset, bevel): front shell, rear cover,
aluminium spreader with two LED boards, two opal diffusers, a die-cast base, a
knurled dimmer and a foot pad. Real geometry, rendered in Blender Cycles.
Design concept: nothing here has been built or tested.

Run: /usr/bin/python3.11 tools/wl_tmark_lamp.py OUT.png MODE [W H SPP]
MODE: hero | exploded | clay | clayx      (pins for exploded go to OUT.json)
"""
import sys, math, json
import bpy, bmesh, mathutils

OUT = sys.argv[1]
MODE = sys.argv[2] if len(sys.argv) > 2 else 'hero'
W = int(sys.argv[3]) if len(sys.argv) > 3 else 1200
H = int(sys.argv[4]) if len(sys.argv) > 4 else 675
SPP = int(sys.argv[5]) if len(sys.argv) > 5 else 32
CLAY = MODE.startswith('clay')
EXPL = MODE in ('exploded', 'clayx')
S = 0.001          # mm -> m
U = 8.0            # 1 mark unit = 8 mm -> 192 x 224 mm
D = 24.0           # depth of each half (front shell, rear cover)
WALL = 2.5
Z0 = 10.0          # body sits 6 mm into the 16 mm base pocket
CX = 12 * U        # centre the mark on x = 0

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def t_outline(w=0.0, n_arc=24):
    """T outline in mm (x right, z up), inset by w. Counter-clockwise."""
    r = 3.25 * U - w
    cxa, cza = 20.75 * U, (28 - 3.25) * U
    top = 28 * U - w
    pts = [(w, top)]
    pts.append((20.75 * U, top))
    for k in range(1, n_arc):
        a = math.pi / 2 - (math.pi / 2) * k / n_arc
        pts.append((cxa + r * math.cos(a), cza + r * math.sin(a)))
    pts += [(24 * U - w, cza), (24 * U - w, 21 * U + w), (15.75 * U - w, 21 * U + w),
            (15.75 * U - w, w if w > 0 else 0), (8.25 * U + w, w if w > 0 else 0),
            (8.25 * U + w, 21 * U + w), (w, 21 * U + w)]
    pts = [(x - CX, z + Z0) for x, z in pts]
    pts.reverse()  # make CCW seen from -Y (front)
    return pts


def prism(name, outline, y0, y1):
    bm = bmesh.new()
    a = [bm.verts.new((x * S, y0 * S, z * S)) for x, z in outline]
    b = [bm.verts.new((x * S, y1 * S, z * S)) for x, z in outline]
    n = len(outline)
    bm.faces.new(a)
    bm.faces.new(list(reversed(b)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    return o


def box(name, x0, x1, y0, y1, z0, z1):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object; o.name = name
    o.scale = ((x1 - x0) * S, (y1 - y0) * S, (z1 - z0) * S)
    o.location = ((x0 + x1) / 2 * S, (y0 + y1) / 2 * S, (z0 + z1) / 2 * S)
    bpy.ops.object.transform_apply(location=True, scale=True, rotation=True)
    return o


def cyl(name, r, x, y, z0, z1, axis='Z', n=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=n, radius=r * S, depth=(z1 - z0) * S)
    o = bpy.context.object; o.name = name
    if axis == 'Z':
        o.location = (x * S, y * S, (z0 + z1) / 2 * S)
    else:  # along Y, z0/z1 are y range, y is z
        o.rotation_euler = (math.pi / 2, 0, 0)
        o.location = (x * S, (z0 + z1) / 2 * S, y * S)
    bpy.ops.object.transform_apply(location=True, scale=True, rotation=True)
    return o


def boolean(o, cutter, op='DIFFERENCE'):
    m = o.modifiers.new('b', 'BOOLEAN'); m.operation = op; m.object = cutter; m.solver = 'EXACT'
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(cutter)


def finish(o, width=1.2, seg=3, angle=30):
    bv = o.modifiers.new('bev', 'BEVEL'); bv.width = width * S; bv.segments = seg
    bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(angle); bv.harden_normals = True
    for p in o.data.polygons:
        p.use_smooth = True
    wn = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); wn.keep_sharp = True


# ---- diffuser slots (under each arm), shared by both halves ------------------
ARM_Z = 21 * U + Z0                         # underside of the bar
SLOTS = [(-CX + 10, -CX + 56), (CX - 56, CX - 10)]
SLOT_Y = 15.0                               # slot spans y -15..15 across the split

# ---- 01 front shell (y -24 .. -0.3), open at the back --------------------------
front = prism('front_shell', t_outline(), -D, -0.3)
pocket = prism('cut', t_outline(WALL), -D + WALL, 1.0)
boolean(front, pocket)
for x0, x1 in SLOTS:
    boolean(front, box('cut', x0, x1, -SLOT_Y, 2, ARM_Z - 5, ARM_Z + WALL + 0.5))
# four screw bosses moulded into the front shell
BOSSES = [(-CX + 22, ARM_Z + 30), (CX - 22, ARM_Z + 30), (-3.75 * U + 9, Z0 + 22), (3.75 * U - 9, Z0 + 22)]
for bx, bz in BOSSES:
    b = cyl('boss', 3.4, bx, bz, -D + WALL - 0.5, -0.8, axis='Y', n=32)
    h = cyl('cut', 1.25, bx, bz, -D + WALL + 2, 0, axis='Y', n=24)
    boolean(b, h)
    boolean(front, b, 'UNION')
finish(front)

# ---- 05 rear cover (y 0.3 .. 24), open at the front ---------------------------
rear = prism('rear_cover', t_outline(), 0.3, D)
pocket = prism('cut', t_outline(WALL), -1.0, D - WALL)
boolean(rear, pocket)
for x0, x1 in SLOTS:
    boolean(rear, box('cut', x0, x1, -2, SLOT_Y, ARM_Z - 5, ARM_Z + WALL + 0.5))
for bx, bz in BOSSES:
    c = cyl('collar', 3.6, bx, bz, 1.2, D - WALL + 0.5, axis='Y', n=32)
    h = cyl('cut', 1.7, bx, bz, -1, D + 2, axis='Y', n=24)
    boolean(c, h)
    boolean(rear, c, 'UNION')
    boolean(rear, cyl('cut', 3.0, bx, bz, D - 2.2, D + 2, axis='Y', n=32))  # counterbore
# cord exit at the foot of the stem, back face
boolean(rear, cyl('cut', 3.2, 0, Z0 + 14, D - 4, D + 2, axis='Y', n=32))
finish(rear)

# ---- 03 diffusers: opal PC, seated 0.8 mm up in the slots ----------------------
diffs = []
for i, (x0, x1) in enumerate(SLOTS):
    d = box('diffuser_%d' % i, x0 + 0.4, x1 - 0.4, -SLOT_Y + 0.4, SLOT_Y - 0.4, ARM_Z + 0.8, ARM_Z + 3.8)
    finish(d, width=0.8, seg=2)
    diffs.append(d)

# ---- 02 spreader + LED boards --------------------------------------------------
spread = box('spreader', -CX + 6, CX - 6, -11, 11, ARM_Z + 9, ARM_Z + 13)
finish(spread, width=0.5, seg=2)
boards, leds = [], []
for i, (x0, x1) in enumerate(SLOTS):
    b = box('board_%d' % i, x0 + 2, x1 - 2, -9, 9, ARM_Z + 7.4, ARM_Z + 9)
    boards.append(b)
    for k in range(6):
        lx = x0 + 6 + k * (x1 - x0 - 12) / 5
        for ly in (-4.5, 4.5):
            leds.append(box('led', lx - 1.5, lx + 1.5, ly - 1.5, ly + 1.5, ARM_Z + 6.6, ARM_Z + 7.4))

# ---- 04 base: die-cast zinc, rounded plan, stem pocket -------------------------
BW, BD, BH = 150.0, 104.0, 16.0
bm = bmesh.new()
R = 12.0
plan = []
for (cx_, cy_, a0) in ((BW / 2 - R, -BD / 2 + R, -90), (BW / 2 - R, BD / 2 - R, 0), (-BW / 2 + R, BD / 2 - R, 90), (-BW / 2 + R, -BD / 2 + R, 180)):
    for k in range(13):
        a = math.radians(a0 + 90 * k / 12)
        plan.append((cx_ + R * math.cos(a), cy_ + R * math.sin(a)))
lo = [bm.verts.new((x * S, y * S, 1.5 * S)) for x, y in plan]
hi = [bm.verts.new((x * S, y * S, BH * S)) for x, y in plan]
bm.faces.new(list(reversed(lo))); bm.faces.new(hi)
for i in range(len(plan)):
    j = (i + 1) % len(plan)
    bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new('base'); bm.to_mesh(me); bm.free()
base = bpy.data.objects.new('base', me); sc.collection.objects.link(base)
boolean(base, box('cut', -3.75 * U - 0.3, 3.75 * U + 0.3, -D - 0.3, D + 0.3, Z0, BH + 2))
finish(base, width=1.6, seg=4, angle=40)

pad = box('foot_pad', -BW / 2 + 5, BW / 2 - 5, -BD / 2 + 5, BD / 2 - 5, 0, 1.5)
finish(pad, width=0.6, seg=2)

# ---- 06 knurled dimmer: 48 straight flutes on a 24 mm knob ----------------------
KX, KY = 52.0, -14.0
bm = bmesh.new()
NF = 48
ring = []
for k in range(NF * 4):
    a = 2 * math.pi * k / (NF * 4)
    r = 12.0 if (k % 4) in (0, 1) else 11.35
    ring.append((KX + r * math.cos(a), KY + r * math.sin(a)))
z_lo, z_hi = BH, BH + 13
lo = [bm.verts.new((x * S, y * S, z_lo * S)) for x, y in ring]
hi = [bm.verts.new((x * S, y * S, z_hi * S)) for x, y in ring]
bm.faces.new(list(reversed(lo))); bm.faces.new(hi)
for i in range(len(ring)):
    j = (i + 1) % len(ring)
    bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new('knob'); bm.to_mesh(me); bm.free()
knob = bpy.data.objects.new('knob', me); sc.collection.objects.link(knob)
finish(knob, width=0.35, seg=2, angle=20)
cap = cyl('knob_cap', 10.6, KX, KY, z_hi - 0.01, z_hi + 1.2, n=96)
finish(cap, width=0.5, seg=3)
dot = cyl('knob_dot', 1.1, KX, KY + 7.0, z_hi + 1.15, z_hi + 1.45, n=24)


# ---- materials -----------------------------------------------------------------
def srgb(h):
    h = h.lstrip('#'); c = [int(h[k:k + 2], 16) / 255 for k in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1,)


def mat(name, hexc, rough, spec=0.5, metal=0.0, trans=0.0, sss=0.0, emit=None, aniso=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = srgb(hexc)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = spec
    b.inputs['Metallic'].default_value = metal
    b.inputs['Anisotropic'].default_value = aniso
    if trans:
        b.inputs['Transmission Weight'].default_value = trans
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = (1, 0.9, 0.8)
        b.inputs['Subsurface Scale'].default_value = 0.004
    if emit:
        b.inputs['Emission Color'].default_value = srgb(emit[0])
        b.inputs['Emission Strength'].default_value = emit[1]
    return m


def tex_bump(m, scale, strength):
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 2
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = 0.0002
    nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])


if CLAY:
    clay = mat('clay', '#BDB6AA', 0.6, spec=0.4)
    M = dict(front=clay, rear=clay, diff=clay, spread=clay, board=clay, led=clay, base=clay, pad=clay, knob=clay, dot=clay)
else:
    on = MODE == 'hero'
    orange = mat('pcabs_orange', '#FF5A1F', 0.42, spec=0.25)
    tex_bump(orange, 9000, 0.06)
    ink = mat('pcabs_ink', '#0B0B0C', 0.7, spec=0.2)
    tex_bump(ink, 9000, 0.08)
    M = dict(
        front=orange, rear=ink,
        diff=mat('opal_pc', '#F4F1EA', 0.35, spec=0.4, sss=0.6, emit=('#FFD9A8', 16.0) if on else None),
        spread=mat('alu_6063', '#B9BCBF', 0.32, metal=1.0, aniso=0.5),
        board=mat('mcpcb', '#EDEDEA', 0.4, spec=0.4),
        led=mat('led', '#F6E27A', 0.3, spec=0.5),
        base=mat('zinc_ink_powder', '#1A1A1C', 0.55, spec=0.3),
        pad=mat('silicone', '#3A3A3C', 0.8, spec=0.15),
        knob=mat('alu_bead', '#C9CCCE', 0.28, metal=1.0),
        dot=mat('dot', '#FF5A1F', 0.4, spec=0.3),
    )

for o, k in [(front, 'front'), (rear, 'rear'), (spread, 'spread'), (base, 'base'), (pad, 'pad'), (knob, 'knob'), (cap, 'knob'), (dot, 'dot')] + \
        [(d, 'diff') for d in diffs] + [(b, 'board') for b in boards] + [(l, 'led') for l in leds]:
    o.data.materials.clear(); o.data.materials.append(M[k])

# ---- explode along one axis (Y, front to back) --------------------------------
E1, E2 = 125.0, 250.0
PARTS = {  # number: (label, objects, y offset mm)
    1: ('FRONT SHELL', [front], 0.0),
    2: ('SPREADER + LED BOARDS', [spread] + boards + leds, E1),
    3: ('DIFFUSERS', diffs, E1),
    4: ('BASE + FOOT PAD', [base, pad], 0.0),
    5: ('REAR COVER', [rear], E2),
    6: ('KNURLED DIMMER', [knob, cap, dot], 0.0),
}
if EXPL:
    for num, (lab, objs, dy) in PARTS.items():
        for o in objs:
            o.location.y += dy * S

prod = bpy.data.collections.new('product'); sc.collection.children.link(prod)
for o in list(sc.collection.objects):
    sc.collection.objects.unlink(o); prod.objects.link(o)

# ---- set: graded cove, darker than page paper -----------------------------------
cv, cf = [], []
NX, NY = 2, 80
for yi in range(NY + 1):
    t = yi / NY
    if t < 0.6:
        y = -1.6 + t / 0.6 * 2.1; z = 0
    else:
        u = (t - 0.6) / 0.4; ang = u * math.pi / 2; rr = 1.4
        y = 0.5 + rr * math.sin(ang); z = rr * (1 - math.cos(ang))
    for xi in range(NX + 1):
        cv.append((-3.0 + 6 * xi / NX, y, z))
for yi in range(NY):
    for xi in range(NX):
        a = yi * (NX + 1) + xi
        cf.append((a, a + 1, a + NX + 2, a + NX + 1))
cvm = bpy.data.meshes.new('cove'); cvm.from_pydata(cv, [], cf); cvm.update()
for p in cvm.polygons:
    p.use_smooth = True
cove = bpy.data.objects.new('cove', cvm); sc.collection.objects.link(cove)
cm = bpy.data.materials.new('cove'); cm.use_nodes = True
nt = cm.node_tree; bsdf = nt.nodes['Principled BSDF']
bsdf.inputs['Roughness'].default_value = 0.9; bsdf.inputs['Specular IOR Level'].default_value = 0.15
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -0.25; mr.inputs['From Max'].default_value = 0.75
mix = nt.nodes.new('ShaderNodeMixRGB')
mix.inputs['Color1'].default_value = srgb('#6A645C' if not CLAY else '#8A857E'); mix.inputs['Color2'].default_value = srgb('#262320')
ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.05
aom = nt.nodes.new('ShaderNodeMapRange'); aom.inputs['To Min'].default_value = 0.3
mul = nt.nodes.new('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs['Fac'].default_value = 1
nt.links.new(tc.outputs['Object'], sep.inputs[0]); nt.links.new(sep.outputs['Y'], mr.inputs['Value'])
nt.links.new(mr.outputs['Result'], mix.inputs['Fac']); nt.links.new(mix.outputs['Color'], mul.inputs['Color1'])
nt.links.new(ao.outputs['AO'], aom.inputs['Value']); nt.links.new(aom.outputs['Result'], mul.inputs['Color2'])
nt.links.new(mul.outputs['Color'], bsdf.inputs['Base Color'])
cove.data.materials.append(cm)


# ---- lights: big soft key from the left, weak fill, thin rim linked to product --
def area(name, loc, size, energy, tgt, col=(1, 1, 1), sy=None, link=False):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy; ld.color = col
    ld.shape = 'RECTANGLE'; ld.size = size; ld.size_y = sy or size
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc
    d = mathutils.Vector(tgt) - o.location
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    if link:
        o.light_linking.receiver_collection = prod
    return o


C = (0, 0, 0.12)
k = 0.75
area('key', (-0.40, -0.92, 0.62), 0.7, 15.0 * k, C, sy=0.9)
area('fill', (0.8, -0.6, 0.25), 0.8, 1.2 * k, C)
area('rim', (0.45, 0.55, 0.5), 0.15, 9, (0, 0, 0.14), col=(1, .95, .9), sy=0.7, link=True)
area('rimL', (-0.55, 0.5, 0.42), 0.12, 5, (0, 0, 0.14), sy=0.6, link=True)
area('top', (0, -0.1, 0.9), 0.4, 2.5 * k, (0, 0, 0))

w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.02, 0.02, 0.022, 1)

cam_d = bpy.data.cameras.new('cam')
cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam)
if EXPL:
    cam_d.lens = 72
    cam.location = (-1.15, -0.72, 0.58); tgt = (-0.005, 0.115, 0.13)
else:
    cam_d.lens = 85
    cam.location = (-0.58, -1.27, 0.135); tgt = (0.03, 0.0, 0.128)
d = mathutils.Vector(tgt) - cam.location
cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
cam_d.sensor_fit = 'HORIZONTAL'; cam_d.sensor_width = 36
sc.camera = cam

sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = SPP; sc.cycles.use_denoising = True
try:
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception:
    pass
sc.cycles.max_bounces = 8
sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.view_settings.exposure = -0.12 if MODE == 'hero' else 0.0
sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = OUT

if EXPL:
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    pins = {}
    for num, (lab, objs, dy) in PARTS.items():
        o = objs[0]
        pts = [o.matrix_world @ mathutils.Vector(v) for v in o.bound_box]
        c = sum(pts, mathutils.Vector()) / 8
        if num == 1:
            c = mathutils.Vector(((-CX + 30) * S, -D * S, (ARM_Z + 25) * S))
        if num == 5:
            c = mathutils.Vector(((-CX + 30) * S, (E2 + 2) * S, (ARM_Z + 25) * S))
        if num == 4:
            c = mathutils.Vector((-50 * S, -BD / 2 * S, 8 * S))
        if num == 6:
            c = mathutils.Vector((KX * S, (KY - 12) * S, (BH + 8) * S))
        if num == 3:
            x0, x1 = SLOTS[1]; c = mathutils.Vector(((x0 + x1) / 2 * S, (E1 - SLOT_Y) * S, (ARM_Z + 2) * S))
        if num == 2:
            c = mathutils.Vector((-40 * S, (E1 - 11) * S, (ARM_Z + 11) * S))
        p = world_to_camera_view(sc, cam, c)
        pins[num] = {'label': lab, 'x': round(p.x * 100, 1), 'y': round((1 - p.y) * 100, 1)}
    json.dump(pins, open(OUT.rsplit('.', 1)[0] + '.json', 'w'), indent=1)

bpy.ops.render.render(write_still=True)
print('WROTE', OUT)
