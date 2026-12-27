"""LATTICE TEXTILES form close-up, step 1: rebuild a crop of 07 LATTICE GRADIENTE as ONE signed-distance solid.
Source: Henry's Rhino master TIGRE_LAB_07_LATTICE_GRADIENTE.3dm (Drive). Each of the 3,456 hexagonal strut prisms keeps its
axis and its size (radius = area-equivalent circle of the hexagon, 0.909 x corner radius). Struts are capsules joined by a
smooth union (a real fillet at every node, so diameter changes blend instead of stepping). The master's base is a single
rocker-curved surface 1.2 mm below the lowest nodes; here it becomes a 1.2 mm skin between that surface and the nodes
(edges rounded 0.3 mm, running 1 mm past the outer strut axes) and the lowest nodes are filleted into it. Meshed with marching cubes.
Fillets: every strut uses M_KF (0.6) x the radius of the thickest strut at either of its nodes, so all struts at a node share one fillet.
Colour field: distance-weighted mean of strut radii (exp(-d/0.8 mm)), so the grade colour runs continuously through nodes (no ring).
usage: python3 tools/lt07_sdf_build.py LAB07.3dm OUT.npz x0 x1 y0 y1 z0 z1 voxel_mm"""
import sys, math, numpy as np, rhino3dm
from skimage.measure import marching_cubes

def load(src):
    m = rhino3dm.File3dm.Read(src); S = []
    for o in m.Objects:
        g = o.Geometry; v = np.array([[p.X, p.Y, p.Z] for p in g.Vertices])
        if len(v) != 14: continue                       # the base surface
        c = v.mean(0); _, _, vt = np.linalg.svd(v - c); ax = vt[0]; t = (v - c) @ ax
        r = np.linalg.norm((v - c) - np.outer(t, ax), axis=1); e = v[r < 1e-3]
        S.append(np.r_[e[0], e[1], r.max() * math.sqrt(3 * math.sqrt(3) / (2 * math.pi))])
    return np.array(S)

def zb(x): return 4.32 * ((x - 120.0) / 120.0) ** 2   # lowest-node curve of the master (fits all 13 sampled stations to 0.01 mm)
SKIN, RR, LIP = 1.2, 0.3, 1.0
import os; KF = float(os.environ.get('M_KF', 0.6))   # fillet size as a share of the larger node radius

def plate_sdf(X, Y, Z):
    zc = zb(X) - SKIN / 2
    qx = np.abs(X - 120) - 120 - LIP + RR; qy = np.abs(Y - 45) - 45 - LIP + RR; qz = np.abs(Z - zc) - SKIN / 2 + RR
    out = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2 + np.maximum(qz, 0) ** 2)
    return out + np.minimum(np.maximum(np.maximum(qx, qy), qz), 0) - RR

def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)

def build(S, box, vox):
    x0, x1, y0, y1, z0, z1 = box
    xs = np.arange(x0, x1 + vox, vox, dtype=np.float32); ys = np.arange(y0, y1 + vox, vox, dtype=np.float32); zs = np.arange(z0, z1 + vox, vox, dtype=np.float32)
    G = np.empty((len(xs), len(ys), len(zs)), np.float32); print('grid', G.shape, G.size / 1e6, 'M', flush=True)
    for i in range(0, len(xs), 64):
        X, Y, Z = np.meshgrid(xs[i:i + 64], ys, zs, indexing='ij'); G[i:i + 64] = plate_sdf(X, Y, Z)
    W = np.zeros(G.shape, np.float16)   # strut-ness weight for colour: 1 on struts, 0 on the plate
    NUM = np.zeros(G.shape, np.float32)  # distance-weighted sum of strut radii (colour runs continuously through nodes)
    DEN = np.zeros(G.shape, np.float32)
    KC = 0.8                              # mm: colour blend length
    # radius at each node = largest strut meeting there; every strut's fillet is sized to its larger node, so all struts
    # meeting at one node share one fillet size (no crease where a thin strut joins a thick one)
    from collections import defaultdict
    key = lambda p: tuple(np.round(p, 2)); rn = defaultdict(float)
    for s_ in S: rn[key(s_[:3])] = max(rn[key(s_[:3])], s_[6]); rn[key(s_[3:6])] = max(rn[key(s_[3:6])], s_[6])
    lo = np.minimum(S[:, :3], S[:, 3:6]); hi = np.maximum(S[:, :3], S[:, 3:6])
    sel = np.where((hi[:, 0] > x0 - 3) & (lo[:, 0] < x1 + 3) & (hi[:, 1] > y0 - 3) & (lo[:, 1] < y1 + 3) & (hi[:, 2] > z0 - 3) & (lo[:, 2] < z1 + 3))[0]
    print('struts in crop', len(sel), flush=True)
    # radius at each node = largest strut meeting there (only used to size fillets)
    for n, si in enumerate(sel):
        a, b, r = S[si, :3], S[si, 3:6], S[si, 6]; k = KF * max(r, rn[key(a)], rn[key(b)])
        m = r + k + 2 * vox + 3 * KC
        l = np.minimum(a, b) - m; h = np.maximum(a, b) + m
        i0, i1 = [int(np.clip(np.floor((l[0] - x0) / vox), 0, len(xs))), int(np.clip(np.ceil((h[0] - x0) / vox) + 1, 0, len(xs)))]
        j0, j1 = [int(np.clip(np.floor((l[1] - y0) / vox), 0, len(ys))), int(np.clip(np.ceil((h[1] - y0) / vox) + 1, 0, len(ys)))]
        k0, k1 = [int(np.clip(np.floor((l[2] - z0) / vox), 0, len(zs))), int(np.clip(np.ceil((h[2] - z0) / vox) + 1, 0, len(zs)))]
        if i0 >= i1 or j0 >= j1 or k0 >= k1: continue
        X, Y, Z = np.meshgrid(xs[i0:i1], ys[j0:j1], zs[k0:k1], indexing='ij')
        P = np.stack([X - a[0], Y - a[1], Z - a[2]], -1); ba = (b - a).astype(np.float32)
        t = np.clip((P @ ba) / (ba @ ba), 0, 1)
        d = np.linalg.norm(P - t[..., None] * ba, axis=-1) - r
        g = G[i0:i1, j0:j1, k0:k1]
        new = smin(g, d, k)
        # colour weights: where this strut is the closer surface
        closer = d < g
        wv = W[i0:i1, j0:j1, k0:k1]
        hw = np.clip(0.5 + 0.5 * (g - d) / k, 0, 1)
        W[i0:i1, j0:j1, k0:k1] = np.maximum(wv, hw)
        wc = np.exp(-np.maximum(d, 0) / KC).astype(np.float32)
        NUM[i0:i1, j0:j1, k0:k1] += wc * r; DEN[i0:i1, j0:j1, k0:k1] += wc
        G[i0:i1, j0:j1, k0:k1] = new
        if n % 200 == 0: print(n, flush=True)
    R = np.where(DEN > 1e-6, NUM / np.maximum(DEN, 1e-6), S[:, 6].min()).astype(np.float32); del NUM, DEN
    return xs, ys, zs, G, W, R

if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2]; box = [float(v) for v in sys.argv[3:9]]; vox = float(sys.argv[9])
    S = load(src); xs, ys, zs, G, W, R = build(S, box, vox)
    # close the crop: outside the box everything is empty, so cut faces show as clean caps only where struts leave the box
    G[0] = G[-1] = vox; G[:, 0] = G[:, -1] = vox; G[:, :, 0] = G[:, :, -1] = vox   # cap where struts leave the crop
    v, f, nrm, _ = marching_cubes(G, 0.0, spacing=(vox, vox, vox), allow_degenerate=False)
    idx = np.clip(np.round(v / vox).astype(int), 0, np.array(G.shape) - 1)
    w = W[idx[:, 0], idx[:, 1], idx[:, 2]]; r = R[idx[:, 0], idx[:, 1], idx[:, 2]]
    v += np.array([xs[0], ys[0], zs[0]])
    np.savez_compressed(out, v=v.astype(np.float32), f=f.astype(np.int32), n=nrm.astype(np.float32), w=w.astype(np.float32), r=r.astype(np.float32),
                        rmin=S[:, 6].min(), rmax=S[:, 6].max())
    print('mesh', len(v), len(f), 'r range', S[:, 6].min() * 2, S[:, 6].max() * 2)
