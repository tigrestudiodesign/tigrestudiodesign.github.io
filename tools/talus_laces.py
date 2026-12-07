"""TALUS laces as real laces: a flat braided lace built from several small pipes (strands) side by side, woven over and
under each other, criss-crossing the 7 eyelet pairs, lying on the knit, with a bow and two tails with aglets.
writes <lab>/laces.json = {"strands": [[[x,y,z],...], ...], "r": strand radius mm, "aglets": [[[x,y,z],[x,y,z]], ...]}
usage: python3 tools/talus_laces.py <lab_dir with upper.ply>
"""
import sys, os, json
import numpy as np, trimesh
from scipy.spatial import cKDTree

LAB = sys.argv[1]
EY = [(108.9, 17.3, 13.6, 94.2), (121.2, 16.9, 13.1, 99.0), (132.3, 16.5, 13.1, 96.6), (144.8, 15.4, 13.5, 92.0),
      (157.1, 13.9, 13.6, 86.6), (169.3, 11.5, 13.3, 81.2), (181.1, 9.9, 12.4, 76.3)]   # x, y medial, -y lateral, z (mm)
W, NS, R = 5.2, 8, .4           # lace width, strands, strand radius (mm)
m = trimesh.load(os.path.join(LAB, 'upper.ply'))
V, N = m.vertices, m.vertex_normals
up = V[N[:, 2] > .35]; tree = cKDTree(up[:, :2])


def surf(p):
    """highest knit point under (x, y), and its normal"""
    idx = tree.query_ball_point(p[:2], 2.5)
    if not idx: return p[2], np.array([0, 0, 1.])
    q = up[idx]; k = idx[int(np.argmax(q[:, 2]))]
    return float(q[:, 2].max()), np.array([0, 0, 1.])


def sample(P, step=.6):
    P = np.asarray(P, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    s = np.arange(0, d[-1], step); return np.c_[[np.interp(s, d, P[:, i]) for i in range(3)]].T


def smooth(P, it=6):
    P = P.copy()
    for _ in range(it): P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    return P


def lay(P, lift=1.0):
    """drape a centre-line onto the knit: never below the surface + lift"""
    out = P.copy()
    for i, p in enumerate(P):
        z, _ = surf(p); out[i, 2] = max(p[2], z + lift)
    return smooth(out, 4)


def band(C, twist=0.0, width=W, phase0=0.0, pinch=1.0):
    """several pipes side by side along centre-line C, woven: each strand rides over and under its neighbours"""
    C = sample(C, .25); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
    up_ = np.array([0, 0, 1.]); B = np.cross(T, up_); B /= np.linalg.norm(B, axis=1)[:, None] + 1e-9
    Nn = np.cross(B, T)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
    ang = twist * s / max(s[-1], 1e-6)          # a slow quarter-twist on the spans
    Bt = B * np.cos(ang)[:, None] + Nn * np.sin(ang)[:, None]; Nt = Nn * np.cos(ang)[:, None] - B * np.sin(ang)[:, None]
    edge = lambda s_: np.clip(1 - np.minimum(s_, s_[-1] - s_) / 4.0, 0, 1) * pinch   # the band narrows where it dives into an eyelet
    out = []
    P_ = 5.5                                                    # braid pitch along the lace (mm)
    tri = lambda u: 2 * np.abs(u - np.floor(u + .5))            # 0..1 triangle wave
    for k in range(NS):
        d = 1 if k % 2 == 0 else -1                             # half the yarns run one way, half the other: a herringbone braid
        u = d * s / P_ + k / NS + phase0 * .13
        lat = (tri(u) - .5) * width * (1 - .55 * edge(s))
        over = .55 * R * np.cos(np.pi * (s / (P_ / NS * 2)) + (k % 2) * np.pi)   # over and under at every crossing
        out.append(C + Bt * lat[:, None] + Nt * (over + .25 * R)[:, None])
    return out


strands, aglets = [], []
top = lambda x: surf(np.array([x, 0, 0]))[0]
# two ends criss-cross from the toe pair to the heel pair; they cross mid-span, alternating over and under
for end in (1, -1):
    side = end
    for n, (i, j) in enumerate(zip(range(len(EY) - 1, 0, -1), range(len(EY) - 2, -1, -1))):
        a = EY[i]; b = EY[j]
        ya = a[1] if side > 0 else -a[2]; yb = -b[2] if side > 0 else b[1]
        pa = np.array([a[0], ya, a[3] - 1.8]); pb = np.array([b[0], yb, b[3] - 1.8])      # start and end inside the eyelets
        over = 1 if (n + (end > 0)) % 2 == 0 else -1
        mid = (pa + pb) / 2; mid[2] = top(mid[0]) + 3.4 + .9 * over                       # the crossing: one end rides over the other
        q1 = pa + (mid - pa) * .18; q1[2] = surf(q1)[0] + 1.6
        q2 = pb + (mid - pb) * .18; q2[2] = surf(q2)[0] + 1.6
        C = smooth(sample([pa, q1, mid, q2, pb], .5), 8)
        C = lay(C, 0.9); C[0, 2] = pa[2]; C[-1, 2] = pb[2]
        strands += band(C, twist=np.pi * .12 * side, phase0=i + (end > 0))
        side *= -1
# toe bar across the first pair (under the bottom of the criss-cross)
a = EY[-1]; pa = np.array([a[0], a[1], a[3]]); pb = np.array([a[0], -a[2], a[3]])
mid = (pa + pb) / 2; mid[2] = top(mid[0]) + 1.4
pa[2] -= 1.8; pb[2] -= 1.8
Tb = smooth(sample([pa, (pa + mid) / 2 + [0, 0, 1.2], mid, (mid + pb) / 2 + [0, 0, 1.2], pb], .5), 6); Tb = lay(Tb, .8); Tb[0, 2] = pa[2]; Tb[-1, 2] = pb[2]
strands += band(Tb, phase0=.5)
# bow at the top pair: two loops and two tails with aglets
h = EY[0]; knot = np.array([h[0] - 3, 1.5, top(h[0]) + 5.0])
for sgn in (1, -1):
    pe = np.array([h[0], h[1] if sgn > 0 else -h[2], h[3] + .6])
    strands += band(sample([pe, (pe + knot) / 2 + [0, 0, 2.5], knot], .8), width=W * .85)
    # loop: an ellipse leaning back and out from the knot
    t = np.linspace(0, 2 * np.pi, 60)
    c0 = knot + np.array([-9, sgn * 13, 3.5])
    ax1 = np.array([7, sgn * 14, 4]) / 1.0; ax2 = np.array([-10, sgn * 2, 7])
    loop = knot + (np.outer(np.sin(t / 2) ** 1, ax1) + np.outer(np.sin(t) * .6, ax2))
    strands += band(lay(sample(loop, .6), 1.2), width=W * .8, twist=np.pi * .3 * sgn)
    # tail: drapes down the side of the collar and ends in an aglet
    tail = [knot, knot + [-4, sgn * 6, -1], knot + [-12, sgn * 16, -12], knot + [-16, sgn * 20, -26]]
    T = lay(smooth(sample(tail, .8), 10), 1.0)
    strands += band(T, width=W * .8, twist=np.pi * .5 * sgn)
    d = T[-1] - T[-4]; d /= np.linalg.norm(d); aglets.append([T[-1].tolist(), (T[-1] + d * 14).tolist()])
# knot body
t = np.linspace(0, 2 * np.pi, 40)
strands += band(np.c_[knot[0] + 3.2 * np.cos(t), knot[1] + 3.2 * np.sin(t) * .8, knot[2] + 1.2 * np.sin(2 * t)], width=W * .9)
json.dump(dict(r=R, strands=[np.round(s, 3).tolist() for s in strands], aglets=aglets), open(os.path.join(LAB, 'laces.json'), 'w'))
print('strands', len(strands), 'points', sum(len(s) for s in strands))
