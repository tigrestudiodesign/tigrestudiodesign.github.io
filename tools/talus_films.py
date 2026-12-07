"""TALUS films from the analysis model (no renders, no generated imagery): two short loops in the Cademy-style
presentation look (light ground, control points, turbo fields).
  stride.mp4  : the pressure field rolling heel to toe with the ground-force curve
  evolve.mp4  : strain per column evening out over 60 GA generations
usage: python3 tools/talus_films.py <field.json> <out_dir>
"""
import sys, os, json, subprocess, shutil
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse
from matplotlib.path import Path

J = json.load(open(sys.argv[1])); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
BG, INK, HOT = '#F4F4F2', '#111214', '#FF5A1F'
if os.environ.get('DARK'): BG, INK = '#0B0B0C', '#F2EEE6'
MUT = '#8A867E' if os.environ.get('DARK') else '#555'
PT = '#0B0B0C' if os.environ.get('DARK') else 'white'
OVC = '#F2EEE6' if os.environ.get('DARK') else '#1B1C1F'
plt.rcParams['font.family'] = 'DejaVu Sans Mono'
cm = matplotlib.colormaps['turbo']
nx, ny, res, x0, y0 = J['nx'], J['ny'], J['res'], J['x0'], J['y0']
M = np.array([c == '1' for c in J['mask']]).reshape(nx, ny)
P = np.array(J['P']).reshape(nx, ny) / 255; R = np.array(J['r']).reshape(nx, ny) / 100; HC = np.array(J['hc']).reshape(nx, ny)
L = np.array(J['lugs']); O = np.array(J['outline']); vmin, vmax = L[:, 2].min(), L[:, 2].max()
FT = np.array(J['ft']); TT = np.arange(len(FT)) * J['tstep']
W, H, DPI = 1600, 900, 100


def frame_dir(name):
    d = os.path.join(OUT, '_' + name); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); return d


def encode(d, name, fps=30):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', os.path.join(d, 'f%04d.png'), '-c:v', 'libx264', '-preset', 'veryfast',
                    '-crf', '24', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', os.path.join(OUT, name + '.mp4')], check=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(d, 'f0000.png'), '-q:v', '4', os.path.join(OUT, name + '.jpg')], check=True)
    shutil.rmtree(d)


def outline(ax, pts=True):
    Oc = np.vstack([O, O[:1]]); ax.plot(Oc[:, 0], Oc[:, 1], color=INK, lw=1.6, zorder=5)
    if pts:
        C = O[::3]; ax.plot(np.r_[C[:, 0], C[0, 0]], np.r_[C[:, 1] * 1.08, C[0, 1] * 1.08], ':', color=INK, lw=.7, zorder=5)
        ax.scatter(C[:, 0], C[:, 1] * 1.08, s=30, facecolor=PT, edgecolor=INK, lw=1, zorder=6)


def base(ax):
    ax.set_facecolor(BG); ax.set_aspect('equal'); ax.axis('off'); ax.set_xlim(-16, 286); ax.set_ylim(-78, 72)


# ---------- stride ----------
inside = Path(O)
G = np.array([(x, y) for x in np.arange(4, 272, 4.2) for y in np.arange(-52, 50, 4.2) if inside.contains_point((x, y))])
grf = lambda f: .25 + 2.25 * np.exp(-((f - .24) / .13) ** 2) + 2.35 * np.exp(-((f - .72) / .15) ** 2) - .35 * np.exp(-((f - .48) / .1) ** 2)
d = frame_dir('stride'); N = 150
for k in range(N):
    ph = (k / (N - 1)) * 1.0; xc = 24 + 214 * ph
    d2 = (G[:, None, 0] - L[None, :, 0]) ** 2 + (G[:, None, 1] - L[None, :, 1]) ** 2; w = np.exp(-d2 / (2 * 16 ** 2))
    v = L[None, :, 2] * np.exp(-((L[None, :, 0] - xc) / 46) ** 2)
    p = (w * v).sum(1) / (w.sum(1) + 1e-6); p = p / max(p.max(), 1e-6); p = np.clip(p ** 1.4 * (.3 + .7 * grf(ph) / 2.6), 0, 1)
    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI); fig.patch.set_facecolor(BG)
    ax = fig.add_axes([.03, .2, .94, .72]); base(ax)
    for (x, y), q in zip(G, p):
        ang = 20 * np.sin(x / 40) + 35 * (q - .5)
        ax.add_patch(Ellipse((x, y), 1.2 + 3.2 * q, .7 + 1.0 * q, angle=ang, facecolor=cm(.08 + .9 * q), edgecolor='none'))
    outline(ax)
    lc = (G[:, 0] * p).sum() / max(p.sum(), 1e-6); ax.plot([lc, lc], [-60, 60], color=HOT, lw=1.6, ls=(0, (6, 4)), zorder=7)
    ax.text(lc + 3, 58, 'LOAD CENTRE', color='#C2410C', fontsize=10)
    a2 = fig.add_axes([.06, .05, .88, .14]); a2.set_facecolor(BG); f = np.linspace(0, 1, 200)
    a2.plot(f, grf(f), color=HOT, lw=2.2); a2.axvline(ph, color=INK, lw=1); a2.scatter([ph], [grf(ph)], s=50, color=HOT, edgecolor=INK, zorder=5)
    a2.set_xlim(0, 1); a2.set_ylim(0, 2.8); a2.set_yticks([]); a2.set_xticks([])
    for s_ in a2.spines.values(): s_.set_color(MUT)
    a2.text(0, 2.95, 'GROUND FORCE · × BODY WEIGHT', fontsize=9, color=MUT); a2.text(1, 2.95, f'{grf(ph):.2f} ×', fontsize=11, color=INK, ha='right')
    fig.text(.03, .95, f'TALUS · STRIDE PRESSURE · {int(ph * 100):3d} % OF STANCE', fontsize=14, color=INK, weight='bold')
    fig.text(.97, .95, 'HEEL STRIKE → TOE-OFF · 69 LUG SAMPLES', fontsize=10, color=MUT, ha='right')
    fig.savefig(os.path.join(d, f'f{k:04d}.png'), facecolor=BG); plt.close(fig)
encode(d, 'stride')

# ---------- evolve ----------
wl = P * M; wl = wl / wl.sum(); F = 2.5 * 60 * 9.81; A = res * res
X = x0 + np.arange(nx) * res; Y = y0 + np.arange(ny) * res
d = frame_dir('evolve'); gens = J['gens']; frames = []
for g in gens: frames += [g] * (3 if g[0] < 12 else 1)
frames += [gens[-1]] * 30
hist_best = []
for k, g in enumerate(frames):
    _, cell, t0, t1, gam, mass, inb = g; t1 = max(t1, t0 + .02)
    t = t0 + (t1 - t0) * P ** gam; rho = np.maximum(np.interp(t, TT, FT) * R, 1e-3)
    st = np.where(M, F * wl / A / (.9 * 6 * rho ** 2), np.nan)
    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI); fig.patch.set_facecolor(BG)
    ax = fig.add_axes([.02, .08, .64, .8]); base(ax)
    ax.imshow(np.ma.masked_invalid(st).T, origin='lower', extent=[X[0] - res / 2, X[-1] + res / 2, Y[0] - res / 2, Y[-1] + res / 2], cmap=cm, vmin=0, vmax=.30, interpolation='nearest')
    ax.contour(X, Y, np.where(M, st, np.nan).T, levels=[.10, .16], colors=[INK], linewidths=.8, linestyles=['--', '-'])
    outline(ax, pts=True)
    fig.text(.03, .93, f'TALUS · GYROID LATTICE · GEN {g[0]:02d} / 60', fontsize=14, color=INK, weight='bold')
    fig.text(.03, .05, 'STRAIN PER COLUMN UNDER PEAK STANCE · BLUE 0 % → RED 30 % · LINES: COMFORT BAND 10–16 %', fontsize=9, color=MUT)
    ib = float(np.nanmean(np.where(M, (st >= .1) & (st <= .16), np.nan)))
    rows = [('IN BAND', f'{ib * 100:.0f} %'), ('MASS', f'{mass:.0f} g'), ('CELL', f'{cell:.2f} mm'), ('WALL t0 · t1', f'{t0:.3f} · {t1:.3f}'), ('GRADING γ', f'{gam:.2f}')]
    for i, (a, b) in enumerate(rows):
        yy = .82 - i * .12
        fig.text(.70, yy, a, fontsize=9, color=MUT); fig.text(.70, yy - .055, b, fontsize=24, color=INK, weight='bold')
        fig.add_artist(plt.Line2D([.70, .96], [yy + .03, yy + .03], color=HOT, lw=2))
    a3 = fig.add_axes([.70, .07, .26, .12]); a3.set_facecolor(BG); hv = [h[6] for h in gens[:g[0] + 1]]
    a3.plot(range(len(hv)), hv, color=HOT, lw=2); a3.set_xlim(0, 60); a3.set_ylim(.4, 1.02); a3.set_xticks([]); a3.set_yticks([])
    for s_ in a3.spines.values(): s_.set_color(MUT)
    a3.text(0, 1.06, 'GA RECORD · % IN BAND', fontsize=8, color=MUT, transform=a3.get_yaxis_transform())
    fig.savefig(os.path.join(d, f'f{k:04d}.png'), facecolor=BG); plt.close(fig)
encode(d, 'evolve', fps=24)
print('films done', os.listdir(OUT))
