"""CABINA 01 v3_C · pedals mounted (Dec 29 2026). In Henry's v3_C model the accelerator and brake are two pads
(PEDAL_ACCEL, PEDAL_BRAKE) placed in the footwell with nothing holding them, so in the hero they read as loose
tiles over the footwell.
This adds the plain mechanism every car has, no styling, and leaves the pads exactly where Henry put them:
- BRAKE: a hanging arm behind the pad that curves up and forward to a pivot in a pedal box bolted to the toe board
  under the dash (flange and four bolts).
- ACCELERATOR: floor-hinged (organ type): a hinge barrel along the pad's lower edge in a housing on the floor
  (the brushed heel plate under it ends up hidden under the floor mat in this cabin).
Everything else is the r10 hero (hero4 chain): same model, camera, light and materials. Shipped as img/r13_*.webp.
usage: python3.11 tools/cabina_v3_pedals.py SIGNAL [W H SPP] [out] [view]
env as tools/cabina_v3_hero4.py (r10: CAB_LENS=44 CAB_SX=-.08 CAB_SY=-.03, 1600 x 1334, 96 spp)
"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cabina_v3_hero4 as H4
import numpy as np
M = sys.modules['model3']; P = H4.P; FF = H4.FF; shot4 = H4.shot4
from geom import smooth_open

def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
D = unit([-.82, 0, .57])                       # pad normal in model3 (faces the driver)
UP = np.array([.57, 0, .82])                   # pad long axis
FWD = -D                                       # from the pad face towards the toe board

def toe_x(z):                                  # toe-board surface x at height z (model3 TOEBOARD profile)
    tp = np.array([(-10, 4), (120, 14), (236, 96), (296, 300), (318, 560), (322, 730)], float)
    return float(np.interp(z, tp[:, 1], tp[:, 0]))

def addm(name, m, uv, mat, sharp=38):
    P[name] = (np.asarray(m.vertices, float), np.asarray(m.faces, int), np.asarray(uv, float), mat, sharp)

BOX_Z = 452                                    # pedal-box centre height, under the dash top
for nm, c, attach in (("BRAKE", np.array([80, 420, 190.]), 0),):
    y = c[1]
    p0 = c + UP * attach + FWD * 1.0           # just behind the pad face (pad is 10 mm thick along D)
    top = np.array([toe_x(BOX_Z) - 40, y, BOX_Z - 6])
    ctrl = [p0, p0 + FWD * 22, p0 + FWD * 30 + UP * 70, (p0 + top) / 2 + np.array([-28, 0, 40]), top + np.array([-26, 0, -18]), top]
    path = smooth_open(np.array(ctrl), 48)
    m, uv = M.tube(path, 9, 24); addm("PEDAL_ARM_" + nm, m, uv, "METAL", 60)
    # pad mount: a flat boss on the back of the pad where the arm lands
    V, F, U = M.lathe(list(p0 + D * 1.0), list(FWD), [(0, 0), (17, 0), (17, 3), (14, 6), (9, 9), (0, 9)], 48); M.add("_tmp", V, F, U, "METAL", 60)
    P["PEDAL_MOUNT_" + nm] = M.PARTS.pop("_tmp")
    # pivot boss through the arm top, along Y
    V, F, U = M.lathe([top[0], y - 22, top[2]], [0, 1, 0], [(0, 0), (12, 0), (14, 2), (14, 42), (12, 44), (0, 44)], 48); M.add("_tmp", V, F, U, "METAL", 60)
    P["PEDAL_PIVOT_" + nm] = M.PARTS.pop("_tmp")

# accelerator: floor-hinged (organ type). A hinge housing on a heel plate on the floor carpet, a hinge barrel along Y
# at the pad's lower edge, so the pad is carried from below instead of floating.
c = np.array([95, 290, 150.]); B = c - UP * 95 + FWD * 5
fr = (np.array([30, 290, 0.]), np.array([0, 1.0, 0]), np.array([1.0, 0, 0]), np.array([0, 0, 1.0]))
m, uv = M.pillow(104, 132, 5, 16, 0, fr, lip=2.5); addm("PEDAL_HEEL_PLATE", m, uv, "METAL", 50)
fr = (np.array([B[0] + 4, 290, 6.]), np.array([0, 1.0, 0]), np.array([1.0, 0, 0]), np.array([0, 0, 1.0]))
m, uv = M.pillow(64, 44, B[2] - 6 - 4, 8, 0, fr, lip=5); addm("PEDAL_HINGE_HOUSING", m, uv, "SATIN_DARK", 50)
V, F, U = M.lathe([B[0], 290 - 36, B[2]], [0, 1, 0], [(0, 0), (8, 0), (9, 1.5), (9, 70.5), (8, 72), (0, 72)], 48); M.add("_tmp", V, F, U, "METAL", 60)
P["PEDAL_HINGE"] = M.PARTS.pop("_tmp")

# one pedal box across both pivots, bolted to the toe board
xb = toe_x(BOX_Z)
fr = (np.array([xb - 52, 420, BOX_Z - 34.]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0]), np.array([1.0, 0, 0]))
m, uv = M.pillow(110, 70, 70, 14, 0, fr, lip=6); addm("PEDAL_BOX", m, uv, "SATIN_DARK", 50)
fr = (np.array([xb - 8, 420, BOX_Z - 34.]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0]), np.array([1.0, 0, 0]))
m, uv = M.pillow(150, 100, 14, 10, 0, fr, lip=3); addm("PEDAL_FLANGE", m, uv, "SATIN_DARK", 50)
for i, (yy, zz) in enumerate(((358, BOX_Z - 76), (482, BOX_Z - 76), (358, BOX_Z + 8), (482, BOX_Z + 8))):
    V, F, U = M.lathe([xb - 10, yy, zz], [-1, 0, 0], [(0, 0), (7, 0), (7, 3), (5.5, 5), (0, 5.5)], 32); M.add("_tmp", V, F, U, "METAL", 60)
    P[f"PEDAL_BOLT_{i}"] = M.PARTS.pop("_tmp")

shot4.V['pedals'] = ((-420, 760, 520), (150, 360, 230), 40, None, None) + shot4.V['hero'][5:]
shot4.V['hero4p'] = shot4.V['hero4']

if __name__ == '__main__':
    a = sys.argv; cw = a[1]
    w, h, spp = (int(a[2]), int(a[3]), int(a[4])) if len(a) > 4 else (800, 667, 32)
    out = a[5] if len(a) > 5 else 'v3/pedals'
    view = a[6] if len(a) > 6 else 'hero4'
    FF.go2(cw, [view], w, h, spp, .03, out)
