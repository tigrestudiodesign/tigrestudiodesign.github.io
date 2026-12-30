"""CABINA 01 v3_C · seat construction (Dec 30 2026), on top of tools/cabina_v3_pedals2.py (r14).
The b200 check held Form at 3 because the seat read as one smooth moulded surface: the backrest bolster and the
cushion run from the face round into the sides with no seam, so nothing says how the cover is cut and sewn.
This adds the seam every trimmed seat has, on Henry's own seat surfaces (model3.py body(); the shape is not changed):
- WELT: a 3 mm welt (piping) where the face panel of each bolster meets its side boxing panel, on the backrest
  (both sides, over the top of the head section) and round the cushion's face (sides and front edge).
- TOPSTITCH: a row of real stitches 6 mm inside each welt, on the face panel.
The seat's silhouette, the cabin, camera, light and materials are unchanged. Shipped as img/r15_*.webp.
usage: python3.11 tools/cabina_v3_seat.py SIGNAL [W H SPP] [out] [view]   (env as cabina_v3_pedals.py)
env: SEAT_FRAC (face/side split, fraction of the section's front depth, default .62), WELT_MAT (default PIPING)
"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cabina_v3_pedals2 as PD2
import numpy as np
M = PD2.M; P = PD2.P; FF = PD2.FF; shot4 = PD2.shot4
FRAC = float(os.environ.get('SEAT_FRAC', '.62')); WMAT = os.environ.get('WELT_MAT', 'PIPING')
B = M._b; W20 = M.PKG["W20"]

def split_j(side):
    """section index where the face meets the side boxing: on the front half, _b y closest to FRAC."""
    idx = np.where((B[:, 1] > 0) & (np.sign(B[:, 0]) == side))[0]
    return idx[np.argmin(abs(B[idx, 1] - FRAC))]

def crest(S, j, inset=0):
    """curve on the body surface along t at section index j (inset > 0 moves toward the face centre)."""
    jj = j + inset if B[j, 0] > 0 else j - inset          # index order runs round the section; step towards x = 0
    jj %= len(B)
    pts = S[:, jj, :]; cen = S.mean(axis=1); nrm = pts - cen
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    return pts, nrm

def smooth(p, k=3):
    p = p.copy()
    for _ in range(k): p[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
    return p

def trim(p, n, t, t0, t1):
    k = (t >= t0) & (t <= t1); return p[k], n[k]

def face_dir(j):            # +1 if increasing index moves toward the face centre
    jn = (j + 4) % len(B); return 1 if abs(B[jn, 0]) < abs(B[j, 0]) else -1

parts = []
for nm, T, S, t0, t1 in (("BACK", M.TB, M.SB, 40, M.LB - 30), ("CUSH", M.TC, M.SC, 30, M.LC - 22)):
    loop = []
    for side in (1, -1):
        j = split_j(side)
        p, n = crest(S, j)
        p, n = trim(p, n, T, t0, t1)
        loop.append((p, n, j))
    # the two side lines plus the cross line over the far end (head top / cushion front) make one welt run
    pa, na, ja = loop[0]; pb, nb, jb = loop[1]
    ie = int(np.clip(np.searchsorted(T, t1), 0, len(T) - 1))
    sec = S[ie]; cen = sec.mean(axis=0)
    # cross line: front-half section points between the two split indices, through the face
    idx = np.where(B[:, 1] > 0)[0]; idx = idx[(abs(B[idx, 0]) <= abs(B[ja, 0]))]
    idx = idx[np.argsort(B[idx, 0])[::-1]]
    cp = sec[idx]; cn = cp - cen; cn /= np.linalg.norm(cn, axis=1, keepdims=True)
    run = np.vstack([pa, cp[1:-1], pb[::-1]]); rn = np.vstack([na, cn[1:-1], nb[::-1]])
    parts.append((nm, run, rn))
    # topstitch rows: 6 mm onto the face panel, along both side lines
    for (p, n, j) in loop:
        d = face_dir(j); jj = (j + d * 5) % len(B)
        q = S[:, jj, :]; q_n = q - S.mean(axis=1); q_n /= np.linalg.norm(q_n, axis=1, keepdims=True)
        k = (T >= t0 + 20) & (T <= t1 - 24)
        parts.append((nm + "_TS", q[k], q_n[k]))

# resample a polyline evenly (the section ends are dense)
def resample(p, step=4.0):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; s = np.arange(0, d[-1], step)
    return np.array([np.interp(s, d, p[:, k]) for k in range(3)]).T

welts, sts = [], []
for nm, p, n in parts:
    if nm.endswith("_TS"):
        sts.append((p, n))
    else:
        welts.append((p, n))

new = {}
for k, (p, n) in enumerate(welts):
    pr = resample(smooth(p + n * 2.2, 2)); pr = smooth(pr, 4)
    m, uv = M.tube(pr, 2.6, 10)
    new[f"SEAT_WELT_{k}"] = (np.asarray(m.vertices, float), np.asarray(m.faces, int), np.asarray(uv, float), WMAT, 60)
stl = []
for p, n in sts:
    pr = smooth(p, 2); stl.append(M.stitches(pr + n * .2, n))
VV, FFc, o = [], [], 0
for V, F, _ in stl: VV.append(V); FFc.append(F + o); o += len(V)
V = np.vstack(VV); new["SEAT_TOPSTITCH"] = (V, np.vstack(FFc), np.zeros((len(V), 2)), "THREAD_T", 80)
# the seat parts were moved to both seat positions in model3 (driver +W20, passenger -W20): do the same
for k, (V, F, U, mt, sh) in new.items():
    for tag, yc in (("", W20), ("_P", -W20)):
        P[k + tag] = (V + [0, yc, 0], F, U, mt, sh)

shot4.V['seatc'] = ((-620, 1350, 900), (-830, 370, 420), 40, None, None) + shot4.V['hero'][5:]

if __name__ == '__main__':
    a = sys.argv; cw = a[1]
    w, h, spp = (int(a[2]), int(a[3]), int(a[4])) if len(a) > 4 else (800, 667, 32)
    out = a[5] if len(a) > 5 else 'v3/seat'
    view = a[6] if len(a) > 6 else 'hero4'
    FF.go2(cw, [view], w, h, spp, .03, out)
