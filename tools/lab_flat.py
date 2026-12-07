"""Pattern + Tooling Lab · 'wrap it, flatten it': the TALUS upper (my own geometry) as pattern parts, with every vertex
known twice, on the last and on the flat. Writes a small binary the page morphs between.
usage: python3 tools/lab_flat.py <talus_lab_dir_with_upper_zones.npz> <out.bin>
format: header uint32[3] = nverts, ntris, nparts; float32 pos3d[n*3]; float32 posflat[n*3]; uint8 part[n]; uint16|uint32 index[t*3]
"""
import sys, os, json
import numpy as np, trimesh
from scipy.spatial import cKDTree
import fast_simplification as FS
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import talus_lab as T

LAB, OUT = sys.argv[1], sys.argv[2]
Z = np.load(os.path.join(LAB, 'upper_zones.npz'))
V, F = Z['V'].astype(float), Z['F']
L = T.G['last']; lx, lc, lz, lh = (np.array(L[k]) for k in ('x', 'c', 'zb', 'h'))
m = trimesh.Trimesh(V, F, process=False); N = m.vertex_normals
c = np.interp(V[:, 0], lx, lc); zc = np.interp(V[:, 0], lx, lz + lh * .45)
dy, dz = V[:, 1] - c, V[:, 2] - zc
outer = (N[:, 1] * dy + N[:, 2] * dz) > 0
th = np.arctan2(dy, dz); r = np.hypot(dy, dz)
s = np.full(len(V), np.nan); xb = np.round(V[:, 0]).astype(int); TB = np.linspace(-np.pi, np.pi, 241)
for xv in np.unique(xb):                        # same flattening as tools/talus_knitmap.py
    k = np.where((xb == xv) & outer)[0]
    if len(k) < 30: continue
    idx = np.clip(np.digitize(th[k], TB) - 1, 0, len(TB) - 2)
    rb = np.array([np.median(r[k][idx == i]) if np.any(idx == i) else np.nan for i in range(len(TB) - 1)])
    tc = (TB[:-1] + TB[1:]) / 2; ok = ~np.isnan(rb)
    if ok.sum() < 8: continue
    rb = np.interp(tc, tc[ok], rb[ok]); rb = np.convolve(np.r_[rb[:2], rb, rb[-2:]], np.ones(5) / 5, 'valid')
    ds = np.hypot(rb, np.gradient(rb, tc)) * (tc[1] - tc[0]); cum = np.cumsum(ds); cum -= np.interp(0, tc, cum)
    s[k] = np.interp(th[k], tc, cum)
good = outer & ~np.isnan(s) & (V[:, 0] > 6)
# pattern parts: 0 vamp, 1 lateral quarter, 2 medial quarter, 3 heel / collar, 4 heel counter (clip), 5 toe cap, 6 cage
part = np.where(V[:, 0] > 128, 0, np.where(V[:, 0] > 58, np.where(dy < 0, 1, 2), 3))
part = np.where(Z['heel'] < 0, 4, part); part = np.where(Z['toe'] < 0, 5, part); part = np.where(Z['strap'] < 0, 6, part)
fk = good[F].all(1)
sub = trimesh.Trimesh(V, F[fk], process=False); sub.remove_unreferenced_vertices()
vv, ff = FS.simplify(sub.vertices.astype(np.float32), sub.faces.astype(np.int32), target_reduction=1 - 34000 / len(sub.faces))
src = np.where(good)[0]; tree = cKDTree(V[src]); _, nn = tree.query(vv); nn = src[nn]
P3 = vv.astype(np.float32); PF = np.c_[V[nn, 0], s[nn], np.zeros(len(nn))].astype(np.float32)
# drop triangles that tear on the flat (seam at the bite line / big stretch)
e = lambda P, a, b: np.linalg.norm(P[ff[:, a]] - P[ff[:, b]], axis=1)
l3 = np.maximum.reduce([e(P3, 0, 1), e(P3, 1, 2), e(P3, 2, 0)]); lf = np.maximum.reduce([e(PF, 0, 1), e(PF, 1, 2), e(PF, 2, 0)])
ff = ff[lf < np.maximum(1.8 * l3, 3.0)]
# centre both states on the same origin (mm -> m)
cx = (P3[:, 0].min() + P3[:, 0].max()) / 2
P3[:, 0] -= cx; PF[:, 0] -= cx; P3[:, 2] -= P3[:, 2].min()
PF[:, 2] = 0.0
pa = part[nn].astype(np.uint8)
idx = ff.astype(np.uint16 if len(vv) < 65535 else np.uint32)
with open(OUT, 'wb') as fh:
    fh.write(np.array([len(vv), len(ff), 7], np.uint32).tobytes())
    fh.write((P3 * .001).astype(np.float32).tobytes()); fh.write((PF * .001).astype(np.float32).tobytes()); fh.write(pa.tobytes())
    if len(pa) % 2: fh.write(b'\0')
    fh.write(idx.tobytes())
area3 = trimesh.Trimesh(P3, ff, process=False).area; areaf = trimesh.Trimesh(PF, ff, process=False).area
print('verts', len(vv), 'tris', len(ff), 'bytes', os.path.getsize(OUT), 'area 3D/flat', round(area3 / 100, 1), round(areaf / 100, 1), 'cm2')
json.dump(dict(area3=round(float(area3) / 100, 1), areaf=round(float(areaf) / 100, 1)), open(OUT.replace('.bin', '.json'), 'w'))
