"""WIRED film shot (Dec 25 2026): the can definition gets wired up. The six cords and their twelve plugs hang above the mat
and drop, one wire at a time, into the sockets that fit their data (point to circle, slider to circle, slider to unit Z,
circle to extrude, unit Z to extrude, extrude to preview), while the camera swings from a high front view to a low 3/4.
Geometry: the 3D Builds design 'WIRED game kit' (artifact f5bc8625), --built built.json --fine (old kernel pieces), turned into
placements.json + STLs by tools/film/wired_built_placements.py. Materials, table and lights come from tools/wired_cad_render.py
(its head is exec'd); only the cords, the plugs and the camera move.
usage: python3.11 tools/film/wired_wire_up.py EXPORT_DIR OUTDIR     env FN=48 FSPP=10 FW=1280 FH=720 F0=0 F1=FN ONLY=<i>
"""
import sys, os, math, re
SRC, OUT = sys.argv[1:3]
FN = int(os.environ.get('FN', 48)); SPP = int(os.environ.get('FSPP', 10)); W = int(os.environ.get('FW', 1280)); H = int(os.environ.get('FH', 720))
F0 = int(os.environ.get('F0', 0)); F1 = int(os.environ.get('F1', FN)); ONLY = os.environ.get('ONLY')
os.makedirs(OUT, exist_ok=True)
here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, '..', 'wired_cad_render.py')).read()
head = src[:src.index("if SHOT == 'hero'")]
sys.argv = ['x', SRC, 'film', os.path.join(OUT, 'unused.png'), str(W), str(H), str(SPP)]
G = {'__name__': 'wired_head'}; exec(compile(head, 'wired_cad_render.py', 'exec'), G)
bpy, Vector, objs, aim, co, cam = G['bpy'], G['Vector'], G['objs'], G['aim'], G['co'], G['cam']
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(os.environ.get('EXPO', -.6))
wires = {}
for name, o in objs.items():
    m = re.match(r'(?:plug|cord)_(\d)', name)
    if m: wires.setdefault(int(m.group(1)), []).append((o, o.location.copy()))
print('wires', {k: len(v) for k, v in wires.items()})
ease = lambda t: t*t*(3-2*t)
LIFT = float(os.environ.get('LIFT', .075))
cam0, cam1 = Vector((-.05, -.70, .60)), Vector((.17, -.70, .40))
look0, look1 = Vector((-.02, .05, 0)), Vector((-.025, .02, .0))
cam.shift_y = float(os.environ.get('FSY', .06))
for i in range(F0, F1):
    if ONLY is not None and i != int(ONLY): continue
    t = i/(FN-1)
    for k, lst in wires.items():
        a = .06+k*.115; u = ease(min(1, max(0, (t-a)/.2)))   # each wire falls over a fifth of the shot, last seated at ~0.83
        dz = LIFT*(1-u)+.012*math.sin(math.pi*u)*(1-u)
        for o, p0 in lst: o.location = p0+Vector((0, 0, dz))
    e = ease(t)
    aim(tuple(cam0.lerp(cam1, e)), tuple(look0.lerp(look1, e)), 42+1*e, 11, tuple(look0.lerp(look1, e)))
    sc.render.filepath = os.path.join(OUT, 'f%03d.png' % i); bpy.ops.render.render(write_still=True); print('FRAME', i, flush=True)
