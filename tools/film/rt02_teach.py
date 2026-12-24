"""RT-02 film shot: teach it by hand (Dec 24 2026). Tigre Studio.
Reuses the materials, rig, studio and model loader of tools/rt02_render.py (rt-02/data, packed from the CAD). Paper colourway, hero set.
Both arms move together on the page's own rig (the twin and the big arm share every joint angle, as on the page): from a raised
start the big arm reaches down, closes the orange finger on block one where it stands (the render script's PICK pose), and lifts it
into the hero pose. The camera swings a little around the hero view.
usage: /usr/bin/python3.11 tools/film/rt02_teach.py OUTDIR
env: FN frames (48), F0 F1 frame range, FILM_W FILM_H FILM_SPP (1280 720 10), SWING degrees (14)."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(os.path.dirname(HERE), 'rt02_render.py')
OUTD = sys.argv[1]; os.makedirs(OUTD, exist_ok=True)
FN = int(os.environ.get('FN', 48)); F0 = int(os.environ.get('F0', 0)); F1 = int(os.environ.get('F1', FN))
W = int(os.environ.get('FILM_W', 1280)); H = int(os.environ.get('FILM_H', 720)); SPP = int(os.environ.get('FILM_SPP', 10))
src = open(SRC).read(); head = src[:src.index("if SHOT == 'hero':")]
sys.argv = ['x', 'film', os.path.join(OUTD, 'x.png'), str(W), str(H), str(SPP)]
G = {'__name__': 'rt02_head', '__file__': SRC}; exec(compile(head, SRC, 'exec'), G)
bpy, Vector, Matrix = G['bpy'], G['Vector'], G['Matrix']
J, S, LINK, rig, both, PICK, P1 = G['J'], G['S'], G['LINK'], G['rig'], G['both'], G['PICK'], G['P1']
ARM, TWIN, BLK, C = G['ARM'], G['TWIN'], G['BLK'], G['C']
ONLY = lambda b: ARM(b) or TWIN(b) or BLK(b)
G['product'](pose=P1, hold=True, only=ONLY)
bodies = [b for b in J['bodies'] if ONLY(b['b'])]; objs = G['parts']; assert len(bodies) == len(objs)
REST = {}
for b in bodies:
    m = Matrix((b['x'], b['y'], b['z'])).transposed().to_4x4(); m.translation = Vector(b['o']); REST[b['b']] = m
WPICK_INV = rig(PICK)['wrist'].inverted()
def place(pose, hold):
    Gm = rig(pose); Hm = Gm['wrist'] @ WPICK_INV
    for b, o in zip(bodies, objs):
        m = REST[b['b']].copy()
        if b['b'] in LINK: m = Gm[LINK[b['b']]] @ m
        if hold and b['b'] == 'block_one': m = Hm @ m
        m.translation = m.translation * S; o.matrix_world = m
G['cove']('#D6D0C4', 5); G['world']('#E4E0D6', .5); G['studio'](1.9, key=330, fill=80, rim=150, look=C)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = float(os.environ.get('EXPO', 0))
sc.render.image_settings.file_format = 'PNG'
ease = lambda t: t * t * (3 - 2 * t)
K = ('turn', 'shoulder', 'elbow', 'wrist', 'open')
A = dict(turn=-6, shoulder=12, elbow=-52, wrist=-34, open=-34)           # raised, finger open
B = dict(zip(K, (PICK[k] for k in K))); B['open'] = -34                  # over block one, open
Cc = dict(zip(K, (PICK[k] for k in K)))                                  # finger closed on the block
D = dict(zip(K, (P1[k] for k in K)))                                     # the hero pose, block held
def lerp(p, q, u): return {k: p[k] + (q[k] - p[k]) * u for k in K}
def pose_at(t):
    if t < .08: return A, False
    if t < .42: return lerp(A, B, ease((t - .08) / .34)), False
    if t < .54: return lerp(B, Cc, ease((t - .42) / .12)), False
    if t < .92: return lerp(Cc, D, ease((t - .54) / .38)), True
    return D, True
LOOK = Vector((-1.75, 0, float(os.environ.get('LZ', 1.62)))); REL = Vector((2.6, -13.4, 4.0)) - LOOK; SW = math.radians(float(os.environ.get('SWING', 14)))
LENS = float(os.environ.get('FLENS', 64))
for fr in range(F0, F1):
    t = fr / (FN - 1); p, hold = pose_at(t); place(both(*(p[k] for k in K)), hold)
    a = SW * (ease(t) - .5) * -1; rel = Matrix.Rotation(a, 3, 'Z') @ REL
    G['aim'](tuple(LOOK + rel), tuple(LOOK), LENS)
    sc.render.filepath = os.path.join(OUTD, 'x_%03d.png' % fr); bpy.ops.render.render(write_still=True); print('FRAME', fr, flush=True)
print('DONE')
