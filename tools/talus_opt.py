"""TALUS Lab · evolutionary lattice optimisation (Galapagos-style genetic algorithm, run in Python).
Genome (gyroid sheet): cell size, wall at zero load, wall at peak load, grading exponent.
For every plan column of the midsole: relative density rho from the actual lattice field, effective modulus
E = C * Es * rho^n (Gibson-Ashby scaling, sheet TPMS n ~ 2), and the deflection under that column's share of
peak stance load (2.5 x body weight, 60 kg runner, distributed by the stride-pressure map).
Fitness = mass + penalties for columns outside the comfort band (strain 10-16 %) and for walls thinner than
0.9 mm (not printable). A screening model to rank designs, not FEA.
usage: python3 tools/talus_opt.py <out_dir> [gens] [pop] [seed]
"""
import sys, os, json, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import talus_lab as T

OUT = sys.argv[1]; GENS = int(sys.argv[2]) if len(sys.argv) > 2 else 32; POP = int(sys.argv[3]) if len(sys.argv) > 3 else 28
rng = np.random.default_rng(int(sys.argv[4]) if len(sys.argv) > 4 else 11)
os.makedirs(OUT, exist_ok=True)
RES = 2.0
sdf, (x, y, z), X, Y = T.midsole_sdf(RES)
inside = sdf < 0
P = T.pressure(X, Y)
X3 = np.broadcast_to(X[:, :, None], sdf.shape); Y3 = np.broadcast_to(Y[:, :, None], sdf.shape); Z3 = np.broadcast_to(z[None, None, :], sdf.shape)
P3 = np.broadcast_to(P[:, :, None], sdf.shape)
core = inside & (Z3 > T.zb(x)[:, None, None] + 2.8) & (Z3 < T.zt(x)[:, None, None] - 3.4)
col_cells = core.sum(2); mask2 = col_cells > 2
Es, C, n = 6.0, 0.9, 2.0                  # MPa (printed TPU elastomer ~70A), Gibson-Ashby constants for sheet TPMS
BW = 60 * 9.81; F = 2.5 * BW              # N, peak stance load
w_load = P * mask2; w_load = w_load / w_load.sum()
H = (T.zt(x) - T.zb(x) - 6.2)[:, None] * np.ones_like(P)   # lattice height per column (mm)
A = RES * RES                              # mm^2 per column
LO = np.array([7.0, .10, .30, .4]); HI = np.array([18.0, 1.0, 1.45, 3.0])


def evaluate(g):
    cell, t0, t1, gam = g
    t1 = max(t1, t0 + .02)
    k = 2 * np.pi / cell
    f = np.abs(np.sin(k * X3) * np.cos(k * Y3) + np.sin(k * Y3) * np.cos(k * Z3) + np.sin(k * Z3) * np.cos(k * X3))
    t = t0 + (t1 - t0) * P3 ** gam
    solid = (f < t) & core
    from scipy.ndimage import gaussian_filter
    num = gaussian_filter(solid.sum(2).astype(float), cell / 2.5 / RES); den = gaussian_filter(col_cells.astype(float), cell / 2.5 / RES)
    rho = np.where(mask2, num / np.maximum(den, 1e-6), 0)                       # density averaged over one cell
    E = C * Es * np.maximum(rho, 1e-3) ** n
    strain = (F * w_load / A) / E                               # sigma / E per column
    strain = np.where(mask2, strain, 0)
    wall_mm = t0 * cell / np.pi                                 # thinnest wall (zero-load zone), approx
    mass = float(solid.sum() * RES ** 3 / 1000 * 1.05)          # g, printed elastomer ~1.05 g/cc solid
    lo, hi = .10, .16
    bad = np.where(mask2, np.clip(lo - strain, 0, None) + np.clip(strain - hi, 0, None), 0)
    pen_strain = 60 * float((bad * mask2).sum() / mask2.sum()) + 30 * (1 - float((((strain >= lo) & (strain <= hi)) & mask2).sum() / mask2.sum()))
    pen_print = 200 * max(0, .9 - wall_mm)
    fit = mass + pen_strain * 10 + pen_print * 10
    inband = float(((strain >= lo) & (strain <= hi) & mask2).sum() / mask2.sum())
    return fit, dict(mass=round(mass, 1), inband=round(inband, 3), wall=round(wall_mm, 2), rho_mean=round(float(rho[mask2].mean()), 3)), rho, strain


pop = LO + (HI - LO) * rng.random((POP, 4))
hist = []; snaps = {}
for gen in range(GENS + 1):
    res = [evaluate(g) for g in pop]
    fits = np.array([r[0] for r in res]); order = np.argsort(fits)
    b = order[0]
    hist.append(dict(gen=gen, best=round(float(fits[b]), 2), mean=round(float(np.median(fits)), 2), genome=[round(float(v), 3) for v in pop[b]], **res[b][1],
                     pop=[[round(float(v), 3) for v in pop[i]] + [round(float(fits[i]), 1)] for i in order]))
    if gen in (0, 2, 5, 10, 18, GENS):
        snaps[gen] = dict(rho=res[b][2].astype(np.float32), strain=res[b][3].astype(np.float32))
    print(gen, hist[-1]['best'], res[b][1], [round(float(v), 2) for v in pop[b]])
    if gen == GENS: break
    elite = pop[order[:2]]
    kids = []
    while len(kids) < POP - 2:
        i, j = [min(rng.choice(POP, 3, replace=False), key=lambda q: fits[q]) for _ in range(2)]
        a = rng.random(4); c = a * pop[i] + (1 - a) * pop[j]                       # blend crossover
        c = c + rng.normal(0, .08, 4) * (HI - LO) * (rng.random(4) < .35)          # mutation
        kids.append(np.clip(c, LO, HI))
    pop = np.vstack([elite, kids])
best = hist[-1]
json.dump(dict(model='Gibson-Ashby screening, not FEA', load_N=F, band=[.10, .16], genes=['cell_mm', 't_zero_load', 't_peak_load', 'grading_exp'],
               lo=LO.tolist(), hi=HI.tolist(), history=hist), open(os.path.join(OUT, 'ga.json'), 'w'))
np.savez_compressed(os.path.join(OUT, 'ga_snaps.npz'), x=x, y=y, P=P, mask=mask2, **{f'rho{g}': s['rho'] for g, s in snaps.items()}, **{f'strain{g}': s['strain'] for g, s in snaps.items()})
print('BEST', best['genome'], best['mass'], best['inband'])
