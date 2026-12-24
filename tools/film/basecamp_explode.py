"""BASECAMP BC-01 film shot: the radio coming apart front to back on the page's exploded-view axes, camera easing
from the hero 3/4 to the exploded-view camera. Rendered for the narrated film from the same CAD solids, materials
and light as the page's renders (tools/basecamp_cad_render.py on the 3D Builds assembly 'BASECAMP BC-01 radio',
per-body STLs from the CLI's --fine --built export split by tools/tg3_built_parts.py).

Nothing new is invented: the scene is built by running basecamp_cad_render.py (SHOT=exploded) without its final
render, then only the explode distance (0 = assembled, 1 = the page's exploded offsets), the lantern glow that rides
with the lantern, and the camera (hero -> exploded) are animated.

Run:  FILM_FRAMES=48 FILM_SPP=10 python3.11 tools/film/basecamp_explode.py STL_DIR OUTDIR
      writes OUTDIR/x_000.png ... (1280 x 720); FILM_ONLY="0,47" renders a few test frames.
"""
import os, sys, math
HERE = __file__.rsplit('/tools/', 1)[0]
D, OUTDIR = sys.argv[1], sys.argv[2]
os.makedirs(OUTDIR, exist_ok=True)
N = int(os.environ.get('FILM_FRAMES', 48)); SPP = int(os.environ.get('FILM_SPP', 10))
W, H = int(os.environ.get('FILM_W', 1280)), int(os.environ.get('FILM_H', 720))
ONLY = os.environ.get('FILM_ONLY')

src = open(HERE + '/tools/basecamp_cad_render.py', encoding='utf-8').read()
cut = src.find('sc.render.filepath = os.path.abspath(OUT)')
assert cut > 0
sys.argv = ['basecamp_cad_render.py', D, 'exploded', '/tmp/bc_unused.png', str(W), str(H), str(SPP)]
ns = {'__file__': HERE + '/tools/basecamp_cad_render.py', '__name__': 'bc01'}
exec(compile(src[:cut], 'basecamp_cad_render.py', 'exec'), ns)

import bpy
from mathutils import Vector
sc = bpy.context.scene; parts = ns['parts']; GROUP = ns['GROUP']; OFF = ns['OFF']; SUB = ns['SUB']; co = ns['co']; cam = ns['cam']
MM = ns['MM']; lo = ns['lo']
sc.cycles.max_bounces = 4; sc.cycles.transmission_bounces = 4
cam.dof.use_dof = False
# the 16:9 swing sees past the cove's ends: widen the cove 30x (mesh x only, so the grid keeps its 20 mm pitch)
for v in ns['cy'].data.vertices:
    v.co.x *= 30
    if v.co.z > 1: v.co.z = 4.0
# the wide swing sees the key softbox itself: keep every light out of the camera (lighting unchanged)
for o in sc.objects:
    if o.type == 'LIGHT': o.visible_camera = False
off = {}
for o in parts:
    d = (Vector(OFF[GROUP[o.name]]) + Vector(SUB.get(o.name, (0, 0, 0)))) * MM
    off[o] = (o.location - d, d)                      # (assembled location, full explode offset)
L_lz0, L_dz = lo.location.z - .07, .07                # the lantern glow rides with the lantern (group 11, +70 mm)

# hero camera (page hero) -> exploded camera (page FIG), lenses scaled for the 16:9 frame
k = float(os.environ.get('FILM_ZOOM', '0.50'))
L0, T0, F0 = Vector((.40, -.64, .27)), Vector((.006, 0, .088)), 85 * k
L1, T1, F1 = Vector((.86, -.42, .44)), Vector((-.005, -.02, .095)), 70 * float(os.environ.get('FILM_ZOOM1', '0.47'))
SX = float(os.environ.get('FILM_SHIFTX', '0')); SY = float(os.environ.get('FILM_SHIFTY', '0.036'))

def ease(u): return u * u * (3 - 2 * u)

frames = range(N) if not ONLY else [int(x) for x in ONLY.split(',')]
for i in frames:
    u = i / max(1, N - 1)
    s = ease(min(1.0, max(0.0, (u - 0.12) / 0.76)))   # parts move over the middle of the shot
    c = ease(min(1.0, u / 0.85))                       # camera arrives just before the end and holds
    for o, (a, d) in off.items(): o.location = a + d * s
    lo.location.z = L_lz0 + L_dz * s
    tg = T0.lerp(T1, c); co.location = L0.lerp(L1, c); cam.lens = F0 + (F1 - F0) * c
    cam.shift_x = SX * c; cam.shift_y = SY
    co.rotation_euler = (tg - co.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = '%s/x_%03d.png' % (OUTDIR, i)
    bpy.ops.render.render(write_still=True)
    print('FRAME', i, flush=True)
