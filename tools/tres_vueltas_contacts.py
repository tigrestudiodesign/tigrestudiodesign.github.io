# TRES VUELTAS - contact details (Dec 30 2026): where the pieces touch the floor and the glass.
# Builds the three pieces with Henry's fase4_final.py builders (cloth/mesh read from TRES-VUELTAS.3dm, as in
# tools/tres_vueltas_light.py), then adds the contact parts and renders close-ups in the same product light:
#   glide  - three moulded TPE glides clipped on the chair's base loop (pieces lifted 2.8 mm onto them)
#   bumper - three clear silicone bumpers between the steel top ring and the glass (glass lifted onto them)
#   cap    - moulded TPE end cap on the lamp's open floor end, plus two glides on the lamp's base loop
# 1 unit = 100 mm. Run: /usr/bin/python3.11 tools/tres_vueltas_contacts.py -- view=glide out=/tmp/x.png s=64 res=.5
import bpy, bmesh, math, sys
from mathutils import Vector as V, Euler
sys.path.insert(0, '/home/claude/tigrestudiodesign.github.io/tres-vueltas/files')
import rhino3dm, fase4_final as F
from vuelta_base import mat, lin
ARGS = dict(a.split('=') for a in sys.argv[sys.argv.index('--') + 1:]) if '--' in sys.argv else {}
VIEW = ARGS.get('view', 'glide'); OUT = ARGS.get('out', '/tmp/tvc/%s.png' % VIEW)
SAMPLES = int(ARGS.get('s', 64)); RES = float(ARGS.get('res', .5)); K = float(ARGS.get('k', 1.))
M3 = rhino3dm.File3dm.Read('/home/claude/tigrestudiodesign.github.io/tres-vueltas/files/TRES-VUELTAS.3dm')
LY = {l.Index: l.FullPath for l in M3.Layers}
def malla3dm(capa):
    g = next(o.Geometry for o in M3.Objects if LY[o.Attributes.LayerIndex] == capa)
    return [(g.Vertices[i].X / 100, g.Vertices[i].Y / 100, g.Vertices[i].Z / 100) for i in range(len(g.Vertices))]
TELAS = {'silla_vacia.obj': malla3dm('SILLA::TELA SIMULADA'), 'lampara.obj': [(x - 13.3, y, z - 8.6) for x, y, z in malla3dm('LAMPARA::MALLA SIMULADA')]}
F.leer = lambda f, U, V_: TELAS[f]
def tejer(sc_, n, sup, hu, hv, gro, onda, mu, mv, cerrada=0):
    t, ids = F.red_tejer(); me_ = bpy.data.meshes.new(n); o = bpy.data.objects.new(n, me_); sc_.collection.objects.link(o)
    m = o.modifiers.new('TEJER', 'NODES'); m.node_group = t
    for k, v_ in (('Superficie', sup), ('Hilos U', hu), ('Hilos V', hv), ('Grosor', gro), ('Onda', onda), ('Cerrada', cerrada), ('Material U', mu), ('Material V', mv)): m[ids[k]] = v_
    return o
F.tejer = tejer

TR = .14            # tube radius (28 mm bent steel tube)
LIFT = .028         # glide pad under the tube: 2.8 mm
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
M = F.mats()
TPE = mat('TPE NARANJA MATE', 'FF6318', .62)                       # moulded TPE, matte, Tigre orange
SIL = mat('SILICONA CLARA', 'EEF1EA', .34, trans=.65)                # clear silicone, frosted
b = next(x for x in SIL.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); b.inputs['IOR'].default_value = 1.41

def frame(C, i):
    a, c = C[max(i - 1, 0)], C[min(i + 1, len(C) - 1)]; T = (c - a).normalized()
    N1 = T.cross(V((0, 0, 1)))
    if N1.length < 1e-4: N1 = T.cross(V((1, 0, 0)))
    N1.normalize(); N2 = N1.cross(T).normalized(); return T, N1, N2

def resample(C, n):
    L = [0.]
    for i in range(1, len(C)): L.append(L[-1] + (C[i] - C[i - 1]).length)
    out = []
    for k in range(n):
        s = L[-1] * k / (n - 1); j = max(1, min(len(C) - 1, next((q for q in range(1, len(C)) if L[q] >= s), len(C) - 1)))
        t = (s - L[j - 1]) / max(L[j] - L[j - 1], 1e-9); out.append(C[j - 1].lerp(C[j], t))
    return out, L[-1]

def sleeve(col, name, C, rmax=.172, flat=.168, ramp=.05, cap_end=False, m=TPE, seg=64, n=48):
    'moulded sleeve over a bent tube: soft lead-in at each end (a seam line on the tube), flat pad underneath; cap_end closes the last end with a filleted face'
    C, Ltot = resample([V(p) for p in C], n); rings = []
    for i, c in enumerate(C):
        s = Ltot * i / (n - 1); e = min(s, Ltot - s) if not cap_end else s
        q = min(e / ramp, 1.); q = q * q * (3 - 2 * q); r = TR + .002 + (rmax - TR - .002) * q
        T, N1, N2 = frame(C, i); ring = []
        for k in range(seg):
            th = 2 * math.pi * k / seg; p = c + r * (math.cos(th) * N1 + math.sin(th) * N2)
            if p.z < c.z - flat: p.z = c.z - flat
            ring.append(p)
        rings.append(ring)
    if cap_end:                                   # filleted end face (4 mm fillet), then a slightly domed centre
        c = C[-1]; T, N1, N2 = frame(C, len(C) - 1); fr = .04
        for j in range(1, 7):
            a = math.pi / 2 * j / 6; r = rmax - fr + fr * math.cos(a); dz = fr * math.sin(a); ring = []
            for k in range(seg):
                th = 2 * math.pi * k / seg; p = c + T * dz + r * (math.cos(th) * N1 + math.sin(th) * N2)
                if p.z < c.z - flat: p.z = c.z - flat
                ring.append(p)
            rings.append(ring)
    v = [p for ring in rings for p in ring]; f = []
    for i in range(len(rings) - 1):
        for k in range(seg): f.append((i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k))
    if cap_end:
        v.append(C[-1] + frame(C, len(C) - 1)[0] * .048); ci = len(v) - 1; base = (len(rings) - 1) * seg
        for k in range(seg): f.append((base + k, base + (k + 1) % seg, ci))
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v], [], f)
    for p in me.polygons: p.use_smooth = True
    me.materials.append(m); o = bpy.data.objects.new(name, me); col.objects.link(o)
    sd = o.modifiers.new('SUAVE', 'SUBSURF'); sd.levels = sd.render_levels = 1
    return o

def glide(col, name, C, length_n=120, seg=96, m=TPE):
    '''shaped clip-on glide (Dec 30 2026, b218): teardrop section - 2 mm wall over the top of the tube, full under it and
    cut flat as a floor skid (about 16 mm wide); a lengthwise parting line at each side (two-half mould); two grip ribs
    across the top; tapered lead-ins that close onto the tube at both ends. Targets, not a sampled part.'''
    C, Ltot = resample([V(p) for p in C], length_n); rings = []
    RAMP = .07; SKID = .168
    ribs = (.30, .70); RIBW = .022; RIBH = .007
    for i, c in enumerate(C):
        s = Ltot * i / (length_n - 1); e = min(s, Ltot - s); fpos = s / Ltot
        q = min(e / RAMP, 1.); q = q * q * (3 - 2 * q)
        T, N1, N2 = frame(C, i); ring = []
        rib = max(0., 1 - abs(fpos - ribs[0]) * Ltot / RIBW * 2) + max(0., 1 - abs(fpos - ribs[1]) * Ltot / RIBW * 2)
        rib = min(rib, 1.); rib = rib * rib * (3 - 2 * rib)
        for k in range(seg):
            th = 2 * math.pi * k / seg; sn, cn = math.sin(th), math.cos(th)
            lo = max(0., -sn) ** .8
            ru = .160 + .046 * lo; rv = .160 + .034 * lo
            top = max(0., sn - .25) / .75
            ru += RIBH * rib * top; rv += RIBH * rib * top
            pl = max(0., 1 - abs(sn) / .045)                     # parting line groove at the two sides
            ru -= .0035 * pl * q
            ru = TR + .002 + (ru - TR - .002) * q; rv = TR + .002 + (rv - TR - .002) * q
            p = c + ru * cn * N1 + rv * sn * N2
            if p.z < c.z - SKID: p.z = c.z - SKID
            ring.append(p)
        rings.append(ring)
    v = [p for ring in rings for p in ring]; f = []
    for i in range(len(rings) - 1):
        for k in range(seg): f.append((i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k))
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v], [], f)
    for p in me.polygons: p.use_smooth = True
    me.materials.append(m); o = bpy.data.objects.new(name, me); col.objects.link(o)
    sd = o.modifiers.new('SUAVE', 'SUBSURF'); sd.levels = sd.render_levels = 1
    return o

def window(P, i0, length):
    'points of polyline P from index i0 along about length units (both directions half)'
    P = [V(p) for p in P]; out = [P[i0]]; a = i0; s = 0
    while s < length / 2 and a > 0: s += (P[a] - P[a - 1]).length; a -= 1; out.insert(0, P[a])
    b_ = i0; s = 0
    while s < length / 2 and b_ < len(P) - 1: s += (P[b_ + 1] - P[b_]).length; b_ += 1; out.append(P[b_])
    return out

# --- chair: base-loop glides
S = F.silla(M); cs = S
LZ = F.lazo(); base = [i for i, p in enumerate(LZ) if abs(p.z - .14) < 1e-4]
for j, fr_ in enumerate((.2, .5, .8)):
    (glide if ARGS.get('old') != '1' else sleeve)(cs, 'SILLA DESLIZADOR %d' % j, window(LZ, base[int(fr_ * (len(base) - 1))], .55))
# --- table: bumpers between top ring and glass, glass lifted onto them
BUMP_A = [math.radians(40 + 120 * j) for j in range(3)]
_lc = F.lazos_curvas
def _lc_gap(c, n, L, r, m):        # the top-ring cord wraps leave a bare-steel gap at each bumper
    if n == 'MESA AMARRE':
        def keep(P):
            ce = sum((V(q) for q in P), V()) / len(P)
            if abs(ce.z - 4.5) > .05: return True
            a = math.atan2(ce.y, ce.x)
            return all(abs((a - b_ + math.pi) % (2 * math.pi) - math.pi) > .07 for b_ in BUMP_A)
        L = [P for P in L if keep(P)]
    return _lc(c, n, L, r, m)
F.lazos_curvas = _lc_gap
T = F.mesa(M); F.lazos_curvas = _lc; tapa = next(o for o in T.objects if o.name.startswith('MESA TAPA'))
ZT = 4.66                                      # pad top = glass underside; glass lifted 4.5 mm onto the pads
tapa.location.z += ZT - 4.615
def saddle(x, y):                              # top surface of the 22 mm ring tube under a point
    d = math.hypot(x, y) - 1.9; return 4.5 + math.sqrt(max(.11 ** 2 - d * d, 0)) - .0015
for j, a in enumerate(BUMP_A):
    cx, cy = 1.9 * math.cos(a), 1.9 * math.sin(a); seg = 64; R = .09; fr = .012
    prof = [(R * k / 6, 'b') for k in range(1, 7)] + [(R, ZT - fr)] + [(R - fr + fr * math.cos(math.pi / 2 * k / 5), ZT - fr + fr * math.sin(math.pi / 2 * k / 5)) for k in range(1, 6)] + [(R * k / 6, ZT) for k in (4, 2)] + [(.002, ZT)]
    v = []; rings = []
    for rr, zz in prof:
        ring = []
        for k in range(seg):
            th = 2 * math.pi * k / seg; ur, ut = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0)); q_ = V((cx, cy, 0)) + ur * (rr * .667 * math.cos(th)) + ut * (rr * math.sin(th)); x, y = q_.x, q_.y   # oval 18 x 12 mm, short axis across the tube
            ring.append((x, y, saddle(x, y) if zz == 'b' else zz))
        rings.append(ring)
    v = [q for ring in rings for q in ring] + [(cx, cy, saddle(cx, cy)), (cx, cy, ZT)]
    f = [(i_ * seg + k, i_ * seg + (k + 1) % seg, (i_ + 1) * seg + (k + 1) % seg, (i_ + 1) * seg + k) for i_ in range(len(rings) - 1) for k in range(seg)]
    nb, nt = len(v) - 2, len(v) - 1; last = (len(rings) - 1) * seg
    f += [((k + 1) % seg, k, nb) for k in range(seg)] + [(last + k, last + (k + 1) % seg, nt) for k in range(seg)]
    me = bpy.data.meshes.new('MESA TOPE %d' % j); me.from_pydata(v, [], f); me.materials.append(SIL)
    for p_ in me.polygons: p_.use_smooth = True
    T.objects.link(bpy.data.objects.new('MESA TOPE %d' % j, me))
# --- lamp: end cap on the open floor end (index 0 of pata) and the hanging top end, two glides on the base loop
LA = F.lampara(M, 0.04, 'LAMPARA DIA'); PT = F.pata()
sleeve(LA, 'LAMPARA TAPON PISO', list(reversed([V(p) for p in PT[:6]])), cap_end=True, ramp=.04, n=24)
sleeve(LA, 'LAMPARA TAPON ARRIBA', [V(p) for p in PT[-4:]], rmax=.162, flat=9, cap_end=True, ramp=.035, n=20)
for j, i0 in enumerate((70, 135)): (glide if ARGS.get('old') != '1' else sleeve)(LA, 'LAMPARA DESLIZADOR %d' % j, window(PT, i0, .55))

sc = bpy.data.scenes.new('CONTACTO ' + VIEW); bpy.context.window.scene = sc
pieces = bpy.data.collections.new('PIEZAS'); sc.collection.children.link(pieces)
def poner(col, p=(0, 0, 0), rz=0):
    e = bpy.data.objects.new('PIEZA ' + col.name, None); e.instance_type = 'COLLECTION'; e.instance_collection = col
    e.location = p; e.rotation_euler = (0, 0, math.radians(rz)); pieces.objects.link(e); return e

def world(p, e):    # instance-space point to world
    return e.matrix_world @ V(p)
if VIEW == 'glide':
    e = poner(S, (0, 0, LIFT)); bpy.context.view_layer.update() if False else None
    g = LZ[base[int(.5 * (len(base) - 1))]]; tgt = V((g.x, g.y, float(ARGS.get('tz', .06)) + LIFT))
    rad = V((g.x, g.y + 1.1, 0)).normalized(); side = V((-rad.y, rad.x, 0)) * float(ARGS.get('sd', .35))
    cam_dir = rad + side + V((0, 0, float(ARGS.get('cz', .3)))); lens, fst, dist = 70, float(ARGS.get('f', 4.0)), float(ARGS.get('d', 3.6))
elif VIEW == 'bumper':
    e = poner(T); a = BUMP_A[0]; tgt = V((1.9 * math.cos(a), 1.9 * math.sin(a), float(ARGS.get('tz', 4.632))))
    sd = float(ARGS.get('sd', .25)); h = V((math.cos(a) + sd * math.sin(a), math.sin(a) - sd * math.cos(a), 0)).normalized()
    C_ = tgt + h * float(ARGS.get('d', 1.2)); C_.z = float(ARGS.get('camz', 4.645)); cam_dir = C_ - tgt; dist = cam_dir.length
    lens, fst = float(ARGS.get('lens', 100)), float(ARGS.get('f', 16))
else:
    e = poner(LA, (0, 0, LIFT)); p0 = V(PT[0]); tgt = V((p0.x, p0.y, .08 + LIFT)) + (V(PT[8]) - p0) * .4
    cam_dir = V((float(ARGS.get('cx', -.85)), float(ARGS.get('cy', -.55)), .3)); lens, fst, dist = 70, 4.0, 3.4
cam_dir.normalize(); CAM = tgt + cam_dir * dist
az = math.atan2(cam_dir.x, -cam_dir.y)

# graded sweep like tools/tres_vueltas_light.py, square to the camera
N = 120; v = []
for i in range(N):
    t = i / (N - 1)
    if t < .5: y, z = -200 + 220 * t / .5, 0
    elif t < .85: a_ = (t - .5) / .35 * math.pi / 2; y, z = 20 + 45 * math.sin(a_), 45 * (1 - math.cos(a_))
    else: y, z = 65, 45 + 90 * (t - .85) / .15
    v += [(-260, y, z), (260, y, z)]
me = bpy.data.meshes.new('FONDO'); me.from_pydata(v, [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(N - 1)])
for p in me.polygons: p.use_smooth = True
fm = mat('FONDO LUZ', ARGS.get('bg', 'D9D3C9'), .92); bb = next(x for x in fm.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
bb.inputs['Specular IOR Level'].default_value = .12
fo = bpy.data.objects.new('FONDO', me); me.materials.append(fm); sc.collection.objects.link(fo)
fo.rotation_euler = (0, 0, az); fo.location = (tgt.x, tgt.y, 0)
sweep_only = bpy.data.collections.new('SOLO FONDO'); sweep_only.objects.link(fo)
def area(n, p, en, s, c, sy=None, link=None, glossy=True, aim=None):
    l = bpy.data.lights.new(n, 'AREA'); l.energy = en * K; l.color = c
    if sy: l.shape = 'RECTANGLE'; l.size = s; l.size_y = sy
    else: l.size = s
    o = bpy.data.objects.new(n, l); R = V(p); R.rotate(Euler((0, 0, az))); R += V((tgt.x, tgt.y, 0))
    A = aim if aim is not None else tgt
    o.location = R; o.rotation_euler = (A - R).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)
    if link: o.light_linking.receiver_collection = link
    o.visible_glossy = glossy; return o
area('KEY', (-16, -8, 15), float(ARGS.get('ke', 9000)), 8, (1, .95, .9), 6)
area('FILL', (15, -12, 5), float(ARGS.get('fe', 700)), 10, (.92, .95, 1))
area('RIM', (9, 14, 13), float(ARGS.get('re', 3200)), 2.5, (1, .95, .88), 14, link=pieces)
area('POOL', (0, 4, 30), float(ARGS.get('pe', 9000)), 22, (1, .97, .93), link=sweep_only, glossy=False, aim=V((tgt.x, tgt.y, 0)) + V((0, 26, 0)).copy())
w = bpy.data.worlds.new('W'); w.use_nodes = True; bg = w.node_tree.nodes['Background']
bg.inputs[0].default_value = lin('E6E1D8'); bg.inputs[1].default_value = float(ARGS.get('wo', .12)); sc.world = w

cam = bpy.data.objects.new('CAMARA', bpy.data.cameras.new('CAMARA')); sc.collection.objects.link(cam); sc.camera = cam
cam.location = CAM; cam.rotation_euler = (tgt - CAM).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
cam.data.dof.use_dof = True; cam.data.dof.focus_distance = dist; cam.data.dof.aperture_fstop = float(ARGS.get('f', fst))
cam.data.clip_start = .05
r = sc.render; r.engine = 'CYCLES'; r.resolution_x = 1600; r.resolution_y = 1200; r.resolution_percentage = int(RES * 100)
sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
sc.cycles.transparent_max_bounces = 16; sc.cycles.transmission_bounces = 16; sc.cycles.max_bounces = 12
sc.view_settings.view_transform = 'Khronos PBR Neutral'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(ARGS.get('ex', -.35))
r.image_settings.file_format = 'PNG'; r.filepath = OUT
bpy.ops.render.render(write_still=True, scene=sc.name); print('WROTE', OUT)
