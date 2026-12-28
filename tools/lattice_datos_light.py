"""LATTICE TEXTILES · 08 DATOS -> TEXTIL in product light (b162, Dec 28 2026). Tigre Studio.
Reads Henry's TIGRE_LAB_08_DATOS_TEXTIL.3dm (Drive, read only): 23 weft yarns (graphite / black, alternating), 60 warp
yarns whose vertex colour is the lap data (speed -> warm orange..yellow, the cool warps are the braking samples; the
wider warps are the data ribs) and the barrel spacer backing (240 x 90 mm). Geometry is used as it is in the file.
Colourways: warm warps grade chip 1 -> mid(chip 1, chip 2) by their speed value, cool warps = chip 2, weft = chip 3 /
chip 4 alternating as in the file, backing = chip 4. Light: the b155/b157 recipe (low close raking key at the
sample's front right, faint rim, wall glow on the sweep only, light linking per sample, dark graded sweep, low-spec
floor with AO contact shadows). Cycles, Standard view transform.
usage: python3 tools/lattice_datos_light.py LAB08.3dm OUT.png   env W H SPP ONLY EL DIST LENS KGAIN ..."""
import sys, os, math
import numpy as np, bpy, rhino3dm, bmesh, mathutils
SRC, OUT = sys.argv[1], sys.argv[2]
E = os.environ.get
W = int(E('W', 2560)); H = int(E('H', 654)); SPP = int(E('SPP', 96)); S = .001
m3 = rhino3dm.File3dm.Read(SRC); L = {'base': [], 'weft': [], 'warp': []}
for ob in m3.Objects:
    g = ob.Geometry
    if type(g).__name__ != 'Mesh': continue
    vc = tuple(g.VertexColors[0])[:3]
    V = np.array([(g.Vertices[k].X, g.Vertices[k].Y, g.Vertices[k].Z) for k in range(len(g.Vertices))])
    nf = len(g.Faces)
    Fc = [(f[0], f[1], f[2]) if f[2] == f[3] else (f[0], f[1], f[2], f[3]) for f in (g.Faces[k] for k in range(nf))]
    span = V.max(0) - V.min(0)
    if span[0] > 200 and span[1] > 60: L['base'].append((V, Fc, 0.0))
    elif span[0] > 200: L['weft'].append((V, Fc, 1.0 if vc == (18, 18, 20) else 0.0))
    else:
        cool = vc[2] > vc[0]
        t = 1.0 if cool else float(np.clip((vc[1] - 90) / (176 - 90), 0, 1))
        L['warp'].append((V, Fc, (cool, t, span[0] > 2.5)))
print('weft', len(L['weft']), 'warp', len(L['warp']), 'ribs', sum(1 for w in L['warp'] if w[2][2]), 'cool', sum(1 for w in L['warp'] if w[2][0]))
ALLV = np.vstack([v for k in L for v, _, _ in L[k]])
CEN = np.array([(ALLV[:, 0].min() + ALLV[:, 0].max()) / 2, (ALLV[:, 1].min() + ALLV[:, 1].max()) / 2, ALLV[:, 2].min()])
def lin(h):
    c = np.array([int(h[i:i+2], 16)/255 for i in (1, 3, 5)]); return np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)
WAYS = {  # chip1, chip2, chip3, chip4, warp rough, warp spec, coat, rib metal
    'SIGNAL': ('#FF5A1F', '#FFB000', '#2E2E32', '#121214', float(E('RS', .6)), .3, 0.0, 0.0),
    'GLACIER': ('#E9EDF0', '#8FD3EE', '#56616B', '#1B2127', float(E('RG', .9)), float(E('GSPEC', .1)), 0.0, 0.0),
    'OXIDE': ('#7B1E2C', '#C58C4B', '#3B3431', '#15100E', float(E('RO', .55)), .35, float(E('OXCOAT', .06)), float(E('RIBMET', .35))),
}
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
def mixhex(a, b, t):
    ca = np.array([int(a[i:i+2], 16) for i in (1, 3, 5)]); cb = np.array([int(b[i:i+2], 16) for i in (1, 3, 5)])
    c = (ca + (cb - ca) * t).round().astype(int); return '#%02X%02X%02X' % tuple(c)
def panel(name, x0):
    c1, c2, c3, c4, rw, sw_, coat, rmet = WAYS[name]
    mb = mat('b_' + name, float(E('BR', .8)), .2, hexc=c4, grain=.2)
    mw = [mat('w%d_' % k + name, float(E('WR', .7)), .25, hexc=h, grain=.12) for k, h in enumerate((c3, c4))]
    mid = mixhex(c1, c2, .5)
    ml = mat('l_' + name, rw, sw_, coat, grad=(c1, mid), grain=float(E('LGRAIN', .08)))
    mc = mat('c_' + name, rw, sw_, coat, hexc=c2, grain=float(E('LGRAIN', .08)))
    mr = mat('r_' + name, rw * float(E('RIBR', .9)), sw_, coat, grad=(c1, mid), grain=float(E('LGRAIN', .08)), metal=rmet)
    mrc = mat('rc_' + name, rw * float(E('RIBR', .9)), sw_, coat, hexc=c2, grain=float(E('LGRAIN', .08)), metal=rmet)
    obs = []
    V, Fc, _ = L['base'][0]; o, me = mk(name + '_base', V, Fc, x0, mb); obs.append(o)
    for j, (V, Fc, k) in enumerate(L['weft']):
        o, me = mk('%s_weft%d' % (name, j), V, Fc, x0, mw[int(k)]); obs.append(o)
    for j, (V, Fc, (cool, t, rib)) in enumerate(L['warp']):
        m_ = (mrc if cool else mr) if rib else (mc if cool else ml)
        o, me = mk('%s_warp%d' % (name, j), V, Fc, x0, m_)
        at = me.attributes.new('grade', 'FLOAT', 'POINT'); at.data.foreach_set('value', np.full(len(V), t, np.float32))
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
