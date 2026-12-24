"""JV PATTERN STUDY film shot: the JV-TR01 cut kit, backing layers rising off the parts they support,
camera swinging across the mat. Rendered for the narrated film from the same geometry as the page's
kit render (tools/jv_cutkit_render.py: step-6 outlines at 1:1, each part at its spec thickness, EMBER).

Nothing new is invented: the scene is built by running jv_cutkit_render.py without its final render,
then only the camera and the lift of the four lifted parts (25, 29, 02, 09, with their T marks and labels)
are animated. At u=0 each lifted part rests on its backing; at u=1 it sits at the page render's lift.

Run:  FILM_FRAMES=48 FILM_SPP=10 python3 tools/film/jv_kit_stack.py /tmp/jvf/fr
      writes OUTDIR/x_000.png ... (1280 x 720)
"""
import os, sys, math
HERE = __file__.rsplit('/tools/', 1)[0]
OUTDIR = sys.argv[1] if len(sys.argv) > 1 else '/tmp/jvf/fr'
os.makedirs(OUTDIR, exist_ok=True)
N = int(os.environ.get('FILM_FRAMES', 48)); SPP = int(os.environ.get('FILM_SPP', 10))
W, H = int(os.environ.get('FILM_W', 1280)), int(os.environ.get('FILM_H', 720))
ARC = float(os.environ.get('FILM_ARC', 36))   # degrees the camera swings around the kit
ONLY = os.environ.get('FILM_ONLY')            # e.g. "0,24,47" to render a few test frames

src = open(HERE + '/tools/jv_cutkit_render.py', encoding='utf-8').read()
cut = src.rfind('sc.render.filepath = OUT')
assert cut > 0
os.environ.setdefault('JV_DIST', '1.75')
sys.argv = ['jv_cutkit_render.py', '/tmp/unused.png', str(SPP), '%dx%d' % (W, H)]
ns = {'__file__': HERE + '/tools/jv_cutkit_render.py', '__name__': 'jvkit'}
exec(compile(src[:cut], 'jv_cutkit_render.py', 'exec'), ns)

import bpy, mathutils
from shapely.geometry import Point
sc = bpy.context.scene; parts = ns['parts']; shift = ns['shift']; matob = ns['matob']
camob = ns['camob']; tgt = mathutils.Vector(ns['tgt'])
sc.cycles.max_bounces = 4
sc.cycles.use_adaptive_sampling = True

# backing top under each lifted part (the part rests here at u=0): 25 on foam 25F, 29 on 29R, 02 on 02L, 09 on 09R
BACK = {'25': '25F', '29': '29R', '02': '02L', '09': '09R'}
moves = {}  # object -> drop in metres at u=0
for nm, bk in BACK.items():
    lz = shift[nm][2]; top = parts[bk][2] + shift[bk][2] + 0.0002
    drop = lz - top
    pg = parts[nm][1]
    for ob in sc.objects:
        if ob is matob or ob.type not in ('MESH', 'FONT') or ob.hide_render:
            continue
        if ob.name == 'P' + nm or (ob.name == 'L' + nm and ob.location.z > 0.005):
            moves[ob] = drop
        elif ob.name.startswith('T') and ob.type == 'MESH':
            c = sum((mathutils.Vector(v) for v in ob.bound_box), mathutils.Vector()) / 8
            wc = ob.matrix_world @ c
            if pg.contains(Point(wc.x, wc.y)) and abs(wc.z - (lz + parts[nm][2])) < 0.002:
                moves[ob] = drop
base = {ob: ob.location.z for ob in moves}
print('MOVING', sorted(o.name for o in moves))

r0 = (camob.location - tgt)
rad = math.hypot(r0.x, r0.y); hz = r0.z; az0 = math.atan2(r0.y, r0.x)

def ease(u): return u * u * (3 - 2 * u)

frames = range(N) if not ONLY else [int(x) for x in ONLY.split(',')]
for i in frames:
    u = i / max(1, N - 1)
    s = ease(min(1.0, max(0.0, (u - 0.1) / 0.75)))       # layers rise over the middle of the shot
    for ob, dz in moves.items():
        ob.location.z = base[ob] - dz * (1 - s)
    az = az0 + math.radians(ARC * (ease(u) - 0.5))       # swing from left 3/4 to right 3/4
    el = 1.0 - 0.18 * ease(u)                             # and come down a little as the layers open
    camob.location = tgt + mathutils.Vector((rad * math.cos(az), rad * math.sin(az), hz * el))
    camob.rotation_euler = (tgt - camob.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = '%s/x_%03d.png' % (OUTDIR, i)
    bpy.ops.render.render(write_still=True)
    print('FRAME', i, flush=True)
