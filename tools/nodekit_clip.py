"""NODE KIT · NC-40 clip, modelled from the page's own spec and rendered in Cycles.

Parts (sizes from node-kit/index.html, section 03 and 08 MAKE):
  rail   40 mm 316 stainless dovetail brazed on a saddle to a 38 mm frame tube
  damper 2 mm TPU pad that lies in the shoe channel
  shoe   PA12-GF30, 50 x 66 x 16 mm, 2 deg draft, dovetail channel (0.2 mm per flank),
         moulded drain slots, latch pocket, 6 mm pin bore
  latch  stainless spring strip with an overmoulded orange tab (knurled)
  pin    6 mm stainless pin with pull ring and a short tether

Usage: /usr/bin/python3.11 tools/nodekit_clip.py OUT.png [W H SPP] [--clay]
Units: 1 Blender unit = 1 cm.
"""
import sys, math
import bpy, bmesh
from mathutils import Vector, Matrix

args = [a for a in sys.argv[1:] if not a.startswith('--')]
OUT = args[0] if args else '/tmp/nk_clip.png'
W = int(args[1]) if len(args) > 1 else 1600
H = int(args[2]) if len(args) > 2 else 1000
SPP = int(args[3]) if len(args) > 3 else 96
CLAY = '--clay' in sys.argv
ASSEMBLED = '--assembled' in sys.argv
V1 = '--v1' in sys.argv   # Dec 27 2026 geometry (box stop, tab on the spring, free tether); default is rev 2 (Jan 1 2027)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------- helpers ----------
def link(ob):
    sc.collection.objects.link(ob)
    return ob

def mesh_from_bm(bm, name):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return link(bpy.data.objects.new(name, me))

def smooth(ob, angle=35):
    for p in ob.data.polygons:
        p.use_smooth = True
    m = ob.modifiers.new('wn', 'WEIGHTED_NORMAL')
    m.keep_sharp = True
    m.weight = 50
    try:
        ob.data.set_sharp_from_angle(angle=math.radians(angle))
    except Exception:
        pass

def apply_mods(ob):
    bpy.context.view_layer.objects.active = ob
    for m in list(ob.modifiers):
        with bpy.context.temp_override(object=ob, active_object=ob):
            bpy.ops.object.modifier_apply(modifier=m.name)

def boolean(target, cutter, op='DIFFERENCE'):
    m = target.modifiers.new('b', 'BOOLEAN')
    m.operation = op
    m.solver = 'EXACT'
    m.object = cutter
    apply_mods(target)
    bpy.data.objects.remove(cutter, do_unlink=True)

def box(name, size, loc=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2])) + Vector(loc)
    return mesh_from_bm(bm, name)

def prism_y(name, pts_xz, y0, y1):
    """Extrude a closed XZ polygon along Y."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for x, z in pts_xz]
    b = [bm.verts.new((x, y1, z)) for x, z in pts_xz]
    n = len(pts_xz)
    bm.faces.new(a[::-1])
    bm.faces.new(b)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_from_bm(bm, name)

def prism_x(name, pts_yz, x0, x1):
    """Extrude a closed YZ polygon along X."""
    bm = bmesh.new()
    a = [bm.verts.new((x0, y, z)) for y, z in pts_yz]
    b = [bm.verts.new((x1, y, z)) for y, z in pts_yz]
    n = len(pts_yz)
    bm.faces.new(a[::-1])
    bm.faces.new(b)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_from_bm(bm, name)

def cyl(name, r, length, axis='X', loc=(0, 0, 0), seg=96):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=length)
    rot = {'X': Matrix.Rotation(math.pi / 2, 4, 'Y'), 'Y': Matrix.Rotation(math.pi / 2, 4, 'X'), 'Z': Matrix.Identity(4)}[axis]
    bmesh.ops.transform(bm, matrix=rot, verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector(loc), verts=bm.verts)
    return mesh_from_bm(bm, name)

def rounded_slab(name, sx, sy, sz, r_corner, r_top, r_bot, seg=12, draft_deg=0.0):
    """Box with rounded vertical corners, rounded top and bottom edges and an optional draft."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz + sz / 2))
    vert_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1e-6]
    bmesh.ops.bevel(bm, geom=vert_edges, offset=r_corner, segments=seg, affect='EDGES', profile=0.5, clamp_overlap=True)
    top = [e for e in bm.edges if abs(e.verts[0].co.z - sz) < 1e-6 and abs(e.verts[1].co.z - sz) < 1e-6
           and all(len(f.verts) > 0 for f in e.link_faces) and len(e.link_faces) == 2
           and any(abs(f.normal.z) < 0.5 for f in e.link_faces)]
    if r_top > 0:
        bmesh.ops.bevel(bm, geom=top, offset=r_top, segments=max(4, seg // 2), affect='EDGES', profile=0.5, clamp_overlap=True)
    bm.normal_update()
    bot = [e for e in bm.edges if abs(e.verts[0].co.z) < 1e-6 and abs(e.verts[1].co.z) < 1e-6
           and len(e.link_faces) == 2 and any(abs(f.normal.z) < 0.5 for f in e.link_faces)]
    if r_bot > 0:
        bmesh.ops.bevel(bm, geom=bot, offset=r_bot, segments=3, affect='EDGES', profile=0.5, clamp_overlap=True)
    if draft_deg:
        k = math.tan(math.radians(draft_deg))
        for v in bm.verts:
            d = Vector((v.co.x, v.co.y, 0))
            if d.length > 1e-6:
                # pull walls in as they rise (constant draft on every side)
                fx = max(0.0, 1 - k * v.co.z / (sx / 2))
                fy = max(0.0, 1 - k * v.co.z / (sy / 2))
                v.co.x *= fx
                v.co.y *= fy
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_from_bm(bm, name)

def edge_bevel(ob, width=0.03, seg=3, angle=40):
    m = ob.modifiers.new('bv', 'BEVEL')
    m.width = width
    m.segments = seg
    m.limit_method = 'ANGLE'
    m.angle_limit = math.radians(angle)
    m.harden_normals = True
    m.use_clamp_overlap = True
    return m

# ---------- materials ----------
def mat(name, hexcol, rough, metal=0.0, coat=0.0, bump=0.0, bump_scale=900.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    h = hexcol.lstrip('#')
    lin = [((int(h[i:i + 2], 16) / 255) ** 2.2) for i in (0, 2, 4)]
    if CLAY:
        lin, metal, coat = [0.6, 0.6, 0.6], 0.0, 0.0
        rough = 0.6
    p.inputs['Base Color'].default_value = (*lin, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    p.inputs['Coat Weight'].default_value = coat
    p.inputs['Coat Roughness'].default_value = 0.06
    if bump and not CLAY:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = bump_scale
        nz.inputs['Detail'].default_value = 2
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = bump
        bp.inputs['Distance'].default_value = 0.002
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], p.inputs['Normal'])
    return m

M_FRAME = mat('frame', '#E8E1D3', 0.32, coat=0.8)
M_RAIL = mat('rail', '#B9BBBE', 0.34, metal=1.0, bump=0.25, bump_scale=60)
M_PAD = mat('pad', '#1E1E20', 0.72)
M_SHOE = mat('shoe', '#F2C14E', 0.46, bump=0.06, bump_scale=40)
M_SPRING = mat('spring', '#C9CBCE', 0.2, metal=1.0)
M_TAB = mat('tab', '#FF3D00', 0.55)
M_PIN = mat('pin', '#C4C6C9', 0.18, metal=1.0)
M_CABLE = mat('cable', '#2A2B2E', 0.5)

def setmat(ob, m):
    ob.data.materials.clear()
    ob.data.materials.append(m)

# ---------- 1 · tube + rail (stays put) ----------
TUBE_R = 1.9
TUBE_Z = -2.15
tube = cyl('tube', TUBE_R, 400, axis='Y', loc=(0, 0, TUBE_Z), seg=160)
smooth(tube, 30)
setmat(tube, M_FRAME)

# saddle under the rail, cut to the tube's curve
sad = rounded_slab('saddle', 2.7, 4.4, 1.3, 0.35, 0.12, 0.0, seg=8)
for v in sad.data.vertices:
    v.co.z -= 1.25
cut = cyl('cut', TUBE_R + 0.001, 80, axis='Y', loc=(0, 0, TUBE_Z), seg=160)
boolean(sad, cut)

# dovetail: narrow at the base, wide at the top (rail runs along Y, 40 mm)
DT_B, DT_T, DT_H = 1.6, 2.2, 0.5
if V1:
    rail = prism_y('rail', [(-DT_B / 2, 0.0), (DT_B / 2, 0.0), (DT_T / 2, DT_H), (-DT_T / 2, DT_H)], -2.0, 2.0)
else:
    # rev 2: the two top corners of the dovetail are rounded R 1 mm in the profile itself (not left to the bevel modifier)
    def rounded_corner(p_prev, p, p_next, r, n=8):
        a = (Vector(p_prev) - Vector(p)).normalized(); b = (Vector(p_next) - Vector(p)).normalized()
        half = a.angle(b) / 2; d = r / math.tan(half)
        t1 = Vector(p) + a * d; t2 = Vector(p) + b * d
        c = Vector(p) + (a + b).normalized() * (r / math.sin(half))
        a1 = math.atan2(t1.y - c.y, t1.x - c.x); a2 = math.atan2(t2.y - c.y, t2.x - c.x)
        if a2 - a1 > math.pi: a2 -= 2 * math.pi
        if a1 - a2 > math.pi: a2 += 2 * math.pi
        return [(c.x + r * math.cos(a1 + (a2 - a1) * k / n), c.y + r * math.sin(a1 + (a2 - a1) * k / n)) for k in range(n + 1)]
    P0, P1, P2, P3 = (-DT_B / 2, 0.0), (DT_B / 2, 0.0), (DT_T / 2, DT_H), (-DT_T / 2, DT_H)
    prof = [P0, P1] + rounded_corner(P1, P2, P3, 0.1) + rounded_corner(P2, P3, P0, 0.1)
    rail = prism_y('rail', prof, -2.0, 2.0)
    # round the two ends of the rail too: 1 mm chamfer-round by the bevel below
# join rail + saddle in one body (brazed), then soften every edge
rail.select_set(True)
sad.select_set(True)
bpy.context.view_layer.objects.active = rail
bpy.ops.object.join()
rail = bpy.context.view_layer.objects.active
rail.name = 'rail'
# stop at the +Y end the latch clicks over
if V1:
    stop = box('stop', (1.0, 0.25, 0.28), (0, 1.86, DT_H + 0.13))
else:
    # rev 2: a ramped stop. The shoe slides on from the +Y end: the latch rides up the 13 mm ramp and drops behind the 5 mm square catch face.
    stop = prism_x("stop", [(0.55, DT_H - 0.02), (1.98, DT_H - 0.02), (0.65, DT_H + 0.5), (0.55, DT_H + 0.48)], -0.5, 0.5)
stop.select_set(True)
rail.select_set(True)
bpy.context.view_layer.objects.active = rail
bpy.ops.object.join()
rail = bpy.context.view_layer.objects.active
edge_bevel(rail, 0.035 if V1 else 0.075, 3 if V1 else 5, 35 if V1 else 25)   # rev 2: 0.75 mm round on the dovetail top and stop
smooth(rail, 35)
setmat(rail, M_RAIL)
for o in bpy.context.selected_objects:
    o.select_set(False)

# ---------- 2 · damper pad ----------
CLR = 0.02  # 0.2 mm per flank
pad = rounded_slab('pad', DT_T - 0.1, 5.4, 0.2, 0.45, 0.06, 0.06, seg=10)
smooth(pad, 40)
setmat(pad, M_PAD)

# ---------- 3 · shoe ----------
SX, SY, SZ = 5.0, 6.6, 1.6
shoe = rounded_slab('shoe', SX, SY, SZ, 0.7, 0.38, 0.1, seg=14, draft_deg=2.0)
# dovetail channel through the full length, 0.2 mm clearance per flank, room for the pad
CH = DT_H + 0.2 + 0.02
ch = prism_y('ch', [(-(DT_B / 2 + CLR), -0.2), ((DT_B / 2 + CLR), -0.2), ((DT_T / 2 + CLR), CH), (-(DT_T / 2 + CLR), CH)], -4, 4)
boolean(shoe, ch)
# drain slots: one through each side wall into the channel, near its floor
for side in (-1, 1):
    sl = rounded_slab('slot', 1.8, 0.3, 2.6, 0.14, 0.0, 0.0, seg=10)
    for v in sl.data.vertices:  # slab x -> Y (length), slab y -> Z (height), slab z -> X (through the wall)
        x, y, z = v.co.x, v.co.y, v.co.z
        v.co = Vector((side * (z - 1.3 + 2.0), x - 0.4, y + 0.42))
    boolean(shoe, sl)
# latch pocket at the +Y end of the top face
pk = rounded_slab('pocket', 2.7, 2.4, 1.0, 0.3, 0.0, 0.0, seg=10)
pk.location = (0, SY / 2 - 0.85, SZ - 0.55)
boolean(shoe, pk)
# 6 mm pin bore across the shoe behind the rail end (0.1 mm clearance)
bore = cyl('bore', 0.31, 8, axis='X', loc=(0, -2.55, 0.35), seg=64)
boolean(shoe, bore)
# shallow accessory face on top (0.4 mm recess)
rec = rounded_slab('rec', 3.6, 3.4, 0.2, 0.5, 0.0, 0.0, seg=10)
rec.location = (0, -0.75, SZ - 0.04)
boolean(shoe, rec)
edge_bevel(shoe, 0.04, 3, 40)
smooth(shoe, 40)
setmat(shoe, M_SHOE)

# ---------- 4 · latch: stainless spring strip + overmoulded orange tab ----------
lc = bpy.data.curves.new('latch', 'CURVE')
lc.dimensions = '2D'
spl = lc.splines.new('BEZIER')
prof = [(-1.1, 0.0), (0.4, 0.0), (0.95, -0.25), (1.05, -0.85), (0.85, -1.05)]
spl.bezier_points.add(len(prof) - 1)
for bp_, (y, z) in zip(spl.bezier_points, prof):
    bp_.co = (y, z, 0)
    bp_.handle_left_type = bp_.handle_right_type = 'AUTO'
lc.extrude = 0.9
lc.resolution_u = 24
latch = link(bpy.data.objects.new('latch', lc))
latch.rotation_euler = (math.pi / 2, 0, math.pi / 2)  # curve XY -> world YZ, extrude along X
bpy.context.view_layer.objects.active = latch
latch.select_set(True)
bpy.ops.object.convert(target='MESH')
latch = bpy.context.view_layer.objects.active
sol = latch.modifiers.new('s', 'SOLIDIFY')
sol.thickness = 0.08
sol.offset = 0
apply_mods(latch)
edge_bevel(latch, 0.015, 2, 40)
smooth(latch, 40)
setmat(latch, M_SPRING)
latch.select_set(False)

tab = rounded_slab('tab', 2.4, 1.5 if V1 else 1.55, 0.62 if V1 else 0.74, 0.35, 0.18, 0.04 if V1 else 0.12, seg=10)
tab.location = (0, -0.45, 0.0)
# knurl: seven grooves across the top
for i in range(7):
    g = cyl('g', 0.06, 3.0, axis='X', loc=(0, -0.45 - 0.54 + i * 0.18, 0.64 if V1 else 0.76), seg=24)
    boolean(tab, g)
edge_bevel(tab, 0.02, 2, 40)
smooth(tab, 40)
setmat(tab, M_TAB)

# ---------- 5 · pin + pull ring + tether ----------
pin = cyl('pin', 0.3, 5.6, axis='X', loc=(0.4, 0, 0), seg=64)
edge_bevel(pin, 0.06, 4, 30)
smooth(pin, 30)
setmat(pin, M_PIN)
head = cyl('head', 0.45, 0.35, axis='X', loc=(-2.55, 0, 0), seg=64)
edge_bevel(head, 0.06, 3, 30)
smooth(head, 30)
setmat(head, M_PIN)
bpy.ops.mesh.primitive_torus_add(major_radius=0.85, minor_radius=0.09, major_segments=96, minor_segments=20,
                                 location=(-3.55, 0, 0), rotation=(math.pi / 2, 0, 0))
ring = bpy.context.active_object
smooth(ring, 30)
setmat(ring, M_PIN)
tc = bpy.data.curves.new('tether', 'CURVE')
tc.dimensions = '3D'
ts = tc.splines.new('BEZIER')
tp = [(-4.35, 0, 0), (-4.9, 0.3, -0.9), (-4.1, 0.5, -1.7)]
if not V1:
    # rev 2: the 2 mm tether runs from the pull ring down to a moulded eyelet on the shoe's top face (set after the explode)
    tp = [(-4.35, 0, 0), (-4.8, 0.25, -1.2), (-4.2, 0.55, -2.6)]
ts.bezier_points.add(len(tp) - 1)
for b_, c in zip(ts.bezier_points, tp):
    b_.co = c
    b_.handle_left_type = b_.handle_right_type = 'AUTO'
tc.bevel_depth = 0.05
tc.bevel_resolution = 4
tc.use_fill_caps = True
teth = link(bpy.data.objects.new('tether', tc))
teth.data.materials.append(M_CABLE)
ferr = cyl('ferrule', 0.11, 0.4, axis='X', loc=(-4.1, 0.5, -1.7), seg=32)
edge_bevel(ferr, 0.02, 2, 30)
smooth(ferr, 30)
setmat(ferr, M_PIN)

# ---------- explode on one axis (Z, the rail normal) ----------
GAP = 0 if ASSEMBLED else 1
Z_PAD = DT_H + 1.35 * GAP
Z_SHOE = DT_H + 0.02 + (3.0 * GAP) - (DT_H + 0.02) * (1 - GAP)
pad.location = (0, -0.6, Z_PAD if GAP else DT_H)
shoe.location = (0, 0, Z_SHOE if GAP else -0.02)
latch_base = (0, SY / 2 - 1.55, 0)
Z_LATCH = (Z_SHOE + SZ + 2.0) if GAP else SZ - 0.08
latch.location = (0, SY / 2 - 1.6, Z_LATCH)
if V1:
    tab.location = (0, SY / 2 - 1.6 - 0.35, Z_LATCH + 0.04)
else:
    # rev 2: the tab is overmoulded round the flat end of the spring (strip runs through it 0.2 mm above its underside
    # centre line) and a tapered collar on its +Y face grips the strip where it leaves the plastic.
    tab.location = (0, SY / 2 - 1.6 - 0.5, Z_LATCH - 0.24)
    col = rounded_slab('collar', 2.05, 0.5, 0.5, 0.18, 0.12, 0.08, seg=10, draft_deg=0.0)
    for v in col.data.vertices:   # taper toward +Y: full section at the tab face, 70 % at the tip
        t = (v.co.y + 0.25) / 0.5
        v.co.x *= 1 - 0.3 * t
        v.co.z = (v.co.z - 0.25) * (1 - 0.35 * t) + 0.25
    col.location = (0, SY / 2 - 1.6 - 0.5 + 0.775 + 0.2, Z_LATCH - 0.25)
    edge_bevel(col, 0.02, 2, 40)
    smooth(col, 40)
    setmat(col, M_TAB)
Z_PIN = (Z_LATCH + 2.3) if GAP else 0.35
for o, dx in ((pin, 0), (head, 0), (ring, 0), (teth, 0), (ferr, 0)):
    o.location.y += -2.55
    o.location.z += Z_PIN
    o.location.x += (0.0 if GAP else 0.0)

if not V1:
    # eyelet: a moulded bridge loop on the shoe's top face, -X side beside the latch pocket (moves with the shoe)
    EY = Vector((-1.78, 1.9, SZ - 0.1))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.42, minor_radius=0.13, major_segments=64, minor_segments=16,
                                     location=(EY.x, EY.y, shoe.location.z + EY.z), rotation=(0, math.pi / 2, 0))
    eye = bpy.context.active_object
    eye.name = 'eyelet'
    base = rounded_slab('eyebase', 0.52, 1.25, 0.16, 0.2, 0.06, 0.0, seg=8)
    base.location = (EY.x, EY.y, shoe.location.z + EY.z - 0.06)
    for o in (eye, base):
        smooth(o, 35)
        setmat(o, M_SHOE)
    # tether: from the ring down to the eyelet, a loose S; ends in a crimped loop through the eyelet
    ring_w = Vector((-4.4, -2.55, Z_PIN))
    eye_w = Vector((EY.x, EY.y, shoe.location.z + EY.z + 0.44))
    pts = [ring_w, ring_w + Vector((-0.4, 0.6, -1.5)), Vector((-3.7, 0.2, (ring_w.z + eye_w.z) / 2 - 0.2)),
           eye_w + Vector((-1.1, -0.3, 0.9)), eye_w + Vector((-0.1, 0, 0.05))]
    ts.bezier_points.add(len(pts) - len(ts.bezier_points))
    for b_, c in zip(ts.bezier_points, pts):
        b_.co = c - teth.location
        b_.handle_left_type = b_.handle_right_type = 'AUTO'
    bpy.data.objects.remove(ferr, do_unlink=True)   # the crimp sits at the loop instead
    ferr = cyl('ferrule', 0.1, 0.36, axis='Z', loc=(0, 0, 0), seg=32)
    ferr.location = eye_w + Vector((-0.42, -0.1, 0.36))
    ferr.rotation_euler = (math.radians(8), math.radians(-48), 0)
    edge_bevel(ferr, 0.02, 2, 30)
    smooth(ferr, 30)
    setmat(ferr, M_PIN)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.26, minor_radius=0.055, major_segments=48, minor_segments=12,
                                     location=eye_w + Vector((0, 0, -0.02)), rotation=(0, 0, 0))
    lp = bpy.context.active_object
    lp.name = 'tetherloop'
    smooth(lp, 30)
    setmat(lp, M_CABLE)

# ---------- studio ----------
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = SPP
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.film_transparent = False
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'None'
sc.view_settings.exposure = 0.0

world = bpy.data.worlds.new('w')
sc.world = world
world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.62, 0.62, 0.62, 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.3

# sweep: floor curving up into a back wall, a shade greyer than the page paper
sw = bpy.data.curves.new('sweep', 'CURVE')
sw.dimensions = '2D'
s = sw.splines.new('BEZIER')
spts = [(-400, -4.06), (30, -4.06), (60, 20), (62, 400)]
s.bezier_points.add(len(spts) - 1)
for b_, (y, z) in zip(s.bezier_points, spts):
    b_.co = (y, z, 0)
    b_.handle_left_type = b_.handle_right_type = 'AUTO'
sw.extrude = 600
sweep = link(bpy.data.objects.new('sweep', sw))
sweep.rotation_euler = (math.pi / 2, 0, math.pi / 2 + math.radians(28))
M_SWEEP = bpy.data.materials.new('sweepm')
M_SWEEP.use_nodes = True
pp = M_SWEEP.node_tree.nodes['Principled BSDF']
pp.inputs['Base Color'].default_value = (0.66, 0.655, 0.64, 1)
pp.inputs['Roughness'].default_value = 0.9
sweep.data.materials.append(M_SWEEP)

def area(name, loc, size, power, look_at=(0, 0, 2.5), sx=None, color=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA')
    l.shape = 'RECTANGLE'
    l.size = size
    l.size_y = sx if sx else size
    l.energy = power
    l.color = color
    o = link(bpy.data.objects.new(name, l))
    o.location = loc
    d = Vector(look_at) - Vector(loc)
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return o

# key: large soft box from camera-left, high; fill: weak from the right; rim: behind, top-right
area('key', (-26, 14, 30), 22, 16000, sx=16)
area('fill', (30, 22, 8), 20, 1200)
rim = area('rim', (10, -30, 22), 6, 9000, sx=26)
area('top', (0, 0, 40), 10, 1500)

cam_d = bpy.data.cameras.new('cam')
cam_d.lens = 85
cam = link(bpy.data.objects.new('cam', cam_d))
sc.camera = cam
target = Vector((0, 0.0, 4.75 if GAP else 0.6))
cam.location = target + Vector((24, 46, 13 if GAP else 26)) * (0.78 if GAP else 0.5)
cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam_d.dof.use_dof = False
if GAP:
    cam_d.lens = 70

bpy.context.view_layer.update()
for o in (latch, tab, shoe, pad, pin):
    bb=[o.matrix_world @ Vector(c) for c in o.bound_box]
    print('BB', o.name, [round(min(v[i] for v in bb),2) for i in range(3)], [round(max(v[i] for v in bb),2) for i in range(3)])
if '--bb' in sys.argv: sys.exit(0)
sc.render.filepath = OUT
sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True)
print('WROTE', OUT)
