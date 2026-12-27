"""LATTICE TEXTILES · 05 RIPPLE · ANEMONA in product light (b147, Dec 27 2026). Tigre Studio.
Reads Henry's TIGRE_LAB_05_RIPPLE_ANEMONA.3dm (Drive, read only): a 201 x 121 grid mesh of the 200 x 120 mm
relief plate (five interfering ripple sources, vertex colours = the ripple field) and one growth-line piping
cord (a 4.2 m tube, 0.55 mm radius, 6-sided in the file). The plate is closed into a slab (flat 2.5 mm base,
side walls) so it stands on the floor with a front edge; the cord is rebuilt along its own centreline as a
round curve (same radius) so it does not facet at 200%. Colourways from the page chips: ripple field low ->
chip 1, high -> chip 2, the dark ripple troughs chip 3; cord SIGNAL graphite, GLACIER ice blue, OXIDE bronze.
Light: the b145 recipe per plate (raking soft key from the front right, weak fill, rim from behind, light
linking so each key and rim touch only their own plate and its floor), dark graded sweep, low-spec floor with
ray-traced AO for contact shadows. Blender Cycles, Standard view transform.
usage: python3.11 tools/lattice_ripple_light.py LAB05.3dm OUT.png   env W H SPP ONLY EL DIST LENS ..."""
import sys, os, math
import numpy as np, bpy, rhino3dm, bmesh, mathutils
from scipy.ndimage import gaussian_filter
SRC, OUT = sys.argv[1], sys.argv[2]
E = os.environ.get
W = int(E('W', 2560)); H = int(E('H', 625)); SPP = int(E('SPP', 96)); S = .001
m3 = rhino3dm.File3dm.Read(SRC); objs = list(m3.Objects)
g = objs[0].Geometry; n = len(g.Vertices); NC = 201; NR = n // NC
V = np.array([[g.Vertices[i].X, g.Vertices[i].Y, g.Vertices[i].Z] for i in range(n)])
C = np.array([list(g.VertexColors[i])[:3] for i in range(n)], float)
Cs = np.stack([gaussian_filter(C[:, k].reshape(NR, NC), sigma=.8, mode='nearest').reshape(-1) for k in range(3)], 1)
w = np.clip((Cs[:, 0] - 46) / (255 - 46), 0, 1); w = w * w * (3 - 2 * w)
s = np.clip((Cs[:, 1] - 95) / (172 - 95), 0, 1); s = s * s * (3 - 2 * s)
g2 = objs[1].Geometry; V2 = np.array([[g2.Vertices[i].X, g2.Vertices[i].Y, g2.Vertices[i].Z] for i in range(len(g2.Vertices))])
NRING = (len(V2) - 2) // 6; CEN = V2[:NRING * 6].reshape(-1, 6, 3).mean(1)
RAD = float(np.linalg.norm(V2[:6] - CEN[0], axis=1).mean())
ZB = V[:, 2].min() - 2.5          # flat slab base
def lin(h):
    c = np.array([int(h[i:i+2], 16)/255 for i in (1, 3, 5)]); return np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)
WAYS = {  # rib low, rib high, trough, cord, rough plate, rough cord, coat
    'SIGNAL': ('#FF5A1F', '#FFB000', '#2E2E32', '#2E2E32', .42, .5, 0.0),
    'GLACIER': ('#E9EDF0', '#8FD3EE', '#56616B', '#8FD3EE', .86, .7, 0.0),
    'OXIDE': ('#7B1E2C', '#C58C4B', '#3B3431', '#C58C4B', .34, .42, float(E('OXCOAT', .2))),
}
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def grain(nt, b, scale, strength):
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector']); bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength
    bp.inputs['Distance'].default_value = .0002; nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
def plate(name, x0):
    lo, hi, tr, cordc, rp, rc, coat = WAYS[name]
    top = (1 - s)[:, None] * lin(lo) + s[:, None] * lin(hi)
    col = (1 - w)[:, None] * lin(tr) + w[:, None] * top
    cen = V[:, :2].mean(0)
    P = np.c_[V[:, 0] - cen[0], V[:, 1] - cen[1], V[:, 2] - ZB] * S
    faces = [list(g.Faces[i])[:4] for i in range(len(g.Faces))]
    # boundary loop (grid order) -> skirt down to a flat base
    ring = [r * NC for r in range(NR)][::-1]
    ring = list(range(0, NC)) + [r * NC + NC - 1 for r in range(1, NR)] + [(NR - 1) * NC + c for c in range(NC - 2, -1, -1)] + [r * NC for r in range(NR - 2, 0, -1)]
    base = np.c_[P[ring, 0], P[ring, 1], np.zeros(len(ring))]
    Pall = np.r_[P, base]; nb = len(ring)
    for k in range(nb):
        a, b2 = ring[k], ring[(k + 1) % nb]; faces.append([b2, a, n + k, n + (k + 1) % nb])
    faces.append(list(range(n, n + nb)))
    colall = np.r_[col, np.repeat(lin(tr)[None], nb, 0)]
    me = bpy.data.meshes.new(name); me.from_pydata(Pall.tolist(), [], faces); me.update()
    me.validate(); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    at = me.color_attributes.new('cw', 'FLOAT_COLOR', 'POINT')
    at.data.foreach_set('color', np.c_[colall, np.ones(len(colall))].astype(np.float32).ravel())
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.location = (x0, 0, 0)
    for p in me.polygons: p.use_smooth = p.index < len(g.Faces)
    ma = bpy.data.materials.new('m_' + name); ma.use_nodes = True; nt = ma.node_tree; b = nt.nodes['Principled BSDF']
    ca = nt.nodes.new('ShaderNodeAttribute'); ca.attribute_name = 'cw'; nt.links.new(ca.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rp
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .4
    grain(nt, b, 2400, .1 if name == 'GLACIER' else .05)
    me.materials.append(ma)
    # cord: round curve along the file's own centreline
    cu = bpy.data.curves.new(name + '_cord', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = RAD * S; cu.bevel_resolution = 4
    cu.use_fill_caps = True; sp = cu.splines.new('POLY'); Q = np.c_[CEN[:, 0] - cen[0], CEN[:, 1] - cen[1], CEN[:, 2] - ZB] * S
    sp.points.add(len(Q) - 1)
    for i, q in enumerate(Q): sp.points[i].co = (q[0], q[1], q[2], 1)
    co = bpy.data.objects.new(name + '_cord', cu); sc.collection.objects.link(co); co.location = (x0, 0, 0)
    mc = bpy.data.materials.new('c_' + name); mc.use_nodes = True; bc = mc.node_tree.nodes['Principled BSDF']
    bc.inputs['Base Color'].default_value = list(lin(cordc)) + [1]; bc.inputs['Roughness'].default_value = rc
    cu.materials.append(mc)
    return ob, co
DX = float(E('DX', .26)); ONLY = E('ONLY', ''); ALL = ['SIGNAL', 'GLACIER', 'OXIDE']
NAMES = [ONLY] if ONLY else ALL
YAW = math.radians(float(E('YAW', 0)))
parts = {}
for i, nm in enumerate(ALL):
    if nm in NAMES:
        parts[nm] = plate(nm, 0.0 if ONLY else (i - 1) * DX)
        for o in parts[nm]: o.rotation_euler[2] = YAW
# sweep
bm = bmesh.new(); prof = []; CV = float(E('CV', .6))
for t in np.linspace(0, 1, 120):
    if t < .5: prof.append((-1.2 + t / .5 * 1.6, 0))
    else:
        a = (t - .5) / .5 * math.pi / 2; prof.append((.4 + CV * math.sin(a), CV * (1 - math.cos(a))))
prof += [(.4 + CV, CV + k * .15) for k in range(1, 6)]
rows = [[bm.verts.new((x, y, z)) for y, z in prof] for x in (-1.6, 1.6)]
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
KE = float(E('KEY', 30)); KGAIN = {k: float(v) for k, v in (t.split(':') for t in E('KGAIN', 'GLACIER:.35').split(','))};  # a photographer flags white and saturated parts down
FI = float(E('FILL', 2)); RI = float(E('RIM', 18)); GL = float(E('GLOW', 5))
for i, nm in enumerate(ALL):
    if nm not in NAMES: continue
    x = 0.0 if ONLY else (i - 1) * DX
    k = area('key' + nm, (x + float(E('KX', .32)), float(E('KY', -.22)), float(E('KZ', .26))), (x, 0, .004),
             KE * KGAIN.get(nm, 1.0), float(E('KSZ', .22)), float(E('KS', 45)), (1, .97, .93))
    r = area('rim' + nm, (x + float(E('RX', -.12)), .40, float(E('RZ', .07))), (x, 0, .004), RI, .14, 60, (.93, .96, 1))
    cc = bpy.data.collections.new('only_' + nm); [cc.objects.link(o) for o in parts[nm]]
    rc = bpy.data.collections.new('key_' + nm); [rc.objects.link(o) for o in parts[nm]]; rc.objects.link(sw)
    k.light_linking.receiver_collection = rc; r.light_linking.receiver_collection = cc
area('fill', (-.7, -1.0, .3), (0, 0, .01), FI * 3, 1.2)
area('over', (.05, .0, .6), (0, .05, 0), float(E('OVER', .9)), .6)
for i in range(1 if ONLY else 3):
    x = (0.0 if ONLY else (i - 1) * DX) - .08; gl = area('glow%d' % i, (x, .25, .55), (x, .9, .1), GL, .6)
    gc = bpy.data.collections.new('glow%d' % i); gc.objects.link(sw); gl.light_linking.receiver_collection = gc   # the wall glow lights the sweep only
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs['Strength'].default_value = float(E('WORLD', .02))
cd = bpy.data.cameras.new('cam'); cd.lens = float(E('LENS', 85)); cd.sensor_width = 36
cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
EL = math.radians(float(E('EL', 22))); DIST = float(E('DIST', 1.95)); AZ = math.radians(float(E('AZ', 0)))
tgt = mathutils.Vector((0, float(E('TY', 0)), float(E('TGTZ', .004))))
cam.location = tgt + mathutils.Vector((DIST * math.cos(EL) * math.sin(AZ), -DIST * math.cos(EL) * math.cos(AZ), DIST * math.sin(EL)))
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(E('EXPO', 0))
sc.cycles.max_bounces = 6; sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
print('wrote', OUT)
