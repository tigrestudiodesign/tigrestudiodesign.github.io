"""SY-5000 HW-01 film shot: the 84 CAD parts come apart on one vertical axis while the camera eases from the hero 3/4 to the exploded view.
Scene, materials, cove and lights are those of tools/sy5000_cad_render.py (its head is exec'd with SHOT=exploded, no render);
only the explode distance (the page's own exploded-view lifts, x0 -> x1) and the camera move. Product kept low in frame (cam shift_y)
so the head_top headline stays clear.
Export first (3D Builds design 'SY-5000 synth hardware', artifact 20101b4d): CAD command `--built built.json --fine`, then
  python3 <this run>/sy_built2stl.py built.json EXPORT_DIR   (one STL per part file + placement.json with offset_mm)
usage: python3.11 tools/film/sy5000_explode.py EXPORT_DIR OUT_DIR
env: FN frames (48), FSPP samples (10), FW FH (1280 720), ONLY "i,j" to render some frames, EXPO (-1.0)
"""
import sys, os, math
import bpy
from mathutils import Vector
SRC, OUTD = sys.argv[1:3]; os.makedirs(OUTD, exist_ok=True)
FN = int(os.environ.get('FN', 48)); SPP = os.environ.get('FSPP', '10'); FW = os.environ.get('FW', '1280'); FH = os.environ.get('FH', '720')
here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, '..', 'sy5000_cad_render.py')).read()
head = src[:src.index("sc.render.filepath = OUT")]
sys.argv = ['x', SRC, 'exploded', os.path.join(OUTD, 'x.png'), FW, FH, SPP]
G = {'__name__': 'sy_head', '__file__': os.path.join(here, '..', 'sy5000_cad_render.py')}
exec(compile(head, 'sy5000_cad_render.py', 'exec'), G)
bpy = G['bpy']; sc = G['sc']; parts = G['parts']; lift = G['lift']; MM = G['MM']; co = G['co']; cam = G['cam']
base = {o.name: o.location.copy() for o in parts}
L = {o.name: lift(o.name)*MM for o in parts}
for o in parts: base[o.name].z -= L[o.name]          # head placed them exploded: take the lift back out
bpy.context.view_layer.update()
def zlow(e):
    return min((base[o.name].z+L[o.name]*e) + min(c[2] for c in o.bound_box)*MM for o in parts)
ZF = zlow(1); DZ0 = ZF - zlow(0)                      # the cove sits at the exploded stack's lowest point; assembled, the box sits on it
ease = lambda t: t*t*(3-2*t)
# camera: hero 3/4 (16:9 lens) -> exploded view (16:9 lens), product sunk below the headline band
C0 = (Vector((.21, -.32, .225)), Vector((.002, -.004, .004)), 40, .05, -.07)
C1 = (Vector((.40, -.66, .43)), Vector((0, 0, .074)), 40, .085, -.12)
cam.dof.use_dof = False
only = os.environ.get('ONLY')
idx = [int(v) for v in only.split(',')] if only else range(FN)
for i in idx:
    t = i/(FN-1)
    e = ease(min(1, max(0, (t-.08)/.80)))           # parts start moving after a short hold
    c = ease(min(1, max(0, (t-.02)/.90)))
    for o in parts:
        p = base[o.name].copy(); p.z += L[o.name]*e + DZ0*(1-e); o.location = p
    loc = C0[0].lerp(C1[0], c); look = C0[1].lerp(C1[1], c)
    co.location = loc; co.rotation_euler = (look-loc).to_track_quat('-Z', 'Y').to_euler()
    cam.lens = C0[2]+(C1[2]-C0[2])*c; cam.shift_y = C0[3]+(C1[3]-C0[3])*c; cam.shift_x = C0[4]+(C1[4]-C0[4])*c
    sc.render.filepath = os.path.join(OUTD, 'x_%03d.png' % i)
    bpy.ops.render.render(write_still=True); print('FRAME', i, flush=True)
print('DONE')
