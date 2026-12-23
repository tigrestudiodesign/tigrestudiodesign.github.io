"""JELLY BRICK · half-section through two seated 2 x 2 bricks (Dec 23 2026). Tigre Studio.
Builds the brick in Blender from the numbers of the CAD part 'brick.part' (3D Builds design
'Jelly brick family'): pitch 32, gap 0.2 a side, body 0.75 x P with 1 deg draft, 4 mm top round,
1 mm foot round, 3.2 mm shell open underneath, 16 mm square nubs 4.8 mm tall with 3 deg draft and
a 1.6 mm round, square socket rings 15.6 inside / 1.6 wall hanging from the roof to 0.6 mm above the foot.
Where the 0.2 mm a side interference overlaps, the drawing gives the overlap to the nub.
usage: python3.11 tools/jellybrick_section.py <clay|hero> <out.png> [W H spp]
Writes <out>.json with the image position (0..1) of each call-out point.
"""
import sys, os, math, json
import bpy, bmesh
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

SHOT, OUT = sys.argv[1:3]
W, H, SPP = [int(v) for v in (sys.argv[3:6] or (2400, 1500, 96))]
CLAY = SHOT == 'clay'
M = .001
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene

# ---- the rule (mm) ----
P = 32; GAP = .2; HB = .75 * P; WALL = .1 * P; CR = .25 * P
NUB = .5 * P; NUBH = .15 * P; SOCK_IN = NUB - .4; SOCK_OUT = SOCK_IN + 2 * 1.6
NX = NY = 2; LX = NX * P - 2 * GAP

def rrect(ax, ay, r, n=20):
    """rounded rectangle, half sizes ax/ay, corner r, CCW, 4n points"""
    r = max(min(r, ax - 1e-3, ay - 1e-3), .05)
    pts = []
    for cx, cy, a0 in ((ax - r, ay - r, 0), (-ax + r, ay - r, 90), (-ax + r, -ay + r, 180), (ax - r, -ay + r, 270)):
        for i in range(n):
            a = math.radians(a0 + 90 * i / (n - 1))
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def loft(name, levels, ax, ay, r, cx=0, cy=0, n=20):
    """levels: list of (z, inset) bottom to top; closed solid with flat caps (mm)"""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); rings = []
    for z, d in levels:
        rings.append([bm.verts.new(((cx + x) * M, (cy + y) * M, z * M)) for x, y in rrect(ax - d, ay - d, r - d, n)])
    k = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for i in range(k):
            bm.faces.new((a[i], a[(i + 1) % k], b[(i + 1) % k], b[i]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o

def tube(name, z0, z1, ao, ro, ai, ri, cx, cy, n=20):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    def ring(z, a, r): return [bm.verts.new(((cx + x) * M, (cy + y) * M, z * M)) for x, y in rrect(a, a, r, n)]
    ob, ot, ib, it = ring(z0, ao, ro), ring(z1, ao, ro), ring(z0, ai, ri), ring(z1, ai, ri)
    k = len(ob)
    for i in range(k):
        j = (i + 1) % k
        bm.faces.new((ob[i], ob[j], ot[j], ot[i]))      # outside
        bm.faces.new((it[i], it[j], ib[j], ib[i]))      # inside
        bm.faces.new((ib[i], ib[j], ob[j], ob[i]))      # bottom
        bm.faces.new((ot[i], ot[j], it[j], it[i]))      # top
    bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o

def levels(h, draft_deg, top_f, foot_f=0, z0=0, steps=14):
    t = math.tan(math.radians(draft_deg)); L = []
    if foot_f:
        for i in range(steps // 2 + 1):
            z = foot_f * i / (steps // 2); L.append((z0 + z, z * t + foot_f - math.sqrt(max(foot_f ** 2 - (foot_f - z) ** 2, 0))))
    else:
        L.append((z0, 0))
    for i in range(steps + 1):
        u = top_f * (math.sin(math.pi / 2 * i / steps))   # denser near the top
        z = h - top_f + u
        L.append((z0 + z, z * t + top_f - math.sqrt(max(top_f ** 2 - u ** 2, 0))))
    return L

def boolean(o, other, op):
    m = o.modifiers.new('b', 'BOOLEAN'); m.operation = op; m.object = other; m.solver = 'EXACT'
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=m.name)

def brick(tag, z0):
    ax = LX / 2
    body = loft(tag, [(z + z0, d) for z, d in levels(HB, 1, 4, 1)], ax, ax, CR, n=24)
    for i, (x, y) in enumerate(((-16, -16), (16, -16), (-16, 16), (16, 16))):
        nub = loft(f'{tag}n{i}', [(z + z0 + HB - 1, d) for z, d in levels(NUBH + 1, 0, 1.6, steps=10)] , NUB / 2, NUB / 2, 4, x, y)
        # 3 deg draft over the 4.8 mm that shows (the extra 1 mm is buried in the roof)
        t = math.tan(math.radians(3))
        for v in nub.data.vertices:
            zl = v.co.z / M - (z0 + HB)
            if zl > 0:
                s = 1 - (zl * t) / (NUB / 2)
                v.co.x = (x + (v.co.x / M - x) * s) * M; v.co.y = (y + (v.co.y / M - y) * s) * M
        boolean(body, nub, 'UNION'); bpy.data.objects.remove(nub)
    cav = loft(tag + 'cav', [(z + z0 - 1, d) for z, d in levels(HB - WALL + 1, 0, .8)], ax - WALL, ax - WALL, CR - WALL, n=24)
    t1 = math.tan(math.radians(1))
    for v in cav.data.vertices:       # inner wall follows the 1 deg outer draft
        zl = v.co.z / M - z0; s = 1 - max(zl, 0) * t1 / (ax - WALL)
        v.co.x *= s; v.co.y *= s
    boolean(body, cav, 'DIFFERENCE'); bpy.data.objects.remove(cav)
    for i, (x, y) in enumerate(((-16, -16), (16, -16), (-16, 16), (16, 16))):
        rg = tube(f'{tag}s{i}', z0 + .6, z0 + HB - WALL + .3, SOCK_OUT / 2, 5, SOCK_IN / 2, 3.6, x, y)
        boolean(body, rg, 'UNION'); bpy.data.objects.remove(rg)
    return body

low = brick('lower', 0)
SEAT = HB - .19   # the upper wall's inner edge comes to rest on the lower brick's 4 mm top round
up = brick('upper', SEAT)
# seated: the overlap is drawn as the nub's. Cut with a 0.03 mm grown copy so no two faces coincide.
grow = low.copy(); grow.data = low.data.copy(); sc.collection.objects.link(grow)
dm = grow.modifiers.new('g', 'DISPLACE'); dm.mid_level = 0; dm.strength = .03 * M
bpy.context.view_layer.objects.active = grow; bpy.ops.object.modifier_apply(modifier='g')
boolean(up, grow, 'DIFFERENCE'); bpy.data.objects.remove(grow)

# half section through the front row of nub centres (y = -16): keep the back half
CUT = -16
bpy.ops.mesh.primitive_cube_add(size=1); cb = bpy.context.object
cb.scale = (.3, .2, .3); cb.location = (0, (CUT * M) - .1, 0); bpy.ops.object.transform_apply(location=True, scale=True)
for o in (low, up): boolean(o, cb, 'DIFFERENCE')
bpy.data.objects.remove(cb)

def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]+[1]

def jelly(n, col):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col)
    b.inputs['Subsurface Weight'].default_value = .8
    b.inputs['Subsurface Radius'].default_value = (1.0, .55, .35)
    b.inputs['Subsurface Scale'].default_value = .004
    b.inputs['Roughness'].default_value = .3
    b.inputs['Specular IOR Level'].default_value = .45
    b.inputs['Coat Weight'].default_value = .35; b.inputs['Coat Roughness'].default_value = .16
    return m

def cutmat(n, col):
    """flat matte section face: one even colour, no texture"""
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = .95
    b.inputs['Specular IOR Level'].default_value = .0
    return m

def plain(n, col, rough=.6, spec=.3):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = spec
    return m

prod = bpy.data.collections.new('product'); sc.collection.children.link(prod)
CLAYM = plain('clay', '#BDB8AE', .55)
for o, col, cutc in ((low, '#22C7E8', '#0F4C5C'), (up, '#FF8A00', '#B8AF9F')):
    for c in o.users_collection: c.objects.unlink(o)
    prod.objects.link(o)
    o.data.materials.clear()
    o.data.materials.append(CLAYM if CLAY else jelly(o.name, col))
    o.data.materials.append(plain('cutclay', '#E9E4DA', .9, .05) if CLAY else cutmat(o.name + 'cut', cutc))
    for p in o.data.polygons:
        p.material_index = 1 if (p.normal.y < -.99 and all(abs(o.data.vertices[i].co.y - CUT * M) < 2e-5 for i in p.vertices)) else 0
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(30)); o.select_set(False)
    print(o.name, len(o.data.vertices), 'verts', sum(p.material_index for p in o.data.polygons), 'cut faces')

# cove
me = bpy.data.meshes.new('cove'); bm = bmesh.new(); R = .12
pts = [(-.5, 0)] + [(.06 + R * math.sin(math.radians(90 * i / 24)), R - R * math.cos(math.radians(90 * i / 24))) for i in range(25)] + [(.06 + R, .6)]
rows = [[bm.verts.new((x, y, z)) for y, z in pts] for x in (-.6, .6)]
for i in range(len(pts) - 1): bm.faces.new((rows[0][i], rows[1][i], rows[1][i+1], rows[0][i+1]))
bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth = True
cove = bpy.data.objects.new('cove', me); sc.collection.objects.link(cove)
cm = bpy.data.materials.new('cove'); cm.use_nodes = True; nt = cm.node_tree; cbsdf = nt.nodes['Principled BSDF']
cbsdf.inputs['Roughness'].default_value = .85; cbsdf.inputs['Specular IOR Level'].default_value = .15
ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .02
aom = nt.nodes.new('ShaderNodeMapRange'); aom.inputs['To Min'].default_value = .45
mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
mul.inputs[6].default_value = lin('#A69E91')
nt.links.new(ao.outputs['AO'], aom.inputs['Value']); nt.links.new(aom.outputs['Result'], mul.inputs[7])
nt.links.new(mul.outputs[2], cbsdf.inputs['Base Color'])
cove.data.materials.append(cm)

def area(name, loc, look, size, energy, sy=None, link=False):
    bpy.ops.object.light_add(type='AREA', location=loc); l = bpy.context.object; l.name = name
    l.data.shape = 'RECTANGLE'; l.data.size = size; l.data.size_y = sy or size; l.data.energy = energy
    d = Vector(look) - Vector(loc); l.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    if link: l.light_linking.receiver_collection = prod
    return l

C = Vector((0, 0, .026))
area('key', (-.26, -.22, .26), C, .3, 9, .22)
area('fill', (.30, -.26, .06), C, .3, .7)
area('rim', (.20, .26, .14), C, .25, 6, .05, link=True)
area('top', (0, .02, .40), C, .25, 1.2)

cam_loc = Vector((.092, -.272, .072)); tgt = Vector((.007, -.012, .027))
bpy.ops.object.camera_add(location=cam_loc); cam = bpy.context.object
cam.data.lens = 85; cam.data.sensor_width = 36
cam.rotation_euler = (tgt - cam_loc).to_track_quat('-Z', 'Y').to_euler()
sc.camera = cam
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = lin('#CFC8BC'); w.node_tree.nodes['Background'].inputs['Strength'].default_value = .1

sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
sc.cycles.sample_clamp_indirect = 1.5; sc.cycles.blur_glossy = 1.0; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.view_settings.exposure = float(os.environ.get('EXPO', '-.75'))
sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = OUT

# call-out points (mm, on the cut plane y = CUT) -> image fractions (x right, y down)
t1 = math.tan(math.radians(1))
pts = {
 'nub':    (-16, CUT, HB + 3.0),                         # lower nub, left
 'fit':    (16 + SOCK_IN / 2, CUT, HB + 2.0),            # nub flank against the socket ring, right
 'wall':   (-(LX / 2) + WALL / 2 - 10 * t1, CUT, 9),     # lower side wall
 'ring':   (-16 - SOCK_IN / 2 - .8, CUT, HB + 12),       # upper socket ring wall
 'body':   ((LX / 2) - 12 * t1 - 1.6, CUT, HB + 12),       # upper side wall, right
}
bpy.context.view_layer.update()
res = {}
for k, (x, y, z) in pts.items():
    v = world_to_camera_view(sc, cam, Vector((x * M, y * M, z * M)))
    res[k] = [round(v.x, 4), round(1 - v.y, 4)]
json.dump(res, open(OUT + '.json', 'w'), indent=1); print('points', res)
if os.environ.get('NOREN'):
    for o in (low, up):
        bm = bmesh.new(); bm.from_mesh(o.data)
        nm = [e for e in bm.edges if not e.is_manifold]
        print(o.name, 'non-manifold', len(nm), [tuple(round(c / M, 2) for c in ((e.verts[0].co + e.verts[1].co) / 2)) for e in nm[:12]])
    sys.exit()
bpy.ops.render.render(write_still=True)
print('wrote', OUT)
