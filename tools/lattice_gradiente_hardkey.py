"""LATTICE TEXTILES · 07 LATTICE GRADIENTE, hard-key relight (b163, Dec 28 2026). Tigre Studio.
Retry of b158 (its script is on branch wip/b158-lattice-gradiente): same reader and mesh build from Henry's
TIGRE_LAB_07_LATTICE_GRADIENTE.3dm (Drive, read only): 3,456 struts drawn round on their own axes with node balls,
base given a 1.2 mm solidify; nothing redesigned. New here: env overrides OX1/OX2/SG2/SBASE/LSPEC, and KEYFLOOR=2,
which adds a floor key at the same spot as each sample key, linked to the sweep only, with a fixed gain (FGAIN), so the
lattice casts its own shadow pattern on the floor at the same floor brightness in every colourway.
Shipped env (bpy 5.3.1): OVER=0 FLOOR=#262422 RIM=.02 RX=-.3 RZ=.12 KS=40 GLOW=2.6 KX=.55 KY=-.22 KZ=.16 KSZ=.05 KEY=4
KGAIN=SIGNAL:.17,GLACIER:.06,OXIDE:.42 FGAIN=.4 LSPEC=0 RS=.9 RG=1.0 RO=.9 GTHIN=#DCE0E3 GBASE=#56616B OXCOAT=0
OX1=#4A0F18 SG2=#F5A300 FILL=.6 WORLD=.01 KEYFLOOR=2 EXPO=-.3. Check-1 lesson: spec 0 and rough .9 on every strut (grazing
Fresnel made graphite and white struts read as chrome); lower key gains so orange/yellow never sit at R=255 (read as glow).
Cards: SPP=40 ONLY=<way> AZ=-38 EL=40 DIST=.72 W=1728 H=1308 (2x, so each strut shows a lit top and a shaded side at 100%).
Row: three frames from the mirrored camera (SPP=64 ONLY=<way> AZ=38 EL=38 DIST=.70 KX=-.55 RX=.3 W=848 H=654), joined with
8 px ink gaps. Post: soft highlight knee 224 -> max 244, webp q88 (lattice-textiles/img/r07_v3*.webp).
usage: python3 tools/lattice_gradiente_hardkey.py LAB07.3dm OUT.png
"""
import sys, os, math
import numpy as np, bpy, rhino3dm, bmesh, mathutils
from scipy.spatial import cKDTree
SRC, OUT = sys.argv[1], sys.argv[2]
E = os.environ.get
W = int(E('W', 2560)); H = int(E('H', 654)); SPP = int(E('SPP', 96)); S = .001
m3 = rhino3dm.File3dm.Read(SRC); STR = []; BASE = None
for ob in m3.Objects:
    g = ob.Geometry
    if type(g).__name__ != 'Mesh': continue
    v = np.array([[p.X, p.Y, p.Z] for p in g.Vertices])
    if len(v) != 14:
        Fc = [(f[0], f[1], f[2]) if f[2] == f[3] else (f[0], f[1], f[2], f[3]) for f in (g.Faces[k] for k in range(len(g.Faces)))]
        BASE = (v, Fc); continue
    c = v.mean(0); _, _, vt = np.linalg.svd(v - c); ax = vt[0]; t = (v - c) @ ax
    r = np.linalg.norm((v - c) - np.outer(t, ax), axis=1); e = v[r < 1e-3]
    STR.append(np.r_[e[0], e[1], r.max() * math.sqrt(3 * math.sqrt(3) / (2 * math.pi))])
STR = np.array(STR); print('struts', len(STR), 'radius', STR[:, 6].min(), STR[:, 6].max())
P = np.round(np.vstack([STR[:, :3], STR[:, 3:6]]), 3); NODES, inv = np.unique(P, axis=0, return_inverse=True)
NR = np.zeros(len(NODES)); np.maximum.at(NR, inv, np.r_[STR[:, 6], STR[:, 6]])
MID = (STR[:, :3] + STR[:, 3:6]) / 2; TREE = cKDTree(MID); GS = float(E('GS', 5.0))
R0, R1 = STR[:, 6].min(), STR[:, 6].max()
def grade(X):
    d, i = TREE.query(X, k=24); w = np.exp(-(d / GS) ** 2); rr = (w * STR[i, 6]).sum(1) / w.sum(1)
    return np.clip((rr - R0) / (R1 - R0), 0, 1)
ALLV = np.vstack([BASE[0], STR[:, :3], STR[:, 3:6]])
CEN = np.array([(ALLV[:, 0].min() + ALLV[:, 0].max()) / 2, (ALLV[:, 1].min() + ALLV[:, 1].max()) / 2, ALLV[:, 2].min()])
def lin(h):
    c = np.array([int(h[i:i+2], 16)/255 for i in (1, 3, 5)]); return np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)
WAYS = {  # chip1 (mid), chip2 (thickest), chip3 (thin struts), chip4 (base), rough, spec, coat
    'SIGNAL': ('#FF5A1F', E('SG2', '#FFB000'), '#2E2E32', E('SBASE', '#121214'), float(E('RS', .5)), .3, 0.0),
    'GLACIER': ('#E9EDF0', '#8FD3EE', E('GTHIN', '#56616B'), E('GBASE', '#1B2127'), float(E('RG', .85)), float(E('GSPEC', .1)), 0.0),
    'OXIDE': (E('OX1', '#7B1E2C'), E('OX2', '#C58C4B'), '#3B3431', '#15100E', float(E('RO', .58)), float(E('OSPEC', .4)), float(E('OXCOAT', .08))),
}
def ramp(t, way):
    c1, c2, c3 = (lin(h) for h in way[:3]); MIDT = float(E('MIDT', .4))
    a = np.clip(t / MIDT, 0, 1)[:, None]; b = np.clip((t - MIDT) / (1 - MIDT), 0, 1)[:, None]
    s = lambda x: x * x * (3 - 2 * x)
    return np.where(t[:, None] < MIDT, c3 * (1 - s(a)) + c1 * s(a), c1 * (1 - s(b)) + c2 * s(b))
# one lattice mesh (struts + node balls) built once in mm, reused per colourway
NS = int(E('NSIDE', 16)); ang = np.linspace(0, 2 * math.pi, NS, endpoint=False)
LV = []; LF = []; off = 0
for s in STR:
    a, b, r = s[:3], s[3:6], s[6]; ax = b - a; ax /= np.linalg.norm(ax)
    u = np.cross(ax, [0, 0, 1.0] if abs(ax[2]) < .9 else [1.0, 0, 0]); u /= np.linalg.norm(u); w = np.cross(ax, u)
    ring = np.cos(ang)[:, None] * u + np.sin(ang)[:, None] * w
    LV.append(np.vstack([a + r * ring, b + r * ring]))
    LF += [(off + k, off + (k + 1) % NS, off + NS + (k + 1) % NS, off + NS + k) for k in range(NS)]; off += 2 * NS
bm0 = bmesh.new(); bmesh.ops.create_icosphere(bm0, subdivisions=2, radius=1.0)
IV = np.array([v.co[:] for v in bm0.verts]); IF = [tuple(v.index for v in f.verts) for f in bm0.faces]; bm0.free()
for c, r in zip(NODES, NR):
    LV.append(c + float(E('NODEK', 1.0)) * r * IV); LF += [tuple(off + i for i in f) for f in IF]; off += len(IV)
LV = np.vstack(LV); LT = grade(LV); print('lattice verts', len(LV))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def mat(name, rough, spec=.4, coat=0.0, hexc=None, grad=None, grain=0.0, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = spec
    b.inputs['Metallic'].default_value = metal
    if 'Sheen Weight' in b.inputs: b.inputs['Sheen Weight'].default_value = 0.0
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .25
    if hexc: b.inputs['Base Color'].default_value = list(lin(hexc)) + [1]
    if grad:
        at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'GEOMETRY'; at.attribute_name = 'grade'
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        mx.inputs[6].default_value = list(lin(grad[0])) + [1]; mx.inputs[7].default_value = list(lin(grad[1])) + [1]
        nt.links.new(at.outputs['Fac'], mx.inputs[0]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    if grain:
        tc = nt.nodes.new('ShaderNodeTexCoord'); no = nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 1400
        nt.links.new(tc.outputs['Object'], no.inputs['Vector']); bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = grain
        bp.inputs['Distance'].default_value = .0001; nt.links.new(no.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
def mk(nm, V, Fc, x0, mt, smooth=True):
    me = bpy.data.meshes.new(nm); me.from_pydata(((V - CEN) * S).tolist(), [], Fc); me.update()
    o = bpy.data.objects.new(nm, me); sc.collection.objects.link(o); o.location = (x0, 0, 0); me.materials.append(mt)
    for p in me.polygons: p.use_smooth = smooth
    return o, me
def panel(name, x0):
    way = WAYS[name]; c1, c2, c3, c4, rl, sl, coat = way; sl = float(E('LSPEC', sl))
    mb = mat('b_' + name, float(E('BR', .55)), .3, hexc=c4, grain=.1)
    ml = bpy.data.materials.new('l_' + name); ml.use_nodes = True; nt = ml.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rl; b.inputs['Specular IOR Level'].default_value = sl
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .25
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'GEOMETRY'; at.attribute_name = 'col'
    nt.links.new(at.outputs['Color'], b.inputs['Base Color'])
    obs = []
    V, Fc = BASE; o, me = mk(name + '_base', V, Fc, x0, mb)
    so = o.modifiers.new('sol', 'SOLIDIFY'); so.thickness = float(E('BTH', .0012)); so.offset = -1; so.use_even_offset = True
    obs.append(o)
    o, me = mk(name + '_lattice', LV, LF, x0, ml)
    col = ramp(LT, way).astype(np.float32); at2 = me.attributes.new('col', 'FLOAT_COLOR', 'POINT')
    at2.data.foreach_set('color', np.c_[col, np.ones(len(col), np.float32)].ravel())
    obs.append(o)
    return obs
DX = float(E('DX', .27)); ONLY = E('ONLY', ''); ALL = ['SIGNAL', 'GLACIER', 'OXIDE']
NAMES = [ONLY] if ONLY else ALL
parts = {}
for i, nm in enumerate(ALL):
    if nm in NAMES: parts[nm] = panel(nm, 0.0 if ONLY else (i - 1) * DX)
# sweep
bm = bmesh.new(); prof = []; CV = float(E('CV', .6))
for t in np.linspace(0, 1, 120):
    if t < .5: prof.append((-1.2 + t / .5 * 1.6, 0))
    else:
        a = (t - .5) / .5 * math.pi / 2; prof.append((.4 + CV * math.sin(a), CV * (1 - math.cos(a))))
prof += [(.4 + CV, CV + k * .15) for k in range(1, 6)]
rows = [[bm.verts.new((x, y, z - .00005)) for y, z in prof] for x in (-1.6, 1.6)]
for k in range(len(prof) - 1): bm.faces.new((rows[0][k], rows[1][k], rows[1][k+1], rows[0][k+1]))
me = bpy.data.meshes.new('sweep'); bm.to_mesh(me); sw = bpy.data.objects.new('sweep', me); sc.collection.objects.link(sw)
for p in me.polygons: p.use_smooth = True
ms = bpy.data.materials.new('sweep'); ms.use_nodes = True; nt = ms.node_tree; b = nt.nodes['Principled BSDF']
b.inputs['Roughness'].default_value = float(E('FR', .9)); b.inputs['Specular IOR Level'].default_value = float(E('FSPEC', .05))
ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = float(E('AOD', .015)); ao.samples = 16
ao.inputs['Color'].default_value = list(lin(E('FLOOR', '#2C2B29'))) + [1]
pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = float(E('AOP', 2.5)); nt.links.new(ao.outputs['AO'], pw.inputs[0])
mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
nt.links.new(ao.outputs['Color'], mx.inputs[6]); nt.links.new(pw.outputs['Value'], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
me.materials.append(ms)
def area(name, loc, target, energy, size, spread=180, col=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy; ld.size = size; ld.spread = math.radians(spread); ld.color = col
    if E('SHAPE'): ld.shape = 'DISK'
    ob = bpy.data.objects.new(name, ld); sc.collection.objects.link(ob); ob.location = loc
    ob.rotation_euler = mathutils.Vector(np.array(target) - np.array(loc)).to_track_quat('-Z', 'Y').to_euler(); return ob
# this bpy (5.3) reads area energy ~25x hotter than the b147 build: values retuned
KE = float(E('KEY', 1.2)); KGAIN = {k: float(v) for k, v in (t.split(':') for t in E('KGAIN', 'GLACIER:.5,OXIDE:.9').split(','))}
FI = float(E('FILL', 2)); RI = float(E('RIM', .8)); GL = float(E('GLOW', 5))
for i, nm in enumerate(ALL):
    if nm not in NAMES: continue
    x = 0.0 if ONLY else (i - 1) * DX
    k = area('key' + nm, (x + float(E('KX', .32)), float(E('KY', -.22)), float(E('KZ', .26))), (x, 0, .004),
             KE * KGAIN.get(nm, 1.0), float(E('KSZ', .22)), float(E('KS', 45)), (1, .97, .93))
    r = area('rim' + nm, (x + float(E('RX', -.12)), .40, float(E('RZ', .07))), (x, 0, .004), RI, .14, 60, (.93, .96, 1))
    cc = bpy.data.collections.new('only_' + nm); [cc.objects.link(o) for o in parts[nm]]
    rc = bpy.data.collections.new('key_' + nm); [rc.objects.link(o) for o in parts[nm]]
    if E('KEYFLOOR', '1') == '1': rc.objects.link(sw)
    if E('KEYFLOOR', '1') == '2':
        fk = area('fkey' + nm, k.location[:], (x, 0, .004), KE * float(E('FGAIN', .3)), float(E('KSZ', .22)), float(E('KS', 45)), (1, .97, .93))
        fc = bpy.data.collections.new('fk_' + nm); fc.objects.link(sw); fk.light_linking.receiver_collection = fc
    k.light_linking.receiver_collection = rc; r.light_linking.receiver_collection = cc
area('fill', (-.7, -1.0, .3), (0, 0, .01), FI * 3, 1.2)
area('over', (.05, .0, .6), (0, .05, 0), float(E('OVER', .3)), .6)
for i in range(1 if ONLY else 3):
    x = (0.0 if ONLY else (i - 1) * DX) - .08; gl = area('glow%d' % i, (x, .25, .55), (x, .9, .1), GL, .6)
    gc = bpy.data.collections.new('glow%d' % i); gc.objects.link(sw); gl.light_linking.receiver_collection = gc
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs['Strength'].default_value = float(E('WORLD', .02))
cd = bpy.data.cameras.new('cam'); cd.lens = float(E('LENS', 85)); cd.sensor_width = 36; cd.clip_start = .01
cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
EL = math.radians(float(E('EL', 24))); DIST = float(E('DIST', 1.95)); AZ = math.radians(float(E('AZ', 0)))
tgt = mathutils.Vector((0, float(E('TY', 0)), float(E('TGTZ', .004))))
cam.location = tgt + mathutils.Vector((DIST * math.cos(EL) * math.sin(AZ), -DIST * math.cos(EL) * math.cos(AZ), DIST * math.sin(EL)))
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(E('EXPO', 0))
sc.cycles.max_bounces = 6; sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
print('wrote', OUT)
