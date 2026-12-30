"""CABINA 01 v3_C · seat-back shell and cushion panels (Dec 30 2026), on top of tools/cabina_v3_seat.py (r15).
The b203 check held Form at 3 on two named things: the seat-back outer shell read as one plain gloss slab with no
part break or fixings, and the cushion flutes read generic (six equal round tubes).
- SHELL: the shell is rebuilt on Henry's own section (model3.py, same outline and size) with a real 2.4 mm shut-line
  reveal cut into it: one line along each side where the side cheek turns into the back panel, and one across the
  shell near its top, so it reads as a back panel, two side cheeks and a top cap. Two button-head screws per side fix
  the cheeks to the frame at the lower end.
- CUSHION: the insert keeps its outline, piping and length, but the six equal flutes become tailored panels that get
  then one wide flat knee panel (four 54-62 mm channels, a 184 mm knee panel), with flatter crowns, a sharp sewn seam channel between them and a
  topstitch row each side of every seam.
Cabin, camera, light and materials are unchanged. Shipped as img/r16_*.webp.
usage: python3.11 tools/cabina_v3_shell.py SIGNAL [W H SPP] [out] [view]   (env as cabina_v3_pedals.py)
env: SHELL_GROOVE (reveal depth mm, default 2.4), SHELL_X (side line, fraction of half width, default .97: halfway down the side wall)
"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cabina_v3_pedals2 as PD2
import numpy as np
M = PD2.M; P = PD2.P; FF = PD2.FF; shot4 = PD2.shot4
W20 = M.PKG["W20"]; _b = M._b; smooth = M.smooth
GD = float(os.environ.get('SHELL_GROOVE', '2.4')); GX = float(os.environ.get('SHELL_X', '.97'))

def put(name, V, F, U, mat, sharp):
    """add a seat part at both seat positions, like model3 does."""
    for tag, yc in (("", W20), ("_P", -W20)):
        P[name + tag] = (np.asarray(V, float) + [0, yc, 0], np.asarray(F, int), np.asarray(U, float), mat, sharp)

# ------------------------------------------------------------------ CUSHION: tailored panels
E = np.array([86., 140, 196, 254, 316, 500])               # seams; four channels 54 56 58 62 mm, then one 184 mm knee panel, INC kept
assert abs(E[0] - M.INC[0]) < 1e-6 and abs(E[-1] - M.INC[1]) < 1e-6
def body2(L, width, depth, bol, yc, ins, flute, org, adv, fwd, lift, n=340, r0=40, r1=40, head=None):
    """model3.body with the equal-pitch flute replaced by panels between the seams E."""
    MP = M.MP
    T = np.unique(np.r_[np.linspace(0, r0, 24), np.linspace(r0, L - r1, n), np.linspace(L - r1, L, 24),
                        np.concatenate([np.linspace(e - 6, e + 6, 13) for e in E[1:-1]])]); S = []; Q = []
    for t in T:
        w = width(t) / 2; d = depth(t); e0 = min(t, r0); e1 = min(L - t, r1)
        o = (r0 - math.sqrt(max(0, r0 ** 2 - (r0 - e0) ** 2))) + (r1 - math.sqrt(max(0, r1 ** 2 - (r1 - e1) ** 2)))
        a = _b[:, 0] * max(w - o, 3); b = _b[:, 1] * max(d - o * .9, 3); fr = _b[:, 1] > 0; sn = np.abs(a) / w; y = np.abs(a)
        f = np.zeros(MP); ww = smooth(0, 60, t) * smooth(0, 50, L - t)
        f += bol(t) * smooth(.46, .80, sn) * (1 - .92 * smooth(.84, 1.0, sn)) * ww
        Y = yc(t); inm = smooth(ins[0] - 1, ins[0] + 5, t) * (1 - smooth(ins[1] - 5, ins[1] + 1, t))
        lat = np.sqrt(np.clip(1 - ((y - (Y - 42)).clip(0) / 42) ** 2, 0, 1))
        k = int(np.clip(np.searchsorted(E, t) - 1, 0, len(E) - 2)); u = (t - E[k]) / (E[k + 1] - E[k])
        crown = math.sin(math.pi * float(np.clip(u, 0, 1))) ** .32          # flat crown, steep wall into the seam
        f += flute * crown * inm * lat
        for e in E[1:-1]: f -= 2.6 * math.exp(-((t - e) / 1.8) ** 2) * inm * lat   # sewn seam channel
        f -= 5 * np.exp(-((y - Y) / 4.5) ** 2) * smooth(ins[0] - 4, ins[0] + 2, t) * (1 - smooth(ins[1] - 2, ins[1] + 4, t))
        for te in ins: f -= 7.5 * math.exp(-((t - te) / 3.2) ** 2) * (1 - smooth(Y - 1, Y + 4, y))
        b = b + np.where(fr, f * smooth(0, .35, _b[:, 1]), 0)
        c = org + adv * t + fwd * lift(t); S.append(c + np.outer(a, [0, 1, 0]) + np.outer(b, fwd)); Q.append(np.c_[np.full(MP, t), a, b])
    return T, np.array(S), np.array(Q)

TC, SC, QC = body2(M.LC, M.wC, M.dC, M.bC, M.yC, M.INC, 10.0, M.orgC, M.advC, M.upC, M.lC, r0=40, r1=56)
m, uv, f = M.mesh_body(SC); i = np.clip(f[:, 0].astype(int), 0, len(TC) - 1); j = f[:, 1].astype(int) % M.MP
tt = TC[i]; fr = _b[j, 1] > .12; _mid = M._mid; YF, KF = M.YF, M.KF
mi = np.zeros(len(f), int); mi[fr & (_mid[j] > YF) & (tt < 505) & (tt > 40) & (_mid[j] < KF)] = 1
inn_ = fr & (_mid[j] <= YF) & (tt > M.INC[0]) & (tt < M.INC[1]); mi[inn_] = 2
# The PERF insert graphic (texture-lab 01, tiled at scale .56 on model3's planar UV) carries two painted stitch rows per tile,
# 89.3 mm apart along the seat. With the new panel widths they would land mid-panel, so the cushion's UV is remapped
# piecewise along the seat: every seam E[i] maps onto one painted row, the panels stretch between them.
LROW = (.25 + .5 * np.arange(1, len(E) + 1)) / .56 * 100 - 89.3 * 0    # painted rows (mm of UV) 133.9, 223.2 ...
def remap(t):
    return np.interp(t, E, LROW, left=np.nan, right=np.nan)
U = M.planar(QC, uv); tv = U[:, 1] * 100
r = remap(tv); r = np.where(tv < E[0], tv + (LROW[0] - E[0]), np.where(tv > E[-1], tv + (LROW[-1] - E[-1]), r))
U[:, 1] = r / 100
put("SEAT_CUSHION", m.vertices, m.faces, U, [M.SEATM, mi], 60)
M.TC, M.SC, M.QC = TC, SC, QC                      # cabina_v3_seat builds its welts on this surface
CC = (TC, SC, QC); st = []
for e in E[1:-1]:
    for dt in (-7.5, 7.5):                           # on the panel crowns, either side of the seam channel
        ym = M.yC(e) - 12
        p, n = M.line(CC, [(e + dt, y) for y in np.linspace(-ym, ym, 110)], M.upC); st.append(M.stitches(p + n * .15, n))
VV, FFc, o = [], [], 0
for V, F_, _ in st: VV.append(V); FFc.append(F_ + o); o += len(V)
V = np.vstack(VV); put("SEAT_PANEL_STITCH", V, np.vstack(FFc), np.zeros((len(V), 2)), "THREAD_T", 80)

# ------------------------------------------------------------------ SHELL: same outline, reveal lines cut in
wB, dB, lB, orgB, up_ax, fw = M.wB, M.dB, M.lB, M.orgB, M.up_ax, M.fw
TCUT = float(os.environ.get('SHELL_TCUT', '604'))       # cross reveal: back panel / top cap
TS_ = np.unique(np.r_[np.linspace(30, 60, 14), np.linspace(60, 620, 150), np.linspace(620, 664, 18), np.linspace(TCUT - 5, TCUT + 5, 15)])
bb = _b[::2]; NP = len(bb)
def ring(t):
    e = min(t - 30, 664 - t, 44); o = 44 - math.sqrt(max(0, 44 ** 2 - (44 - e) ** 2)); w = wB(t) / 2 + 7 - o
    a_ = bb[:, 0] * w; b_ = np.where(bb[:, 1] > 0, bb[:, 1] * 10 - 4, bb[:, 1] * max(dB(t) + 12 - o * .5, 4) - 4)
    return np.c_[a_, b_], w
def notch(s, s0, half=.85, edge=.5):
    """reveal profile along arc length: flat bottom 2*half wide, rounded lips of radius ~edge."""
    x = np.abs(s - s0); return 1 - smooth(half, half + edge, x)
NS = 420                                              # dense resample per section (+ 24 points clustered at each side line)
secs, UVs = [], []; GASK = {1: [], -1: []}; CROSS = None
def to3(t, p2): return orgB + up_ax * t + fw * lB(t) + np.outer(p2[:, 0], [0, 1, 0]) + np.outer(p2[:, 1], fw)
for t in TS_:
    R, w = ring(t)
    Rc = np.vstack([R, R[:1]]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Rc, axis=0), axis=1))]; Ltot = d[-1]
    # side lines: on the back half, where |a| = GX * w (the cheek turns into the back panel)
    back = np.where(bb[:, 1] < 0)[0]; s_line = []
    for sg in (1, -1):
        cand = back[np.sign(bb[back, 0]) == sg]; k = cand[np.argmin(abs(abs(R[cand, 0]) - GX * w))]; s_line.append(d[k])
    ss = np.sort(np.r_[np.linspace(0, Ltot, NS, endpoint=False), np.concatenate([s0 + np.linspace(-3.2, 3.2, 24) for s0 in s_line])]) % Ltot
    ss = np.sort(ss)
    pts = np.c_[np.interp(ss, d, Rc[:, 0]), np.interp(ss, d, Rc[:, 1])]
    # 2D outward normals of the section
    tg = np.roll(pts, -1, 0) - np.roll(pts, 1, 0); nrm = np.c_[tg[:, 1], -tg[:, 0]]; nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    if (nrm * (pts - pts.mean(0))).sum(1).mean() < 0: nrm = -nrm
    dep = np.zeros(len(ss))
    edge_ok = 1 - smooth(TCUT - .4, TCUT + .4, t)                    # side lines run off the lower end and stop in the cross line
    for s0 in s_line: dep = np.maximum(dep, notch(ss, s0) * edge_ok)
    not_lip = np.interp(ss, d, np.r_[bb[:, 1], bb[:1, 1]]) < .2                  # the cross line stops at the front lip
    dep = np.maximum(dep, (1 - smooth(.85, 1.35, abs(t - TCUT))) * not_lip)
    # a dark rubber seal sits in the bottom of every reveal (so the cut reads as a shut line, not a decal)
    if 34 < t < TCUT - 1.5:
        for sg, s0 in zip((1, -1), s_line):
            k = np.argmin(abs(ss - s0)); GASK[sg].append(to3(t, (pts[k] - nrm[k] * (GD - .75))[None])[0])
    if abs(t - TCUT) < 1e-6:
        kk = np.where(not_lip)[0]; sh = np.argmax(np.diff(kk)) + 1 if np.diff(kk).max() > 1 else 0
        kk = np.roll(kk, -sh); CROSS = to3(t, pts[kk] - nrm[kk] * (GD - .75))
    pts = pts - nrm * (dep * GD)[:, None]
    secs.append(orgB + up_ax * t + fw * lB(t) + np.outer(pts[:, 0], [0, 1, 0]) + np.outer(pts[:, 1], fw))
    UVs.append(np.c_[np.interp(ss, d, np.r_[bb[:, 0], bb[:1, 0]]) * 260, np.full(len(pts), t)] / 100)   # model3's own UV (the STRUCTURE graphic)
m, uv, f = M.loft(secs); M.orient_out(m)
q = np.vstack(UVs); q = np.vstack([q, q[-2:]])
for tag in ("", "_P"): P.pop("SEAT_SHELL" + tag, None)
put("SEAT_SHELL", m.vertices, m.faces, q, "STRUCTURE", 50)
SHELL_SECS = secs
for k_, path in [("SIDE_1", np.array(GASK[1])), ("SIDE_-1", np.array(GASK[-1])), ("CROSS", CROSS)]:
    path = path[::2] if len(path) > 60 else path
    mt, uv_ = M.tube(path, .8, 8); put(f"SEAT_SHELL_SEAL_{k_}", mt.vertices, mt.faces, uv_, "SATIN_DARK", 60)

# fixings: two button-head screws per side on the cheek, below the cross reveal, sunk 0.3 mm into the surface
def surf_pt(t, frac, sg):
    R, w = ring(t); back = np.where((bb[:, 1] < 0) & (np.sign(bb[:, 0]) == sg))[0]
    k = back[np.argmin(abs(abs(R[back, 0]) - frac * w))]
    p = orgB + up_ax * t + fw * lB(t) + R[k, 0] * np.array([0, 1, 0]) + R[k, 1] * fw
    k2, k0 = (k + 1) % NP, (k - 1) % NP; tg = R[k2] - R[k0]; n2 = np.array([tg[1], -tg[0]]); n2 /= np.linalg.norm(n2)
    if n2 @ (R[k] - R.mean(0)) < 0: n2 = -n2
    return p, n2[0] * np.array([0, 1, 0]) + n2[1] * fw
for sg in (1, -1):
    for t in (96, 540):
        p, n = surf_pt(t, .995, sg)                  # on the cheek, just ahead of the side reveal
        V, F_, U = M.lathe(list(p - n * .3), list(n), [(0.01, 0), (7.0, 0), (7.0, .6), (6.2, 1.7), (4.0, 2.4), (0.01, 2.55)], 48)
        put(f"SEAT_SHELL_SCREW_{sg}_{t}", V, F_, U, "METAL", 40)
        V, F_, U = M.lathe(list(p + n * 1.95), list(n), [(0.01, 0), (2.4, 0), (2.4, .7), (0.01, .7)], 6)   # hex socket
        put(f"SEAT_SHELL_SOCKET_{sg}_{t}", V, F_, U, "SATIN_DARK", 10)

import cabina_v3_seat as SEAT                        # welts + topstitch on the new cushion surface (r15 chain)

if __name__ == '__main__':
    a = sys.argv; cw = a[1]
    w, h, spp = (int(a[2]), int(a[3]), int(a[4])) if len(a) > 4 else (800, 667, 32)
    out = a[5] if len(a) > 5 else 'v3/shell'
    view = a[6] if len(a) > 6 else 'hero4'
    FF.go2(cw, [view], w, h, spp, .03, out)
