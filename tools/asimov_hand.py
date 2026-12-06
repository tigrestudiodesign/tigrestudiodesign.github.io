"""Tigre Studio hand for the Asimov 1 humanoid (NVIDIA SimReady, Asimov Inc., CC-BY-4.0).
The SimReady model ends at a plain wrist flange. This builds our own 5-finger hand in Blender, sized to the robot
(1.25 m tall, so roughly 0.75x an adult hand), and bolts one to each flange. Materials reuse the robot's own
(shell grey, cover orange, black) so the hand reads as part of the same product; pads are black silicone.

usage: python3 tools/asimov_hand.py <asimov.blend> <hero|full|hand|clay_hand> <out.png> [W H spp] [pose=relaxed|grip|open]
"""
import sys, math
import bpy, bmesh
from mathutils import Vector, Matrix, Euler

BLEND, SHOT, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
W = int(sys.argv[4]) if len(sys.argv) > 4 else 2560
H = int(sys.argv[5]) if len(sys.argv) > 5 else 1600
SPP = int(sys.argv[6]) if len(sys.argv) > 6 else 96
POSE = sys.argv[7] if len(sys.argv) > 7 else 'relaxed'

bpy.ops.wm.open_mainfile(filepath=BLEND)
sc = bpy.context.scene
robot = [o for o in bpy.data.objects if o.type == 'MESH']


def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)


def mat(name, col, rough=.5, metal=0., coat=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = col if len(col) == 4 else lin(col); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat
    return m


def robot_col(name):
    m = bpy.data.materials.get(name)
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    return tuple(b.inputs['Base Color'].default_value)


CLAY = SHOT.startswith('clay')
GRAPHITE, AMBER, BLACK = '#3A3B40', '#E08A2E', '#121214'
M_SHELL = mat('hand shell', GRAPHITE, .42, coat=.2)
M_COVER = mat('hand cover', AMBER, .48)
# robot: same three-colour CMF so the new hands and the SimReady body match exactly
R_GREY = mat('robot graphite', GRAPHITE, .42, coat=.2); R_AMB = mat('robot amber', AMBER, .48); R_BLK = mat('robot black', BLACK, .55)
R_CLAY = mat('robot clay', '#CFCBC4', .7)
for o in robot:
    for i, m in enumerate(o.data.materials):
        if m is None or not m.node_tree: o.data.materials[i] = R_CLAY if CLAY else R_GREY; continue
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); c = b.inputs['Base Color'].default_value
        o.data.materials[i] = R_CLAY if CLAY else (R_AMB if c[0] > .5 and c[2] < .2 else (R_BLK if c[0] < .05 else R_GREY))
M_PAD = mat('hand pad · silicone', '#141416', .62)
M_AXLE = mat('hand axle · anodised', '#B9BDC4', .28, metal=1.)
M_CLAY = mat('clay', '#CFCBC4', .7)


def put(o, m):
    o.data.materials.clear(); o.data.materials.append(M_CLAY if CLAY else m); return o


def rbox(name, size, r, m, seg=4):
    bpy.ops.mesh.primitive_cube_add(location=(0, 0, 0)); o = bpy.context.object; o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2); bpy.ops.object.transform_apply(scale=True)
    bv = o.modifiers.new('b', 'BEVEL'); bv.width = r; bv.segments = seg; bv.limit_method = 'NONE'
    bpy.ops.object.shade_smooth(); return put(o, m)


def cyl(name, r, h, m, axis='Z', n=40, bev=.0006):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=n); o = bpy.context.object; o.name = name
    if axis == 'X': o.rotation_euler = (0, math.radians(90), 0)
    if axis == 'Y': o.rotation_euler = (math.radians(90), 0, 0)
    bpy.ops.object.transform_apply(rotation=True)
    if bev:
        bv = o.modifiers.new('b', 'BEVEL'); bv.width = bev; bv.segments = 3; bv.limit_method = 'ANGLE'
    bpy.ops.object.shade_smooth(); return put(o, m)


def empty(name, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(e)
    e.empty_display_size = .005; e.parent = parent; e.location = loc; e.rotation_euler = rot; return e


def attach(o, parent, loc=(0, 0, 0), rot=(0, 0, 0)):
    o.parent = parent; o.location = loc; o.rotation_euler = rot; return o


# hand frame: origin = flange bottom centre; -Z toward fingertips; +X = front (thumb side); palm faces -Y
CURL = {'relaxed': (14, 22, 16), 'grip': (55, 70, 45), 'open': (2, 4, 2)}[POSE]
THUMB = {'relaxed': (30, 18, 14), 'grip': (55, 35, 30), 'open': (10, 4, 4)}[POSE]


def phalanx(name, parent, length, width, bend, tip=False):
    """a joint at the parent's end (axle along X), then a segment hanging down -Z; returns the joint empty and the end"""
    j = empty(name + ' joint', parent, rot=(math.radians(bend), 0, 0))      # +X rotation curls the finger toward -Y (palm)
    attach(cyl(name + ' axle', width * .36, width * 1.06, M_AXLE, 'X', n=32), j)
    attach(cyl(name + ' knuckle', width * .46, width * .78, M_COVER, 'X', n=40), j)
    seg = rbox(name, (width * .84, width * .8, length - width * .3), width * .3, M_SHELL)
    attach(seg, j, (0, 0, -length / 2))
    pad = rbox(name + ' pad', (width * .72, width * .22, length - width * .5), width * .1, M_PAD)
    attach(pad, j, (0, -width * .43, -length / 2 - .0005))
    if tip:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=width * .45, segments=32, ring_count=16); t = bpy.context.object
        t.scale = (1, .96, .8); bpy.ops.object.shade_smooth(); put(t, M_SHELL); attach(t, j, (0, 0, -length + width * .12))
    end = empty(name + ' end', j, (0, 0, -length))
    return j, end


def hand(side):
    s = 1 if side == 'L' else -1
    root = empty('hand ' + side)
    # wrist adapter: a ring the same diameter as the flange, orange like the robot's distal caps
    attach(cyl('wrist ring', .0215, .007, M_COVER, n=64), root, (0, 0, -.0035))
    attach(cyl('wrist axle', .012, .010, M_AXLE, n=48), root, (0, 0, -.011))
    wrist = empty('wrist pitch', root, (0, 0, -.016), (math.radians({'relaxed': 6, 'grip': 10, 'open': 0}[POSE]), math.radians({'relaxed': 26, 'grip': 40, 'open': 20}[POSE]), 0))
    # palm: rounded block, slightly cupped by a thinner back plate; knuckle line at the bottom
    PW, PT, PL = .060, .023, .060
    attach(rbox('palm', (PW, PT, PL), .008, M_SHELL, seg=5), wrist, (0, 0, -PL / 2))
    attach(rbox('palm cover', (PW * .78, .003, PL * .62), .0025, M_COVER), wrist, (0, PT / 2 + .0008, -PL * .45))
    attach(rbox('palm pad', (PW * .82, .003, PL * .58), .003, M_PAD), wrist, (0, -PT / 2 - .0008, -PL * .52))
    # four fingers: index at front (+X), pinky at back
    F = [('index', .021, .95), ('middle', .007, 1.0), ('ring', -.007, .94), ('pinky', -.021, .78)]
    for nm, x, k in F:
        base = empty(nm + ' base', wrist, (x, 0, -PL + .002), (0, math.radians(-x * 90), 0))  # a little fan-out
        w = .0118 if nm != 'pinky' else .0104
        j1, e1 = phalanx(nm + ' 1', base, .027 * k, w, CURL[0] + (3 if nm == 'pinky' else 0))
        j2, e2 = phalanx(nm + ' 2', e1, .018 * k, w * .96, CURL[1])
        phalanx(nm + ' 3', e2, .015 * k, w * .92, CURL[2], tip=True)
    # thumb: on the front edge, rotated to oppose the fingers
    tb = empty('thumb base', wrist, (PW / 2 - .002, -.004, -PL * .38), (math.radians(THUMB[0]), math.radians(-28), math.radians(-35)))
    attach(cyl('thumb CMC', .0085, .016, M_COVER, 'Y', n=40), tb)
    j1, e1 = phalanx('thumb 1', tb, .024, .014, 10)
    j2, e2 = phalanx('thumb 2', e1, .019, .0135, THUMB[1])
    phalanx('thumb 3', e2, .016, .013, THUMB[2], tip=True)
    # place on the flange (palm toward the body: -Y for the left arm, so mirror the right one)
    if side == 'L':
        root.location = (-.0284, .1624, .6125)
    else:
        root.location = (-.0308, -.1617, .6125); root.scale = (1, -1, 1)
    return root


# no third-party marks: the maker's 'm' is cut into the chest plate. Cover it with a thin amber patch shrink-wrapped
# onto the plate's curve (a blank badge), instead of editing the SimReady mesh.
def chest_patch(zc, yc=.003, sy=.050, sz=.056, n=14):
    tgt = bpy.data.objects['mesh.025']; mi = tgt.matrix_world.inverted(); mw = tgt.matrix_world
    bm = bmesh.new(); grid = []
    for j in range(n + 1):
        row = []
        for i in range(n + 1):
            y = yc - sy / 2 + sy * i / n; z = zc - sz / 2 + sz * j / n
            o = mi @ Vector((.25, y, z)); d = (mi.to_3x3() @ Vector((-1, 0, 0))).normalized()
            hit, loc, nor, idx = tgt.ray_cast(o, d)
            pw = mw @ loc if hit else Vector((.07, y, z))
            row.append(bm.verts.new((pw.x + .0014, y, z)))
        grid.append(row)
    # smooth out any vertex that fell into the cut: x = median of its 3x3 neighbourhood
    xs = [[v.co.x for v in r] for r in grid]
    for j in range(n + 1):
        for i in range(n + 1):
            nb = sorted(xs[jj][ii] for jj in range(max(0, j - 2), min(n, j + 2) + 1) for ii in range(max(0, i - 2), min(n, i + 2) + 1))
            grid[j][i].co.x = nb[int(len(nb) * .8)]
    for j in range(n):
        for i in range(n):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    me = bpy.data.meshes.new('chest blank'); bm.to_mesh(me); bm.free()
    pt = bpy.data.objects.new('chest blank', me); bpy.context.collection.objects.link(pt)
    ss = pt.modifiers.new('smooth', 'SUBSURF'); ss.levels = 2; ss.render_levels = 2
    for f in me.polygons: f.use_smooth = True
    put(pt, R_CLAY if CLAY else R_AMB)
    return pt
hL = hand('L'); hR = hand('R')
CHEST_Z = float(__import__('os').environ.get('CHEST_Z', '.945')); chest_patch(CHEST_Z)
bpy.context.view_layer.update()
ELBOW = {'relaxed': -38, 'grip': -70, 'open': -30}[POSE]
for side, meshes, hroot, y in (('L', ('mesh.002', 'mesh.010'), hL, .162), ('R', ('mesh.016', 'mesh.024'), hR, -.162)):
    pv = empty('elbow ' + side, None, (-.035, y, .745))
    bpy.context.view_layer.update()
    for o in [bpy.data.objects[n] for n in meshes] + [hroot]:
        mw = o.matrix_world.copy(); o.parent = pv; o.matrix_parent_inverse = pv.matrix_world.inverted(); o.matrix_world = mw
    pv.rotation_euler = (0, math.radians(ELBOW), 0)
bpy.context.view_layer.update()

# ---------- studio
def look(o, t): o.rotation_euler = (Vector(t) - o.location).to_track_quat('-Z', 'Y').to_euler()


def area(name, loc, tgt, size, power, col='#FFFFFF'):
    l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.energy = power; l.color = lin(col)[:3]
    o = bpy.data.objects.new(name, l); bpy.context.collection.objects.link(o); o.location = loc; look(o, tgt)


bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0)); fl = bpy.context.object
put(fl, mat('floor', '#2A2A2E', .55))
fl.data.materials.clear(); fl.data.materials.append(mat('floor', '#1E1E21', .5))
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('#141416'); w.node_tree.nodes['Background'].inputs[1].default_value = 1; sc.world = w
area('key', (1.6, -1.4, 2.0), (0, 0, .7), 1.8, 380, '#FFF4E8')
area('fill', (1.4, 1.6, .9), (0, 0, .7), 2.2, 90, '#DCE6FF')
area('rim', (-1.6, -.6, 1.6), (0, 0, .8), 1.0, 300, '#FF9A5A')
area('rim2', (-1.4, 1.2, 1.4), (0, 0, .8), 1.0, 180, '#FFFFFF')

cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co
cam.clip_start = .005
if SHOT == 'full':
    co.location = (2.3, -1.25, .95); tgt = (0, 0, .64); cam.lens = 55; fs = 8
elif SHOT == 'hero':
    co.location = (.62, .62, .74); tgt = (.13, .15, .6); cam.lens = 75; fs = 5.6
else:  # hand / clay_hand: close on the left hand from the front-outside
    co.location = (.42, .40, .64); tgt = (.14, .145, .6); cam.lens = 100; fs = 6.3
co.location = Vector(co.location); look(co, tgt)
cam.dof.use_dof = True; cam.dof.focus_distance = (Vector(tgt) - co.location).length; cam.dof.aperture_fstop = fs

sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT.rsplit('.', 1)[0] + '.blend')
print('DONE', OUT)
