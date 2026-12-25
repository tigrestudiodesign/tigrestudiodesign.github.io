"""HESTIA film shot: the soft-textile humanoid from tools/hestia_render.py (SHOT=hero: the cleaned model, the oak dock, the hero relight),
with the camera orbiting from the hero's front three-quarter round to its side and back three-quarter, in Blender Cycles (Dec 25 2026).
Tigre Studio. Everything up to the hero camera is the page's render script. Changed for the film: the camera orbits on a 34 mm lens, the sweep is
widened x4 and turns with the camera, the world fill is raised (0.14 -> 0.2) and the lights are hidden from the camera. The finished frames
were shifted 300 px right (left strip mirrored) so the head_top headline clears the figure.
usage: python3.11 tools/film/hestia_orbit.py OUTDIR      env FN (48) F0 F1 FILM_W FILM_H FILM_SPP (1280 720 12) ARC (degrees, 60) PAL (warm)"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE)); SRC = os.path.join(REPO, 'tools', 'hestia_render.py')
OUTD = sys.argv[1]; os.makedirs(OUTD, exist_ok=True)
FN = int(os.environ.get('FN', 48)); F0 = int(os.environ.get('F0', 0)); F1 = int(os.environ.get('F1', FN))
W = int(os.environ.get('FILM_W', 1280)); H = int(os.environ.get('FILM_H', 720)); SPP = int(os.environ.get('FILM_SPP', 12))
ARC = math.radians(float(os.environ.get('ARC', 60)))
os.chdir(REPO)
src = open(SRC).read(); head = src[:src.index("    if SHOT == 'hero':  cam((2.45, -2.95, 1.12)")]
sys.argv = ['x', 'hero', os.path.join(OUTD, 'x.png'), str(W), str(H), str(SPP)]
G = {'__name__': 'hestia_head', '__file__': SRC}; exec(compile(head, SRC, 'exec'), G)
bpy, Vector, sc = G['bpy'], G['Vector'], G['sc']
G['cam']((2.45, -2.95, 1.12), (0.0, 0, 0.9), float(os.environ.get('LENS', 34)))
co = sc.camera
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.cycles.samples = SPP
look = Vector((0.0, 0.0, float(os.environ.get('LOOKZ', .86))))
p0 = Vector((2.45, -2.95, 1.12)) - look; R = math.hypot(p0.x, p0.y) * float(os.environ.get('DIST', 1.08)); a0 = math.atan2(p0.y, p0.x); z = p0.z
sweep = bpy.data.objects['sweep']; sweep.scale.x = 4   # the page's 16 m sweep ends inside a 16:9 frame
sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = float(os.environ.get('WORLD', .2))   # the wider 16:9 frame sees sweep the key never reached
for o in bpy.data.objects:
    if o.type == 'LIGHT': o.visible_camera = False      # the hero frame never saw the lights; a moving camera does
ease = lambda t: t * t * (3 - 2 * t)
for f in range(F0, F1):
    a = a0 + ARC * ease(f / (FN - 1))
    sweep.rotation_euler.z = a - a0                            # the sweep turns with the camera so it always backs the robot
    co.location = look + Vector((R * math.cos(a), R * math.sin(a), z))
    co.rotation_euler = (look - co.location).to_track_quat('-Z', 'Y').to_euler()
    if co.data.dof.use_dof: co.data.dof.focus_distance = (look - co.location).length
    sc.render.filepath = os.path.join(OUTD, 'x_%03d.png' % f); bpy.ops.render.render(write_still=True); print('FRAME', f, flush=True)
print('DONE')
