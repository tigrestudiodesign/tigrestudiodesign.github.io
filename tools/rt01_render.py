"""TIGRE RT-01 · renders from the CAD solids (Dec 22 2026). Tigre Studio.
Reads rt-01/data (packed by tools/rt01_pack.py; mm, Z up) and renders in Blender Cycles.
usage: python3.11 tools/rt01_render.py <hero|back|macro|open|exploded|night|trio|plates|top> <out.png> [W H spp]"""
import sys, os, json, gzip, math
import bpy, bmesh, numpy as np
from mathutils import Vector, Matrix
SHOT, OUT = sys.argv[1:3]; W, H, SPP = [int(v) for v in (sys.argv[3:6] or (1920, 1200, 48))]
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'rt-01', 'data'); S = .01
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
CW = dict(paper=dict(body='#CFCEC8', cheek='#F1EDE3', dark='#3A3D42', hot='#FF5A1F'),
          ink=dict(body='#26272B', cheek='#17181B', dark='#3B3D43', hot='#FF5A1F'),
          signal=dict(body='#FF5A1F', cheek='#F4531A', dark='#17181B', hot='#F2EEE6'))
GLOW = {'night': 9, 'macro': 1.3, 'exploded': .12}.get(SHOT, 1.1)
def mats(cw):
    c = CW[cw]; body = mat('body'+cw, c['body'], .5, grain=.05); cheek = mat('cheek'+cw, c['cheek'], .46, grain=.05); dark = mat('dark'+cw, c['dark'], .48, grain=.05); hot = mat('hot'+cw, c['hot'], .4, coat=.12, grain=.03)
    st = mat('steel', '#B9BEC5', .28, 1); M = {}
    for k in ('core', 'battery_bay', 'hatch', 'shelf', 'control_slide'): M[k] = body
    for k in ('right_cheek', 'left_cheek', 'keys', 'eyes', 'light_tray', 'light_guide'): M[k] = cheek
    if cw != 'paper':
        ivory = mat('ivory'+cw, '#F1EDE3', .46, grain=.05); M['keys'] = M['eyes'] = ivory
    for k in ('screen', 'glass', 'key_panel', 'dial', 'knobs', 'pupils', 'retainers', 'left_box', 'left_lid', 'back_box', 'back_lid', 'ring', 'amp_tray', 'switch_clamp', 'latch_bars'): M[k] = dark
    for k in ('enter_key', 'handle', 'set_knob', 'dots', 'dial_mark', 'latches'): M[k] = hot
    M['face'] = mat('face'+cw, '#F6F1E6', .5, emit=GLOW); M['amp'] = mat('pcb g', '#1F7A55', .38, coat=.4); M['tone_board'] = mat('pcb b', '#2456A6', .38, coat=.4); M['controller'] = mat('pcb b2', '#1C46A0', .38, coat=.4)
    M['receiver'] = M['light_control'] = mat('pcb k', '#1B1D21', .4, coat=.4); M['light_panel'] = mat('pcb w', '#2A2D33', .45, coat=.2); M['bank'] = mat('bank', '#2C2F34', .5); M['switch'] = mat('sw', '#1E2024', .45)
    M['drivers'] = mat('drv', '#8A9098', .3, .9); M['lever_blocks'] = mat('wago', '#D7DADD', .25, coat=.5); M['fuses'] = mat('fuse', '#1A1C20', .4); M['feet'] = mat('foot', '#2A2C30', .85)
    return lambda k: M.get(k, st)
BUF = {}
def mesh(name, src, file):
    if name in BUF: return BUF[name]
    if file not in BUF: BUF[file] = gzip.open(f'{D}/{file}').read()
    e = src[name]; raw = BUF[file]; v = np.frombuffer(raw, '<u2', e['v'][1]*4, e['v'][0]).reshape(-1, 4)[:, :3]/65535*np.array(e['s'])+np.array(e['lo'])
    f = np.frombuffer(raw, '<u2' if e['i'][2] == 2 else '<u4', e['i'][1], e['i'][0]).reshape(-1, 3)
    me = bpy.data.meshes.new(name); me.from_pydata((v*S).tolist(), [], f.tolist()); me.update(); BUF[name] = me; return me
parts = []
def smooth(o):
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(30)); o.select_set(False)
def product(cw='paper', at=(0, 0, 0), yaw=0, ex=0, hide=(), shift=None):
    M = mats(cw); R = Matrix.Translation(Vector(at)*S) @ Matrix.Rotation(yaw, 4, 'Z')
    for b in J['bodies']:
        if b['m'] in hide or b['b'] in hide: continue
        me = mesh(b['m'], J['meshes'], 'model.bin.gz'); o = bpy.data.objects.new(b['b'], me if cw == 'paper' else me.copy()); bpy.context.collection.objects.link(o)
        e = EX.get(b['b'], EX.get(b['m'], [0, 0, 0])); off = Vector(e)*ex
        if shift and b['m'] in shift: off = off+Vector(shift[b['m']])
        m = Matrix((b['x'], b['y'], b['z'])).transposed().to_4x4(); m.translation = (Vector(b['o'])+off)*S; o.matrix_world = R @ m
        o.data.materials.clear(); o.data.materials.append(M(b['m'])); smooth(o); parts.append(o)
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
FOOT = -.12; EXPO = 0
def studio(k=1, key=420, fill=70, rim=180, side=1, look=(0, 0, .8)):
    soft((-4.6*k*side, -4.2*k, 6.2*k), look, 4*k, 3*k, key*k*k, '#FFF6EA'); soft((6*k*side, -3.5*k, 2.4*k), look, 4*k, 4*k, fill*k*k, '#EAF1FF'); soft((1*k*side, 5*k, 5.5*k), look, 5*k, 1.4*k, rim*k*k)
if SHOT == 'hero':
    product(); cove('#D6D0C4', 4.2, FOOT); world('#E4E0D6', .5); studio(key=480); aim((5.6, -7.6, 3.7), (.1, -.05, .88), 77)
elif SHOT == 'back':
    product(yaw=math.radians(180)); cove('#FF5A1F', 4.2, FOOT); world('#E8E2D8', .5); studio(side=-1); aim((5.2, -7.2, 3.1), (-.05, 0, .84), 75)
elif SHOT == 'macro':
    product(); cove('#C9C3B7', 4.2, FOOT); world('#DAD6CC', .3); studio(key=360); aim((2.0, -4.3, 2.3), (-.02, -.42, .6), 74, 11)
elif SHOT == 'open':
    g = ('right_cheek', 'right_screws', 'dial', 'dial_mark', 'amp', 'amp_tray', 'tray_screws'); product(shift={k: (150, 0, 0) for k in g}); cove('#C9C3B7', 4.6, FOOT); world('#DAD6CC', .45); studio(1.15, key=430, fill=130, look=(.6, 0, .8)); soft((5, -6, 4), (0, .2, .7), 2, 2, 120)
    aim((7.6, -6.9, 4.2), (.78, .02, .82), 70)
elif SHOT == 'exploded':
    product(ex=1); world('#E9E5DB', .5); cove('#D8D2C6', 14, -5.6, r=8, w=90); studio(2.1, key=430, fill=110, rim=170); aim((14.5, -20.5, 12.5), (-.1, .1, -.62), 112)
elif SHOT == 'night':
    product(); cove('#101013', 4.2, FOOT); world('#1A2030', .05); soft((-5, 3.4, 3.6), (0, 0, .9), 1, 4, 260, '#FF7A3C'); soft((5.5, 2, 3), (0, 0, .9), .8, 4, 160, '#6E8CFF'); soft((0, -5, 6), (0, 0, .8), 3, 2, 14); aim((-3.4, -8.2, 2.5), (.05, -.05, .9), 76)
elif SHOT == 'trio':
    for i, c in enumerate(('ink', 'paper', 'signal')): product(c, at=((i-1)*248, abs(i-1)*40, 0), yaw=math.radians(-14*(i-1)*-1))
    cove('#B9B4A9', 5.4, FOOT); world('#DAD6CC', .4); studio(1.5, key=330, fill=70); aim((0, -13.5, 3.8), (0, 0, .86), 62)
elif SHOT == 'plates':
    bed = mat('bed', '#1C1D20', .6, grain=.1); line = mat('grid', '#3A3C41', .7)
    for n, p in enumerate(J['plates']):
        cx, cy = ((n % 4)*2.9, -(n//4)*3.0) if n < 4 else ((n-4)*2.9+1.45, -3.0)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(cx+1.28, cy+1.28, -.03)); o = bpy.context.object; o.scale = (2.56, 2.56, .06); o.data.materials.append(bed)
        for g in range(1, 8):
            for ax in (0, 1):
                bpy.ops.mesh.primitive_cube_add(size=1, location=(cx+(g*.32 if ax == 0 else 1.28), cy+(1.28 if ax == 0 else g*.32), .0006)); q = bpy.context.object; q.scale = (.006, 2.5, .001) if ax == 0 else (2.5, .006, .001); q.data.materials.append(line)
        for key, nm, col in p['parts']:
            col = {'#f1eee6': '#F1EDE3', '#d3d4d0': '#CFCEC8', '#55595e': '#3A3D42', '#f05a22': '#FF5A1F'}.get(col, col)
            o = bpy.data.objects.new(key, mesh(key, J['plateMeshes'], 'plates.bin.gz')); bpy.context.collection.objects.link(o); o.location = (cx, cy, .002); o.data.materials.append(mat(key, col, .5, grain=.05)); smooth(o)
    cove('#C9C3B7', 16, -.06, r=6); world('#DAD6CC', .4); soft((-3, -9, 13), (5.4, 0, 0), 8, 6, 2600, '#FFF6EA'); soft((16, 4, 8), (5.4, 0, 0), 6, 6, 700, '#EAF1FF'); aim((5.7, -13.5, 13.2), (5.7, -.1, .25), 56)
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.render.threads_mode = 'AUTO'
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = float(os.environ.get('EXPO', EXPO))
sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
if SHOT in ('exploded', 'open'):
    from bpy_extras.object_utils import world_to_camera_view as wv
    an = {}
    for o in parts:
        c = sum((o.matrix_world @ Vector(v) for v in o.bound_box), Vector())/8; p = wv(sc, co, c); an[o.name] = [round(p.x, 4), round(1-p.y, 4)]
    json.dump(an, open(OUT+'.json', 'w'))
print('DONE', OUT)
