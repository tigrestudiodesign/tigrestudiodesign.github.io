"""SOFT SYSTEMS EVO, how the armrest fixes to the door (PROPOSED, not printed or tested).
Builds, around Henry's print file SS03-A_EVO_E9_ARMREST.stl (240 x 80 mm plate, R28 corners, z -0.8..0):
  1 a printed TPU perimeter flange (the 0.8 mm plate grows to 1.6 mm, 6 mm wide, round the edge)
  2 a rigid PC/ABS bezel that clamps the flange and sits 1.6 mm proud of the door surface
  3 eight snap legs moulded on the bezel that pass through slots in the 2.5 mm door-card substrate and hook under it
  4 a stand-in door-card substrate with a 2.8 mm deep pocket
and renders it in Blender Cycles: VIEW=seat (three-quarter, whole part) or VIEW=section (cut at x=120 through a snap leg).
usage: /usr/bin/python3.11 tools/softevo_fixing_render.py ARMREST.stl OUT.png   env F_VIEW seat|section, F_W F_H F_SPP,
       F_PROJ="x,y,z;..." prints pixel positions of model points (mm) for call-outs, F_NORENDER=1."""
import sys, os, math, numpy as np, bpy, bmesh, mathutils
STL, OUT = sys.argv[1], sys.argv[2]
E = lambda k, d: float(os.environ.get('F_' + k, d))
VIEW = os.environ.get('F_VIEW', 'seat'); SEC = VIEW == 'section'; XC = 120.0
U = 0.001
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]; return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]
def mat(name, hexc, rough, metal=0.0, spec=.4, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(hexc) + [1]; b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; b.inputs['Specular IOR Level'].default_value = spec
    b.inputs['Coat Weight'].default_value = coat; return m
M_LAT = mat('lat', '#54575E', .60, spec=.32)
M_MID = mat('mid', '#FF4A12', .60, spec=.32)
M_FIRM = mat('firm', '#FFB62E', .60, spec=.32)
M_TPU = mat('tpu', '#1B1C1F', .80, spec=.3)          # plate + flange, matte 4 GU
M_BEZ = mat('bez', os.environ.get('F_BEZC', '#8A857E'), E('BEZR', .38), metal=E('BEZM', 0), spec=E('BEZS', .5), coat=E('BEZCOAT', .2))   # PC/ABS moulded in colour, satin warm grey          # PC/ABS, satin nickel plate (PVD look), ~35 GU target
M_DOOR = mat('door', '#E2DBCE', .55, spec=.35)        # stand-in door card, cream
M_SUB = mat('sub', '#3A3B3E', .7)                     # substrate (PP-T20 stand-in), grey
CUT = {'tpu': mat('cut_tpu', '#4A4C52', .9), 'bez': mat('cut_bez', '#D9D3C8', .5), 'door': mat('cut_door', '#7D7871', .9)}

# ---- rounded-rectangle rings with a fixed sample count, so rings at different offsets line up
def ring(off, z, nc=18, nl=40, ns=14):
    hw, hh, r = 120 - 28, 40 - 28, 28 + off
    pts = []
    corners = [((120 + hw, 40 + hh), 0), ((120 - hw, 40 + hh), 90), ((120 - hw, 40 - hh), 180), ((120 + hw, 40 - hh), 270)]
    for i, ((cx, cy), a0) in enumerate(corners):
        for k in range(nc):
            a = math.radians(a0 + 90 * k / nc); pts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
        # straight run to the next corner
        a1 = math.radians(a0 + 90); p0 = (cx + r * math.cos(a1), cy + r * math.sin(a1))
        (nx, ny), _ = corners[(i + 1) % 4]; p1 = (nx + r * math.cos(a1), ny + r * math.sin(a1))
        n = nl if i % 2 == 0 else ns
        for k in range(n):
            t = k / n; pts.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, z))
    return pts
def loft(name, prof, m):
    """sweep a closed (offset, z) profile round the plate outline"""
    rings = [ring(o, z) for o, z in prof]; N = len(rings[0]); P = len(rings)
    v = [p for rr in rings for p in rr]; f = []
    for j in range(P):
        jn = (j + 1) % P
        for i in range(N):
            ii = (i + 1) % N; f.append((j * N + i, j * N + ii, jn * N + ii, jn * N + i))
    me = bpy.data.meshes.new(name); me.from_pydata([(x * U, y * U, z * U) for x, y, z in v], [], f); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.materials.append(m); ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(40)) if hasattr(me, 'set_sharp_from_angle') else None
    return ob
def slab(name, off, z0, z1, m):
    """flat rounded-rect solid (caps + wall)"""
    bm = bmesh.new()
    b = [bm.verts.new((x * U, y * U, z0 * U)) for x, y, _ in ring(off, z0)]
    t = [bm.verts.new((x * U, y * U, z1 * U)) for x, y, _ in ring(off, z1)]
    bm.faces.new(b[::-1]); bm.faces.new(t); N = len(b)
    for i in range(N): bm.faces.new((b[i], b[(i + 1) % N], t[(i + 1) % N], t[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); return ob
def box(name, c, s, m, rot=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=[x * U for x in c]); o = bpy.context.object; o.name = name
    o.scale = [x * U for x in s]; o.rotation_euler = (0, 0, rot); bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    o.data.materials.append(m); return o

# ---- 1 flange (printed with the plate, TPU 95A)
flange = loft('flange', [(-0.2, -0.8), (6.0, -0.8), (6.0, 0.5), (5.7, 0.8), (0.9, 0.8), (0.6, 0.5), (0.6, 0.0), (-0.2, 0.0)], M_TPU)
# ---- 2 bezel (PC/ABS, plated): clamps the flange top, steps over the pocket edge onto the door surface
BZ = [(0.95, 0.85), (6.3, 0.85), (6.3, -0.8), (7.6, -0.8), (7.6, 0.3), (9.2, 0.3), (9.2, 2.05), (11.6, 2.05), (11.9, 2.35),
      (11.5, 2.95), (10.4, 3.4), (8.5, 3.6), (3.4, 3.6), (1.9, 3.4), (1.2, 2.9), (0.95, 2.2)]
if os.environ.get('F_BZV', '1') == '2':
    # rev 2 (b194): stepped crown + 0.6 mm reveal groove between crown and a lower outer shoulder
    BZ = [(0.95, 0.85), (6.3, 0.85), (6.3, -0.8), (7.6, -0.8), (7.6, 0.3), (9.2, 0.3), (9.2, 2.05), (11.6, 2.05), (11.9, 2.35),
          (11.75, 2.75), (11.3, 3.0), (9.05, 3.0), (9.0, 2.95), (9.0, E('GRV', 2.5)), (E('GI', 8.4), E('GRV', 2.5)), (E('GI', 8.4), 3.3), (E('GI', 8.4) - .25, 3.6), (E('GI', 8.4) - .8, 3.72),
          (3.4, 3.72), (1.9, 3.5), (1.2, 2.95), (0.95, 2.2)]
bezel = loft('bezel', BZ, M_BEZ)
# ---- 3 snap legs on the bezel skirt (offset 6.3..7.6), barb hooks under the substrate (z -3.3)
legs = []
def leg_at(x, y, nx, ny, w=8.0):
    """leg on the straight run; n = outward normal"""
    ang = math.atan2(ny, nx)
    bm = bmesh.new()
    # profile in (outward d, z): leg 6.3..7.6, z -0.8 .. -5.6, barb to 8.5 at z -3.45, ramp to 7.6 at z -5.2
    prof = [(6.3, -0.8), (7.6, -0.8), (7.6, -3.4), (8.9, -3.4), (8.9, -3.75), (7.6, -5.2), (7.0, -5.6), (6.3, -5.6)]   # barb catches 0.9 mm under the slot edge (8.0)
    tx, ty = -ny, nx
    def P(d, z, s): return mathutils.Vector(((x + nx * (d - 0) + tx * s) * U, (y + ny * (d - 0) + ty * s) * U, z * U))
    a = [bm.verts.new(P(d, z, -w / 2)) for d, z in prof]; b = [bm.verts.new(P(d, z, w / 2)) for d, z in prof]
    bm.faces.new(a[::-1]); bm.faces.new(b); n = len(prof)
    for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('leg'); bm.to_mesh(me); bm.free(); me.materials.append(M_BEZ)
    o = bpy.data.objects.new('leg', me); sc.collection.objects.link(o); legs.append(o)
    bv = o.modifiers.new('bv', 'BEVEL'); bv.width = .25 * U; bv.segments = 2; bv.limit_method = 'ANGLE'
    return o
# leg base point = plate edge point (offset 0) on each straight run; d measured from there
LEGPTS = [(60, 80, 0, 1), (120, 80, 0, 1), (180, 80, 0, 1), (60, 0, 0, -1), (120, 0, 0, -1), (180, 0, 0, -1), (0, 40, -1, 0), (240, 40, 1, 0)]
for x, y, nx, ny in LEGPTS: leg_at(x, y, nx, ny)
# ---- 4 door-card substrate: pocket floor + wall + door surface, with a slot per leg
floor = slab('floor', 12.0, -3.3, -0.8, M_SUB)
door = loft('door', [(9.5, -0.8), (12.0, -0.8), (12.0, -0.5), (E('DOORW', 70.0), -0.5), (E('DOORW', 70.0), 2.0), (10.5, 2.0), (9.8, 1.8), (9.5, 1.2)], M_DOOR)
for x, y, nx, ny in LEGPTS:
    sl = box('slot', (x + nx * 7.05, y + ny * 7.05, -2.05), (1.9 if nx == 0 else 2.6, 2.6 if nx == 0 else 1.9, 4.0) if False else
             ((8.6, 1.9, 4.0) if nx == 0 else (1.9, 8.6, 4.0)), M_SUB)
    md = floor.modifiers.new('slot', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = sl; md.solver = 'EXACT'; sl.hide_render = True; sl.hide_viewport = True
# ---- service notch (b194): a dished relief in the door surface and the bezel's outer shoulder, so a trim tool or nail can lift the bezel
if os.environ.get('F_NOTCH'):
    nx_, ny_, nz_ = [float(t) for t in os.environ['F_NOTCH'].split(',')]
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=1, location=(nx_ * U, ny_ * U, nz_ * U)); ns = bpy.context.object
    ns.scale = (E('NSX', 9) * U, E('NSY', 6) * U, E('NSZ', 3.2) * U); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ns.hide_render = True; ns.hide_viewport = True
    for o in (door, bezel):
        md = o.modifiers.new('notch', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = ns; md.solver = 'EXACT'
# ---- the print file
import trimesh
tm = trimesh.load(STL); parts = tm.split(only_watertight=False)
def add_tm(name, meshes, m):
    if not meshes: return None
    mm = trimesh.util.concatenate(meshes); v = np.array(mm.vertices, np.float32) * U; f = np.array(mm.faces)
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel())
    me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel()); me.polygons.add(len(f))
    me.polygons.foreach_set('loop_start', np.arange(0, f.size, 3)); me.polygons.foreach_set('loop_total', np.full(len(f), 3)); me.update()
    me.materials.append(m); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
plate = [p for p in parts if p.extents[0] > 200]; rest = [p for p in parts if p.extents[0] <= 200]
def diam(p):   # strut size: 4V/A of a closed strut is about its diameter
    return 4 * abs(p.volume) / max(p.area, 1e-9)
groups = {'lat': [], 'mid': [], 'firm': []}
for p in rest:
    if SEC and p.bounds[1][0] > XC - 0.2: continue
    d = diam(p)
    if os.environ.get('F_ZONES'): groups['firm' if d >= E('TF', 1.70) else 'mid' if d >= E('TM', 1.40) else 'lat'].append(p)
    else: groups['lat'].append(p)   # one colour: SIGNAL soft grey, as F.1
add_tm('lat', groups['lat'], M_LAT); add_tm('mid', groups['mid'], M_MID); add_tm('firm', groups['firm'], M_FIRM)
pl = add_tm('plate', plate, M_TPU)
print('groups', {k: len(v) for k, v in groups.items()}, flush=True)
# ---- section cut: every solid of ours (and the plate) loses x > 120
if SEC:
    for o, key in [(flange, 'tpu'), (bezel, 'bez'), (floor, 'door'), (door, 'door'), (pl, 'tpu')] + [(l, 'bez') for l in legs]:
        c = box('cut', (XC + 200, 40, 0), (400, 400, 200), CUT[key]); c.hide_render = True; c.hide_viewport = True
        md = o.modifiers.new('cut', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = c; md.solver = 'EXACT'
        try: md.material_mode = 'TRANSFER'
        except Exception: pass
        if CUT[key].name not in [m.name for m in o.data.materials]: o.data.materials.append(CUT[key])
# apply the cuts and slots, then shade the cut faces flat
for o in list(sc.objects):
    if o.type == 'MESH' and o.modifiers and not o.hide_render and o.name not in ('lat', 'mid', 'firm'):
        bpy.context.view_layer.objects.active = o
        for md in list(o.modifiers):
            if md.type == 'BOOLEAN': bpy.ops.object.modifier_apply(modifier=md.name)
        for p in o.data.polygons:
            if SEC and abs(p.center.x - XC * U) < 1e-6: p.use_smooth = False
        if hasattr(o.data, 'set_sharp_from_angle'): o.data.set_sharp_from_angle(angle=math.radians(40))
        if os.environ.get('F_NOTCH') and o.name == 'door':   # long boolean slivers on the flat door top shade as streaks: keep flat faces flat
            for p in o.data.polygons:
                if p.normal.z > 0.9995: p.use_smooth = False
# ---- table under the sample (catches the contact shadow)
bpy.ops.mesh.primitive_plane_add(size=3, location=(.12, .04, E('FLZ', -5.62) * U)); fl = bpy.context.object
fl.data.materials.append(mat('table', os.environ.get('F_FLC', '#BDB6A9'), .85, spec=.25))
# ---- world, camera, light
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = lin('#CFC9BD') + [1]; bg.inputs[1].default_value = E('WORLD', .12)
if SEC:
    tgt = mathutils.Vector((E('TX', 120), E('TY', 84), E('TZ', -0.5))) * U; pos = mathutils.Vector((E('CX', 168), E('CY', 112), E('CZ', 16))) * U
else:
    tgt = mathutils.Vector((E('TX', 118), E('TY', 40), E('TZ', 4))) * U; pos = mathutils.Vector((E('CX', 20), E('CY', -300), E('CZ', 260))) * U
cd = bpy.data.cameras.new('c'); cd.clip_start = 0.002; cd.clip_end = 20; cd.lens = E('LENS', 85 if SEC else 70); cd.sensor_width = 36
cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); cam.location = pos
cam.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler(); sc.camera = cam
if E('FSTOP', 0) > 0:
    cd.dof.use_dof = True; cd.dof.focus_distance = (tgt - pos).length; cd.dof.aperture_fstop = E('FSTOP', 0)
k = (tgt - pos).length
def area(loc, sx, sy, p, col='#FFFFFF', look=None):
    l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p * k * k; l.color = lin(col)
    o = bpy.data.objects.new('l', l); sc.collection.objects.link(o); o.location = loc; o.visible_camera = False
    o.rotation_euler = ((look or tgt) - mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
dv = (tgt - pos).normalized(); side = dv.cross(mathutils.Vector((0, 0, 1))).normalized(); up = mathutils.Vector((0, 0, 1))
area(tgt - side * 1.2 * k - dv * E('KBK', -.2) * k + up * E('KUP', 1.1) * k, 1.4 * E('KS', 1) * k, .8 * E('KS', 1) * k, E('KEY', 30), '#FFF3E4')      # big soft key, left side
area(tgt + side * 1.4 * k - dv * .6 * k + up * .3 * k, 1.2 * k, 1.2 * k, E('FILL', 2.5), '#E6EEFF')    # weak fill, right
area(tgt + dv * 1.2 * k + side * .5 * k + up * .7 * k, 1.2 * k, .12 * k, E('RIM', 16), '#E4ECFF')      # thin rim from behind
area(tgt + up * 1.6 * k - dv * .3 * k, 1.6 * k, .5 * k, E('TOP', 6), '#FFFFFF')                         # overhead strip the plated bezel reflects
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(E('SPP', 160)); sc.cycles.use_denoising = True
sc.render.resolution_x = int(E('W', 1800)); sc.render.resolution_y = int(E('H', 1200)); sc.render.film_transparent = False
sc.view_settings.view_transform = 'AgX' if os.environ.get('F_AGX') else 'Standard'; sc.view_settings.look = 'None'
sc.cycles.max_bounces = 6; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
for o in sc.objects:
    if o.type == 'MESH' and not o.hide_render:
        ev = o.evaluated_get(dg); bb = [ev.matrix_world @ mathutils.Vector(c) for c in ev.bound_box]
        print('OBJ', o.name, len(ev.data.polygons), [round(min(b[i] for b in bb) / U, 1) for i in range(3)], [round(max(b[i] for b in bb) / U, 1) for i in range(3)], flush=True)
if os.environ.get('F_PROJ'):
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    for s in os.environ['F_PROJ'].split(';'):
        p = mathutils.Vector([float(t) for t in s.split(',')]) * U; c = world_to_camera_view(sc, cam, p)
        print('PROJ', s, round(c.x * sc.render.resolution_x), round((1 - c.y) * sc.render.resolution_y), flush=True)
if os.environ.get('F_DBG'): exec(open(os.environ['F_DBG']).read())
if os.environ.get('F_NORENDER'): sys.exit(0)
sc.render.image_settings.file_format = 'OPEN_EXR' if OUT.endswith('.exr') else 'PNG'
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('wrote', OUT, flush=True)
