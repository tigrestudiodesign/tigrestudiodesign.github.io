"""SOFT SYSTEMS APP-A: lay the step-05 quarter panel (flat, from APP-A_QUARTER_PANEL.3dm) onto Henry's TS-LAST-01 last.
usage: python3 ss_quarter_on_last.py APP-A_QUARTER_PANEL.3dm TS-LAST-01_W9_P40.3dm OUT.npz
Mapping (for the picture only, the island shapes are the file's own):
  panel x (heel 0 -> toe 250 mm, along the sole line) = arc length along the last's lateral widest line from the back centre;
  panel y (sole line 0 -> topline) = arc length up the last's cross-section from that line, over the top;
  panel z (island relief) = offset along the last's outward normal (+0.4 mm so the tulle sits on the last).
Every mesh is split to <= 2 mm edges before mapping so faces follow the last's curve."""
import sys, numpy as np, rhino3dm as r3

PANEL, LAST, OUT = sys.argv[1:4]
STEP05_DX = 4 * 310.0          # step K is offset K x (W + 60 mm), W = 250
HEEL_IN = 24.0                 # start the panel this far round the heel, where the last's cross-sections are well formed
TOPZ = 0.97                    # the last's flat top face starts where the normal points this far up: islands that would run onto it are left off, as a quarter topline would trim them
LIFT = 0.4

# ---------- last surface sampled on a dense grid ----------
lm = r3.File3dm.Read(LAST)
srf = [o.Geometry for o in lm.Objects if type(o.Geometry).__name__ == 'NurbsSurface'][0]
d0, d1 = srf.Domain(0), srf.Domain(1)
NU, NV = 420, 720
us = np.linspace(d0.T0, d0.T1, NU); vs = np.linspace(d1.T0, d1.T1, NV, endpoint=False)
P = np.zeros((NU, NV, 3))
for i, u in enumerate(us):
    for j, v in enumerate(vs):
        p = srf.PointAt(u, v); P[i, j] = (p.X, p.Y, p.Z)

# lateral side = -y. per section: start at the most lateral point, walk the girth upward (toward the top / medial)
start = np.argmin(P[:, :, 1], axis=1)
# direction: v decreasing goes up the lateral side (checked on samples: v=24 lateral mid, v=16 top)
sec_pts, sec_s = [], []
for i in range(NU):
    idx = [(start[i] - k) % NV for k in range(NV // 2 + 120)]
    q = P[i, idx]; s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    sec_pts.append(q); sec_s.append(s)
base = P[np.arange(NU), start]
L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(base, axis=0), axis=1))])

# resample every section to a common arc-length grid so the lookup is a plain bilinear table
SG = np.arange(0, 160.01, 0.5)
T = np.zeros((NU, len(SG), 3))
for i in range(NU):
    for k in range(3): T[i, :, k] = np.interp(SG, sec_s[i], sec_pts[i][:, k])
def surf_point(px, py):
    px = np.asarray(px, float); py = np.asarray(py, float)
    i = np.clip(np.searchsorted(L, px) - 1, 0, NU - 2); t = ((px - L[i]) / np.maximum(L[i + 1] - L[i], 1e-9))[..., None]
    j = np.clip((py / 0.5).astype(int), 0, len(SG) - 2); w = ((py - SG[j]) / 0.5)[..., None]
    a = T[i, j] * (1 - w) + T[i, j + 1] * w; b = T[i + 1, j] * (1 - w) + T[i + 1, j + 1] * w
    return a * (1 - t) + b * t
def mapped_all(V, extra=0.0):
    x, y, z = V[:, 0] + HEEL_IN, V[:, 1], V[:, 2] + extra; e = .25
    p = surf_point(x, y); a = surf_point(x + e, y) - surf_point(x - e, y); b = surf_point(x, y + e) - surf_point(x, y - e)
    n = np.cross(a, b); n /= (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
    ref = np.stack([p[:, 0], np.zeros(len(p)), np.full(len(p), 35.0)], 1)
    flip = np.sum(n * (p - ref), axis=1) < 0; n[flip] *= -1
    return p + n * (z + LIFT)[:, None], n

# ---------- panel meshes ----------
pm = r3.File3dm.Read(PANEL)
def grab(suffix):
    out = []
    for o in pm.Objects:
        g = o.Geometry; lp = pm.Layers[o.Attributes.LayerIndex].FullPath
        if type(g).__name__ == 'Mesh' and lp.endswith(suffix):
            V = np.array([(q.X, q.Y, q.Z) for q in g.Vertices]); F = []
            for k in range(len(g.Faces)):
                f = g.Faces[k]; F.append([f[0], f[1], f[2]]);
                if f[3] != f[2]: F.append([f[0], f[2], f[3]])
            out.append((V, np.array(F)))
    return out

def split(V, F, maxe=2.0):
    """uniform 4-way split of every face, repeated until no edge is longer than maxe (conforming: no T-junction cracks)"""
    V = [tuple(v) for v in V]; F = [tuple(f) for f in F]
    for _ in range(6):
        A = np.array(V); E = np.array(F)
        if max(np.linalg.norm(A[E[:, 0]] - A[E[:, 1]], axis=1).max(), np.linalg.norm(A[E[:, 1]] - A[E[:, 2]], axis=1).max(), np.linalg.norm(A[E[:, 2]] - A[E[:, 0]], axis=1).max()) <= maxe: break
        cache = {}; NF = []
        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in cache: V.append(tuple((np.array(V[a]) + np.array(V[b])) / 2)); cache[k] = len(V) - 1
            return cache[k]
        for a, b, c in F:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a); NF += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
        F = NF
    return np.array(V), np.array(F)

groups = {}
bands = [('band 5 high', 5), ('band 4', 4), ('band 3', 3), ('band 2', 2), ('band 1 low', 1)]
for name, b in bands:
    groups[f'b{b}'] = grab(f'05 · GRADED ISLANDS::A · result::{name}')
groups['b1'] += grab('05 · GRADED ISLANDS::A · result')
groups['tulle'] = []
res = {}; DROP = [0]; KEEP = [0]
for gname, meshes in groups.items():
    AV, AF, n = [], [], 0
    for V, F in meshes:
        V = V.copy()
        if gname != 'tulle': V[:, 0] -= STEP05_DX
        V, F = split(V, F, 2.0 if gname != 'tulle' else 3.0)
        M, Nn = mapped_all(V)
        # drop whole islands that would run onto the last's flat top face (they cannot bend over its edge)
        from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
        e = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; g = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(M), len(M)))
        nc, lab = connected_components(g, directed=False)
        bad = np.zeros(nc, bool); np.logical_or.at(bad, lab, Nn[:, 2] > TOPZ)
        keepf = ~bad[lab[F[:, 0]]]; DROP[0] += int(bad.sum()); KEEP[0] += int((~bad).sum())
        AV.append(M); AF.append(F[keepf] + n); n += len(M)
    if not AV: continue
    res[gname + '_V'] = np.concatenate(AV); res[gname + '_F'] = np.concatenate(AF)
    print(gname, len(meshes), 'meshes', len(res[gname + '_V']), 'verts')
# tulle: a 1.5 mm grid in panel space, kept inside the step-01 outline, laid 0.15 mm under the islands' base
from matplotlib.path import Path
ol = [o.Geometry for o in pm.Objects if type(o.Geometry).__name__ == 'PolylineCurve' and pm.Layers[o.Attributes.LayerIndex].FullPath.endswith('01 · OUTLINE::B · helper')][0]
poly = np.array([(ol.Point(k).X, ol.Point(k).Y) for k in range(ol.PointCount)]); path = Path(poly)
gx, gy = np.meshgrid(np.arange(poly[:, 0].min(), poly[:, 0].max() + 1.5, 1.5), np.arange(poly[:, 1].min(), poly[:, 1].max() + 1.5, 1.5)); H, W = gx.shape
inside = path.contains_points(np.c_[gx.ravel(), gy.ravel()], radius=-0.01).reshape(H, W)
TV = np.c_[gx.ravel(), gy.ravel(), np.full(gx.size, -0.15)]; TF = []
for r in range(H - 1):
    for c in range(W - 1):
        if inside[r, c] and inside[r, c + 1] and inside[r + 1, c] and inside[r + 1, c + 1]:
            a = r * W + c; TF.append((a, a + 1, a + W + 1, a + W))
used = np.unique(np.array(TF).ravel()); remap = -np.ones(len(TV), int); remap[used] = np.arange(len(used))
TVm, TN = mapped_all(TV[used]); TFm = remap[np.array(TF)]
res['tulle_V'] = TVm; res['tulle_F'] = TFm[(TN[TFm].max(axis=1)[:, 2] <= TOPZ)]
print('islands kept', KEEP[0], 'dropped at the last top edge', DROP[0])
print('tulle', len(used), 'verts')
# the last, as a mesh
qi = np.arange(NU - 1); qj = np.arange(NV)
LF = [(i * NV + j, (i + 1) * NV + j, (i + 1) * NV + (j + 1) % NV, i * NV + (j + 1) % NV) for i in qi for j in qj]
res['last_V'] = P.reshape(-1, 3); res['last_F'] = np.array(LF)
print('L total', L[-1]); np.savez(OUT, **res); print('saved', OUT)
