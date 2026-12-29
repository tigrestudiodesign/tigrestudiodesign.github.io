"""TIGRE RT-03 · renders from the CAD solids (Dec 2026). Tigre Studio. Same studio as rt01_render.py, plus posed joints (rig in model.json).
usage: [REV3=1] python3.11 tools/rt03_render.py <hero|hero2|hero3|macro|night|under|back|exploded|cutaway|guts|trio|plates> <out.png> [W H spp]"""
import sys, os, json, gzip, math
import bpy, bmesh, numpy as np
from mathutils import Vector, Matrix
SHOT, OUT = sys.argv[1:3]; W, H, SPP = [int(v) for v in (sys.argv[3:6] or (1920, 1200, 48))]
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'rt-03', 'data'); S = .01
J = json.load(open(D+'/model.json')); EX = json.load(open(D+'/explode.json'))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]; return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]+[1]
def mat(n, col, rough=.5, metal=0, coat=0, spec=.35, grain=0, emit=0, layer=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .08; b.inputs['Specular IOR Level'].default_value = spec
    if emit: b.inputs['Emission Color'].default_value = lin('#FFE9C8'); b.inputs['Emission Strength'].default_value = emit
    if grain or layer:
        tc = nt.nodes.new('ShaderNodeTexCoord'); n1 = nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 90; n1.inputs['Detail'].default_value = 4
        nt.links.new(tc.outputs['Object'], n1.inputs['Vector']); bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = grain or .05; bp.inputs['Distance'].default_value = .002
        nt.links.new(n1.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
CW = dict(paper=dict(cheek='#F1EDE3', dark='#3A3D42', hot='#FF5A1F'), ink=dict(cheek='#1E1F23', dark='#4A4D54', hot='#FF5A1F'), signal=dict(cheek='#FF5A1F', dark='#17181B', hot='#F2EEE6'))
ROLE = {}
for k, v in dict(cheek='body key_sun key_moon key_film key_table key_back key_play key_next', hot='ring key_off').items():
    for m in v.split(): ROLE[m] = k
def mats(cw, glow=0):
    c = CW[cw]; R = {k: mat(k+cw, c[k], .46 if k != 'hot' else .4, grain=.05, coat=.1 if k == 'hot' else 0) for k in c}; st = mat('steel', '#B9BEC5', .28, 1)
    X = dict(dial=mat('glass', '#0B0C0E', .12, coat=1), face=mat('eyes', '#FFF3DC', .4, emit=glow or 1.6), dial_ring=st, sensor=mat('pcb', '#1F6F78', .38, coat=.4), hub=mat('hub', '#C9CCD1', .45), stem=mat('stem', '#C8322C', .4), foot=mat('rubber', '#1B1C1F', .85))
    X['key_board'] = X['sensor']; X['switch'] = mat('sw', '#2A2C31', .4)
    nyl = mat('nylon', '#E8E1CF', .55, spec=.3); X.update(qt_socket=nyl, qt_plug=nyl, grove_socket=nyl, grove_plug=nyl, usb_plug=mat('usbo', '#26272B', .5), chip=mat('chip', '#141518', .35), led=mat('led', '#F4F1EA', .25, coat=.5), passive=mat('passive', '#2B2620', .4))   # Dec 29: the inside
    return lambda k: X.get(k) or (st if 'screw' in k or 'nut' in k else R[ROLE.get(k, 'dark')])
BUF = {}
def mesh(name, src, file):
    if name in BUF: return BUF[name]
    if file not in BUF: BUF[file] = gzip.open(f'{D}/{file}').read()
    e = src[name]; raw = BUF[file]; v = np.frombuffer(raw, '<u2', e['v'][1]*4, e['v'][0]).reshape(-1, 4)[:, :3]/65535*np.array(e['s'])+np.array(e['lo'])
    f = np.frombuffer(raw, '<u2' if e['i'][2] == 2 else '<u4', e['i'][1], e['i'][0]).reshape(-1, 3)
    LEG[name] = None
    if REV3 and (name == 'body' or name.startswith('key_')) and name != 'key_tray':   # Dec 29 rev 3: legends deeper (body) and marked for a second colour
        v = v.copy(); N = np.array([0, -0.61566, 0.78801]) if name == 'body' else np.array([0., 0., 1.])
        top, flo = (34.895, 34.295) if name == 'body' else (13.6, 13.0); d = v @ N; tv = v[f]; td = d[f]
        sel = (td.min(1) > flo-.03) & (td.max(1) < top+.012) & (np.abs(td-flo) < .015).any(1)
        if name != 'body': sel &= (np.abs(tv[:, :, 0]).max(1) < 7.2) & (np.abs(tv[:, :, 1]).max(1) < 7.2)
        if name == 'body':
            mv = np.unique(f[sel]); mv = mv[np.abs(d[mv]-flo) < .015]; v[mv] -= N*.6   # 0.6 -> 1.2 mm deep
        LEG[name] = sel
        if name == 'body':   # planar deck and legend floors shaded flat: no interpolation hairlines across the long deck triangles
            tv = v[f]; nn = np.cross(tv[:, 1]-tv[:, 0], tv[:, 2]-tv[:, 0]); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12); FLAT[name] = (nn @ N) > .999
    me = bpy.data.meshes.new(name); me.from_pydata((v*S).tolist(), [], f.tolist()); me.update(); BUF[name] = me; return me
LEG = {}; FLAT = {}; REV3 = os.environ.get('REV3') == '1'
def caps(Mt):   # rev 3: low graphite cover caps over the four tray screws (7 mm, 0.6 mm proud, 0.25 mm edge round)
    cm = mat('cap', '#2E3034', .5, grain=.04)
    for o in [o for o in parts if o.name.startswith('tray_screws')]:
        bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=3.5*S, depth=.6*S, location=(0, 0, 0)); c = bpy.context.object
        bv = c.modifiers.new('b', 'BEVEL'); bv.width = .25*S; bv.segments = 4; bv.limit_method = 'ANGLE'
        c.matrix_world = o.matrix_world @ Matrix.Translation((0, 0, .3*S)); c.data.materials.append(cm); smooth(c); parts.append(c)
parts = []
def smooth(o):
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(30)); o.select_set(False)
RIG = {j['id']: j for j in J['rig']['joints']}; LINK = J['rig']['link']; REST = {k: j['at'] for k, j in RIG.items()}
def rig(pose):
    out = {}
    def M(k):
        if k in out: return out[k]
        j = RIG[k]; src = j.get('of', k); d = math.radians(pose.get(src, REST[src])-j['at']); o = Vector(j['o']); L = Matrix.Translation(Vector(j['ax'])*(pose.get(src, REST[src])-j['at'])) if j.get('slide') else Matrix.Translation(o) @ Matrix.Rotation(d, 4, Vector(j['ax'])) @ Matrix.Translation(-o); out[k] = (M(j['p']) @ L) if j['p'] else L; return out[k]
    for k in RIG: M(k)
    return out
def product(cw='paper', at=(0, 0, 0), yaw=0, ex=0, only=None, pose=None, eyes=1, look=0, glow=0):
    Mt = mats(cw, glow); R = Matrix.Translation(Vector(at)*S) @ Matrix.Rotation(yaw, 4, 'Z'); G = rig(pose or {})
    for b in J['bodies']:
        if only and not only(b['b']): continue
        me = mesh(b['m'], J['meshes'], 'model.bin.gz'); o = bpy.data.objects.new(b['b'], me if cw == 'paper' else me.copy()); bpy.context.collection.objects.link(o)
        m = Matrix((b['x'], b['y'], b['z'])).transposed().to_4x4()
        if b['b'] == 'face': m = m @ Matrix.Translation((look, 0, .05)) @ Matrix.Diagonal((1, eyes, 1, 1))
        t = m.translation.copy(); m.translation = t+Vector(b['o'])+Vector(EX.get(b['b'], [0, 0, 0]))*ex
        if b['b'] in LINK: m = G[LINK[b['b']]] @ m
        m.translation = m.translation*S; o.matrix_world = R @ m; o.data.materials.clear(); o.data.materials.append(Mt(b['m'])); smooth(o); parts.append(o)
        e = J['meshes'][b['m']]
        if e.get('w'):   # Dec 29: cables, one colour per wire
            o.data.materials.clear(); idx = []
            for n, (cnt, col) in enumerate(zip(e['w'], e['wc'])): o.data.materials.append(mat(f'wire{col}', col, .42, spec=.45)); idx += [n]*cnt
            o.data.polygons.foreach_set('material_index', np.array(idx, np.int32))
        if LEG.get(b['m']) is not None:
            ink = mat('legend'+cw+b['m'], '#F2EEE6' if cw != 'paper' else ('#2A2C31' if b['m'] == 'key_off' else '#3A3D42'), .55, grain=.03); o.data.materials.append(ink)
            o.data.polygons.foreach_set('material_index', LEG[b['m']].astype(np.int32))
        if FLAT.get(b['m']) is not None:
            us = np.zeros(len(o.data.polygons), dtype=bool); o.data.polygons.foreach_get('use_smooth', us); o.data.polygons.foreach_set('use_smooth', us & ~FLAT[b['m']])
    if REV3: caps(Mt)
def cove(col, y0, z0=0, r=4, w=60):
    prof = [(-60, 0)]+[(y0+r*math.sin(a), r-r*math.cos(a)) for a in [i*math.pi/80 for i in range(41)]]+[(y0+r, 60)]
    bm = bmesh.new(); A = [bm.verts.new((-w, y, z+z0)) for y, z in prof]; B = [bm.verts.new((w, y, z+z0)) for y, z in prof]
    for i in range(len(prof)-1): bm.faces.new((A[i], B[i], B[i+1], A[i+1]))
    me = bpy.data.meshes.new('cove'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('cove', me); bpy.context.collection.objects.link(o)
    for f in me.polygons: f.use_smooth = True
    me.materials.append(mat('cove', col, .9, spec=.1)); return o
def soft(loc, look, sx, sy, p, col='#FFFFFF'):
    l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = lin(col)[:3]
    o = bpy.data.objects.new('l', l); bpy.context.collection.objects.link(o); o.location = loc; o.visible_camera = False; o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
w = bpy.data.worlds.new('w'); w.use_nodes = True; bg = w.node_tree.nodes['Background']; sc.world = w
def world(c, s): bg.inputs[0].default_value = lin(c); bg.inputs[1].default_value = s
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co; cam.clip_start = .05; cam.clip_end = 400
def aim(loc, look, lens, f=None):
    co.location = loc; d = Vector(look)-Vector(loc); co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens
    if f: cam.dof.use_dof = True; cam.dof.focus_distance = d.length; cam.dof.aperture_fstop = f
FOOT = 0; EXPO = 0
def studio(k=1, key=420, fill=70, rim=180, side=1, look=(0, 0, .8)):
    soft((-4.6*k*side, -4.2*k, 6.2*k), look, 4*k, 3*k, key*k*k, '#FFF6EA'); soft((6*k*side, -3.5*k, 2.4*k), look, 4*k, 4*k, fill*k*k, '#EAF1FF'); soft((1*k*side, 5*k, 5.5*k), look, 5*k, 1.4*k, rim*k*k)
P = dict(ring=22)
if SHOT in ('hero2', 'hero3'):   # hero3 = hero2 with REV3 legends and tray caps. Dec 27 relight: same pose and camera as 'hero'; darker cove, stronger key from the left, weak fill, rim, low world
    E = lambda k, v: float(os.environ.get(k, v))
    product(yaw=math.radians(-20), pose=P, look=-1); cove(os.environ.get('COVE', '#9E978A'), 4); world(os.environ.get('WORLD', '#BDB7AB'), E('AMB', .18))
    L = (0, 0, .5)   # key: smaller box low on the left so it rakes across the front and top; fill cut back; rim from behind
    soft((-E('KX', 2.8), -E('KY', 1.8), E('KZ', 1.9)), L, E('KS', .9), E('KS', .9), E('KEY', 150), '#FFF6EA'); soft((6, -5, 2), L, 3, 3, E('FILL', 12), '#EAF1FF')
    soft((1, 5, 5.5), L, 5, 1.4, E('RIM', 260)); aim((-.5, -8.2, 3.56), (-.5, 0, .755), 79)
if SHOT == 'hero':
    product(yaw=math.radians(-20), pose=P, look=-1); cove('#D6D0C4', 4); world('#E4E0D6', .5); studio(1, key=330, fill=80, rim=150, look=(0, 0, .5)); aim((-.5, -8.2, 3.56), (-.5, 0, .755), 79)
elif SHOT == 'macro':
    product(yaw=math.radians(14), pose=dict(ring=-14, k_off=-3)); cove('#FF5A1F', 6); world('#E8E2D8', .5); studio(.9, key=330, look=(.4, 0, .6)); aim((1.7, -3.2, 2.9), (.36, -.1, .55), 66, 9)
elif SHOT == 'night':
    product(yaw=math.radians(-16), pose=dict(ring=-70, k_moon=-3), eyes=.34, glow=5); cove('#1A2140', 5); world('#28345E', .16); soft((-3.2, 1.2, 2.6), (0, 0, .5), 1.2, 1.2, 120, '#FFB066'); soft((4, -3, 3), (0, 0, .5), 3, 3, 14, '#6E8BFF'); aim((-1.5, -5.6, 2.6), (.02, 0, .5), 70)
elif SHOT == 'back':
    product(yaw=math.radians(158)); cove('#0B2C8C', 5); world('#C9D2EA', .55); studio(1, key=420, look=(0, 0, .5)); aim((-.2, -6.8, 2.7), (0, 0, .46), 84)
elif SHOT == 'under':
    o0 = lambda b: b.split('[')[0] not in ('floor', 'feet', 'floor_screws')
    product(only=o0); RR = Matrix.Translation((0, 0, .98)) @ Matrix.Rotation(math.radians(180), 4, 'X') @ Matrix.Rotation(math.radians(24), 4, 'Z')
    for o in parts: o.matrix_world = RR @ o.matrix_world
    z = min((o.matrix_world @ Vector(c)).z for o in parts for c in o.bound_box); cove('#C9C3B7', 5, z); world('#DAD6CC', .6); studio(1, key=420, fill=120, look=(0, 0, .5)); soft((0, -1, 6), (0, 0, .5), 2, 2, 160); aim((.4, -4.2, 6.2), (0, .05, .5), 78)
elif SHOT == 'exploded':
    product(ex=1); world('#E9E5DB', .5); cove('#D8D2C6', 12, -3.2, r=7, w=80); studio(1.7, key=420, fill=110, rim=170, look=(0, 0, .4)); aim((6.75, -13.6, 5.35), (.4, -.3, -.12), float(os.environ.get('LENS', 98)))
elif SHOT == 'cutaway':   # Dec 29: the inside in place, seen from behind and below the slope. Shell cut away left of x = X0 (object space), except the sloped deck the knob boards hang from; cut faces orange
    E = lambda k, v: float(os.environ.get(k, v)); X0 = E('X0', 8)*S
    product(pose=P, look=-1, yaw=math.radians(E('YAW', 0)))
    for o in parts:
        n = o.name.split('[')[0]
        if n == 'left_cheek' or o.name in ('cheek_screws[3]', 'cheek_screws[4]', 'cheek_screws[5]'): o.hide_render = True; continue
        if n not in ('body', 'key_tray'): continue
        cut = mat('cutface', '#FF5A1F', .6)
        for i, m0 in enumerate(o.data.materials):
            m = m0.copy(); nt = m.node_tree; out = nt.nodes['Material Output']; sh = out.inputs['Surface'].links[0].from_socket
            g = nt.nodes.new('ShaderNodeNewGeometry'); tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sp.inputs[0])
            def M(op, a, b):
                n = nt.nodes.new('ShaderNodeMath'); n.operation = op
                for i, v in enumerate((a, b)):
                    if isinstance(v, (int, float)): n.inputs[i].default_value = v
                    else: nt.links.new(v, n.inputs[i])
                return n.outputs[0]
            dd = M('ADD', M('MULTIPLY', M('SUBTRACT', sp.outputs['Y'], 19.249*S), -.61566), M('MULTIPLY', M('SUBTRACT', sp.outputs['Z'], 59.32*S), .78801))   # height above the deck plane
            keep = M('MAXIMUM', M('MULTIPLY', M('GREATER_THAN', dd, -4.5*S), M('GREATER_THAN', sp.outputs['Y'], -14*S)), M('MULTIPLY', M('MULTIPLY', M('GREATER_THAN', sp.outputs['Y'], -14.5*S), M('LESS_THAN', sp.outputs['Y'], -9.2*S)), M('LESS_THAN', sp.outputs['Z'], 36*S))) if os.environ.get('KEEPDECK', '1') == '1' else 0
            lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'MULTIPLY'; nt.links.new(M('LESS_THAN', sp.outputs['X'], X0), lt.inputs[0])
            if keep == 0: lt.inputs[1].default_value = 1
            else: nt.links.new(M('SUBTRACT', 1, keep), lt.inputs[1])
            cf = nt.nodes.new('ShaderNodeBsdfPrincipled'); cf.inputs['Base Color'].default_value = lin('#E8531C'); cf.inputs['Roughness'].default_value = .7
            m1 = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(M('MULTIPLY', g.outputs['Backfacing'], M('MAXIMUM', M('LESS_THAN', M('ABSOLUTE', M('SUBTRACT', sp.outputs['X'], X0), 0), 3*S), M('LESS_THAN', M('ABSOLUTE', M('ADD', dd, 4.5*S), 0), 2.5*S))), m1.inputs[0]); nt.links.new(sh, m1.inputs[1]); nt.links.new(cf.outputs[0], m1.inputs[2])
            tr = nt.nodes.new('ShaderNodeBsdfTransparent'); m2 = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(lt.outputs[0], m2.inputs[0]); nt.links.new(m1.outputs[0], m2.inputs[1]); nt.links.new(tr.outputs[0], m2.inputs[2])
            nt.links.new(m2.outputs[0], out.inputs['Surface']); o.data.materials[i] = m
    cove(os.environ.get('COVE', '#B8B1A4'), 4); world(os.environ.get('WORLD', '#CFC9BD'), E('AMB', .3)); L = (-.3, 0, .35)
    soft((-E('KX', 3.4), -E('KY', 2.6), E('KZ', 3.2)), L, 1.6, 1.6, E('KEY', 260), '#FFF6EA'); soft((5, -4, 2.5), L, 3, 3, E('FILL', 22), '#EAF1FF'); soft((1, 5, 5), L, 5, 1.4, E('RIM', 200))
    aim((E('CX', -4.6), E('CY', -6.2), E('CZ', 4.4)), (E('LX', -.28), E('LY', .02), E('LZ', .3)), E('LENS', 92))
elif SHOT == 'guts':   # Dec 29: only the electronics, assembled as installed, seen from behind (turned 180 degrees) so the hub's sockets and the screen's plugs face the camera
    E = lambda k, v: float(os.environ.get(k, v)); EL = ('dial', 'face', 'dial_ring', 'sensors', 'key_boards', 'hub', 'wire_')
    product(yaw=math.radians(E('YAW', 200)), only=lambda b: b.startswith(EL) and not b.startswith('hub_screws'), look=-1)
    z = min((o.matrix_world @ Vector(c)).z for o in parts for c in o.bound_box); cove(os.environ.get('COVE', '#C7C0B3'), 4, z); world(os.environ.get('WORLD', '#D6D0C4'), E('AMB', .3)); L = (0, 0, .3)
    soft((-E('KX', 3.2), -E('KY', 2.8), E('KZ', 3.4)), L, 1.4, 1.4, E('KEY', 220), '#FFF6EA'); soft((5, -4, 2.5), L, 3, 3, E('FILL', 20), '#EAF1FF'); soft((1, 5, 5), L, 5, 1.4, E('RIM', 220))
    aim((E('CX', -1.2), E('CY', -6.4), E('CZ', 3.9)), (E('LX', 0), E('LY', 0), E('LZ', .28)), E('LENS', 88))
elif SHOT == 'trio':
    for i, c in enumerate(('ink', 'paper', 'signal')): product(c, at=((i-1)*262, abs(i-1)*42, 0), yaw=math.radians((1-i)*-13), pose=dict(ring=30*i-20))
    cove('#B9B4A9', 6); world('#DAD6CC', .45); studio(1.6, key=360, fill=80); aim((0, -13.6, 5.6), (0, .1, .34), 63)
elif SHOT == 'plates':
    bed = mat('bed', '#1C1D20', .6, grain=.1); line = mat('grid', '#3A3C41', .7)
    for n, p in enumerate(J['plates']):
        cx, cy = (n % 4)*2.9, -(n//4)*3.0
        bpy.ops.mesh.primitive_cube_add(size=1, location=(cx+1.28, cy+1.28, -.03)); o = bpy.context.object; o.scale = (2.56, 2.56, .06); o.data.materials.append(bed)
        for g in range(1, 8):
            for ax in (0, 1):
                bpy.ops.mesh.primitive_cube_add(size=1, location=(cx+(g*.32 if ax == 0 else 1.28), cy+(1.28 if ax == 0 else g*.32), .0006)); q = bpy.context.object; q.scale = (.006, 2.5, .001) if ax == 0 else (2.5, .006, .001); q.data.materials.append(line)
        for key, nm, col in p['parts']:
            col = {'#ece6d8': '#F1EDE3', '#656a72': '#3A3D42', '#ff5a1f': '#FF5A1F'}.get(col, col)
            o = bpy.data.objects.new(key, mesh(key, J['plateMeshes'], 'plates.bin.gz')); bpy.context.collection.objects.link(o); o.location = (cx, cy, .002); o.data.materials.append(mat(key, col, .5, grain=.05)); smooth(o)
    cove('#C9C3B7', 16, -.06, r=6); world('#DAD6CC', .4); soft((-2, -9, 13), (5.6, 1, 0), 9, 6, 3000, '#FFF6EA'); soft((18, 4, 8), (5.6, 1, 0), 6, 6, 700, '#EAF1FF'); aim((5.63, -15.5, 11), (5.63, .95, .5), 56)
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.render.threads_mode = 'AUTO'
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = float(os.environ.get('EXPO', EXPO))
sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
if SHOT == 'exploded':
    from bpy_extras.object_utils import world_to_camera_view as wv
    an = {}
    for o in parts:
        c = sum((o.matrix_world @ Vector(v) for v in o.bound_box), Vector())/8; p = wv(sc, co, c); an[o.name] = [round(p.x, 4), round(1-p.y, 4)]
    json.dump(an, open(OUT+'.json', 'w'))
print('DONE', OUT)
