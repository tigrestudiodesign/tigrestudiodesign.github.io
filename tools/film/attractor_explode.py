"""ATTRACTOR S-01 film shot: the desk speaker coming apart along its one Z axis, camera pulling back from the
hero 3/4 to the exploded-view camera. Rendered for the narrated film from the same geometry, materials and
light as the page's renders (tools/attractor_speaker_launch.py on the 3D Builds CAD assembly, artifact 94270435,
per-part STLs from the CLI's --built --fine export).

Nothing new is invented: the scene is built by running attractor_speaker_launch.py (SHOT=explode) without its
final render, then only the explode distance (0 = assembled, 1 = the page's FIG S1 offsets) and the camera
(hero camera -> exploded camera) are animated.

Run:  FILM_FRAMES=60 FILM_SPP=10 python3.11 tools/film/attractor_explode.py STL_DIR OUTDIR
      writes OUTDIR/x_000.png ... (1280 x 720); FILM_ONLY="0,59" renders a few test frames.
"""
import os, sys, math
HERE = __file__.rsplit('/tools/', 1)[0]
D, OUTDIR = sys.argv[1], sys.argv[2]
os.makedirs(OUTDIR, exist_ok=True)
N = int(os.environ.get('FILM_FRAMES', 60)); SPP = int(os.environ.get('FILM_SPP', 10))
W, H = int(os.environ.get('FILM_W', 1280)), int(os.environ.get('FILM_H', 720))
ONLY = os.environ.get('FILM_ONLY')

src = open(HERE + '/tools/attractor_speaker_launch.py', encoding='utf-8').read()
cut = src.find('sc.render.filepath = OUT')
assert cut > 0
sys.argv = ['attractor_speaker_launch.py', D, 'explode', '/tmp/unused.png', str(W), str(H), str(SPP)]
ns = {'__file__': HERE + '/tools/attractor_speaker_launch.py', '__name__': 's01'}
exec(compile(src[:cut], 'attractor_speaker_launch.py', 'exec'), ns)

import bpy
from mathutils import Vector
sc = bpy.context.scene; objs = ns['objs']; EXP = ns['EXP']; SIDE = ns['SIDE']; co = ns['co']; cam = ns['cam']
sc.cycles.max_bounces = 4
off = {}
for n, l in objs.items():
    o3 = Vector((*SIDE.get(n, (0, 0)), EXP[n] * .001))
    for o in l: off[o] = (o.location - o3, o3)        # (assembled location, full explode offset)

# hero camera (page hero) -> exploded camera (page FIG S1)
L0, T0, F0 = Vector((.20, -.46, .29)) * 1.25, Vector((-.004, 0, .036)), 82
L1, T1, F1 = Vector((.62, -1.22, .74)), Vector((.004, 0, .205)), float(os.environ.get("F1", 50))

def ease(u): return u * u * (3 - 2 * u)

frames = range(N) if not ONLY else [int(x) for x in ONLY.split(',')]
for i in frames:
    u = i / max(1, N - 1)
    s = ease(min(1.0, max(0.0, (u - 0.12) / 0.76)))   # parts lift over the middle of the shot
    c = ease(min(1.0, u / 0.85))                       # camera arrives just before the end and holds
    for o, (a, o3) in off.items(): o.location = a + o3 * s
    tg = T0.lerp(T1, c); co.location = L0.lerp(L1, c); cam.lens = F0 + (F1 - F0) * c
    co.rotation_euler = (tg - co.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = '%s/x_%03d.png' % (OUTDIR, i)
    bpy.ops.render.render(write_still=True)
    print('FRAME', i, flush=True)
