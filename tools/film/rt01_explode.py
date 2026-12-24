"""RT-01 film shot: the 119 CAD parts pulling apart on the page's own exploded-view axes (Dec 24 2026). Tigre Studio.
Reuses the materials, lights and model loader of tools/rt01_render.py (rt-01/data, packed from the CAD). Paper colourway.
The product starts on the floor in the hero framing; as it opens it rises so the lowest part (the hatch latches) clears the floor,
and the camera eases back from the hero view toward the exploded view.
usage: /usr/bin/python3.11 tools/film/rt01_explode.py OUTDIR
env: FN frames (48), F0 F1 frame range to render, FILM_W FILM_H FILM_SPP (1280 720 10)."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(os.path.dirname(HERE), 'rt01_render.py')
OUTD = sys.argv[1]; os.makedirs(OUTD, exist_ok=True)
FN = int(os.environ.get('FN', 48)); F0 = int(os.environ.get('F0', 0)); F1 = int(os.environ.get('F1', FN))
W = int(os.environ.get('FILM_W', 1280)); H = int(os.environ.get('FILM_H', 720)); SPP = int(os.environ.get('FILM_SPP', 10))
src = open(SRC).read(); head = src[:src.index("if SHOT == 'hero':")]
sys.argv = ['x', 'film', os.path.join(OUTD, 'x.png'), str(W), str(H), str(SPP)]
G = {'__name__': 'rt01_head', '__file__': SRC}; exec(compile(head, SRC, 'exec'), G)
bpy, Vector, Matrix = G['bpy'], G['Vector'], G['Matrix']
S, EX, J, parts = G['S'], G['EX'], G['J'], G['parts']
G['GLOW'] = 1.1
G['product']('paper', ex=0)
base = {}
for o in parts:
    b = next(x for x in J['bodies'] if x['b'] == o.name.split('.')[0])
    e = EX.get(b['b'], EX.get(b['m'], [0, 0, 0])); base[o.name] = (o.matrix_world.copy(), Vector(e) * S)
LOW = -min(v[2] for k, v in EX.items() if isinstance(v, list)) * S + .04          # lift that keeps the latches off the floor
G['cove']('#D8D2C6', 14, G['FOOT'], r=8, w=90); G['world']('#E9E5DB', .5)
G['studio'](2.1, key=430, fill=110, rim=170, look=(0, 0, 1.6))
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = float(os.environ.get('EXPO', 0))
sc.render.image_settings.file_format = 'PNG'
ease = lambda t: t * t * (3 - 2 * t)
H_LOOK, H_REL, H_LENS = Vector((.1, -.05, 1.18)), Vector((5.5, -7.55, 2.82)), 56.0      # hero view (a touch wider for 16:9)
X_LOOK, X_REL, X_LENS = Vector((-.3, .1, .75)), Vector((14.6, -20.6, 13.1)), 64.0   # exploded view (rt01_render 'exploded')
for f in range(F0, F1):
    t = f / (FN - 1); e = ease(min(1, max(0, (t - .08) / .8)))                        # hold closed a beat, then open, then hold
    lift = LOW * e
    for o in parts:
        m, off = base[o.name]; mm = m.copy(); mm.translation = m.translation + off * e + Vector((0, 0, lift)); o.matrix_world = mm
    c = ease(min(1, t / .92))
    look = H_LOOK.lerp(X_LOOK + Vector((0, 0, LOW)), c); rel = H_REL.lerp(X_REL, c); lens = H_LENS + (X_LENS - H_LENS) * c
    G['aim'](tuple(look + rel), tuple(look), lens)
    sc.render.filepath = os.path.join(OUTD, 'x_%03d.png' % f); bpy.ops.render.render(write_still=True); print('FRAME', f, flush=True)
print('DONE')
