"""VUELTA 03 geometry: seat + back coils, spoke tacks and lashing on the VUELTA 02 frame.
Usage: python3.11 tools/vuelta3_model.py VUELTA_02.3dm OUTDIR
Writes VUELTA_03.3dm, VUELTA_03_COIL-TEMPLATES_1-1.dxf, parts.npz (render meshes), stats.json.
One rule: rings are parallel, the gap between them follows the load, and every spoke runs core -> tube."""
import sys, json, numpy as np, rhino3dm as r
SRC, OUT = sys.argv[1:3]; m = r.File3dm.Read(SRC)
lay = lambda o: m.Layers[o.Attributes.LayerIndex].FullPath
HALF_X, TUBE = 348.0, 11.0      # rail inner face, tube radius
W3, W5, LASHGAP, PITCH = 16.0, 27.0, 20.0, 44.0
surf = {('SEAT' if 'SEAT' in o.Attributes.Name else 'BACK'): o.Geometry for o in m.Objects if '03 SLING' in lay(o)}
loop = [o.Geometry for o in m.Objects if 'SIDE LOOP CENTRELINE' in (o.Attributes.Name or '')][1]
dm = loop.Domain; LP = np.array([[p.Y, p.Z] for p in (loop.PointAt(dm.T0+(dm.T1-dm.T0)*i/6000) for i in range(6001))])
CROSS = {'SEAT': ((-283, 367), (211, 339)), 'BACK': ((305, 404), (423, 815))}
def profile(g):
    du, dv = g.Domain(0), g.Domain(1); P = lambda a, b: g.PointAt(du.T0+(du.T1-du.T0)*a, dv.T0+(dv.T1-dv.T0)*b)
    alongv = abs(P(0, .5).X-P(1, .5).X) > 100
    q = [P(.5, t) if alongv else P(t, .5) for t in np.linspace(0, 1, 801)]; a = np.array([[p.Y, p.Z] for p in q])
    if a[0, 0] > a[-1, 0]: a = a[::-1]
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(a, axis=0).T))]; return s-s[-1]/2, a
class Sheet:
    def __init__(k, g):
        k.s, k.a = profile(g); t = np.gradient(k.a, k.s, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; k.n = np.c_[-t[:, 1], t[:, 0]]; k.L = k.s[-1]*2
    def __call__(k, x, s, h=0):   # flat template (x, s) + height -> 3D
        x, s = np.broadcast_arrays(np.asarray(x, float), np.asarray(s, float)); y, z, ny, nz = (np.interp(s, k.s, c) for c in (k.a[:, 0], k.a[:, 1], k.n[:, 0], k.n[:, 1]))
        ex = np.where(s > k.s[-1], s-k.s[-1], np.where(s < k.s[0], s-k.s[0], 0)); return np.stack([x, y-ex*0+h*ny, z+h*nz], -1)
def pressure(part, x, s):
    G = lambda cx, cs, sx, ss: np.exp(-((x-cx)/sx)**2-((s-cs)/ss)**2)
    if part == 'SEAT': return np.clip(1.0*(G(-60, 45, 75, 62)+G(60, 45, 75, 62))+.42*(G(-95, -90, 85, 130)+G(95, -90, 85, 130)), 0, 1)
    return np.clip(.95*G(0, -70, 150, 75)+.6*(G(-85, 60, 85, 85)+G(85, 60, 85, 85)), 0, 1)
def ring(core, d, q):            # point at fraction q (0..1) of a rounded rectangle, half sizes core+d, d
    a, b = core+d, max(d, 1e-6); rad = min(b, 34+.40*b); lx, ly = a-rad, b-rad; arc = np.pi*rad/2
    segs = [ly, arc, 2*lx, arc, 2*ly, arc, 2*lx, arc, ly]; u = (q % 1)*sum(segs)
    for i, L in enumerate(segs):
        if u <= L or i == 8: break
        u -= L
    f = u/rad if i in (1, 3, 5, 7) else 0
    return {0: (a, u), 1: (lx+rad*np.cos(f), ly+rad*np.sin(f)), 2: (lx-u, b), 3: (-lx-rad*np.sin(f), ly+rad*np.cos(f)), 4: (-a, ly-u),
            5: (-lx-rad*np.cos(f), -ly-rad*np.sin(f)), 6: (-lx+u, -b), 7: (lx+rad*np.sin(f), -ly-rad*np.cos(f)), 8: (a, -ly+u)}[i]
def resample(p, step):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; n = max(2, int(s[-1]/step)+1); t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, p[:, i]) for i in range(p.shape[1])], 1), t
def tube(P, rad, sides=8, closed=False):
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.zeros_like(P); v = np.cross(T[0], [0, 0, 1.0]); v = v if np.linalg.norm(v) > .1 else np.cross(T[0], [0, 1.0, 0]); N[0] = v/np.linalg.norm(v)
    for i in range(1, len(P)): v = N[i-1]-T[i]*(N[i-1]@T[i]); N[i] = v/np.linalg.norm(v)
    B = np.cross(T, N); an = np.arange(sides)*2*np.pi/sides; V = (P[:, None]+rad*(np.cos(an)[None, :, None]*N[:, None]+np.sin(an)[None, :, None]*B[:, None])).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(len(P)-1), np.arange(sides), indexing='ij'); k = (j+1) % sides
    F = np.stack([i*sides+j, i*sides+k, (i+1)*sides+k, (i+1)*sides+j], -1).reshape(-1, 4)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; UV = np.stack([np.stack([s[i], j/sides], -1), np.stack([s[i], (j+1)/sides], -1), np.stack([s[i+1], (j+1)/sides], -1), np.stack([s[i+1], j/sides], -1)], 2).reshape(-1, 2)
    return V, F, UV
def braid(sh, path, n, width, rs, length):
    """Flat n-strand plain braid along a flat path; each strand crosses over one, under one."""
    p, t = resample(path, 1.6); T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.c_[-T[:, 1], T[:, 0]]
    k = max(1, round(t[-1]/length)); ph = t/t[-1]*k*2*np.pi; out = []
    for j in range(n):
        q = ph+2*np.pi*j/n; th = q-np.pi/2; w = (width/2-rs)*np.sin(q); h = rs*.98*np.cos(n*th)*np.tanh(5*np.sin(th))
        c = p+N*w[:, None]; out.append(sh(c[:, 0], c[:, 1], h))
    return out
acc = {}
def add(name, vfu):
    V, F, U = vfu; a = acc.setdefault(name, [[], [], [], 0]); a[0].append(V); a[1].append(F+a[3]); a[2].append(U); a[3] += len(V)
curves = []; flat = []; stats = {}
for part in ('SEAT', 'BACK'):
    sh = Sheet(surf[part]); hs = sh.L/2-TUBE; A, B = HALF_X-LASHGAP-W5/2, hs-LASHGAP-W5/2; core = A-B
    # --- ring spacing: every gap is proportional to how unloaded that ring is
    n3 = {'SEAT': 7, 'BACK': 6}[part]; n5 = 2; widths = [W3]*n3+[W5]*n5       # ring 0 is the centre line
    mid = lambda d: np.array([ring(core, d, q) for q in np.linspace(0, 1, 160, endpoint=False)])
    d = np.linspace(0, B, n3+n5)
    for _ in range(60):
        load = np.array([pressure(part, *mid(x).T).mean() for x in d]); base = np.array([(widths[i]+widths[i+1])/2 for i in range(len(d)-1)])
        w = np.clip(1-(load[:-1]+load[1:])/2/max(load), 0, None)**1.3; w[0] = 0; w[1] = 0; room = B-base.sum(); assert room > 0, (part, room); gaps = w/w.sum()*room; d = .5*d+.5*np.r_[0, np.cumsum(base+gaps)]
    N = len(d)
    # --- one continuous path: parallel rings; each steps out to the next in one short jog, all jogs in line (the seam)
    perim = [4*core+4*x*.86*np.pi/2 for x in d]; J = [min(.16, 78/p) for p in perim]; J[0] = .05
    def dist(t):                 # t in turns
        i = int(min(t, N-1)); f = t-i
        if i >= N-1 or f < 1-J[i]: return d[i]
        g = (f-1+J[i])/J[i]; return d[i]+(d[i+1]-d[i])*(g*g*(3-2*g))
    Q0 = 0 if part == 'SEAT' else .5; END = N-.72*J[-2]*perim[-2]/perim[-1]
    tt = np.concatenate([np.linspace(.5, 1, 400), np.linspace(1, END, int(900*(END-1)))[1:]]); path = np.array([ring(core, dist(t), t+Q0) for t in tt])
    splice = np.searchsorted(tt, n3-J[n3-1])     # 3 -> 5 strand splice, where the seam steps out
    # smooth the splice in the plan curve
    ker = np.hanning(61); ker /= ker.sum(); pad = np.r_[np.repeat(path[:1], 30, 0), path, np.repeat(path[-1:], 30, 0)]; sm = np.stack([np.convolve(pad[:, i], ker, 'valid') for i in (0, 1)], 1); wgt = np.clip((tt-.5)/.05, 0, 1)[:, None]*np.clip((END-tt)/.02, 0, 1)[:, None]; path = path*(1-wgt)+sm*wgt
    p3, p5 = path[:splice+1], path[splice:]; closed = len(path)-25
    L3, L5 = (np.linalg.norm(np.diff(p, axis=0), axis=1).sum()/1000 for p in (p3, p5))
    for nm, p, n, w, rs, ln in (('braid3', p3, 3, W3, 3.05, 27), ('braid5', p5, 5, W5, 3.1, 47)):
        for j, c in enumerate(braid(sh, p, n, w, rs, ln)): add(nm, tube(c, rs, 9)); curves.append((f'{part} STRAND {n}-PLY {j+1}', '03 BRAID STRANDS', c, rs))
        curves.append((f'{part} COIL CENTRELINE {n}-STRAND', '01 COIL CENTRELINES', sh(p[:, 0], p[:, 1]), 0)); flat.append((part, f'COIL {n}-STRAND', p[::6], hs))
    def whip(c0, c1, w, cnt):    # wrapped collar over a joint
        cpts = []
        for a in np.linspace(0, cnt*2*np.pi, cnt*20):
            f = a/(cnt*2*np.pi); c = c0+(c1-c0)*f; tdir = (c1-c0)/np.linalg.norm(c1-c0); nd = np.array([-tdir[1], tdir[0]]); cpts.append(sh(*(c+nd*(w/2+1.2)*np.cos(a)), 7.6*np.sin(a)))
        add('tack', tube(np.array(cpts), 1.5, 8)); curves.append((f'{part} WHIPPING', '05 LASHING', np.array(cpts), 1.5))
    for c, w in ((path[splice], 24), (path[closed], 27)):
        i = np.argmin(np.linalg.norm(path[1000:]-c, axis=1))+1000; tdir = path[min(i+8, len(path)-1)]-path[i-8]; tdir /= np.linalg.norm(tdir); whip(c-tdir*13, c+tdir*13, w, 9)
    # --- spokes: evenly spaced on the outer ring, aimed at the core
    ringp = mid(d[-1]); fine = np.array([ring(core, d[-1], q) for q in np.linspace(0, 1, 4001)]); per = np.linalg.norm(np.diff(fine, axis=0), axis=1).sum(); K = int(round(per/PITCH/4))*4
    s_f = np.r_[0, np.cumsum(np.linalg.norm(np.diff(fine, axis=0), axis=1))]; ntack = nlash = 0; seg_t = tt[:-1]; tackL = 0; last = {}
    for k in range(K):
        q = np.array([np.interp((k+.5)*per/K, s_f, fine[:, i]) for i in (0, 1)]); q2 = np.array([np.interp((k+.5)*per/K+1, s_f, fine[:, i]) for i in (0, 1)]); tv = q2-q; nv = np.array([tv[1], -tv[0]])/np.linalg.norm(tv)
        c = np.array([q[0]*core*.9/A, 0]); D = c-q; e = path[1:]-path[:-1]; w0 = path[:-1]-q; den = D[0]*e[:, 1]-D[1]*e[:, 0]; den[den == 0] = 1e-9
        a = (w0[:, 0]*e[:, 1]-w0[:, 1]*e[:, 0])/den; b = (w0[:, 0]*D[1]-w0[:, 1]*D[0])/den; hit = np.where((b >= 0) & (b < 1) & (a > -.03) & (a < .98))[0]; hit = hit[np.argsort(a[hit])]
        L = np.linalg.norm(D); u = D/L; hv = [(a[h]*L, W5 if h >= splice else W3, abs((e[h]@np.array([-u[1], u[0]]))/np.linalg.norm(e[h])), tt[h]) for h in hit]
        for (l0, w0_, c0, t0), (l1, w1, c1, t1) in zip(hv, hv[1:]):
            i0, i1 = l0+w0_/2/max(c0, .5), l1-w1/2/max(c1, .5)
            if i1-i0 < 3: continue
            lv = round(t1); sp = 2*np.pi*(1-l1/L)*L/K*1.35
            if sp < 21 and k % 2: continue
            side = np.array([-u[1], u[0]])
            for off in (-1.9, 1.9):
                x = np.array([l0+w0_*.12, l0+w0_*.30, i0+.5, (i0+i1)/2, i1-.5, l1-w1*.30, l1-w1*.12]); hh = np.array([-1, 6.9, 5.2, 3.6, 5.2, 6.9, -1.0]); xs = np.linspace(x[0], x[-1], 26); P2 = q+u*xs[:, None]+side*off; add('tack', tube(sh(P2[:, 0], P2[:, 1], np.interp(xs, x, hh)), 1.3, 7))
            a0, a1 = q+u*i0, q+u*i1; tackL += (i1-i0); ntack += 1; flat.append((part, 'TACK', np.array([a0, a1]), hs)); curves.append((f'{part} TACK {ntack}', '04 TACKS', sh([a0[0], a1[0]], [a0[1], a1[1]], 3.6), 1.3))
        # lash: out along the ring normal to whichever tube it meets
        tx = (HALF_X+TUBE-abs(q[0]))/abs(nv[0]) if abs(nv[0]) > 1e-6 else 1e9; ts = (hs+TUBE-abs(q[1]))/abs(nv[1]) if abs(nv[1]) > 1e-6 else 1e9; tl = min(tx, ts); end = q+nv*tl
        if tx <= ts:
            pr = sh(0, end[1])[1:]; j = np.argmin(np.hypot(*(LP-pr).T)); C = np.array([np.sign(q[0])*359, *LP[j]]); ax = LP[min(j+5, 6000)]-LP[j-5]; ax = np.array([0, *(ax/np.linalg.norm(ax))])
        else:
            yz = CROSS[part][0 if q[1] < 0 else 1]; C = np.array([end[0], *yz]); ax = np.array([1.0, 0, 0])
        nn = sh(q[0], q[1], 1)-sh(q[0], q[1], 0); near = path[np.argmin(np.linalg.norm(path-q, axis=1))]; E = sh(*(near-nv*4)); inw = E-C; inw -= ax*(inw@ax); inw /= np.linalg.norm(inw); up = np.cross(ax, inw); up = up if up@nn > 0 else -up; Rr = TUBE+1.6
        for wrap in range(1):
            pts = [E+nn*4, E+nn*7.4+(C-E)*.12]
            for g in np.linspace(75, 285, 22): g = np.radians(g); pts.append(C+Rr*(inw*np.cos(g)+up*np.sin(g))+ax*(-3.4+6.8*(np.degrees(g)-75)/210))
            pts += [E-nn*7.4+(C-E)*.12+ax*3.4, E-nn*4+ax*3.4]; pts[0] = pts[0]-ax*3.4; pts[1] = pts[1]-ax*3.4
            P3, _ = resample(np.array(pts), 1.5); add('cord', tube(P3, 1.5, 8)); curves.append((f'{part} LASH {k+1}', '05 LASHING', P3, 1.5))
        nlash += 1; flat.append((part, 'LASH POINT', q[None]+nv*W5/2, hs))
    openpct = 100*(1-(L3*1000*W3+L5*1000*W5)/(2*HALF_X*2*hs))
    stats[part] = dict(braid3_m=round(L3, 2), braid5_m=round(L5, 2), tacks=ntack, lash=nlash, rings=N, open_pct=round(openpct), opening=[2*HALF_X, round(2*hs)], coil=[round(2*A+W5), round(2*B+W5)], gaps=[round(float(g), 1) for g in gaps], load=[round(float(x), 2) for x in load], d=[round(float(x), 1) for x in d], lash_pitch=round(per/K, 1), core=round(core, 1), splice=[round(float(v)) for v in path[splice]])
for k, a in acc.items(): acc[k] = (np.concatenate(a[0]), np.concatenate(a[1]), np.concatenate(a[2]))
np.savez(f'{OUT}/parts.npz', **{f'{k}_{n}': v.astype('f4' if n != 'F' else 'i4') for k, a in acc.items() for n, v in zip('VFU', a)})
json.dump(stats, open(f'{OUT}/stats.json', 'w'), indent=1); print(json.dumps(stats))
import pickle; pickle.dump(dict(flat=flat, stats=stats), open(f'{OUT}/flat.pkl', 'wb'))
# --- Rhino file: the frame is copied from VUELTA 02, everything else is new
f = r.File3dm(); f.Settings.ModelUnitSystem = r.UnitSystem.Millimeters; LI = {}
for n, c in (('00 FRAME', (14, 14, 16)), ('01 COIL CENTRELINES', (255, 90, 31)), ('02 COIL TEMPLATES 1-1', (120, 120, 120)), ('03 BRAID STRANDS', (255, 90, 31)), ('04 TACKS', (90, 90, 90)), ('05 LASHING', (255, 140, 60))):
    l = r.Layer(); l.Name = n; l.Color = (*c, 255); f.Layers.Add(l); LI[n] = len(f.Layers)-1
def at(n, name): a = r.ObjectAttributes(); a.LayerIndex = LI[n]; a.Name = name; return a
for o in m.Objects:
    if '02 FRAME' in lay(o) or 'SIDE LOOP CENTRELINE' in (o.Attributes.Name or ''): f.Objects.Add(o.Geometry, at('00 FRAME', o.Attributes.Name))
for n, L, c, rad in curves: f.Objects.AddPolyline(r.Polyline([r.Point3d(*map(float, p)) for p in c]), at(L, n+(f' (pipe r{rad})' if rad else '')))
import ezdxf; dx = ezdxf.new('R2010'); dx.units = 4; ms = dx.modelspace()
for n, c in (('OPENING', 8), ('COIL 3-STRAND', 30), ('COIL 5-STRAND', 7), ('TACK', 9), ('LASH POINT', 1), ('TEXT', 7)): dx.layers.add(n, color=c)
for part, L, p, hs in flat:
    p = p+np.array([1100 if part == 'SEAT' else 1950, 0]); pt = [tuple(map(float, v)) for v in p]
    if L == 'LASH POINT': ms.add_circle(pt[0], 1.5, dxfattribs={'layer': L})
    else: ms.add_lwpolyline(pt, dxfattribs={'layer': L}); f.Objects.AddPolyline(r.Polyline([r.Point3d(*v, 0) for v in pt]), at('02 COIL TEMPLATES 1-1', f'{part} {L}'))
for part, ox in (('SEAT', 1100), ('BACK', 1950)):
    a, b = [v/2 for v in stats[part]['opening']]; ms.add_lwpolyline([(ox-a, -b), (ox+a, -b), (ox+a, b), (ox-a, b)], close=True, dxfattribs={'layer': 'OPENING'}); ms.add_text(f'VUELTA 03 {part} COIL 1:1 mm', height=12, dxfattribs={'layer': 'TEXT'}).set_placement((ox-a, b+14))
dx.saveas(f'{OUT}/VUELTA_03_COIL-TEMPLATES_1-1.dxf'); f.Write(f'{OUT}/VUELTA_03.3dm', 7)
