"""HILO FB-01 film: export the size 9 last and the one thread (in lay order) from the page's own Rhino file to npz.
Usage: python3 tools/film/hilo_export.py hilo/files/HILO_FB-01_M9.3dm /tmp/hf/m9.npz"""
import sys, numpy as np, rhino3dm as r
f = r.File3dm.Read(sys.argv[1]); P = []; M = []; V = F = None
for o in f.Objects:
    g = o.Geometry; t = type(g).__name__
    if t == 'PolylineCurve':
        q = np.array([[g.Point(i).X, g.Point(i).Y, g.Point(i).Z] for i in range(g.PointCount)])
        if P: q = q[1:]
        P.append(q); M += [o.Attributes.Name] * len(q)
    elif t == 'Mesh':
        V = np.array([[v.X, v.Y, v.Z] for v in g.Vertices])
        F = np.array([[fa[0], fa[1], fa[2]] if fa[2] == fa[3] else [fa[0], fa[1], fa[2]] for fa in g.Faces])
        Q = [[fa[0], fa[2], fa[3]] for fa in g.Faces if fa[2] != fa[3]]
        if Q: F = np.vstack([F, Q])
P = np.vstack(P); np.savez(sys.argv[2], P=P, M=np.array(M), V=V, F=F)
print(len(P), 'thread points,', round(np.linalg.norm(np.diff(P, axis=0), axis=1).sum() / 1000, 2), 'm;', len(V), 'last vertices', V.min(0).round(1), V.max(0).round(1))
# lift the centreline off the last: the base net sits one radius up, the raised modules (bands, ribs, toe, heel, collar, T) stand 3.4 radii up
import trimesh
from scipy.ndimage import gaussian_filter1d as gf
m = trimesh.Trimesh(V, F, process=False); _, _, fi = trimesh.proximity.closest_point(m, P); N = m.face_normals[fi]
c = m.vertices.mean(0); N *= np.sign(((P - c) * N).sum(1))[:, None]; N = gf(N, 3, axis=0); N /= np.linalg.norm(N, axis=1)[:, None]
rad = .56; M = np.array(M); h = np.where(M == 'NET', rad * 1.05, np.where(M == 'LINK', rad, rad * 3.4)); h = gf(h, 6)
# smooth the saw-tooth of the last's cut edges so the rim reads clean in close-up: the boundary loops are smoothed along
# themselves and a 6 mm band of the surface next to them is relaxed (umbrella smoothing); the rest of the last is untouched
import scipy.sparse as sps
from scipy.spatial import cKDTree
e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); k = {(a, b) for a, b in e.tolist()}; nxt = {a: b for a, b in k if (b, a) not in k}; seen = set(); loops = []
for a in list(nxt):
    if a in seen: continue
    l = [a]; seen.add(a); b = nxt[a]
    while b not in seen and b in nxt: l.append(b); seen.add(b); b = nxt[b]
    if len(l) > 20: loops.append(np.array(l))
bd = np.concatenate(loops); nV = len(V)
A = sps.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nV, nV)).tocsr(); A = ((A + A.T) > 0).astype(float); deg = np.asarray(A.sum(1)).ravel()
dist, _ = cKDTree(V[bd]).query(V); band = np.where((dist < 6.0))[0]; band = np.setdiff1d(band, bd); w = np.clip(1 - dist[band] / 6.0, 0, 1)[:, None]
for it in range(40):
    for l in loops: V[l] = .5 * V[l] + .25 * (np.roll(V[l], 1, 0) + np.roll(V[l], -1, 0))
    Lv = (A @ V) / deg[:, None]; V[band] = V[band] * (1 - .6 * w) + Lv[band] * .6 * w
# drop folded slivers (a face that points against its own vertices' mean normal) left at the old cut
tm = trimesh.Trimesh(V, F, process=False); fn = tm.face_normals; vn = tm.vertex_normals; ok = (np.einsum('ij,ij->i', fn, vn[F].mean(1)) > .2); F = F[ok]; print('dropped', (~ok).sum(), 'folded faces')
np.savez(sys.argv[2], P=P, Po=P + N * h[:, None], M=M, V=V, F=F); print('lifted')
