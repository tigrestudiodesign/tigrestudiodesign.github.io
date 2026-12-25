"""CABINA 01 film shot: the centre console coming apart on one vertical axis, from the fixed v3_C model.
Same parts, part numbers, offsets, materials (SIGNAL) and studio as tools/cabina_v3_exploded.py (the page's FIG in 08);
only the explode amount and the camera move: the console starts assembled and the camera eases from a lower, closer
3/4 to the page's exploded view while the twelve part numbers separate.
Needs Henry's v3_C scripts in /home/claude/cab (Drive v3_C_1_scripts_ui_drawings.zip + v3_C_4_tex.zip, then
python3 tools/cabina_v3_tex.py <repo> /home/claude/cab).
usage: FN=48 FSPP=10 python3.11 tools/film/cabina_console_explode.py OUTDIR [first last]   (env FW FH for a test size)
"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import cabina_v3_formfix as FF
import numpy as np, bpy
from mathutils import Vector
M, shot4 = FF.M, FF.shot4
LIFT = 360
GROUPS = {   # make-table number: (parts, z offset mm), exactly as tools/cabina_v3_exploded.py
    '01': (['CONSOLE'], 0), '12': (['CONSOLE_PANEL'], 70), '03': (['CONSOLE_STRIP'], 130),
    '04': (['CUP_RING_0', 'CUP_RING_1'], 200), '05': (['CUP_0', 'CUP_1', 'CUP_LIGHT_0', 'CUP_LIGHT_1'], 270),
    '07': (['DIAL_LIGHT'], 190), '06': (['DRIVE_DIAL'], 290), '08': (['CLIMATE_POD'], 180),
    '09': (['CLIMATE_KNOB_0', 'CLIMATE_KNOB_1', 'CLIMATE_KNOB_2'], 290), '02': (['CONSOLE_LID', 'LID_STITCH'], 350),
    '10': (['CONSOLE_STEM'], -160), '11': (['CONSOLE_FOOT'], -340)}
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
FN = int(os.environ.get('FN', 48)); SPP = int(os.environ.get('FSPP', 10))
W, H = int(os.environ.get('FW', 1280)), int(os.environ.get('FH', 720))
first = int(sys.argv[2]) if len(sys.argv) > 2 else 0; last = int(sys.argv[3]) if len(sys.argv) > 3 else FN - 1
full = dict(M.PARTS); sub = {}; DZ = {}
for num, (parts, dz) in GROUPS.items():
    for p in parts:
        V, F, U, mt, sh = full[p]
        if num in ('10', '11'): mt = 'SATIN_DARK'
        sub[p] = (V + [0, 0, LIFT - 340], F, U, mt, sh); DZ[p] = dz        # assembled; offsets applied per frame
M.PARTS.clear(); M.PARTS.update(sub)
shot4.reset(); mats = FF.materials('SIGNAL'); shot4.build(mats, ())
M.PARTS.clear(); M.PARTS.update(full)
OB = {p: bpy.data.objects[p] for p in sub}
# the foot plate and stem drop below the sweep's z=0 when exploded: lift the whole stack by the foot's travel so it stays on the floor
def ss(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
tgt1 = Vector((-540, 0, 270 + LIFT - 340)); EL1, AZ1, D1 = 26, -62, 5000
tgt0 = Vector((-540, 0, 420)); EL0, AZ0, D0 = 18, -38, 2750
sc = bpy.context.scene
cam = shot4.cam((0, 0, 0), (1, 0, 0), 48)
cam.data.shift_x = -0.2
c = Vector((-.54, 0, (300 + LIFT) / 1000))
def place(t):
    e = ss((t - .12) / .7); k = ss(t)
    for p, o in OB.items(): o.location = (0, 0, (DZ[p] + 340) * e * .001)   # foot plate (-340) stays on the floor
    EL = EL0 + (EL1 - EL0) * k; AZ = AZ0 + (AZ1 - AZ0) * k; D = D0 + (D1 - D0) * k
    tg = tgt0 + (tgt1 + Vector((0, 0, 340)) - tgt0) * k
    loc = Vector((tg.x + D * math.cos(math.radians(EL)) * math.cos(math.radians(AZ)), tg.y + D * math.cos(math.radians(EL)) * math.sin(math.radians(AZ)), tg.z + D * math.sin(math.radians(EL))))
    cam.data.shift_y = .05 * k                           # stack sinks a little in frame as it grows, clear of the head_top headline
    cam.location = loc * .001; cam.rotation_euler = (tg - loc).to_track_quat('-Z', 'Y').to_euler()
    return loc, tg
loc, tg = place(1.0)
ang = math.atan2(tg.y - loc.y, tg.x - loc.x)
d = Vector((math.cos(ang), math.sin(ang), 0)); s = Vector((-d.y, d.x, 0))
sw = shot4.studio(shot4.CW["SIGNAL"]["bg"], k=.45)
sw.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*shot4.lin('8A8A8E'), 1)
shot4.sweep(sw, ang)
A = shot4.area
cc = c + Vector((0, 0, .17))
A(cc - d * 1.0 - s * 1.9 + Vector((0, 0, 1.8)), cc, 2.4, 1.6, 110, (1, .97, .93))
A(cc - d * 1.6 + s * 1.8 + Vector((0, 0, .6)), cc, 2.6, 2.6, 25, (.95, .97, 1))
A(cc + d * 1.4 + s * .5 + Vector((0, 0, 1.3)), cc, .25, 2.2, 70)
sc.view_settings.exposure = 0
for i in range(first, last + 1):
    t = i / max(FN - 1, 1); place(t); bpy.context.view_layer.update()
    shot4.render(f'{OUT}/cx_{i:03d}.png', W, H, SPP, .05)
