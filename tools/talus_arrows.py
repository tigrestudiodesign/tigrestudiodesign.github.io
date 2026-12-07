"""TALUS load-arrow plate (Cademy / Karamba style): the midsole as a wire box with control points, one arrow per column
pointing down with the peak-stance load, coloured by the column's strain at the GA best.
usage: python3 tools/talus_arrows.py <field.json> <out.png>
"""
import sys, os, json
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Line3DCollection
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import talus_lab as T

J = json.load(open(sys.argv[1])); OUT = sys.argv[2]
nx, ny, res, x0, y0 = J['nx'], J['ny'], J['res'], J['x0'], J['y0']
M = np.array([c == '1' for c in J['mask']]).reshape(nx, ny); P = np.array(J['P']).reshape(nx, ny) / 255; R = np.array(J['r']).reshape(nx, ny) / 100
FT = np.array(J['ft']); TT = np.arange(len(FT)) * J['tstep']
def strain(g):
    t0, t1, gam = g[2], max(g[3], g[2] + .02), g[4]
    rho = np.maximum(np.interp(t0 + (t1 - t0) * P ** gam, TT, FT) * R, 1e-3)
    wl = P * M; wl = wl / wl.sum(); F = 2.5 * 60 * 9.81; A = res * res
    return np.where(M, F * wl / A / (.9 * 6 * rho ** 2), 0)
BG, INK = '#F4F4F2', '#111214'
if os.environ.get('DARK'): BG, INK = '#0B0B0C', '#F2EEE6'
MUT = '#8A867E' if os.environ.get('DARK') else '#555'
PT = '#0B0B0C' if os.environ.get('DARK') else 'white'
fig = plt.figure(figsize=(16, 9), dpi=150); fig.patch.set_facecolor(BG)
O = np.vstack([T.OUT, T.OUT[:1]]); zb, zt = T.zb(O[:, 0]), T.zt(O[:, 0])
xa, xb, ya, yb, za, zc = O[:, 0].min() - 6, O[:, 0].max() + 6, O[:, 1].min() - 6, O[:, 1].max() + 6, zb.min() - 2, zt.max() + 30
cm = matplotlib.colormaps['turbo']; X = x0 + np.arange(nx) * res; Y = y0 + np.arange(ny) * res
for pi, (g, lab) in enumerate([(J['gens'][0], 'GEN 00 · 54 % IN BAND'), (J['gens'][-1], 'GEN 60 · 99 % IN BAND')]):
    st = strain(g)
    ax = fig.add_axes([pi * .5 + .0, .0, .5, .86], projection='3d'); ax.set_facecolor(BG); ax.set_axis_off()
    ax.plot(O[:, 0], O[:, 1], zb, color=INK, lw=1.2); ax.plot(O[:, 0], O[:, 1], zt, color=INK, lw=1.2)
    for k in range(0, len(O) - 1, 9): ax.plot([O[k, 0]] * 2, [O[k, 1]] * 2, [zb[k], zt[k]], color=INK, lw=.5, alpha=.5)
    C = O[::12]; ax.scatter(C[:, 0], C[:, 1], T.zt(C[:, 0]) + 1, s=26, facecolor=PT, edgecolor=INK, lw=1, depthshade=False)
    box = [((xa, ya, za), (xb, ya, za)), ((xb, ya, za), (xb, yb, za)), ((xb, yb, za), (xa, yb, za)), ((xa, yb, za), (xa, ya, za)),
           ((xa, ya, zc), (xb, ya, zc)), ((xb, ya, zc), (xb, yb, zc)), ((xb, yb, zc), (xa, yb, zc)), ((xa, yb, zc), (xa, ya, zc))] + [((x, y, za), (x, y, zc)) for x in (xa, xb) for y in (ya, yb)]
    ax.add_collection3d(Line3DCollection(box, colors=INK, linewidths=.6, linestyles=':'))
    cs = np.array([(x, y, z) for x in (xa, xb) for y in (ya, yb) for z in (za, zc)])
    ax.scatter(cs[:, 0], cs[:, 1], cs[:, 2], s=44, facecolor=PT, edgecolor=INK, lw=1.1, depthshade=False)
    for i in range(2, nx, 4):
        for j in range(2, ny, 4):
            if not M[i, j]: continue
            x, y = X[i], Y[j]; z = float(T.zt(np.array([x]))[0]); L = 5 + 24 * P[i, j]
            ax.quiver(x, y, z + L + 1, 0, 0, -L, color=cm(np.clip(st[i, j] / .3, 0, 1)), lw=2.2, arrow_length_ratio=.3)
    ax.view_init(elev=26, azim=-60); ax.set_box_aspect((np.ptp(O[:, 0]) + 12, np.ptp(O[:, 1]) + 12, (zc - za) * 1.1), zoom=.88)
    ax.set_xlim(xa, xb); ax.set_ylim(ya, yb); ax.set_zlim(za, zc)
    fig.text(.05 + pi * .5, .86, lab, fontsize=13, color='#FF5A1F' if pi else INK, family='DejaVu Sans Mono', weight='bold')
fig.text(.03, .94, 'TALUS · PEAK STANCE LOAD PER COLUMN · ARROW LENGTH = LOAD · COLOUR = STRAIN, BLUE 0 → RED 30 %', fontsize=11, color=INK, family='DejaVu Sans Mono')
fig.text(.97, .04, 'tigre / talus / load', fontsize=11, color=MUT, ha='right', family='DejaVu Sans Mono')
fig.savefig(OUT, facecolor=BG); print('ok')
