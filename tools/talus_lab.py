"""TALUS Computational Lab: geometry engine (Tigre Studio, 2026).
Builds real meshes from talus/geo.json (mm):
  midsole volume  = plan outline x [rocker bottom zb(x) .. bite line zt(x)], rounded edges
  pressure field  = the 69 stride-pressure lug samples, Gaussian-interpolated over the plan
  lattices        = gyroid TPMS sheet, Voronoi strut foam, hex prism cells; all graded by pressure
                    and capped by a footbed plate and an outsole carrier plate
  upper           = lofted from the women's W8 last sections (superellipse), seated on the bite line,
                    collar cut low, knit ribs displaced along a flow field
usage: python3 tools/talus_lab.py <out_dir> [gyroid|voronoi|hex|upper|field|all] [res_mm] [json params]
"""
import sys, os, json, math
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from matplotlib.path import Path
from skimage import measure
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
G = json.load(open(os.path.join(HERE, '..', 'talus', 'geo.json')))
XS, ZB, ZT = np.array(G['xs']), np.array(G['zb']), np.array(G['zt'])
OUT = np.array(G['outline'])
LUGS = np.array(G['lugs'])


CUP, CUPW = 8.0, 4.2
def cup_h(x): return np.interp(x, [0, 40, 120, 200, 272], [13, 11, 7, 6, 9])
def _np_ones(n): return np.ones(n)
ZB_LIFT = None   # HP-03: (xs, lift mm) raises the bottom, trimming stack (heel a little, forefoot more)
def zb(x): return np.interp(x, XS, ZB) + (np.interp(x, *ZB_LIFT) if ZB_LIFT is not None else 0)
def zt(x): return np.interp(x, XS, ZT)


def pressure(x, y, sig=16.0):
    """normalised stride pressure 0..1 at plan points (Gaussian-weighted lug samples)"""
    d2 = (x[..., None] - LUGS[:, 0]) ** 2 + (y[..., None] - LUGS[:, 1]) ** 2
    w = np.exp(-d2 / (2 * sig * sig))
    p = (w * LUGS[:, 2]).sum(-1) / (w.sum(-1) + 1e-6)
    p = (p - LUGS[:, 2].min()) / (LUGS[:, 2].max() - LUGS[:, 2].min())
    return np.clip(p, 0, 1)


def grid(res):
    x = np.arange(-6, 276, res); y = np.arange(-58, 56, res); z = np.arange(-3, 52, res)
    return x, y, z


def plan_sdf(x, y, res):
    """signed 2D distance (mm, negative inside) to the bottom-unit outline"""
    X, Y = np.meshgrid(x, y, indexing='ij')
    inside = Path(OUT).contains_points(np.c_[X.ravel(), Y.ravel()]).reshape(X.shape)
    d_in = ndimage.distance_transform_edt(inside) * res
    d_out = ndimage.distance_transform_edt(~inside) * res
    return np.where(inside, -d_in, d_out), X, Y


def midsole_sdf(res, inset=0.0):
    x, y, z = grid(res)
    d2, X, Y = plan_sdf(x, y, res)
    d2 = d2 + inset
    lo = zb(x)[:, None, None]
    D2 = d2[:, :, None]
    hi = zt(x)[:, None, None] + cup_h(x)[:, None, None] * np.clip(1 + D2 / CUPW, 0, 1) ** 2   # rim rises at the edge and wraps the upper
    Z = z[None, None, :]
    dz = np.maximum(lo - Z, Z - hi)                       # outside the slab if > 0
    r = 3.0                                               # edge round
    q = np.stack(np.broadcast_arrays(D2 + r, dz + r), 0)
    outside = np.linalg.norm(np.maximum(q, 0), axis=0)
    sdf = outside + np.minimum(np.maximum(D2 + r, dz + r), 0) - r
    return sdf.astype(np.float32), (x, y, z), X, Y


def plates(Z, x, d2, top_t=3.4, bot_t=2.8):
    """footbed plate + cup rim above, outsole carrier below (sdf, <0 inside)"""
    lo = zb(x)[:, None, None]; base = zt(x)[:, None, None]
    D2 = d2[:, :, None]; hi = base + cup_h(x)[:, None, None] * np.clip(1 + D2 / CUPW, 0, 1) ** 2
    top = np.maximum(base - top_t - Z, Z - hi)
    bot = np.maximum(lo - Z, Z - (lo + bot_t))
    return np.minimum(top, bot)


def lattice_field(kind, P3, X3, Y3, Z3, prm):
    if kind == 'gyroid':
        k = 2 * np.pi / prm['cell']
        g = np.sin(k * X3) * np.cos(k * Y3) + np.sin(k * Y3) * np.cos(k * Z3) + np.sin(k * Z3) * np.cos(k * X3)
        t = prm['tmin'] + (prm['tmax'] - prm['tmin']) * P3 ** prm['gamma']
        return (np.abs(g) - t) / k                        # approx distance (mm)
    if kind == 'voronoi':
        rng = np.random.default_rng(prm.get('seed', 7))
        n = prm.get('n', 5200)
        bx = prm.get('box', [(-6, 276), (-58, 56), (-3, 52)])
        pts = np.c_[rng.uniform(*bx[0], n), rng.uniform(*bx[1], n), rng.uniform(*bx[2], n)]
        pp = pressure(pts[:, 0], pts[:, 1]) if 'box' not in prm else _np_ones(len(pts))
        keep = rng.uniform(0, 1, n) < (prm['dmin'] + (1 - prm['dmin']) * pp ** prm['gamma'])
        pts = pts[keep]
        tree = cKDTree(pts)
        q = np.c_[X3.ravel(), Y3.ravel(), Z3.ravel()]
        d, _ = tree.query(q, k=3, workers=-1)
        f = (d[:, 2] - d[:, 0]).reshape(X3.shape)         # small along Voronoi edges -> struts
        t = prm['tmin'] + (prm['tmax'] - prm['tmin']) * P3 ** prm['gamma']
        return f - t
    if kind == 'bcc':
        c = prm['cell']; U = [np.mod(A + c / 2, c) - c / 2 for A in (X3, Y3, Z3)]
        d = None
        for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            dirn = np.array([sx, sy, 1.0]) / np.sqrt(3)
            proj = U[0] * dirn[0] + U[1] * dirn[1] + U[2] * dirn[2]
            dd = np.sqrt(np.maximum(U[0] ** 2 + U[1] ** 2 + U[2] ** 2 - proj ** 2, 0))
            d = dd if d is None else np.minimum(d, dd)
        node = np.sqrt(U[0] ** 2 + U[1] ** 2 + U[2] ** 2) - prm['node']
        t = prm['tmin'] + (prm['tmax'] - prm['tmin']) * P3 ** prm['gamma']
        sm = 1.2; a_ = d - t; b_ = node; h_ = np.clip(.5 + .5 * (b_ - a_) / sm, 0, 1)
        return b_ * (1 - h_) + a_ * h_ - sm * h_ * (1 - h_)                  # smooth-union of struts and nodes
    if kind == 'hex':
        s = prm['cell']; a = X3 / s; b = Y3 / s
        # distance to hexagon cell walls in plan (axial hex grid)
        qx = (2 / 3) * a; qy = (-1 / 3) * a + (np.sqrt(3) / 3) * b
        cx = np.round(qx); cy = np.round(qy); cz = np.round(-qx - qy)
        dx = np.abs(cx - qx); dy = np.abs(cy - qy); dzz = np.abs(cz + qx + qy)
        fix_x = (dx > dy) & (dx > dzz); fix_y = (~fix_x) & (dy > dzz)
        cx = np.where(fix_x, -cy - cz, cx); cy = np.where(fix_y, -cx - cz, cy)
        hx = s * 1.5 * cx; hy = s * np.sqrt(3) * (cy + cx / 2)
        lx = np.abs(X3 - hx); ly = np.abs(Y3 - hy)
        hexd = np.maximum(ly, (lx * np.sqrt(3) + ly) / 2)  # hex 'radius' from cell centre
        wall_r = s * np.sqrt(3) / 2
        t = prm['tmin'] + (prm['tmax'] - prm['tmin']) * P3 ** prm['gamma']
        return (wall_r - hexd) - t                        # >0 inside the open cell -> wall where <=0
    raise ValueError(kind)


def build_midsole(kind, res, prm, out):
    sdf, (x, y, z), X, Y = midsole_sdf(res)
    X3 = np.broadcast_to(X[:, :, None], sdf.shape); Y3 = np.broadcast_to(Y[:, :, None], sdf.shape)
    Z3 = np.broadcast_to(z[None, None, :], sdf.shape)
    P = pressure(X, Y); P3 = np.broadcast_to(P[:, :, None], sdf.shape)
    lat = lattice_field(kind, P3, X3, Y3, Z3, prm)
    core = np.maximum(lat, sdf)
    d2, _, _ = plan_sdf(x, y, res)
    solid = np.minimum(core, np.maximum(plates(Z3, x, d2), sdf))
    solid = ndimage.gaussian_filter(solid, .6)
    v, f, n, _ = measure.marching_cubes(solid, 0.0, spacing=(res, res, res))
    v += np.array([x[0], y[0], z[0]])
    m = trimesh.Trimesh(v, f, process=True)
    m = max(m.split(only_watertight=False), key=lambda c: len(c.faces)) if len(m.faces) else m
    trimesh.smoothing.filter_taubin(m, iterations=6)
    vol_full = float((sdf < 0).sum()) * res ** 3; vol = float((solid < 0).sum()) * res ** 3
    m.export(os.path.join(out, f'mid_{kind}.ply'))
    stats = dict(kind=kind, res=res, faces=len(m.faces), rel_density=round(vol / vol_full, 3),
                 mass_g=round(vol / 1000 * 0.25 * 1.0, 1), params=prm)   # printed TPU-elastomer ~0.25 g/cc effective? see note
    json.dump(stats, open(os.path.join(out, f'mid_{kind}.json'), 'w'), indent=1)
    print(stats)
    return stats


HP03_LIFT = ([0, 110, 150, 185, 210, 272], [2.0, 2.0, 2.5, 3.6, 4.5, 4.5])   # 36/30 -> 34/26 mm, 8 mm drop (Brooks trail lab drops run 8-9)


def build_hp03(res, prm, out, wsc=.71, rake=.22, skin_h=2.2, skin_f=1.4, bulge=1.6, top_t=2.2, bot_t=2.0, nrib=3, rib_w=.42,
               xend=(300, 182, 228, 300), arch=(92, 140, 6.0), name='mid_hp03', style='blade', rail=(.84, .95), tfloor=.21):
    """TALUS HP-03 midsole: HP-02 made commercial. Heel keeps its stack, the forefoot drops 4 mm; three ribs rake down toward the
    toe and the middle ones run out at the midfoot and the ball, so the side reads as a wedge; thinner footbed and carrier; an arch
    window where nothing loads; walls re-graded for a stiffer resin (wsc)."""
    global ZB_LIFT
    ZB_LIFT = HP03_LIFT
    sdf, (x, y, z), X, Y = midsole_sdf(res)
    X3 = np.broadcast_to(X[:, :, None], sdf.shape); Y3 = np.broadcast_to(Y[:, :, None], sdf.shape); Z3 = np.broadcast_to(z[None, None, :], sdf.shape)
    P = pressure(X, Y); P3 = np.broadcast_to(P[:, :, None], sdf.shape)
    lo = zb(x)[:, None, None]; hi = zt(x)[:, None, None]
    t = np.clip((Z3 - lo) / np.maximum(hi - lo, 1), 0, 1.2)
    ph = t * nrib - .35 + rake * (X3 - 140) / 100
    k = np.clip(np.round(ph), 0, len(xend) - 1).astype(int)
    xe = np.asarray(xend, float)[k]
    fk = np.clip((xe - X3) / 28, 0, 1) ** .7                                                  # each rib tapers out at its own station
    wid = rib_w * fk * (1 + .3 * np.clip(1 - X3 / 140, 0, 1))
    band = np.cos(2 * np.pi * ph)
    rib_d = (np.arccos(np.clip(band, -1, 1)) / (2 * np.pi) - wid / 2) * (hi - lo) / nrib
    rib_d = np.where(wid > .02, rib_d, 9.0)
    if style == 'blade':
        # a solid heel haunch that sweeps down to a thin toe blade (the car's rear quarter), plus one rail under the rim;
        # the open lattice shows above the blade from midfoot to toe, where the foot flexes and wants to feel light
        st_ = hi - lo
        u_ = np.clip((168 - X3) / 138, 0, 1)                                              # 1 at the heel, 0 from the ball forward
        hb2 = (.19 + .76 * u_ ** 1.5 + .12 * np.clip((X3 - 215) / 60, 0, 1) ** 2) * st_   # blade top: a concave sweep, kicking up with the toe spring
        blade = (Z3 - lo) - hb2
        tn = (Z3 - lo) / np.maximum(st_, 1)
        rail_d = np.maximum(rail[0] - tn, tn - rail[1]) * st_
        rail_d = np.where(X3 > 18, rail_d, 9.0)
        rib_d = np.minimum(blade, rail_d)
    d2, _, _ = plan_sdf(x, y, res)
    skin = (skin_f + (skin_h - skin_f) * np.clip(1 - (X3 - 60) / 140, 0, 1))
    outer = sdf - bulge * np.clip(-rib_d / 1.2, 0, 1)
    if style == 'blade':   # v9's stacked lines survive as two debossed grooves in the heel haunch, running out along the blade
        for lv in (.36, .62):
            outer = outer + .7 * np.exp(-((tn - lv) * st_ / .75) ** 2) * np.clip((hb2 / st_ - lv - .05) / .06, 0, 1)
    shell = np.maximum(outer, -(sdf + skin))
    ribs = np.maximum(shell, rib_d)
    pr = dict(prm); pr['tmin'] *= wsc; pr['tmax'] *= wsc
    k_ = 2 * np.pi / pr['cell']; g_ = np.sin(k_ * X3) * np.cos(k_ * Y3) + np.sin(k_ * Y3) * np.cos(k_ * Z3) + np.sin(k_ * Z3) * np.cos(k_ * X3)
    edge = .1 * np.clip(1 + sdf / 5, 0, 1)                                                     # a slightly denser band at the sidewall: edge stability, and it reads solid
    lat = (np.abs(g_) - np.maximum(pr['tmin'] + (pr['tmax'] - pr['tmin']) * P3 ** pr['gamma'], tfloor) - edge) / k_      # printable floor on the thinnest walls
    core = np.maximum(lat, sdf)
    pl = np.maximum(plates(Z3, x, d2, top_t, bot_t), sdf)
    # arch window: the carrier and the bottom of the lattice are carved away where the stride never loads
    a0, a1, dep = arch
    win = np.clip((X3 - a0) / 12, 0, 1) * np.clip((a1 - X3) / 12, 0, 1)
    gz = dep * win * np.clip((-d2[:, :, None] - 10) / 6, 0, 1)
    cut = (lo + gz) - Z3                                                                       # >0 inside the window
    solid = np.minimum(np.minimum(core, ribs), pl)
    solid = np.where(gz > .3, np.maximum(solid, cut), solid)
    parts = {}
    for nm_, fld_ in (('core', np.where(gz > .3, np.maximum(core, cut), core)), ('ribs', ribs), ('plates', np.where(gz > .3, np.maximum(pl, cut), pl))):
        parts[nm_] = round(float((fld_ < 0).sum()) * res ** 3 / 1000 * 1.05, 1)
    tot = round(float((solid < 0).sum()) * res ** 3 / 1000 * 1.05, 1)
    pl_in = np.where(gz > .3, np.maximum(pl, cut), pl) < 0; rb_in = (ribs < 0) & ~pl_in; cr_in = (solid < 0) & ~pl_in & ~rb_in
    parts['disjoint'] = {k_: round(float(v_.sum()) * res ** 3 / 1000 * 1.05, 1) for k_, v_ in (('plates', pl_in), ('blade', rb_in), ('core', cr_in))}
    ZB_LIFT = None
    if os.environ.get('NOMESH'):
        print('parts g', parts, 'total', tot); return parts
    solid = ndimage.gaussian_filter(solid, .6)
    v, f, n, _ = measure.marching_cubes(solid, 0.0, spacing=(res, res, res))
    v += np.array([x[0], y[0], z[0]])
    m = trimesh.Trimesh(v, f, process=True)
    m = max(m.split(only_watertight=False), key=lambda c: len(c.faces))
    trimesh.smoothing.filter_taubin(m, iterations=6)
    m.export(os.path.join(out, name + '.ply'))
    st = dict(kind='hp03', res=res, faces=len(m.faces), mass_g=tot, parts=parts, params=pr, wsc=wsc, nrib=nrib, lift=HP03_LIFT)
    json.dump(st, open(os.path.join(out, name + '.json'), 'w'), indent=1); print(st); return st


# ---------------------------------------------------------------- upper from the last

def build_hp02(res, prm, out, nrib=4, rib_w=.4, skin=2.6, bulge=1.8, top_t=3.4, bot_t=2.8):
    """TALUS HP-02 midsole: v9 geometry (rocker, bevel, toe spring, stacked sidewall lines) printed as a part.
    The sidewall lines become solid printed ribs that follow the rocker; the stride-graded gyroid shows between them."""
    sdf, (x, y, z), X, Y = midsole_sdf(res)
    X3 = np.broadcast_to(X[:, :, None], sdf.shape); Y3 = np.broadcast_to(Y[:, :, None], sdf.shape); Z3 = np.broadcast_to(z[None, None, :], sdf.shape)
    P = pressure(X, Y); P3 = np.broadcast_to(P[:, :, None], sdf.shape)
    lo = zb(x)[:, None, None]; hi = zt(x)[:, None, None]
    t = np.clip((Z3 - lo) / np.maximum(hi - lo, 1), 0, 1.2)
    # band field: 1 at a rib centre, 0 between; ribs thicken toward the heel the way v9's shelves do
    ph = t * nrib - .35
    band = np.cos(2 * np.pi * ph)
    wid = rib_w * (1 + .35 * np.clip(1 - X3 / 140, 0, 1))
    rib_d = (np.arccos(np.clip(band, -1, 1)) / (2 * np.pi) - wid / 2) * (hi - lo) / nrib      # mm from rib edge (<0 inside a rib)
    d2, _, _ = plan_sdf(x, y, res)
    outer = sdf - bulge * np.clip(-rib_d / 1.2, 0, 1)                                       # ribs stand proud of the lattice
    shell = np.maximum(outer, -(sdf + skin))                                               # a skin of thickness 'skin' at the sidewall
    ribs = np.maximum(shell, rib_d)
    lat = lattice_field('gyroid', P3, X3, Y3, Z3, prm)
    core = np.maximum(lat, sdf)
    solid = np.minimum(np.minimum(core, ribs), np.maximum(plates(Z3, x, d2, top_t, bot_t), sdf))
    solid = ndimage.gaussian_filter(solid, .6)
    parts = {}
    for nm_, fld_ in (('core', core), ('ribs', ribs), ('plates', np.maximum(plates(Z3, x, d2, top_t, bot_t), sdf))):
        parts[nm_] = round(float((fld_ < 0).sum()) * res ** 3 / 1000 * 1.05, 1)
    if os.environ.get('NOMESH'):
        print('parts g', parts, 'total', round(float((solid < 0).sum()) * res ** 3 / 1000 * 1.05, 1)); return parts
    v, f, n, _ = measure.marching_cubes(solid, 0.0, spacing=(res, res, res))
    v += np.array([x[0], y[0], z[0]])
    m = trimesh.Trimesh(v, f, process=True)
    m = max(m.split(only_watertight=False), key=lambda c: len(c.faces))
    trimesh.smoothing.filter_taubin(m, iterations=6)
    m.export(os.path.join(out, 'mid_hp02.ply'))
    vol_full = float((sdf < 0).sum()) * res ** 3; vol = float((solid < 0).sum()) * res ** 3
    st = dict(kind='hp02', res=res, faces=len(m.faces), rel_density=round(vol / vol_full, 3), mass_g=round(vol / 1000 * 1.05, 1), params=prm, nrib=nrib)
    json.dump(st, open(os.path.join(out, 'mid_hp02.json'), 'w'), indent=1); print(st); return st

def build_upper(out, nu=480, nv=360, rib=1.3):
    L = G['last']; lx = np.array(L['x']); lw = np.array(L['w']); lh = np.array(L['h']); lc = np.array(L['c']); lz = np.array(L['zb'])
    u = np.linspace(0, 1, nu)
    xs = lx[0] + (lx[-1] - lx[0]) * (1 - np.cos(np.pi * u)) / 2            # denser at heel and toe
    xg = xs.copy(); xs = xs + 5.5 * np.clip((xs - 200) / 62, 0, 1) ** 2 - 3.0 * np.clip((40 - xs) / 31, 0, 1) ** 2   # reach the midsole toe and heel
    w = np.interp(xg, lx, lw); h = np.interp(xg, lx, lh); c = np.interp(xg, lx, lc); z0 = np.interp(xg, lx, lz)
    # close the ends smoothly instead of collapsing to a line
    end = np.clip(np.minimum(xg - lx[0], lx[-1] - xg) / 22, 0, 1)
    w = np.maximum(w, 52 * np.sqrt(np.clip((xg - lx[0]) / 26, 0, 1)) * (xg < 120) + 22 * np.sqrt(end) * (xg >= 120))
    h = np.where(xg > 200, np.maximum(h, 20 * np.sqrt(end)), h)
    off = 1.8                                                              # material over the last
    t = np.linspace(-np.pi / 2, 3 * np.pi / 2, nv, endpoint=False)          # around the section, start at bottom
    ct, st = np.cos(t), np.sin(t)
    n_ex = np.interp(xg, [9, 40, 120, 200, 262], [2.2, 2.8, 2.8, 2.5, 2.0])[:, None]   # superellipse: boxy midfoot, round toe + heel
    sy = np.sign(ct)[None] * np.abs(ct)[None] ** (2 / n_ex); sz = np.sign(st)[None] * np.abs(st)[None] ** (2 / n_ex)
    Y = c[:, None] + (w[:, None] / 2 + off) * sy
    up_o = OUT[OUT[:, 1] >= 0]; lo_o = OUT[OUT[:, 1] < 0]
    ymax = np.interp(xs, *zip(*sorted(zip(up_o[:, 0], up_o[:, 1])))); ymin = np.interp(xs, *zip(*sorted(zip(lo_o[:, 0], lo_o[:, 1]))))
    low = np.clip(-sz, 0, 1) ** 1.6                                     # 1 at the bottom of the section, 0 at mid height
    tgt = np.where(sy > 0, ymax[:, None] - 3.0, ymin[:, None] + 3.0)
    Y = Y + (tgt - Y) * low * (np.abs(sy) > .05)
    Zc = z0[:, None] + h[:, None] / 2
    Z = Zc + (h[:, None] / 2 + off) * sz
    bite = zt(xs)[:, None] - 1.2
    Z = np.maximum(Z, bite)                                                # seated on the midsole: never below the bite line
    X = np.repeat(xs[:, None], nv, 1)
    rnd = 1 - np.sqrt(np.clip(1 - sy ** 2, 0, 1))                            # 0 at the centreline, 1 at the sides
    fh = np.clip(1 - (xs - xs[0]) / 34, 0, 1)[:, None] ** 1.2; X = X + 16 * rnd * fh   # heel cup: round in plan, full width
    ft = np.clip(1 - (xs[-1] - xs) / 34, 0, 1)[:, None] ** 1.5; X = X - 16 * rnd * ft  # toe: round almond tip
    # toe: round the tip in plan and profile
    tip = np.clip((xs - 236) / 30, 0, 1)[:, None]
    V = np.stack([X, Y, Z], -1)
    # normals for displacement
    du = np.gradient(V, axis=0); dv = np.gradient(V, axis=1)
    N = np.cross(du, dv); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
    if np.mean(N[..., 2][:, nv // 2 - 5: nv // 2 + 5]) < 0: N = -N        # outward
    # flow-field knit ribs: lines that sweep from the heel down and forward (like ref 3), amplitude graded
    s_ = (Z - bite) / np.maximum(1, (Zc + h[:, None] / 2 + off) - bite)   # 0 at bite line .. 1 at top
    # diamond 3D knit: two crossing wave families that sweep back toward the heel (ref: NMD-style engineered knit)
    flow = 9 * np.sin(X / 40 + s_ * 2.0)
    p1 = 0.36 * (X + 0.9 * (Z - bite)) + flow; p2 = 0.36 * (X - 0.9 * (Z - bite)) - flow
    zone = np.clip(1.25 - s_ * 1.3, 0, 1) * np.clip(1.15 - (X - lx[0]) / 230, .25, 1)   # strongest low and at the heel
    amp = rib * zone * np.clip((X - lx[0]) / 20, 0, 1)
    disp = amp * (np.abs(np.sin(p1)) * np.abs(np.sin(p2))) ** 0.7 * (Z > bite + 0.5)
    V = V + N * disp[..., None]
    # collar: open the top for x < throat end, low NMD-style line
    top = Zc + h[:, None] / 2 + off
    collar = z0[:, None] + np.interp(xs, [0, 18, 45, 80, 112, 130], [64, 60, 50, 44, 50, 999])[:, None]
    cut = (V[..., 2] > collar) & (sz > 0.15)
    # snap the first kept ring vertex to the collar line so the edge is smooth
    for i in range(nu):
        if not cut[i].any(): continue
        js = np.where(~cut[i])[0]
        for j in js:
            if cut[i, (j + 1) % nv] or cut[i, (j - 1) % nv]:
                V[i, j, 2] = min(V[i, j, 2], collar[i, 0])
    keep = ~cut
    # faces
    idx = np.arange(nu * nv).reshape(nu, nv)
    F = []
    for i in range(nu - 1):
        for j in range(nv):
            a, b, c2, d = idx[i, j], idx[i + 1, j], idx[i + 1, (j + 1) % nv], idx[i, (j + 1) % nv]
            if keep[i, j] and keep[i + 1, j] and keep[i + 1, (j + 1) % nv] and keep[i, (j + 1) % nv]:
                F += [[a, b, c2], [a, c2, d]]
    VV = V.reshape(-1, 3)
    m = trimesh.Trimesh(VV, np.array(F), process=False)
    m.remove_unreferenced_vertices()
    # vertex attributes for shading: height above bite (mm) and normalised length
    m.export(os.path.join(out, 'upper.ply'))
    # collar roll path: the longest open boundary, smoothed
    try:
        ent = m.outline(); best = max(ent.discrete, key=len)
        P = np.array(best)
        for _ in range(6): P = (np.roll(P, 1, 0) + 2 * P + np.roll(P, -1, 0)) / 4
        json.dump(P[::2].round(2).tolist(), open(os.path.join(out, 'collar.json'), 'w'))
    except Exception as e: print('collar', e)
    def lift(sm, d):
        n = sm.vertex_normals.copy(); v = sm.vertices
        rad = np.c_[v[:, 0] - np.clip(v[:, 0], 70, 190), v[:, 1] - np.interp(v[:, 0], lx, lc), v[:, 2] - (np.interp(v[:, 0], lx, lz) + 25)]
        flip = (n * rad).sum(1) < 0; n[flip] *= -1
        sm.vertices = v + n * d; return sm
    # heel clip: the upper behind x=58, from the bite line up a swept edge (TPU counter, NMD-style)
    Vf = m.vertices; fc = Vf[m.faces].mean(1)
    edge = zt(fc[:, 0]) + 34 - 0.42 * np.clip(fc[:, 0] - 9, 0, 80)
    sel = (fc[:, 0] < 72) & (fc[:, 2] < edge)
    hc = lift(m.submesh([np.where(sel)[0]], append=True), .9); hc.export(os.path.join(out, 'heelclip.ply'))
    # lacing cage: two flow bands per side, from the heel-clip base sweeping up to the eyelet row (TALUS 'wing', not stripes)
    # eyelet row (from the site model, mm): straps fan from each eyelet down and back to the bite line
    EY = [(108.9, 94.2), (121.2, 99.0), (132.4, 96.6), (144.8, 92.0), (157.2, 86.6), (169.3, 81.2), (181.2, 76.3)]
    sel3 = np.zeros(len(fc), bool); xx, zz = fc[:, 0], fc[:, 2]
    for k, (ex, ez) in enumerate(EY):
        ax_, az_ = ex - 26 - 4 * k, zt(ex - 26 - 4 * k) + 2                 # anchor on the bite line, raking back
        dx, dz = ax_ - ex, az_ - ez; L2 = dx * dx + dz * dz
        t_ = np.clip(((xx - ex) * dx + (zz - ez) * dz) / L2, 0, 1)
        d_ = np.hypot(xx - (ex + t_ * dx), zz - (ez + t_ * dz))
        sel3 |= d_ < (1.6 + 2.6 * t_)                                         # narrow at the eyelet, wider where it lands
    sel3 &= (np.abs(fc[:, 1] - np.interp(fc[:, 0], lx, lc)) > 14)
    cg = lift(m.submesh([np.where(sel3)[0]], append=True), 1.2); cg.export(os.path.join(out, 'cage.ply'))
    # toe bumper overlay
    edge2 = zt(fc[:, 0]) + 8 + 0.55 * np.clip(fc[:, 0] - 215, 0, 60)
    sel2 = (fc[:, 0] > 205) & (fc[:, 2] < edge2)
    tb = lift(m.submesh([np.where(sel2)[0]], append=True), .7); tb.export(os.path.join(out, 'toecap.ply'))
    meta = dict(collar=[float(v) for v in np.interp([0, 30, 70, 110], [0, 30, 70, 110], [60, 57, 51, 56])], rib_amp=rib, verts=len(m.vertices))
    json.dump(meta, open(os.path.join(out, 'upper.json'), 'w')); print('upper', meta)


def build_upper_sdf(out, res=0.75, rib=1.3, off=1.8, thick=1.6):
    """upper as an offset shell of the last volume: round heel and toe for free, seated on the bite line"""
    L = G['last']; lx = np.array(L['x']); lw = np.array(L['w']); lh = np.array(L['h']); lc = np.array(L['c']); lz = np.array(L['zb'])
    x = np.arange(-4, 276, res); y = np.arange(-58, 56, res); z = np.arange(24, 112, res)
    X, Y, Z = np.meshgrid(x, y, z, indexing='ij')
    w = np.interp(x, lx, lw); h = np.interp(x, lx, lh); c = np.interp(x, lx, lc); z0 = np.interp(x, lx, lz)
    # keep the full width to the ends; the distance field + blur rounds them
    w = np.maximum(w, np.interp(x, [lx[0], lx[0] + 6, 120, 240, lx[-1] + 4], [44, 50, 50, 40, 0]) * (x < 120) + np.maximum(w, 0) * (x >= 120))
    h = np.where(x > 230, np.maximum(h, np.interp(x, [230, 266], [26, 8])), h)
    up_o = OUT[OUT[:, 1] >= 0]; lo_o = OUT[OUT[:, 1] < 0]
    ymax = np.interp(x, *zip(*sorted(zip(up_o[:, 0], up_o[:, 1])))); ymin = np.interp(x, *zip(*sorted(zip(lo_o[:, 0], lo_o[:, 1]))))
    n_ex = np.interp(x, [9, 40, 120, 200, 262], [2.4, 2.8, 2.9, 2.6, 2.2])
    zc = (z0 + h / 2)[:, None, None]; hz = np.maximum(h / 2, .5)[:, None, None]
    sz = (Z - zc) / hz
    # half-width at each height: superellipse, flared toward the outline near the bottom
    base = np.maximum(w / 2, .3)[:, None, None]
    hw = base * np.clip(1 - np.abs(np.clip(sz, -1, 1)) ** n_ex[:, None, None], 0, 1) ** (1 / n_ex[:, None, None])
    flare = np.clip(-sz, 0, 1) ** 1.6
    FL = float(os.environ.get('TALUS_FL', 8.0))    # upper's flare line sits this far inside the outline, so its outer face tucks just inside the rim
    cy = c[:, None, None]
    fz = np.clip(1 - (Z - zt(x)[:, None, None]) / 16, 0, 1) ** 1.3          # last 16 mm above the bite: land on the flare line
    flare = np.maximum(flare * (sz < 0), fz)
    hw_m = hw + (np.maximum(ymax[:, None, None] - FL - cy, 3.0) - hw) * flare   # pulls in where the last is wider than the platform, too
    hw_l = hw + (np.maximum(cy - (ymin[:, None, None] + FL), 3.0) - hw) * flare
    Rh = 27.0; xh0 = lx[0] - 4
    capw = np.sqrt(np.clip(Rh ** 2 - np.clip(xh0 + Rh - x, 0, Rh) ** 2, 0, None))[:, None, None]     # round heel in plan
    capw = np.where((x < xh0 + Rh)[:, None, None], capw, 999)
    bl = np.clip((-0.1 - sz) / 0.5, 0, 1)                 # near the bite the platform outline governs (smooth hand-over, no step)
    hw_m = np.minimum(hw_m, capw) * (1 - bl) + hw_m * bl; hw_l = np.minimum(hw_l, capw) * (1 - bl) + hw_l * bl
    capw = np.where(bl > 0, 999, capw)
    xtoe = OUT[:, 0].max() - FL
    inside = np.where(Y > cy, (Y - cy) < hw_m, (cy - Y) < hw_l) & (np.abs(sz) <= 1) & ((x > lx[0] - 4) & (x < np.minimum(lx[-1] + 3, xtoe)))[:, None, None]
    inside |= (Z < zt(x)[:, None, None] + 2) & (Z > zt(x)[:, None, None] - 6) & (np.where(Y > cy, Y - cy < np.minimum(hw_m, capw), cy - Y < np.minimum(hw_l, capw))) & ((x > lx[0] - 2) & (x < np.minimum(lx[-1], xtoe)))[:, None, None]
    d = (ndimage.distance_transform_edt(~inside) - ndimage.distance_transform_edt(inside)) * res
    d = ndimage.gaussian_filter(d, 2.2 / res)
    shell = np.abs(d - off - thick / 2) - thick / 2
    bite = (zt(x) - 1.2)[:, None, None]
    collar = (z0 + np.interp(x, [0, 18, 45, 80, 98, 106], [64, 60, 50, 44, 50, 999]))[:, None, None]   # LAB-03: throat closed from 106 mm, a knit sock under the laces
    shell = np.maximum(shell, bite - Z)                                          # stop at the bite line
    shell = np.maximum(shell, np.where(X < 130, Z - collar, -9))                 # foot opening
    # overlays as volumes on the knit's outer face, so their edges are smooth and their bases seat on the bite line
    EY = [(108.9, 94.2), (121.2, 99.0), (132.4, 96.6), (144.8, 92.0), (157.2, 86.6), (169.3, 81.2), (181.2, 76.3)]
    cfun = lambda xx: np.interp(xx, lx, lc)
    HUBS = [(92.0, 0), (146.0, 1)]                    # two anchor hubs on the bite line; eyelets 0-3 fan to the first, 4-6 to the second
    def strap_d(xx, yy, zz):                     # signed distance (mm, side elevation) to two converging fans of cables
        dm = np.full(np.shape(xx), 99.0)
        for k, (ex, ez) in enumerate(EY):
            hx = HUBS[0][0] if k < 4 else HUBS[1][0]; hz = zt(hx) + 1.5
            dx, dz = hx - ex, hz - ez; L2 = dx * dx + dz * dz
            t_ = np.clip(((xx - ex) * dx + (zz - ez) * dz) / L2, 0, 1)
            dm = np.minimum(dm, np.hypot(xx - (ex + t_ * dx), zz - (ez + t_ * dz)) - (1.9 - 0.8 * t_))
        for hx, _ in HUBS:                       # hub pad, seated over the bite line
            hz = zt(hx) + 1.0
            dm = np.minimum(dm, np.hypot((xx - hx) / 1.5, zz - hz) * 1.2 - 5.5)
        return np.maximum(dm, 14 - np.abs(yy - cfun(xx)))
    def heel_d(xx, yy, zz):
        return np.maximum(zz - (zt(xx) + 34 - 0.42 * np.clip(xx - 9, 0, 80)), xx - 72)
    def toe_d(xx, yy, zz):
        return np.maximum(zz - (zt(xx) + 8 + 0.55 * np.clip(xx - 215, 0, 60)), 205 - xx)
    EYX = np.array([e[0] for e in EY]); EYM = np.array([17.3, 16.9, 16.5, 15.4, 13.9, 11.5, 9.9]); EYL = np.array([13.6, 13.1, 13.1, 13.5, 13.6, 13.3, 12.4])
    def eyestay_d(xx, yy, zz):                     # eyestays: a TPU-backed strip each side of the throat that carries the eyelets
        cen = (np.interp(xx, EYX, EYM) - np.interp(xx, EYX, EYL)) / 2; half = (np.interp(xx, EYX, EYM) + np.interp(xx, EYX, EYL)) / 2
        r = np.abs(np.abs(yy - cen) - half) - 5.2 * np.clip((xx - 98) / 8, 0, 1) * np.clip((196 - xx) / 8, 0, 1)
        return np.maximum(np.maximum(r, 99 - xx), xx - 192)
    v, f, nrm, _ = measure.marching_cubes(shell, 0.0, spacing=(res, res, res))
    v += np.array([x[0], y[0], z[0]])
    m = trimesh.Trimesh(v, f, process=True); trimesh.smoothing.filter_taubin(m, iterations=8)
    V = m.vertices.copy(); N = m.vertex_normals.copy()
    zt_v = zt(V[:, 0]); top_v = np.interp(V[:, 0], lx, lz + lh) + off
    s_ = np.clip((V[:, 2] - zt_v) / np.maximum(1, top_v - zt_v), 0, 1)
    flow = 9 * np.sin(V[:, 0] / 40 + s_ * 2.0)
    p1 = 0.36 * (V[:, 0] + 0.9 * (V[:, 2] - zt_v)) + flow; p2 = 0.36 * (V[:, 0] - 0.9 * (V[:, 2] - zt_v)) - flow
    zone = np.clip(1.25 - s_ * 1.3, 0, 1) * np.clip(1.15 - (V[:, 0] - lx[0]) / 230, .25, 1)
    ov = np.minimum(np.minimum(np.minimum(strap_d(V[:, 0], V[:, 1], V[:, 2]), heel_d(V[:, 0], V[:, 1], V[:, 2])), toe_d(V[:, 0], V[:, 1], V[:, 2])), eyestay_d(V[:, 0], V[:, 1], V[:, 2]))
    calm = np.clip(ov / 2.0, 0, 1)                # knit goes flat under an overlay so the TPU sits flush
    disp = rib * zone * calm * (np.abs(np.sin(p1)) * np.abs(np.sin(p2))) ** 0.7 * (V[:, 2] > zt_v + 0.5)
    m.vertices = V + N * disp[:, None]
    m.export(os.path.join(out, 'upper.ply'))
    np.savez_compressed(os.path.join(out, 'upper_zones.npz'), V=V.astype(np.float32), F=m.faces.astype(np.int32), zone=zone.astype(np.float32), calm=calm.astype(np.float32),
                        disp=disp.astype(np.float32), s=s_.astype(np.float32), strap=strap_d(V[:, 0], V[:, 1], V[:, 2]).astype(np.float32),
                        heel=heel_d(V[:, 0], V[:, 1], V[:, 2]).astype(np.float32), toe=toe_d(V[:, 0], V[:, 1], V[:, 2]).astype(np.float32),
                        EY=np.array(EY), HUBS=np.array([[h, zt(h) + 1.0] for h, _ in HUBS]))
    lay0 = off + thick - 0.6
    for name, fn_, t_o in (('heelclip', heel_d, 2.2), ('toecap', toe_d, 1.8), ('cage', strap_d, 1.9), ('eyestay', eyestay_d, 1.6)):
        lay = np.abs(d - lay0 - t_o / 2) - t_o / 2
        fld = np.maximum(np.maximum(lay, fn_(X, Y, Z)), bite - Z)
        fld = np.maximum(fld, np.where(X < 130, Z - collar, -9))
        fld = ndimage.gaussian_filter(fld, .45)
        vv, ff, _, _ = measure.marching_cubes(fld, 0.0, spacing=(res, res, res)); vv += np.array([x[0], y[0], z[0]])
        om = trimesh.Trimesh(vv, ff, process=True)
        parts_ = [c_ for c_ in om.split(only_watertight=False) if len(c_.faces) > 400]
        om = trimesh.util.concatenate(parts_); trimesh.smoothing.filter_taubin(om, iterations=6)
        om.export(os.path.join(out, name + '.ply')); print(name, len(om.faces), len(parts_), 'parts')
    # collar roll: along the opening edge, sampled from the outer surface
    pts = []
    xsx = np.linspace(x[0] + 6, 104, 70)
    for side in (1, -1):                      # medial throat -> around the heel -> lateral throat: an open binding, not a ring
        seq = xsx[::-1] if side > 0 else xsx
        for xv in seq:
            i = int((xv - x[0]) / res); zc_ = collar[i, 0, 0]; k = int((zc_ - z[0]) / res)
            if k >= len(z): continue
            col = d[i, :, k]; cyv = c[i]
            js = np.where(col < off + thick)[0]
            if not len(js): continue
            yv = y[js.max()] if side > 0 else y[js.min()]
            pts.append([xv, yv, zc_])
    P = np.array(pts)
    for _ in range(5): P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4      # smooth, ends stay put
    json.dump(P.round(2).tolist(), open(os.path.join(out, 'collar.json'), 'w'))
    print('upper sdf', len(m.faces), 'faces')


def build_specimen(kind, out, res=0.35, R=30.0, prm=None):
    """a lattice 'specimen' sphere (presentation piece): the same field as the midsole, uniform load"""
    a = np.arange(-R - 4, R + 4, res); X3, Y3, Z3 = np.meshgrid(a, a, a, indexing='ij')
    P3 = np.full(X3.shape, .55)
    lat = lattice_field(kind, P3, X3, Y3, Z3, prm)
    sph = np.sqrt(X3 ** 2 + Y3 ** 2 + Z3 ** 2) - R
    sol = np.maximum(lat, sph)
    v, f, _, _ = measure.marching_cubes(ndimage.gaussian_filter(sol, .7), 0.0, spacing=(res, res, res)); v -= R + 4
    m = trimesh.Trimesh(v, f, process=True); m = max(m.split(only_watertight=False), key=lambda c: len(c.faces))
    trimesh.smoothing.filter_taubin(m, iterations=5); m.export(os.path.join(out, f'spec_{kind}.ply')); print('spec', kind, len(m.faces))


def field_png(out, res=1.0):
    """pressure and density maps as arrays for diagrams"""
    x, y, _ = grid(res); d2, X, Y = plan_sdf(x, y, res); P = pressure(X, Y)
    np.savez_compressed(os.path.join(out, 'field.npz'), x=x, y=y, P=P, inside=(d2 < 0))


if __name__ == '__main__':
    out = sys.argv[1]; what = sys.argv[2] if len(sys.argv) > 2 else 'all'
    res = float(sys.argv[3]) if len(sys.argv) > 3 else 0.8
    over = json.loads(sys.argv[4]) if len(sys.argv) > 4 else {}
    os.makedirs(out, exist_ok=True)
    D = {'gyroid': dict(cell=15.0, tmin=.32, tmax=.85, gamma=1.0), 'voronoi': dict(n=5200, dmin=.3, tmin=1.0, tmax=2.2, gamma=1.0, seed=7),
         'hex': dict(cell=7.5, tmin=.7, tmax=1.8, gamma=1.0), 'bcc': dict(cell=11.0, tmin=.8, tmax=1.7, node=1.6, gamma=1.0)}
    for k in (['gyroid', 'voronoi', 'bcc'] if what == 'all' else [what]):
        if k in D: build_midsole(k, res, {**D[k], **over}, out)
    if what == 'hp02': build_hp02(res, {**D['gyroid'], **over}, out)
    if what == 'hp03': build_hp03(res, {**D['gyroid'], **{k: v for k, v in over.items() if k in ('cell', 'tmin', 'tmax', 'gamma')}}, out, **{k: v for k, v in over.items() if k not in ('cell', 'tmin', 'tmax', 'gamma')})
    if what in ('upper', 'all'): build_upper_sdf(out)
    if what == 'upper_loft': build_upper(out)
    if what in ('field', 'all'): field_png(out)
    if what == 'specimens':
        build_specimen('gyroid', out, prm=dict(cell=13.0, tmin=.5, tmax=.5, gamma=1))
        build_specimen('bcc', out, prm=dict(cell=12.0, tmin=1.0, tmax=1.0, node=2.0, gamma=1))
        import numpy as _np
        build_specimen('voronoi', out, prm=dict(n=1400, dmin=1.0, tmin=1.3, tmax=1.3, gamma=1, seed=3, box=[(-36, 36)] * 3))
