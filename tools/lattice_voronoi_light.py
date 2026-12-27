"""LATTICE TEXTILES · 04 VORONOI RELIEVE in product light (b155, Dec 27 2026). Tigre Studio.
Reads Henry's TIGRE_LAB_04_VORONOI_RELIEVE.3dm (Drive, read only): the curved rubber base (one mesh, 220 x 90 mm)
and its 460 relaxed-Voronoi lugs (tapered prisms, 2.3-2.6 mm tall). Geometry is used as it is in the file; the
only additions are a 1.6 mm solidify on the base sheet so its edge shows thickness and a 0.2 mm bevel on lug edges.
Lug colour follows the file's own vertex colours: the file grades each lug from chip 1 (Tigre orange) to chip 2
(signal yellow); that grading value is re-mapped to chips 1 -> 2 of each colourway. Base = chip 4 of the colourway.
Light: the b149 recipe (close small raking key at the sample's right, faint rim, wall glow on the sweep only, light
linking per sample, dark graded sweep, low-spec floor with AO contact shadows). Cycles, Standard view transform.
Shipped (bpy 5.3): OVER=0 FLOOR=#1E1D1C RIM=.03 RX=-.3 RZ=.12 EL=34 KS=90 GLOW=1.2 DX=.262 DIST=1.9 KX=.32 KY=-.13 KZ=.07
KSZ=.05 KEY=.9 KGAIN=SIGNAL:.34,GLACIER:.23,OXIDE:.45 RO=.3 OXCOAT=.3 KEYFLOOR=0; row W=2560 H=654; cards ONLY=<way> AZ=-38
EL=40 DIST=.74 W=864 H=654 EXPO=.45 KEYFLOOR=1; SPP=96. A low key (7 cm) rakes the lugs; KEYFLOOR=0 keeps its footprint off the sweep
(contact comes from the AO floor). Check-1 lesson: a key from 16 cm lit the lugs almost evenly from above (1.2x).
usage: python3 tools/lattice_voronoi_light.py LAB04.3dm OUT.png   env W H SPP ONLY EL DIST LENS KGAIN ..."""
import sys, os, math
import numpy as np, bpy, rhino3dm, bmesh, mathutils
SRC, OUT = sys.argv[1], sys.argv[2]
E = os.environ.get
W = int(E('W', 2560)); H = int(E('H', 654)); SPP = int(E('SPP', 96)); S = .001
m3 = rhino3dm.File3dm.Read(SRC); L = {'base': [], 'lug': []}
for ob in m3.Objects:
    g = ob.Geometry
    if type(g).__name__ != 'Mesh': continue
    nf = len(g.Faces); key = 'base' if nf > 1000 else 'lug'
    V = np.array([(g.Vertices[k].X, g.Vertices[k].Y, g.Vertices[k].Z) for k in range(len(g.Vertices))])
    Fc = [(f[0], f[1], f[2]) if f[2] == f[3] else (f[0], f[1], f[2], f[3]) for f in (g.Faces[k] for k in range(nf))]
    t = min(1.0, max(0.0, (g.VertexColors[0][1] - 90) / 83.0)) if key == 'lug' else 0.0
    L[key].append((V, Fc, t))
ALLV = np.vstack([v for k in L for v, _, _ in L[k]])
CEN = np.array([(ALLV[:, 0].min() + ALLV[:, 0].max()) / 2, (ALLV[:, 1].min() + ALLV[:, 1].max()) / 2, ALLV[:, 2].min()])
def lin(h):
    c = np.array([int(h[i:i+2], 16)/255 for i in (1, 3, 5)]); return np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)
WAYS = {  # lug from, lug to, base, rough lug, spec lug, coat
    'SIGNAL': ('#FF5A1F', '#FFB000', '#121214', float(E('RS', .45)), .35, 0.0),
    'GLACIER': ('#E9EDF0', '#8FD3EE', '#1B2127', float(E('RG', .82)), float(E('GSPEC', .12)), 0.0),
    'OXIDE': ('#7B1E2C', '#C58C4B', '#15100E', float(E('RO', .38)), .45, float(E('OXCOAT', .15))),
}
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def mat(name, rough, spec=.4, coat=0.0, hexc=None, grad=None, grain=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = spec
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .25
    if hexc: b.inputs['Base Color'].default_value = list(lin(hexc)) + [1]
    if grad:
        at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'OBJECT'; at.attribute_name = 'grade'
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        mx.inputs[6].default_value = list(lin(grad[0])) + [1]; mx.inputs[7].default_value = list(lin(grad[1])) + [1]
        nt.links.new(at.outputs['Fac'], mx.inputs[0]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    if grain:
        tc = nt.nodes.new('ShaderNodeTexCoord'); no = nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 1400
        nt.links.new(tc.outputs['Object'], no.inputs['Vector']); bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = grain
        bp.inputs['Distance'].default_value = .0001; nt.links.new(no.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
def panel(name, x0):
    c0, c1, base, rl, sl, coat = WAYS[name]
    mb = mat('b_' + name, .7, .3, hexc=base, grain=.15); ml = mat('l_' + name, rl, sl, coat, grad=(c0, c1), grain=float(E('LGRAIN', .08)))
    obs = []
    # base
    V, Fc, _ = L['base'][0]; me = bpy.data.meshes.new(name + '_base'); me.from_pydata(((V - CEN) * S).tolist(), [], Fc); me.update()
    o = bpy.data.objects.new(me.name, me); sc.collection.objects.link(o); o.location = (x0, 0, 0); me.materials.append(mb)
    for p in me.polygons: p.use_smooth = True
    so = o.modifiers.new('sol', 'SOLIDIFY'); so.thickness = float(E('BTH', .0016)); so.offset = -1; so.use_even_offset = True
    bv = o.modifiers.new('bev', 'BEVEL'); bv.width = .0003; bv.segments = 2; bv.limit_method = 'ANGLE'
    obs.append(o)
    # lugs: one mesh per colourway with a per-face grade stored as an object attribute via separate objects
    for j, (V, Fc, t) in enumerate(L['lug']):
        me = bpy.data.meshes.new('%s_lug%d' % (name, j)); me.from_pydata(((V - CEN) * S).tolist(), [], Fc); me.update()
        o = bpy.data.objects.new(me.name, me); sc.collection.objects.link(o); o.location = (x0, 0, 0); me.materials.append(ml)
        o['grade'] = t
        for p in me.polygons: p.use_smooth = False
        bv = o.modifiers.new('bev', 'BEVEL'); bv.width = float(E('LBEV', .0002)); bv.segments = 2; bv.limit_method = 'ANGLE'
        bv.harden_normals = False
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
