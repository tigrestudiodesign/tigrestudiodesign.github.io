"""LATTICE TEXTILES · 06 ESTRUCTURA COMO GRAFICO in product light (b145, Dec 27 2026). Tigre Studio.
Reads Henry's TIGRE_LAB_06_ESTRUCTURA_GRAFICO.3dm (Drive, read only): one 721 x 301 grid mesh of the cuff,
ribs raised ~2 mm, vertex colours = the stress/utilisation field (graphite base, orange-to-yellow ribs).
The radial relief and the colour field are lightly smoothed on the grid (sigma ~1 cell) so the rib side walls
do not stair-step, the shell is solidified 1.2 mm inward, and the three colourways from the page
(SIGNAL, GLACIER, OXIDE) are mapped from the same field: base chip 3, rib low chip 1, rib high chip 2.
Light: the b144 recipe per cuff (soft key from the front right, spread ~45 deg, weak fill, rim from behind,
dim wall glow behind the shadow side) on a dark graded sweep. The white GLACIER cuff gets a 30% weaker key
(as a photographer would flag a white part) so its ribs keep their shape instead of clipping. Blender Cycles, Standard view transform.
usage: python3 tools/lattice_estructura_light.py LAB06.3dm OUT.png   env W H SPP"""
import sys, os, math
import numpy as np, bpy, rhino3dm
from scipy.ndimage import gaussian_filter
SRC, OUT = sys.argv[1], sys.argv[2]
W = int(os.environ.get('W', 2409)); H = int(os.environ.get('H', 1076)); SPP = int(os.environ.get('SPP', 96))
S = .001
m3 = rhino3dm.File3dm.Read(SRC); g = list(m3.Objects)[0].Geometry
n = len(g.Vertices); NC = 721; NR = n // NC
V = np.array([[g.Vertices[i].X, g.Vertices[i].Y, g.Vertices[i].Z] for i in range(n)])
C = np.array([list(g.VertexColors[i])[:3] for i in range(n)], float)
Fq = np.array([list(g.Faces[i]) for i in range(len(g.Faces))])
cen = np.array([0.0, 4.8945])
d = V[:, :2] - cen; r = np.linalg.norm(d, axis=1); u = d / r[:, None]
R = r.reshape(NR, NC); R = gaussian_filter(R, sigma=(1.0, 1.2), mode='nearest')
V[:, :2] = cen + u * R.reshape(-1)[:, None]
Cs = np.stack([gaussian_filter(C[:, k].reshape(NR, NC), sigma=1.2, mode='nearest').reshape(-1) for k in range(3)], 1)
w = np.clip((Cs[:, 0] - 46) / (255 - 46), 0, 1)            # rib weight (red rises from graphite 46 to 255)
s = np.clip((Cs[:, 1] - 95) / (170 - 95), 0, 1)            # low -> high utilisation along the rib
s = s * s * (3 - 2 * s)
def lin(h):
    c = np.array([int(h[i:i+2], 16)/255 for i in (1, 3, 5)]); return np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)
WAYS = {  # name: (rib low, rib high, base, roughness rib, roughness base, coat)
    'SIGNAL': ('#FF5A1F', '#FFB000', '#2E2E32', .42, .5, 0.0),
    'GLACIER': ('#E9EDF0', '#8FD3EE', '#56616B', .86, .88, 0.0),
    'OXIDE': ('#7B1E2C', '#C58C4B', '#3B3431', .3, .36, .35),
}
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def cuff(name, x0):
    lo, hi, base, rr, rb, coat = WAYS[name]
    rib = (1 - s)[:, None] * lin(lo) + s[:, None] * lin(hi)
    col = (1 - w)[:, None] * lin(base) + w[:, None] * rib
    me = bpy.data.meshes.new(name); P = (V - [0, 0, 0]) * S
    me.from_pydata(P.tolist(), [], Fq.tolist()); me.update()
    at = me.color_attributes.new('cw', 'FLOAT_COLOR', 'POINT')
    at.data.foreach_set('color', np.c_[col, np.ones(n)].astype(np.float32).ravel())
    wa = me.attributes.new('rib', 'FLOAT', 'POINT'); wa.data.foreach_set('value', w.astype(np.float32))
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.location = (x0, 0, 0)
    for p in me.polygons: p.use_smooth = True
    so = ob.modifiers.new('sol', 'SOLIDIFY'); so.thickness = .0012; so.offset = 1.0; so.use_even_offset = True
    so.use_rim = True
    ws = ob.modifiers.new('wn', 'WEIGHTED_NORMAL'); ws.keep_sharp = False
    ma = bpy.data.materials.new('m_' + name); ma.use_nodes = True; nt = ma.node_tree; b = nt.nodes['Principled BSDF']
    ca = nt.nodes.new('ShaderNodeAttribute'); ca.attribute_name = 'cw'; nt.links.new(ca.outputs['Color'], b.inputs['Base Color'])
    ra = nt.nodes.new('ShaderNodeAttribute'); ra.attribute_name = 'rib'
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = rb; mr.inputs['To Max'].default_value = rr
    nt.links.new(ra.outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], b.inputs['Roughness'])
    if coat:
        b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .22
    # fine powder-bed grain on every face
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2200 if name != 'SIGNAL' else 900
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector']); bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .12 if name == 'GLACIER' else .05
    bp.inputs['Distance'].default_value = .0002; nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    ob.data.materials.append(ma)
    return ob
DX = float(os.environ.get('DX', .150))
ONLY = os.environ.get('ONLY', '')          # card renders: one colourway alone at the centre
NAMES = [ONLY] if ONLY else ['SIGNAL', 'GLACIER', 'OXIDE']
for i, nm in enumerate(['SIGNAL', 'GLACIER', 'OXIDE']):
    if nm in NAMES: cuff(nm, 0.0 if ONLY else (i - 1) * DX)
# sweep: floor + cove + wall, dark, graded
import bmesh
bm = bmesh.new(); prof = []; CV = float(os.environ.get('CV', .6))
for t in np.linspace(0, 1, 120):
    if t < .5: prof.append((-.9 + t / .5 * 1.4, 0))          # floor y from -0.9 to 0.5, then a large cove
    else:
        a = (t - .5) / .5 * math.pi / 2; prof.append((.5 + CV * math.sin(a), CV * (1 - math.cos(a))))
prof += [(.5 + CV, CV + k * .15) for k in range(1, 6)]
rows = []
for x in (-1.2, 1.2):
    rows.append([bm.verts.new((x, y, z)) for y, z in prof])
for k in range(len(prof) - 1):
    bm.faces.new((rows[0][k], rows[1][k], rows[1][k+1], rows[0][k+1]))
me = bpy.data.meshes.new('sweep'); bm.to_mesh(me); sw = bpy.data.objects.new('sweep', me); sc.collection.objects.link(sw)
for p in me.polygons: p.use_smooth = True
ms = bpy.data.materials.new('sweep'); ms.use_nodes = True; b = ms.node_tree.nodes['Principled BSDF']
b.inputs['Roughness'].default_value = float(os.environ.get('FR', .9)); b.inputs['Specular IOR Level'].default_value = float(os.environ.get('FSPEC', .25))
# contact shadow: ray-traced ambient occlusion from the real geometry darkens the floor where each cuff stands
nt = ms.node_tree; ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = float(os.environ.get('AOD', .02)); ao.samples = 16
ao.inputs['Color'].default_value = list(lin(os.environ.get('FLOOR', '#2C2B29'))) + [1]
pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = float(os.environ.get('AOP', 2.5))
nt.links.new(ao.outputs['AO'], pw.inputs[0])
mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
nt.links.new(ao.outputs['Color'], mx.inputs[6]); nt.links.new(pw.outputs['Value'], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
me.materials.append(ms)
def area(name, loc, target, energy, size, spread=math.radians(180), col=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy; ld.size = size; ld.spread = spread; ld.color = col
    ob = bpy.data.objects.new(name, ld); sc.collection.objects.link(ob); ob.location = loc
    dvec = (np.array(target) - np.array(loc)); ob.rotation_euler = mathutils.Vector(dvec).to_track_quat('-Z', 'Y').to_euler()
    return ob
import mathutils
KE = float(os.environ.get('KEY', 34)); FI = float(os.environ.get('FILL', 3)); RI = float(os.environ.get('RIM', 22)); GL = float(os.environ.get('GLOW', 6))
for i in range(3):
    x = 0.0 if ONLY else (i - 1) * DX
    if ['SIGNAL', 'GLACIER', 'OXIDE'][i] not in NAMES: continue
    area('key%d' % i, (x + float(os.environ.get('KX', .30)), float(os.environ.get('KY', -.20)), float(os.environ.get('KZ', .40))), (x, 0, .045), KE * (float(os.environ.get('KG', .7)) if i == 1 else 1.0), .2, math.radians(float(os.environ.get('KS', 40))), (1, .97, .93))
    area('rim%d' % i, (x - .10, .42, .20), (x, 0, .06), RI, .12, math.radians(60), (.93, .96, 1))
area('fill', (-.6, -.9, .25), (0, 0, .05), FI * 3, 1.0)
# key and rim light the cuffs only (light linking); a soft overhead lights the sweep and lays the contact shadows
for i, nm in enumerate(('SIGNAL', 'GLACIER', 'OXIDE')):   # each cuff gets only its own key and rim
    if nm not in NAMES: continue
    cc = bpy.data.collections.new('only_' + nm); cc.objects.link(bpy.data.objects[nm])
    rc = cc
    if os.environ.get('KEYFLOOR', '1') == '1':   # the key also reaches the floor, so each cuff casts its own shadow
        rc = bpy.data.collections.new('key_' + nm); rc.objects.link(bpy.data.objects[nm]); rc.objects.link(sw)
    bpy.data.objects['key%d' % i].light_linking.receiver_collection = rc
    bpy.data.objects['rim%d' % i].light_linking.receiver_collection = cc
area('over', (.05, .02, .55), (.0, .05, 0), float(os.environ.get('OVER', .9)), .45)
for i in range(1 if ONLY else 3): area('glow%d' % i, ((-.05 if ONLY else (i - 1) * DX) - .07, .25, .55), ((-.05 if ONLY else (i - 1) * DX) - .07, .95, .12), GL, .6)
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs['Strength'].default_value = float(os.environ.get('WORLD', .02))
cd = bpy.data.cameras.new('cam'); cd.lens = float(os.environ.get('LENS', 85)); cd.sensor_width = 36
cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
EL = math.radians(float(os.environ.get('EL', 11))); DIST = float(os.environ.get('DIST', 1.13))
AZ = math.radians(float(os.environ.get('AZ', 0)))
tgt = mathutils.Vector((0, 0, float(os.environ.get('TZ', .046)))); cam.location = tgt + mathutils.Vector((DIST * math.cos(EL) * math.sin(AZ), -DIST * math.cos(EL) * math.cos(AZ), DIST * math.sin(EL)))
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(os.environ.get('EXPO', 0))
sc.render.film_transparent = False; sc.cycles.max_bounces = 6
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
print('wrote', OUT)
