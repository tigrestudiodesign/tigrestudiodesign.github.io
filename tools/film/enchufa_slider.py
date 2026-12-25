"""ENCHUFA film shot (Dec 24 2026): the slider tile goes together. The three 3 mm birch layers, the dowel pin and the
number wheel drop onto each other while the wheel turns, so the knurled edge ends up poking 3 mm out of the side,
as the page's 'The dial became a wheel' says. Geometry: the 3D Builds design 'ENCHUFA game kit' (artifact 4d8debfe),
exported with the CAD command's --built --fine (old v2 kernel pieces). Materials, sweep and lights come from
tools/enchufa_render.py (its head is exec'd with SHOT=slider); only the explode distance, the wheel angle and the camera move.
usage: python3.11 tools/film/enchufa_slider.py built.json OUTDIR     env FN=48 FSPP=10 FW=1280 FH=720 F0=0 F1=FN ONLY=<i>
"""
import sys, os, math
SRC, OUT = sys.argv[1:3]
FN = int(os.environ.get('FN', 48)); SPP = int(os.environ.get('FSPP', 10)); W = int(os.environ.get('FW', 1280)); H = int(os.environ.get('FH', 720))
F0 = int(os.environ.get('F0', 0)); F1 = int(os.environ.get('F1', FN)); ONLY = os.environ.get('ONLY')
os.makedirs(OUT, exist_ok=True)
here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, '..', 'enchufa_render.py')).read()
head = src[:src.rindex("sc.render.engine='CYCLES'")]          # everything but the final render settings
sys.argv = ['x', SRC, 'slider', os.path.join(OUT, 'unused.png'), str(W), str(H), str(SPP)]
G = {'__name__': 'enchufa_head'}; exec(compile(head, 'enchufa_render.py', 'exec'), G)
bpy, Matrix, Vector, objs, Ms, EX, MM, aim, c = G['bpy'], G['Matrix'], G['Vector'], G['objs'], G['Ms'], G['EX'], G['MM'], G['aim'], G['c']
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = float(os.environ.get('EXPO', -.35))
ease = lambda t: t*t*(3-2*t)
p = c('t_s.body')
look0 = p+Vector((-.004, .0, .030)); look1 = p+Vector((-.008, .002, .010))
for i in range(F0, F1):
    if ONLY is not None and i != int(ONLY): continue
    t = i/(FN-1); e = ease(min(1, t/.86))          # layers seated by 86 %, then a short hold
    f = 1.25*(1-e)                                  # explode factor: 1.25 x the page's exploded-view offsets down to 0
    ang = math.radians(-150*ease(t))                # the wheel turns while it drops into its room
    for n, o in objs.items():
        M = Matrix.Translation((0, 0, EX.get(n, 0)*f))@Ms[n]
        if n in ('t_s.wheel', 't_s.nums'): M = M@Matrix.Rotation(ang, 4, 'Z')
        o.matrix_world = Matrix.Scale(MM, 4)@M
    a = math.radians(24-50*ease(t))                 # camera swings 50 degrees round to the wheel side and comes down a little
    r = .30-.07*ease(t); h = .20-.07*ease(t)
    loc = p+Vector((r*math.sin(a), -r*math.cos(a), h))
    aim(tuple(loc), tuple(look0.lerp(look1, ease(t))), 50+10*ease(t))
    sc.render.filepath = os.path.join(OUT, 'x_%03d.png' % i); bpy.ops.render.render(write_still=True); print('FRAME', i, flush=True)
