"""CABINA 01 v3_C: flat end caps (Henry, Dec 22 2026: 'a piece that looks like a cut and should be flat').
geom.loft closes each end with a fan from the section's centroid. On the concave dash profile that fan folds
across the end face (the diagonal crease on the open-side dash end). This patch closes the ends with an ear-cut
triangulation of the outline in its own plane instead, so every cap is one flat face. Everything else in the
v3_C scripts (model3.py, scene3.py, shot4.py from Henry's Drive, unzipped to /home/claude/cab) is unchanged.

usage (from /home/claude/cab):
  python3.11 <repo>/tools/cabina_v3_capfix.py check            # report the old and new cap flatness of DASH / DASH_END
  python3.11 <repo>/tools/cabina_v3_capfix.py SIGNAL hero [t]  # render with shot4 (t = test size)
"""
import sys, os
CAB = '/home/claude/cab'
sys.path[:0] = [CAB, CAB + '/v2/scripts']
os.chdir(CAB)
import numpy as np, trimesh, mapbox_earcut as earcut
import geom
_loft = geom.loft

def flat_cap(ring, flip):
    """triangles (local indices) for one planar outline, wound to face outward like the original fan."""
    c = ring.mean(0); u, s, vt = np.linalg.svd(ring - c); e1, e2, nrm = vt[0], vt[1], vt[2]
    P = np.c_[(ring - c) @ e1, (ring - c) @ e2]
    # drop consecutive duplicates (the dash rounds its last sections to a point-like offset)
    t = earcut.triangulate_float64(P, np.array([len(P)], np.uint32)).reshape(-1, 3)
    # wind like the fan: the fan's first triangle (c, a, b) or (c, b, a) gives the wanted normal
    a, b = ring[0], ring[1]; want = np.cross(a - c, b - c) * (-1 if flip else 1)
    out = []
    for i, j, k in t:
        n = np.cross(ring[j] - ring[i], ring[k] - ring[i])
        out.append((i, j, k) if n @ want >= 0 else (i, k, j))
    return np.array(out, int)

def loft(sections, closed=True, cap=True):
    mesh, UV, fi = _loft(sections, closed=closed, cap=False)
    if not (cap and closed): return mesh, UV, fi
    S = np.asarray(sections, float); m, n, _ = S.shape
    V = np.asarray(mesh.vertices); F = [np.asarray(mesh.faces)]; FI = [fi]
    for row, flip in ((0, True), (m - 1, False)):
        t = flat_cap(S[row], flip) + row * n
        F.append(t); FI.append(np.tile([row if row == 0 else row - 1, 0], (len(t), 1)).astype(float))
    return trimesh.Trimesh(V, np.vstack(F), process=False), UV, np.vstack(FI)
geom.loft = loft

def flatness(name, M):
    """cap faces at the outer end (all three corners on the end plane): how many face the wrong way (folded)."""
    V, F = M.PARTS[name][0], M.PARTS[name][1]; tm = trimesh.Trimesh(V, F, process=False)
    ym = np.abs(V[:, 1]).max(); on = np.abs(np.abs(V[:, 1]) - ym) < 1e-3; capf = on[F].all(1)
    ny = tm.face_normals[capf][:, 1] * np.sign(V[F[capf][:, 0], 1]); return int(capf.sum()), int((ny < 0).sum())

if __name__ == '__main__':
    if sys.argv[1] == 'check':
        import importlib
        geom.loft = _loft; import model3 as A; old = {k: flatness(k, A) for k in ('DASH', 'DASH_END', 'DASH_END_P')}
        geom.loft = loft; del sys.modules['model3']; B = importlib.import_module('model3'); new = {k: flatness(k, B) for k in ('DASH', 'DASH_END', 'DASH_END_P')}
        print('outer cap faces, folded (facing inward): old', old, 'new', new)
    else:
        import shot4
        a = sys.argv; shot4.go(a[1], a[2].split(','), *((960, 540, 32, .07, 'v3/test') if len(a) > 3 else ()))
