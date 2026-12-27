"""SOFT SYSTEMS EVO form close-up, step 1: rebuild a crop of the SS03-A E9 armrest print file as ONE signed-distance solid.
Source: soft-systems/evo/files/SS03-A_EVO_E9_ARMREST.stl (downloads branch; Henry's print file, 240 x 80 mm plate, 4,496
octagonal strut prisms graded 0.85-2.4 mm across, 1,503 node spheres). Each strut keeps its axis and its size (radius =
area-equivalent circle of the octagon); each node keeps its centre and radius. Struts and nodes are joined by a smooth union, so
every node gets a real fillet (the print file has plain intersections). The 0.8 mm plate keeps the file's plan outline.
Meshed with marching cubes. A per-vertex value r (nearest strut radius) is saved for the call-outs.
usage: python3 tools/softevo_form_sdf.py ARMREST.stl OUT.npz x0 x1 y0 y1 z0 z1 voxel_mm   env M_KF (fillet share, default 0.45)"""
import sys, os, math, numpy as np, trimesh
from skimage.measure import marching_cubes
from matplotlib.path import Path
KF = float(os.environ.get('M_KF', 0.45))

def load(src):
    m = trimesh.load(src); S = []; N = []; P = None
    for x in m.split(only_watertight=False):
        v = np.array(x.vertices); nf = len(x.faces)
        if nf == 32:      # octagonal strut prism: 2 end centres + 2 rings of 8
            c = v.mean(0); _, _, vt = np.linalg.svd(v - c); ax = vt[0]; t = (v - c) @ ax
            r = np.linalg.norm((v - c) - np.outer(t, ax), axis=1)
            S.append(np.r_[v[t < 0].mean(0), v[t >= 0].mean(0), r.max() * math.sqrt(2 * math.sqrt(2) / math.pi)])
        elif nf == 80:    # node sphere
            c = v.mean(0); N.append(np.r_[c, np.linalg.norm(v - c, axis=1).mean()])
        else: P = v       # the plate
    return np.array(S), np.array(N), P

def outline(P):   # plate plan outline, ordered by angle around the centre (the file's rounded rectangle)
    q = P[np.abs(P[:, 2]) < 1e-3][:, :2]; c = q.mean(0); a = np.arctan2(q[:, 1] - c[1], q[:, 0] - c[0]); return q[np.argsort(a)]

def sd2(poly, X, Y):  # signed distance to a closed polygon (negative inside)
    pts = np.c_[X.ravel(), Y.ravel()]; d = np.full(len(pts), np.inf)
    for i in range(len(poly)):
        a = poly[i]; b = poly[(i + 1) % len(poly)]; ab = b - a; t = np.clip(((pts - a) @ ab) / (ab @ ab), 0, 1)
        d = np.minimum(d, np.linalg.norm(pts - (a + t[:, None] * ab), axis=1))
    ins = Path(poly).contains_points(pts); return np.where(ins, -d, d).reshape(X.shape)

def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)

def build(S, N, P, box, vox):
    x0, x1, y0, y1, z0, z1 = box
    xs = np.arange(x0, x1 + vox, vox, dtype=np.float32); ys = np.arange(y0, y1 + vox, vox, dtype=np.float32); zs = np.arange(z0, z1 + vox, vox, dtype=np.float32)
    X2, Y2 = np.meshgrid(xs, ys, indexing='ij'); d2 = sd2(outline(P), X2, Y2).astype(np.float32)
    RR = 0.15; qz = np.abs(zs + 0.4) - 0.4 + RR                       # plate z -0.8..0, edges broken 0.15 mm
    qx = d2[:, :, None] + RR; qzz = qz[None, None, :]
    G = (np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qzz, 0) ** 2) + np.minimum(np.maximum(qx, qzz), 0) - RR).astype(np.float32)
    print('grid', G.shape, round(G.size / 1e6, 1), 'M', flush=True)
    from scipy.spatial import cKDTree
    nt = cKDTree(N[:, :3])
    def nr(p): d, i = nt.query(p); return N[i, 3] if d < 0.3 else 0.0
    prims = []   # (kind, a, b, r, k)
    lo = np.minimum(S[:, :3], S[:, 3:6]); hi = np.maximum(S[:, :3], S[:, 3:6])
    for si in np.where((hi[:, 0] > x0 - 3) & (lo[:, 0] < x1 + 3) & (hi[:, 1] > y0 - 3) & (lo[:, 1] < y1 + 3))[0]:
        a, b, r = S[si, :3], S[si, 3:6], S[si, 6]; prims.append((a, b, r, KF * max(r, nr(a), nr(b))))
    for n in N[(N[:, 0] > x0 - 3) & (N[:, 0] < x1 + 3) & (N[:, 1] > y0 - 3) & (N[:, 1] < y1 + 3)]:
        prims.append((n[:3], n[:3], n[3], KF * n[3]))
    print('primitives in crop', len(prims), flush=True)
    for n, (a, b, r, k) in enumerate(prims):
        m = r + k + 2 * vox; l = np.minimum(a, b) - m; h = np.maximum(a, b) + m
        i0, i1 = int(np.clip(np.floor((l[0] - x0) / vox), 0, len(xs))), int(np.clip(np.ceil((h[0] - x0) / vox) + 1, 0, len(xs)))
        j0, j1 = int(np.clip(np.floor((l[1] - y0) / vox), 0, len(ys))), int(np.clip(np.ceil((h[1] - y0) / vox) + 1, 0, len(ys)))
        k0, k1 = int(np.clip(np.floor((l[2] - z0) / vox), 0, len(zs))), int(np.clip(np.ceil((h[2] - z0) / vox) + 1, 0, len(zs)))
        if i0 >= i1 or j0 >= j1 or k0 >= k1: continue
        X, Y, Z = np.meshgrid(xs[i0:i1], ys[j0:j1], zs[k0:k1], indexing='ij')
        Pq = np.stack([X - a[0], Y - a[1], Z - a[2]], -1); ba = (b - a).astype(np.float32); L2 = float(ba @ ba)
        t = np.clip((Pq @ ba) / L2, 0, 1) if L2 > 1e-9 else np.zeros(X.shape, np.float32)
        d = np.linalg.norm(Pq - t[..., None] * ba, axis=-1) - r
        G[i0:i1, j0:j1, k0:k1] = smin(G[i0:i1, j0:j1, k0:k1], d, k)
        if n % 400 == 0: print(n, flush=True)
    return xs, ys, zs, G

if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2]; box = [float(v) for v in sys.argv[3:9]]; vox = float(sys.argv[9])
    S, N, P = load(src); xs, ys, zs, G = build(S, N, P, box, vox)
    G[0] = G[-1] = vox; G[:, 0] = G[:, -1] = vox; G[:, :, 0] = G[:, :, -1] = vox   # cap where struts leave the crop
    v, f, nrm, _ = marching_cubes(G, 0.0, spacing=(vox, vox, vox), allow_degenerate=False)
    v += np.array([xs[0], ys[0], zs[0]])
    from scipy.spatial import cKDTree   # nearest strut radius per vertex (for colour/call-outs)
    sp = np.concatenate([S[:, :3] * (1 - t) + S[:, 3:6] * t for t in np.linspace(0, 1, 9)]); sr = np.tile(S[:, 6], 9)
    d, i = cKDTree(sp).query(v); r = np.where(v[:, 2] > 0.05, sr[i], 0).astype(np.float32)
    np.savez_compressed(out, v=v.astype(np.float32), f=f.astype(np.int32), n=nrm.astype(np.float32), r=r, rmin=S[:, 6].min(), rmax=S[:, 6].max())
    print('mesh', len(v), len(f), 'strut dia range', round(S[:, 6].min() * 2, 2), round(S[:, 6].max() * 2, 2))
