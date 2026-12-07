"""TALUS knit map: the last-built upper flattened from its top centre line (lateral wing down, medial wing up),
coloured by engineered rib depth, with the overlays, eyelets and cable hubs drawn on the flat. Also writes the upper
with rib-depth vertex colours for a 3D analysis render.
usage: python3 tools/talus_knitmap.py <lab_dir> <out_dir>   (needs upper_zones.npz from talus_lab.py upper)
"""
import sys, os
import numpy as np, trimesh
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import talus_lab as T

LAB, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
Z = np.load(os.path.join(LAB, 'upper_zones.npz'))
V, F = Z['V'].astype(float), Z['F']
L = T.G['last']; lx, lc, lz, lh = (np.array(L[k]) for k in ('x', 'c', 'zb', 'h'))
m = trimesh.Trimesh(V, F, process=False); N = m.vertex_normals
c = np.interp(V[:, 0], lx, lc); zc = np.interp(V[:, 0], lx, lz + lh * .45)
dy, dz = V[:, 1] - c, V[:, 2] - zc
outer = (N[:, 1] * dy + N[:, 2] * dz) > 0
rib = Z['zone'] * Z['calm']                       # engineered rib depth, 0..1 (x 1.3 mm)
ov = np.minimum(np.minimum(Z['strap'], Z['heel']), Z['toe'])

# flatten: per 1 mm slice, the section as a polar curve r(theta) about (c, zc); arc length from the top centre line
th = np.arctan2(dy, dz)                           # 0 at the top, + medial, - lateral, +-pi at the bite
r = np.hypot(dy, dz)
s = np.full(len(V), np.nan)
xb = np.round(V[:, 0]).astype(int)
TB = np.linspace(-np.pi, np.pi, 241)
for xv in np.unique(xb):
    k = np.where((xb == xv) & outer)[0]
    if len(k) < 30: continue
    idx = np.clip(np.digitize(th[k], TB) - 1, 0, len(TB) - 2)
    rb = np.array([np.median(r[k][idx == i]) if np.any(idx == i) else np.nan for i in range(len(TB) - 1)])
    tc = (TB[:-1] + TB[1:]) / 2; ok = ~np.isnan(rb)
    if ok.sum() < 8: continue
    rb = np.interp(tc, tc[ok], rb[ok])
    rb = np.convolve(np.r_[rb[:2], rb, rb[-2:]], np.ones(5) / 5, 'valid')
    ds = np.hypot(rb, np.gradient(rb, tc)) * (tc[1] - tc[0])
    cum = np.cumsum(ds); cum -= np.interp(0, tc, cum)
    s[k] = np.interp(th[k], tc, cum)
ok = outer & ~np.isnan(s)
X, S = V[ok, 0], s[ok]

BG, INK, HOT = '#F4F4F2', '#111214', '#FF5A1F'
if os.environ.get('DARK'): BG, INK = '#0B0B0C', '#F2EEE6'
MUT = '#8A867E' if os.environ.get('DARK') else '#555'
PT = '#0B0B0C' if os.environ.get('DARK') else 'white'
OVC = '#F2EEE6' if os.environ.get('DARK') else '#1B1C1F'
plt.rcParams['font.family'] = 'DejaVu Sans Mono'
fig, ax = plt.subplots(figsize=(16, 9.2), dpi=150); fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
cm = matplotlib.colormaps['turbo']
from scipy.interpolate import griddata
from scipy.spatial import cKDTree
gx, gs = np.meshgrid(np.arange(X.min(), X.max(), .6), np.arange(S.min(), S.max(), .6))
sub = np.random.default_rng(1).choice(len(X), min(len(X), 60000), replace=False)
R = griddata((X[sub], S[sub]), rib[ok][sub], (gx, gs), method='linear')
O = griddata((X[sub], S[sub]), (ov[ok][sub] < 0).astype(float), (gx, gs), method='linear')
dd, _ = cKDTree(np.c_[X[sub], S[sub]]).query(np.c_[gx.ravel(), gs.ravel()]); far = dd.reshape(gx.shape) > 2.2
img = cm(.06 + .88 * np.nan_to_num(R)); img[O > .5] = matplotlib.colors.to_rgba(OVC); img[np.isnan(R) | far] = (0, 0, 0, 0)
ax.imshow(img, origin='lower', extent=[gx.min(), gx.max(), gs.min(), gs.max()], interpolation='bilinear', zorder=1)
Rm = np.where(far | (O > .5), np.nan, R)
ax.contour(gx, gs, Rm, levels=[.2, .4, .6, .8], colors=[INK], linewidths=.45, alpha=.55, zorder=2)
# boundary: bite line and collar, from the extreme s per x
xs = np.arange(int(X.min()) + 9, int(X.max()))
lo = np.array([np.nanmin(np.where(np.abs(X - v) < .8, S, np.nan)) if np.any(np.abs(X - v) < .8) else np.nan for v in xs])
hi = np.array([np.nanmax(np.where(np.abs(X - v) < .8, S, np.nan)) if np.any(np.abs(X - v) < .8) else np.nan for v in xs])
ax.plot(xs, lo, color=INK, lw=1.2); ax.plot(xs, hi, color=INK, lw=1.2)
ax.axhline(0, color=INK, lw=.6, ls=(0, (6, 4)))
ax.text(xs[-1] + 4, 0, 'TOP CENTRE', fontsize=8, va='center', color=INK)
ax.text(xs[0], np.nanmax(hi) + 8, 'MEDIAL WING', fontsize=9, color=MUT); ax.text(xs[0], np.nanmin(lo) - 12, 'LATERAL WING', fontsize=9, color=MUT)
# eyelets and hubs on the flat: nearest outer vertex in 3D, both sides
P = V[ok]; side_ok = np.sign(dy[ok])
def flat_xz(px, pz, side):
    k = np.where(side_ok == side)[0]; i = k[np.argmin((P[k, 0] - px) ** 2 + (P[k, 2] - pz) ** 2)]; return X[i], S[i]
for side in (1, -1):
    for ex, ez in Z['EY']:
        fx, fs = flat_xz(ex, ez, side)
        ax.scatter([fx], [fs], s=34, facecolor=PT, edgecolor=INK, lw=1, zorder=5)
    for hx, hz in Z['HUBS']:
        fx, fs = flat_xz(hx, hz + 1.5, side)
        ax.scatter([fx], [fs], s=70, marker='s', facecolor=HOT, edgecolor=INK, lw=1, zorder=5)
ax.set_aspect('equal'); ax.axis('off')
ax.text(xs[0], np.nanmax(hi) + 26, 'KNIT MAP · UPPER FLATTENED FROM THE TOP CENTRE LINE · MM', fontsize=11, color=INK)
ax.text(xs[0], np.nanmin(lo) - 30, 'COLOUR: ENGINEERED RIB DEPTH 0 → 1.3 MM (BLUE → RED) · BLACK: TPU OVERLAY, KNIT FLAT BENEATH · ○ EYELET · ■ CABLE HUB', fontsize=8.5, color=MUT)
ax.text(xs[0] - 8, 0, 'HEEL', fontsize=9, color=MUT, ha='right', va='center'); ax.text(xs[-1] + 4, np.nanmin(lo) * .5, 'TOE', fontsize=9, color=MUT)
fig.savefig(os.path.join(OUT, 'knit_map.png'), facecolor=BG, bbox_inches='tight', pad_inches=.2); plt.close(fig)

# 3D: upper with rib-depth colours (overlay zones dark), for the analysis render
cols = cm(.06 + .88 * rib); cols[ov < 0] = matplotlib.colors.to_rgba(OVC)
d = Z['disp'][:, None] * m.vertex_normals
mm = trimesh.Trimesh(V + d, F, vertex_colors=(cols * 255).astype(np.uint8), process=False)
mm.export(os.path.join(OUT, 'upper_ribmap.ply'))
print('flat', ok.sum(), 'pts; s range', round(float(np.nanmin(S)), 1), round(float(np.nanmax(S)), 1))
