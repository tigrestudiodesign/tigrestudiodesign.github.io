"""HESTIA - soft-textile domestic humanoid (original design, Agility-class proportions). Tigre Studio 2026.
usage: python3 hestia.py <shot> <out.png> [res_x] [res_y] [spp]
shots: hero, heroH (Dec 27 2026: PNEUMA-type five-finger hands, one arm raised, bound seams), handH, back, living, knee, hand, exploded, exploded2, assembly, zones, sleeve (Dec 28 2026: one forearm sleeve taken apart on its axis)
"""
import sys, math, os
import numpy as np
import bpy
from mathutils import Vector

SHOT = sys.argv[1]; OUT = sys.argv[2]
RX = int(sys.argv[3]) if len(sys.argv) > 3 else 1200
RY = int(sys.argv[4]) if len(sys.argv) > 4 else 1500
SPP = int(sys.argv[5]) if len(sys.argv) > 5 else 48

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def hexc(h, a=1.0):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [a]

# ---------------------------------------------------------------- palette (Warm Minimalist)
PALS = {
 'warm':     dict(oat='#B9A787', oat2='#C8B898', birch='#958E82', moss='#5E6555', terra='#B65A3A', champ='#C9B48C', weave='#2A2B2B', shell='#EDEBE6', frame='#3A3B3D'),
 'graphite': dict(oat='#3B3C3E', oat2='#4A4C4E', birch='#2C2D2F', moss='#1D1E20', terra='#B65A3A', champ='#C9B48C', weave='#151617', shell='#2A2B2D', frame='#3A3B3D'),
 'sand':     dict(oat='#E4DCCB', oat2='#EEE8DC', birch='#CEC6B8', moss='#A9A194', terra='#B65A3A', champ='#C9B48C', weave='#2A2B2B', shell='#F2EFE9', frame='#3A3B3D'),
}
P = dict(PALS[os.environ.get('PAL', 'warm')])
ZONE = dict(oat='#E8DCC4', birch='#9FA3A8', moss='#4F8A5B', terra='#E2552C', champ='#D9B44A', weave='#1E2B44', shell='#FFFFFF', frame='#555555')

# ---------------------------------------------------------------- materials
def node_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    return m, nt, b

def coords(nt, scale):
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); return mp.outputs['Vector']

def knit_mat(name, col, col2=None, rough=0.9, sheen=0.45, bump=0.35, gauge=170):
    m, nt, b = node_mat(name)
    v = coords(nt, 1.0)
    noise = nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 900; noise.inputs['Detail'].default_value = 4
    nt.links.new(v, noise.inputs['Vector'])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    mix.inputs[6].default_value = hexc(col); mix.inputs[7].default_value = hexc(col2 or col)
    nt.links.new(noise.outputs['Fac'], mix.inputs['Factor'])
    hz = nt.nodes.new('ShaderNodeTexNoise'); hz.inputs['Scale'].default_value = 5200; hz.inputs['Detail'].default_value = 2; nt.links.new(v, hz.inputs['Vector'])
    hr = nt.nodes.new('ShaderNodeMapRange'); hr.inputs['From Min'].default_value = 0.6; hr.inputs['From Max'].default_value = 0.75; hr.inputs['To Max'].default_value = 0.35
    nt.links.new(hz.outputs['Fac'], hr.inputs['Value'])
    hm = nt.nodes.new('ShaderNodeMix'); hm.data_type = 'RGBA'; nt.links.new(hr.outputs[0], hm.inputs['Factor']); nt.links.new(mix.outputs[2], hm.inputs[6])
    hm.inputs[7].default_value = [min(1, x * 1.6 + 0.03) for x in hexc(col)[:3]] + [1]
    nt.links.new(hm.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Sheen Roughness'].default_value = 0.5; b.inputs['Sheen Tint'].default_value = hexc(col2 or col)
    # wales (vertical) x courses (horizontal): a fine jersey grid
    w1 = nt.nodes.new('ShaderNodeTexWave'); w1.wave_type = 'BANDS'; w1.bands_direction = 'X'; w1.inputs['Scale'].default_value = gauge
    w2 = nt.nodes.new('ShaderNodeTexWave'); w2.wave_type = 'BANDS'; w2.bands_direction = 'Z'; w2.inputs['Scale'].default_value = gauge * 1.35
    w1.inputs['Distortion'].default_value = 1.5; w2.inputs['Distortion'].default_value = 0.6
    nt.links.new(v, w1.inputs['Vector']); nt.links.new(v, w2.inputs['Vector'])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    nt.links.new(w1.outputs['Fac'], mul.inputs[0]); nt.links.new(w2.outputs['Fac'], mul.inputs[1])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.002
    nt.links.new(mul.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def dots_mat(name, col, hole, k=900, thr=0.55, rough=0.8, sheen=0.4, axes='YZ'):
    """perforated (vent) or raised-dot (grip) surfaces: a grid of dots on two object axes"""
    m, nt, b = node_mat(name)
    v = coords(nt, 1.0)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(v, sep.inputs[0])
    a1, a2 = axes[0], axes[1]
    s = []
    for ax in (a1, a2):
        mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = k
        nt.links.new(sep.outputs[ax], mm.inputs[0])
        sn = nt.nodes.new('ShaderNodeMath'); sn.operation = 'SINE'; nt.links.new(mm.outputs[0], sn.inputs[0]); s.append(sn)
    pr = nt.nodes.new('ShaderNodeMath'); pr.operation = 'MULTIPLY'
    nt.links.new(s[0].outputs[0], pr.inputs[0]); nt.links.new(s[1].outputs[0], pr.inputs[1])
    gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = thr
    nt.links.new(pr.outputs[0], gt.inputs[0])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    mix.inputs[6].default_value = hexc(col); mix.inputs[7].default_value = hexc(hole)
    nt.links.new(gt.outputs[0], mix.inputs['Factor']); nt.links.new(mix.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough; b.inputs['Sheen Weight'].default_value = sheen
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6; bp.inputs['Distance'].default_value = 0.0015
    nt.links.new(gt.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def plain(name, col, rough=0.5, metal=0.0, sheen=0.0, coat=0.0, aniso=0.0):
    m, nt, b = node_mat(name)
    b.inputs['Base Color'].default_value = hexc(col); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; b.inputs['Sheen Weight'].default_value = sheen
    b.inputs['Coat Weight'].default_value = coat
    if aniso: b.inputs['Anisotropic'].default_value = aniso
    return m

KLIB = '/home/claude/tigrestudiodesign.github.io/img/kn__lib_%s.webp'
def imgknit(name, col, stitch, tile=0.07, bump=0.7, rough=0.85, sheen=0.45):
    """knit structure from the Knit Nodes library: the rendered swatch drives tone and relief"""
    m, nt, b = node_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / tile,) * 3
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(KLIB % stitch, check_existing=True)
    t.image.colorspace_settings.name = 'Non-Color'; t.projection = 'BOX'; t.projection_blend = 0.3; t.extension = 'MIRROR'
    nt.links.new(mp.outputs['Vector'], t.inputs['Vector'])
    bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(t.outputs['Color'], bw.inputs['Color'])
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['From Min'].default_value = 0.08; rr.inputs['From Max'].default_value = 0.75
    rr.inputs['To Min'].default_value = 0.3; rr.inputs['To Max'].default_value = 1.0; nt.links.new(bw.outputs['Val'], rr.inputs['Value'])
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
    mul.inputs[6].default_value = hexc(col)
    cc = nt.nodes.new('ShaderNodeCombineColor'); [nt.links.new(rr.outputs[0], cc.inputs[i]) for i in range(3)]
    nt.links.new(cc.outputs[0], mul.inputs[7]); nt.links.new(mul.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough; b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Sheen Roughness'].default_value = 0.5
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.0025
    nt.links.new(bw.outputs['Val'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def lt(h, k=1.12):
    h = h.lstrip('#'); return '#' + ''.join('%02X' % min(255, int(int(h[i:i+2], 16) * k + 6)) for i in (0, 2, 4))

def flat(name, col):
    m, nt, b = node_mat(name)
    b.inputs['Base Color'].default_value = hexc(col); b.inputs['Roughness'].default_value = 0.9
    return m

if SHOT == 'zones':
    M = {k: flat(k, ZONE[k]) for k in ZONE}
else:
    def mkM():
        M = dict(
            oat=knit_mat('oatmeal knit', P['oat'], P['oat2']),
            birch=knit_mat('birch knit', P['birch'], lt(P['birch'])),
            moss=knit_mat('slate-moss rib', P['moss'], lt(P['moss']), bump=0.5),
            vent=dots_mat('vent spacer mesh', P['birch'], '#2E2C29', k=820, thr=0.5),
            terra=dots_mat('terracotta silicone grip', P['terra'], '#9A4A2F', k=1050, thr=0.62, rough=0.55, sheen=0.2, axes='XZ'),
            champ=plain('champagne anodised', '#B49C74', rough=0.4, metal=1.0, aniso=0.3),
            weave=knit_mat('sensor weave', P['weave'], '#353636', rough=0.45, sheen=0.9, bump=0.15, gauge=320),
            shell=plain('PC-ABS shell', P['shell'], rough=0.35, coat=0.3),
            frame=plain('frame', P['frame'], rough=0.45, metal=0.6))
        M['vent_z'] = M['vent']; M['gusset'] = M['vent']
        if os.environ.get('KNITMAP'):
            # Knit Nodes selection applied to HESTIA zones (see knit_select.py)
            M.update(oat=imgknit('stockinette jersey', P['oat2'], 'stockinette'), moss=imgknit('rib 1x1', lt(P['moss'], 1.05), 'rib1', tile=0.06, bump=0.9),
                     birch=imgknit('slip-stitch float', P['birch'], 'slip', tile=0.075), vent=imgknit('lace eyelet vent', P['birch'], 'lace', tile=0.06, bump=0.9),
                     terra=imgknit('seed grip', P['terra'], 'seed', tile=0.045, bump=1.0, rough=0.6), weave=imgknit('lace sensor weave', P['weave'], 'lace', tile=0.03, rough=0.5, sheen=0.9),
                     gusset=imgknit('lace gusset', lt(P['moss'], 1.25), 'lace', tile=0.05, bump=0.9))
            M['vent_z'] = M['vent']
        return M
    M = mkM()


def mi(key):
    k = key
    if SHOT == 'zones':
        k = {'vent': 'birch', 'vent_z': 'birch'}.get(key, key)
    return M[k]

# ---------------------------------------------------------------- geometry
def catmull(pts, n):
    pts = [np.array(p, float) for p in pts]
    P_ = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out = []
    segs = len(pts) - 1
    for i in range(segs):
        p0, p1, p2, p3 = P_[i], P_[i + 1], P_[i + 2], P_[i + 3]
        m = max(2, n // segs)
        for j in range(m):
            t = j / m
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-1])
    return np.array(out)

def build(name, verts, faces, fmat, mats):
    me = bpy.data.meshes.new(name); me.from_pydata(verts.tolist() if hasattr(verts, 'tolist') else verts, [], faces); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set('material_index', fmat)
    me.polygons.foreach_set('use_smooth', [True] * len(faces))
    return ob

def tube(name, ctrl, prof, zones, ring=40, n=160, ref=(1, 0, 0), sx=None, expo=2.0, rib=(0.012, 0.09), rule=None, ribw=None):
    """sweep a superellipse section along a smoothed path.
    prof(t)->r (or (rx,ry)); zones: list of (t0,t1,matkey,ribbed)."""
    path = catmull(ctrl, n)
    seg = np.linalg.norm(np.diff(path, axis=0), axis=1); s = np.concatenate([[0], np.cumsum(seg)]); L = s[-1]; T = s / L
    tang = np.gradient(path, axis=0); tang /= np.linalg.norm(tang, axis=1)[:, None]
    r0 = np.array(ref, float); N = []
    nn = r0 - tang[0] * np.dot(r0, tang[0]); nn /= np.linalg.norm(nn)
    for i in range(len(path)):
        nn = nn - tang[i] * np.dot(nn, tang[i]); nn /= np.linalg.norm(nn); N.append(nn.copy())
    N = np.array(N); B = np.cross(tang, N)
    keys = []
    for z in zones:
        if z[2] not in keys: keys.append(z[2])
    def zone_at(t):
        for z in zones:
            if z[0] <= t <= z[1]: return z
        return zones[-1]
    verts = []; ringz = []
    ang = np.linspace(0, 2 * np.pi, ring, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    se = lambda c: np.sign(c) * np.abs(c) ** (2.0 / expo)
    for i, p in enumerate(path):
        t = T[i]; r = prof(t)
        rx, ry = (r, r) if np.isscalar(r) else r
        z = zone_at(t)
        f = 1.0; k = 0.5
        if z[3]:
            k = abs(math.sin(math.pi * s[i] / rib[0])) ** 0.7
            f = 1 + rib[1] * (k - 0.5)
        for c0_, s0_, c_, s_ in zip(ca, sa, se(ca), se(sa)):
            ff = f if (ribw is None or not z[3]) else 1 + ribw(c0_, s0_, p + N[i] * rx * c_ + B[i] * ry * s_) * rib[1] * (k - 0.5)
            verts.append(p + N[i] * rx * ff * c_ + B[i] * ry * ff * s_)
        ringz.append(keys.index(z[2]))
    verts = np.array(verts); faces = []; fm = []
    R = len(path)
    for i in range(R - 1):
        for j in range(ring):
            a = i * ring + j; b = i * ring + (j + 1) % ring
            faces.append((a, b, b + ring, a + ring)); fm.append(ringz[i])
    # caps
    c0 = len(verts); verts = np.vstack([verts, path[0], path[-1]])
    for j in range(ring):
        faces.append((c0, (j + 1) % ring, j)); fm.append(ringz[0])
        a = (R - 1) * ring
        faces.append((c0 + 1, a + j, a + (j + 1) % ring)); fm.append(ringz[-1])
    mats = [mi(k) for k in keys]
    if rule:
        extra = []
        for fi, f in enumerate(faces):
            vs = verts[list(f)]; c = vs.mean(0)
            nrm = np.cross(vs[1] - vs[0], vs[2] - vs[0]); ln = np.linalg.norm(nrm)
            nrm = nrm / ln if ln > 1e-12 else np.array([0, 0, 1.0])
            k = rule(c, nrm)
            if k:
                if k not in keys: keys.append(k); mats.append(mi(k))
                fm[fi] = keys.index(k)
    return build(name, verts, faces, fm, mats)

def rounded(t, e=0.12, lo=0.0):
    """pill ends: 0 at t=0/1, 1 in the middle"""
    if t < e: return lo + (1 - lo) * math.sqrt(max(0, 1 - (1 - t / e) ** 2))
    if t > 1 - e: return lo + (1 - lo) * math.sqrt(max(0, 1 - (1 - (1 - t) / e) ** 2))
    return 1.0

def lerpk(t, keys):
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            u = (t - t0) / (t1 - t0); u = u * u * (3 - 2 * u); return v0 + (v1 - v0) * u
    return keys[-1][1]

def torus(name, center, axis, R, r, mat, n=64, m=16):
    verts = []; faces = []
    ax = np.array(axis, float); ax /= np.linalg.norm(ax)
    u = np.cross(ax, [0, 0, 1] if abs(ax[2]) < 0.9 else [1, 0, 0]); u /= np.linalg.norm(u); v = np.cross(ax, u)
    for i in range(n):
        a = 2 * math.pi * i / n; d = u * math.cos(a) + v * math.sin(a)
        for j in range(m):
            b = 2 * math.pi * j / m
            verts.append(np.array(center) + d * (R + r * math.cos(b)) + ax * r * math.sin(b))
    for i in range(n):
        for j in range(m):
            a = i * m + j; b_ = ((i + 1) % n) * m + j; c = ((i + 1) % n) * m + (j + 1) % m; d = i * m + (j + 1) % m
            faces.append((a, b_, c, d))
    return build(name, np.array(verts), faces, [0] * len(faces), [mi(mat)])

def _sstep(a, b, x):
    u = min(1.0, max(0.0, (x - a) / (b - a))); return u * u * (3 - 2 * u)

# Dec 29 2026 form pass: a chest yoke panel on the front of the torso (shield outline, dip at the sternum).
# Outline in (x, z) local to the robot: superellipse with a parabolic dip on the lower half.
SHAPED = os.environ.get('SHAPED', '1') == '1'
# Jan 2 2027 (b274): hero = chest panel with a 14 mm wall and 16 mm crown (defaults below), tab moved out onto it.
# The thigh pads failed three checks (b195/b216/b233); the hero ships with the chest panel only.
# THIGHPADS=1 brings the pads back for study; the smooth one-curve thigh taper stays on the shaped body either way.
THIGHPADS = SHAPED and os.environ.get('THIGHPADS', '0') == '1'
CH = dict(zc=1.318, hh=0.058, hw=0.138, dip=0.066, NE=5.0, tap=0.12)   # tap: wider at the shoulders than at the sternum
ROBOT_O = [np.zeros(3)]
def chest_norm(x, z):
    hwf = 1.0; dz = z - CH['zc']; nrm = 1.0
    for _ in range(5):
        a = x / (CH['hw'] * hwf)
        b = dz / (CH['hh'] + CH['dip'] * max(0.0, 1 - abs(a))) if dz < 0 else dz / CH['hh']
        nrm = (abs(a) ** CH['NE'] + abs(b) ** CH['NE']) ** (1.0 / CH['NE'])
        hwf = 1 + CH['tap'] * max(-1.0, min(1.0, b / max(nrm, 1e-6)))
    return nrm

def torso_ribw(ca, sa, pt=None, z=None):
    """quilting weight around the torso: full on the front, flat under the flank and back vent panels
    (and, in the shaped version, flat under the chest yoke)"""
    w = 1.0 - max(_sstep(0.55, 0.8, abs(ca)), _sstep(0.35, 0.6, sa))
    if SHAPED and sa < 0:
        if pt is not None: x, zz = pt[0] - ROBOT_O[0][0], pt[2] - ROBOT_O[0][2]
        else: x, zz = None, z
        if x is not None and zz is not None:
            w *= _sstep(1.0, 1.12, chest_norm(x, zz))
    return w

def vent_panel(o, tprof, side, z0=0.99, L=0.46, expo=2.6, rib=(0.075, 0.035), lift=0.0015):
    """a vent panel on the torso flank (x+/x-) or back (y+): rounded-rectangle outline, conforming to the
    quilted torso, plus a closed piping tube along its edge."""
    se = lambda c: np.sign(c) * np.abs(c) ** (2.0 / expo)
    if side == 'y+': zc, hh, hw = 1.18, 0.115, 0.095      # back vent: centre, half-height, half-width (m, along x)
    else:            zc, hh, hw = 1.20, 0.15, 0.075       # flank vents: half-width along y
    def surf(u, z, off):
        t = (z - z0) / L; rx, ry = tprof(t)
        if side == 'y+':
            ca = np.clip(np.sign(u) * (abs(u) / rx) ** (expo / 2.0), -1, 1); sa = math.sqrt(max(0.0, 1 - ca * ca))
        else:
            sa = np.clip(np.sign(u) * (abs(u) / ry) ** (expo / 2.0), -1, 1); ca = math.sqrt(max(0.0, 1 - sa * sa))
            if side == 'x-': ca = -ca
        f = 1 + torso_ribw(ca, sa) * rib[1] * (abs(math.sin(math.pi * (z - z0) / rib[0])) ** 0.7 - 0.5)
        rx *= f; ry *= f
        p = np.array((rx * se(ca), ry * se(sa), z))
        # outward normal of the superellipse section (gradient of |x/rx|^e + |y/ry|^e)
        nx = np.sign(p[0]) * abs(p[0] / rx) ** (expo - 1) / rx; ny = np.sign(p[1]) * abs(p[1] / ry) ** (expo - 1) / ry
        nn = np.array((nx, ny, 0.0)); nn /= max(1e-9, np.linalg.norm(nn))
        return np.array(o) + p + nn * off
    NE = 6.0; ring = 160; rr = 28
    def outline(r, th):
        c, s_ = math.cos(th), math.sin(th)
        return r * hw * np.sign(c) * abs(c) ** (2 / NE), zc + r * hh * np.sign(s_) * abs(s_) ** (2 / NE)
    verts = [surf(0.0, zc, lift)]; faces = []
    ths = np.linspace(0, 2 * math.pi, ring, endpoint=False)
    for i in range(1, rr + 1):
        r = (i / rr) ** 0.8
        for th in ths:
            u, z = outline(r, th); verts.append(surf(u, z, lift))
    for j in range(ring):
        faces.append((0, 1 + j, 1 + (j + 1) % ring))
    for i in range(rr - 1):
        a0 = 1 + i * ring; a1 = a0 + ring
        for j in range(ring):
            faces.append((a0 + j, a1 + j, a1 + (j + 1) % ring, a0 + (j + 1) % ring))
    vm = mi('vent' if side != 'y+' else 'vent_z')
    if side == 'y+' and SHOT != 'zones' and not os.environ.get('KNITMAP'):
        vm = bpy.data.materials.get('vent spacer mesh XZ') or dots_mat('vent spacer mesh XZ', P['birch'], '#2E2C29', k=820, thr=0.5, axes='XZ')
    pan = build('vent_' + side, np.array(verts), faces, [0] * len(faces), [vm])
    sol = pan.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.0015; sol.offset = -1
    # piping: a 3.5 mm round cord along the outline, bound in the slate-moss rib
    pr = 0.0035; m = 14; pv = []; pf = []
    pts = []
    for th in ths:
        u, z = outline(1.0, th); pts.append(surf(u, z, lift + pr * 0.55))
    pts = np.array(pts); n = len(pts)
    for i in range(n):
        tg = pts[(i + 1) % n] - pts[i - 1]; tg /= np.linalg.norm(tg)
        u, z = outline(1.0, ths[i]); base = surf(u, z, 0.0); nrm = pts[i] - base; nrm -= tg * np.dot(nrm, tg); nrm /= np.linalg.norm(nrm)
        bn = np.cross(tg, nrm)
        for k in range(m):
            b_ = 2 * math.pi * k / m; pv.append(pts[i] + (nrm * math.cos(b_) + bn * math.sin(b_)) * pr)
    for i in range(n):
        for k in range(m):
            a = i * m + k; b_ = ((i + 1) % n) * m + k; c = ((i + 1) % n) * m + (k + 1) % m; d = i * m + (k + 1) % m
            pf.append((a, b_, c, d))
    pip = build('vent_edge_' + side, np.array(pv), pf, [0] * len(pf), [mi('moss')])
    return [pan, pip]

def piping(name, pts, bases, pr=0.0035, m=14, mat='moss'):
    """a closed round cord through pts; bases are the matching points on the surface under it"""
    pts = np.array(pts); n = len(pts); pv = []; pf = []
    for i in range(n):
        tg = pts[(i + 1) % n] - pts[i - 1]; tg /= np.linalg.norm(tg)
        nrm = pts[i] - bases[i]; nrm -= tg * np.dot(nrm, tg); nrm /= np.linalg.norm(nrm); bn = np.cross(tg, nrm)
        for k in range(m):
            b_ = 2 * math.pi * k / m; pv.append(pts[i] + (nrm * math.cos(b_) + bn * math.sin(b_)) * pr)
    for i in range(n):
        for k in range(m):
            a = i * m + k; b_ = ((i + 1) % n) * m + k; c = ((i + 1) % n) * m + (k + 1) % m; d = i * m + (k + 1) % m
            pf.append((a, b_, c, d))
    return build(name, np.array(pv), pf, [0] * len(pf), [mi(mat)])

def radial_panel(name, surf, outline, mat, lift, thick=0.002, ring=200, rr=30, pr=0.0035, pmat='moss', crown=0.0, wall=None, roll0=0.86):
    """fill a closed outline(r, th) -> (u, v) with rings, map through surf(u, v, off), solidify, add piping.
    wall=None: the Dec 29 profile (lift + a crown that stops at r=0.75).
    wall=h (Dec 30 retry): a pillow: the edge rolls up from the body (piping sits at its foot) to a side wall
    h high by r~0.88, then crowns smoothly to h + crown in the middle; C1-smooth everywhere, so no dent rings."""
    ths = np.linspace(0, 2 * math.pi, ring, endpoint=False)
    def h(r):
        if wall is None: return lift + crown * (1 - min(1.0, r / 0.75) ** 2)
        roll = _sstep(1.0, roll0, r)                      # 0 at the edge, 1 inside r=roll0
        # Dec 31 (third try): the edge ends INSIDE the body (EDGE0 below the surface), so the rolled foot dives into the
        # sleeve and meets it on a clean intersection line: no sliver or crescent where a lifted edge sat on a faceted leg
        e0 = float(os.environ.get('EDGE0', '-0.0025'))
        return e0 + (wall + 0.0009 - e0) * roll + crown * (1 - r * r) ** 2
    u0, v0 = outline(0.0, 0.0)
    verts = [surf(u0, v0, h(0.0))]; faces = []
    for i in range(1, rr + 1):
        r = (i / rr) ** (0.8 if wall is None else 0.6)
        for th in ths:
            u, v = outline(r, th); verts.append(surf(u, v, h(r)))
    for j in range(ring): faces.append((0, 1 + j, 1 + (j + 1) % ring))
    for i in range(rr - 1):
        a0 = 1 + i * ring; a1 = a0 + ring
        for j in range(ring): faces.append((a0 + j, a1 + j, a1 + (j + 1) % ring, a0 + (j + 1) % ring))
    if wall is not None:
        # make the faces wind outward, so SOLIDIFY (offset -1) grows into the body, not out of it (the thigh outline
        # runs the other way round from the chest one, which buried the thigh piping under a 5 mm thicker pad)
        V = np.array(verts); f = faces[ring * (rr // 2)]
        fn = np.cross(V[f[1]] - V[f[0]], V[f[3]] - V[f[0]]); uu, vv = outline(0.5, 0.0)
        if np.dot(fn, surf(uu, vv, 0.01) - surf(uu, vv, 0.0)) < 0: faces = [tuple(reversed(q)) for q in faces]
    pan = build(name, np.array(verts), faces, [0] * len(faces), [mi(mat)])
    if wall is not None and pmat == 'moss':
        # the rib-knit moss material is mapped for the sleeves; on a thin cord with no UVs it samples pale, so the
        # piping gets its own plain slate-moss cord material (same colour, matte, a little sheen)
        if 'pipe' not in M: M['pipe'] = plain('piping cord moss', P['moss'], 0.6, sheen=0.3)
        pmat = 'pipe'
    if wall is not None: pan.modifiers.new('ss', 'SUBSURF').levels = 1; pan.modifiers['ss'].render_levels = 1
    sol = pan.modifiers.new('s', 'SOLIDIFY'); sol.thickness = thick; sol.offset = -1
    pts = []; bases = []
    # retry 2 (Dec 30): the piping sits on the top edge of the wall (the seam between the panel face and its
    # rolled side), so it shows on every side of the panel, also the side that faces away from the camera
    rp = 1.0 if wall is None else min(1.0, roll0 + 0.025)
    for th in ths:
        u, v = outline(rp, th)
        pts.append(surf(u, v, (lift + pr * 0.2) if wall is None else h(rp) + pr * 0.35)); bases.append(surf(u, v, 0.0))
    return [pan, piping(name + '_edge', pts, bases, pr=pr, mat=pmat)]

def chest_yoke(o, tprof, z0=0.99, L=0.46, expo=2.6):
    """front chest yoke: smooth knit panel 2 mm proud on the flattened front of the torso, bound edge"""
    se = lambda c: np.sign(c) * np.abs(c) ** (2.0 / expo)
    def surf(u, z, off):
        t = (z - z0) / L; rx, ry = tprof(t)
        ca = np.clip(np.sign(u) * (abs(u) / rx) ** (expo / 2.0), -1, 1); sa = -math.sqrt(max(0.0, 1 - ca * ca))
        p = np.array((rx * se(ca), ry * se(sa), z))
        nx = np.sign(p[0]) * abs(p[0] / rx) ** (expo - 1) / rx; ny = np.sign(p[1]) * abs(p[1] / ry) ** (expo - 1) / ry
        nn = np.array((nx, ny, 0.0)); nn /= max(1e-9, np.linalg.norm(nn))
        return np.array(o) + p + nn * off
    NE = CH['NE']
    def outline(r, th):
        c, s_ = math.cos(th), math.sin(th)
        C = np.sign(c) * abs(c) ** (2 / NE); S = np.sign(s_) * abs(s_) ** (2 / NE)
        u = r * CH['hw'] * (1 + CH['tap'] * S) * C; a = C
        hz = CH['hh'] + (CH['dip'] * max(0.0, 1 - abs(a)) if S < 0 else 0.0)   # V: a point under the sternum tab
        return u, CH['zc'] + r * S * hz
    return radial_panel('chest_yoke', surf, outline, os.environ.get('CH_MAT', 'oat'), 0.0028, thick=0.006, rr=44, pr=0.0026, crown=float(os.environ.get('CH_CROWN', '0.016')), wall=float(os.environ.get('CH_WALL', '0.014')), roll0=float(os.environ.get('CH_ROLL', '0.9')))

PADW = (float(os.environ.get('PADW0', '0.50')), 0.18)   # Dec 30: half-width in radians at the hip / taper to the knee (was 0.64 / 0.24): outline ~1 cm inside the thigh silhouette
def thigh_pad(tag, ctrl, prof, n=200, t0=0.155, t1=0.395, phi0=None, ref=(1, 0, 0)):
    """front thigh pad on the leg sleeve: tapered outline (wide at the hip, narrow above the knee), 2.5 mm proud, bound edge"""
    if phi0 is None: phi0 = math.radians(float(os.environ.get('PADPHI', '90')))
    path = catmull(ctrl, n)
    seg = np.linalg.norm(np.diff(path, axis=0), axis=1); sl = np.concatenate([[0], np.cumsum(seg)]); T = sl / sl[-1]
    tang = np.gradient(path, axis=0); tang /= np.linalg.norm(tang, axis=1)[:, None]
    r0 = np.array(ref, float); N = []; nn = r0 - tang[0] * np.dot(r0, tang[0]); nn /= np.linalg.norm(nn)
    for i in range(len(path)):
        nn = nn - tang[i] * np.dot(nn, tang[i]); nn /= np.linalg.norm(nn); N.append(nn.copy())
    N = np.array(N); B = np.cross(tang, N)
    def at(t):
        i = np.clip(np.searchsorted(T, t) - 1, 0, len(T) - 2); f = (t - T[i]) / max(1e-9, T[i + 1] - T[i])
        P_ = path[i] * (1 - f) + path[i + 1] * f; n_ = N[i] * (1 - f) + N[i + 1] * f; b_ = B[i] * (1 - f) + B[i + 1] * f
        return P_, n_ / np.linalg.norm(n_), b_ / np.linalg.norm(b_)
    def surf(phi, t, off):
        P_, n_, b_ = at(t); d = n_ * math.cos(phi) + b_ * math.sin(phi); return P_ + d * (prof(t) + off)
    tc = (t0 + t1) / 2; ht = (t1 - t0) / 2; NE = 4.0
    def outline(r, th):
        c, s_ = math.cos(th), math.sin(th)
        C = np.sign(c) * abs(c) ** (2 / NE); S = np.sign(s_) * abs(s_) ** (2 / NE)
        t = tc - r * ht * S                                   # S>0 = top (smaller t is higher up the leg)
        w = PADW[0] - PADW[1] * (t - t0) / (t1 - t0)                # half-width in radians: wide at the hip, narrow at the knee
        return phi0 + r * w * C, t
    return radial_panel('thigh_pad' + tag, surf, outline, 'oat', 0.0026, thick=0.005, rr=44, pr=0.0026, crown=float(os.environ.get('TP_CROWN', '0.003')), wall=float(os.environ.get('TP_WALL', '0.004')))

# ---------------------------------------------------------------- the robot
POSE = 'carry' if SHOT == 'living' else 'stand'
HANDS = SHOT in ('heroH', 'handH') or os.environ.get('HANDS') == 'knit'

if HANDS:
    M['oat2q'] = knit_mat('finger knit', P['oat2'], P['oat'], bump=0.12); M['sole'] = plain('sole rubber', '#2B2C2A', 0.7)

def rot(v, ax, a):
    v = np.array(v, float); ax = np.array(ax, float); ax /= np.linalg.norm(ax)
    return v * math.cos(a) + np.cross(ax, v) * math.sin(a) + ax * np.dot(ax, v) * (1 - math.cos(a))

def knit_hand(tag, w, d, pn, side, curl=0.9, spread=0.05):
    """five-finger soft hand after PNEUMA (tools/pneuma_model.py): quilted knit fingers that bend along their
    whole length, a rib band at each knuckle, terracotta grip print on the palm side.
    w wrist, d finger direction, pn palm normal (points out of the palm), side: unit vector to the thumb side."""
    w, d, pn, side = [np.array(v, float) for v in (w, d, pn, side)]
    pn = pn - d * np.dot(pn, d); pn /= np.linalg.norm(pn); side = side - d * np.dot(side, d) - pn * np.dot(side, pn); side /= np.linalg.norm(side)
    out = []; W0 = .043; Lp = .092
    pal = lambda c, n: 'terra' if (np.dot(n, pn) > .72 and .012 < np.dot(c - w, d) < Lp - .010 and abs(np.dot(c - w, side)) < W0 * .74) else None
    out.append(tube('palm' + tag, [w - d * .006, w + d * Lp * .5, w + d * Lp], lambda t: ((.034 + .009 * min(1, t / .55)) * rounded(t, .16, .62), .0175 * rounded(t, .16, .7)),
                    [(0, 1, 'oat', False)], ring=72, n=90, ref=tuple(side), expo=2.9, rule=pal))
    ax = np.cross(d, pn)                                   # turning about ax takes d towards the palm
    F = [(.030, .078, .0098, .85), (.0103, .088, .0102, .95), (-.0098, .083, .0100, 1.05), (-.0292, .067, .0090, 1.2)]
    for i, (u, L, rad, k) in enumerate(F):
        d0 = rot(d, pn, -spread * (1.5 - i) * np.sign(np.dot(np.cross(pn, d), side)) * -1)
        base = w + d * (Lp - .010 - .004 * abs(i - 1.3)) + side * u + pn * .001
        pts = [base]; m = 8
        for j in range(m):
            a = curl * k * ((j + .5) / m) ** .85
            pts.append(pts[-1] + rot(d0, ax, a) * (L + .010) / m)
        q = lambda t, rad=rad: (rad * (1 - .10 * t) * rounded(t, .10, .55), rad * .94 * (1 - .10 * t) * rounded(t, .10, .55))
        pts_ = np.array(pts)
        def grip(c, n, pts_=pts_, d0=d0, k=k):
            j = int(np.argmin(np.linalg.norm(pts_ - c, axis=1)))
            if j < 3: return None
            a = curl * k * (min(j, m - 1) / m) ** .85
            return 'terra' if np.dot(n, rot(pn, ax, a)) > .5 else None
        out.append(tube('fin%s%d' % (tag, i), pts, q, [(0, .20, 'moss', True), (.20, 1, 'oat2q', True)], ring=40, n=200, ref=tuple(side), rib=(.0098, .13), expo=2.2, rule=grip))
    # thumb: leaves the side of the palm near the wrist and leans over it
    t0 = w + d * .026 + side * .028 + pn * .004; td = d * .62 + side * .62 + pn * .30; td /= np.linalg.norm(td); tax = np.cross(td, d * .8 + pn * .5)
    pts = [t0]
    for j in range(7): pts.append(pts[-1] + rot(td, tax, .75 * (j / 7)) * .0098)
    out.append(tube('thumb' + tag, pts, lambda t: .0118 * (1 - .08 * t) * rounded(t, .13, .6), [(0, .24, 'moss', True), (.24, 1, 'oat2q', True)], ring=40, n=120, ref=tuple(pn), rib=(.0098, .12),
                    rule=lambda c, n: 'terra' if (np.dot(n, pn) > .55 and np.dot(c - t0, td) > .03) else None))
    return out

def bind(tag, ctrl, prof, t, mat='champ', r=.0030, n=200, grow=.002, up=(1, 0, 0)):
    """a bound seam: a thin ring that follows the sleeve at path position t"""
    path = catmull(ctrl, n); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]); i = int(np.argmin(abs(L / L[-1] - t)))
    tg = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]
    return torus('bind' + tag, path[i], tg, prof(t) + grow, r, mat, n=96, m=14)
def robot(off=(0, 0, 0), explode=0.0):
    o = np.array(off, float); parts = []
    ROBOT_O[0] = o
    # torso: wide soft superellipse, vents on the flanks, terracotta sternum tab
    def tprof(t):
        w = lerpk(t, [(0, 0.15), (0.25, 0.165), (0.62, 0.205), (0.86, 0.2), (1, 0.16)])
        d = lerpk(t, [(0, 0.115), (0.4, 0.13), (0.75, 0.14), (1, 0.12)])
        k = rounded(t, 0.14, 0.35); return (w * (0.6 + 0.4 * k) if t > 0.8 or t < 0.2 else w, d * k)
    # Dec 2026 clean-up: the vents were painted face by face (normal threshold), which left a stair-stepped
    # edge on the quilted torso. They are now separate panels with an exact rounded-rectangle outline that
    # follow the torso surface, sit 1.5 mm proud and are closed by a bound rib edge (piping).
    parts.append(tube('torso', [o + (0, 0, 0.99), o + (0, 0, 1.2), o + (0, 0, 1.45)], tprof, [(0, 1, 'oat', True)],
                      ring=64, n=140, ref=(1, 0, 0), expo=2.6, rib=(0.075, 0.035), ribw=torso_ribw))
    for side in ('x+', 'x-', 'y+'):
        parts += vent_panel(o, tprof, side)
    if SHAPED and SHOT != 'zones': parts += chest_yoke(o, tprof)
    # sternum touch tab: a soft terracotta pill, the one place to tap or guide
    _ty = float(os.environ.get('TABY', '-0.173' if (SHAPED and SHOT != 'zones') else '-0.143'))   # Dec 31: on the shaped body the tab sits on the crowned chest panel, not under it
    parts.append(tube('tab', [o + (-0.06, _ty, 1.29), o + (0.06, _ty, 1.29)], lambda t: (0.02 * rounded(t, 0.35, 0.3), 0.008 * rounded(t, 0.35, 0.3)),
                      [(0, 1, 'terra', False)], ring=32, n=40, ref=(0, 0, 1), expo=2.2))
    # waist flex: rib band between torso and pelvis
    parts.append(tube('waist', [o + (0, 0, 0.93), o + (0, 0, 1.02)], lambda t: (0.148, 0.105), [(0, 1, 'moss', True)], ring=64, n=40, expo=2.6, rib=(0.011, 0.12)))
    # pelvis
    parts.append(tube('pelvis', [o + (0, 0, 0.83), o + (0, 0, 0.96)], lambda t: (0.165 * (0.75 + 0.25 * rounded(t, 0.3)), 0.115 * rounded(t, 0.28, 0.4)),
                      [(0, 1, 'birch', False)], ring=64, n=40, expo=2.6))
    # neck + head
    parts.append(tube('neck', [o + (0, 0.0, 1.43), o + (0, 0.0, 1.54)], lambda t: 0.052, [(0, 1, 'moss', True)], ring=40, n=30, rib=(0.01, 0.14)))
    parts.append(torus('collar', o + (0, 0, 1.455), (0, 0, 1), 0.058, 0.009, 'champ'))
    def hrule(c, n):
        z = c[2] - o[2]
        if n[2] > 0.82: return 'weave'                       # LiDAR crown under a transparent weave
        if n[1] < -0.35 and 1.615 < z < 1.675: return 'weave'  # depth-camera band
        return None
    parts.append(tube('head', [o + (0, 0.005, 1.52), o + (0, 0, 1.63), o + (0, 0.005, 1.74)],
                      lambda t: (0.108 * rounded(t, 0.32, 0.35), 0.098 * rounded(t, 0.36, 0.3)), [(0, 1, 'oat', False)],
                      ring=64, n=80, expo=2.3, rule=hrule))
    # two warm 'eyes' glowing through the sensor weave: the face you talk to
    if SHOT != 'zones':
        em = bpy.data.materials.get('eye') or bpy.data.materials.new('eye')
        em.use_nodes = True; bb = em.node_tree.nodes['Principled BSDF']
        bb.inputs['Base Color'].default_value = hexc('#FFC48A'); bb.inputs['Emission Color'].default_value = hexc('#FFB070'); bb.inputs['Emission Strength'].default_value = 6
        import bmesh
        vm = bpy.data.materials.get('visor')
        if not vm:
            vm, vnt, vb = node_mat('visor'); vb.inputs['Base Color'].default_value = hexc('#07080A'); vb.inputs['Roughness'].default_value = 0.05
            vb.inputs['Coat Weight'].default_value = 1.0; vb.inputs['Coat Roughness'].default_value = 0.01; vb.inputs['Specular IOR Level'].default_value = 0.7
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=256, ring_count=128, location=tuple(o + (0, 0.004, 1.632)))
        vz = bpy.context.object; vz.scale = (0.1125, 0.1035, 0.112); bpy.ops.object.transform_apply(scale=True)
        bm = bmesh.new(); bm.from_mesh(vz.data)
        cz = o[2] + 1.632
        dels = [f for f in bm.faces if not (f.calc_center_median().y + vz.location.y < o[1] - 0.03 and (abs(f.calc_center_median().x) / 0.094) ** 4 + (abs(f.calc_center_median().z - 0.008) / 0.04) ** 4 < 1)]
        bmesh.ops.delete(bm, geom=dels, context='FACES'); bm.to_mesh(vz.data); bm.free()
        sol = vz.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.003; sol.offset = 1
        vz.data.materials.append(vm); bpy.ops.object.shade_smooth(); parts.append(vz)
        for ex in (-0.036, 0.036):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=tuple(o + (ex, -0.1075, 1.642)))
            ey = bpy.context.object; ey.scale = (0.017, 0.002, 0.0032); ey.data.materials.append(em); bpy.ops.object.shade_smooth(); parts.append(ey)
    # legs: reverse-knee (Agility-class) with ribbed hip, knee and ankle sleeves
    for sgn in (-1, 1):
        x = 0.105 * sgn; e = np.array((sgn * explode, 0, 0))
        # humanoid leg: hip, full thigh, defined knee slightly forward, calf, slim ankle
        ctrl = [o + e + (x * 0.8, 0.0, 0.9), o + e + (x * 0.98, 0.0, 0.82), o + e + (x * 1.02, -0.012, 0.66), o + e + (x * 1.03, -0.02, 0.49),
                o + e + (x * 1.03, -0.005, 0.32), o + e + (x * 1.03, 0.005, 0.15), o + e + (x * 1.03, 0.0, 0.045)]   # ends inside the foot: no gap at the ankle
        # Dec 2026 clean-up: the top of the leg used to be ribbed and as wide as the thigh inside the pelvis, so rib
        # rings poked out through the pelvis sides. Inside the pelvis the leg is now a slim smooth stub; the ribbed
        # hip sleeve starts at the pelvis hem and swells to the thigh below it.
        # Dec 31: on the shaped body the thigh tapers in one smooth curve from hip to knee; the flat key at t=0.3 made
        # a shoulder-and-dent in the outline right beside the thigh pad
        _tk = [(0.11, 0.08), (0.44, 0.06)] if (SHAPED and SHOT != 'zones') else [(0.11, 0.08), (0.3, 0.074), (0.44, 0.06)]
        prof = lambda t, _tk=_tk: lerpk(t, [(0, 0.05), (0.06, 0.054)] + _tk + [ (0.5, 0.058), (0.56, 0.06), (0.66, 0.063), (0.8, 0.05), (0.92, 0.038), (1, 0.034)]) * rounded(t, 0.03, 0.6)
        if SHAPED and SHOT != 'zones' and os.environ.get('LEGV', '2') == '2':
            # the mid-thigh key sat off the hip-knee line (5 mm forward of it), so the thigh bowed and its shading dipped
            # at mid-height: put it on the straight line from the hip key to the knee key
            # and a second key on that line at 0.56 m, so the path only starts to bend inside the knee rib; the knee
            # sits 12 mm forward (was 20 mm) so the knee binding stays square to the thigh (a key any closer to the
            # knee folds the sweep: minimum bend radius under the 61 mm tube radius)
            ctrl[3] = ctrl[3] + np.array((0, 0.008, 0))
            ctrl[2] = ctrl[1] + (ctrl[3] - ctrl[1]) * ((0.82 - 0.66) / (0.82 - 0.49))
            ctrl.insert(3, ctrl[1] + (ctrl[3] - ctrl[1]) * ((0.82 - 0.56) / (0.82 - 0.49)))
            # Jan 2 2027 (b283): the eased hip-to-knee key made an S in the outline (flat, steep, flat), which read as a
            # dent at mid-thigh, and the thigh turned down into a 58 mm waist at the knee, which shaded as a crescent
            # above the knee rib. Now: one straight taper from 80 mm to 61 mm radius (160 to 122 mm across), ending under the knee binding,
            # and a knee rib of constant 61 mm radius with no waist.
            def prof(t):
                if t <= 0.11: r = lerpk(t, [(0, 0.05), (0.06, 0.054), (0.11, 0.08)])
                elif t <= 0.42: r = 0.08 + (0.061 - 0.08) * (t - 0.11) / 0.31
                elif t <= 0.58: r = 0.061
                else: r = lerpk(t, [(0.58, 0.061), (0.66, 0.063), (0.8, 0.05), (0.92, 0.038), (1, 0.034)])
                return r * rounded(t, 0.03, 0.6)
        zones = [(0, 0.06, 'moss', False), (0.06, 0.13, 'moss', True), (0.13, 0.42, 'oat', False), (0.42, 0.56, 'moss', True), (0.56, 0.9, 'birch', False), (0.9, 1, 'moss', True)]
        parts.append(tube('leg%d' % sgn, ctrl, prof, zones, ring=int(os.environ.get('LEGRING', '72')), n=200, rib=(0.0115, 0.13)))
        if THIGHPADS and SHOT != 'zones': parts += thigh_pad('%d' % sgn, ctrl, prof)
        if HANDS:
            for tb in (.42, .56, .9): parts.append(bind('l%d%s' % (sgn, tb), ctrl, prof, tb))
        # foot: soft rounded pad, champagne heel tab
        f0 = o + e + (x * 1.03, 0.06, 0.04); f1 = o + e + (x * 1.03, -0.17, 0.04)
        parts.append(tube('foot%d' % sgn, [f0, (f0 + f1) / 2, f1], lambda t: (0.052 * rounded(t, 0.25, 0.4), 0.04 * rounded(t, 0.2, 0.5)),
                          [(0, 1, 'moss', False)], ring=40, n=40, ref=(1, 0, 0), expo=2.4,
                          rule=lambda c, n: 'champ' if (n[1] > 0.7 and c[2] > 0.03) else None))
        if HANDS:   # a dark grip sole with a visible parting line
            parts.append(tube('sole%d' % sgn, [f0 + (0, .004, -.028), (f0 + f1) / 2 + (0, 0, -.028), f1 + (0, -.004, -.028)], lambda t: (0.0545 * rounded(t, 0.25, 0.4), 0.0115 * rounded(t, 0.06, 0.6)),
                              [(0, 1, 'sole', False)], ring=64, n=60, ref=(1, 0, 0), expo=3.4))
    # arms
    for sgn in (-1, 1):
        x = 0.235 * sgn; e = np.array((sgn * explode * 1.6, 0, 0)); PZ = POSE
        if SHOT in ('heroH', 'handH') and sgn == 1:      # near arm raised, palm up: an offer of help
            PZ = 'offer'
            ctrl = [o + e + (x * 0.8, 0.0, 1.38), o + e + (x, 0.0, 1.33), o + e + (x * 1.12, 0.03, 1.13), o + e + (x * 1.10, -0.115, 1.055), o + e + (x * 1.04, -0.245, 1.085)]
        elif POSE == 'carry':
            ctrl = [o + e + (x * 0.8, 0.0, 1.38), o + e + (x, 0.0, 1.33), o + e + (x * 1.08, 0.02, 1.12), o + e + (x * 0.82, -0.2, 1.08), o + e + (x * 0.7, -0.32, 1.075)]
        else:
            ctrl = [o + e + (x * 0.8, 0.0, 1.38), o + e + (x, 0.0, 1.33), o + e + (x * 1.1, 0.025, 1.08), o + e + (x * 1.08, -0.06, 0.88), o + e + (x * 1.06, -0.08, 0.83)]
        prof = lambda t: lerpk(t, [(0, 0.062), (0.15, 0.06), (0.4, 0.05), (0.5, 0.048), (0.75, 0.044), (1, 0.038)]) * rounded(t, 0.03, 0.6)
        zones = [(0, 0.2, 'moss', True), (0.2, 0.43, 'oat', False), (0.43, 0.58, 'moss', True), (0.58, 0.64, 'oat', False), (0.64, 0.92, 'terra', False), (0.92, 0.96, 'oat', False), (0.96, 1, 'champ', False)]
        def arule(c, n, sgn=sgn, o=o, PZ=PZ):
            # forearm grip zone: the inner and under side of the forearm is terracotta silicone knit
            z = c[2] - o[2]
            if PZ == 'offer': return 'terra' if (c[1] - o[1] < -0.075 and c[1] - o[1] > -0.225 and n[2] < 0.35) else None
            if POSE == 'carry':
                if z < 1.11 and c[1] - o[1] < -0.06 and n[2] < 0.3: return 'terra'
            elif 0.86 < z < 1.02 and (n[0] * -sgn > 0.2 or n[1] < -0.5): return 'terra'
            if os.environ.get('KNITMAP') and POSE == 'stand':
                if z > 1.24 and n[0] * -sgn > 0.3: return 'gusset'          # shoulder: pleat stack has no room inside, open lace gusset
                if 1.02 < z < 1.15 and n[1] < -0.45: return 'gusset'      # inner elbow: same rule, smaller
            return None
        parts.append(tube('arm%d' % sgn, ctrl, prof, zones, ring=40, n=200, rib=(0.0105, 0.13)))
        # hand: soft mitten paddle, champagne back, terracotta palm, separate thumb
        w = np.array(ctrl[-1], float); d = np.array(ctrl[-1], float) - np.array(ctrl[-2], float); d /= np.linalg.norm(d)
        h1 = w + d * 0.15
        side = np.array((1, 0, 0)) if POSE == 'stand' else np.array((0, 0, 1))
        if HANDS:
            for tb, mk in ((.2, 'champ'), (.43, 'champ'), (.58, 'champ')): parts.append(bind('a%d%s' % (sgn, tb), ctrl, prof, tb, mk))
            parts.append(torus('cuff%d' % sgn, w - d * .010, d, .0345, .0036, 'champ', n=96))
            if PZ == 'offer': parts += knit_hand('%d' % sgn, w - d * .004, d + np.array((-.18, 0, -.02)), (.62, -.1, .78), (sgn, 0, -.3), curl=.55, spread=.13)
            elif PZ == 'carry': parts += knit_hand('%d' % sgn, w + d * .004, d, (0, 0, 1), (sgn, 0, 0), curl=.35, spread=.06)
            else: parts += knit_hand('%d' % sgn, w + d * .004, d, (-sgn, .12, 0), (0, -1, 0), curl=1.0, spread=.03)
            continue
        parts.append(tube('hand%d' % sgn, [w - d * 0.01, w + d * 0.07, h1], lambda t: (0.047 * rounded(t, 0.25, 0.5), 0.022 * rounded(t, 0.2, 0.5)),
                          [(0, 1, 'champ', False)], ring=40, n=40, ref=tuple(side if POSE == 'stand' else (1, 0, 0)), expo=2.4,
                          rule=lambda c, n, sgn=sgn: 'terra' if ((POSE == 'stand' and n[0] * -sgn > 0.45) or (POSE == 'carry' and n[2] > 0.5)) else None))
        th0 = w + d * 0.035 + (np.array((-sgn * 0.035, -0.02, 0)) if POSE == 'stand' else np.array((-sgn * 0.04, 0, 0.0)))
        parts.append(tube('thumb%d' % sgn, [th0, th0 + d * 0.05 + np.array((-sgn * 0.01, -0.01, 0))], lambda t: 0.014 * rounded(t, 0.3, 0.5),
                          [(0, 1, 'terra', False)], ring=24, n=20))
    # back carry handle: champagne loop (a grip zone that tells people where to hold)
    hb = [o + (-0.07, 0.125, 1.31), o + (-0.06, 0.165, 1.37), o + (0.06, 0.165, 1.37), o + (0.07, 0.125, 1.31)]
    parts.append(tube('handle', hb, lambda t: 0.011, [(0, 1, 'champ', False)], ring=20, n=60))
    return parts

# ---------------------------------------------------------------- scenes
def cam(loc, look, lens=60, shift=(0, 0)):
    c = bpy.data.cameras.new('cam'); c.lens = lens; c.shift_x, c.shift_y = shift
    ob = bpy.data.objects.new('cam', c); bpy.context.collection.objects.link(ob)
    ob.location = loc; d = Vector(look) - Vector(loc); ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); sc.camera = ob
    return ob

def area(name, loc, look, size, power, col='#FFFFFF', shape='RECTANGLE', sy=None):
    l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.energy = power; l.color = hexc(col)[:3]
    if sy: l.shape = 'RECTANGLE'; l.size_y = sy
    ob = bpy.data.objects.new(name, l); bpy.context.collection.objects.link(ob); ob.location = loc
    ob.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return ob

def world(col, strength=1.0):
    w = bpy.data.worlds.new('w'); w.use_nodes = True; bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = hexc(col); bg.inputs['Strength'].default_value = strength; sc.world = w

def box(name, c, size, mat, bevel=0.02, seg=4):
    bpy.ops.mesh.primitive_cube_add(location=c); ob = bpy.context.object; ob.name = name
    ob.scale = (size[0] / 2, size[1] / 2, size[2] / 2); bpy.ops.object.transform_apply(scale=True)
    if bevel:
        m = ob.modifiers.new('b', 'BEVEL'); m.width = bevel; m.segments = seg; m.limit_method = 'NONE'
    ob.data.materials.append(mat); bpy.ops.object.shade_smooth(); return ob

def cyc(col):
    """seamless studio sweep"""
    verts = []; faces = []; W = 8; nseg = 24; R = 1.2
    prof = [(y, 0.0) for y in np.linspace(-6, 1.5, 8)] + \
           [(1.5 + R * math.sin(a), R - R * math.cos(a)) for a in np.linspace(0, math.pi / 2, nseg)][1:] + [(1.5 + R, z) for z in np.linspace(R, 6, 6)][1:]
    for (y, z) in prof:
        verts += [(-W, y, z), (W, y, z)]
    for i in range(len(prof) - 1):
        a = 2 * i; faces.append((a, a + 1, a + 3, a + 2))
    return build('sweep', np.array(verts, float), faces, [0] * len(faces), [plain('sweep', col, rough=0.9)])

sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6; sc.render.resolution_x = RX; sc.render.resolution_y = RY; sc.render.film_transparent = False
sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = -0.35; sc.view_settings.look = 'AgX - Medium High Contrast' if SHOT != 'zones' else 'None'
if SHOT == 'zones': sc.view_settings.view_transform = 'Standard'

if SHOT in ('heroH', 'handH'):
    # grip print as real dots in space: the planar dot pattern stretches on the palm and the raised forearm
    gm, gnt, gb = node_mat('grip dots'); tc = gnt.nodes.new('ShaderNodeTexCoord'); vo = gnt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 230; vo.inputs['Randomness'].default_value = .25
    gnt.links.new(tc.outputs['Object'], vo.inputs['Vector']); rp = gnt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = .30; rp.color_ramp.elements[1].position = .40
    rp.color_ramp.elements[0].color = hexc('#C2623F'); rp.color_ramp.elements[1].color = hexc('#A9502F'); gnt.links.new(vo.outputs['Distance'], rp.inputs['Fac']); gnt.links.new(rp.outputs['Color'], gb.inputs['Base Color'])
    gb.inputs['Roughness'].default_value = .62; gb.inputs['Sheen Weight'].default_value = .25; bp_ = gnt.nodes.new('ShaderNodeBump'); bp_.invert = True; bp_.inputs['Strength'].default_value = .45; bp_.inputs['Distance'].default_value = .0006
    gnt.links.new(rp.outputs['Color'], bp_.inputs['Height']); gnt.links.new(bp_.outputs['Normal'], gb.inputs['Normal']); M['terra'] = gm
    _parts = robot(off=(0, 0, .031))      # stands on the dock: the feet used to sink 30 mm into it
    hd = [ob for ob in _parts if ob.name.startswith(('head', 'visor', 'Sphere'))]
    piv = Vector((0, 0, 1.561)); from mathutils import Matrix
    R_ = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(float(os.environ.get('TURN', '20'))), 4, 'Z') @ Matrix.Rotation(math.radians(5), 4, 'X') @ Matrix.Translation(-piv)
    bpy.context.view_layer.update()
    for ob in hd: ob.matrix_world = R_ @ ob.matrix_world
    BG = os.environ.get('BG', '#8E4A33'); cyc(BG); world('#E9D8C8', float(os.environ.get('AMB', '.10')))
    bpy.ops.mesh.primitive_cylinder_add(radius=0.42, depth=0.03, vertices=160, location=(0, -0.04, 0.015)); dk = bpy.context.object
    dk.data.materials.append(plain('dock oak', '#A9794C', 0.42, coat=0.25)); bv = dk.modifiers.new('b', 'BEVEL'); bv.width = 0.006; bv.segments = 5; bpy.ops.object.shade_smooth()
    torus('dock_ring', (0, -0.04, 0.031), (0, 0, 1), 0.36, 0.005, 'champ', n=160)
    KEY = float(os.environ.get('KEY', '1'))
    area('key', (-2.2, -2.3, 2.5), (0.1, -.1, 1.0), 1.5, 430 * KEY, '#FFF1E0')
    area('fill', (3.2, -2.0, 1.2), (0, 0, 1.0), 2.8, 40 * KEY, '#FFDCC8')
    rc = bpy.data.collections.new('robot'); sc.collection.children.link(rc)
    for ob in _parts: rc.objects.link(ob)
    for nm, lo, pw, cl in (('rimR', (1.5, 1.7, 1.7), 520, '#FFE3C6'), ('rimL', (-1.6, 1.4, 1.9), 240, '#F3F5FF')):
        rl = area(nm, lo, (0.05, 0, 1.0), 0.3, pw * KEY, cl, sy=2.4); rl.light_linking.receiver_collection = rc
    area('wall', (0.2, 0.6, 3.6), (0.3, 2.6, 1.6), 1.6, 150 * KEY, '#FFD9BF')
    for mn in ('oatmeal knit', 'birch knit'):
        for nd in bpy.data.materials[mn].node_tree.nodes:
            if nd.type == 'BUMP': nd.inputs['Strength'].default_value = 0.10 if SHOT == 'heroH' else .3
    if SHOT == 'heroH' and os.environ.get('CAMH'):   # inspection camera: "x,y,z;lx,ly,lz;lens" (checks only, same light)
        _c = [tuple(float(v) for v in q.split(',')) for q in os.environ['CAMH'].split(';')]; cam(_c[0], _c[1], _c[2][0])
    elif SHOT == 'heroH': cam((1.95, -3.55, 1.25), (0.02, -.04, 0.915), 70)
    else:
        c_ = cam((0.98, -1.05, 1.45), (0.215, -0.30, 1.12), 92); c_.data.dof.use_dof = True; c_.data.dof.focus_distance = (Vector((0.98, -1.05, 1.45)) - Vector((0.235, -0.33, 1.13))).length; c_.data.dof.aperture_fstop = 5.6

if SHOT in ('hero', 'back', 'knee', 'hand', 'zones'):
    _parts = robot()
    if SHOT == 'back':
        for ob in _parts:
            l = ob.location; ob.location = (-l[0], -l[1], l[2]); ob.rotation_euler[2] += math.pi
    cyc('#CFC6B8' if SHOT != 'zones' else '#F4F1EC'); world('#E9E4DA', 0.22 if SHOT != 'zones' else 1.0)
    if SHOT in ('hero', 'back'):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.42, depth=0.03, vertices=128, location=(0, -0.04, 0.015)); dk = bpy.context.object
        dk.data.materials.append(plain('dock oak', '#B98D60', 0.45, coat=0.2)); bv = dk.modifiers.new('b', 'BEVEL'); bv.width = 0.008; bv.segments = 4; bpy.ops.object.shade_smooth()
        torus('dock_ring', (0, -0.04, 0.031), (0, 0, 1), 0.36, 0.006, 'champ')
    if SHOT == 'zones':
        area('k', (0, -4, 3), (0, 0, 1), 6, 300)
    elif SHOT == 'hero':
        # Dec 2026 product relight: one big soft key from camera-left, a fill at about a tenth, two thin rims
        # linked to the robot only (no bright wedge on the sweep), a darker graded sweep for edge contrast.
        bpy.data.objects['sweep'].data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = hexc('#A99F92')
        sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.14
        area('key', (-2.7, -1.7, 2.2), (0.1, 0, 1.0), 2.6, 600, '#FFF3E4')
        area('fill', (3.0, -2.2, 1.1), (0, 0, 1.0), 3.0, 45, '#EEF2FF')
        rc = bpy.data.collections.new('robot'); sc.collection.children.link(rc)
        for ob in _parts:
            rc.objects.link(ob)
        r1 = area('rimR', (1.3, 1.9, 1.7), (0.05, 0, 1.0), 0.35, 900, '#FFE9D2', sy=2.4)
        r2 = area('rimL', (-1.6, 1.4, 1.9), (0, 0, 1.0), 0.35, 260, '#F3F5FF', sy=2.4)
        for r in (r1, r2):
            r.light_linking.receiver_collection = rc
        area('top', (0.0, -0.3, 3.2), (0, -0.04, 0), 1.2, 120, '#FFFFFF')
        # at full-figure distance the 6 mm course bands alias into contour rings on the head and thighs:
        # keep the knit tone, soften its relief for this shot only
        for mn in ('oatmeal knit', 'birch knit'):
            for nd in bpy.data.materials[mn].node_tree.nodes:
                if nd.type == 'BUMP': nd.inputs['Strength'].default_value = 0.08
    else:
        area('key', (-2.2, -2.4, 2.6), (0, 0, 1.0), 2.2, 520, '#FFF1DE')
        area('fill', (2.6, -1.6, 1.2), (0, 0, 1.0), 3.0, 160, '#F4F6FF')
        area('rim', (1.4, 2.4, 2.4), (0, 0, 1.2), 1.6, 380, '#FFE6C8')
    if SHOT == 'hero':  cam((2.45, -2.95, 1.12), (0.0, 0, 0.9), 58)
    if SHOT == 'back':  cam((-1.6, -3.3, 1.3), (0, 0, 0.95), 58)
    if SHOT == 'knee':  cam((0.95, -0.2, 0.62), (0.11, 0.07, 0.52), 60)
    if SHOT == 'hand':  cam((0.7, -0.55, 1.05), (0.25, -0.05, 0.93), 70)
    if SHOT == 'zones': cam((0.0, -5.2, 0.9), (0.0, 0, 0.9), 95)

if SHOT == 'living':
    RO = np.array((0.15, 0.05, 0.0))
    robot(off=tuple(RO))
    world('#CFDCEA', 0.1)
    sc.cycles.max_bounces = 8
    # ---- floor: oak planks
    m, nt, b = node_mat('oak boards')
    v = coords(nt, 1.0); br = nt.nodes.new('ShaderNodeTexBrick'); br.offset = 0.5; br.squash = 1.0
    br.inputs['Color1'].default_value = hexc('#B8875A'); br.inputs['Color2'].default_value = hexc('#C79A6C'); br.inputs['Mortar'].default_value = hexc('#7E5C3E')
    br.inputs['Scale'].default_value = 1.0; br.inputs['Mortar Size'].default_value = 0.003; br.inputs['Brick Width'].default_value = 1.6; br.inputs['Row Height'].default_value = 0.18
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3; nz.inputs['Detail'].default_value = 10
    mp2 = nt.nodes.new('ShaderNodeMapping'); mp2.inputs['Scale'].default_value = (14, 0.7, 1); nt.links.new(v, mp2.inputs['Vector']); nt.links.new(mp2.outputs['Vector'], nz.inputs['Vector'])
    nt.links.new(v, br.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 0.3
    nt.links.new(br.outputs['Color'], mx.inputs[6]); nt.links.new(nz.outputs['Color'], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.38; b.inputs['Coat Weight'].default_value = 0.15
    oakm = m
    box('floor', (0, 0, -0.01), (12, 12, 0.02), m, 0)
    wall = plain('wall', '#ECE6DC', rough=0.95)
    base_m = plain('skirting', '#E4DDD1', rough=0.7)
    # ---- back wall (y=1.75) with a tall window at x -1.6..-0.2, z 0.35..2.45
    WX0, WX1, WZ0, WZ1, WY = -1.75, -0.25, 0.4, 2.45, 1.75
    box('bw_left', (-4.0 + (WX0 + 4.0) / 2 - 0.0, WY, 1.5), (WX0 + 4.0, 0.12, 3.0), wall, 0)
    box('bw_right', ((WX1 + 4.0) / 2, WY, 1.5), (4.0 - WX1, 0.12, 3.0), wall, 0)
    box('bw_top', ((WX0 + WX1) / 2, WY, (WZ1 + 3.0) / 2), (WX1 - WX0, 0.12, 3.0 - WZ1), wall, 0)
    box('bw_bot', ((WX0 + WX1) / 2, WY, WZ0 / 2), (WX1 - WX0, 0.12, WZ0), wall, 0)
    box('sill', ((WX0 + WX1) / 2, WY - 0.08, WZ0), (WX1 - WX0 + 0.08, 0.2, 0.03), plain('sill', '#E8E2D8', 0.5), 0.004)
    fr = plain('window frame', '#2F2E2C', rough=0.4, metal=0.3)
    for x in (WX0, (WX0 + WX1) / 2, WX1): box('mull', (x, WY, (WZ0 + WZ1) / 2), (0.035, 0.06, WZ1 - WZ0), fr, 0.002)
    for z in (WZ0, 1.55, WZ1): box('tran', ((WX0 + WX1) / 2, WY, z), (WX1 - WX0, 0.06, 0.035), fr, 0.002)
    # outside: soft sky + a blurred hedge line so the window reads as a window
    skym, nt2, b2 = node_mat('outside')
    tc = nt2.nodes.new('ShaderNodeTexCoord'); g = nt2.nodes.new('ShaderNodeSeparateXYZ'); nt2.links.new(tc.outputs['Generated'], g.inputs[0])
    cr = nt2.nodes.new('ShaderNodeValToRGB'); nt2.links.new(g.outputs['Z'], cr.inputs['Fac'])
    cr.color_ramp.elements[0].position = 0.0; cr.color_ramp.elements[0].color = hexc('#7E8F6A')
    cr.color_ramp.elements[1].position = 1.0; cr.color_ramp.elements[1].color = hexc('#EAF1F7')
    e1 = cr.color_ramp.elements.new(0.32); e1.color = hexc('#9AA884'); e2 = cr.color_ramp.elements.new(0.42); e2.color = hexc('#DCE7F0')
    em = nt2.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.4; nt2.links.new(cr.outputs['Color'], em.inputs['Color'])
    nt2.links.new(em.outputs[0], nt2.nodes['Material Output'].inputs['Surface'])
    ob_out = box('outside', (-1.0, 9.5, 1.6), (14.0, 0.05, 9.0), skym, 0); ob_out.visible_shadow = False; ob_out.hide_render = bool(os.environ.get('NOOUT'))
    box('ceiling', (0, 0, 3.05), (8, 8, 0.1), wall, 0)
    box('lw', (-2.75, 0, 1.5), (0.12, 7.0, 3.0), wall, 0); box('skirting_l', (-2.68, 0, 0.05), (0.02, 7.0, 0.1), base_m, 0)
    box('skirting_b', (1.9, WY - 0.07, 0.05), (4.2, 0.02, 0.1), base_m, 0)
    # ---- right side wall (x=2.3) with art + floating oak shelf
    box('sw', (2.35, 0, 1.5), (0.12, 7.0, 3.0), wall, 0)
    box('skirting_s', (2.28, 0, 0.05), (0.02, 7.0, 0.1), base_m, 0)
    box('frame_art', (2.27, 0.35, 1.55), (0.03, 0.62, 0.82), plain('art frame', '#2F2E2C', 0.5), 0.004)
    box('canvas', (2.255, 0.35, 1.55), (0.01, 0.54, 0.74), plain('canvas', '#EFE8DB', 0.9), 0)
    box('art_sun', (2.248, 0.35, 1.7), (0.004, 0.26, 0.26), plain('ochre', '#C98F4E', 0.9), 0)
    box('art_hill', (2.248, 0.35, 1.38), (0.004, 0.46, 0.14), plain('moss', '#69705F', 0.9), 0)
    # ---- sofa: low boucle, two seat cushions, two back cushions, oak legs
    bou = knit_mat('boucle', '#E8DFD0', '#DCD1BF', bump=1.2, gauge=70)
    SX, SY = -0.35, 1.18
    box('sofa_base', (SX, SY, 0.24), (2.1, 0.92, 0.22), bou, 0.07, 6)
    for dx in (-0.5, 0.5):
        box('seat', (SX + dx, SY - 0.05, 0.42), (0.98, 0.78, 0.16), bou, 0.08, 6)
        box('backc', (SX + dx, SY + 0.32, 0.66), (0.98, 0.24, 0.42), bou, 0.11, 6)
    for dx in (-1.08, 1.08): box('arm', (SX + dx, SY, 0.43), (0.2, 0.92, 0.5), bou, 0.09, 6)
    for dx in (-0.95, 0.95):
        for dy in (-0.38, 0.38):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.022, depth=0.13, location=(SX + dx, SY + dy, 0.065)); bpy.context.object.data.materials.append(oakm)
    box('cushion', (SX - 0.62, SY + 0.12, 0.66), (0.42, 0.13, 0.4), knit_mat('cushion moss', '#5E6555', '#6B7362', bump=0.6), 0.07, 5)
    box('throw', (SX + 0.65, SY - 0.1, 0.515), (0.55, 0.62, 0.03), knit_mat('throw terra', '#B65A3A', '#A9512F', bump=0.8, gauge=60), 0.012, 3)
    # ---- rug + round oak coffee table + book + ceramic
    box('rug', (0.05, 0.25, 0.006), (2.8, 2.0, 0.012), knit_mat('wool rug', '#E2D8C6', '#D2C6B1', bump=0.9, gauge=45), 0.008)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.42, depth=0.04, vertices=96, location=(-0.85, 0.3, 0.38)); bpy.context.object.data.materials.append(oakm)
    bv = bpy.context.object.modifiers.new('b', 'BEVEL'); bv.width = 0.01; bv.segments = 3; bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_cylinder_add(radius=0.3, depth=0.36, vertices=96, location=(-0.85, 0.3, 0.18)); bpy.context.object.data.materials.append(oakm)
    box('book', (-0.95, 0.28, 0.415), (0.24, 0.17, 0.03), plain('book', '#2E3B36', 0.7), 0.004)
    box('book2', (-0.94, 0.27, 0.44), (0.2, 0.15, 0.02), plain('book2', '#D7CBB4', 0.7), 0.003)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, location=(-0.68, 0.38, 0.45)); vo = bpy.context.object; vo.scale = (1, 1, 1.25)
    vo.data.materials.append(plain('ceramic', '#B65A3A', 0.45, coat=0.4)); bpy.ops.object.shade_smooth()
    # ---- fiddle-leaf plant in a tapered stone pot (by the window)
    PX, PY = -2.05, 1.25
    bpy.ops.mesh.primitive_cone_add(radius1=0.15, radius2=0.2, depth=0.38, vertices=64, location=(PX, PY, 0.19)); pot = bpy.context.object
    pot.data.materials.append(plain('stone pot', '#CFC6B6', 0.85)); bpy.ops.object.shade_smooth()
    stem_m = plain('stem', '#5A4632', 0.7); leaf = plain('leaf', '#3F5B3A', 0.45, sheen=0.2, coat=0.3)
    import random; random.seed(7)
    for k in range(3):
        sx, sy = PX + 0.04 * (k - 1), PY + 0.03 * ((k * 7) % 3 - 1); h = 1.15 + 0.22 * k
        bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=h, location=(sx, sy, 0.38 + h / 2)); bpy.context.object.data.materials.append(stem_m)
        for i in range(9):
            z = 0.75 + (h - 0.4) * i / 8 + 0.05; a = i * 2.4 + k
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=24, ring_count=12, location=(sx + 0.12 * math.cos(a), sy + 0.12 * math.sin(a), z))
            lf = bpy.context.object; sz = 0.11 + 0.03 * random.random()
            lf.scale = (0.075, sz, 0.012); lf.rotation_euler = (math.radians(25 + 20 * random.random()), math.radians(10 * random.random()), a - math.pi / 2)
            lf.data.materials.append(leaf); bpy.ops.object.shade_smooth()
    # ---- floor lamp: oak tripod + linen shade (warm, dim)
    LX, LY = 1.45, 1.38
    for k in range(3):
        a = k * 2.094 + 0.3
        bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=1.45, location=(LX + 0.1 * math.cos(a), LY + 0.1 * math.sin(a), 0.72))
        lg = bpy.context.object; lg.rotation_euler = (math.radians(4) * math.sin(a), -math.radians(4) * math.cos(a), 0); lg.data.materials.append(oakm)
    shm, nt3, b3 = node_mat('linen shade'); b3.inputs['Base Color'].default_value = hexc('#F3EBDD'); b3.inputs['Roughness'].default_value = 0.9
    b3.inputs['Transmission Weight'].default_value = 0.6
    bpy.ops.mesh.primitive_cone_add(radius1=0.24, radius2=0.18, depth=0.32, vertices=64, end_fill_type='NOTHING', location=(LX, LY, 1.55))
    sh = bpy.context.object; sh.data.materials.append(shm); sol = sh.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.004
    pl = bpy.data.lights.new('bulb', 'POINT'); pl.energy = 25; pl.color = hexc('#FFC98A')[:3]; pl.shadow_soft_size = 0.05
    po = bpy.data.objects.new('bulb', pl); bpy.context.collection.objects.link(po); po.location = (LX, LY, 1.52)
    # ---- woven laundry basket next to the robot
    bpy.ops.mesh.primitive_cylinder_add(radius=0.24, depth=0.36, vertices=64, location=(0.85, 0.1, 0.18), end_fill_type='TRIFAN'); bk = bpy.context.object
    bk.data.materials.append(knit_mat('woven basket', '#B89A6E', '#A2865E', bump=1.4, gauge=40)); bpy.ops.object.shade_smooth()
    box('basket_towel', (0.85, 0.1, 0.37), (0.36, 0.3, 0.06), knit_mat('towel_b', '#F1ECE3', '#E6DFD3', bump=0.8, gauge=110), 0.025, 4)
    # ---- folded towels resting on both forearms (carry pose)
    for i, col in enumerate(['#F2EDE4', '#C9B9A0', '#E3D6C2']):
        box('towel%d' % i, (RO[0], RO[1] - 0.26, 1.125 + i * 0.034), (0.44, 0.3, 0.032), knit_mat('towel%d' % i, col, col, bump=0.8, gauge=120), 0.014, 3)
    # ---- light: low afternoon sun through the window, sky fill from it, soft room bounce
    d_ = Vector((0.38, -0.78, -0.5)).normalized()
    sp = bpy.data.lights.new('sun', 'SPOT'); sp.energy = 16000; sp.spot_size = math.radians(32); sp.spot_blend = 0.15; sp.shadow_soft_size = 0.04
    sp.color = hexc('#FFD8A8')[:3]
    so = bpy.data.objects.new('sun', sp); bpy.context.collection.objects.link(so)
    so.location = Vector((-1.0, 1.75, 1.45)) - d_ * 5.0; so.rotation_euler = d_.to_track_quat('-Z', 'Y').to_euler()
    area('window_fill', (-1.0, 1.62, 1.42), (-0.3, -1.0, 1.0), 1.5, 110, '#E4EEF8', sy=2.0)
    area('room', (1.6, -2.6, 2.4), (0, 0.5, 1.0), 3.0, 75, '#FFF2E2')
    sc.view_settings.exposure = 0.1
    c_ = cam((1.8, -2.25, 1.28), (-0.2, 0.6, 0.95), 30)
    c_.data.dof.use_dof = True; c_.data.dof.focus_distance = (Vector((1.8, -2.25, 1.28)) - Vector(tuple(RO + (0, 0, 1.1)))).length; c_.data.dof.aperture_fstop = 4.0

if SHOT == 'exploded':
    # layer stack of the chest panel: frame -> snap-fit shell -> spacer mesh -> knit skin
    world('#E9E4DA', 0.35); cyc('#D9D2C6')
    area('key', (-2.2, -2.4, 2.6), (0, 0, 1.0), 2.2, 520, '#FFF1DE'); area('fill', (2.6, -1.6, 1.2), (0, 0, 1.0), 3.0, 160, '#F4F6FF')
    area('rim', (1.4, 2.4, 2.4), (0, 0, 1.2), 1.6, 380, '#FFE6C8')
    def tp(t):
        w = lerpk(t, [(0, 0.15), (0.25, 0.165), (0.62, 0.205), (0.86, 0.2), (1, 0.16)])
        d = lerpk(t, [(0, 0.115), (0.4, 0.13), (0.75, 0.14), (1, 0.12)])
        k = rounded(t, 0.14, 0.35); return (w * (0.6 + 0.4 * k) if t > 0.8 or t < 0.2 else w, d * k)
    layers = [('frame', 0.86, 'frame'), ('shell', 0.94, 'shell'), ('mesh', 0.985, 'vent'), ('skin', 1.0, 'oat')]
    for i, (nm, sc_, mat) in enumerate(layers):
        dy = -0.12 * i; dx = -1.05 + 0.34 * i
        def front_only(c, n, dy=dy):
            return None
        ob = tube(nm, [(dx, dy, 0.99), (dx, dy, 1.2), (dx, dy, 1.45)], lambda t, sc_=sc_: tuple(np.array(tp(t)) * sc_), [(0, 1, mat, False)], ring=64, n=90, expo=2.6)
        # keep the front half only: delete back faces
        me = ob.data
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me)
        dels = [f for f in bm.faces if f.calc_center_median().y > dy + 0.005]
        bmesh.ops.delete(bm, geom=dels, context='FACES'); bm.to_mesh(me); bm.free()
        sol = ob.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.006 if nm != 'mesh' else 0.01
        if nm == 'frame':
            ob.data.materials.clear(); ob.data.materials.append(M['frame'])
        if nm == 'shell':
            for sx in (-0.17, 0.17):
                for sz in (1.07, 1.2, 1.33):
                    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.012, location=(dx + sx, dy - 0.11, sz)); bpy.context.object.data.materials.append(M['champ'])
    robot(off=(0.75, 0.35, 0))
    cam((0.6, -3.6, 1.55), (-0.15, -0.1, 1.05), 40)

# ---------------------------------------------------------------- v2: launch-event stage (dark, reflective, rim-lit)
def launch_stage(dock=True):
    sc.view_settings.exposure = -0.1
    world('#050506', 0.0)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0)); fl = bpy.context.object
    fm, fnt, fb = node_mat('stage floor'); fb.inputs['Base Color'].default_value = hexc('#0D0D0F'); fb.inputs['Roughness'].default_value = 0.32
    fb.inputs['Coat Weight'].default_value = 0.6; fb.inputs['Coat Roughness'].default_value = 0.08; fl.data.materials.append(fm)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 4.0, 0)); wl = bpy.context.object; wl.rotation_euler = (math.radians(90), 0, 0)
    wl.data.materials.append(plain('stage wall', '#121214', 0.9))
    area('wallglow', (0, 2.6, 0.3), (0, 4.0, 1.6), 2.5, 260, '#F2C79A')
    area('top', (0, -0.3, 3.2), (0, 0, 1.0), 0.5, 320, '#FFFFFF', sy=2.4)
    area('rimL', (-1.5, 1.1, 1.4), (0, 0, 1.0), 0.25, 380, '#FFD9A8', sy=2.6)
    area('rimR', (1.5, 1.1, 1.4), (0, 0, 1.0), 0.25, 380, '#BFD4FF', sy=2.6)
    area('key', (-1.8, -2.6, 1.6), (0, 0, 1.0), 1.4, 70, '#FFF4E6')
    if dock:
        for (x0) in DOCKS:
            bpy.ops.mesh.primitive_cylinder_add(radius=0.42, depth=0.03, vertices=160, location=(x0, -0.04, 0.015)); dk = bpy.context.object
            dk.data.materials.append(plain('dock glass', '#0A0A0B', 0.06, coat=1.0) if os.environ.get('DOCK') != 'satin' else plain('dock satin', '#151517', 0.45, coat=0.3));   # Dec 29 2026: DOCK=satin, a satin smoked top so the soles cast a readable contact shadow
            bv = dk.modifiers.new('b', 'BEVEL'); bv.width = 0.008; bv.segments = 5; bpy.ops.object.shade_smooth()
            rm = bpy.data.materials.get('dock light') or plain('dock light', '#F2C79A', 0.3)
            rb = rm.node_tree.nodes['Principled BSDF']; rb.inputs['Emission Color'].default_value = hexc('#F2C79A'); rb.inputs['Emission Strength'].default_value = 7
            bpy.ops.mesh.primitive_torus_add(major_radius=0.40, minor_radius=0.0035, location=(x0, -0.04, 0.031), major_segments=160, minor_segments=12)
            bpy.context.object.data.materials.append(rm)

if SHOT == 'exploded2':
    # chest skin stack pulled straight out of the torso along its own axis: frame -> snap-fit shell -> spacer mesh -> knit skin
    if os.environ.get('STAGE', 'dark') == 'dark':
        DOCKS = [0.0]; launch_stage(dock=True)
        area('layerkey', (-1.6, -2.2, 2.0), (0, -0.75, 1.2), 1.6, float(os.environ.get('LK', '160')), '#FFF2E2')
        area('layerrim', (1.2, -0.6, 1.9), (0, -0.8, 1.2), 0.3, 220, '#FFD9A8', sy=1.6)
        area('layertop', (0, -1.3, 2.9), (0, -1.3, 1.2), 2.4, float(os.environ.get('LT', '120')), '#FFFFFF', sy=0.6)
    else:
        world('#E9E4DA', 0.14); sw = cyc('#CFC6B8'); sw.rotation_euler[2] = math.radians(float(os.environ.get('SWR', '-71'))); sw.location = (0.6, -0.2, 0)
        area('key', (-2.4, -2.0, 3.0), (0, -0.5, 1.0), 2.8, 700, '#FFF0DC')
        area('fill', (2.4, -2.6, 1.0), (0, -0.5, 1.0), 3.0, 90, '#EEF2FF')
        area('rim', (1.2, 2.2, 2.6), (0, -0.3, 1.2), 1.4, 520, '#FFE2C0')
    def tp(t):
        w = lerpk(t, [(0, 0.15), (0.25, 0.165), (0.62, 0.205), (0.86, 0.2), (1, 0.16)])
        d = lerpk(t, [(0, 0.115), (0.4, 0.13), (0.75, 0.14), (1, 0.12)])
        k = rounded(t, 0.14, 0.35); return (w * (0.6 + 0.4 * k) if t > 0.8 or t < 0.2 else w, d * k)
    import bmesh
    GAP = float(os.environ.get('GAP', '0.21')); Y0 = float(os.environ.get('Y0', '-0.36'))
    layers = [('frame', 0.9, 'frame', False), ('shell', 0.95, 'shell', False), ('mesh', 0.985, 'vent', False), ('skin', 1.0, 'oat', True)]
    for i, (nm, sc_, mat, rib) in enumerate(layers):
        dy = Y0 - GAP * i
        dz = float(os.environ.get('RISE', '0.05')) * i
        ob = tube(nm, [(0, dy, 0.99 + dz), (0, dy, 1.2 + dz), (0, dy, 1.45 + dz)], lambda t, sc_=sc_: tuple(np.array(tp(t)) * sc_), [(0, 1, mat, rib)],
                  ring=(28 if nm == 'frame' else 72), n=(14 if nm == 'frame' else 120), expo=2.6, rib=(0.075, 0.035))
        me = ob.data; bm = bmesh.new(); bm.from_mesh(me)
        cy = dy - float(os.environ.get('CUT', '0.035'))   # clean straight cut edge: bisect, then drop the back half
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector((0, cy, 0)), plane_no=Vector((0, 1, 0)), clear_outer=True)
        ROT = math.radians(float(os.environ.get('ROT', '-30')) * (0.55 + 0.15 * i))
        from mathutils import Matrix
        bmesh.ops.rotate(bm, verts=bm.verts, cent=Vector((0, dy, 1.2 + dz)), matrix=Matrix.Rotation(ROT, 3, 'Z'))
        bm.to_mesh(me); bm.free()
        if nm == 'frame':   # structural cage: open lattice, not a solid plate
            wf = ob.modifiers.new('w', 'WIREFRAME'); wf.thickness = 0.009; wf.use_even_offset = True; wf.use_boundary = True
            ss = ob.modifiers.new('sub', 'SUBSURF'); ss.levels = 1; ss.render_levels = 2
        else:
            sol = ob.modifiers.new('s', 'SOLIDIFY'); sol.thickness = {'shell': 0.005, 'mesh': 0.012, 'skin': 0.006}[nm]; sol.offset = 1
        bv = ob.modifiers.new('b', 'BEVEL'); bv.width = 0.0015; bv.segments = 2; bv.limit_method = 'ANGLE'
        if nm == 'frame':
            ob.data.materials.clear(); ob.data.materials.append(M['frame'])
        if nm == 'shell':
            for sx in (-0.095, 0.095):
                for sz in (1.07, 1.2, 1.33):
                    px, py = sx, -0.121; ca, sa = math.cos(ROT), math.sin(ROT)
                    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.009, location=(px * ca - py * sa, dy + px * sa + py * ca, sz + dz)); bpy.context.object.data.materials.append(M['champ']); bpy.ops.object.shade_smooth()
    # micro-type tags: number + layer name in hot orange, facing the camera
    if os.environ.get('TAGS', '1') == '1':
        CAMLOC = Vector(tuple(float(v) for v in os.environ.get('CAM', '-2.35,-2.75,1.42').split(',')))
        fnt = bpy.data.fonts.load('/home/claude/hestia/JBM700.ttf')
        om = plain('tag', '#FF5A1F', 0.5); ob_ = om.node_tree.nodes['Principled BSDF']
        ob_.inputs['Emission Color'].default_value = hexc('#FF5A1F'); ob_.inputs['Emission Strength'].default_value = 2.2
        wm = plain('tagw', '#F2EEE6', 0.5); wb_ = wm.node_tree.nodes['Principled BSDF']
        wb_.inputs['Emission Color'].default_value = hexc('#F2EEE6'); wb_.inputs['Emission Strength'].default_value = 1.2
        names = ['FRAME', 'SNAP SHELL', 'SPACER MESH', 'KNIT SKIN']
        subs = ['ALUMINIUM CAGE', 'PC-ABS · SNAP-FIT', 'BREATHABLE AIR GAP', 'OATMEAL KNIT · WASHABLE']
        for i, nm in enumerate(names):
            dy = Y0 - GAP * i; p0 = Vector((0, dy, 1.56 + float(os.environ.get('RISE', '0.05')) * i))
            for txt, mat, sz, oz in (('%02d  %s' % (i + 1, nm), om, 0.034, 0.0), (subs[i], wm, 0.022, -0.04)):
                cu = bpy.data.curves.new('t', 'FONT'); cu.body = txt; cu.font = fnt; cu.size = sz; cu.align_x = 'CENTER'
                t = bpy.data.objects.new('tag', cu); bpy.context.collection.objects.link(t); t.data.materials.append(mat)
                t.location = p0 + Vector((0, 0, oz))
                d = CAMLOC - t.location; d.z = 0
                t.rotation_euler = (math.radians(90), 0, math.atan2(d.y, d.x) + math.radians(90))
            bpy.ops.mesh.primitive_cylinder_add(radius=0.0012, depth=0.07, vertices=8, location=(p0.x, p0.y, p0.z - 0.095)); bpy.context.object.data.materials.append(om)
    robot()
    c = cam(tuple(float(v) for v in os.environ.get('CAM', '-2.35,-2.75,1.42').split(',')), tuple(float(v) for v in os.environ.get('LOOK', '0.05,-0.58,1.1').split(',')), float(os.environ.get('LENS', '48')))
    c.data.dof.use_dof = True; c.data.dof.focus_distance = (Vector(c.location) - Vector((0, -1.1, 1.2))).length; c.data.dof.aperture_fstop = float(os.environ.get('FST', '11'))
    sc.view_settings.exposure = float(os.environ.get('EXPO', '-0.3'))

if SHOT == 'assembly':
    # Dec 2026: the eight assembly steps of the make plan, pulled apart along one axis (X) and left at their true
    # heights; the assembled robot stands at the end of the line. Frame, shell and mesh are the chest stack of
    # 'exploded2' (front half, cut edge showing); every other group is the real robot() part, moved in X only.
    import bmesh, json
    from mathutils import Matrix
    from bpy_extras.object_utils import world_to_camera_view
    world('#E9E4DA', 0.16); cyc('#C9C0B2')
    # at full-line distance the 820/m spacer-mesh dot grid aliases into moire: coarser grid for this shot only
    for nd in M['vent'].node_tree.nodes:
        if nd.type == 'MATH' and nd.operation == 'MULTIPLY' and abs(nd.inputs[1].default_value - 820) < 1: nd.inputs[1].default_value = float(os.environ.get('MESHK', '380'))
    area('key', (-2.6, -3.2, 3.2), (0, 0, 1.1), 3.2, float(os.environ.get('KEY', '900')), '#FFF1DE')
    area('fill', (3.4, -3.0, 1.2), (0, 0, 1.1), 3.5, 140, '#EEF2FF')
    area('rim', (0.4, 2.4, 2.8), (0, 0, 1.2), 4.0, 520, '#FFE6C8', sy=1.2)
    GAPX = float(os.environ.get('GAPX', '0.52')); X0 = float(os.environ.get('X0', '-2.05'))
    def tp(t):
        w = lerpk(t, [(0, 0.15), (0.25, 0.165), (0.62, 0.205), (0.86, 0.2), (1, 0.16)])
        d = lerpk(t, [(0, 0.115), (0.4, 0.13), (0.75, 0.14), (1, 0.12)])
        k = rounded(t, 0.14, 0.35); return (w * (0.6 + 0.4 * k) if t > 0.8 or t < 0.2 else w, d * k)
    groups = {i: [] for i in range(8)}
    ROT = math.radians(float(os.environ.get('ROT', '-28')))
    for i, (nm, sc_, mat) in enumerate([('frame', 0.9, 'frame'), ('shell', 0.95, 'shell'), ('mesh', 0.985, 'vent')]):
        ob = tube(nm, [(0, 0, 0.99), (0, 0, 1.2), (0, 0, 1.45)], lambda t, sc_=sc_: tuple(np.array(tp(t)) * sc_), [(0, 1, mat, False)],
                  ring=(28 if nm == 'frame' else 72), n=(14 if nm == 'frame' else 120), expo=2.6)
        me = ob.data; bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector((0, -0.035, 0)), plane_no=Vector((0, 1, 0)), clear_outer=True)
        bmesh.ops.rotate(bm, verts=bm.verts, cent=Vector((0, 0, 1.2)), matrix=Matrix.Rotation(ROT, 3, 'Z'))
        bm.to_mesh(me); bm.free()
        if nm == 'frame':
            wf = ob.modifiers.new('w', 'WIREFRAME'); wf.thickness = 0.009; wf.use_even_offset = True; wf.use_boundary = True
            ss = ob.modifiers.new('sub', 'SUBSURF'); ss.levels = 1; ss.render_levels = 2
            ob.data.materials.clear(); ob.data.materials.append(M['frame'])
        else:
            sol = ob.modifiers.new('s', 'SOLIDIFY'); sol.thickness = {'shell': 0.005, 'mesh': 0.012}[nm]; sol.offset = 1
        if nm == 'mesh':   # the chest layer faces -Y: its dot grid runs on X and Z (the YZ grid streaks across a front face)
            ob.data.materials.clear(); ob.data.materials.append(dots_mat('spacer mesh XZ', P['birch'], '#2E2C29', k=float(os.environ.get('MESHK', '380')), thr=0.5, axes='XZ'))
        bv = ob.modifiers.new('b', 'BEVEL'); bv.width = 0.0015; bv.segments = 2; bv.limit_method = 'ANGLE'
        groups[i].append(ob)
        if nm == 'shell':
            for sx in (-0.095, 0.095):
                for sz in (1.07, 1.2, 1.33):
                    px, py = sx, -0.121; ca, sa = math.cos(ROT), math.sin(ROT)
                    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.009, location=(px * ca - py * sa, px * sa + py * ca, sz))
                    s_ = bpy.context.object; s_.data.materials.append(M['champ']); bpy.ops.object.shade_smooth(); groups[i].append(s_)
    parts = robot()
    last = ''
    for ob in parts:
        n = ob.name
        g = None
        if n.startswith('Sphere'): g = 3                                   # visor + eyes
        elif n.startswith('head'): g = 3
        elif n.startswith(('waist', 'neck')): g = 4
        elif n.startswith(('torso', 'tab')): g = 5
        elif n.startswith('vent'): g = 6
        elif n.startswith(('hand', 'thumb', 'collar')): g = 7
        if g is None:
            bpy.data.objects.remove(ob, do_unlink=True); continue
        groups[g].append(ob)
    # hands and thumbs: pulled in toward the axis so the hardware group is no wider than the others (X only)
    for ob in groups[7]:
        if ob.name.startswith(('hand', 'thumb')):
            mw = ob.matrix_world.copy(); xs = [ (mw @ v.co).x for v in ob.data.vertices ]; cx = sum(xs) / len(xs)
            ob.location.x -= np.sign(cx) * 0.11
    def gbox(objs):
        dg = bpy.context.evaluated_depsgraph_get(); lo = Vector((9, 9, 9)); hi = Vector((-9, -9, -9))
        for ob in objs:
            for c in ob.bound_box:
                w = ob.matrix_world @ Vector(c); lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
        return lo, hi
    bpy.context.view_layer.update()
    for i in range(8):
        lo, hi = gbox(groups[i]); cx = (lo.x + hi.x) / 2
        for ob in groups[i]: ob.location.x += X0 + GAPX * i - cx; ob.location.z += float(os.environ.get('DZ', '-0.3'))   # whole line lowered together
    RX_ = float(os.environ.get('ROBX', '2.3'))
    robot(off=(RX_, 0.12, 0))
    CAMP = tuple(float(v) for v in os.environ.get('CAM', '-0.5,-6.3,1.35').split(','))
    LOOK = tuple(float(v) for v in os.environ.get('LOOK', '0.18,0,0.9').split(','))
    c = cam(CAMP, LOOK, float(os.environ.get('LENS', '45')))
    sc.view_settings.exposure = float(os.environ.get('EXPO', '-0.35'))
    bpy.context.view_layer.update()
    labs = []
    for i in range(8):
        lo, hi = gbox(groups[i])
        p = world_to_camera_view(sc, c, Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, hi.z + 0.02)))
        b = world_to_camera_view(sc, c, Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z - 0.02)))
        labs.append(dict(i=i + 1, x=round(p.x * 100, 2), y=round((1 - p.y) * 100, 2), yb=round((1 - b.y) * 100, 2)))
    json.dump(labs, open(OUT + '.json', 'w')); print('LABELS', labs)

DOCKS = [0.0]
if SHOT in ('reveal', 'hero2', 'face', 'grip', 'kneeK', 'shoulderK', 'torsoK'):
    robot(); launch_stage(dock=SHOT != 'face')
    if SHOT == 'reveal': cam((0.0, -4.3, 0.7), (0.0, 0, 0.92), 42)
    if SHOT == 'hero2':  cam((2.1, -3.2, 0.62), (0.05, 0, 0.9), 38)
    if SHOT == 'face':
        c = cam((0.5, -1.0, 1.7), (0.0, -0.03, 1.56), 75); c.data.dof.use_dof = True; c.data.dof.focus_distance = 1.1; c.data.dof.aperture_fstop = 2.8
    def dofcam(loc, look, lens, f=3.2):
        c = cam(loc, look, lens); c.data.dof.use_dof = True; c.data.dof.focus_distance = (Vector(look) - Vector(loc)).length; c.data.dof.aperture_fstop = f
    if SHOT == 'kneeK':     dofcam((0.62, -0.78, 0.6), (0.1, -0.02, 0.5), 75)
    if SHOT == 'shoulderK': dofcam((0.02, -0.78, 1.36), (0.2, -0.01, 1.29), 70)
    if SHOT == 'torsoK':    dofcam((0.35, -0.85, 1.25), (0.0, -0.1, 1.18), 85)
    if SHOT == 'grip':
        c = cam((0.75, -0.62, 1.0), (0.25, -0.06, 0.94), 80); c.data.dof.use_dof = True; c.data.dof.focus_distance = 0.86; c.data.dof.aperture_fstop = 3.2
if SHOT == 'trio':
    DOCKS = [-0.95, 0.0, 0.95]
    for x0, pal in zip(DOCKS, ('sand', 'warm', 'graphite')):
        P.clear(); P.update(PALS[pal]); M = mkM(); robot(off=(x0, 0, 0))
    launch_stage(); cam((0.0, -4.9, 0.85), (0.0, 0, 0.9), 42)

if SHOT == 'sleeve':
    # Dec 28 2026: one forearm flex sleeve taken apart on its own axis. The sizes come from the stand-pose arm in
    # robot(): the forearm is the arm path from t 0.58 (below the elbow rib) to t 0.96 (the champagne cuff), and its
    # outside radius is the arm profile there. The stack is the one the page states: 2 mm knit over a 6 mm spacer
    # mesh over a 2 mm PC/ABS shell. Parts are laid on the floor in a line, in the order they come off.
    import bmesh, json
    from bpy_extras.object_utils import world_to_camera_view
    x = 0.235
    actrl = [(x * 0.8, 0.0, 1.38), (x, 0.0, 1.33), (x * 1.1, 0.025, 1.08), (x * 1.08, -0.06, 0.88), (x * 1.06, -0.08, 0.83)]
    aprof = lambda t: lerpk(t, [(0, 0.062), (0.15, 0.06), (0.4, 0.05), (0.5, 0.048), (0.75, 0.044), (1, 0.038)]) * rounded(t, 0.03, 0.6)
    pth = catmull(actrl, 400); sl = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pth, axis=0), axis=1))]); AL = sl[-1]
    T0, T1 = 0.58, 0.96; FL = (T1 - T0) * AL                     # forearm length along the arm path
    rof = lambda u: aprof(T0 + (T1 - T0) * u)                     # outside radius of the skin at u in [0, 1]
    KN, MS, SH = 0.002, 0.006, 0.002
    info = dict(arm_len_mm=round(AL * 1000, 1), forearm_len_mm=round(FL * 1000, 1), r_elbow_mm=round(rof(0) * 1000, 2), r_wrist_mm=round(rof(1) * 1000, 2))
    print('SLEEVE', info)
    M['shell'] = plain('PC-ABS shell', '#EDEBE6', 0.42, coat=0.15)
    M['champ'] = plain('champagne anodised', '#B49C74', rough=0.32, metal=1.0, aniso=0.3)
    gm, gnt, gb = node_mat('grip dots'); tc = gnt.nodes.new('ShaderNodeTexCoord'); vo = gnt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 260; vo.inputs['Randomness'].default_value = .2
    gnt.links.new(tc.outputs['Object'], vo.inputs['Vector']); rp = gnt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = .28; rp.color_ramp.elements[1].position = .36
    rp.color_ramp.elements[0].color = hexc('#C8673F'); rp.color_ramp.elements[1].color = hexc('#A04A2C'); gnt.links.new(vo.outputs['Distance'], rp.inputs['Fac']); gnt.links.new(rp.outputs['Color'], gb.inputs['Base Color'])
    gb.inputs['Roughness'].default_value = .6; gb.inputs['Sheen Weight'].default_value = .25; bp_ = gnt.nodes.new('ShaderNodeBump'); bp_.invert = True; bp_.inputs['Strength'].default_value = .5; bp_.inputs['Distance'].default_value = .0006
    gnt.links.new(rp.outputs['Color'], bp_.inputs['Height']); gnt.links.new(bp_.outputs['Normal'], gb.inputs['Normal']); M['grip'] = gm
    # spacer mesh: the planar dot grid streaks on a tube, so a 3D cell pattern of open holes (~2 mm) instead
    vm_, vnt, vb = node_mat('spacer mesh 3D'); tc2 = vnt.nodes.new('ShaderNodeTexCoord'); v2 = vnt.nodes.new('ShaderNodeTexVoronoi'); v2.inputs['Scale'].default_value = 170; v2.inputs['Randomness'].default_value = 0.0
    vnt.links.new(tc2.outputs['Object'], v2.inputs['Vector']); r2 = vnt.nodes.new('ShaderNodeValToRGB'); r2.color_ramp.elements[0].position = .30; r2.color_ramp.elements[1].position = .38
    r2.color_ramp.elements[0].color = hexc('#2E2C29'); r2.color_ramp.elements[1].color = hexc(P['birch']); vnt.links.new(v2.outputs['Distance'], r2.inputs['Fac']); vnt.links.new(r2.outputs['Color'], vb.inputs['Base Color'])
    vb.inputs['Roughness'].default_value = .85; vb.inputs['Sheen Weight'].default_value = .35; b2 = vnt.nodes.new('ShaderNodeBump'); b2.inputs['Strength'].default_value = .6; b2.inputs['Distance'].default_value = .001
    vnt.links.new(r2.outputs['Color'], b2.inputs['Height']); vnt.links.new(b2.outputs['Normal'], vb.inputs['Normal']); M['vent'] = vm_
    for mn in ('oatmeal knit',):
        for nd in bpy.data.materials[mn].node_tree.nodes:
            if nd.type == 'BUMP': nd.inputs['Strength'].default_value = 0.7

    def shellpart(name, r_in, r_out, mat, a0=0.0, a1=2 * math.pi, u0=0.0, u1=1.0, nu=90, na=128, lip=0.0):
        """a thick-walled sleeve (or an arc of one) along +X from u0 to u1 of the forearm; radii are functions of u.
        Rounded ends: a half-round lip joins inner and outer walls."""
        us = np.linspace(u0, u1, nu); closed = (a1 - a0) >= 2 * math.pi - 1e-6
        angs = np.linspace(a0, a1, na, endpoint=not closed)
        verts = []; faces = []; A = len(angs)
        def ring(u, r):
            return [(u * FL, r * math.cos(a), r * math.sin(a)) for a in angs]
        # wall rings: outer from u0->u1, rounded end, inner from u1->u0, rounded end
        prof = []
        e = 6
        for u in us: prof.append((u, r_out(u)))
        for k in range(1, e):
            th = math.pi * k / e; uc = us[-1]; rm = (r_out(uc) + r_in(uc)) / 2; hw = (r_out(uc) - r_in(uc)) / 2
            prof.append((uc + math.sin(th) * hw / FL * 0.9, rm + math.cos(th) * hw))
        for u in us[::-1]: prof.append((u, r_in(u)))
        for k in range(1, e):
            th = math.pi * k / e; uc = us[0]; rm = (r_out(uc) + r_in(uc)) / 2; hw = (r_out(uc) - r_in(uc)) / 2
            prof.append((uc - math.sin(th) * hw / FL * 0.9, rm - math.cos(th) * hw))
        Pn = len(prof)
        for (u, r) in prof: verts += ring(u, r)
        for i in range(Pn):
            i2 = (i + 1) % Pn
            for j in range(A if closed else A - 1):
                j2 = (j + 1) % A
                faces.append((i * A + j, i * A + j2, i2 * A + j2, i2 * A + j))
        if not closed:   # close the two long side edges of an arc
            for side in (0, A - 1):
                c = [i * A + side for i in range(Pn)]
                cen = np.mean([verts[k] for k in c], axis=0); verts.append(tuple(cen)); ci = len(verts) - 1
                for i in range(Pn):
                    a, b = c[i], c[(i + 1) % Pn]
                    faces.append((ci, b, a) if side == 0 else (ci, a, b))
        ob = build(name, np.array(verts), faces, [0] * len(faces), [M[mat] if isinstance(mat, str) else mat])
        return ob

    ro = lambda u: rof(u)
    parts = {}
    # 01 SNAP SHELL: two half shells (split on the side plane, 0.8 mm gap), 2 mm wall, four moulded snap posts
    r_sh_o = lambda u: ro(u) - KN - MS; r_sh_i = lambda u: ro(u) - KN - MS - SH
    g = 0.0008
    sh = []
    for k, (a0, a1) in enumerate(((0 + g / 0.04, math.pi - g / 0.04), (math.pi + g / 0.04, 2 * math.pi - g / 0.04))):
        sh.append(shellpart('shell%d' % k, r_sh_i, r_sh_o, 'shell', a0, a1, 0.02, 0.98, nu=70, na=80))
    for u in (0.08, 0.92):
        for a in (0.5 * math.pi + 0.0, 1.5 * math.pi):
            r = r_sh_o(u)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0042, segments=32, ring_count=16, location=(u * FL, r * math.cos(a), r * math.sin(a)))
            s = bpy.context.object; s.scale = (1, 1, 0.75) if False else (1, 1, 1); s.data.materials.append(M['champ']); bpy.ops.object.shade_smooth(); sh.append(s)
    parts['shell'] = sh
    # 02 SPACER MESH: one die-cut sheet rolled to a tube, 6 mm
    parts['mesh'] = [shellpart('mesh', lambda u: ro(u) - KN - MS, lambda u: ro(u) - KN, 'vent', 0.0, 2 * math.pi, 0.04, 0.96, nu=70, na=128)]
    # 03 KNIT SLEEVE: oatmeal jersey tube, 2 mm, bound at both ends in champagne, a window on the inner face for the grip
    GA0, GA1 = math.radians(200), math.radians(340)          # the grip arc: under and inside of the forearm
    GU0, GU1 = 0.16, 0.86
    kn = shellpart('knit', lambda u: ro(u) - KN, ro, 'oat', 0.0, 2 * math.pi, 0.0, 1.0, nu=110, na=160)
    parts['knit'] = [kn]
    for u in (0.0, 1.0):
        parts['knit'].append(torus('bind%d' % int(u), (u * FL + (0.002 if u == 0 else -0.002), 0, 0), (1, 0, 0), ro(u) - 0.001, 0.0028, 'champ', n=128, m=16))
    # 04 GRIP PATCH: seed knit + silicone dots, the inner arc, 1.5 mm, joined to the sleeve with a flat seam
    parts['grip'] = [shellpart('grip', lambda u: ro(u) - 0.0002, lambda u: ro(u) + 0.0013, 'grip', GA0, GA1, GU0, GU1, nu=80, na=70)]

    # surface patterns in sleeve coordinates (along the axis, around the arc): 3D object-space patterns cut by a
    # tube draw contour rings (wood grain) and patchy dot rows, which read as moire at page size
    AXZ0 = rof(0) + 0.0016
    def cylco(nt):
        tc_ = nt.nodes.new('ShaderNodeTexCoord'); sp_ = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc_.outputs['Object'], sp_.inputs[0])
        dz = nt.nodes.new('ShaderNodeMath'); dz.operation = 'SUBTRACT'; dz.inputs[1].default_value = AXZ0; nt.links.new(sp_.outputs['Z'], dz.inputs[0])
        at = nt.nodes.new('ShaderNodeMath'); at.operation = 'ARCTAN2'; nt.links.new(dz.outputs[0], at.inputs[0]); nt.links.new(sp_.outputs['Y'], at.inputs[1])
        ml = nt.nodes.new('ShaderNodeMath'); ml.operation = 'MULTIPLY'; ml.inputs[1].default_value = 0.043; nt.links.new(at.outputs[0], ml.inputs[0])
        cb = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(sp_.outputs['X'], cb.inputs[0]); nt.links.new(ml.outputs[0], cb.inputs[1]); return cb.outputs[0]
    for mat_ in (M['oat'], M['vent'], M['grip']):
        nt = mat_.node_tree; cv = cylco(nt)
        for lk in list(nt.links):
            if lk.from_node.type in ('MAPPING', 'TEX_COORD') and lk.to_node.type in ('TEX_NOISE', 'TEX_WAVE', 'TEX_VORONOI') and lk.from_socket != cv:
                to = lk.to_socket; nt.links.remove(lk); nt.links.new(cv, to)
        for nd in nt.nodes:
            if nd.type == 'TEX_WAVE' and nd.bands_direction == 'Z': nd.bands_direction = 'Y'
    # lay out: one axis (X), the four parts pulled off along it in the order they come apart, coaxial with the
    # forearm; the axis sits at the sleeve's own height so the outer parts touch the floor and the inner ones hover
    # a few mm, then the whole line is turned on the floor so it recedes from the camera.
    order = [('shell', 'SNAP SHELL'), ('mesh', 'SPACER MESH'), ('knit', 'KNIT SLEEVE'), ('grip', 'GRIP PATCH')]
    D = float(os.environ.get('STEP', '1.12')) * FL
    from mathutils import Matrix
    rotx = math.radians(float(os.environ.get('ROTX', '-110')))
    AXZ = rof(0) + 0.0016
    labels = []
    for i, (key, nm) in enumerate(order):
        for ob in parts[key]:
            ob.data.transform(Matrix.Translation(Vector(ob.location)) @ Matrix.Rotation(rotx, 4, 'X')); ob.location = (0, 0, 0)
            ob.data.transform(Matrix.Translation((i * D - 1.5 * D - FL / 2, 0, AXZ)))
        labels.append((key, nm))
    piv = bpy.data.objects.new('line', None); bpy.context.collection.objects.link(piv)
    for ob in [o for k in parts for o in parts[k]]: ob.parent = piv
    piv.rotation_euler[2] = math.radians(float(os.environ.get('ROTZ', '-18')))
    # floor + sweep: dark graded sweep, matte (no specular), so contact shadows read
    sw = cyc('#2B2926'); sw.scale = (0.25, 0.25, 0.25)
    swb = sw.data.materials[0].node_tree.nodes['Principled BSDF']; swb.inputs['Specular IOR Level'].default_value = 0.0; swb.inputs['Roughness'].default_value = 1.0
    world('#1A1918', float(os.environ.get('AMB', '0.06')))
    KEY = float(os.environ.get('KEY', '0.35'))
    rc = bpy.data.collections.new('sleeve'); sc.collection.children.link(rc)
    for ob in [o for k in parts for o in parts[k]]:
        for c in ob.users_collection: c.objects.unlink(ob)
        rc.objects.link(ob)
    area('key', tuple(float(v) for v in os.environ.get('KEYP', '-0.85,-0.3,0.5').split(',')), (0, 0, 0.03), 0.6, 110 * KEY, '#FFF1E0')
    area('fill', (0.7, -0.6, 0.25), (0, 0, 0.03), 0.8, 7 * KEY, '#EEF2FF')
    r1 = area('rim', (0.25, 0.55, 0.32), (0, 0, 0.04), 0.12, 70 * KEY, '#FFE3C6', sy=1.2); r1.light_linking.receiver_collection = rc
    area('wall', (0, 0.25, 0.6), (0, 0.45, 0.05), 0.5, 10 * KEY, '#FFD9BF')
    CAMP = tuple(float(v) for v in os.environ.get('CAM', '0.05,-0.62,0.34').split(','))
    LOOK = tuple(float(v) for v in os.environ.get('LOOK', '0,0,0.035').split(','))
    c = cam(CAMP, LOOK, float(os.environ.get('LENS', '50')))
    sc.view_settings.exposure = float(os.environ.get('EXPO', '0.0'))
    bpy.context.view_layer.update()
    labs = []
    for i, (key, nm) in enumerate(labels):
        obs = parts[key]; ws = [ob.matrix_world @ v.co for ob in obs for v in ob.data.vertices]
        cx = sum(w.x for w in ws) / len(ws); cy = sum(w.y for w in ws) / len(ws); zt = max(w.z for w in ws)
        p = world_to_camera_view(sc, c, Vector((cx, cy, zt + 0.004)))
        labs.append(dict(i=i + 1, key=key, x=round(p.x * 100, 2), y=round((1 - p.y) * 100, 2)))
    json.dump(dict(labels=labs, info=info), open(OUT + '.json', 'w')); print('LABELS', labs)

if SHOT == 'hero':
    pass
if os.environ.get('SUNONLY'):
    for o in list(sc.objects):
        if o.type=='LIGHT' and o.name!='sun': bpy.data.objects.remove(o)
    sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value=0
    bpy.data.objects['outside'].hide_render=True
if os.environ.get('RAYDBG'):
    print([(o.name,o.data.type,o.data.energy,tuple(round(x,2) for x in o.location)) for o in sc.objects if o.type=='LIGHT'])
    dg = bpy.context.evaluated_depsgraph_get(); sunob = bpy.data.objects.get('sun')
    dl = sunob.matrix_world.to_quaternion() @ Vector((0, 0, -1)); print('sun dir', dl)
    for pt in [(0.3, -0.5, 0.01), (0.2, 0.0, 1.0), (-0.5, 0.5, 0.01)]:
        hit = sc.ray_cast(dg, Vector(pt) + Vector((0,0,0.02)), -dl)
        print(pt, hit[0], hit[4].name if hit[0] else None)
    raise SystemExit
if os.environ.get('PDBG'):
    for ob in sc.objects:
        if ob.name.startswith(('thigh_pad', 'chest_yoke')): print('OBJ', ob.name, len(ob.data.vertices), [m.name for m in ob.data.materials], ob.hide_render, tuple(round(v,3) for v in ob.dimensions))
    raise SystemExit
if os.environ.get('HANDNOSHADOW'):   # test: hands cast no shadow (is a thigh mark the hand's shadow?)
    for ob in sc.objects:
        if ob.type == 'MESH' and any(k in ob.name for k in os.environ['HANDNOSHADOW'].split(',')): ob.visible_shadow = False
if os.environ.get('BORDER'):         # test crop: "x0,x1,y0,y1" in 0..1, y from the bottom
    b_ = [float(v) for v in os.environ['BORDER'].split(',')]
    sc.render.use_border = True; sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = b_
os.makedirs(os.path.dirname(OUT) or '.', exist_ok=True)
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print('DONE', OUT)
