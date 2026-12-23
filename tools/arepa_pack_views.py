"""Arepa.AI pack views for FORM / MAKE: an exploded pack (bag, seal, cup, lid, arepa), a close-up of the folded top,
gusset crease and seal, and a half-section through the cup rim and lid.
The geometry and materials are NOT redrawn here: this script executes the model part of tools/arepa_still_render.py
(materials, bag(), cup(), arepa(), setdress(), area()) and only re-poses the parts, so every dimension is the one
in that script (bag 15 x 9 x 26 cm, cup 118 mm tall, dia 62 / 90 mm, lid bead, dome and sip boss).
usage: python3.11 tools/arepa_pack_views.py <art_dir> <exploded|seal|lid> <out.png> [W H spp]
<art_dir> holds bag_ink.png, seal.png, cup_wrap.png (from tools/arepa_print_art.py, or cut from img/ar__still_art.webp)
"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
ART, VIEW, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
W = int(sys.argv[4]) if len(sys.argv) > 4 else 1600
H = int(sys.argv[5]) if len(sys.argv) > 5 else 1000
SPP = int(sys.argv[6]) if len(sys.argv) > 6 else 48

src = open(os.path.join(HERE, 'arepa_still_render.py')).read()
model = src.split('\nsetdress()\nT = .024')[0]          # everything up to the scene layout: materials + part builders
sys.argv = [sys.argv[0], ART, 'hero', OUT]
g = {'__name__': 'arepa_model'}
exec(compile(model, 'arepa_still_render.py', 'exec'), g)
bpy, Vector, sc = g['bpy'], g['Vector'], g['sc']
bag, cup, arepa, setdress, area, plain, link = g['bag'], g['cup'], g['arepa'], g['setdress'], g['area'], g['plain'], g['link']

setdress()
T = .024
# bag children in build order: body, crease L, crease R, front print, flap 1, flap 2, top, seal
# cup children: wall, base disc, lid bead (torus), lid dome, sip boss
if VIEW == 'exploded':
    b = bag((-.16, .07, T), -18)
    seal = b.children[-1]; seal.location.y -= .085; seal.location.z += .02          # seal pulled off the fold, toward camera
    c = cup((.15, .0, T), 105)
    for o in c.children[2:]: o.location.z += .07                                     # lid (bead, dome, sip boss) lifted 70 mm
    arepa((-.005, -.07, T + .10), (math.radians(55), 0, .4))                           # the contents, lifted out of the bag
    cam_loc, tgt, lens, fs = (.0, -.92, .40), Vector((.0, .0, .15)), 50, 8
elif VIEW == 'seal':
    bag((0, .0, T), 32)
    cam_loc, tgt, lens, fs = (-.15, -.36, .34), Vector((.0, -.03, .24)), 70, 5.6
else:  # lid: half-section through cup wall, lid bead and dome
    c = cup((0, 0, T), 90)
    bpy.ops.mesh.primitive_cube_add(location=(0, -.1, T + .1)); k = bpy.context.object; k.scale = (.2, .1, .2)
    k.hide_render = True; k.hide_viewport = True
    for o in c.children:
        if o.type != 'MESH': continue
        bo = o.modifiers.new('half', 'BOOLEAN'); bo.object = k; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
    cam_loc, tgt, lens, fs = (.10, -.30, T + .16), Vector((.028, 0, T + .11)), 100, 5.6

area('key', (-.75, -.55, .7), (0, 0, .1), 1.1, 40, '#FFF6EC', sy=.7)
area('fill', (.8, -.6, .25), (0, 0, .1), 1.4, 9, '#EEF2FF')
area('rim', (.35, .45, .55), (0, 0, .12), .25, 16, '#FFD2A0')
area('top', (0, 0, 1.2), (0, 0, 0), 1.0, 6)

cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co
cam.lens = lens; co.location = cam_loc
co.rotation_euler = (tgt - co.location).to_track_quat('-Z', 'Y').to_euler()
cam.dof.use_dof = True; cam.dof.focus_distance = (tgt - co.location).length; cam.dof.aperture_fstop = fs

sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.render.threads_mode = 'FIXED'; sc.render.threads = 1
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'Khronos PBR Neutral'; sc.view_settings.exposure = -0.55
sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True)
print('DONE', OUT)
