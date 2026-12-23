"""TIGRE RT-02 · renders from the CAD solids (Dec 2026). Tigre Studio. Same studio as rt01_render.py, plus posed joints (rig in model.json).
usage: python3.11 tools/rt02_render.py <hero|copy|console|hands|stack|exploded|trio|plates> <out.png> [W H spp]"""
import sys, os, json, gzip, math
import bpy, bmesh, numpy as np
from mathutils import Vector, Matrix
SHOT, OUT = sys.argv[1:3]; W, H, SPP = [int(v) for v in (sys.argv[3:6] or (1920, 1200, 48))]
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'rt-02', 'data'); S = .01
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
for k, v in dict(cheek='base shoulder_turret servo_housing gripper_palm pen_hand scoop_hand eye_housing console twin_turret twin_link twin_hand twin_sensor_cover white_mission_block', hot='click_key drive_disc shoulder_disc gear_guard big_key_record big_key_play thumb_knob twin_finger mission_block perch_cover').items():
    for m in v.split(): ROLE[m] = k
def mats(cw):
    c = CW[cw]; R = {k: mat(k+cw, c[k], .46 if k != 'hot' else .4, grain=.05, coat=.1 if k == 'hot' else 0) for k in c}; st = mat('steel', '#B9BEC5', .28, 1)
    X = dict(micro_servo=mat('servo', '#2F64A8', .3, coat=.3), light_micro_servo=mat('servo2', '#3F82CC', .3, coat=.3), controller_with_plug_in_shield=mat('pcb', '#1F6F78', .38, coat=.4), joint_sensor=mat('pcbk', '#1B1D21', .4, coat=.4), stop_button=mat('red', '#D0201F', .3, coat=.5),
      light_module=mat('lamp', '#E02A1A', .3, coat=.3), pupils=mat('pupil', '#101114', .18, coat=.8), soft_driven_finger=mat('tpu', '#8A9098', .7), one_arm_servo_horn=mat('horn', '#F4F2EC', .4))
    X['standard_servo'] = mat('servo3', '#1B1D21', .35, coat=.3); X['large_servo_horn'] = X['one_arm_servo_horn']; X['steel_weight_strips'] = st; X['soft_free_finger'] = X['soft_driven_finger']; X['two_arm_servo_horn'] = X['one_arm_servo_horn']; X['push_button_module'] = X['folded_switch_board'] = X['joint_sensor']
    if cw != 'paper': X['mission_block'] = mat('blk', '#FF5A1F', .4)
    return lambda k: X.get(k) or (st if 'screw' in k or 'nut' in k or 'bolt' in k or k == 'folded_switch_lever' else R[ROLE.get(k, 'dark')])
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
RIG = {j['id']: j for j in J['rig']['joints']}; LINK = J['rig']['link']; REST = {k: j['at'] for k, j in RIG.items()}
def rig(pose):
    out = {}
    def M(k):
        if k in out: return out[k]
        j = RIG[k]; src = j.get('of', k); d = math.radians(pose.get(src, REST[src])-j['at']); o = Vector(j['o']); L = Matrix.Translation(o) @ Matrix.Rotation(d, 4, Vector(j['ax'])) @ Matrix.Translation(-o); out[k] = (M(j['p']) @ L) if j['p'] else L; return out[k]
    for k in RIG: M(k)
    return out
def both(turn, s, e, w, o): return dict(turn=turn, shoulder=s, elbow=e, wrist=w, open=o, t_turn=turn, t_shoulder=s, t_elbow=e, t_wrist=w, t_open=o)
PICK = both(-25, -44.6, -68.5, -54, -14.5)   # the pose that holds block one where it stands
def product(cw='paper', at=(0, 0, 0), yaw=0, ex=0, only=None, pose=None, hold=False, put=None):
    Mt = mats(cw); R = Matrix.Translation(Vector(at)*S) @ Matrix.Rotation(yaw, 4, 'Z'); G = rig(pose or {}); H = G['wrist'] @ rig(PICK)['wrist'].inverted()
    for b in J['bodies']:
        if only and not only(b['b']): continue
        me = mesh(b['m'], J['meshes'], 'model.bin.gz'); o = bpy.data.objects.new(b['b'], me if cw == 'paper' else me.copy()); bpy.context.collection.objects.link(o)
        m = Matrix((b['x'], b['y'], b['z'])).transposed().to_4x4(); m.translation = Vector(b['o'])+Vector(EX.get(b['b'], [0, 0, 0]))*ex
        if b['b'] in LINK: m = G[LINK[b['b']]] @ m
        if hold and b['b'] == 'block_one': m = H @ m
        if put and b['b'] in put: m = Matrix.Translation(Vector(put[b['b']])) @ Matrix.Rotation(math.radians(put[b['b']][3] if len(put[b['b']]) > 3 else 0), 4, 'Z') if len(put[b['b']]) == 3 else Matrix.Translation(Vector(put[b['b']][:3])) @ Matrix.Rotation(math.radians(put[b['b']][3]), 4, 'Z')
        m.translation = m.translation*S; o.matrix_world = R @ m; o.data.materials.clear(); o.data.materials.append(Mt(b['m'])); smooth(o); parts.append(o)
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
ARM = lambda b: not b.startswith(('twin.', 'pen_', 'scoop', 'soft_', 'keys[3', 'keys[4', 'keys[5', 'key_screws[3', 'key_screws[4', 'key_screws[5', 'block'))
TWIN = lambda b: b.startswith('twin.'); BLK = lambda b: b.startswith('block'); C = (-1.75, 0, 1.0)
P1 = both(-18, 12, -52, -62, -14.5)
if SHOT == 'hero':
    product(pose=P1, hold=True, only=lambda b: ARM(b) or TWIN(b) or BLK(b)); cove('#D6D0C4', 5); world('#E4E0D6', .5); studio(1.9, key=330, fill=80, rim=150, look=C); aim((2.6, -13.4, 4.0), (-1.75, 0, 1.62), 70)
elif SHOT == 'copy':
    p = both(0, 26, -48, -58, -30); product(pose=p, only=lambda b: ARM(b) or TWIN(b)); cove('#FF5A1F', 5); world('#E8E2D8', .5); studio(1.9, key=330, fill=80, rim=150, look=C); aim((-1.6, -15, 2.3), (-1.72, 0, 1.18), 88)
elif SHOT == 'console':
    product(pose=both(10, 18, -58, -48, -26), only=TWIN); cove('#C9C3B7', 6); world('#DAD6CC', .4); studio(1.3, key=300, look=(-3.3, 0, .8)); aim((-5.7, -5.9, 4.6), (-3.05, .1, 1.0), 58, 12)
elif SHOT == 'hands':
    product(pose=both(0, 20, -60, -45, -30), only=lambda b: not ARM(b) and not TWIN(b) and not BLK(b)); cove('#C9C3B7', 6); world('#DAD6CC', .4); studio(1.1, key=420, fill=100, look=(-3.15, 1.5, .5)); aim((-1.7, -4.6, 2.5), (-3.12, 1.5, .4), 78)
elif SHOT == 'stack':
    product(pose=both(30, -18.8, -65.3, -68.4, -32), only=lambda b: ARM(b) or BLK(b), put={'block_three': (119.3, 53.3, 0, 30), 'block_two': (119.3, 53.3, 26, 33), 'block_one': (100, -62, 0, -12)}); cove('#0B2C8C', 5.5); world('#C9D2EA', .55); studio(1.2, key=480, look=(.6, 0, .9)); aim((6.4, -5.6, 2.9), (.5, .12, .98), 62)
elif SHOT == 'exploded':
    product(ex=1); world('#E9E5DB', .5); cove('#D8D2C6', 16, -4, r=8, w=90); studio(2.6, key=420, fill=110, rim=170, look=(-1.5, 0, 2)); aim((8.5, -27, 9.5), (-1.7, .3, 2.1), 100)
elif SHOT == 'trio':
    for i, c in enumerate(('ink', 'paper', 'signal')): product(c, at=((i-1)*265-10, abs(i-1)*30, 0), pose=both(-60+i*18, 24-6*i, -58, -50, -26), only=ARM)
    cove('#B9B4A9', 6); world('#DAD6CC', .45); studio(1.6, key=360, fill=80); aim((.5, -14.5, 3.9), (.35, 0, 1.12), 68)
elif SHOT == 'plates':
    bed = mat('bed', '#1C1D20', .6, grain=.1); line = mat('grid', '#3A3C41', .7)
    for n, p in enumerate(J['plates']):
        cx, cy = (n % 3)*2.9, -(n//3)*3.0
        bpy.ops.mesh.primitive_cube_add(size=1, location=(cx+1.28, cy+1.28, -.03)); o = bpy.context.object; o.scale = (2.56, 2.56, .06); o.data.materials.append(bed)
        for g in range(1, 8):
            for ax in (0, 1):
                bpy.ops.mesh.primitive_cube_add(size=1, location=(cx+(g*.32 if ax == 0 else 1.28), cy+(1.28 if ax == 0 else g*.32), .0006)); q = bpy.context.object; q.scale = (.006, 2.5, .001) if ax == 0 else (2.5, .006, .001); q.data.materials.append(line)
        for key, nm, col in p['parts']:
            col = {'#ece6d8': '#F1EDE3', '#656a72': '#3A3D42', '#ff5a1f': '#FF5A1F'}.get(col, col)
            o = bpy.data.objects.new(key, mesh(key, J['plateMeshes'], 'plates.bin.gz')); bpy.context.collection.objects.link(o); o.location = (cx, cy, .002); o.data.materials.append(mat(key, col, .5, grain=.05)); smooth(o)
    cove('#C9C3B7', 16, -.06, r=6); world('#DAD6CC', .4); soft((-3, -9, 13), (4.2, 0, 0), 8, 6, 2600, '#FFF6EA'); soft((16, 4, 8), (4.2, 0, 0), 6, 6, 700, '#EAF1FF'); aim((4.2, -12.5, 12), (4.2, -.25, .1), 62)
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
