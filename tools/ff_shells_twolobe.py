"""FOUND FORMS · THREE SHELLS, two-lobed net (b267, Jan 1 2027).
The page's shell rule (found-forms/live.js: net() + relax(), a ring-and-spoke cable net pushed up by a load on every free
node, springs that only pull) re-run with the set-up of the Rhino viewport capture in the same column: a peanut footprint
with a waist (the smooth union of two ellipses), the opening in the smaller lobe, and the opening's ring held at a fixed
height (HOLE_Z) instead of left free. With the ring held, the load domes the bigger lobe highest and the opening sits on top
of the small lobe, as in the capture. Writes {"shellNet":{V,F,RI,SP},"rise":...} for tools/ff_shells_render.py.
usage: python3 tools/ff_shells_twolobe.py OUT.json   env RI SP LOAD STEPS HOLE_Z TILT WAIST HR BIGX BIGA BIGB
"""
import sys, os, json, math, numpy as np
E = lambda k, d: float(os.environ.get(k, d))
RI, SP = int(E('RI', 12)), int(E('SP', 48))
HC = np.array([-.62, 0.])                         # opening centre, in the small lobe
HR = E('HR', .21)                                  # opening radius (units; 2.48 units ~ 185 mm)
def sdf(p):
    """smooth union of the small lobe (ellipse at -.62) and the big lobe (ellipse at +.46); WAIST = blend radius"""
    def ell(p, c, a, b): q = (p-c)/np.array([a, b]); return (np.linalg.norm(q, axis=-1)-1)*min(a, b)
    d1 = ell(p, np.array([-.62, 0.]), .56, .50); d2 = ell(p, np.array([E("BIGX", .46), .02]), E("BIGA", .78), E("BIGB", .62)); k = E('WAIST', .28)
    h = np.clip(.5+.5*(d2-d1)/k, 0, 1); return d2*(1-h)+d1*h-k*h*(1-h)
def outline():
    """outer ring: march each spoke direction out from the opening centre to the zero of the footprint's distance field"""
    a = np.arange(SP)/SP*2*np.pi; d = np.c_[np.cos(a), np.sin(a)]; P = []
    for u in d:
        t = np.linspace(0, 2.2, 4401); q = HC+t[:, None]*u; s = sdf(q); i = np.where((s[:-1] < 0) & (s[1:] >= 0))[0]
        assert len(i) == 1, 'footprint is not star-shaped from the opening centre'
        i = i[0]; t0 = t[i]+(t[i+1]-t[i])*(-s[i])/(s[i+1]-s[i]); P.append(HC+t0*u)
    return np.array(P), d
O, D = outline(); I = HC+HR*D*np.array([1, .9])
V = np.zeros(((RI+1)*SP, 3))
for i in range(RI+1):
    t = i/RI; t = t**1.15                           # rings a little closer near the opening
    V[i*SP:(i+1)*SP, :2] = I+(O-I)*t
idx = lambda i, j: i*SP+(j % SP)
F, Ed = [], []
for i in range(RI+1):
    for j in range(SP):
        if i < RI: Ed.append((idx(i, j), idx(i+1, j))); F.append((idx(i, j), idx(i+1, j), idx(i+1, j+1), idx(i, j+1)))
        Ed.append((idx(i, j), idx(i, j+1)))
Ed = np.array(Ed); L0 = np.linalg.norm(V[Ed[:, 0], :2]-V[Ed[:, 1], :2], axis=1)
A = np.zeros(len(V))                               # tributary area per node, normalised like live.js
for f in F:
    a, b, c, d = (V[k] for k in f); s = abs((c[0]-a[0])*(d[1]-b[1])-(c[1]-a[1])*(d[0]-b[0]))/2
    for k in f: A[k] += s/4
A *= len(V)/A.sum()
free = np.ones(len(V), bool); free[RI*SP:] = False   # foot ring on the floor
HZ = E('HOLE_Z', .62); free[:SP] = False   # opening ring held up, tilted TILT units up toward the big lobe so it sits on a slope
V[:SP, 2] = HZ+E('TILT', 0)*(V[:SP, 0]-HC[0])/HR
U = np.zeros_like(V); load = E('LOAD', 62)*.000016
for it in range(int(E('STEPS', 60000))):
    U[free, 2] += load*A[free]
    p, q = V[Ed[:, 0]], V[Ed[:, 1]]; x = q-p; l = np.linalg.norm(x, axis=1)+1e-9; dd = l-L0
    k = np.where(dd > 0, .2*dd/l, 0)[:, None]*x
    np.add.at(U, Ed[:, 0], k); np.add.at(U, Ed[:, 1], -k)
    U[~free] = 0; U *= .93; V += U
    m = np.abs(U).sum(1).max()
    if it > 2000 and m < 2.5e-5: break
rise = V[:, 2].max(); ln = np.ptp(V[:, 0]); wd = np.ptp(V[:, 1])
print(f'steps {it}  move {m:.2e}  length {ln:.3f}  width {wd:.3f}  rise {rise:.3f}  rise/length {rise/ln:.3f}  hole z {HZ}')
json.dump({'shellNet': {'V': V.round(5).tolist(), 'F': F, 'RI': RI, 'SP': SP}, 'rise': rise, 'length': ln}, open(sys.argv[1], 'w'))
