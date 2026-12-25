"""SOFT SYSTEMS film shot, step 2: render the recorded SS01-B drop (tools/film/ss01_drape_film.py) in Blender Cycles (Dec 25 2026).
Builds the parts, dome, floor, lights and materials exactly as tools/ss01_drape_render.py (the page's hero render), then moves each
part to its recorded pose per frame while the camera eases a few degrees round the dome. Run in the folder with parts.json.
usage: python3.11 tools/film/ss01_drape_film_render.py FRAMES.json OUTDIR
env: R (2.8), LENS (30), F0 F1, FILM_W FILM_H FILM_SPP (1280 720 10), ARC (degrees of camera swing, 14), LOOKZ (look height x R, .8)"""
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(os.path.dirname(HERE), 'ss01_drape_render.py')
FR, OUTD = sys.argv[1], sys.argv[2]; os.makedirs(OUTD, exist_ok=True)
FRAMES = json.load(open(FR)); FN = len(FRAMES)
F0 = int(os.environ.get('F0', 0)); F1 = int(os.environ.get('F1', FN))
W = int(os.environ.get('FILM_W', 1280)); H = int(os.environ.get('FILM_H', 720)); SPP = int(os.environ.get('FILM_SPP', 10))
R = float(os.environ.get('R', 2.8)); LENS = os.environ.get('LENS', '30'); ARC = math.radians(float(os.environ.get('ARC', 14)))
LOOKZ = float(os.environ.get('LOOKZ', .8))
first = os.path.join(OUTD, '_pose0.json'); json.dump(FRAMES[0], open(first, 'w'))
src = open(SRC).read(); head = src[:src.index("sc.render.engine='CYCLES'")]
for a, b in (("for q,s in zip(P,Q):", "for _k,(q,s) in enumerate(zip(P,Q)):"), ("bpy.data.objects.new(q['t'],me)", "bpy.data.objects.new('P%03d'%_k,me)")):
    assert a in head; head = head.replace(a, b)
sys.argv = ['x', first, os.path.join(OUTD, 'x.png'), str(SPP), str(W), str(H), os.environ.get('EXPO', '0'), str(R), LENS]
G = {'__name__': 'ss01_head', '__file__': SRC}; exec(compile(head, SRC, 'exec'), G)
bpy, mathutils = G['bpy'], G['mathutils']; sc, co, cam = G['sc'], G['co'], G['c']
for o in bpy.data.objects:
    if o.name.startswith('Plane'): o.scale = (40, 40, 1)        # the page's 6 m floor ends in frame at a 16:9 lens
objs = [bpy.data.objects['P%03d' % k] for k in range(len(FRAMES[0]))]
base = co.location.copy(); look = mathutils.Vector((-.05, 0, R*LOOKZ)); rad = math.hypot(base.x, base.y); a0 = math.atan2(base.y, base.x)
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.resolution_x = W; sc.render.resolution_y = H; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = float(os.environ.get('EXPO', 0))
ease = lambda t: t*t*(3-2*t)
for f in range(F0, F1):
    for o, s in zip(objs, FRAMES[f]):
        o.location = s['p']; x, y, z, w = s['q']; o.rotation_quaternion = (w, x, y, z)
    t = ease(f/(FN-1)); a = a0 - ARC/2 + ARC*t
    co.location = (rad*math.cos(a), rad*math.sin(a), base.z); co.rotation_euler = (look-co.location).to_track_quat('-Z', 'Y').to_euler()
    cam.dof.focus_distance = (co.location-mathutils.Vector((0, 0, R*.6))).length
    sc.render.filepath = os.path.join(OUTD, 'x_%03d.png' % f); bpy.ops.render.render(write_still=True); print('FRAME', f, flush=True)
print('DONE')
