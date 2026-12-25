"""BRICK BY BRICK film shot: two 2 x 2 JELLY BRICKS clicking together (Dec 25 2026). Tigre Studio.
The bricks are built by the page's own section script, tools/jellybrick_section.py (the numbers of the CAD part 'brick.part':
pitch 32, 1 deg draft, 16 mm nubs with 3 deg draft, 15.6 mm socket rings), whole this time, not cut. The upper brick (orange)
comes down onto the lower one (cyan) and seats at the script's own SEAT height while the camera swings a little; the materials,
cove and lights are the section render's.
usage: python3.11 tools/film/jb_click_film.py OUTDIR      env FN (48) F0 F1 FILM_W FILM_H FILM_SPP (1280 720 12) DROP (mm, 26)"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE)); SRC = os.path.join(REPO, 'tools', 'jellybrick_section.py')
OUTD = sys.argv[1]; os.makedirs(OUTD, exist_ok=True)
FN = int(os.environ.get('FN', 48)); F0 = int(os.environ.get('F0', 0)); F1 = int(os.environ.get('F1', FN))
W = int(os.environ.get('FILM_W', 1280)); H = int(os.environ.get('FILM_H', 720)); SPP = int(os.environ.get('FILM_SPP', 12))
DROP = float(os.environ.get('DROP', 26))
src = open(SRC).read()
a = src.index("low = brick('lower', 0)"); b = src.index("def lin(h):"); c = src.index("prod = bpy.data.collections.new('product')")
d = src.index("cam_loc = Vector(")
head = src[:a]                                   # rules, loft/tube/levels/boolean/brick
mats = src[b:c]                                  # lin, jelly, cutmat, plain
sys.argv = ['x', 'hero', os.path.join(OUTD, 'x.png'), str(W), str(H), str(SPP)]
G = {'__name__': 'jb_head', '__file__': SRC}; exec(compile(head, SRC, 'exec'), G); exec(compile(mats, SRC, 'exec'), G)
bpy, Vector, M, sc = G['bpy'], G['Vector'], G['M'], G['sc']
low = G['brick']('lower', 0); SEAT = G['HB'] - .19; up = G['brick']('upper', SEAT)
G['low'], G['up'], G['CLAY'], G['CUT'] = low, up, False, -9999
scene_part = src[c:d]                            # product collection + materials + cove + lights
exec(compile(scene_part, SRC, 'exec'), G)
cam_loc0 = Vector((.092, -.272, .072)); tgt0 = Vector((.007, -.012, .027))
bpy.ops.object.camera_add(location=cam_loc0); cam = bpy.context.object; cam.data.lens = float(os.environ.get('LENS', 62)); cam.data.sensor_width = 36
sc.camera = cam; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = float(os.environ.get('FSTOP', 11))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = G['lin']('#CFC8BC'); w.node_tree.nodes['Background'].inputs['Strength'].default_value = .1
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
sc.cycles.sample_clamp_indirect = 1.5; sc.cycles.blur_glossy = 1.0; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(os.environ.get('EXPO', '-.75'))
sc.render.image_settings.file_format = 'PNG'
ease = lambda t: t*t*(3-2*t)
def drop(t):                                     # hold, come down with a slight overshoot-free settle, hold
    u = min(1, max(0, (t - .12) / .6)); return 1 - ease(u)
rad = (cam_loc0 - tgt0).length * float(os.environ.get('DIST', 1.35)); el = math.asin((cam_loc0 - tgt0).z / (cam_loc0 - tgt0).length)
a0 = math.atan2((cam_loc0 - tgt0).y, (cam_loc0 - tgt0).x); ARC = math.radians(float(os.environ.get('ARC', 22)))
for f in range(F0, F1):
    t = f / (FN - 1)
    up.location.z = DROP * M * drop(t)
    az = a0 - ARC / 2 + ARC * ease(t); tg = tgt0 + Vector((0, 0, (DROP * M * drop(t)) * .5 + .004))
    cam.location = tg + Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))) * rad
    cam.rotation_euler = (tg - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.dof.focus_distance = (tg - cam.location).length
    sc.render.filepath = os.path.join(OUTD, 'x_%03d.png' % f); bpy.ops.render.render(write_still=True); print('FRAME', f, flush=True)
print('DONE')
