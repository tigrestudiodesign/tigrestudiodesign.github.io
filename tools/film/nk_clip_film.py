"""NODE KIT film shot: the four clip-on accessories (bottle, snack pod, front basket, rear rack + box) arriving one by one and clicking
onto their rails on the bare frame, from the page's own model node-kit/data/nodekit.glb, in Blender Cycles (Dec 25 2026). Tigre Studio.
Scene, materials (one colourway from the configurator's WAYS table) and lights are tools/nodekit_way_render.py's, run up to its
camera; each accessory group (acc_<name>_*) starts lifted off its clip and slides down onto it, while the camera swings a little.
usage: python3.11 tools/film/nk_clip_film.py OUTDIR      env FN (60) F0 F1 FILM_W FILM_H FILM_SPP (1280 720 10) WAY ("Bone · Hot") BG (dark)"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE)); SRC = os.path.join(REPO, 'tools', 'nodekit_way_render.py')
OUTD = sys.argv[1]; os.makedirs(OUTD, exist_ok=True)
FN = int(os.environ.get('FN', 60)); F0 = int(os.environ.get('F0', 0)); F1 = int(os.environ.get('F1', FN))
W = int(os.environ.get('FILM_W', 1280)); H = int(os.environ.get('FILM_H', 720)); SPP = int(os.environ.get('FILM_SPP', 10))
os.chdir(REPO)
src = open(SRC).read(); head = src[:src.index("cam = bpy.data.cameras.new('c')")]
sys.argv = ['x', os.environ.get('WAY', 'Bone · Hot'), os.path.join(OUTD, 'x.png'), str(W), str(H), str(SPP), os.environ.get('BG', 'dark')]
G = {'__name__': 'nk_head', '__file__': SRC}; exec(compile(head, SRC, 'exec'), G)
bpy, Vector = G['bpy'], G['Vector']; sc, ctr, side, ax = G['sc'], G['ctr'], G['side'], G['ax']
G['w'].node_tree.nodes['Background'].inputs[1].default_value = float(os.environ.get('WORLD', .35))   # horizon blends into the floor
G['fl'].scale = (12, 12, 1)
ORDER = ['bottle', 'pod', 'basket', 'rack']                       # down tube, top tube, head, seat
groups = {k: [o for o in bpy.data.objects if o.name.startswith('acc_' + k + '_') and o.parent is None] for k in ORDER}
base = {o.name: o.location.copy() for k in ORDER for o in groups[k]}
LIFT = {'bottle': Vector((0, 0, .0)) + side * -.32, 'pod': Vector((0, 0, .30)), 'basket': Vector((0, 0, .32)), 'rack': Vector((0, 0, .34))}
cam = bpy.data.cameras.new('c'); cam.lens = float(os.environ.get('LENS', 44))
co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co
cam.dof.use_dof = True; cam.dof.aperture_fstop = 9
ease = lambda t: t * t * (3 - 2 * t)
for f in range(F0, F1):
    t = f / (FN - 1)
    for i, k in enumerate(ORDER):                                 # each one arrives in its own slot of the shot
        a = .08 + i * .19; u = ease(min(1, max(0, (t - a) / .17)))
        for o in groups[k]:
            o.location = base[o.name] + LIFT[k] * (1 - u)
            o.hide_render = u <= 0.0 and t < a - .02
    s = ease(t)
    co.location = ctr + side * -3.9 + ax * (1.6 - .9 * s) + Vector((0, 0, .45 - .1 * s))
    tgt = ctr + Vector((0, 0, .06))
    co.rotation_euler = (tgt - co.location).to_track_quat('-Z', 'Y').to_euler(); cam.dof.focus_distance = (tgt - co.location).length
    sc.render.filepath = os.path.join(OUTD, 'x_%03d.png' % f); bpy.ops.render.render(write_still=True); print('FRAME', f, flush=True)
print('DONE')
