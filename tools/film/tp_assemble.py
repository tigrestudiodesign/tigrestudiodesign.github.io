"""TEXTILE PARK film shot: Space Ball 08 (lookout deck) going together on its vertical axis.
The scene is the page's exploded view (tools/textile_park_exploded.py: same frame lines, hole recipe, materials, sweep and lights),
built with a shorter explode for the 16:9 frame, then animated in reverse: the frame settles onto the floor, the deck rises into the
middle ring, the canopy drops onto the top ring, while the camera eases in and swings. Assembly guides are hidden (their length is fixed).
Usage: python3.11 tools/film/tp_assemble.py park.json OUTDIR
park.json = {"frame":[...], "balls":[...]} from #park-data in textile-park/index.html.
Env: FN frames (48), FSPP samples (10), FW/FH (1280x720), FONLY comma list of frame indices to render (tests).
"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
J, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
FN = int(os.environ.get('FN', 48)); SPP = int(os.environ.get('FSPP', 10))
W, H = int(os.environ.get('FW', 1280)), int(os.environ.get('FH', 720))
LIFT, DDECK, DCAN = 1.0, -1.6, 1.3
src = open(os.path.join(HERE, '..', 'textile_park_exploded.py')).read()
head = src[:src.index('bpy.ops.render.render(write_still=True)')]
sys.argv = ['x', J, '7', os.path.join(OUT, 'probe.png'), str(SPP), str(W), str(H), str(LIFT), str(DDECK), str(DCAN)]
g = {'__name__': 'tp'}
exec(compile(head, 'textile_park_exploded.py', 'exec'), g)
bpy, mathutils = g['bpy'], g['mathutils']
sc, co, cam = g['sc'], g['co'], g['c']
frame_objs = list(g['frc'].objects)
deck = bpy.data.objects['deck']; canopy = bpy.data.objects['canopy']
for o in bpy.data.objects:   # hide the dashed lacing guides
    if o.type == 'MESH' and o.data.materials and o.data.materials[0].name.startswith('guide'):
        o.hide_render = True
for o in bpy.data.objects:   # lights never show in the wider swing
    if o.type == 'LIGHT': o.visible_camera = False
sw = bpy.data.objects['sweep']; sw.scale.x = 3.0   # wider cove for the 16:9 lens (x only)
base = {o.name: o.location.z for o in frame_objs + [deck, canopy]}
def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def win(t, a, b): return ease((t - a) / (b - a))
def lerp(a, b, s): return a + (b - a) * s
# camera: (azimuth deg, distance, height, look z, lens) start -> end
C0 = (-29.0, 15.0, 9.8, 2.55, 40.0)
C1 = (-41.0, 12.2, 6.6, 1.55, 40.0)
cam.shift_y = float(os.environ.get('FSY', 0.07))
only = [int(x) for x in os.environ['FONLY'].split(',')] if os.environ.get('FONLY') else None
for i in range(FN):
    if only is not None and i not in only: continue
    t = i / (FN - 1)
    sf, sd, scn = win(t, 0.0, 0.70), win(t, 0.12, 0.82), win(t, 0.22, 0.95)
    for o in frame_objs: o.location.z = base[o.name] - LIFT * sf
    deck.location.z = base['deck'] - (LIFT + DDECK) * sd
    canopy.location.z = base['canopy'] - (LIFT + DCAN) * scn
    sc_ = ease(min(1.0, t / 0.95))
    az, dist, hz, lz, lens = [lerp(a, b, sc_) for a, b in zip(C0, C1)]
    a = math.radians(az)
    co.location = (dist * math.sin(-a), -dist * math.cos(a), hz)
    co.rotation_euler = (mathutils.Vector((0, 0, lz)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    cam.lens = lens
    sc.render.filepath = os.path.join(OUT, 'x_%03d.png' % i)
    bpy.ops.render.render(write_still=True)
    print('frame', i, flush=True)
print('done')
