"""CABINA 01 v3_C · centre console exploded on one vertical axis, from the fixed model (Dec 2026).
Geometry: Henry's model3 (v3_C) + tools/cabina_v3_capfix.py + tools/cabina_v3_formfix.py, so it shows the gloss top as
its own part with the 1.0 mm gap, the flat 8 mm brushed strips and satin cup rings (no round trims). Materials and
studio come from scene3/shot4 (SIGNAL). Writes the render and the 2D callout anchors (fractions of the frame) per part
number of the make table.
usage: python3.11 tools/cabina_v3_exploded.py [SIZE SPP] [out]
"""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cabina_v3_formfix as FF
import numpy as np, bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
M, shot4 = FF.M, FF.shot4
LIFT = 360                                                   # whole stack up, so the foot plate stands on the sweep
GROUPS = {   # make-table number: (parts, z offset mm)
    '01': (['CONSOLE'], 0), '12': (['CONSOLE_PANEL'], 70), '03': (['CONSOLE_STRIP'], 130),
    '04': (['CUP_RING_0', 'CUP_RING_1'], 200), '05': (['CUP_0', 'CUP_1', 'CUP_LIGHT_0', 'CUP_LIGHT_1'], 270),
    '07': (['DIAL_LIGHT'], 190), '06': (['DRIVE_DIAL'], 290), '08': (['CLIMATE_POD'], 180),
    '09': (['CLIMATE_KNOB_0', 'CLIMATE_KNOB_1', 'CLIMATE_KNOB_2'], 290), '02': (['CONSOLE_LID', 'LID_STITCH'], 350),
    '10': (['CONSOLE_STEM'], -160), '11': (['CONSOLE_FOOT'], -340)}
a = sys.argv; size = int(a[1]) if len(a) > 1 else 1600; spp = int(a[2]) if len(a) > 2 else 64; out = a[3] if len(a) > 3 else 'v3/form'
os.makedirs(out, exist_ok=True)
full = dict(M.PARTS); sub = {}
for num, (parts, dz) in GROUPS.items():
    for p in parts:
        V, F, U, mt, sh = full[p]
        if num in ('10', '11'): mt = 'SATIN_DARK'                  # make table: powder-coated stem, e-coated foot plate
        sub[p] = (V + [0, 0, dz + LIFT], F, U, mt, sh)
M.PARTS.clear(); M.PARTS.update(sub)
shot4.reset(); mats = FF.materials('SIGNAL'); shot4.build(mats, ())
M.PARTS.clear(); M.PARTS.update(full)
tgt = (-540, 0, 270 + LIFT); EL, AZ, D = 28, -62, 3650
loc = (tgt[0] + D * math.cos(math.radians(EL)) * math.cos(math.radians(AZ)), tgt[1] + D * math.cos(math.radians(EL)) * math.sin(math.radians(AZ)), tgt[2] + D * math.sin(math.radians(EL)))
cam = shot4.cam(loc, tgt, 85)
c = Vector((-.54, 0, (300 + LIFT) / 1000)); ang = math.atan2(tgt[1] - loc[1], tgt[0] - loc[0])
d = Vector((math.cos(ang), math.sin(ang), 0)); s = Vector((-d.y, d.x, 0))
sw = shot4.studio(shot4.CW["SIGNAL"]["bg"], k=.45)                # mid-grey cove (as the first exploded view), so the
sw.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*shot4.lin('8A8A8E'), 1)   # gloss reads black
shot4.sweep(sw, ang)
A = shot4.area
A(c - d * 1.0 - s * 1.9 + Vector((0, 0, 1.8)), c, 2.4, 1.6, 110, (1, .97, .93))       # key, high and to the left
A(c - d * 1.6 + s * 1.8 + Vector((0, 0, .6)), c, 2.6, 2.6, 25, (.95, .97, 1))          # fill
A(c + d * 1.4 + s * .5 + Vector((0, 0, 1.3)), c, .25, 2.2, 70)                        # rim, behind
# (no top light: it mirrored in the gloss top and made it read as metal)
sc = bpy.context.scene; sc.view_settings.exposure = 0
sc.render.resolution_x = size; sc.render.resolution_y = size
bpy.context.view_layer.update()
pts = {}
for num, (parts, dz) in GROUPS.items():
    P = np.vstack([sub[p][0] for p in parts if not p.startswith(('CUP_LIGHT', 'LID_STITCH'))]) * .001
    ctr = P.mean(0); top = P[np.argmax(P[:, 2])]
    q = world_to_camera_view(sc, cam, Vector(ctr)); pts[num] = [round(q.x, 4), round(1 - q.y, 4)]
json.dump(pts, open(f'{out}/exploded_pts.json', 'w'), indent=1)
FF.render(f'{out}/SIGNAL_exploded.png', size, size, spp, .03)
