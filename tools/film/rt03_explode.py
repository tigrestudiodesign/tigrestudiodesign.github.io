"""RT-03 film shot: the 82 CAD parts pulling apart on the page's own exploded-view offsets (Dec 24 2026). Tigre Studio.
Reuses the materials, lights, rig and model loader of tools/rt03_render.py (rt-03/data, packed from the CAD). Paper colourway.
The deck starts closed on the floor near the hero framing; as it opens it rises so the lowest part (the floor and feet) clears
the cove, and the camera eases from the hero 3/4 toward the page's exploded view.
usage: /usr/bin/python3.11 tools/film/rt03_explode.py OUTDIR
env: FN frames (48), F0 F1 frame range to render, FILM_W FILM_H FILM_SPP (1280 720 10)."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(os.path.dirname(HERE), 'rt03_render.py')
OUTD = sys.argv[1]; os.makedirs(OUTD, exist_ok=True)
FN = int(os.environ.get('FN', 48)); F0 = int(os.environ.get('F0', 0)); F1 = int(os.environ.get('F1', FN))
W = int(os.environ.get('FILM_W', 1280)); H = int(os.environ.get('FILM_H', 720)); SPP = int(os.environ.get('FILM_SPP', 10))
src = open(SRC).read(); head = src[:src.index("P = dict(ring=22)")]
sys.argv = ['x', 'film', os.path.join(OUTD, 'x.png'), str(W), str(H), str(SPP)]
G = {'__name__': 'rt03_head', '__file__': SRC}; exec(compile(head, SRC, 'exec'), G)
bpy, Vector, Matrix = G['bpy'], G['Vector'], G['Matrix']
S, EX, J, parts = G['S'], G['EX'], G['J'], G['parts']
G['product']('paper', ex=0, pose=dict(ring=22), look=-1)
base = {}
for o in parts:
    nm = o.name.split('.')[0]
    base[o.name] = (o.matrix_world.copy(), Vector(EX.get(nm, [0, 0, 0])) * S)
LOW = -min(v[2] for v in EX.values() if isinstance(v, list)) * S + .05      # lift that keeps the floor and feet off the cove
G['cove']('#D8D2C6', 14, 0, r=8, w=120); G['world']('#E9E5DB', .5)
G['studio'](1.9, key=420, fill=110, rim=170, look=(0, 0, .6))
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = float(os.environ.get('EXPO', 0))
sc.render.image_settings.file_format = 'PNG'
ease = lambda t: t * t * (3 - 2 * t)
f = lambda k, d: float(os.environ.get(k, d))
H_LOOK, H_REL, H_LENS = Vector((f('HLX', .1), 0, f('HLZ', .95))), Vector((f('HRX', -3.2), f('HRY', -8.4), f('HRZ', 3.4))), f('HLENS', 58)
X_LOOK, X_REL, X_LENS = Vector((f('XLX', .4), -.42, f('XLZ', .9))), Vector((6.35, -14.0, 5.2)), f('XLENS', 66)
for fr in range(F0, F1):
    t = fr / (FN - 1); e = ease(min(1, max(0, (t - .1) / .78)))                   # hold closed a beat, open, hold
    lift = LOW * e
    for o in parts:
        m, off = base[o.name]; mm = m.copy(); mm.translation = m.translation + off * e + Vector((0, 0, lift)); o.matrix_world = mm
    c = ease(min(1, t / .92))
    look = H_LOOK.lerp(X_LOOK + Vector((0, 0, LOW)), c); rel = H_REL.lerp(X_REL, c); lens = H_LENS + (X_LENS - H_LENS) * c
    G['aim'](tuple(look + rel), tuple(look), lens)
    sc.render.filepath = os.path.join(OUTD, 'x_%03d.png' % fr); bpy.ops.render.render(write_still=True); print('FRAME', fr, flush=True)
print('DONE')
