"""TALUS Lab diagrams in the Rhino/Grasshopper presentation style (light ground, control points, colour fields).
usage: python3 tools/talus_diagrams.py <lab_dir> <out_dir>"""
import sys, os, json
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import talus_lab as T
LAB, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
BG = '#F4F4F2'; INK = '#111214'
if os.environ.get('DARK'): BG, INK = '#0B0B0C', '#F2EEE6'
MUT = '#8A867E' if os.environ.get('DARK') else '#555'
PT = '#0B0B0C' if os.environ.get('DARK') else 'white'
plt.rcParams['font.family'] = 'DejaVu Sans Mono'


def outline(ax, step=12, pts=True):
    O = np.vstack([T.OUT, T.OUT[:1]])
    ax.plot(O[:, 0], O[:, 1], color=INK, lw=1.4, zorder=5)
    if pts:
        C = T.OUT[::step]
        ax.plot(np.r_[C[:, 0], C[0, 0]], np.r_[C[:, 1] * 1.08, C[0, 1] * 1.08], ':', color=INK, lw=.7, zorder=5)
        ax.scatter(C[:, 0], C[:, 1] * 1.08, s=26, facecolor=PT, edgecolor=INK, lw=.9, zorder=6)


# 1 · pressure field as a dot grid (oriented ellipses, size + colour by load)
fig, ax = plt.subplots(figsize=(16, 7), dpi=160); fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
from matplotlib.path import Path
inside = Path(T.OUT)
cm = plt.get_cmap('turbo')
for xv in np.arange(4, 272, 4.2):
    for yv in np.arange(-52, 50, 4.2):
        if not inside.contains_point((xv, yv)): continue
        p = float(T.pressure(np.array([xv]), np.array([yv]))[0])
        ang = 20 * np.sin(xv / 40) + 35 * (p - .5)
        e = Ellipse((xv, yv), 1.2 + 3.2 * p, .7 + 1.0 * p, angle=ang, facecolor=cm(.08 + .9 * p), edgecolor='none', alpha=.95)
        ax.add_patch(e)
outline(ax)
ax.scatter(T.LUGS[:, 0], T.LUGS[:, 1], s=8, c=INK, marker='+', lw=.6, zorder=7)
ax.set_aspect('equal'); ax.axis('off'); ax.set_xlim(-12, 282); ax.set_ylim(-62, 60)
ax.text(-10, 56, 'STRIDE PRESSURE FIELD · 69 SAMPLES → GAUSSIAN FIELD · PLAN, MM', fontsize=10, color=INK)
ax.text(-10, -60, 'HEEL', fontsize=9, color=MUT); ax.text(262, -60, 'TOE', fontsize=9, color=MUT)
fig.savefig(os.path.join(OUT, 'pressure_dots.png'), facecolor=BG, bbox_inches='tight', pad_inches=.15); plt.close(fig)

# 2 · GA generations: strain per column vs the comfort band
S = np.load(os.path.join(LAB, 'opt', 'ga_snaps.npz')); GA = json.load(open(os.path.join(LAB, 'opt', 'ga.json')))
gens = sorted(int(k[3:]) for k in S.files if k.startswith('rho'))
lo, hi = GA['band']
fig, axs = plt.subplots(2, 3, figsize=(16, 7.2), dpi=150); fig.patch.set_facecolor(BG)
for ax, g in zip(axs.ravel(), gens):
    st = S[f'strain{g}']; m = S['mask']
    sm = np.ma.masked_where(~m, st)
    im = ax.imshow(sm.T, origin='lower', extent=[S['x'][0], S['x'][-1], S['y'][0], S['y'][-1]], cmap='turbo', vmin=0, vmax=.30, interpolation='bilinear')
    ax.contour(S['x'], S['y'], np.where(m, st, np.nan).T, levels=[lo, hi], colors=[INK], linewidths=.7, linestyles=['--', '-'])
    O = np.vstack([T.OUT, T.OUT[:1]]); ax.plot(O[:, 0], O[:, 1], color=INK, lw=1)
    h = GA['history'][g]
    ax.set_title(f'GEN {g:02d} · {h["mass"]:.0f} g · {h["inband"]*100:.0f}% IN BAND', fontsize=10, color=INK, loc='left')
    ax.axis('off'); ax.set_facecolor(BG); ax.set_aspect('equal')
fig.text(.01, .01, f'STRAIN PER COLUMN UNDER PEAK STANCE (2.5 × BW) · 0 % BLUE → 30 % RED · LINES: TARGET BAND {lo*100:.0f}-{hi*100:.0f} %', fontsize=9, color=MUT)
fig.tight_layout(rect=(0, .03, 1, 1)); fig.savefig(os.path.join(OUT, 'ga_gens.png'), facecolor=BG); plt.close(fig)
print('ok')
