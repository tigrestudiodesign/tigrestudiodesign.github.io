"""Arepa.AI film shot: the pack comes together on the counter.
The geometry, print art and materials are NOT redrawn: like tools/arepa_pack_views.py this executes the model part of
tools/arepa_still_render.py (bag 15 x 9 x 26 cm with two folds, 70 mm seal, 12 oz cup with bead lid, 11 cm arepas)
and only animates: the two arepas settle onto the slab, the cup's lid drops 70 mm onto the rim, the seal comes in from
110 mm and closes the folded top, while the camera swings from camera-left to camera-right (ending off the hero angle).
usage: python3.11 tools/film/arepa_pack_film.py <art_dir> <out_dir>
env: FN frames (48), FSPP (10), FW/FH (1280x720), F0/F1 first/last frame to render, LENS (40)
<art_dir> holds bag_ink.png, seal.png, cup_wrap.png (tools/arepa_print_art.py, or cut from img/ar__still_art.webp).
"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
ART, OUTD = sys.argv[1], sys.argv[2]
os.makedirs(OUTD, exist_ok=True)
FN = int(os.environ.get('FN', 48)); SPP = int(os.environ.get('FSPP', 10))
W = int(os.environ.get('FW', 1280)); H = int(os.environ.get('FH', 720))
F0 = int(os.environ.get('F0', 0)); F1 = int(os.environ.get('F1', FN - 1))
LENS = float(os.environ.get('LENS', 40))

src = open(os.path.join(HERE, '..', 'arepa_still_render.py')).read()
model = src.split('\nsetdress()\nT = .024')[0]
sys.argv = [sys.argv[0], ART, 'hero', os.path.join(OUTD, 'x.png')]
g = {'__name__': 'arepa_model'}
exec(compile(model, 'arepa_still_render.py', 'exec'), g)
bpy, Vector, sc = g['bpy'], g['Vector'], g['sc']
bag, cup, arepa, setdress, area = g['bag'], g['cup'], g['arepa'], g['setdress'], g['area']

setdress()
T = .024
# same layout as the page's hero still
b = bag((-.07, .07, T), -14)
seal = b.children[-1]; seal0 = seal.location.copy()
c = cup((.115, -.005, T), 105)
lid = [o for o in c.children[2:]]; lid0 = [o.location.copy() for o in lid]
a1 = arepa((-.005, -.095, T), (0, 0, .4))
a2 = arepa((.035, -.115, T + .016), (math.radians(4), math.radians(-3), 1.2))
A1 = (Vector((-.005, -.095, T)), (0, 0, .4)); A2 = (Vector((.035, -.115, T + .016)), (math.radians(4), math.radians(-3), 1.2))

area('key', (-.75, -.55, .7), (0, 0, .1), 1.1, 40, '#FFF6EC', sy=.7)
area('fill', (.8, -.6, .25), (0, 0, .1), 1.4, 9, '#EEF2FF')
area('rim', (.35, .45, .55), (0, 0, .12), .25, 16, '#FFD2A0')
area('top', (0, 0, 1.2), (0, 0, 0), 1.0, 6)
for o in bpy.data.objects:
    if o.type == 'LIGHT': o.visible_camera = False

cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co
cam.lens = LENS; cam.dof.use_dof = True; cam.dof.aperture_fstop = 8
cam.shift_y = float(os.environ.get('SHY', .08))   # products sit low and right in frame: room for the film headline at the top left
cam.shift_x = float(os.environ.get('SHX', -.14))
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'Khronos PBR Neutral'; sc.view_settings.exposure = -0.55
sc.render.image_settings.file_format = 'PNG'


def ease(t): t = min(1, max(0, t)); return t * t * (3 - 2 * t)


def seg(t, a, b): return ease((t - a) / (b - a))


tgt = Vector((.02, -.02, .12)); R = .9; EL = math.radians(19)
AZ0, AZ1 = math.radians(-118), math.radians(-66)     # -90 = straight on from the front (-y)
for f in range(F0, F1 + 1):
    t = f / (FN - 1)
    # arepas drop from above and settle (first), lid drops onto the rim (middle), seal comes in and closes the fold (last)
    k1 = seg(t, .00, .42); k2 = seg(t, .08, .50); kl = seg(t, .34, .68); ks = seg(t, .55, .92)
    a1.location = A1[0] + Vector((-.01, -.02, .15)) * (1 - k1)
    a1.rotation_euler = (math.radians(28) * (1 - k1), 0, .4 + .6 * (1 - k1))
    a2.location = A2[0] + Vector((.0, -.03, .22)) * (1 - k2)
    a2.rotation_euler = (math.radians(4) - math.radians(24) * (1 - k2), math.radians(-3), 1.2 - .6 * (1 - k2))
    for o, l0 in zip(lid, lid0): o.location = l0 + Vector((0, 0, .07 * (1 - kl)))
    seal.location = seal0 + Vector((0, -.11 * (1 - ks), .03 * (1 - ks)))
    az = AZ0 + (AZ1 - AZ0) * ease(t)
    co.location = tgt + Vector((math.cos(az) * math.cos(EL), math.sin(az) * math.cos(EL), math.sin(EL))) * R
    co.rotation_euler = (tgt - co.location).to_track_quat('-Z', 'Y').to_euler()
    cam.dof.focus_distance = (Vector((.02, -.04, .1)) - co.location).length
    sc.render.filepath = os.path.join(OUTD, 'p_%03d.png' % f)
    bpy.ops.render.render(write_still=True)
    print('FRAME', f, flush=True)
