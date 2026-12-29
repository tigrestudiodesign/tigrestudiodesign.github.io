"""TIGRE RT-03 · the inside, built (Dec 29 2026). Tigre Studio.
Adds the parts that were missing inside the CAD model to rt-03/data (model.json, model.bin.gz, explode.json):
  - the plug sockets on every board (two STEMMA QT on each knob board and key board, seven Grove on the hub),
  - the main chip on each board and the light under each key,
  - the six cables from the page's parts list and the USB cable, each with its plugs, routed through the
    two holes in the inner wall and the strain clamp at the back, at their stock lengths (100 / 200 mm),
and moves all the electronics into one layer of the exploded view so the cables still join their boards.
Sizes of sockets, plugs and chips are approximate outlines of the bought parts (labelled on the page).
Append-only: the original bytes of model.bin.gz stay where they were; running it again rebuilds the same result.
usage: python3 tools/rt03_internals.py [--check]"""
import sys, os, json, gzip, math
import numpy as np, trimesh
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'rt-03', 'data')
J = json.load(open(D+'/model.json')); RAW = gzip.open(D+'/model.bin.gz').read(); EX = json.load(open(D+'/explode.json'))
NEW = J.get('internals')
if NEW:   # rebuild from the original
    RAW = RAW[:NEW['base']]; J['bodies'] = [b for b in J['bodies'] if b['b'] not in NEW['bodies']]
    for k in NEW['meshes']: J['meshes'].pop(k, None)
    for k, v in NEW['explodeBefore'].items():
        if v is None: EX.pop(k, None)
        else: EX[k] = v
BASE = len(RAW)
B = {b['b']: b for b in J['bodies']}
def frame(b): return np.array([b['x'], b['y'], b['z']], float).T, np.array(b['o'], float)
def decode(k):
    e = J['meshes'][k]; v = np.frombuffer(RAW, '<u2', e['v'][1]*4, e['v'][0]).reshape(-1, 4)[:, :3]/65535*np.array(e['s'])+np.array(e['lo'])
    f = np.frombuffer(RAW, '<u2' if e['i'][2] == 2 else '<u4', e['i'][1], e['i'][0]).reshape(-1, 3); return v, f

# ---------- small solids ----------
def cbox(lo, hi, c=.25):   # box with chamfered edges
    lo, hi = np.array(lo, float), np.array(hi, float); c = min(c, *(hi-lo)/3); P = []
    for sx in (0, 1):
        for sy in (0, 1):
            for sz in (0, 1):
                p = np.where([sx, sy, sz], hi, lo); d = np.where([sx, sy, sz], -1, 1)*c
                for ax in range(3):
                    q = p.copy(); q[(ax+1) % 3] += d[(ax+1) % 3]; q[(ax+2) % 3] += d[(ax+2) % 3]; P.append(q)
    return trimesh.convex.convex_hull(np.array(P))
def cat(ms): return trimesh.util.concatenate([m for m in ms if m is not None])
def xf(m, R, o):
    m = m.copy(); T = np.eye(4); T[:3, :3] = R; T[:3, 3] = o; m.apply_transform(T); return m

# canonical local parts (mm). Sockets: mouth faces +y, mounted on z=0, body up +z.
QT_SOCKET = cat([cbox((-3, -4.25, 0), (3, 0, 2.95), .3), cbox((-3.95, -3.6, 0), (-3, -1.8, 1.2), .15), cbox((3, -3.6, 0), (3.95, -1.8, 1.2), .15),
                 cbox((-2.2, -4.6, 0), (2.2, -4.25, .5), .1)])           # body, two side nails, pin row
QT_PLUG = cat([cbox((-2.5, -1.2, .25), (2.5, 4.25, 2.7), .35), cbox((-1.4, 3.6, 2.7), (1.4, 4.25, 3.05), .12)])   # housing (1.2 mm inside the mouth), latch
GROVE_SOCKET = cat([cbox((-5, -2.9, 0), (5, 2.9, 6.2), .35), cbox((-5.6, -1, 0), (-5, 1, 2.5), .15), cbox((5, -1, 0), (5.6, 1, 2.5), .15)])   # vertical: mouth faces +z
GROVE_PLUG = cat([cbox((-4.7, -2.3, 2.6), (4.7, 2.3, 10.2), .5), cbox((-1.6, 2.3, 6.5), (1.6, 3.1, 9.6), .2)])    # in 3.6 mm, latch on one face
USB_PLUG = cat([cbox((-4.1, -1.25, -6.5), (4.1, 1.25, 0), .8), cbox((-6, -3.2, 0), (6, 3.2, 17), 1.6), trimesh.creation.cylinder(2.6, 5, 32, transform=trimesh.transformations.translation_matrix((0, 0, 19.5)))])
CHIP = cat([cbox((-2, -2, 0), (2, 2, .9), .12)] + [cbox((x-.15, -2.25, 0), (x+.15, 2.25, .2), .03) for x in (-1.5, -.9, -.3, .3, .9, 1.5)])
LED = cbox((-1.75, -1.4, 0), (1.75, 1.4, 1.0), .15)
PASSIVE = cbox((-.8, -.4, 0), (.8, .4, .5), .08)
MESH = dict(qt_socket=QT_SOCKET, qt_plug=QT_PLUG, grove_socket=GROVE_SOCKET, grove_plug=GROVE_PLUG, usb_plug=USB_PLUG, chip=CHIP, led=LED, passive=PASSIVE)
TITLE = dict(qt_socket='STEMMA QT socket (on the board)', grove_socket='Grove socket (on the hub)', qt_plug='STEMMA QT plug', grove_plug='Grove plug', usb_plug='USB-C plug', chip='Chip (on the board)', led='Key light (on the board)', passive='Resistor (on the board)')
def R_of(y, z):   # columns x, y, z from wanted y and z axes (in host coordinates)
    y = np.array(y, float); z = np.array(z, float); x = np.cross(y, z); return np.array([x, y, z]).T

PARTS = []   # (body name, mesh key, R, o, explode-group host)
def on(host, key, name, p, y, z):
    Rh, oh = frame(B[host]); R = Rh @ R_of(y, z); o = oh + Rh @ np.array(p, float); PARTS.append((name, key, R, o, host)); return R, o
PORT = {}   # wire attach points: name -> (point, outward direction, ribbon width axis)
def port(name, R, o, out_local, at_local, wide_local=(1, 0, 0)):
    PORT[name] = (o + R @ np.array(at_local, float), R @ np.array(out_local, float), R @ np.array(wide_local, float))

# knob boards (Adafruit 5880): board underside at local z = -11.2; sockets at the up-slope and down-slope edges
for i in range(3):
    h = f'sensors[{i}]'
    for side, s in (('front', -1), ('back', 1)):
        R, o = on(h, 'qt_socket', f'{h}:qt_{side}', (0, 12.7*s, -11.2), (0, s, 0), (0, 0, -1))
        if not (i == 1 and side == 'back'):
            R2, o2 = on(h, 'qt_plug', f'{h}:plug_{side}', (0, 12.7*s, -11.2), (0, s, 0), (0, 0, -1)); port(f'k{i}_{side}', R2, o2, (0, 1, 0), (0, 4.25, 1.48))
    on(h, 'chip', f'{h}:chip', (-6.5, 3.5, -11.2), (0, 1, 0), (0, 0, -1))
    for j, (px, py) in enumerate(((6, 4), (6, 1.5), (-6.5, -1), (8.5, -5))): on(h, 'passive', f'{h}:r{j}', (px, py, -11.2), (1, 0, 0) if j < 2 else (0, 1, 0), (0, 0, -1))
# key boards (Adafruit 4980 NeoKey 1x4): QT socket under each end, chip and a light under each key on top
for i, s in ((0, -1), (1, 1)):
    h = f'key_boards[{i}]'
    for end in (-1, 1):
        nm = 'out' if end == s else 'in'
        R, o = on(h, 'qt_socket', f'{h}:qt_{nm}', (38.25*end, 7.0, -1.6), (end, 0, 0), (0, 0, -1))
        if end == s:
            R2, o2 = on(h, 'qt_plug', f'{h}:plug', (38.25*end, 7.0, -1.6), (end, 0, 0), (0, 0, -1)); port(f'kb{i}', R2, o2, (0, 1, 0), (0, 4.25, 1.48))
    for j, x in enumerate((-28.575, -9.525, 9.525, 28.575)): on(h, 'led', f'{h}:led{j}', (x, 4.7, 0), (0, 1, 0), (0, 0, 1))
    on(h, 'chip', f'{h}:chip', (-19.05*s, -9.0, 0), (1, 0, 0), (0, 0, 1))
# hub (M5Stack Unit PaHub v2.1): seven Grove sockets on the open face (local z = 8); layout approximated
HUBS = {'in': (17, -6), 'o0': (-16, 6), 'o1': (-5, 6), 'o2': (6, 6), 'o3': (-16, -6), 'o4': (-5, -6), 'o5': (6, -6)}
for k, (x, y) in HUBS.items():
    R, o = on('hub', 'grove_socket', f'hub:grove_{k}', (x, y, 8), (0, 1, 0), (0, 0, 1))
    if k in ('in', 'o0', 'o1', 'o2'):
        R2, o2 = on('hub', 'grove_plug', f'hub:plug_{k}', (x, y, 8), (0, 1, 0), (0, 0, 1)); port(f'hub_{k}', R2, o2, (0, 0, 1), (0, 0, 10.2))
# dial (M5Stack Dial K130): PORT.A and USB-C on its underside (local z = -23), plugs go in along -z
R, o = on('dial', 'grove_plug', 'dial:plug_a', (-12, -6, -23+6.2), (0, 1, 0), (0, 0, -1)); port('dial_a', R, o, (0, 0, 1), (0, 0, 10.2))
R, o = on('dial', 'usb_plug', 'dial:usb', (0, -9, -23), (1, 0, 0), (0, 0, -1)); port('dial_usb', R, o, (0, 0, 1), (0, 0, 22))

# ---------- cables ----------
def catmull(P, n=24):
    P = np.array(P, float); P = np.vstack([2*P[0]-P[1], P, 2*P[-1]-P[-2]]); out = []
    for i in range(1, len(P)-2):
        p0, p1, p2, p3 = P[i-1:i+3]; d = [max(np.linalg.norm(b-a), 1e-6)**.5 for a, b in ((p0, p1), (p1, p2), (p2, p3))]   # centripetal
        t0, t1 = 0, d[0]; t2 = t1+d[1]; t3 = t2+d[2]
        for t in np.linspace(t1, t2, n, endpoint=False):
            A1 = (t1-t)/(t1-t0)*p0+(t-t0)/(t1-t0)*p1; A2 = (t2-t)/(t2-t1)*p1+(t-t1)/(t2-t1)*p2; A3 = (t3-t)/(t3-t2)*p2+(t-t2)/(t3-t2)*p3
            B1 = (t2-t)/(t2-t0)*A1+(t-t0)/(t2-t0)*A2; B2 = (t3-t)/(t3-t1)*A2+(t-t1)/(t3-t1)*A3; out.append((t2-t)/(t2-t1)*B1+(t-t1)/(t2-t1)*B2)
    out.append(P[-2]); return np.array(out)
def resample(C, step=1.3):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; t = np.linspace(0, s[-1], max(int(s[-1]/step), 8)); return np.array([np.interp(t, s, C[:, k]) for k in range(3)]).T, s[-1]
def path(a, b, mid, slack=None, sag=(0, 0, -1), L=None):
    pa, da, wa = PORT[a]; pb, db, wb = PORT[b]
    def build(t):
        W = [pa, pa+da*4, pa+da*9] + [np.array(m, float)+np.array(sag)*t*sw for m, sw in mid] + [pb+db*9, pb+db*4, pb]; return resample(catmull(W))
    if L is None: C, l = build(0); return C, l, wa
    lo, hi = 0., 200.
    for _ in range(50):
        t = (lo+hi)/2; C, l = build(t); lo, hi = (t, hi) if l < L else (lo, t)
    return C, l, wa
def ribbon(C, wide, n, r, pitch, seg=8):
    T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); u = wide - T[0]*(wide @ T[0]); u /= np.linalg.norm(u); U = [u]
    for i in range(1, len(C)):   # parallel transport of the ribbon's width axis
        u = U[-1] - T[i]*(U[-1] @ T[i]); u /= np.linalg.norm(u); U.append(u)
    U = np.array(U); V = np.cross(T, U); ms = []
    for w in range(n):
        off = (w-(n-1)/2)*pitch; c = C + U*off; a = np.linspace(0, 2*np.pi, seg, endpoint=False)
        ring = c[:, None, :] + r*(np.cos(a)[None, :, None]*U[:, None, :] + np.sin(a)[None, :, None]*V[:, None, :]); vv = ring.reshape(-1, 3); F = []
        for i in range(len(C)-1):
            for j in range(seg):
                p, q = i*seg+j, i*seg+(j+1) % seg; F += [[p, q, q+seg], [p, q+seg, p+seg]]
        cap0 = len(vv); vv = np.vstack([vv, c[0], c[-1]]); F += [[cap0, (j+1) % seg, j] for j in range(seg)] + [[cap0+1, (len(C)-1)*seg+j, (len(C)-1)*seg+(j+1) % seg] for j in range(seg)]
        ms.append(trimesh.Trimesh(vv, np.array(F), process=False))
    return ms
GROVE_C = ['#1B1C1F', '#C8322C', '#E9E5DA', '#E6B422']; QT_C = ['#1B1C1F', '#C8322C', '#2F64C8', '#E6B422']; USB_C = ['#1E1F23']
CABLES = [   # name, from port, to port, stock length (wire between the plugs, mm) or None, waypoints [(point, slack weight)], slack direction, what it is, colours, pitch, wire radius
    ('wire_dial_hub', 'dial_a', 'hub_in', None, [((30, 34, 22), 0), ((6, 24, 21), 0), ((-6, 19, 24), 0)], (0, 0, -1), 'Grove cable that comes with the hub: screen to hub', GROVE_C, 1.35, .62),
    ('wire_hub_k0', 'hub_o0', 'k0_front', 100, [((-34, 17, 16), .5), ((-62, 18, 19), 1), ((-82, 8, 31), .1)], (0, 1, -.25), '100 mm Grove to STEMMA QT cable: hub to the Light knob board', GROVE_C, 1.0, .5),
    ('wire_hub_k1', 'hub_o1', 'k1_front', 100, [((-20, 24, 14), .7), ((-42, 27, 16), 1), ((-52, 8, 30), .1)], (0, 1, -.1), '100 mm Grove to STEMMA QT cable: hub to the Sound knob board', GROVE_C, 1.0, .5),
    ('wire_hub_k2', 'hub_o2', 'k2_front', 100, [((0, 31, 13), .8), ((-14, 35, 15), 1), ((-22, 8, 30), .1)], (0, 1, 0), '100 mm Grove to STEMMA QT cable: hub to the Mood knob board', GROVE_C, 1.0, .5),
    ('wire_k0_kb0', 'k0_back', 'kb0', 200, [((-88, 52, 52), 0), ((-93, 56, 30), .3), ((-88, 52, 12), 1), ((-82, 24, 11), .3), ((-74, -11.5, 21), 0), ((-82, -27, 14), 0)], (1, 0, 0), '200 mm STEMMA QT cable: Light knob board to the left key board, through the left hole in the inner wall', QT_C, 1.0, .5),
    ('wire_k2_kb1', 'k2_back', 'kb1', 200, [((-16, 48, 50), .3), ((-4, 40, 24), .3), ((14, 26, 9.5), .2), ((46, -11.5, 21), 0), ((74, -26, 13), 0), ((86, -33, 15), 0)], (1, .3, 0), '200 mm STEMMA QT cable: Mood knob board to the right key board, through the right hole in the inner wall', QT_C, 1.0, .5),
]
WIRES = []
for name, a, b, L, mid, sag, title, cols, pitch, r in CABLES:
    C, l, wa = path(a, b, mid, sag=sag, L=L)   # stock length = wire length between the plugs
    WIRES.append((name, ribbon(C, wa, 4, r, pitch), cols, title, C, l))
# USB: plug -> up behind the screen -> down the back wall through the strain clamp -> out of the slot (stub to the adapter)
pu, du, _ = PORT['dial_usb']; PATHU = [pu, pu+du*3, (50, 46, 12.5), (50, 52, 20), (50, 53, 34), (50, 53.5, 50), (50, 57, 58.5), (50, 63, 57.5), (50, 65.4, 51), (50, 65.4, 44), (50, 65.4, 36), (50, 65.6, 31), (50, 68.5, 27.2), (50, 80, 27), (50, 96, 27)]
CU, lu = resample(catmull(PATHU)); WIRES.append(('wire_usb', ribbon(CU, np.array([1., 0, 0]), 1, 1.5, 0, 16), USB_C, 'USB-C cable from the 5 V adapter (shown cut short)', CU, lu))

# ---------- checks ----------
def check():
    shell = {k: trimesh.Trimesh(*(lambda v, f: (v @ frame(B[k])[0].T + frame(B[k])[1], f))(*decode(B[k]['m'])), process=False) for k in ('body', 'floor', 'key_tray', 'cable_bar', 'dial', 'dial_nut', 'hub', 'left_cheek', 'right_cheek') + tuple(f'sensors[{i}]' for i in range(3)) + tuple(f'key_boards[{i}]' for i in range(2))}
    bad = 0
    for name, ms, cols, title, C, l in WIRES:
        r = 1.4 if name == 'wire_usb' else .9
        core = C[12:-12]
        for k, m in shell.items():
            d = trimesh.proximity.closest_point(m, core)[1]
            if d.min() < r: bad += 1; i = int(d.argmin()); print(f'  CLASH {name} vs {k}: {d.min():.2f} mm at {np.round(core[i], 1)}')
        print(f'{name}: centre-line {l:.0f} mm')
    for i, (n1, _, _, _, C1, _) in enumerate(WIRES):
        for n2, _, _, _, C2, _ in WIRES[i+1:]:
            d = np.linalg.norm(C1[::2, None]-C2[None, ::2], axis=2).min()
            if d < 2.6: bad += 1; print(f'  CROSS {n1} vs {n2}: {d:.2f}')
    for name, key, R, o, host in PARTS:   # plugs and sockets against the shell and the other boards
        v = xf(MESH[key], R, o).vertices
        for k, m in shell.items():
            if k == host or (host == 'dial' and k in ('dial_nut',)): continue
            if k in ('body', 'floor', 'left_cheek', 'right_cheek', 'cable_bar', 'key_tray') or k.startswith('sensors') or k.startswith('key_boards') or k == 'hub' or k == 'dial':
                c = m.contains(v) if m.is_watertight else None
                d = trimesh.proximity.closest_point(m, v)[1].min()
                if d < .2 and not (k == 'key_tray' and host.startswith('key_boards')): bad += 1; print(f'  PART {name} touches {k}: {d:.2f}')
    return bad

# ---------- pack (append-only) ----------
def pack_mesh(buf, v, f):
    lo, hi = v.min(0), v.max(0); s = np.maximum(hi-lo, 1e-6); q = np.round((v-lo)/s*65535).astype('<u2'); q = np.c_[q, np.zeros(len(q), '<u2')].astype('<u2')
    f = np.asarray(f).astype('<u2' if len(v) < 65536 else '<u4')
    while len(buf) % 4: buf += b'\0'
    a = len(buf); buf += q.tobytes(); b = len(buf); buf += f.tobytes()
    return dict(v=[a, len(v)], i=[b, f.size, f.dtype.itemsize], lo=[round(float(x), 4) for x in lo], s=[round(float(x), 4) for x in s])
if __name__ == '__main__':
    nbad = check()
    if '--check' in sys.argv: sys.exit(1 if nbad else 0)
    if nbad: print('clashes: not written'); sys.exit(1)
    buf = bytearray(RAW); newm = []; newb = []
    for k, m in MESH.items():
        m = trimesh.Trimesh(m.vertices, m.faces, process=True); J['meshes'][k] = pack_mesh(buf, m.vertices, m.faces); newm.append(k)
    for name, ms, cols, title, C, l in WIRES:
        m = trimesh.util.concatenate(ms); e = pack_mesh(buf, m.vertices, m.faces); e['w'] = [len(x.faces) for x in ms]; e['wc'] = cols; J['meshes'][name] = e; newm.append(name)
    host_i = {}
    for name, key, R, o, host in PARTS:   # insert after the host so the part list stays grouped
        J['bodies'].append(dict(b=name, m=key, t=TITLE[key], o=[round(float(x), 5) for x in o], x=[round(float(x), 6) for x in R[:, 0]], y=[round(float(x), 6) for x in R[:, 1]], z=[round(float(x), 6) for x in R[:, 2]])); newb.append(name)
    for name, ms, cols, title, C, l in WIRES:
        J['bodies'].append(dict(b=name, m=name, t=title, o=[0.0, 0.0, 0.0], x=[1.0, 0.0, 0.0], y=[0.0, 1.0, 0.0], z=[0.0, 0.0, 1.0])); newb.append(name)
    # exploded view: all electronics drop together as one layer between the body and the floor, so every cable still meets its plugs
    G = [0, -80, -112]; before = {}
    def setx(k, v): before.setdefault(k, EX.get(k)); EX[k] = [round(float(x), 4) for x in v]
    for k in ['dial', 'face', 'dial_ring', 'dial_nut', 'hub'] + [f'sensors[{i}]' for i in range(3)] + [f'key_boards[{i}]' for i in range(2)] + newb: setx(k, G)
    for k in [x for x in EX if x.startswith('hub_screws')]: setx(k, [0, G[1]+32, G[2]])
    for k in [x for x in list(EX) if x == 'floor' or x.startswith('feet') or x.startswith('floor_screws')]: setx(k, np.array(EX[k]) + [0, 60, -62])
    J['internals'] = dict(base=BASE, meshes=newm, bodies=newb, explodeBefore=before, note='Added by tools/rt03_internals.py (Dec 29 2026): sockets, chips, lights, cables. Outlines of bought parts approximate.',
                          lengths={n: round(l) for n, ms, c, t, C, l in WIRES})
    raw = bytes(buf); open(D+'/model.bin.gz', 'wb').write(gzip.compress(raw, 9, mtime=0))
    json.dump(J, open(D+'/model.json', 'w'), separators=(',', ':')); json.dump(EX, open(D+'/explode.json', 'w'), separators=(',', ':'))
    print('bodies', len(J['bodies']), 'new', len(newb), 'bin', len(raw), os.path.getsize(D+'/model.bin.gz'))
