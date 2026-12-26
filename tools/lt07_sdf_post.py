"""LATTICE TEXTILES form close-up, step 1b: Taubin-smooth a marching-cubes mesh from tools/lt07_sdf_build.py (removes voxel
ripples without shrinking it) and drop faces that fall outside a camera's frame, so the render fits in memory.
usage: python3 tools/lt07_sdf_post.py IN.npz OUT.npz  env M_CX.. M_TX.. (mm) M_LENS M_W M_H as for tools/lt07_sdf_render.py; M_IT (Taubin passes)"""
import sys, os, numpy as np, scipy.sparse as sp
E = lambda k, d: float(os.environ.get('M_' + k, d))
d = dict(np.load(sys.argv[1])); v, f = d['v'].astype(np.float64), d['f']
n = len(v); i = np.r_[f[:, 0], f[:, 1], f[:, 2], f[:, 1], f[:, 2], f[:, 0]]; j = np.r_[f[:, 1], f[:, 2], f[:, 0], f[:, 0], f[:, 1], f[:, 2]]
A = sp.coo_matrix((np.ones(len(i)), (i, j)), shape=(n, n)).tocsr(); A.data[:] = 1
deg = np.asarray(A.sum(1)).ravel(); deg[deg == 0] = 1; Wm = sp.diags(1 / deg) @ A
for _ in range(int(E('IT', 4))):
    for lam in (.5, -.53): v = v + lam * (Wm @ v - v)
# frame cull: pinhole camera looking from C to T, world up Z, sensor 36 mm wide
C = np.array([E('CX', 0), E('CY', 0), E('CZ', 0)]); T = np.array([E('TX', 0), E('TY', 0), E('TZ', 0)])
fw = (T - C) / np.linalg.norm(T - C); rt = np.cross(fw, [0, 0, 1.0]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw)
q = v - C; z = q @ fw; W, H = E('W', 1920), E('H', 1200); fx = E('LENS', 100) / 36 * W
u = W / 2 + fx * (q @ rt) / z; w = H / 2 - fx * (q @ up) / z
m = 0.12; ins = (z > 0) & (u > -m * W) & (u < (1 + m) * W) & (w > -m * H) & (w < (1 + m) * H)
keep = ins[f].any(1); f = f[keep]
used = np.unique(f); remap = -np.ones(n, np.int64); remap[used] = np.arange(len(used))
d['v'] = v[used].astype(np.float32); d['f'] = remap[f].astype(np.int32)
for k in ('n', 'w', 'r'): d[k] = d[k][used]
np.savez_compressed(sys.argv[2], **d); print('kept', len(used), 'of', n, 'verts;', len(f), 'faces')
