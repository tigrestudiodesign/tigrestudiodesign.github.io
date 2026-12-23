#!/usr/bin/env python3
"""MacCrystal: one printable Kelvin-foam lattice midsole, built as real geometry.

Writes three meshes (binary PLY, millimetres, x = heel->toe, z = up):
  midsole.ply   graded Kelvin (truncated-octahedron) lattice between a 1.6 mm footbed
                skin and a 1.6 mm base skin, nodes filleted (smooth union, k 0.45 mm)
  outsole.ply   moulded rubber: heel pod + forefoot pod, hex lugs, 2.2 mm base
  sockliner.ply 4 mm die-cut foam footbed, follows the heel cup

Grading (the page's pressure-graded idea): strut radius 0.85 mm at the heel strike,
0.72 mm through the arch, 0.62 mm under the toes. Cell 12 mm. Every strut ends in a
node or inside a skin; nodes left with one strut are pruned (no loose ends).

usage: python3 tools/maccrystal_midsole.py OUTDIR [voxel_mm]
"""
import sys, os, struct, math
import numpy as np
from scipy import ndimage, interpolate
from skimage import measure

OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/mcsole'
H = float(sys.argv[2]) if len(sys.argv) > 2 else 0.32
os.makedirs(OUT, exist_ok=True)

# ---------- outline (right foot, US M9 last ~ 280 mm sole) ----------
P = np.array([(0, 0), (6, -22), (24, -36), (60, -39), (105, -37), (150, -42), (190, -49), (225, -48),
              (254, -38), (274, -20), (281, 0), (276, 20), (262, 36), (232, 49), (196, 52), (160, 44),
              (128, 30), (100, 26), (70, 31), (36, 36), (12, 26)], float)
tck, _ = interpolate.splprep([np.r_[P[:, 0], P[0, 0]], np.r_[P[:, 1], P[0, 1]]], s=0, per=True)
uu = np.linspace(0, 1, 2000)
OX, OY = interpolate.splev(uu, tck)

X0, X1, Y0, Y1 = -4.0, 286.0, -58.0, 60.0
def grid2d(h):
    xs = np.arange(X0, X1, h); ys = np.arange(Y0, Y1, h)
    return xs, ys

def sdf2d(xs, ys):
    """signed distance (mm) to the outline, negative inside, on an xs x ys grid"""
    from matplotlib.path import Path
    XX, YY = np.meshgrid(xs, ys, indexing='ij')
    inside = Path(np.c_[OX, OY]).contains_points(np.c_[XX.ravel(), YY.ravel()]).reshape(XX.shape)
    from scipy.spatial import cKDTree
    uu2 = np.linspace(0, 1, 12000, endpoint=False)
    ox, oy = interpolate.splev(uu2, tck)
    d, _ = cKDTree(np.c_[ox, oy]).query(np.c_[XX.ravel(), YY.ravel()])
    d = d.reshape(XX.shape)          # exact distance to the spline (0.06 mm sampling), no raster steps
    return np.where(inside, -d, d).astype(np.float32)

def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# ---------- side profile ----------
def zb(x):   # bottom: heel bevel + forefoot rocker / toe spring
    x = np.asarray(x, float)
    return 5.0 * (1 - smoothstep(0, 42, x)) ** 2 + 15.0 * smoothstep(185, 282, x) ** 1.6

def stack(x):  # heel 34 mm, forefoot 24 mm, toe 19 mm (10 mm drop)
    x = np.asarray(x, float)
    return 34 - 10 * smoothstep(55, 195, x) - 5 * smoothstep(200, 282, x)

def cup(x):    # footbed dish depth below the rim
    x = np.asarray(x, float)
    return 5.0 - 2.5 * smoothstep(60, 190, x)

def ztop(x, din):  # din = inward distance from the edge (positive inside)
    return zb(x) + stack(x) - cup(x) * smoothstep(0.0, 16.0, din)

def rad(x):
    x = np.asarray(x, float)
    return 0.85 - 0.13 * smoothstep(45, 120, x) - 0.10 * smoothstep(170, 230, x)

def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)

def rounded_slab(d2, z, zlo, zhi, r):
    """slab zlo..zhi inside outline field d2, with edge radius r"""
    zc = (zlo + zhi) / 2; t = (zhi - zlo) / 2
    q1 = d2 + r; q2 = np.abs(z - zc) - t + r
    return np.sqrt(np.maximum(q1, 0) ** 2 + np.maximum(q2, 0) ** 2) + np.minimum(np.maximum(q1, q2), 0) - r

# ---------- Kelvin lattice (edges of the BCC Voronoi = truncated octahedra) ----------
A = 12.0
def kelvin_edges():
    perms = []
    for v in [(0, 1, 2)]:
        import itertools
        for p in set(itertools.permutations(v)):
            for s in itertools.product([-1, 1], repeat=3):
                q = tuple(p[i] * s[i] for i in range(3))
                perms.append(q)
    perms = np.unique(np.array(perms, float), axis=0) * A / 4   # 24 vertices
    cents = []
    for i in range(-2, 29):
        for j in range(-7, 8):
            for k in range(-2, 7):
                c = np.array([i * A, j * A, k * A])
                cents.append(c); cents.append(c + A / 2)
    cents = np.array(cents)
    verts = (cents[:, None, :] + perms[None, :, :]).reshape(-1, 3)
    key = np.round(verts / (A / 8)).astype(np.int64)
    uk, inv = np.unique(key, axis=0, return_inverse=True)
    V = uk * (A / 8.0)
    # edges: pairs at distance A*sqrt(2)/4 within each cell
    el = A * math.sqrt(2) / 4
    pi = np.arange(24)
    pd = np.linalg.norm(perms[:, None] - perms[None], axis=2)
    pa, pb = np.where(np.abs(pd - el) < 1e-6); m = pa < pb; pa, pb = pa[m], pb[m]
    inv = inv.reshape(-1, 24)
    E = np.c_[inv[:, pa].ravel(), inv[:, pb].ravel()]
    E = np.unique(np.sort(E, axis=1), axis=0)
    return V, E

def build_lattice_edges(d2fun):
    V, E = kelvin_edges()
    V = V + np.array([3.0, 1.5, 0.7])          # phase so the heel edge is not a cut plane
    din = -d2fun(V[:, 0], V[:, 1])
    zlo = zb(V[:, 0]) + 0.6; zhi = ztop(V[:, 0], din) - 0.6
    inside2d = din > rad(V[:, 0]) + 0.9
    anchored = (V[:, 2] <= zlo + 1.0) | (V[:, 2] >= zhi - 1.0)
    keepv = inside2d & (V[:, 2] > zlo - A * 0.45) & (V[:, 2] < zhi + A * 0.45)
    E = E[keepv[E[:, 0]] & keepv[E[:, 1]]]
    # an edge entirely beyond a skin is dropped
    za = V[E, 2]; xm = V[E, 0].mean(1)
    lo = zb(xm) + 0.6; hi = ztop(xm, -d2fun(V[E, 0].mean(1), V[E, 1].mean(1))) - 0.6
    E = E[~((za < lo[:, None]).all(1) | (za > hi[:, None]).all(1))]
    # prune loose ends: a node with one strut that is not inside a skin
    while True:
        deg = np.bincount(E.ravel(), minlength=len(V))
        bad = (deg == 1) & ~anchored
        if not bad.any(): break
        E = E[~(bad[E[:, 0]] | bad[E[:, 1]])]
    # connectivity check
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n = len(V)
    g = coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(n, n))
    nc, lab = connected_components(g, directed=False)
    used = np.unique(E.ravel())
    labs, cnt = np.unique(lab[used], return_counts=True)
    main = labs[cnt.argmax()]
    E = E[lab[E[:, 0]] == main]
    print('lattice: %d struts, %d nodes, %d stray pieces dropped' % (len(E), len(np.unique(E.ravel())), len(labs) - 1))
    return V, E

# ---------- meshing ----------
def write_ply(path, verts, faces):
    with open(path, 'wb') as f:
        f.write(('ply\nformat binary_little_endian 1.0\nelement vertex %d\nproperty float x\nproperty float y\nproperty float z\n'
                 'element face %d\nproperty list uchar int vertex_indices\nend_header\n' % (len(verts), len(faces))).encode())
        f.write(verts.astype('<f4').tobytes())
        fa = np.empty(len(faces), dtype=[('n', 'u1'), ('a', '<i4'), ('b', '<i4'), ('c', '<i4')])
        fa['n'] = 3; fa['a'] = faces[:, 0]; fa['b'] = faces[:, 1]; fa['c'] = faces[:, 2]
        f.write(fa.tobytes())

def mesh(field, xs, ys, zs, name, h):
    v, f, _, _ = measure.marching_cubes(field, 0.0, spacing=(h, h, h), allow_degenerate=False)
    v += np.array([xs[0], ys[0], zs[0]])
    write_ply(os.path.join(OUT, name), v, f)
    print(name, len(v), 'verts', len(f), 'faces')

def main():
    h = H
    xs, ys = grid2d(h)
    D2 = sdf2d(xs, ys)
    d2i = interpolate.RegularGridInterpolator((xs, ys), D2, bounds_error=False, fill_value=50.0)
    d2fun = lambda x, y: d2i(np.c_[np.ravel(x), np.ravel(y)]).reshape(np.shape(x))
    zs = np.arange(-1.0, 42.0, h)
    nx, ny, nz = len(xs), len(ys), len(zs)
    XX = xs[:, None, None]; ZZ = zs[None, None, :]
    DIN = -D2[:, :, None]
    ZB = zb(xs)[:, None, None]
    ZT = ztop(XX, DIN)

    # ---- midsole ----
    V, E = build_lattice_edges(d2fun)
    L = np.full((nx, ny, nz), 9.0, np.float32)
    k = 0.45
    for a, b in E:
        pa, pb = V[a], V[b]
        r = float(rad((pa[0] + pb[0]) / 2))
        lo = np.minimum(pa, pb) - r - k - h; hi = np.maximum(pa, pb) + r + k + h
        i0, i1 = np.searchsorted(xs, lo[0]), np.searchsorted(xs, hi[0])
        j0, j1 = np.searchsorted(ys, lo[1]), np.searchsorted(ys, hi[1])
        k0, k1 = np.searchsorted(zs, lo[2]), np.searchsorted(zs, hi[2])
        if i1 <= i0 or j1 <= j0 or k1 <= k0: continue
        px = xs[i0:i1, None, None] - pa[0]; py = ys[None, j0:j1, None] - pa[1]; pz = zs[None, None, k0:k1] - pa[2]
        d = pb - pa; dd = float(d @ d)
        t = np.clip((px * d[0] + py * d[1] + pz * d[2]) / dd, 0, 1)
        ds = np.sqrt((px - t * d[0]) ** 2 + (py - t * d[1]) ** 2 + (pz - t * d[2]) ** 2) - r
        sub = L[i0:i1, j0:j1, k0:k1]
        L[i0:i1, j0:j1, k0:k1] = smin(sub, ds.astype(np.float32), k)
    # clip the lattice to the space between the skins and inside the outline; add skins (in x chunks)
    for c0 in range(0, nx, 64):
        c1 = min(nx, c0 + 64)
        d2 = D2[c0:c1, :, None]; zt = ZT[c0:c1]; zbb = ZB[c0:c1]
        clip = np.maximum(np.maximum(d2 + 0.2, zbb + 0.4 - ZZ), ZZ - zt + 0.4)
        l = np.maximum(L[c0:c1], clip)
        ts = rounded_slab(d2, ZZ, zt - 1.6, zt, 0.75)
        bs = rounded_slab(d2, ZZ, zbb, zbb + 1.6, 0.75)
        L[c0:c1] = smin(smin(l, ts, 0.6), bs, 0.6)
    M = L
    mesh(M, xs, ys, zs, 'midsole.ply', h)
    del M

    # ---- outsole: heel pod + forefoot pod with hex lugs (coarser grid) ----
    h2 = max(h, 0.3)
    xs2, ys2 = grid2d(h2); D2b = sdf2d(xs2, ys2); zs2 = np.arange(-6.0, 22.0, h2)
    X2 = xs2[:, None, None]; Y2 = ys2[None, :, None]; Z2 = zs2[None, None, :]
    ZB2 = zb(xs2)[:, None, None]
    pods = np.minimum(np.maximum(D2b[:, :, None] + 0.8, X2 - 98.0), np.maximum(D2b[:, :, None] + 0.8, 150.0 - X2))
    # pod ends rounded in plan: soften the straight cuts with a 6 mm radius
    pods2 = ndimage.gaussian_filter(pods[:, :, 0], 6.0 / h2)[:, :, None] + 0 * Z2
    pods = np.maximum(pods, pods2 - 0.6)
    base = rounded_slab(pods, Z2, ZB2 - 2.2, ZB2 + 0.0, 0.7)
    # hex lugs, 7 mm across flats, 1.6 mm tall, 1.4 mm channels
    s = 8.4
    qx = X2 / s; qy = Y2 / s
    # hex grid distance via axial rounding
    hx = (qx * 2 / 3); hy = (-qx / 3 + qy / math.sqrt(3))
    def hexround(a, b):
        c = -a - b; ra, rb, rc = np.round(a), np.round(b), np.round(c)
        da, db, dc = np.abs(ra - a), np.abs(rb - b), np.abs(rc - c)
        ma = (da > db) & (da > dc); mb = ~ma & (db > dc)
        ra = np.where(ma, -rb - rc, ra); rb = np.where(mb, -ra - rc, rb)
        return ra, rb
    ra, rb = hexround(hx, hy)
    cx = ra * 1.5 * s; cy = (ra / 2 + rb) * math.sqrt(3) * s
    lx = np.abs(X2 - cx); ly = np.abs(Y2 - cy)
    hexd = np.maximum(lx * 0.5 + ly * math.sqrt(3) / 2, lx) - (s * 0.5 - 0.7)
    lug = np.maximum(np.maximum(hexd, pods + 1.2), np.maximum(Z2 - (ZB2 - 1.0), (ZB2 - 3.8) - Z2))
    O = np.minimum(base, lug).astype(np.float32)
    O[0] = O[-1] = O[:, 0] = O[:, -1] = O[:, :, 0] = O[:, :, -1] = 9
    mesh(O, xs2, ys2, zs2, 'outsole.ply', h2)
    del O, base, lug

    # ---- sockliner ----
    zs3 = np.arange(10.0, 52.0, h2)
    X3 = xs2[:, None, None]; Z3 = zs3[None, None, :]
    DIN3 = -D2b[:, :, None]
    ZT3 = ztop(X3, DIN3)
    SL = rounded_slab(D2b[:, :, None] + 3.2, Z3, ZT3, ZT3 + 4.0, 1.6).astype(np.float32)
    SL[0] = SL[-1] = SL[:, 0] = SL[:, -1] = SL[:, :, 0] = SL[:, :, -1] = 9
    mesh(SL, xs2, ys2, zs3, 'sockliner.ply', h2)

if __name__ == '__main__':
    main()
