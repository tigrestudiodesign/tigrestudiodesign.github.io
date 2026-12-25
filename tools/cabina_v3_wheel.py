"""CABINA 01 v3_C · steering wheel resolved (Dec 2026). Answers the FORM note "the wheel reads slightly toy-like":
model3's wheel is a round 32 mm tube on a squircle path, held by four thin polished bars.
Runs on top of tools/cabina_v3_capfix.py + tools/cabina_v3_formfix.py and Henry's v3_C scripts in /home/claude/cab
(unchanged): model3 builds the parts, formfix fixes the pod neck and the trims, this script swaps the wheel.

Same rim centreline, column, airbag, switch pads and LEDs as model3. What changes:
1. GRIP SECTION. Not a round tube: a soft oval (superellipse section, exponent 2.6), 30 x 36 mm on the grips,
   21 x 30 mm across the top and bottom, so the rim is thick where the hands are and slim where the eye passes.
   Thumb rests at 9 and 3: the inner side of each grip swells 14 mm (and 4 mm toward the driver) just above the spoke.
2. PART BREAK. The orange grip leather and the dark perforated leather meet at a 1.2 mm groove (the wrap seam),
   not at a colour change on a smooth tube.
3. SPOKES. The four 15 mm polished bars go. Two broad blades (76 mm at the hub, 50 mm mid-span, flaring to 62 mm into
   the rim) and one lower blade (84 -> 54 -> 66 mm), 13-14 mm thick with rounded edges, brushed and clear anodised
   like the console strips (TRIM_SATIN). Each blade runs into the rim centreline, so there is no gap at the joint.
4. HUB. A dark satin hub shell 22 mm larger than the airbag cover sits behind it: the cover reads as its own part.

usage: python3.11 tools/cabina_v3_wheel.py SIGNAL hero,wheel [W H SPP] [out]
"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cabina_v3_formfix as FF
import numpy as np
M = FF.M; P = M.PARTS
from geom import rrect, superellipse, resample, orient_out
loft = M.loft; WC = M.WC; PKG = M.PKG; smooth = M.smooth; unit = M.unit

for k in [k for k in P if k.startswith('YOKE_SPOKE') or k in ('YOKE_RIM', 'YOKE_STITCH')]: del P[k]

tilt = math.radians(PKG["SW_TILT"]); axis = np.array([math.cos(tilt), 0, -math.sin(tilt)])
u = np.array([0, 1.0, 0]); v = np.cross(axis, u); v = v if v[2] > 0 else -v

# --- rim centreline exactly as model3, sampled finer (about 1.1 mm a step) so the seam groove is sharp
N = 900
b = resample(np.c_[superellipse(1, 1, 3.0, 6000)], 300); rim = np.c_[b[:, 0] * 184, b[:, 1] * 152 + 4]
rim[:, 1] = np.where(rim[:, 1] < -118, -118 + (rim[:, 1] + 118) * .35, rim[:, 1])
for _ in range(6): rim = (np.roll(rim, 1, 0) + rim * 2 + np.roll(rim, -1, 0)) / 4
rim = resample(rim, N)
C3 = WC + np.outer(rim[:, 0], u) + np.outer(rim[:, 1], v)
tg = unit(np.roll(C3, -1, 0) - np.roll(C3, 1, 0)); inn = np.cross(tg, axis); inn = inn * np.sign(((WC - C3) * inn).sum(1))[:, None]
x, z = np.abs(rim[:, 0]), rim[:, 1]
gw = smooth(110, 165, x)                                     # 0 top/bottom .. 1 on the grips
ar = 10.5 + 4.5 * gw                                             # radial half size (in the wheel plane)
ax = 15 + 3 * gw                                             # axial half size
# thumb rests above the 3/9 spoke. The swell is laid out in ARC LENGTH along the rim (not in x/z, which bunches up
# where the squircle turns its corner): a 20 mm plateau with a 40 mm smootherstep ramp each side, so the outline
# eases in with no crease at the onset (b93 retry: the first version's narrow lobe kinked at 200 %).
_d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C3, axis=0), axis=1))]; _L = _d[-1] + np.linalg.norm(C3[0] - C3[-1])
def _sst(t): t = np.clip(t, 0, 1); return t * t * t * (t * (6 * t - 15) + 10)
thumb = np.zeros(N)
for sgn in (-1, 1):
    side = (np.sign(rim[:, 0]) == sgn) & (np.abs(rim[:, 0]) > 150)
    ic = np.nonzero(side)[0][np.argmin(np.abs(z[side] - 38))]
    dd = np.abs(_d - _d[ic]); dd = np.minimum(dd, _L - dd)
    thumb = np.maximum(thumb, 12 * (1 - _sst((dd - 10) / 40)))
grip_mask = (x > 128) & (np.abs(z) < 92)
# seam groove: where the leather changes, the section necks in by 1.2 mm over about 2.5 mm
ch = np.nonzero(grip_mask != np.roll(grip_mask, 1))[0]
d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C3, axis=0), axis=1))]; L = d[-1] + np.linalg.norm(C3[0] - C3[-1])
neck = np.zeros(N)
for c in ch:
    dd = np.abs(d - (d[c] + d[c - 1]) / 2); dd = np.minimum(dd, L - dd); neck = np.maximum(neck, np.exp(-(dd / 1.0) ** 2))
a = np.linspace(0, 2 * math.pi, 48, endpoint=False); ca, sa = np.cos(a), np.sin(a)
pw = 2 / 2.6
cs, ss = np.sign(ca) * np.abs(ca) ** pw, np.sign(sa) * np.abs(sa) ** pw
secs = []
for i in range(N):
    # the swell offsets the whole inner half with a weight that is smooth all round the section (no onset line)
    r_in = ar[i] + thumb[i] * ((1 + ca) / 2) ** 3
    sc = 1 - 1.2 / 15 * neck[i]
    a_x = ax[i] + 4 * thumb[i] / 12 * ((1 - sa) / 2) ** 3 * ((1 + ca) / 2)   # and a little toward the driver
    secs.append(C3[i] + sc * (np.outer(cs * r_in, inn[i]) + np.outer(ss * a_x, axis)))
secs.append(secs[0])
m, uv, f = loft(secs, cap=False); M.orient_tube(m, C3)
fi = f[:, 0].astype(int) % N
M.add("YOKE_RIM", m.vertices, m.faces, uv, [("ACCENT_LEATHER", "PERF_DARK"), grip_mask[fi].astype(int)], 50)
# stitch on the inner edge of the grips only (the wrap seam sits on the inside)
idx = np.nonzero(grip_mask)[0]
runs = np.split(idx, np.nonzero(np.diff(idx) > 1)[0] + 1)
st = []
for r in runs:
    r = r[6:-6]
    if len(r) < 10: continue
    pp = C3[r] + inn[r] * (ar[r] + thumb[r] + .15)[:, None]; st.append(M.stitches(pp, inn[r], 6, 5))
M.add_stitch("YOKE_STITCH", st, "THREAD_T")

# --- spokes: broad brushed blades into the rim centreline
def blade(name, p0, p1, w0, wm, w1, th0, th1, back=5):
    S = []; dv = unit(p1 - p0); side = unit(np.cross(dv, axis))
    for t in np.linspace(0, 1, 40):
        w = w0 + (wm - w0) * smooth(0, .55, t) + (w1 - wm) * smooth(.7, 1, t) ** 1.5
        th = th0 + (th1 - th0) * t; pr = rrect(w, th, th * .46, 48)
        c = p0 + (p1 - p0) * t + axis * (back * math.sin(t * math.pi * .9))
        S.append(c + np.outer(pr[:, 0], side) + np.outer(pr[:, 1], axis))
    mm, uv_, _ = loft(S); orient_out(mm); M.addm(name, mm, uv_, "TRIM_SATIN", 40)
for s in (-1, 1):
    blade(f"YOKE_SPOKE_{s}", WC + u * s * 52 + v * 2 + axis * 6, WC + u * s * 184 + v * 4, 76, 50, 62, 14, 13)
ib = np.argmin(np.abs(rim[:, 0]) + (rim[:, 1] > 0) * 1e3)    # rim bottom centre
blade("YOKE_SPOKE_B", WC - v * 44 + axis * 6, C3[ib], 84, 54, 66, 13, 12, back=4)

# --- hub shell behind the airbag cover
m, uv = M.pillow(190, 140, 30, 52, 4, (WC + axis * 20, u, v, -axis), lip=10); M.addm("YOKE_HUB_SHELL", m, uv, "SATIN_DARK")
loc = WC - axis * 820 + u * 330 + v * 230; tgt = WC + axis * 10 - v * 8
FF.shot4.V['wheel2'] = (tuple(loc), tuple(tgt), 46, 8, tuple(WC - v * 10), FF.shot4.DS + ('SEAT_CUSHION$',) + FF.RF + FF.DD, 'studio')
Tg = WC + u * 172 + v * 46; FF.shot4.V['grip'] = (tuple(Tg - axis * 430 + u * 120 + v * 150), tuple(Tg - u * 8), 60, 5.6, tuple(Tg), FF.shot4.DS + ('SEAT_CUSHION$',) + FF.RF + FF.DD, 'studio')
print('wheel parts', sorted(k for k in P if k.startswith('YOKE')))

if __name__ == '__main__':
    a = sys.argv; cw, views = a[1], a[2].split(',')
    w, h, spp = (int(a[3]), int(a[4]), int(a[5])) if len(a) > 5 else (1600, 900, 64)
    out = a[6] if len(a) > 6 else 'v3/wheel'
    FF.go2(cw, views, w, h, spp, .03, out)
