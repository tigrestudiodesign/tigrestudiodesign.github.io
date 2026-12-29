"""CABINA 01 v3_C · pedal detail (Dec 29 2026), on top of tools/cabina_v3_pedals.py (r13).
The r13 check named two weak details: the brake arm was a thin round rod that landed on the pad like a stalk, and the
accelerator's hinge housing was a tall plain box standing on the floor mat's piping.
- BRAKE: the arm becomes a flat stamped blade (oval section, 9 x 22 mm) that lands on a backing plate across the back
  of the pad, through a clevis block at the middle of the pad's top edge.
- ACCELERATOR: the hinge barrel stays at the pad's lower end; two short side links carry it down and forward to a low,
  tapered, rounded hinge block that stands on the floor carpet ahead of the mat edge (the mat and its piping are not
  touched). The heel plate under the mat is dropped (it was hidden under the mat in every view).
The pads, cabin, camera, light and materials are unchanged. Shipped as img/r14_*.webp.
usage: python3.11 tools/cabina_v3_pedals2.py SIGNAL [W H SPP] [out] [view]   (env as cabina_v3_pedals.py)
"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cabina_v3_pedals as PD
import numpy as np
M = PD.M; P = PD.P; FF = PD.FF; shot4 = PD.shot4
from geom import smooth_open
unit, toe_x, addm = PD.unit, PD.toe_x, PD.addm
D, UP, FWD = PD.D, PD.UP, PD.FWD
SIDE = np.array([0, 1.0, 0])
def floor_z(x):                               # toe-board / floor surface height at x (TOEBOARD profile, inverse of toe_x)
    tp = np.array([(-10, 4), (120, 14), (236, 96), (296, 300)], float)
    return float(np.interp(x, tp[:, 0], tp[:, 1]))
def lathe_part(name, c, axis, prof, mat, n=48, sharp=60):
    V, F, U = M.lathe(list(c), list(axis), prof, n); M.add("_tmp", V, F, U, mat, sharp); P[name] = M.PARTS.pop("_tmp")

for k in ("PEDAL_ARM_BRAKE", "PEDAL_MOUNT_BRAKE", "PEDAL_HEEL_PLATE", "PEDAL_HINGE_HOUSING", "PEDAL_HINGE"):
    P.pop(k, None)

# ---------------- BRAKE: flat blade arm, backing plate, clevis boss on the pad centre line
c = np.array([80, 420, 190.]); y = c[1]
vv = np.cross(D, SIDE); vv = vv if vv[2] > 0 else -vv          # pad's long (up) axis in its own plane
back = c - FWD * .3                                           # the pad pillow runs from c towards the driver: its back face is at c
fr = (back, SIDE, vv, FWD)
m, uv = M.pillow(70, 46, 3, 6, 0, fr, lip=1.5); addm("PEDAL_PLATE_BRAKE", m, uv, "METAL", 50)
# clevis block on the pad's centre line, behind the top edge and standing 7 mm proud of it: the arm lands here
fr = (c + UP * 33 + D * 9.5, SIDE, vv, FWD)                   # front face flush with the pad face, so it sits on the top edge's centre
m, uv = M.pillow(32, 22, 15, 6, 0, fr, lip=3); addm("PEDAL_CLEVIS_BRAKE", m, uv, "METAL", 50)
lathe_part("PEDAL_CLEVIS_PIN", c + UP * 38 + FWD * 1.5 - SIDE * 17.5, SIDE, [(0, 0), (3.2, 0), (3.6, .6), (3.6, 34.4), (3.2, 35), (0, 35)], "METAL", 32)
p0 = c + UP * 38 + FWD * 3.5
BOX_Z = PD.BOX_Z; top = np.array([toe_x(BOX_Z) - 40, y, BOX_Z - 6])
s = p0 + UP * 4                                               # the blade rises in the pad's own plane from the clevis
ctrl = [s, s + UP * 40, s + UP * 95 + FWD * 4, (s + top) / 2 + np.array([-28, 0, 40]), top + np.array([-26, 0, -18]), top]
path = smooth_open(np.array([p0 - UP * 4] + ctrl), 64)
m, uv = M.tube(path, 4.6, 24); Vt = np.asarray(m.vertices, float)
# oval blade: widen across the car (y) with a taper, 22 mm at the pad -> 16 mm at the pivot
tt = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; tt /= tt[-1]
from scipy.spatial import cKDTree
idx = cKDTree(path).query(Vt)[1]; wide = (11.0 - 3.0 * tt[idx]) / 4.6
Vt[:, 1] = y + (Vt[:, 1] - y) * wide; m.vertices = Vt; addm("PEDAL_ARM_BRAKE", m, uv, "METAL", 60)

# ---------------- ACCELERATOR: hinge barrel at the pad end, two side links, low tapered hinge block on the carpet
ca = np.array([95, 290, 150.]); ya = ca[1]
B = ca - UP * 95 + FWD * 7                                    # barrel axis, just behind the pad's lower end
lathe_part("PEDAL_HINGE", [B[0], ya - 41, B[2]], SIDE, [(0, 0), (7, 0), (8, 1.2), (8, 80.8), (7, 82), (0, 82)], "METAL")
X0, X1 = 78.0, 134.0                                          # block footprint along x: mat edge is at x 60, piping to ~57
zb = floor_z(X0) - 1.5; H = 36.0
# tapered block: lofted rounded-rect sections, wide and long at the floor, narrower at the top, all edges rounded
def rr(cx, cz, w, l, r, n=16):
    pts = []
    for (sx, sy), a0 in (((1, 1), 0), ((-1, 1), 90), ((-1, -1), 180), ((1, -1), 270)):
        for a in np.linspace(math.radians(a0), math.radians(a0 + 90), n):
            pts.append((cx + sx * (l / 2 - r) + r * math.cos(a), sy * (w / 2 - r) + r * math.sin(a)))
    return np.array(pts)
secs = []
levels = [(0.0, 0), (.08, 0), (.55, .35), (.85, .62), (.96, .82), (1.0, 1.0)]
for f, inset in levels:
    z = zb + H * f
    l = (X1 - X0) * (1 - .38 * f) - 2 * 4 * inset; w = 74 * (1 - .22 * f) - 2 * 4 * inset
    cx = X0 + (X1 - X0) * .5 - (X1 - X0) * .19 * f           # leans back towards the pad
    q = rr(cx, 0, max(w, 8), max(l, 8), min(9, max(w, 8) / 2 - .5, max(l, 8) / 2 - .5))
    secs.append(np.c_[q[:, 0], ya + q[:, 1], np.full(len(q), z)])
from geom import loft, orient_out
m, uv, _ = loft(secs); orient_out(m); addm("PEDAL_HINGE_BLOCK", m, uv, "METAL", 40)          # cast and brushed alloy, so its taper reads on the dark carpet
# pivot pin through the block top, along y, and two flat links from the pin up to the barrel
pin = np.array([X0 + (X1 - X0) * .5 - (X1 - X0) * .19 - 4, ya, zb + H - 6])
lathe_part("PEDAL_BLOCK_PIN", [pin[0], ya - 38, pin[2]], SIDE, [(0, 0), (6, 0), (6.5, 1), (6.5, 75), (6, 76), (0, 76)], "METAL")
for sy in (-1, 1):
    yy = ya + sy * 33                                         # just outside the 52 mm pad, so the links show beside it
    a = np.array([pin[0], yy, pin[2]]); b = np.array([B[0], yy, B[2]])
    path = np.array([a + (b - a) * t for t in np.linspace(0, 1, 12)])
    m, uv = M.tube(path, 7, 20); Vt = np.asarray(m.vertices, float); Vt[:, 1] = yy + (Vt[:, 1] - yy) * (4.5 / 7); m.vertices = Vt
    addm(f"PEDAL_LINK_{'L' if sy > 0 else 'R'}", m, uv, "METAL", 60)

if __name__ == '__main__':
    a = sys.argv; cw = a[1]
    w, h, spp = (int(a[2]), int(a[3]), int(a[4])) if len(a) > 4 else (800, 667, 32)
    out = a[5] if len(a) > 5 else 'v3/pedals2'
    view = a[6] if len(a) > 6 else 'hero4'
    FF.go2(cw, [view], w, h, spp, .03, out)
