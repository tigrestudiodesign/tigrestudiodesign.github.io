"""TG-3 exploded view, rendered from the real gripper geometry (tg-3/data/tg3.glb, built by tools/asimov_hand.py).
Takes the left gripper, stands it on its axis, pulls the parts apart along the assembly axis (and the fingers out
radially), renders it in Cycles and writes the screen position of each callout so the page can pin its numbers.

usage: python3 tools/tg3_exploded.py <out.png> <out.json> [W H spp] [clay]
"""
import sys, math, json, re
import bpy
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

OUT, OUTJ = sys.argv[1], sys.argv[2]
W = int(sys.argv[3]) if len(sys.argv) > 3 else 2400
H = int(sys.argv[4]) if len(sys.argv) > 4 else 1500
SPP = int(sys.argv[5]) if len(sys.argv) > 5 else 128
CLAY = len(sys.argv) > 6 and sys.argv[6] == 'clay'

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath='tg-3/data/tg3.glb')
obs = [o for o in bpy.data.objects if o.type == 'MESH']
# the importer turns the Z-up export into Y-up: rotate back, then keep only the left gripper (+Y side)
R = Matrix.Rotation(math.radians(90), 4, 'X')
for o in obs: o.matrix_world = R @ o.matrix_world
bpy.context.view_layer.update()
def ctr(o): return sum((o.matrix_world @ Vector(c) for c in o.bound_box), Vector()) / 8
for o in obs:
    if ctr(o).y < 0: bpy.data.objects.remove(o)
obs = [o for o in bpy.data.objects if o.type == 'MESH']
base = lambda o: re.sub(r'\.\d+$', '', o.name)
def find(n): return [o for o in obs if base(o) == n]

# stand it up: axis from the quick-change plate to the palm plate becomes -Z, plate centre at the origin
top, bot = ctr(find('QC plate')[0]), ctr(find('palm plate')[0])
ax = (bot - top).normalized()
rot = ax.rotation_difference(Vector((0, 0, -1))).to_matrix().to_4x4()
T = Matrix.Translation(-top)
for o in obs: o.matrix_world = rot @ T @ o.matrix_world
bpy.context.view_layer.update()
# roll so the 2-finger side faces the camera-right and F3 sits behind-left
f3 = sum((ctr(o) for o in obs if base(o).startswith('F3')), Vector()) / len([o for o in obs if base(o).startswith('F3')])
roll = math.atan2(f3.y, f3.x)
Rz = Matrix.Rotation(math.radians(135) - roll, 4, 'Z')
for o in obs: o.matrix_world = Rz @ o.matrix_world
bpy.context.view_layer.update()

C = {o.name: ctr(o) for o in obs}
def radial(p): v = Vector((p.x, p.y, 0)); return v.normalized() if v.length > 1e-6 else Vector()
def fing(o): m = re.match(r'(F\d) ', o.name); return m.group(1) if m else None
fc = {f: sum((C[o.name] for o in obs if fing(o) == f), Vector()) / len([o for o in obs if fing(o) == f]) for f in ('F1', 'F2', 'F3')}
UP = Vector((0, 0, 1))

def offset_major(o):
    n = base(o); p = C[o.name]
    if n in ('QC plate',): return UP * .078
    if n == 'QC collar': return UP * .052
    if n in ('TG body upper', 'status', 'fin', 'cable gland'): return UP * .024
    if n == 'TG split': return UP * .010
    if n == 'TG body lower': return Vector()
    if n == 'side cover': return radial(p) * .030
    if n == 'palm plate': return UP * -.018
    f = fing(o)
    if f:
        rd = radial(fc[f])
        if n.endswith('clevis'): return UP * -.030 + rd * .004
        if n.endswith('pad') or n.endswith('rib'): return UP * -.064 + rd * .002
        return UP * -.064 + rd * .018          # links, slot, block
    return None

off = {}
majors = [o for o in obs if offset_major(o) is not None and base(o) not in ('screw', 'hex', 'QC bolt') and not base(o).endswith('pin')]
for o in majors: off[o.name] = offset_major(o)
for o in obs:
    if o.name in off: continue
    n = base(o); p = C[o.name]
    if n == 'QC bolt': cand = find('QC plate')
    elif n.endswith('pin'): cand = [m for m in majors if fing(m) == fing(o) and (base(m).endswith('clevis') or base(m).endswith('block'))]
    else: cand = [m for m in majors if base(m) == 'side cover' or base(m).endswith('block')]
    near = min(cand, key=lambda m: (C[m.name] - p).length)
    off[o.name] = off[near.name]
for o in obs: o.matrix_world = Matrix.Translation(off[o.name]) @ o.matrix_world
bpy.context.view_layer.update()

# ---------- materials: CW-01 Graphite / Amber (same values as asimov_hand.py), or clay
def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)
def mat(name, col, rough=.5, metal=0., coat=0., emit=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat
    if emit: b.inputs['Emission Color'].default_value = lin(col); b.inputs['Emission Strength'].default_value = emit
    return m
M = {'hand shell': mat('shell', '#3A3B40', .42, coat=.2), 'hand cover': mat('cover', '#E08A2E', .48),
     'hand pad · silicone': mat('pad', '#141416', .62), 'hand axle · anodised': mat('axle', '#B9BDC4', .28, metal=1.),
     'status LED': mat('led', '#E08A2E', .3, emit=5)}
M_CLAY = mat('clay', '#CFCBC4', .7)
for o in obs:
    for i, m in enumerate(o.data.materials):
        o.data.materials[i] = M_CLAY if CLAY else M.get(m.name if m else '', M['hand shell'])
    for p in o.data.polygons: p.use_smooth = True

# ---------- studio: lay the exploded stack on its side (plate left, fingers right), floating over a dark floor
Ry = Matrix.Rotation(math.radians(-90), 4, 'Y')          # -Z (toward the fingertips) becomes +X
for o in obs: o.matrix_world = Ry @ o.matrix_world
bpy.context.view_layer.update()
pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
xmin, xmax = min(p.x for p in pts), max(p.x for p in pts); zmin = min(p.z for p in pts)
sh = Vector((-(xmin + xmax) / 2, 0, -zmin + .045))
for o in obs: o.matrix_world = Matrix.Translation(sh) @ o.matrix_world
bpy.context.view_layer.update()
pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
xmin, xmax = min(p.x for p in pts), max(p.x for p in pts)
mid = Vector([(min(p[i] for p in pts) + max(p[i] for p in pts)) / 2 for i in range(3)])
w = bpy.data.worlds.new('w'); w.use_nodes = True; bg = w.node_tree.nodes['Background']
bg.inputs[0].default_value = lin('#101012'); bg.inputs[1].default_value = 1; sc.world = w
# a dark cyclorama behind the stack so the key light falls off across it
bpy.ops.mesh.primitive_plane_add(size=3, location=mid + Vector((0, .45, 0)), rotation=(math.radians(90), 0, 0)); cy = bpy.context.object
cy.data.materials.append(mat('cyc', '#1A1B1E', .7))
def look(o, t): o.rotation_euler = (Vector(t) - o.location).to_track_quat('-Z', 'Y').to_euler()
def area(name, loc, size, power, col):
    l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.energy = power; l.color = lin(col)[:3]
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = Vector(loc) + mid; look(o, mid)
area('key', (.10, -.45, .55), .45, 30, '#FFF4E8')
area('fill', (-.35, -.40, .10), .6, 7, '#DCE6FF')
area('rim', (.45, .35, .30), .30, 30, '#FF9A5A')
area('rim2', (-.45, .35, .35), .30, 22, '#FFFFFF')
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
cam.clip_start = .005; cam.lens = 70
co.location = mid + Vector((-.22, -.58, .32)); look(co, mid)
sc.render.resolution_x, sc.render.resolution_y = W, H
bpy.context.view_layer.update()
# frame: dolly until the stack spans 84 % of the frame width (or 78 % of its height)
for _ in range(60):
    uv = [world_to_camera_view(sc, co, p) for p in pts]
    s = max((max(u.x for u in uv) - min(u.x for u in uv)) / .84, (max(u.y for u in uv) - min(u.y for u in uv)) / .78)
    if abs(s - 1) <= .004: break
    co.location = mid - (mid - co.location) * s ** .6; bpy.context.view_layer.update()
cam.dof.use_dof = True; cam.dof.focus_distance = (mid - co.location).length; cam.dof.aperture_fstop = 16

# ---------- callouts: one anchor per BOM row, in page % coordinates
def anchor(names):
    sel = [o for o in obs if base(o) in names]
    p = sum((ctr(o) for o in sel), Vector()) / len(sel); u = world_to_camera_view(sc, co, p)
    return [round(u.x * 100, 2), round((1 - u.y) * 100, 2)]
def one(name):
    o = [o for o in obs if base(o) == name]; o = max(o, key=lambda o: ctr(o).z) if name == 'F1 pin' else o[0]
    u = world_to_camera_view(sc, co, ctr(o)); return [round(u.x * 100, 2), round((1 - u.y) * 100, 2)]
axis_top = world_to_camera_view(sc, co, Vector((xmin - .014, 0, mid.z)))
axis_bot = world_to_camera_view(sc, co, Vector((xmax + .010, 0, mid.z)))
J = {'w': W, 'h': H, 'axis': [[round(axis_top.x * 100, 2), round((1 - axis_top.y) * 100, 2)], [round(axis_bot.x * 100, 2), round((1 - axis_bot.y) * 100, 2)]],
     'pins': {'01': anchor(['QC plate']), '02': anchor(['TG body upper', 'TG body lower']), '03': one('F1 pin'),
              '04': anchor(['F1 block']), '05': anchor(['F3 block'])}}
json.dump(J, open(OUTJ, 'w'), indent=1)

sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = -.6
sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
if '--dry' in sys.argv:
    sc.cycles.samples = 24; sc.render.resolution_percentage = 40
bpy.ops.render.render(write_still=True)
print('DONE', OUT, J)
