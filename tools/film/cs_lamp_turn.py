"""CITY SHELLS film shot: the page's hero pendant (Milan shell, swept street ribs, LED collar) turning slowly on its cord, in Blender
Cycles (Dec 25 2026). Tigre Studio. Builds the lamp, room and lights exactly as tools/cityshells_hero_lamp.py (everything before its
camera), then turns the lamp group about its cord from the hero angle while a fixed camera, a touch wider for 16:9, watches from
slightly below the shade edge, so the underside the page warns about stays out of view.
usage: python3.11 tools/film/cs_lamp_turn.py OUTDIR      env FN (48) F0 F1 FILM_W FILM_H FILM_SPP (1280 720 16) TURN (degrees, 70) SLUG (milan)"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE)); SRC = os.path.join(REPO, 'tools', 'cityshells_hero_lamp.py')
OUTD = sys.argv[1]; os.makedirs(OUTD, exist_ok=True)
FN = int(os.environ.get('FN', 48)); F0 = int(os.environ.get('F0', 0)); F1 = int(os.environ.get('F1', FN))
W = int(os.environ.get('FILM_W', 1280)); H = int(os.environ.get('FILM_H', 720)); SPP = int(os.environ.get('FILM_SPP', 16))
TURN = math.radians(float(os.environ.get('TURN', 70)))
os.chdir(REPO)
src = open(SRC).read(); head = src[:src.index("cam = bpy.data.cameras.new('cam'); cam.lens = 56")]
sys.argv = ['x', os.path.join(OUTD, 'x.png'), os.environ.get('SLUG', 'milan'), str(W), str(H), str(SPP)]
G = {'__name__': 'cs_head', '__file__': SRC}; exec(compile(head, SRC, 'exec'), G)
bpy, Vector, math_ = G['bpy'], G['Vector'], math
sc, root, LAMP_Z = G['sc'], G['root'], G['LAMP_Z']
sc.cycles.max_bounces = 6; sc.cycles.transmission_bounces = 6
cam = bpy.data.cameras.new('cam'); cam.lens = float(os.environ.get('LENS', 36)); cam.sensor_width = 36; cam.sensor_fit = 'HORIZONTAL'
co = bpy.data.objects.new('cam', cam); bpy.context.collection.objects.link(co); sc.camera = co
co.location = (0.06, -0.86, float(os.environ.get('CAMZ', 1.30)))
look = (0.0, 0.0, LAMP_Z + float(os.environ.get('LOOKDZ', .12)))
co.rotation_euler = (Vector(look) - co.location).to_track_quat('-Z', 'Y').to_euler()
cam.dof.use_dof = True; cam.dof.focus_distance = (Vector((0, 0, LAMP_Z + .02)) - co.location).length; cam.dof.aperture_fstop = 8.0
r0 = root.rotation_euler.z
ease = lambda t: t*t*(3-2*t)
for f in range(F0, F1):
    root.rotation_euler = (0, 0, r0 + TURN * ease(f / (FN - 1)))
    sc.render.filepath = os.path.join(OUTD, 'x_%03d.png' % f); bpy.ops.render.render(write_still=True); print('FRAME', f, flush=True)
print('DONE')
