"""ENCHUFA film still (Dec 24 2026): the eleven tiles of the Twisted tower card wired up on the table, seen from a high 3/4,
for the film's poster scene. Same CAD export, materials, sweep and lights as tools/enchufa_render.py (its head is exec'd with
SHOT=macro, widened to all eleven tiles: tiles and cords only, no box, lid or cards); only the camera is new.
usage: python3.11 tools/film/enchufa_table.py built.json out.png [W H SPP]
"""
import sys, os
SRC, OUT = sys.argv[1:3]
W, H, SPP = (int(x) for x in (sys.argv[3:6] if len(sys.argv) > 5 else (1280, 720, 32)))
here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, '..', 'enchufa_render.py')).read()
head = src[:src.rindex("sc.render.engine='CYCLES'")]
old = "'macro':lambda n:n.split('.')[0]in('t_s','t_r','t_n','t_k','t_q','t_a','t_z','t_pt')or n[0]=='w'"
assert old in head; head = head.replace(old, "'macro':lambda n:n.startswith('t_')or n[0]=='w'")   # every tile and cord on the table
sys.argv = ['x', SRC, 'macro', OUT, str(W), str(H), str(SPP)]
G = {'__name__': 'enchufa_head'}; exec(compile(head, 'enchufa_render.py', 'exec'), G)
bpy, Vector, objs, aim = G['bpy'], G['Vector'], G['objs'], G['aim']
sc = bpy.context.scene
pts = [o.matrix_world.translation for o in objs.values()]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), 0)); hi = Vector((max(p.x for p in pts), max(p.y for p in pts), 0))
ctr = (lo+hi)/2
aim(tuple(ctr+Vector((.10, -.46, .40))), tuple(ctr+Vector((.0, .0, .004))), float(os.environ.get('LENS', 40)), 16, tuple(ctr))
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = float(os.environ.get('EXPO', -.35))
sc.render.filepath = os.path.abspath(OUT); bpy.ops.render.render(write_still=True); print('DONE', OUT)
