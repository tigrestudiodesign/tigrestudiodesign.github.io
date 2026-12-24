"""CABINA 01 v3_C · console exploded view from the fixed model (Dec 2026).
Builds Henry's v3_C cabin (model3, in /home/claude/cab) with tools/cabina_v3_capfix.py + tools/cabina_v3_formfix.py,
keeps only the centre-console parts and lifts them apart on one vertical axis, then renders in Cycles with the
v3_C materials (grained body, gloss top, brushed strips). Writes <out>.png and <out>.json (part centres in image %,
for the numbered dots on cabina-01/).

usage: python3.11 tools/cabina_v3_exploded.py [W H SPP] [out] [clay]
env:   AUTO=1 prints lifts where no two part silhouettes touch (bottom-up, each part above the part it mounts on);
       PROBE=1 lists silhouette overlaps; LIFTS='{json}' and CAM='[[loc],[target],lens]' override for trials.
The two cup wells are the proposal from the page's part 01 row E (ID 76 mm, 2.5 mm wall, 90 mm deep).
"""
import sys, os, json, math
args = sys.argv[1:]; sys.argv = sys.argv[:1]
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cabina_v3_formfix as FF           # builds and fixes the parts; render hooks only run under __main__
import numpy as np, bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
import scene3

W, H, SPP = (int(args[0]), int(args[1]), int(args[2])) if len(args) >= 3 else (800, 900, 16)
PROBE = os.environ.get('PROBE') == '1'
OUT = args[3] if len(args) > 3 else '/home/claude/cabout/exploded'
CLAY = len(args) > 4 and args[4] == 'clay'
CW = 'SIGNAL'

# lift in mm, one vertical axis (foot on the floor, the rest above it, >=150 mm daylight under the body)
LIFT = {"CONSOLE_FOOT": 0, "CONSOLE_STEM": 200, "CONSOLE": 350, "WELL_0": 350, "WELL_1": 350, "CUP_0": 490, "CUP_1": 670,
        "CONSOLE_STRIP": 750, "CONSOLE_PANEL": 860, "CLIMATE_POD": 490, "CONSOLE_LID": 500, "LID_STITCH": 500,
        "CUP_LIGHT_0": 920, "CUP_LIGHT_1": 1000, "DIAL_LIGHT": 930, "CUP_RING_0": 1010, "CUP_RING_1": 1090, "DRIVE_DIAL": 970,
        "CLIMATE_KNOB_0": 540, "CLIMATE_KNOB_1": 630, "CLIMATE_KNOB_2": 710}   # from AUTO=1 with the camera below: no two silhouettes touch
if os.environ.get('LIFTS'): LIFT.update(json.loads(os.environ['LIFTS']))
KEEP = {k: FF.P[k] for k in LIFT if k in FF.P}
scene3.M3.PARTS = KEEP

scene3.reset(); m = FF.materials(CW)
if CLAY:
    clay = scene3.mat('CLAY', 'BDB8AE', .6)
    for k in list(m): m[k] = clay
scene3.build(m)
for o in bpy.data.objects:                 # stem and foot: powder-coated / e-coated steel, as the part table says
    if o.name in ('CONSOLE_STEM', 'CONSOLE_FOOT'): o.data.materials[0] = m['SATIN_DARK']

# cup wells moulded in the body (the proposal on the page, part 01 E: ID 76 mm, 2.5 mm wall, 90 mm deep), under each liner
for i, cy in ((0, -46), (1, 46)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=.0405, depth=.090, location=(-.620, cy * .001, .485))
    w = bpy.context.object; w.name = f'WELL_{i}'; bpy.ops.object.transform_apply(location=True, scale=True)
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=.038, depth=.090, location=(-.620, cy * .001, .4875 + .0025))
    cut = bpy.context.object; bpy.ops.object.transform_apply(location=True, scale=True)
    md = w.modifiers.new('cut', 'BOOLEAN'); md.object = cut; md.operation = 'DIFFERENCE'; md.solver = 'EXACT'
    bpy.context.view_layer.objects.active = w; bpy.ops.object.modifier_apply(modifier='cut'); bpy.data.objects.remove(cut)
    bv = w.modifiers.new('bv', 'BEVEL'); bv.width = .0012; bv.segments = 3; bv.limit_method = 'ANGLE'
    w.data.materials.clear(); w.data.materials.append(bpy.data.objects['CONSOLE'].data.materials[0])
    for f in w.data.polygons: f.use_smooth = True
    w.data.set_sharp_from_angle(angle=math.radians(40))
for o in bpy.data.objects:            # light rings glow but do not mirror in the gloss panel
    if 'LIGHT' in o.name: o.visible_glossy = False
for o in bpy.data.objects:
    if o.name in LIFT: o.location.z += LIFT[o.name] * .001

# camera: 3/4 from the passenger side, above
if os.environ.get('CAM'): loc, tgt, LENS = json.loads(os.environ['CAM'])
else: loc, tgt, LENS = (-80, 2050, 2250), (-560, 0, 950), 50
cam = scene3.cam(loc, tgt, LENS)

if os.environ.get('AUTO') == '1':        # place parts bottom-up: each at the lowest lift (>= its minimum) whose silhouette clears every placed part
    from PIL import Image, ImageDraw
    from scipy.ndimage import binary_dilation
    sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = W, H
    bpy.context.view_layer.update(); co = bpy.data.objects['C']; S = 500; SW = int(S * W / H)
    def mask(names, dz):
        im = Image.new('1', (SW, S)); d = ImageDraw.Draw(im)
        for nm in names:
            o = bpy.data.objects[nm]; me = o.data; mw = o.matrix_world
            P = []
            for v in me.vertices:
                w = mw @ v.co; w.z += dz; q = world_to_camera_view(sc, co, w); P.append((q.x * SW, (1 - q.y) * S))
            for f in me.polygons: d.polygon([P[i] for i in f.vertices], fill=1)
        return np.asarray(im)
    # (parts, minimum lift, part it must sit above in the stack: it mounts on that part)
    ORDER = [(['CONSOLE_FOOT'], 0, None), (['CONSOLE_STEM'], 120, 'CONSOLE_FOOT'), (['CONSOLE', 'WELL_0', 'WELL_1'], 350, 'CONSOLE_STEM'),
             (['CUP_0'], 0, 'CONSOLE'), (['CUP_1'], 0, 'CONSOLE'), (['CONSOLE_STRIP'], 0, 'CONSOLE'), (['CONSOLE_PANEL'], 0, 'CONSOLE_STRIP'),
             (['CLIMATE_POD'], 0, 'CONSOLE'), (['CONSOLE_LID', 'LID_STITCH'], 0, 'CONSOLE'),
             (['CUP_LIGHT_0'], 0, 'CONSOLE_PANEL'), (['CUP_LIGHT_1'], 0, 'CONSOLE_PANEL'), (['DIAL_LIGHT'], 0, 'CONSOLE_PANEL'),
             (['CUP_RING_0'], 0, 'CUP_LIGHT_0'), (['CUP_RING_1'], 0, 'CUP_LIGHT_1'), (['DRIVE_DIAL'], 0, 'DIAL_LIGHT'),
             (['CLIMATE_KNOB_0'], 0, 'CLIMATE_POD'), (['CLIMATE_KNOB_1'], 0, 'CLIMATE_POD'), (['CLIMATE_KNOB_2'], 0, 'CLIMATE_POD')]
    for o in bpy.data.objects:
        if o.name in LIFT: o.location.z -= LIFT[o.name] * .001          # back to assembled
    bpy.context.view_layer.update()
    placed = np.zeros((S, SW), bool); out = {}; floor = 0
    for names, mn, ref in ORDER:
        lift = max(mn, out[ref] + 40 if ref else 0)
        while True:
            m = mask(names, lift * .001)
            if not (binary_dilation(m, iterations=4) & placed).any(): break
            lift += 10
        placed |= m
        for nm in names: out[nm] = lift
        print('PLACED', names[0], lift, flush=True)
    print('LIFTS', json.dumps(out)); sys.exit(0)

if PROBE:                                 # silhouette overlap check between parts, no render
    from PIL import Image, ImageDraw
    sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = W, H
    bpy.context.view_layer.update(); co = bpy.data.objects['C']
    groups = {'LID_STITCH': 'CONSOLE_LID', 'WELL_0': 'CONSOLE', 'WELL_1': 'CONSOLE'}
    masks = {}; S = 300
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name not in LIFT: continue
        g = groups.get(o.name, o.name); me = o.data
        P = [world_to_camera_view(sc, co, o.matrix_world @ v.co) for v in me.vertices]
        P = [(q.x * S * W / H, (1 - q.y) * S) for q in P]
        im = masks.get(g) or Image.new('1', (int(S * W / H), S)); d = ImageDraw.Draw(im)
        for f in me.polygons: d.polygon([P[i] for i in f.vertices], fill=1)
        masks[g] = im
    A = {k: np.asarray(v) for k, v in masks.items()}; ks = sorted(A)
    for k in ks:
        ys, xs = np.nonzero(A[k]); print('BOX', k, xs.min(), xs.max(), ys.min(), ys.max()) if len(xs) else print('EMPTY', k)
    from scipy.ndimage import binary_dilation
    for i, a in enumerate(ks):
        da = binary_dilation(A[a], iterations=1)
        for b in ks[i + 1:]:
            n = int((da & A[b]).sum())
            if n: print('OVERLAP', a, b, n)
    sys.exit(0)
a = math.atan2(tgt[1] - loc[1], tgt[0] - loc[0])
d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-d.y, d.x, 0)); c = Vector((-.56, 0, .72))
scene3.sweep(scene3.studio(scene3.CW[CW]['bg']), a)
scene3.area(c - d * 1.4 + Vector((0, 0, 2.6)) + s * .7, c, 2.6, 2.0, 150)               # large soft key, above and to the side
scene3.area(c + s * 3.0 + Vector((0, 0, 1.2)), c, .9, 3.0, 70, (1, .97, .93))          # weaker fill
scene3.area(c - s * 3.0 + d * .8 + Vector((0, 0, 1.6)), c, .5, 3.4, 90, (.93, .97, 1))  # thin rim from behind
scene3.area(c + d * 2.8 + Vector((0, 0, 2.4)), c, 3.2, .6, 15)                          # top strip for the gloss panel
sc = bpy.context.scene; sc.view_settings.exposure = float(os.environ.get("EXPO", "-0.7"))
scene3.render(OUT + '.png', W, H, SPP, .02)

# part centres in image %, for the page dots
sc.render.resolution_x, sc.render.resolution_y = W, H
co = bpy.data.objects['C'] if 'C' in bpy.data.objects else cam
res = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.name not in LIFT: continue
    V = np.array([o.matrix_world @ v.co for v in o.data.vertices])
    p = Vector(V.mean(0)); q = world_to_camera_view(sc, co, p)
    res[o.name] = [round(q.x * 100, 2), round((1 - q.y) * 100, 2)]
json.dump(res, open(OUT + '.json', 'w'), indent=1)
print('centres', res)
