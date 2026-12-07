"""Pattern + Tooling Lab · 3D draft study. A generic wave-sidewall midsole (TALUS plan outline and rocker, my own
geometry), coloured by draft angle against its pull direction, and the steel it needs: a two-plate mold, or plates
plus four side slides. Three variants: wave as sketched (undercuts), wave with side slides, vertical flutes with draft.
usage: python3 tools/lab_mold.py <out_dir>   -> part_*.glb, mold_*.glb, mold.json (compressed later with gltf-transform)
"""
import sys, os, json
import numpy as np, trimesh
from scipy import ndimage
from skimage import measure
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import talus_lab as T
import fast_simplification as FS

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
DRAFT_OK = 3.0          # degrees: green at or above
RES_P, RES_M = 0.7, 1.3


def grid(res, pad):
    x = np.arange(T.OUT[:, 0].min() - pad, T.OUT[:, 0].max() + pad, res)
    y = np.arange(T.OUT[:, 1].min() - pad, T.OUT[:, 1].max() + pad, res)
    z = np.arange(T.zb(x).min() - pad, T.zt(x).max() + pad, res)
    return x, y, z


def zp(x): return (T.zb(x) + T.zt(x)) / 2          # parting surface: mid-sidewall, follows the rocker


def part_field(kind, res):
    x, y, z = grid(res, 8)
    d2, X, Y = T.plan_sdf(x, y, res)
    X3, Y3, Z3 = X[:, :, None], Y[:, :, None], z[None, None, :]
    zb_, zt_ = T.zb(x)[:, None, None], T.zt(x)[:, None, None]
    t = np.clip((Z3 - zb_) / (zt_ - zb_), 0, 1); mid = zp(x)[:, None, None]
    if kind == 'flute':      # vertical flutes, parallel to the pull, plus 3 deg draft away from the parting line
        w = 1.6 * np.sin(2 * np.pi * X3 / 13.0) * np.ones_like(Z3) - np.tan(np.radians(5.0)) * np.abs(Z3 - mid)
    else:                    # the sketch: diagonal waves running across the sidewall -> ridges that hook the steel
        w = 2.0 * np.sin(2 * np.pi * (t * 1.6 + X3 / 46.0)) * np.sin(np.pi * t) ** .6
    f = np.maximum(np.maximum(d2[:, :, None] - w, zb_ - Z3), Z3 - zt_)
    f = ndimage.gaussian_filter(f, .55)
    return f, (x, y, z)


def mesh_from(f, xyz, res, level=0.0, keep=None, target=None):
    x, y, z = xyz
    v, fc, _, _ = measure.marching_cubes(f, level, spacing=(res, res, res))
    v += np.array([x[0], y[0], z[0]])
    m = trimesh.Trimesh(v, fc, process=True)
    if keep == 'largest': m = max(m.split(only_watertight=False), key=lambda c: len(c.faces))
    if target and len(m.faces) > target:
        vv, ff = FS.simplify(m.vertices.astype(np.float32), m.faces.astype(np.int32), target_reduction=1 - target / len(m.faces))
        m = trimesh.Trimesh(vv, ff, process=True)
    trimesh.smoothing.filter_taubin(m, iterations=4)
    return m


def slide_of(x, y):
    """which slide pulls this sidewall point, and its pull direction"""
    c = np.interp(x, T.G['last']['x'], T.G['last']['c']) if 'last' in T.G else 0 * x
    k = np.where(x > 236, 2, np.where(x < 34, 3, np.where(y > c, 1, 0)))     # 0 lateral, 1 medial, 2 toe, 3 heel
    D = np.array([[0, -1, 0], [0, 1, 0], [1, 0, 0], [-1, 0, 0]], float)
    return k, D[k]


def draft_colours(m, slides):
    V, N = m.vertices, m.vertex_normals
    mid = zp(V[:, 0]); top = V[:, 2] > mid
    pull = np.zeros_like(V); pull[:, 2] = np.where(top, 1, -1)
    if slides:
        t = (V[:, 2] - T.zb(V[:, 0])) / (T.zt(V[:, 0]) - T.zb(V[:, 0]))
        side = (t > .06) & (t < .94) & (np.abs(N[:, 2]) < .985)
        k, D = slide_of(V[:, 0], V[:, 1])
        pull[side] = D[side]
    a = np.degrees(np.arcsin(np.clip((N * pull).sum(1), -1, 1)))
    # green >= 3 deg, yellow 0..3, red undercut (< 0); smooth ramp so the map reads like an analysis
    g = np.array([.18, .70, .36]); yl = np.array([.98, .78, .16]); rd = np.array([.90, .16, .12])
    u = np.clip(a / DRAFT_OK, 0, 1)[:, None]; r = np.clip(-a / 4, 0, 1)[:, None]
    col = np.where(a[:, None] >= 0, yl * (1 - u) + g * u, yl * (1 - r) + rd * r)
    return a, col


def mold(kind, slides, res):
    pf, xyz = part_field(kind, res)
    x, y, z = xyz
    # steel block 12 mm around the part
    X3 = x[:, None, None]; Z3 = z[None, None, :]
    box = np.full(pf.shape, -1.0)
    steel = np.maximum(box, -pf)                      # outside the part
    mid = zp(x)[:, None, None]
    d2, X, Y = T.plan_sdf(x, y, res)
    pieces = {}
    if not slides:
        pieces['top'] = np.maximum(steel, mid - Z3)
        pieces['bottom'] = np.maximum(steel, Z3 - mid)
    else:
        zb_, zt_ = T.zb(x)[:, None, None], T.zt(x)[:, None, None]
        band = (Z3 > zb_ + 1.2) & (Z3 < zt_ - 1.2)
        out = (d2[:, :, None] > -2.5)
        k, _ = slide_of(np.broadcast_to(X[:, :, None], pf.shape), np.broadcast_to(Y[:, :, None], pf.shape))
        sl = band & out
        pieces['top'] = np.maximum(steel, np.where((Z3 >= mid) & ~sl, -1, 1))
        pieces['bottom'] = np.maximum(steel, np.where((Z3 < mid) & ~sl, -1, 1))
        for i, nm in enumerate(['slide_lat', 'slide_med', 'slide_toe', 'slide_heel']):
            pieces[nm] = np.maximum(steel, np.where(sl & (k == i), -1, 1))
    # close the outer faces: pad with air
    meshes = {}
    for nm, fld in pieces.items():
        fld = np.pad(fld, 1, constant_values=1.0)
        fld = ndimage.gaussian_filter(fld.astype(float), .6)
        xyz_p = (np.r_[x[0] - res, x], np.r_[y[0] - res, y], np.r_[z[0] - res, z])
        meshes[nm] = mesh_from(fld, xyz_p, res, target=26000)
    return meshes


def export(meshes_cols, path):
    sc = trimesh.Scene()
    for nm, (m, col) in meshes_cols.items():
        mm = m.copy()
        if col is not None:
            mm.visual = trimesh.visual.ColorVisuals(mm, vertex_colors=(np.c_[col ** 2.2, np.ones(len(col))] * 255).astype(np.uint8))
        mm.vertices = mm.vertices * 0.001             # metres for three.js
        sc.add_geometry(mm, node_name=nm, geom_name=nm)
    sc.export(path)


info = {}
for kind, slides, tag in (('wave', False, 'sketch'), ('wave', True, 'slides'), ('flute', False, 'flutes')):
    pf, xyz = part_field(kind, RES_P)
    pm = mesh_from(pf, xyz, RES_P, keep='largest', target=60000)
    a, col = draft_colours(pm, slides)
    w = pm.area_faces; fa = a[pm.faces].mean(1)
    stats = dict(undercut=round(float(w[fa < 0].sum() / w.sum() * 100), 1), low=round(float(w[(fa >= 0) & (fa < DRAFT_OK)].sum() / w.sum() * 100), 1),
                 ok=round(float(w[fa >= DRAFT_OK].sum() / w.sum() * 100), 1))
    M = mold(kind, slides, RES_M)
    export({'part': (pm, col)}, os.path.join(OUT, f'part_{tag}.glb'))
    export({k: (v, None) for k, v in M.items()}, os.path.join(OUT, f'mold_{tag}.glb'))
    info[tag] = dict(stats=stats, pieces=list(M.keys()))
    print(tag, stats, {k: len(v.faces) for k, v in M.items()})
# parting line (for the overlay): outline at the parting height
o = T.OUT; pl = np.c_[o[:, 0], o[:, 1], zp(o[:, 0])] * 0.001
info['parting'] = pl[::3].round(5).tolist(); info['draft_ok_deg'] = DRAFT_OK
json.dump(info, open(os.path.join(OUT, 'mold.json'), 'w'))
