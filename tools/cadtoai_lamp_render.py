"""CAD TO AI · back to CAD: the Twisted Ribbed Lamp rebuilt from twisted-lamp/lamp-data.json
(the same slice data the twisted-lamp 3D view uses: 41 slices x 384 points, outer + inner skin,
the lathe base from baseMesh()) and rendered in Blender Cycles in the AI-picked amber finish.

Run: /usr/bin/python3.11 tools/cadtoai_lamp_render.py OUT.png [W H SPP] [clay]
"""
import sys, json, math, base64, struct
import numpy as np
import bpy

OUT = sys.argv[1]
W = int(sys.argv[2]) if len(sys.argv) > 2 else 1440
H_PX = int(sys.argv[3]) if len(sys.argv) > 3 else 1820
SPP = int(sys.argv[4]) if len(sys.argv) > 4 else 128
CLAY = len(sys.argv) > 5 and sys.argv[5] == 'clay'
S = 0.001  # mm -> m

d = json.load(open('twisted-lamp/lamp-data.json'))
M, L, Mi, HH = d['M'], d['L'], d['Mi'], d['H']
p = d['presets'][0]  # ORIGINAL


def dec(b):
    raw = base64.b64decode(b)
    a = np.frombuffer(raw, dtype='<i2').astype(np.float64) / 100.0
    return a

ro = dec(p['ro']).reshape(L, M)
rii = dec(p['ri']).reshape(L, Mi)
ri = np.zeros((L, M))
for j in range(M):
    u = j / 4.0
    j0 = int(math.floor(u)) % Mi
    j1 = (j0 + 1) % Mi
    f = u - math.floor(u)
    ri[:, j] = rii[:, j0] * (1 - f) + rii[:, j1] * f
tw = np.array(p['tw'])

# upsample slices 4x with Catmull-Rom along height so the twist reads smooth
UP = 4
L2 = (L - 1) * UP + 1


def cr(a, t):
    n = len(a)
    out = []
    for k in range(L2):
        x = k / UP
        i = min(int(math.floor(x)), n - 2)
        f = x - i
        p0 = a[max(i - 1, 0)]; p1 = a[i]; p2 = a[i + 1]; p3 = a[min(i + 2, n - 1)]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (-p0 + 3 * p1 - 3 * p2 + p3) * f ** 3))
    return np.array(out)

ro2 = cr(ro, None); ri2 = cr(ri, None); tw2 = cr(tw, None)

verts = []
for i in range(L2):
    z = i / (L2 - 1) * HH
    for j in range(M):
        a = 2 * math.pi * j / M + tw2[i]
        verts.append((ro2[i, j] * math.cos(a) * S, ro2[i, j] * math.sin(a) * S, z * S))
for i in range(L2):
    z = i / (L2 - 1) * HH
    for j in range(M):
        a = 2 * math.pi * j / M + tw2[i]
        verts.append((ri2[i, j] * math.cos(a) * S, ri2[i, j] * math.sin(a) * S, z * S))

O = lambda i, j: i * M + (j % M)
I = lambda i, j: L2 * M + i * M + (j % M)
faces = []
for i in range(L2 - 1):
    for j in range(M):
        faces.append((O(i, j), O(i, j + 1), O(i + 1, j + 1), O(i + 1, j)))
        faces.append((I(i, j), I(i + 1, j), I(i + 1, j + 1), I(i, j + 1)))
for j in range(M):
    faces.append((O(0, j), I(0, j), I(0, j + 1), O(0, j + 1)))
    i = L2 - 1
    faces.append((O(i, j), O(i, j + 1), I(i, j + 1), I(i, j)))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

me = bpy.data.meshes.new('shade')
me.from_pydata(verts, [], faces)
me.update()
shade = bpy.data.objects.new('shade', me)
sc.collection.objects.link(shade)
for poly in me.polygons:
    poly.use_smooth = True
# 1 subdivision rounds the 4-point rib profile; crease the open rims so they stay crisp
sub = shade.modifiers.new('sub', 'SUBSURF'); sub.levels = 2; sub.render_levels = 2
bpy.context.view_layer.objects.active = shade
ec = me.attributes.new('crease_edge', 'FLOAT', 'EDGE')
rim = set()
for i in (0, L2 - 1):
    for j in range(M):
        rim.add(frozenset((O(i, j), O(i, j + 1)))); rim.add(frozenset((I(i, j), I(i, j + 1))))
for e in me.edges:
    if frozenset(e.vertices) in rim:
        ec.data[e.index].value = 0.85

# base: lathe of baseMesh() profile (R 62, H 28, shade seated 6 mm deep)
R, Hb, seat = 62.0, 28.0, 6.0
zb = seat - Hb
X = [0, .80, .76, 1, .97, 0]; Z = [0, 0, .35, .8, 1, 1]
raw = [(x * R, zb + Z[k] * Hb) for k, x in enumerate(X)]
pts = []
for k, pp in enumerate(raw):
    if k == 0 or k == len(raw) - 1:
        pts.append(pp); continue
    a, b = np.array(raw[k - 1]), np.array(raw[k + 1]); pv = np.array(pp)
    da = (a - pv) / np.linalg.norm(a - pv); db = (b - pv) / np.linalg.norm(b - pv)
    p1 = pv + da * 4; p2 = pv + db * 4
    for q in range(7):
        t = q / 6
        pts.append(tuple(p1 * (1 - t) ** 2 + pv * 2 * t * (1 - t) + p2 * t * t))
NS = 192
bv = []; bf = []
for k in range(NS):
    a = 2 * math.pi * k / NS
    for (r, z) in pts:
        bv.append((r * math.cos(a) * S, r * math.sin(a) * S, z * S))
P = len(pts)
for k in range(NS):
    k2 = (k + 1) % NS
    for q in range(P - 1):
        bf.append((k * P + q, k2 * P + q, k2 * P + q + 1, k * P + q + 1))
bm_ = bpy.data.meshes.new('base'); bm_.from_pydata(bv, [], bf); bm_.update()
for poly in bm_.polygons:
    poly.use_smooth = True
base = bpy.data.objects.new('base', bm_); sc.collection.objects.link(base)
# merge the axis points
bpy.context.view_layer.objects.active = base
base.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=1e-6); bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode='OBJECT'); base.select_set(False)
# groove: the shade's footprint, cut 6 mm deep, +0.3 mm clearance (dark ring read)
groove = bpy.data.meshes.new('groove')
gv = []; gf = []
for j in range(M):
    a = 2 * math.pi * j / M + tw2[0]
    ro0 = ro2[0, j] + 0.6; ri0 = ri2[0, j] - 0.6
    gv.append((ro0 * math.cos(a) * S, ro0 * math.sin(a) * S, (seat + 0.05) * S))
    gv.append((ri0 * math.cos(a) * S, ri0 * math.sin(a) * S, (seat + 0.05) * S))
for j in range(M):
    j2 = (j + 1) % M
    gf.append((2 * j, 2 * j2, 2 * j2 + 1, 2 * j + 1))
groove.from_pydata(gv, [], gf); groove.update()
gobj = bpy.data.objects.new('groove', groove); sc.collection.objects.link(gobj)


def mat(name, col, rough, spec=0.5, sss=0.0, sss_r=(1, .6, .3), sss_s=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = col
    b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = spec
    if sss > 0:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = sss_r
        b.inputs['Subsurface Scale'].default_value = sss_s
        b.subsurface_method = 'RANDOM_WALK'
    b.inputs['Coat Weight'].default_value = coat
    return m, b


def srgb(h):
    h = h.lstrip('#'); c = [int(h[k:k + 2], 16) / 255 for k in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1,)

if CLAY:
    clay, _ = mat('clay', srgb('#BDB6AA'), 0.6)
    shade.data.materials.append(clay); base.data.materials.append(clay)
else:
    am, _ = mat('amberPLA', srgb('#E2A06A'), 0.62, spec=0.35, sss=1.0, sss_r=(1.0, 0.55, 0.25), sss_s=0.0035)
    shade.data.materials.append(am)
    wal, bw = mat('walnut', srgb('#4A2F20'), 0.5, spec=0.4, coat=0.15)
    # fine turned rings: a noise stretched around the axis, very low amplitude
    nt = wal.node_tree
    tex = nt.nodes.new('ShaderNodeTexWave'); tex.wave_type = 'RINGS'; tex.rings_direction = 'Z'
    tex.inputs['Scale'].default_value = 60; tex.inputs['Distortion'].default_value = 6
    tex.inputs['Detail'].default_value = 4
    ramp = nt.nodes.new('ShaderNodeMixRGB'); ramp.blend_type = 'MIX'
    ramp.inputs['Color1'].default_value = srgb('#3A2418'); ramp.inputs['Color2'].default_value = srgb('#5A3B28')
    nt.links.new(tex.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bw.inputs['Base Color'])
    base.data.materials.append(wal)
gm, _ = mat('groove', srgb('#1A120C'), 0.9, spec=0.1)
gobj.data.materials.append(gm)

# set: a graded sweep, darker than the page paper so the glow and the rim read
bpy.ops.mesh.primitive_plane_add(size=1)
fl = bpy.context.object; fl.name = 'sweep'
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.object.mode_set(mode='OBJECT')
# build a cove by hand
cv = []; cf = []
NX, NY = 2, 60
for yi in range(NY + 1):
    t = yi / NY
    # floor from y=-1.2 to y=0.35 then curve up
    if t < 0.6:
        y = -1.2 + t / 0.6 * 1.55; z = 0
    else:
        u = (t - 0.6) / 0.4; ang = u * math.pi / 2; rr = 0.35
        y = 0.35 + rr * math.sin(ang); z = rr * (1 - math.cos(ang))
        if u >= 1: pass
    for xi in range(NX + 1):
        cv.append((-1.5 + 3 * xi / NX, y, z))
for yi in range(NY):
    for xi in range(NX):
        a = yi * (NX + 1) + xi
        cf.append((a, a + 1, a + NX + 2, a + NX + 1))
cvm = bpy.data.meshes.new('cove'); cvm.from_pydata(cv + [(-1.5, 0.7, 1.4), (1.5, 0.7, 1.4)], [], cf + [((NY) * (NX + 1), (NY) * (NX + 1) + 2, NY * (NX + 1) + 4, NY * (NX + 1) + 3)] if False else cf)
cvm.update()
for poly in cvm.polygons: poly.use_smooth = True
cove = bpy.data.objects.new('cove', cvm); sc.collection.objects.link(cove)
cove.location.z = zb * S  # the base's underside sits on the floor
bpy.data.objects.remove(fl)
cm = bpy.data.materials.new('cove'); cm.use_nodes = True
nt = cm.node_tree; bsdf = nt.nodes['Principled BSDF']
bsdf.inputs['Roughness'].default_value = 0.9; bsdf.inputs['Specular IOR Level'].default_value = 0.2
# gradient front-to-back: warm mid grey at the lamp, darker behind
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -0.3; mr.inputs['From Max'].default_value = 0.6
mix = nt.nodes.new('ShaderNodeMixRGB')
mix.inputs['Color1'].default_value = srgb('#57524B'); mix.inputs['Color2'].default_value = srgb('#24211E')
ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.06
aom = nt.nodes.new('ShaderNodeMapRange'); aom.inputs['To Min'].default_value = 0.25
mul = nt.nodes.new('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs['Fac'].default_value = 1
nt.links.new(tc.outputs['Object'], sep.inputs[0]); nt.links.new(sep.outputs['Y'], mr.inputs['Value'])
nt.links.new(mr.outputs['Result'], mix.inputs['Fac'])
nt.links.new(mix.outputs['Color'], mul.inputs['Color1'])
nt.links.new(ao.outputs['AO'], aom.inputs['Value']); nt.links.new(aom.outputs['Result'], mul.inputs['Color2'])
nt.links.new(mul.outputs['Color'], bsdf.inputs['Base Color'])
cove.data.materials.append(cm)

prod = bpy.data.collections.new('product'); sc.collection.children.link(prod)
for o in (shade, base, gobj):
    sc.collection.objects.unlink(o); prod.objects.link(o)


def area(name, loc, rot, size, energy, col=(1, 1, 1), shape='RECTANGLE', sy=None, link_prod=False):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy; ld.color = col
    ld.shape = shape; ld.size = size; ld.size_y = sy if sy else size
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    if link_prod:
        o.light_linking.receiver_collection = prod
    return o


def aim(o, tgt):
    import mathutils
    d = mathutils.Vector(tgt) - o.location
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

key = area('key', (-0.55, -0.35, 0.42), (0, 0, 0), 0.5, 26, sy=0.7); aim(key, (0, 0, 0.09))
fill = area('fill', (0.6, -0.5, 0.2), (0, 0, 0), 0.6, 5); aim(fill, (0, 0, 0.09))
rimL = area('rim', (0.32, 0.45, 0.30), (0, 0, 0), 0.12, 16, col=(1, .92, .82), sy=0.5, link_prod=True); aim(rimL, (0, 0, 0.11))
top = area('top', (0, 0.0, 0.7), (0, 0, 0), 0.3, 6); aim(top, (0, 0, 0))
# the LED puck inside, warm 2700 K-ish, so thin valleys glow and fins stay darker
if not CLAY:
    pl = bpy.data.lights.new('puck', 'POINT'); pl.energy = 0.9; pl.color = (1.0, 0.72, 0.45); pl.shadow_soft_size = 0.02
    po = bpy.data.objects.new('puck', pl); sc.collection.objects.link(po); po.location = (0, 0, 0.035)

w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.02, 0.02, 0.022, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1

cam_d = bpy.data.cameras.new('cam'); cam_d.lens = 70
cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam)
cam.location = (0.36, -0.88, 0.26); aim(cam, (0, 0, 0.082))
cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 24
sc.camera = cam

sc.render.engine = 'CYCLES'
sc.cycles.samples = SPP
sc.cycles.use_denoising = True
try:
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception:
    pass
sc.cycles.max_bounces = 12; sc.cycles.transmission_bounces = 12
sc.render.resolution_x = W; sc.render.resolution_y = H_PX; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.view_settings.exposure = 0.0
sc.render.image_settings.file_format = 'PNG'
sc.render.filepath = OUT
sc.cycles.device = 'CPU'
bpy.ops.render.render(write_still=True)
print('WROTE', OUT)
