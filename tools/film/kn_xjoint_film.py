"""KNIT NODES film shot: the rib 1x1 sleeves knitted in the round onto the robotic X-joint, rebuilt in Blender from the page's own rules
(full/index.html, page knit-nodes): the loop equation x = w*u + A*sin 2pi u, y = H(1 - cos 2pi u)/2, z = +-D*cos 4pi u (purl = flipped z),
the rib 1x1 rule (purl on every other column), the rib row of the behaviour table KB (20 stitches a round, 125 % stretch, 78 % of capacity,
84 rounds), two rods at 60 degrees, radius 1, passing 0.45 either side of the node (Henry's knit_render.py short_rods), one sleeve per strut,
yarn of one sleeve trimmed where it would sit inside the other. Stitches per round are fixed, so loops open up as the sleeve swells over
the node; each round is coloured with the page's strain ramp (knRamp) by the share of capacity it uses, peaking at 78 %.
This is not Henry's Rhino mesh (that .3dm is 104 MB and not in the cloud): it is a new build from the same published rules.
The shot: rounds appear cuff to cuff on both sleeves in white yarn (the page's Material view), then the strain colours fade in (Strain view),
while the camera swings. Blender Cycles, Tigre Studio, Dec 25 2026.
usage: python3.11 tools/film/kn_xjoint_film.py OUTDIR    env FN (48) F0 F1 FILM_W FILM_H FILM_SPP (1280 720 10) ONLY (frame list)"""
import sys, os, math
import bpy, mathutils
from mathutils import Vector
OUTD = sys.argv[1]; os.makedirs(OUTD, exist_ok=True)
FN = int(os.environ.get('FN', 48)); F0 = int(os.environ.get('F0', 0)); F1 = int(os.environ.get('F1', FN))
W = int(os.environ.get('FILM_W', 1280)); H = int(os.environ.get('FILM_H', 720)); SPP = int(os.environ.get('FILM_SPP', 10))
ONLY = [int(x) for x in os.environ.get('ONLY', '').split(',') if x]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene

def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]; return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c] + [1]

# ---- page data: rib 1x1 row of KB = [st/round, stretch %, % of capacity, rounds]
ST, SR, CAP, RD = 20, 125, 78, 84
R_ROD, HALF, OFF, AL = 1.0, 8.0, 0.45, math.radians(60)
RC = 1.16                       # relaxed sleeve radius: fits the cuff over the rod
RN = RC * (1 + SR / 100) * .92  # node radius: the sleeve swells by the rated stretch (92 % reached on the bulge's crown line)
SIG = 2.3                       # bulge width along the strut
LS = 6.4                        # sleeve half length (cuff to cuff 12.8, rods 16)
YARN = .052

dirs = [Vector((math.cos(AL), 0, math.sin(AL))), Vector((-math.cos(AL), 0, math.sin(AL)))]
offs = [Vector((0, OFF, 0)), Vector((0, -OFF, 0))]
def rad(s): return RC + (RN - RC) * math.exp(-(s / SIG) ** 2)
def frame_of(i):
    d = dirs[i]; a = Vector((0, 1, 0)).cross(d).normalized(); b = d.cross(a).normalized(); return d, a, b
def inside(p, j):                      # is point p inside sleeve j (with a little clearance)?
    d = dirs[j]; o = offs[j]; v = p - o; s = v.dot(d)
    if abs(s) > LS: return False
    return (v - d * s).length < rad(s) - .02

def ramp(u):                           # knRamp from the page
    R = [(0, (40, 90, 200)), (.45, (60, 180, 120)), (.9, (240, 210, 60)), (1.05, (240, 160, 48)), (1.25, (220, 50, 40))]
    for i in range(1, len(R)):
        if u <= R[i][0]:
            t = max(0, (u - R[i-1][0]) / (R[i][0] - R[i-1][0])); c = [R[i-1][1][k] + (R[i][1][k] - R[i-1][1][k]) * t for k in range(3)]
            return lin('#%02X%02X%02X' % tuple(int(round(x)) for x in c))[:3]
    return lin('#DC3228')[:3]

# ---- yarn: one closed round per row, loops from the page's loop equation, then trimmed against the other sleeve
PPS = 18                               # points per stitch
rounds = []                            # (sleeve, k, [polylines], colour)
for i in range(2):
    d, a, b = frame_of(i); o = offs[i]
    for k in range(RD):
        s0 = -LS + (k + .5) * 2 * LS / RD; hrow = 2 * LS / RD
        pts = []
        for j in range(ST):
            purl = (j % 2 == 1)        # rib 1x1: alternate knit and purl columns
            for q in range(PPS):
                u = q / PPS
                w = 1.0                # stitch width in units of the round (angle below)
                x = j + u + .26 * math.sin(2 * math.pi * u)            # A = 0.26 w  (> w/2pi: the head overhangs)
                y = 1.55 * hrow * (1 - math.cos(2 * math.pi * u)) / 2   # H = 1.55 rows: loops reach into the next round
                z = (-1 if purl else 1) * .095 * math.cos(4 * math.pi * u)  # D, flipped for purl
                if purl: z -= .05                                       # purl wales sink behind the knits
                s = s0 + y - .38 * hrow
                th = 2 * math.pi * x / ST
                r = rad(s) + YARN + z
                pts.append(o + d * s + (a * math.cos(th) + b * math.sin(th)) * r)
        pts.append(pts[0])
        other = 1 - i; polys = []; cur = []
        for p in pts:
            if inside(p, other):
                if len(cur) > 2: polys.append(cur)
                cur = []
            else: cur.append(p)
        if len(cur) > 2: polys.append(cur)
        if polys and polys[0][0] == pts[0] and len(polys) > 1 and polys[-1][-1] == pts[-1]:
            polys[0] = polys[-1][:-1] + polys[0]; polys.pop()
        u_cap = (rad(s0) / RC - 1) / (SR / 100) * (CAP / 100) / .92 * .92   # share of capacity, 78 % at the crown
        rounds.append((i, k, polys, ramp(u_cap), s0))

ym = bpy.data.materials.new('yarn'); ym.use_nodes = True; nt = ym.node_tree; bs = nt.nodes['Principled BSDF']
oi = nt.nodes.new('ShaderNodeObjectInfo'); nt.links.new(oi.outputs['Color'], bs.inputs['Base Color'])
bs.inputs['Roughness'].default_value = .62; bs.inputs['Sheen Weight'].default_value = .35; bs.inputs['Sheen Roughness'].default_value = .5
objs = []
for (i, k, polys, col, s0) in rounds:
    cu = bpy.data.curves.new('r%d_%d' % (i, k), 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = YARN; cu.bevel_resolution = 2
    cu.resolution_u = 2; cu.use_fill_caps = True
    for pl in polys:
        sp = cu.splines.new('POLY'); sp.points.add(len(pl) - 1)
        for n, p in enumerate(pl): sp.points[n].co = (p.x, p.y, p.z, 1)
    ob = bpy.data.objects.new(cu.name, cu); sc.collection.objects.link(ob); ob.data.materials.append(ym)
    objs.append((ob, i, k, col))

# ---- rods: satin grey #96989E, small edge bevel
rm = bpy.data.materials.new('rod'); rm.use_nodes = True; rb = rm.node_tree.nodes['Principled BSDF']
rb.inputs['Base Color'].default_value = lin('#96989E'); rb.inputs['Roughness'].default_value = .34; rb.inputs['Metallic'].default_value = .0
for i in range(2):
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=R_ROD, depth=2 * HALF)
    c = bpy.context.object; c.data.materials.append(rm)
    bpy.ops.object.shade_smooth()
    bv = c.modifiers.new('b', 'BEVEL'); bv.width = .08; bv.segments = 4; bv.limit_method = 'ANGLE'
    c.modifiers.new('ws', 'WEIGHTED_NORMAL')
    c.rotation_euler = Vector((0, 0, 1)).rotation_difference(dirs[i]).to_euler(); c.location = offs[i]

# ---- lift everything so the lower rod ends sit on the floor
Z0 = HALF * math.sin(AL) + R_ROD * math.cos(AL) - .02
for ob in bpy.context.scene.objects: ob.location.z += Z0

# ---- studio: dark cove like the page hero, soft key from the left, cool rim, weak fill
import bmesh
bm = bmesh.new(); RR = 10.0
pts = [(-90, 0)] + [(14 + RR * math.sin(math.radians(90 * i / 24)), RR - RR * math.cos(math.radians(90 * i / 24))) for i in range(25)] + [(14 + RR, 90)]
rows = [[bm.verts.new((x, y, z)) for y, z in pts] for x in (-140, 140)]
for i in range(len(pts) - 1): bm.faces.new((rows[0][i], rows[1][i], rows[1][i+1], rows[0][i+1]))
cm = bpy.data.meshes.new('cove'); bm.to_mesh(cm); bm.free()
for p in cm.polygons: p.use_smooth = True
cove = bpy.data.objects.new('cove', cm); sc.collection.objects.link(cove)
mc = bpy.data.materials.new('cove'); mc.use_nodes = True; t = mc.node_tree; bc = t.nodes['Principled BSDF']
ao = t.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 1.2; ao.samples = 8
mr = t.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0; mr.inputs['To Min'].default_value = .25
mx = t.nodes.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs['Fac'].default_value = 1
mx.inputs['Color1'].default_value = lin('#22252F')
t.links.new(ao.outputs['AO'], mr.inputs['Value']); t.links.new(mr.outputs['Result'], mx.inputs['Color2']); t.links.new(mx.outputs['Color'], bc.inputs['Base Color'])
bc.inputs['Roughness'].default_value = .85
cove.data.materials.append(mc)
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = lin('#14161E'); wd.node_tree.nodes['Background'].inputs[1].default_value = .35
LOOK = Vector((0, 0, Z0))
def area(name, loc, sx, sy, p, col='#FFFFFF', tgt=None):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = lin(col)[:3]
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.visible_camera = False; o.location = loc
    o.rotation_euler = ((tgt or LOOK) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
K = float(os.environ.get('KEY', 1.0))
area('key', (-14, -11, Z0 + 12), 10, 4, 9000 * K, '#FFF3E4')
area('rim', (9, 15, Z0 + 9), 9, 2.2, 7000 * K, '#D8E4FF')
area('fill', (15, -10, Z0 + 2), 8, 8, 900 * K)
area('top', (0, 0, Z0 + 22), 6, 6, 2500 * K, '#FFFFFF')

cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
cam.lens = float(os.environ.get('LENS', 50)); cam.shift_x = float(os.environ.get('SHX', -.17)); cam.shift_y = float(os.environ.get('SHY', .04))
cam.dof.use_dof = True; cam.dof.aperture_fstop = 11
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 0
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.render.film_transparent = False
ease = lambda t: t * t * (3 - 2 * t)
WHITE = lin('#F0EEE8')[:3]
frames = ONLY or list(range(F0, F1))
for f in frames:
    t = f / (FN - 1)
    knit = ease(min(1, t / .58))                # rounds appear cuff to cuff
    colk = ease(min(1, max(0, (t - .62) / .24)))  # strain colours fade in
    front = knit * RD
    for ob, i, k, col in objs:
        vis = k < front
        ob.hide_render = not vis
        ob.data.bevel_factor_end = 1.0 if k + 1 <= front else max(.02, front - k)
        ob.color = [WHITE[n] * (1 - colk) + col[n] * colk for n in range(3)] + [1]
    el = math.radians(float(os.environ.get('ELEV', 14))); az = math.radians(-104 + 26 * ease(t)); D = float(os.environ.get('DIST', 30))
    look = LOOK + Vector((0, 0, .2))
    co.location = look + Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))) * D
    co.rotation_euler = (look - co.location).to_track_quat('-Z', 'Y').to_euler(); cam.dof.focus_distance = D
    sc.render.filepath = os.path.join(OUTD, 'x_%03d.png' % f); bpy.ops.render.render(write_still=True); print('FRAME', f, flush=True)
print('DONE')
