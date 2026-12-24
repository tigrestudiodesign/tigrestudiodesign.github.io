"""CABINA 01 v3_C · form fixes, Dec 2026. Answers the FORM note "floating screen pod, chrome bead".
Runs on top of tools/cabina_v3_capfix.py (flat end caps) and Henry's v3_C scripts in /home/claude/cab, which stay unchanged:
model3 builds the 142 parts, then this script edits PARTS before shot4/scene3 render them.

1. SCREEN POD MOUNTED. model3's SCREEN_ARM is a 70 x 22 mm polished stalk under a 640 mm screen, so the pod reads as floating.
   It becomes a satin moulded neck, 230 x 30 mm under the screen widening to 280 x 74 mm, on a foot pad seated on the
   dash top (following its slope, clear of the stitch line) with a 1.5 mm undercut reveal. Screen position, size and tilt are unchanged.
2. TRIM BEAD RESOLVED. The round 4.8 mm polished tubes laid over every material change (console top, door inserts,
   dash end caps, gauge binnacle) go. In their place, real part breaks:
   - the gloss console top, both door inserts and the binnacle bezel become separate parts with a 1.0 mm gap, 4 mm deep;
   - the console side and front trims become flat 8 mm brushed strips (as in the make table: 8 mm extrusion,
     clear anodised satin, 1.0 mm shadow gap), standing 1 mm proud;
   - the dash end caps keep their shape and grain but sit on a 1.6 mm undercut reveal instead of a chrome ring.

usage (from anywhere):
  python3.11 tools/cabina_v3_formfix.py SIGNAL hero,f_pod,f_console,f_door [W H SPP] [out]
"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cabina_v3_capfix          # patches geom.loft (flat caps), chdirs to /home/claude/cab
import numpy as np, trimesh
import model3 as M
from geom import rrect, loft, orient_out, smooth_open
P = M.PARTS

def unit(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)

def mats_of(name):
    V, F, U, mt, sh = P[name]
    if isinstance(mt, str): return [mt], np.zeros(len(F), int)
    return list(mt[0]), np.asarray(mt[1], int)

def boundary_loops(F, sel):
    """edges between a selected and an unselected face, as ordered vertex loops."""
    E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); fid = np.tile(np.arange(len(F)), 3)
    key = np.sort(E, 1); order = np.lexsort((key[:, 1], key[:, 0])); key, E, fid = key[order], E[order], fid[order]
    same = np.all(key[1:] == key[:-1], 1); out = []
    for i in np.where(same)[0]:
        a, b = fid[i], fid[i + 1]
        if sel[a] != sel[b]:
            e = E[i] if sel[a] else E[i + 1]           # edge as wound in the selected (panel) face
            out.append(tuple(e))
    nxt = {a: b for a, b in out}; loops = []; seen = set()
    for a, b in out:
        if a in seen: continue
        L = [a]; seen.add(a); c = nxt[a]
        while c != a and c in nxt and c not in seen: L.append(c); seen.add(c); c = nxt[c]
        loops.append(L)
    return loops

def vnormals(V, F):
    tm = trimesh.Trimesh(V, F, process=False); return np.asarray(tm.vertex_normals)

def conform(name):
    """model3 refines the console skin around the cup holes by plain 4-way splits, leaving T-junctions where refined
    faces meet unrefined ones. Split the coarse face at each hanging midpoint so the skin is one conforming mesh."""
    V, F, U, mt, sh = P[name]; names, mi = mats_of(name); F = F.copy()
    key = {tuple(np.round(v, 4)): i for i, v in enumerate(V)}
    for _ in range(8):
        E = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); u, c = np.unique(E, axis=0, return_counts=True)
        single = {tuple(e) for e in u[c == 1]}; hit = {}
        for a, b in single:
            m = key.get(tuple(np.round((V[a] + V[b]) / 2, 4)))
            if m is not None and m != a and m != b: hit[(a, b)] = m
        if not hit: break
        nf = []; nm = []; done = np.zeros(len(F), bool)
        for i, (a, b, c_) in enumerate(F):
            for x, y, z in ((a, b, c_), (b, c_, a), (c_, a, b)):
                m = hit.get(tuple(sorted((x, y))))
                if m is not None: nf += [(x, m, z), (m, y, z)]; nm += [mi[i]] * 2; done[i] = True; break
        F = np.vstack([F[~done], nf]); mi = np.r_[mi[~done], nm]
    P[name] = (V, F, U, (tuple(names), mi) if len(names) > 1 else names[0], sh)

def split_panel(name, idx, gap=1.0, depth=4.0, new=None, outward=1, smooth=12):
    """cut the faces of material index idx out of part `name` as their own part, 1.0 mm gap, walls and a dark floor."""
    V, F, U, mt, sh = P[name]; names, mi = mats_of(name); sel = mi == idx
    N = vnormals(V, F) * outward
    loops = [L for L in boundary_loops(F, sel) if len(L) > 8]
    # the material masks follow triangles, so outlines step by half a grid cell at corners: fair each outline
    # along itself (Laplacian, ends of the loop joined) and put it back on the skin, then cut there
    from scipy.spatial import cKDTree
    kdv = cKDTree(V); V = V.copy()
    for L in loops:
        L = np.array(L); A = V[L].copy()
        for _ in range(smooth): A = A + .5 * ((np.roll(A, 1, 0) + np.roll(A, -1, 0)) / 2 - A)
        _, k = kdv.query(A, k=6); n_ = unit(N[k].mean(1)); p_ = V[k].mean(1)
        V[L] = A - n_ * ((A - p_) * n_).sum(1)[:, None]
    # ---- panel: own vertices, boundary pulled in by `gap` along the surface
    used = np.unique(F[sel]); remap = -np.ones(len(V), int); remap[used] = np.arange(len(used))
    PV = V[used].copy(); PU = U[used].copy(); PF = remap[F[sel]]; PN = N[used]
    cen = V[F[sel]].mean(1); fsel = np.where(sel)[0]
    kd = cKDTree(cen)
    shellV = list(V); shellU = list(U); shellF = list(F[~sel]); shellM = list(mi[~sel])
    if 'VOID' not in names: names.append('VOID')
    vi = names.index('VOID')
    panV = list(PV); panU = list(PU); panF = list(PF)
    for L in loops:
        L = np.array(L); A = V[L]; n = N[L]
        t = unit(np.roll(A, -1, 0) - np.roll(A, 1, 0)); inn = unit(np.cross(n, t))
        _, k = kd.query(A + inn * 2); flip = ((cen[k] - A) * inn).sum(1) < 0
        inn[flip] *= -1
        # panel boundary moved in; skirt down
        pi = remap[L]; PVb = V[L] + inn * gap
        for q, p in enumerate(pi): panV[p] = PVb[q]
        m = len(L); b0 = len(panV); panV += list(PVb - n * depth); panU += list(U[L])
        for q in range(m):
            r = (q + 1) % m; panF.append((pi[q], b0 + q, b0 + r)); panF.append((pi[q], b0 + r, pi[r]))
        # shell wall down from the original edge; floor across the gap in VOID
        s0 = len(shellV); shellV += list(V[L]); shellU += list(U[L]); s1 = len(shellV); shellV += list(V[L] - n * depth); shellU += list(U[L])
        s2 = len(shellV); shellV += list(PVb - n * depth); shellU += list(U[L])
        sm = np.array([mi[~sel][0]] * m)
        # material for the shell wall: the shell face nearest each edge (keep it simple: most common shell index)
        wm = np.bincount(mi[~sel]).argmax()
        for q in range(m):
            r = (q + 1) % m
            shellF += [(s0 + q, s0 + r, s1 + r), (s0 + q, s1 + r, s1 + q)]; shellM += [wm, wm]
            shellF += [(s1 + q, s1 + r, s2 + r), (s1 + q, s2 + r, s2 + q)]; shellM += [vi, vi]
    pn = new or name + '_PANEL'
    P[pn] = (np.array(panV), np.array(panF), np.array(panU), names[idx], sh)
    P[name] = (np.array(shellV), np.array(shellF), np.array(shellU), (tuple(names), np.array(shellM)), sh)
    return loops

def strip(name, path, nrm, out, w=8.0, h=2.0, r=0.5, mat='TRIM_SATIN'):
    """flat extruded trim: rectangle w x h (centred on the surface, so h/2 proud), path with surface normals."""
    path = np.asarray(path, float); secs = []; pr = rrect(w, h, r, 32)
    for c, n, o in zip(path, nrm, out): secs.append(c + np.outer(pr[:, 0], o) + np.outer(pr[:, 1], n))
    m, uv, _ = loft(secs); orient_out(m); M.addm(name, m, uv, mat, 30)

# ------------------------------------------------------------------ 1. screen pod: neck and foot on the dash top
del P['SCREEN_ARM']
sc, Rs = M.sc, M.Rs; ZT = 803.2                            # dash top at y -70, x -60..-160 is flat at 803 +- 0.6 (model3 ip_profile)
top = sc + Rs @ np.array([16.0, 0, -18.0]); YAW = M.rot([0, 0, 1], -5)                 # behind the screen, below its centre: inside the 23 mm screen body
base = np.array([-96.0, sc[1], ZT + 6])
secs = []
for t in np.linspace(0, 1, 28):
    e = t * t * (3 - 2 * t); c = top * (1 - e) + base * e; c[2] = top[2] * (1 - t) + base[2] * t
    w = 230 + 50 * t ** 2.2; d = 26 + 48 * t ** 2.4; p = rrect(w, d, min(12 + 12 * t, d / 2 - .5), 96)
    q = np.c_[p[:, 1], p[:, 0], np.zeros(96)] @ YAW.T                # turned with the screen (model3 yaws it 5 deg)
    secs.append(np.c_[c[0] + q[:, 0], c[1] + q[:, 1], np.full(96, c[2])])
m, uv, _ = loft(secs); orient_out(m); M.addm('SCREEN_NECK', m, uv, 'SATIN_DARK', 40)
# foot pad: 300 x 96 mm, 6 mm tall, rounded top edge, undercut 1.5 mm at the dash
secs = []
for z, o in ((ZT - 2, 1.5), (ZT + 1.0, 1.5), (ZT + 1.4, 0), (ZT + 4.2, 0), (ZT + 5.4, .6), (ZT + 6.6, 2.2), (ZT + 7.0, 4)):
    p = rrect(300 - 2 * o, 96 - 2 * o, 30 - o, 160); secs.append(np.c_[-98 + p[:, 1], sc[1] + p[:, 0], np.full(160, z)])
m, uv, _ = loft(secs); orient_out(m)
# the foot stands clear of the dash stitch line (x -157 here) and follows the dash top, which rises 1.4 mm toward the screen
_pt = M.ip_profile(sc[1]); _pt = _pt[(_pt[:, 0] > -200) & (_pt[:, 0] < 60) & (_pt[:, 1] > 795)]; _pt = _pt[np.argsort(_pt[:, 0])]
m.vertices[:, 2] += np.interp(m.vertices[:, 0], _pt[:, 0], _pt[:, 1]) - ZT
M.addm('SCREEN_FOOT', m, uv, 'SATIN_DARK', 40)

# ------------------------------------------------------------------ 2a. console: gloss top as its own part, flat strips
for k in ('CONSOLE_TRIM_L', 'CONSOLE_TRIM_R', 'CONSOLE_TRIM_F'): del P[k]
conform('CONSOLE')
V0, F0 = P['CONSOLE'][0], P['CONSOLE'][1]                 # the skin before the split, for projecting the strip
loops = split_panel('CONSOLE', 1, gap=1.0, depth=4.0)
_sf = F0
from scipy.spatial import cKDTree
_NV = vnormals(V0, _sf); _kd = cKDTree(V0[np.unique(_sf)]); _ix = np.unique(_sf)
def closest(Q):
    """closest point on the (smooth, ~4 mm grid) console skin: nearest vertex, then onto its tangent plane."""
    _, k = _kd.query(Q, k=4); k = _ix[k]; out = []; nn = []
    for q, kk in zip(Q, k):
        n = unit(_NV[kk].mean(0)); p = V0[kk].mean(0); out.append(q - n * ((q - p) @ n)); nn.append(n)
    return np.array(out), np.array(nn)
L = max(loops, key=len)
# the panel outline (on the shell side) ordered, open at the rear where the lid covers it
ring = np.array([P['CONSOLE'][0][i] for i in L])           # original edge positions (shell verts keep their index)
xr = ring[:, 0].min(); rear = ring[:, 0] < xr + 30
k0 = np.where(rear)[0]
# rotate the loop so the rear run is at the end, then drop it
start = (k0.max() + 1) % len(ring) if not (rear[0] and rear[-1]) else np.where(~rear)[0][0]
ring = np.roll(ring, -start, 0); rr = rear[np.r_[start:len(rear), 0:start]]; ring = ring[~rr]
for _ in range(4):                                         # round the two front corners (R ~ 10 mm), keep the ends
    q = [ring[0]]
    for a, b in zip(ring[:-1], ring[1:]): q += [a * .75 + b * .25, a * .25 + b * .75]
    q.append(ring[-1]); ring = np.array(q)
from geom import resample
ring = resample(ring, 520, closed=False)
from scipy.spatial import cKDTree
kdp = cKDTree(P['CONSOLE_PANEL'][0])
for it in range(2):
    cp, n = closest(ring)
    t = unit(np.gradient(ring, axis=0)); o = unit(np.cross(n, t))
    if it == 0:
        _, k = kdp.query(ring); o *= np.where(((ring - P['CONSOLE_PANEL'][0][k]) * o).sum(1) < 0, -1, 1)[:, None]; o0 = o
        ring = cp + o * 4.0
    else: o *= np.where((o * o0).sum(1) < 0, -1, 1)[:, None]; ring = cp
n = unit(np.array([np.convolve(np.pad(n[:, k], 6, 'edge'), np.ones(13) / 13, 'valid') for k in range(3)]).T)
o = unit(np.array([np.convolve(np.pad(o[:, k], 6, 'edge'), np.ones(13) / 13, 'valid') for k in range(3)]).T)
strip('CONSOLE_STRIP', ring + n * 0.0, n, o)

for i in (0, 1):                                           # cup rings match the trims (make table: brushed, anodised to match)
    V, F, U, mt, sh = P[f'CUP_RING_{i}']; P[f'CUP_RING_{i}'] = (V, F, U, 'TRIM_SATIN', sh)

# ------------------------------------------------------------------ 2b. door inserts and binnacle bezel: real gaps
for s in ('', '_P'):
    del P['DOOR_INSERT_TRIM' + s]
    split_panel('DOOR' + s, 2, gap=1.0, depth=4.0, new='DOOR_INSERT' + s)
del P['BINNACLE_TRIM']
split_panel('BINNACLE', 1, gap=1.0, depth=4.0, new='BINNACLE_BEZEL')

# ------------------------------------------------------------------ 2c. dash end caps: same plug, undercut reveal, no ring
YE = M.YE; pe = M.ip_profile(YE); ce = pe.mean(0); q_ = pe
d_ = np.roll(q_, -1, 0) - np.roll(q_, 1, 0); nin = unit(np.c_[-d_[:, 1], d_[:, 0]]); nin *= np.sign(((ce - q_) * nin).sum(1))[:, None]
# Dec 2026 · end-cap corner softened: the plain inward offset of the dash profile folds over itself in the pocket
# under the brow (rear-top corner, x -271 z 752: a 0.25 mm radius point). Offset exactly (shapely buffer) and open
# with a 6 mm radius, so every convex corner of the cap outline is filleted at R6 and nothing else moves.
from shapely.geometry import Polygon
from geom import resample as _rs
_q0 = q_[np.argmax(q_[:, 0])]
def end_ring(off, r=6.0, n=220):
    poly = Polygon(q_).buffer(-(off + r), join_style=1, quad_segs=24).buffer(r, join_style=1, quad_segs=24)
    c = np.array(poly.exterior.coords)[:-1]
    if Polygon(c).exterior.is_ccw != Polygon(q_).exterior.is_ccw: c = c[::-1]
    c = _rs(c, 2000); c = np.roll(c, -np.argmin(np.linalg.norm(c - _q0, axis=1)), 0)
    return _rs(c, n)
for tag, sg in (('', 1), ('_P', -1)):
    del P['DASH_END_TRIM' + tag]; secs = []
    for off, y in ((27.6, YE - 6), (27.6, YE + 1.3), (26, YE + 1.7), (26, YE + 2.2), (27.5, YE + 4.2), (31, YE + 5)):
        k_ = end_ring(off)
        secs.append(np.c_[k_[:, 0], np.full(len(k_), sg * y), k_[:, 1]])
    m, uv, _ = loft(secs); orient_out(m); M.add('DASH_END' + tag, m.vertices, m.faces, np.asarray(m.vertices)[:, [0, 2]] / 100, 'DASH_GRAIN', 50)

print('formfix: parts', len(P))

# ------------------------------------------------------------------ render through Henry's shot4
import shot4, scene3
R2 = os.environ.get('CAB_R2', '1') == '1'                 # round 2 finish for the gloss-black parts
_mat = scene3.materials
def materials(cw):
    m = _mat(cw); c = scene3.CW[cw]
    m['TRIM_SATIN'] = scene3.mat('TRIM_SATIN', c['metal'], .40, 1, aniso=.6)     # brushed, clear anodised, satin (40-60 GU target)
    if R2: m['GLOSS'] = scene3.mat('GLOSS', (.006, .006, .007), .06, coat=1, coatr=.02)   # round 2: piano black, as the 85 GU+ target
    return m
shot4.materials = materials
DD, RF, DS = shot4.DD + ('DOOR_INSERT$',), shot4.RF, shot4.DS
shot4.V['hero'] = shot4.V['hero'][:5] + (DD + RF,) + shot4.V['hero'][6:]
shot4.V.update({
    'f_pod': ((-720, 420, 1080), (-125, -60, 880), 55, 8, (-120, -60, 860), RF + DS + ('SEAT_CUSHION$',), 'studio'),
    'f_console': ((-1080, 330, 930), (-560, -20, 545), 55, 8, (-560, 0, 550), RF + ('SEAT',), 'studio'),
    'f_end': ((-520, 1520, 1000), (0, 738, 600), 38, 8, (0, 738, 620), DD + RF, 'studio'),
    'f_door': ((-1000, 150, 950), (-350, -725, 380), 45, 8, (-350, -725, 400), RF + ('SEAT',), 'studio'),
})
_render = shot4.render
def render(path, *a):
    if 'f_door' in path:                                    # f_door, f_door2: the insert sits low under the dash: one soft fill from the cabin side
        shot4.area((-.75, -.15, .95), (-.35, -.72, .38), .6, .6, 45)
    _render(path, *a)
shot4.render = render

# ------------------------------------------------------------------ round 2 lighting for the hero ('key2')
# large soft key through the windscreen side, a broad weak fill from the camera side, a thin rim behind the screen pod,
# a low rim along the passenger side for the console edges, and a small softbox aimed at the mirror angle of the gloss
# console top with a black flag behind it. Result (checked at 200%): the piano-black top shows one bright band, which
# came from the key, not the softbox (fixed in round 2b by light linking, below).
# Round 2b result (2000x1125, 128 spp): console top reads black with one narrow band, no clipping there; but 449
# pixels still clip (min channel >= 250) elsewhere vs 196 in the 1600x900 r6 hero, so the page keeps r6.
from mathutils import Vector
KEY2 = dict(key=340, fill=85, rim=30, crim=45, box=0.7)
def lights_key2(a):
    """Round 2b: the key, fill and rims are light-linked to everything except the gloss-black parts (console top,
    climate pod), so their big shapes never mirror there as a white band. The gloss parts get their own long thin
    softbox at the mirror angle for one narrow highlight, with a black flag behind it."""
    A = shot4.area; scn = bpy.context.scene
    gloss = {'CONSOLE_PANEL', 'CLIMATE_POD'}
    rest = bpy.data.collections.new('LL_REST'); gl = bpy.data.collections.new('LL_GLOSS')
    for o in list(scn.collection.objects):
        if o.type != 'MESH': continue
        (gl if o.name in gloss else rest).objects.link(o)
    def L(o, coll): o.light_linking.receiver_collection = coll; return o
    keyc = bpy.data.collections.new('LL_KEY')                     # the key also skips the polished screen bezel, whose
    for o in rest.objects:                                        # rounded top edge otherwise clips to a white line
        if o.name != 'SCREEN_BODY': keyc.objects.link(o)
    L(A((1.5, .45, 2.35), (-.45, 0, .55), 2.8, 1.8, KEY2['key'], (1, .97, .93)), keyc)        # key, windscreen side
    L(A((-2.7, 2.7, 1.7), (-.5, .1, .6), 3.0, 3.0, KEY2['fill'], (.95, .97, 1)), rest)         # fill, camera side
    L(A((.55, -1.35, 1.55), (-.13, -.07, .95), .16, 1.6, KEY2['rim']), rest)                   # rim behind the screen pod
    L(A((-.75, -1.7, .95), (-.6, 0, .55), .14, 1.8, KEY2['crim'], (.95, .97, 1)), rest)        # low rim, console edges
    L(A((.03, -1.33, 1.18), (-.6, 0, .55), 1.1, .05, KEY2['box']), gl)                         # long thin softbox, gloss only
    me = bpy.data.meshes.new('FLAG'); me.from_pydata([(-.8, -.45, 0), (.8, -.45, 0), (.8, .45, 0), (-.8, .45, 0)], [], [(0, 1, 2, 3)])
    fm = bpy.data.materials.new('FLAG'); fm.use_nodes = True; fp = fm.node_tree.nodes['Principled BSDF']
    fp.inputs['Base Color'].default_value = (.003, .003, .003, 1); fp.inputs['Roughness'].default_value = 1; me.materials.append(fm)
    o = bpy.data.objects.new('FLAG', me); scn.collection.objects.link(o)
    loc = Vector((.06, -1.42, 1.24)); o.location = loc; o.rotation_euler = (Vector((-.6, 0, .55)) - loc).to_track_quat('Z', 'Y').to_euler()
    o.visible_camera = False; o.visible_shadow = False; o.visible_diffuse = False; o.visible_transmission = False; o.visible_volume_scatter = False
def go2(cw, views, w, h, spp, nt, out):
    os.makedirs(out, exist_ok=True)
    for k in views:
        l, t, f, fs, fo, hide, li = shot4.V[k]
        if li != 'key2': shot4.go(cw, [k], w, h, spp, nt, out); continue
        shot4.reset(); m = materials(cw); shot4.build(m, hide); a = math.atan2(t[1] - l[1], t[0] - l[0]); gl = shot4.CW[cw]['glow']
        shot4.cam(l, t, f, fs, fo)
        for y in (.37, -.37): shot4.area((-.02, y, .40), (-.25, y, 0), .5, .06, 1.3, gl)
        shot4.sweep(shot4.studio(shot4.CW[cw]['bg'], k=.6), a); lights_key2(a)
        bpy.context.scene.view_settings.exposure = 0; render(f'{out}/{cw}_{k}.png', w, h, spp, nt)
import bpy
shot4.V['seats'] = shot4.V['seats'][:5] + (shot4.V['seats'][5] + ('DOOR_INSERT$',),) + shot4.V['seats'][6:]   # the new insert part goes with its door
shot4.V['hero2'] = shot4.V['hero'][:6] + ('key2',)
shot4.V['f_door2'] = ((120, -230, 330), (-430, -728, 400), 30, 8, (-300, -728, 400), RF + ('SEAT',), 'studio')

if __name__ == '__main__':
    a = sys.argv; cw, views = a[1], a[2].split(',')
    w, h, spp = (int(a[3]), int(a[4]), int(a[5])) if len(a) > 5 else (1600, 900, 64)
    out = a[6] if len(a) > 6 else 'v3/form'
    go2(cw, views, w, h, spp, .03, out)
