"""LATTICE TEXTILES · 02 ONDA TEJIDA in product light (b151, Dec 27 2026). Tigre Studio.
Reads Henry's TIGRE_LAB_02_ONDA_TEJIDA.3dm (Drive, read only): 28 weft yarns (with the vertex colours of the
sine band, Tigre orange to signal yellow), 46 warp yarns and the spacer backing, 180 x 110 mm, arched.
Geometry is used as it is in the file. Each colourway maps the file's band blend (orange -> yellow) onto chip 1 -> chip 2,
warp = chip 3, backing = chip 4, as on the earlier render and the page chips.
Light: the b149 CAMPO recipe (close small raking key at the panel's right, faint rim, wall glow linked to the sweep only,
low-spec dark floor with AO contact). Blender Cycles, Standard view transform.
Shipped renders (bpy 5.0.1, written as EXR, then tools/tg3_hero_tone.py with EXPO=0 KNEE=.78 so highlights roll off
instead of clipping): OVER=0 FLOOR=#1E1D1C RIM=.03 RX=-.3 RZ=.12 KS=90 GLOW=1.2 KEY=.35 KX=.12 KY=-.03 KZ=.08 KSZ=.06
RG=.88 RO=.45 SPP=96 FILL=1.4 AOD=.03 AOP=3; row KGAIN=SIGNAL:.6,GLACIER:.32,OXIDE:.75 EL=34 W=2560 H=654;
cards ONLY=<way> KGAIN=SIGNAL:.6,GLACIER:.32,OXIDE:.65 AZ=-38 EL=40 DIST=.66 W=864 H=654.
b165 (Dec 28, geometry first, bpy 5.3.1): every yarn tube under 3,000 vertices grown 0.1 mm along its normal and given one
Subsurf level (GROW, SUBD); GLACIER weft roughness 1, spec 0, fibre sheen .6 + fine fibre grain (GSHEEN, GGRAIN), no glint;
GLACIER titanium warp roughness .9, spec .05; floor FLOOR=#2A2826 FSPEC=.04 AOD=.04 AOP=3. Retry after checker 1 (key pool
on the sweep, wave band read as a hotspot, GLACIER read as chain-mail): key off the sweep (KEYFLOOR=0), key farther and
wider so the band stays crisp, fill reaches the GLACIER warp (GWFILL=1), broad floor-only light on the cards (FLR).
Shipped: OVER=0 RIM=.03 RX=-.3 RZ=.12 KS=90 GLOW=2.6 RO=.45 KEYFLOOR=0 GWFILL=1 KX=.30 KY=-.06 KZ=.10 KSZ=.10 GKSZ=.25
KEY=1.6 FILL=2.0 SPP=96; row KGAIN=SIGNAL:.6,GLACIER:.6,OXIDE:.75 EL=34 W=2560 H=654, tone EXPO=0 KNEE=.86;
cards FLR=4 ONLY=<way> KGAIN=SIGNAL:.6,GLACIER:.45,OXIDE:.65 AZ=-38 EL=40 DIST=.5 W=864 H=654, tone EXPO=0 KNEE=.78
(GLACIER EXPO=.6 KNEE=.9 so the white is not knee-compressed to grey). Tone: tools/tg3_hero_tone.py. Output r02_v3*.webp.
usage: python3 tools/lattice_onda_light.py LAB02.3dm OUT.png   env W H SPP ONLY EL DIST LENS KGAIN KEY ..."""
import sys, os, math
import numpy as np, bpy, rhino3dm, bmesh, mathutils
SRC, OUT = sys.argv[1], sys.argv[2]
E = os.environ.get
W = int(E('W', 2560)); H = int(E('H', 654)); SPP = int(E('SPP', 96)); S = .001
m3 = rhino3dm.File3dm.Read(SRC); L = {'weft': [], 'warp': [], 'back': []}
for ob in m3.Objects:
    g = ob.Geometry
    if type(g).__name__ != 'Mesh': continue
    nf = len(g.Faces); V = np.array([(g.Vertices[k].X, g.Vertices[k].Y, g.Vertices[k].Z) for k in range(len(g.Vertices))])
    Fc = [(f[0], f[1], f[2]) if f[2] == f[3] else (f[0], f[1], f[2], f[3]) for f in (g.Faces[k] for k in range(nf))]
    vc = g.VertexColors; C = np.array([vc[k][:3] for k in range(len(vc))], float) if len(vc) == len(V) else np.zeros((len(V), 3))
    key = 'back' if nf > 4000 else 'weft' if C[:, 0].mean() > 200 else 'warp'
    T = np.clip((C[:, 1] - 90) / (176 - 90), 0, 1)   # 0 = Tigre orange, 1 = signal yellow (the band)
    L[key].append((V, Fc, T))
ALLV = np.vstack([v for k in L for v, _, _ in L[k]])
CEN = np.array([(ALLV[:, 0].min() + ALLV[:, 0].max()) / 2, (ALLV[:, 1].min() + ALLV[:, 1].max()) / 2, ALLV[:, 2].min()])
def lin(h):
    c = np.array([int(h[i:i+2], 16)/255 for i in (1, 3, 5)]); return np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)
WAYS = {  # band from, band to, warp, backing, rough weft, rough warp, coat
    'SIGNAL': ('#FF5A1F', '#FFB000', '#2E2E32', '#121214', float(E('RS', .45)), .6, 0.0),
    'GLACIER': ('#E9EDF0', '#8FD3EE', '#56616B', '#1B2127', float(E('RG', .8)), .75, 0.0),
    'OXIDE': ('#7B1E2C', '#C58C4B', '#3B3431', '#15100E', float(E('RO', .36)), .55, 0.0),
}
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def mat(name, hexc, rough, grain=0.0, coat=0.0, sheen=0.0, spec=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = list(lin(hexc)) + [1]; b.inputs['Roughness'].default_value = rough
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .35
    if sheen: b.inputs['Sheen Weight'].default_value = sheen
    b.inputs['Specular IOR Level'].default_value = spec
    if grain:
        tc = nt.nodes.new('ShaderNodeTexCoord'); vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 900
        nt.links.new(tc.outputs['Object'], vo.inputs['Vector']); bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = grain
        bp.inputs['Distance'].default_value = .0003; nt.links.new(vo.outputs['Distance'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
def colmat(name, rough, spec, sheen=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    at = nt.nodes.new('ShaderNodeVertexColor'); at.layer_name = 'Col'; nt.links.new(at.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = spec
    b.inputs['Sheen Weight'].default_value = float(E('SHEEN', .3)) if sheen is None else sheen
    if name == 'w_GLACIER':   # b165 retry: a cloth cue for the white yarn (fibre fuzz + fine fibre grain), never a specular glint
        b.inputs['Sheen Weight'].default_value = float(E('GSHEEN', .6)); b.inputs['Sheen Roughness'].default_value = .6
        b.inputs['Sheen Tint'].default_value = (1, 1, 1, 1)
        gr = float(E('GGRAIN', .2))
        if gr:
            tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1800
            nz.inputs['Detail'].default_value = 4; nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
            bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = gr; bp.inputs['Distance'].default_value = .0002
            nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
def panel(name, x0):
    c1, c2, wp, bk, rw, rp, coat = WAYS[name]
    gl = name == 'GLACIER'
    mats = {'weft': colmat('w_' + name, 1.0 if gl else rw, float(E('GSPEC', 0)) if gl else float(E('YSPEC', .35)),
                           0.0 if gl else (float(E('OXSHEEN', .05)) if name == 'OXIDE' else None)),
            'warp': mat('p_' + name, wp, .9 if gl else rp, spec=float(E('GWSPEC', .05)) if gl else .3, sheen=0.0 if gl else .3),
            'back': mat('b_' + name, bk, .9, spec=.2)}
    A, B = lin(c1), lin(c2); obs = []
    for key in ('weft', 'warp', 'back'):
        for j, (V, Fc, T) in enumerate(L[key]):
            P = (V - CEN) * S
            me = bpy.data.meshes.new('%s_%s%d' % (name, key, j)); me.from_pydata(P.tolist(), [], Fc); me.update()
            if key == 'weft':
                ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
                for k, t in enumerate(T): ca.data[k].color = list(A * (1 - t) + B * t) + [1]
            o = bpy.data.objects.new(me.name, me); sc.collection.objects.link(o); o.location = (x0, 0, 0)
            me.materials.append(mats[key]); [setattr(p, 'use_smooth', True) for p in me.polygons]
            if key != 'back' and len(V) < 3000 and E('SUBD', '1') != '0':
                # geometry first (b165): the yarn tubes are 8-sided pipes with ~1,770-2,890 vertices, which facet at 200%.
                # Grow each tube 0.1 mm along its normal (offsets the Subsurf shrink, so the 2 mm warp stays >= 2 mm),
                # then one Catmull-Clark level: round sections, rounded fan-capped cut ends, >= 7,000 vertices per tube.
                dm = o.modifiers.new('grow', 'DISPLACE'); dm.direction = 'NORMAL'; dm.mid_level = 0.0
                dm.strength = float(E('GROW', .0001))
                sd = o.modifiers.new('subd', 'SUBSURF'); sd.levels = sd.render_levels = int(E('SUBD', 1))
            obs.append(o)
            if key == 'warp' and name == 'GLACIER': DARKWARP.append(o)
    return obs
DARKWARP = []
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
b.inputs['Roughness'].default_value = float(E('FR', .9)); b.inputs['Specular IOR Level'].default_value = float(E('FSPEC', .04))
ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = float(E('AOD', .04)); ao.samples = 16
ao.inputs['Color'].default_value = list(lin(E('FLOOR', '#2A2826'))) + [1]
pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = float(E('AOP', 3)); nt.links.new(ao.outputs['AO'], pw.inputs[0])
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
             KE * KGAIN.get(nm, 1.0), float(E('GKSZ', E('KSZ', .22))) if nm == 'GLACIER' else float(E('KSZ', .22)), float(E('KS', 45)), (1, .97, .93))
    r = area('rim' + nm, (x + float(E('RX', -.12)), .40, float(E('RZ', .07))), (x, 0, .004), RI, .14, 60, (.93, .96, 1))
    cc = bpy.data.collections.new('only_' + nm); [cc.objects.link(o) for o in parts[nm]]
    rc = bpy.data.collections.new('key_' + nm); [rc.objects.link(o) for o in parts[nm]]
    if E('KEYFLOOR', '1') != '0': rc.objects.link(sw)   # b165 retry: KEYFLOOR=0 keeps the key's hot pool off the sweep
    k.light_linking.receiver_collection = rc; r.light_linking.receiver_collection = cc
fl = area('fill', (-.7, -1.0, .3), (0, 0, .01), FI * 3, 1.2)
fc = bpy.data.collections.new('fill_rx')   # fill reaches everything but the GLACIER titanium warp, which stays dark
[fc.objects.link(o) for nm in parts for o in parts[nm] if E('GWFILL', '0') == '1' or o not in DARKWARP]; fc.objects.link(sw)
fl.light_linking.receiver_collection = fc
area('over', (.05, .0, .6), (0, .05, 0), float(E('OVER', .3)), .6)
for i in range(1 if ONLY else 3):
    x = (0.0 if ONLY else (i - 1) * DX) - .08; gl = area('glow%d' % i, (x, .25, .55), (x, .9, .1), GL, .6)
    gc = bpy.data.collections.new('glow%d' % i); gc.objects.link(sw); gl.light_linking.receiver_collection = gc
FLR = float(E('FLR', 0))
if FLR:   # b165 retry: a broad soft floor light from the key side, linked to the sweep only: an even pool, no hot oval,
          # and the panel still blocks it, so the contact shadow shows along the front edge
    fo = area('floor', (float(E('FLX', .35)), float(E('FLY', -.35)), float(E('FLZ', .45))), (0, 0, 0), FLR, float(E('FLS', 1.2)))
    fcol = bpy.data.collections.new('floor_rx'); fcol.objects.link(sw); fo.light_linking.receiver_collection = fcol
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
if OUT.endswith('.exr'):  # scene-linear for tools/tg3_hero_tone.py (soft highlight shoulder instead of clipping)
    sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'
sc.cycles.max_bounces = 6; sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
print('wrote', OUT)
