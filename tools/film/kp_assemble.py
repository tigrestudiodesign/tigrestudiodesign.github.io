"""PARAMETRIC KEYPAD film shot: the 65 CAD parts settle down one vertical axis onto the rubber feet (knob and keys last) while the
camera eases from a high, wide view of the stack to a low front-left 3/4 of the finished pad. Parts, materials, cove and the product
lights are those of tools/kp_hero_light.py (its head is exec'd, no render); only the lift (the page's exploded-view order, offset so the
feet stay on the floor, scaled by FX) and the camera move. Lights are hidden from the camera.
Export first: CAD command --built built.json --fine on the 3D Builds design 'Teclado paramétrico' (old kernel pieces), then
  python3 tools/film/kp_built_parts.py built.json CAD_DIR
usage: python3.11 tools/film/kp_assemble.py CAD_DIR OUT_DIR      env: FN (48) FSPP (10) FW FH (1280 720) ONLY "0,24,47" FX (0.55)
"""
import sys, os, math
import bpy
from mathutils import Vector
SRC, OUTD = sys.argv[1:3]; os.makedirs(OUTD, exist_ok=True)
E = lambda k, v: float(os.environ.get(k, v))
FN = int(E('FN', 48)); FX = E('FX', .55)
here = os.path.dirname(os.path.abspath(__file__)); p = os.path.join(here, '..', 'kp_hero_light.py')
src = open(p).read(); head = src[:src.index("sc.render.filepath = OUT")]
sys.argv = ['x', SRC, 'hero', os.path.join(OUTD, 'x.png'), os.environ.get('FW', '1280'), os.environ.get('FH', '720'), os.environ.get('FSPP', '10')]
G = {'__name__': 'kp_head', '__file__': p}; exec(compile(head, 'kp_hero_light.py', 'exec'), G)
sc, parts, co, cam, MM, LIFT = G['sc'], G['parts'], G['co'], G['cam'], G['MM'], G['LIFT']
def lift(b):
    for ks, z in LIFT:
        if any(b.startswith(k) for k in ks): return z
    raise SystemExit('no lift for '+b)
LO = min(z for _, z in LIFT)
L = {o.name: (lift(o.name)-LO)*FX*MM for o in parts}     # feet stay on the floor; everything else rises above them
cam.dof.use_dof = False
ease = lambda t: t*t*(3-2*t)
def lerp(a, b, t): return Vector(a).lerp(Vector(b), t)
C0, K0, LZ0 = (-.30, -.44, .34), (0, 0, .058), 50          # wide, high: the whole stack in frame
C1, K1, LZ1 = (-.17, -.30, .118), (.002, 0, .010), 66      # low front-left 3/4 of the finished pad, lower than the hero camera
SY0, SY1, SX0, SX1 = E('SY0', .06), E('SY1', .09), E('SX0', -.04), E('SX1', -.06)
ONLY = os.environ.get('ONLY')
idx = [int(i) for i in ONLY.split(',')] if ONLY else range(FN)
for i in idx:
    t = i/(FN-1); a = ease(min(1, t/.82))                 # parts land by 82 %, then a short hold
    for o in parts:
        # knob and keys land last: each layer starts its drop a little later the higher it sits
        lag = min(.35, L[o.name]/(196*FX*MM)*.35); ta = max(0, min(1, (t/.82-lag)/(1-lag))); o.location.z = L[o.name]*(1-ease(ta))
    c = ease(min(1, t/.9)); co.location = lerp(C0, C1, c); d = lerp(K0, K1, c)-co.location
    co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.lens = LZ0+(LZ1-LZ0)*c
    cam.shift_y = SY0+(SY1-SY0)*c; cam.shift_x = SX0+(SX1-SX0)*c
    sc.render.filepath = os.path.join(OUTD, 'x_%03d.png' % i); bpy.ops.render.render(write_still=True); print('frame', i, flush=True)
