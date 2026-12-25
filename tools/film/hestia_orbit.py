"""HESTIA film shot: the soft-textile humanoid from tools/hestia_render.py (SHOT=hero: the cleaned model, the oak dock, the hero lights),
with the camera orbiting HESTIA on its dock, from the hero's front three-quarter view round towards the front, in Blender Cycles (Dec 25 2026).
Tigre Studio. Everything up to the hero camera is the page's render script: model, materials, sweep colour and the five lights.
Changed for the film (and said so in the page note):
  - the camera orbits on the hero's 58 mm lens from further away (DIST x the hero distance, same elevation angle), in a 16:9 frame;
  - the camera's lens shift (SHIFTX) puts HESTIA right of centre, so the film's top-left headline clears the figure. Nothing is shifted
    or mirrored in post (lesson 2026-12-25-film-no-post-shift);
  - the sweep is scaled up (SWEEP_XYZ) so its edges never enter the wider frame, and turns with the camera so it always backs the robot;
  - the world fill is raised from 0.14 to 0.2 (WORLD), so the backdrop behind the key does not fall to black;
  - the lights are hidden from the camera (the hero frame never saw them; a moving camera could).
usage: python3.11 tools/film/hestia_orbit.py OUTDIR
env FN (48) F0 F1 FILM_W FILM_H FILM_SPP (1280 720 24) ARC (degrees, -18) WORLD (0.2) DIST (1.62) SHIFTX (-0.27) LOOKZ (0.88) SWEEP_XYZ (2,1.4,1.6)"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE)); SRC = os.path.join(REPO, 'tools', 'hestia_render.py')
OUTD = sys.argv[1]; os.makedirs(OUTD, exist_ok=True)
FN = int(os.environ.get('FN', 48)); F0 = int(os.environ.get('F0', 0)); F1 = int(os.environ.get('F1', FN))
W = int(os.environ.get('FILM_W', 1280)); H = int(os.environ.get('FILM_H', 720)); SPP = int(os.environ.get('FILM_SPP', 24))
ARC = math.radians(float(os.environ.get('ARC', -18)))   # a slow move: under 0.4 degrees a frame, so make_film's neighbour blend never doubles an edge
os.chdir(REPO)
src = open(SRC).read(); head = src[:src.index("    if SHOT == 'hero':  cam((2.45, -2.95, 1.12)")]
sys.argv = ['x', 'hero', os.path.join(OUTD, 'x.png'), str(W), str(H), str(SPP)]
G = {'__name__': 'hestia_head', '__file__': SRC}; exec(compile(head, SRC, 'exec'), G)
bpy, Vector, sc = G['bpy'], G['Vector'], G['sc']
HERO = Vector((2.45, -2.95, 1.12))
co = G['cam'](tuple(HERO), (0.0, 0, 0.9), 58, (float(os.environ.get('SHIFTX', -0.27)), float(os.environ.get('SHIFTY', 0.0))))
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.cycles.samples = SPP
look = Vector((0.0, 0.0, float(os.environ.get('LOOKZ', .88))))
p0 = HERO - look; k = float(os.environ.get('DIST', 1.62))
R = math.hypot(p0.x, p0.y) * k; a0 = math.atan2(p0.y, p0.x); z = p0.z * k        # same elevation angle as the hero camera
sweep = bpy.data.objects['sweep']
sweep.scale = tuple(float(v) for v in os.environ.get('SWEEP_XYZ', '2,1.4,1.6').split(','))
sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = float(os.environ.get('WORLD', .2))   # hero 0.14: the 16:9 frame sees backdrop the key never reaches
for o in bpy.data.objects:
    if o.type == 'LIGHT': o.visible_camera = False
ease = lambda t: t * t * (3 - 2 * t)
for f in range(F0, F1):
    a = a0 + ARC * ease(f / max(1, FN - 1))
    sweep.rotation_euler.z = a - a0
    co.location = look + Vector((R * math.cos(a), R * math.sin(a), z))
    co.rotation_euler = (look - co.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUTD, 'x_%03d.png' % f); bpy.ops.render.render(write_still=True); print('FRAME', f, flush=True)
print('DONE')
