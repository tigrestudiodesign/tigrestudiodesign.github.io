"""Export the TALUS analysis model for the live tech-pack sheets (talus/lab/field.json).
The browser re-runs the same screening model as tools/talus_opt.py: wall t = t0 + (t1-t0)*P^gamma, relative density
rho = f(t) * r (f = gyroid sheet volume fraction, r = per-column correction measured from the real lattice at the GA best),
E = 0.9 * Es * rho^2, strain = (F * w / A) / E.
usage: python3 tools/talus_webfield.py <lab_dir> <out.json>
"""
import sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import talus_lab as T

LAB, OUT = sys.argv[1], sys.argv[2]
S = np.load(os.path.join(LAB, 'opt', 'ga_snaps.npz')); GA = json.load(open(os.path.join(LAB, 'opt', 'ga.json')))
x, y, P, mask = S['x'], S['y'], S['P'], S['mask']
RES = float(x[1] - x[0])
# core lattice height per column, as in talus_opt.py
sdf, (x3, y3, z3), X, Y = T.midsole_sdf(RES)
inside = sdf < 0; Z3 = np.broadcast_to(z3[None, None, :], sdf.shape)
core = inside & (Z3 > T.zb(x3)[:, None, None] + 2.8) & (Z3 < T.zt(x3)[:, None, None] - 3.4)
hc = core.sum(2) * RES
assert hc.shape == P.shape
# gyroid sheet volume fraction f(t): fraction of a cell where |g| < t
k = 2 * np.pi; a = np.linspace(0, 1, 64, endpoint=False)
gx, gy, gz = np.meshgrid(a, a, a, indexing='ij')
g = np.abs(np.sin(k * gx) * np.cos(k * gy) + np.sin(k * gy) * np.cos(k * gz) + np.sin(k * gz) * np.cos(k * gx)).ravel()
tt = np.round(np.arange(0, 1.61, .01), 2); ft = np.array([(g < t).mean() for t in tt])
best = GA['history'][-1]['genome']; t0, t1, gam = best[1], max(best[2], best[1] + .02), best[3]
tb = t0 + (t1 - t0) * P ** gam
fb = np.interp(tb, tt, ft)
r = np.where(mask, S['rho60'] / np.maximum(fb, 1e-4), 0); r = np.clip(r, 0, 2.5)
# check: reproduce the GA's strain at the best genome
Es, C = 6.0, .9; F = 2.5 * 60 * 9.81; A = RES * RES
wl = P * mask; wl = wl / wl.sum()
rho = np.maximum(fb * r, 1e-3); strain = np.where(mask, (F * wl / A) / (C * Es * rho ** 2), 0)
inb = ((strain >= .10) & (strain <= .16) & mask).sum() / mask.sum()
mass = float((rho * hc * A * mask).sum() / 1000 * 1.05)
print('check inband', round(float(inb), 3), 'GA', GA['history'][-1]['inband'], 'mass est', round(mass, 1), 'GA', GA['history'][-1]['mass'])
o = T.OUT[::4]
J = dict(x0=float(x[0]), y0=float(y[0]), res=RES, nx=len(x), ny=len(y), Es=Es, C=C, band=[.10, .16], bw=60, mult=2.5,
         massk=round(GA['history'][-1]['mass'] / mass, 4),
         mask=''.join('1' if v else '0' for v in mask.ravel()),
         P=[int(round(v * 255)) for v in P.ravel()], hc=[int(round(v)) for v in hc.ravel()],
         r=[int(round(v * 100)) for v in r.ravel()], ft=[round(float(v), 4) for v in ft], tstep=.01,
         lugs=[[round(float(a), 1), round(float(b), 1), round(float(c), 3)] for a, b, c in T.LUGS],
         outline=[[round(float(a), 1), round(float(b), 1)] for a, b in o],
         gens=[[h['gen']] + h['genome'] + [h['mass'], h['inband']] for h in GA['history']])
json.dump(J, open(OUT, 'w'), separators=(',', ':'))
print('wrote', OUT, os.path.getsize(OUT) // 1024, 'KB')
