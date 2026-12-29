"""City Shells: one pendant lamp for the hero, with the street ribs rebuilt as swept curves.

Geometry, all from city-shells/data/<slug>.json (cm on the 10 x 10 m roof, scaled 1 : 25 to a 40 cm lamp):
  * shade   = the analysed shell surface, re-sampled on a clean 181 x 181 grid from a lightly smoothed
              thin-plate fit through the shell vertices (RMS deviation about 1 cm on the roof, 0.5 mm on the lamp), 2 mm wall (solidified upward).
  * ribs    = each street polyline in `streets`, smoothed with a centripetal Catmull-Rom spline,
              draped onto the same surface fit and swept with a rounded 4.2 x 12 mm section (12 mm = the 30 cm ribs at 1 : 25) that
              hangs under the shade; ends are cut flush with the shade edge and capped.
  * hardware= aluminium crown cap, cord and ceiling canopy.
No analysis mesh is rendered directly, so no polyline facets reach the image.

usage: python3.11 tools/cityshells_hero_lamp.py <out.png> [slug W H spp]
       CLOSE=1 (with TABLE=1) moves the camera nearer for the portrait first-screen hero (LENS, CX, CY, CZ, AZ override it)
       TABLE=1 hangs the same lamp about 60 cm over a 110 cm round table, laid for two, so its size reads (Dec 2026 hero)
"""
import sys, json, math, os
TABLE = os.environ.get('TABLE') == '1'
ENDS = os.environ.get('ENDS') == '1'   # b181/b182: ribs stop ~12 mm inside the shade edge and taper to a slim point over 25 mm; rolled 5 mm edge bead
import numpy as np
from scipy.interpolate import RBFInterpolator
import bpy
from mathutils import Vector

OUT = sys.argv[1]
SLUG = sys.argv[2] if len(sys.argv) > 2 else 'milan'
W = int(sys.argv[3]) if len(sys.argv) > 3 else 1800
H = int(sys.argv[4]) if len(sys.argv) > 4 else 1800
SPP = int(sys.argv[5]) if len(sys.argv) > 5 else 256
CLAY = '--clay' in sys.argv

S = 0.4 / 1000.0                       # roof cm -> lamp metres
RIB_W, RIB_D, RIB_R = 0.0042, 0.0120, 0.0016
SHADE_T = 0.002
EMBED = 0.0004                          # rib top sits this far inside the shade wall

d = json.load(open(f'city-shells/data/{SLUG}.json'))
sv = np.array(d['shell']['v'], float).reshape(-1, 3)
_rbf = RBFInterpolator(sv[:, :2] / 100.0, sv[:, 2], kernel='thin_plate_spline', smoothing=12.0)
fit = lambda x, y: _rbf(np.column_stack([np.ravel(x), np.ravel(y)]) / 100.0).reshape(np.shape(x))


def zf(x, y):
    x = np.clip(x, 0.0, 998.0); y = np.clip(y, 0.0, 1000.0)
    z = fit(x, y)
    return np.nan_to_num(z, nan=0.0)


def surf_normal(x, y, h=1.5):
    dzx = (zf(x + h, y) - zf(x - h, y)) / (2 * h)
    dzy = (zf(x, y + h) - zf(x, y - h)) / (2 * h)
    n = np.stack([-dzx, -dzy, np.ones_like(dzx)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def to_lamp(p):  # roof cm (N,3) -> lamp metres, centred
    q = p.copy(); q[:, 0] -= 500; q[:, 1] -= 500
    return q * S


# ---------------------------------------------------------------- shade grid
N = 181
gx = np.linspace(0, 998, N); gy = np.linspace(0, 1000, N)
X, Y = np.meshgrid(gx, gy, indexing='ij')
Z = zf(X, Y)
shade_v = to_lamp(np.stack([X.ravel(), Y.ravel(), Z.ravel()], -1))
shade_f = []
for i in range(N - 1):
    for j in range(N - 1):
        a = i * N + j
        shade_f.append((a, a + N, a + N + 1, a + 1))


def zsm(x, y):  # the same smoothed surface, sampled by bilinear lookup
    fx = np.clip(x / 998 * (N - 1), 0, N - 1.0001); fy = np.clip(y / 1000 * (N - 1), 0, N - 1.0001)
    i = fx.astype(int); j = fy.astype(int); u = fx - i; v = fy - j
    return (Z[i, j] * (1 - u) * (1 - v) + Z[i + 1, j] * u * (1 - v) + Z[i, j + 1] * (1 - u) * v + Z[i + 1, j + 1] * u * v)


# ---------------------------------------------------------------- rib sweep
def catmull(P, closed, step=2.0):
    P = np.asarray(P, float)
    if len(P) == 2:
        L = np.linalg.norm(P[1] - P[0]); n = max(2, int(L / step))
        t = np.linspace(0, 1, n)[:, None]
        return P[0] * (1 - t) + P[1] * t
    if closed:
        Q = np.vstack([P[-1], P, P[0], P[1]])
    else:
        Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for k in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[k - 1], Q[k], Q[k + 1], Q[k + 2]
        t0 = 0.0
        t1 = t0 + np.linalg.norm(p1 - p0) ** 0.5 + 1e-6
        t2 = t1 + np.linalg.norm(p2 - p1) ** 0.5 + 1e-6
        t3 = t2 + np.linalg.norm(p3 - p2) ** 0.5 + 1e-6
        n = max(2, int(np.linalg.norm(p2 - p1) / step))
        for t in np.linspace(t1, t2, n, endpoint=False):
            A1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
            A2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
            A3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
            B1 = (t2 - t) / (t2 - t0) * A1 + (t - t0) / (t2 - t0) * A2
            B2 = (t3 - t) / (t3 - t1) * A2 + (t - t1) / (t3 - t1) * A3
            out.append((t2 - t) / (t2 - t1) * B1 + (t - t1) / (t2 - t1) * B2)
    out.append(Q[-2] if not closed else Q[1])
    return np.array(out)


def profile(n_arc=5):
    """Rounded rectangle in (side, down) coordinates; top edge at down = -EMBED."""
    hw, r = RIB_W / 2, RIB_R
    top, bot = -EMBED, RIB_D - EMBED
    pts = []
    pts += [(-hw, top), (hw, top)]
    for k in range(n_arc + 1):                      # bottom-right corner
        a = -math.pi / 2 * k / n_arc
        pts.append((hw - r + r * math.cos(a), bot - r - r * math.sin(a)))
    for k in range(n_arc + 1):                      # bottom-left corner
        a = -math.pi / 2 - math.pi / 2 * k / n_arc
        pts.append((-hw + r + r * math.cos(a), bot - r - r * math.sin(a)))
    return np.array(pts)


PROF = profile()
LO, HI_X, HI_Y = 0.0, 998.0, 1000.0


HUB = 70.0   # roof cm: ribs end inside the aluminium hub collar around the LED

INSET = 30.0 if ENDS else 0.0   # roof cm (30 cm = 12 mm on the lamp): how far inside the shade edge a rib must stop


def clip_runs(P):
    inside = (P[:, 0] > LO + INSET) & (P[:, 0] < HI_X - INSET) & (P[:, 1] > LO + INSET) & (P[:, 1] < HI_Y - INSET)
    inside &= np.hypot(P[:, 0] - 500, P[:, 1] - 500) > HUB
    runs, cur = [], []
    for k, ok in enumerate(inside):
        if ok:
            cur.append(k)
        elif cur:
            runs.append(cur); cur = []
    if cur:
        runs.append(cur)
    keep = []
    for r in runs:
        q = P[r]
        if len(q) > 3 and np.linalg.norm(np.diff(q, axis=0), axis=1).sum() > 30.0:
            keep.append(q)
    return keep


rib_v, rib_f = [], []


def sweep(P2):
    """P2: (n,2) plan points in roof cm, inside the square."""
    n = len(P2)
    z = zsm(P2[:, 0], P2[:, 1])
    P = to_lamp(np.column_stack([P2, z]))
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    Nr = surf_normal(P2[:, 0], P2[:, 1])
    B = np.cross(T, Nr); B /= np.linalg.norm(B, axis=1, keepdims=True)
    U = np.cross(B, T)                              # "up", close to the surface normal
    base = len(rib_v); m = len(PROF)
    rings = []
    # ribs run out into the shade edge: depth eases from 12 mm down to 2 mm over the last 24 mm
    edge = np.minimum.reduce([P2[:, 0] - LO, HI_X - P2[:, 0], P2[:, 1] - LO, HI_Y - P2[:, 1]])
    u = np.clip(edge / 60.0, 0.0, 1.0)
    depth = 0.17 + 0.83 * (u * u * (3 - 2 * u))
    wid = np.ones(n)
    if ENDS:
        # b182: a rib that stops short of the edge tapers out over its last 25 mm (TAPER roof cm): width falls
        # linearly to 30 %, depth falls linearly to a sliver, so the nose is a slim point, not a round cap.
        TAPER = float(os.environ.get('TAPER', 62.5)); WMIN = float(os.environ.get('WMIN', 0.30))
        L = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P2, axis=0), axis=1))])
        for k_end, dist in ((0, L), (n - 1, L[-1] - L)):
            ex, ey = P2[k_end]
            e_end = min(ex - LO, HI_X - ex, ey - LO, HI_Y - ey)
            if e_end < INSET + 6.0:
                f = np.clip(dist / TAPER, 0.0, 1.0)
                depth = np.minimum(depth, 0.06 + 0.94 * f)
                wid = np.minimum(wid, WMIN + (1.0 - WMIN) * f)
                print('taper end', (round(ex), round(ey)), 'edge', round(e_end, 1))
        depth = np.maximum(depth, 0.0)
    for k in range(n):
        dn = -EMBED + (PROF[:, 1:2] + EMBED) * depth[k]
        ring = P[k] + PROF[:, 0:1] * wid[k] * B[k] - dn * U[k]
        rings.append(ring)
    # flush ends: slide the end rings along the tangent onto the shade edge plane
    for k, sgn in ((0, -1), (n - 1, 1)):
        ring = rings[k]; t = T[k] * sgn
        # nearest edge to the end point in plan
        x, y = P2[k]
        cand = [(x - LO, 0, (LO - 500) * S), (HI_X - x, 0, (HI_X - 500) * S), (y - LO, 1, (LO - 500) * S), (HI_Y - y, 1, (HI_Y - 500) * S)]
        dist, ax, val = min(cand)
        if ENDS:
            continue
        if dist < 6.0 and abs(t[ax]) > 0.15:
            s = (val - ring[:, ax]) / t[ax]
            rings[k] = ring + s[:, None] * t
        elif dist < 30:
            print('end not flush', SLUG, (round(x), round(y)), round(dist, 1), t.round(2))
    for ring in rings:
        rib_v.extend(map(tuple, ring))
    for k in range(n - 1):
        a, b = base + k * m, base + (k + 1) * m
        for j in range(m):
            j2 = (j + 1) % m
            rib_f.append((a + j, a + j2, b + j2, b + j))
    rib_f.append(tuple(base + j for j in reversed(range(m))))
    rib_f.append(tuple(base + (n - 1) * m + j for j in range(m)))


for st in d['streets']:
    p = np.array(st['p'], float).reshape(-1, 2)
    closed = len(p) > 4 and np.linalg.norm(p[0] - p[-1]) < 30
    if closed:
        p = p[:-1]   # drop the repeated closing point (a near-duplicate makes a cusp)
    if not closed:   # ends that stop just short of the edge (support links) run on to it
        def ext(a, b):
            t = (a - b) / (np.linalg.norm(a - b) + 1e-9)
            edge = min(a[0], 998 - a[0], a[1], 1000 - a[1])
            return a + t * 80.0 if edge < 60 else None
        e0, e1 = ext(p[0], p[1]), ext(p[-1], p[-2])
        if e0 is not None: p = np.vstack([e0, p])
        if e1 is not None: p = np.vstack([p, e1])
    P2 = catmull(p, closed, step=1.6)
    for run in clip_runs(P2):
        sweep(run)

print('rib verts', len(rib_v), 'faces', len(rib_f))

# hub ring: the ribs land on a short aluminium collar around the LED, its top following the shade
hub_v, hub_f = [], []
NA = 160
ro_, ri_ = HUB + 7.0, HUB - 8.0            # roof cm: the rib ends sit inside this wall
ang = np.linspace(0, 2 * np.pi, NA, endpoint=False)
tops = []
for r in (ro_, ri_):
    x = 500 + r * np.cos(ang); y = 500 + r * np.sin(ang)
    tops.append(to_lamp(np.column_stack([x, y, zsm(x, y)])))
zbot = min(t[:, 2].min() for t in tops) - RIB_D + EMBED
rings = [tops[0] + [0, 0, EMBED], tops[0].copy(), tops[1].copy(), tops[1] + [0, 0, EMBED]]
rings[0][:, 2] = tops[0][:, 2] + EMBED; rings[3][:, 2] = tops[1][:, 2] + EMBED
rings[1][:, 2] = zbot; rings[2][:, 2] = zbot
# order: outer top -> outer bottom -> inner bottom -> inner top (closed loop of 4 rings)
for rg in rings:
    hub_v.extend(map(tuple, rg))
for a in range(4):
    b = (a + 1) % 4
    for j in range(NA):
        j2 = (j + 1) % NA
        hub_f.append((a * NA + j, a * NA + j2, b * NA + j2, b * NA + j))

# ---------------------------------------------------------------- blender scene
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 10; sc.cycles.transmission_bounces = 10; sc.cycles.diffuse_bounces = 4
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.view_settings.exposure = 0.0
sc.render.film_transparent = False

world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.006, 0.006, 0.007, 1)


def new_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    return m, nt, nt.nodes.new('ShaderNodeOutputMaterial')


def principled(name, col, rough, metal=0.0, coat=0.0, sss=0.0):
    m, nt, out = new_mat(name)
    p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    p.inputs['Base Color'].default_value = (*col, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if coat:
        p.inputs['Coat Weight'].default_value = coat
    nt.links.new(p.outputs[0], out.inputs[0])
    return m


def shade_material():
    if CLAY:
        return principled('shade', (0.7, 0.7, 0.7), 0.6)
    m, nt, out = new_mat('shade')
    tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); tr.inputs[0].default_value = (1.0, 0.90, 0.78, 1)
    df = nt.nodes.new('ShaderNodeBsdfDiffuse'); df.inputs[0].default_value = (0.80, 0.77, 0.72, 1)
    gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs[0].default_value = (1, 1, 1, 1); gl.inputs[1].default_value = 0.32
    m1 = nt.nodes.new('ShaderNodeMixShader'); m1.inputs[0].default_value = 0.62
    nt.links.new(df.outputs[0], m1.inputs[1]); nt.links.new(tr.outputs[0], m1.inputs[2])
    fr = nt.nodes.new('ShaderNodeLayerWeight'); fr.inputs[0].default_value = 0.25
    m2 = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(fr.outputs['Facing'], m2.inputs[0])
    nt.links.new(m1.outputs[0], m2.inputs[1]); nt.links.new(gl.outputs[0], m2.inputs[2])
    nt.links.new(m2.outputs[0], out.inputs[0])
    return m


M_SHADE = shade_material()
M_RIB = principled('rib', (0.7, 0.7, 0.7) if CLAY else (1.0, 0.105, 0.012), 0.38, coat=0.0)
M_ALU = principled('alu', (0.80, 0.81, 0.83), 0.24, metal=1.0)
M_CORD = principled('cord', (0.02, 0.02, 0.022), 0.55)
M_ROOM = principled('room', (0.055, 0.052, 0.05), 0.92)
m, nt, out = new_mat('led')
e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (1.0, 0.80, 0.58, 1); e.inputs[1].default_value = 10
nt.links.new(e.outputs[0], out.inputs[0]); M_LED = m


def mesh(name, verts, faces, mat, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in verts], [], faces)
    me.validate(); me.update()
    if smooth:
        me.shade_smooth()
    o = bpy.data.objects.new(name, me); o.data.materials.append(mat)
    bpy.context.collection.objects.link(o)
    return o


root = bpy.data.objects.new('lamp', None); bpy.context.collection.objects.link(root)
shade = mesh('shade', shade_v, shade_f, M_SHADE)
so = shade.modifiers.new('wall', 'SOLIDIFY'); so.thickness = SHADE_T; so.offset = 1.0; so.use_even_offset = True
if ENDS:   # rolled edge: a 5 mm round bead swept round the shade outline, centred on the 2 mm wall (a rolled hem)
    BR = float(os.environ.get('BEAD_R', 0.0025)); NB = 24
    side = np.linspace(0, 1, 400, endpoint=False)
    loop = np.concatenate([np.column_stack([gx[0] + (gx[-1] - gx[0]) * side, np.full_like(side, gy[0])]),
                           np.column_stack([np.full_like(side, gx[-1]), gy[0] + (gy[-1] - gy[0]) * side]),
                           np.column_stack([gx[-1] - (gx[-1] - gx[0]) * side, np.full_like(side, gy[-1])]),
                           np.column_stack([np.full_like(side, gx[0]), gy[-1] - (gy[-1] - gy[0]) * side])])
    Pb = to_lamp(np.column_stack([loop, zsm(loop[:, 0], loop[:, 1])]))
    Nb = surf_normal(loop[:, 0], loop[:, 1])
    C = Pb + Nb * (SHADE_T * 0.5)
    n = len(C); bv, bf = [], []
    for k in range(n):
        tin = C[k] - C[k - 1]; tout = C[(k + 1) % n] - C[k]
        tin /= np.linalg.norm(tin); tout /= np.linalg.norm(tout)
        T = tin + tout; T /= np.linalg.norm(T)
        miter = 1.0 / max(0.5, float(np.dot(T, tout)))
        Bv = np.cross(T, Nb[k]); Bv /= np.linalg.norm(Bv); Uv = np.cross(Bv, T)
        for j in range(NB):
            a = 2 * math.pi * j / NB
            bv.append(tuple(C[k] + BR * (math.cos(a) * Bv * miter + math.sin(a) * Uv)))
    for k in range(n):
        for j in range(NB):
            a0, a1 = k * NB + j, k * NB + (j + 1) % NB
            b0, b1 = ((k + 1) % n) * NB + j, ((k + 1) % n) * NB + (j + 1) % NB
            bf.append((a0, a1, b1, b0))
    bead = mesh('bead', bv, bf, M_SHADE)
ribs = mesh('ribs', rib_v, rib_f, M_RIB)
ribs.data.set_sharp_from_angle(angle=math.radians(50))
hub = mesh('hub', hub_v, hub_f, M_ALU)
hub.data.set_sharp_from_angle(angle=math.radians(50))
hb = hub.modifiers.new('bv', 'BEVEL'); hb.width = 0.0006; hb.segments = 2; hb.limit_method = 'ANGLE'
crown = float(zsm(np.array([499.0]), np.array([500.0]))[0]) * S


def cyl(name, r, h, mat, loc, verts=64, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(mat)
    bpy.ops.object.transform_apply(location=False, scale=True)
    if bevel:
        bv = o.modifiers.new('bv', 'BEVEL'); bv.width = bevel; bv.segments = 3; bv.limit_method = 'ANGLE'
    bpy.ops.object.shade_smooth()
    return o


cap = cyl('cap', 0.017, 0.026, M_ALU, (0, 0, crown + SHADE_T + 0.013), bevel=0.0015)
collar = cyl('collar', 0.024, 0.004, M_ALU, (0, 0, crown + SHADE_T + 0.002), bevel=0.001)
led = cyl('led', 0.024, 0.003, M_LED, (0, 0, crown - 0.0025))
for o in (shade, ribs, hub, cap, collar, led) + ((bead,) if ENDS else ()):
    o.parent = root

LAMP_Z = 1.32 if TABLE else 1.78
root.location = (0, 0, LAMP_Z)
root.rotation_euler = (0, 0, math.radians(-28))
CEIL = 2.65
TT = .74
top = LAMP_Z + crown + SHADE_T + 0.026
cord = cyl('cord', 0.0016, CEIL - top, M_CORD, (0, 0, (CEIL + top) / 2), verts=16)
canopy = cyl('canopy', 0.05, 0.022, M_ALU, (0, 0, CEIL - 0.011), bevel=0.003)

# room: ceiling and a far back wall, both dark
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, CEIL)); bpy.context.active_object.data.materials.append(M_ROOM)
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 4.0, 0), rotation=(math.radians(90), 0, 0))
bpy.context.active_object.data.materials.append(M_ROOM)

# the LED: a warm disc light under the crown, pointing down
L = bpy.data.lights.new('led', 'AREA'); L.shape = 'DISK'; L.size = 0.05; L.energy = 4.5; L.color = (1.0, 0.76, 0.52)
lo = bpy.data.objects.new('ledL', L); bpy.context.collection.objects.link(lo)
lo.location = (0, 0, LAMP_Z + crown - 0.006)
P = bpy.data.lights.new('ledP', 'POINT'); P.energy = 1.2; P.shadow_soft_size = 0.02; P.color = (1.0, 0.76, 0.52)
po = bpy.data.objects.new('ledP', P); bpy.context.collection.objects.link(po)
po.location = (0, 0, LAMP_Z + crown - 0.03)


def aim(o, target):
    o.rotation_euler = (Vector(target) - o.location).to_track_quat('-Z', 'Y').to_euler()


tgt = (0.0, 0.0, LAMP_Z + 0.02)
# key: large soft box from camera-left, slightly above, so the shade's outside reads
K = bpy.data.lights.new('key', 'AREA'); K.shape = 'RECTANGLE'; K.size = 1.4; K.size_y = 0.9; K.energy = 60; K.color = (1.0, 0.97, 0.94)
ko = bpy.data.objects.new('key', K); bpy.context.collection.objects.link(ko)
ko.location = (-1.7, -0.9, 2.3); aim(ko, tgt)
# rim: narrow strip behind-right so the shade edge and ribs separate from the dark
R = bpy.data.lights.new('rim', 'AREA'); R.shape = 'RECTANGLE'; R.size = 0.25; R.size_y = 1.2; R.energy = 45; R.color = (0.86, 0.92, 1.0)
ro = bpy.data.objects.new('rim', R); bpy.context.collection.objects.link(ro)
ro.location = (1.1, 1.3, 1.95); aim(ro, tgt)
# weak fill from below-front
F = bpy.data.lights.new('fill', 'AREA'); F.size = 1.5; F.energy = 6; F.color = (1.0, 0.95, 0.9)
fo = bpy.data.objects.new('fill', F); bpy.context.collection.objects.link(fo)
fo.location = (0.6, -1.6, 0.9); aim(fo, tgt)
for li in (ko, ro):
    try:
        coll = bpy.data.collections.new('lamp_parts_' + li.name)
        for o in (shade, ribs, hub, cap, collar, cord, canopy) + ((bead,) if ENDS else ()):
            coll.objects.link(o)
        li.light_linking.receiver_collection = coll
    except Exception as ex:
        print('no light linking', ex)

cam = bpy.data.cameras.new('cam'); cam.lens = 56; cam.sensor_width = 36; cam.sensor_fit = 'HORIZONTAL'
co = bpy.data.objects.new('cam', cam); bpy.context.collection.objects.link(co); sc.camera = co
co.location = (0.06, -0.78, 1.12)
aim(co, (0.0, 0.0, LAMP_Z + 0.075))
cam.dof.use_dof = True; cam.dof.focus_distance = (Vector(tgt) - co.location).length; cam.dof.aperture_fstop = 8.0

if TABLE:
    from mathutils import noise as NZ
    import random; random.seed(3)
    def bumpy(name, c1, c2, rough, scale, dist, stretch=(1, 1, 1), bump=.25):
        m, nt, out = new_mat(name); p = nt.nodes.new('ShaderNodeBsdfPrincipled'); p.inputs['Roughness'].default_value = rough; nt.links.new(p.outputs[0], out.inputs[0])
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 9; n.inputs['Distortion'].default_value = dist
        r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .34; r.color_ramp.elements[1].position = .68; r.color_ramp.elements[0].color = (*c1, 1); r.color_ramp.elements[1].color = (*c2, 1)
        b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump; b.inputs['Distance'].default_value = .001
        nt.links.new(tc.outputs['Object'], mp.inputs[0]); nt.links.new(mp.outputs[0], n.inputs['Vector']); nt.links.new(n.outputs['Fac'], r.inputs[0]); nt.links.new(r.outputs[0], p.inputs['Base Color']); nt.links.new(n.outputs['Fac'], b.inputs['Height']); nt.links.new(b.outputs[0], p.inputs['Normal']); return m
    OAK = bumpy('oak', (.20, .098, .042), (.42, .235, .115), .42, 5, .6, (1.2, 16, 16)); WALL = bumpy('plaster', (.27, .225, .185), (.33, .28, .235), .9, 3, .2, bump=.12); CH = principled('china', (.78, .75, .70), .28, coat=.4); INK = principled('stoneware', (.035, .04, .05), .5)
    PEEL = bumpy('peel', (.80, .19, .012), (.92, .27, .02), .36, 220, 0, bump=.5); LEAF = principled('leaf', (.03, .09, .02), .5); COF = principled('coffee', (.03, .012, .005), .08); LINEN = bumpy('linen', (.45, .40, .33), (.60, .54, .45), .95, 500, 0, bump=.6)
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and o.data.materials and o.data.materials[0] is M_ROOM: o.data.materials.clear(); o.data.materials.append(WALL)
        if o.type == 'MESH' and o.name.startswith('Plane') and abs(o.location.y - 4) < .01: o.location.y = 1.5
    top_ = cyl('table', .55, .028, OAK, (0, 0, TT - .014), verts=192, bevel=.006); cyl('leg', .045, TT - .03, INK, (0, 0, (TT - .03) / 2)); cyl('foot', .24, .012, INK, (0, 0, .006), verts=96, bevel=.003)
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0)); bpy.context.object.data.materials.append(principled('floor', (.09, .07, .055), .6))
    def lathe(P, mat, loc, seg=96):
        V = [(r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z) for r, z in P for i in range(seg)]; F = [(j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i) for j in range(len(P) - 1) for i in range(seg)]
        F += [tuple(range(seg - 1, -1, -1)), tuple((len(P) - 1) * seg + i for i in range(seg))]; o = mesh('l', V, F, mat); o.data.set_sharp_from_angle(angle=math.radians(45)); o.location = loc; return o
    plate = [(.05, 0), (.055, .003), (.10, .008), (.128, .017), (.130, .0195), (.127, .020), (.098, .012), (.05, .007), (.004, .0065)]
    cup = [(.018, 0), (.021, .004), (.032, .024), (.036, .052), (.0365, .058), (.0345, .058), (.030, .024), (.016, .007)]
    bowl = [(.045, 0), (.048, .006), (.10, .040), (.126, .078), (.1275, .082), (.1245, .082), (.096, .044), (.03, .012)]
    for x, y in ((-.27, -.20), (.27, .22)): lathe(plate, CH, (x, y, TT))
    for x, y in ((-.07, -.34), (.09, .36)):
        lathe([(.03, 0), (.055, .004), (.068, .011), (.066, .012), (.03, .006)], CH, (x, y, TT)); lathe(cup, CH, (x, y, TT + .007)); cyl('cof', .0335, .002, COF, (x, y, TT + .052))
        bpy.ops.mesh.primitive_torus_add(major_radius=.014, minor_radius=.0035, location=(x + .046, y, TT + .038), rotation=(math.pi / 2, 0, 0)); bpy.ops.object.shade_smooth(); bpy.context.object.data.materials.append(CH)
    lathe(bowl, INK, (.17, -.10, TT))
    for x, y, z, r in ((.125, -.12, .052, .036), (.205, -.125, .054, .037), (.170, -.045, .053, .036), (.168, -.10, .104, .035)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=r, location=(x, y, TT + z), rotation=(random.random(), random.random(), 0)); o = bpy.context.object; o.scale = (1, 1, .88); bpy.ops.object.shade_smooth(); o.data.materials.append(PEEL)
    cyl('stem', .0035, .006, LEAF, (.168, -.10, TT + .136), verts=12)
    # knife on a folded napkin beside the near plate
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-.445, -.185, TT + .003)); o = bpy.context.object; o.scale = (.075, .20, .006); o.rotation_euler.z = math.radians(8); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); b = o.modifiers.new('b', 'BEVEL'); b.width = .0028; b.segments = 3; o.data.materials.append(LINEN)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-.445, -.185, TT + .0075)); o = bpy.context.object; o.scale = (.014, .19, .002); o.rotation_euler.z = math.radians(8); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); b = o.modifiers.new('b', 'BEVEL'); b.width = .0009; b.segments = 2; o.data.materials.append(M_ALU)
    L.energy = 11; P.energy = 2.2; K.energy = 26; ko.location = (-1.7, -1.1, 1.75); aim(ko, (0, 0, LAMP_Z)); R.energy = 16; ro.location = (1.1, 1.2, 1.7); aim(ro, (0, 0, LAMP_Z)); F.energy = 6; fo.location = (.8, -1.9, 1.3); aim(fo, (0, 0, TT))
    e.inputs[1].default_value = 7
    cam.lens = 50; co.location = (.10, -1.50, .925); aim(co, (.01, 0, 1.085)); cam.dof.focus_distance = 1.50; cam.dof.aperture_fstop = 8
    if os.environ.get('CLOSE') == '1':  # b150 close hero: same scene, camera nearer so the lamp leads the frame (portrait)
        cam.lens = float(os.environ.get('LENS', 50)); co.location = (float(os.environ.get('CX', .08)), float(os.environ.get('CY', -1.05)), float(os.environ.get('CZ', 1.0)))
        aim(co, (.01, 0, float(os.environ.get('AZ', 1.06)))); cam.dof.focus_distance = (Vector((0, 0, LAMP_Z)) - co.location).length; cam.dof.aperture_fstop = 8
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(os.environ.get('EXP', .6))

sc.render.filepath = OUT
sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True)
print('wrote', OUT)
