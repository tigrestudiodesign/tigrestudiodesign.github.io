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
# cup children: wall, base disc, rim curl, then the lid parts (named 'lid shell', 'lid sip', 'lid slot')
if VIEW == 'exploded':
    b = bag((-.16, .07, T), -18)
    seal = [o for o in b.children if o.data and o.data.materials and o.data.materials[0].name.startswith('seal')][-1]; seal.location.y -= .085; seal.location.z += .02          # seal pulled off the fold, toward camera
    c = cup((.15, .0, T), 105)
    for o in c.children:
        if o.name.startswith('lid'): o.location.z += .07                             # lid (shell, sip boss, slot) lifted 70 mm
    if os.environ.get('PV_FOOD') == '1':   # b229: the griddled arepa from tools/arepa_food.py, the same one as in the hero
        sys.path.insert(0, HERE); import arepa_food as AF
        fa = AF.arepa(11, step=float(os.environ.get('STEP', .00045))); fa.location = (-.005, -.07, T + .10); fa.rotation_euler = (math.radians(55), 0, .4)
    else:
        arepa((-.005, -.07, T + .10), (math.radians(55), 0, .4))                       # the contents, lifted out of the bag
    cam_loc, tgt, lens, fs = (.0, -.92, .40), Vector((.0, .0, .15)), 50, 8
elif VIEW == 'seal':
    bag((0, .0, T), 32)
    cam_loc, tgt, lens, fs = (-.15, -.36, .34), Vector((.0, -.03, .24)), 70, 5.6
else:  # lid: half-section through cup wall, lid bead and dome
    c = cup((0, 0, T), 90)
    bpy.ops.mesh.primitive_cube_add(location=(0, -.1, T + .1)); k = bpy.context.object; k.scale = (.2, .1, .2)
    k.hide_render = True; k.hide_viewport = True
    # a second, identical cutter carrying the paper-board colour, so the cut edge of the printed wall reads as board, not ink
    bpy.ops.mesh.primitive_cube_add(location=(0, -.1, T + .1)); kp = bpy.context.object; kp.scale = (.2, .1, .2)
    kp.data.materials.append(g['M_CUPIN']); kp.hide_render = True; kp.hide_viewport = True
    for o in c.children:
        if o.type != 'MESH': continue
        paper_wall = o.data.materials and o.data.materials[0] is g['M_CUP']
        bo = o.modifiers.new('half', 'BOOLEAN'); bo.object = kp if paper_wall else k
        if paper_wall: bo.material_mode = 'TRANSFER'
        bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'; bo.use_self = True; bo.use_hole_tolerant = True
    cam_loc = tuple(float(v) for v in os.environ.get('LCAM', '.06,-.30,%f' % (T + .15)).split(','))
    tgt = Vector(tuple(float(v) for v in os.environ.get('LTGT', '.024,0,%f' % (T + .114)).split(',')))
    lens, fs = float(os.environ.get('LLENS', 100)), float(os.environ.get('LFS', 22))

if os.environ.get('PV_LIGHT') == 'hero':
    # b229 (Dec 30 2026): the hero's window rig from arepa_still_render.py (smaller side key, dim cool fill,
    # warm rim behind), with the key's power, the fill and an extra low rim set by env so the parts keep a lit and a shadow face
    area('key', tuple(float(v) for v in os.environ.get('PV_KEY', '-.85,-.30,.62').split(',')), (0, 0, .08), .55, float(os.environ.get('PV_KPOW', 34)), '#FFF9F0', sy=.45)
    area('fill', (.8, -.6, .25), (0, 0, .1), 1.4, float(os.environ.get('PV_FPOW', 9)), '#EEF2FF')
    area('rim', (.35, .45, .55), (0, 0, .12), .25, float(os.environ.get('PV_RPOW', 16)), '#FFE8D0')
    area('top', (0, 0, 1.2), (0, 0, 0), 1.0, float(os.environ.get('PV_TPOW', 6)))
else:
    area('key', (-.75, -.55, .7), (0, 0, .1), 1.1, 40, '#FFF6EC', sy=.7)
    area('fill', (.8, -.6, .25), (0, 0, .1), 1.4, 9, '#EEF2FF')
    area('rim', (.35, .45, .55), (0, 0, .12), .25, 16, '#FFD2A0')
    area('top', (0, 0, 1.2), (0, 0, 0), 1.0, 6)

def _meshes(o):
    out = [o] if o.type == 'MESH' else []
    for ch in o.children: out += _meshes(ch)
    return out


def _linked(name, objs):
    """b237: light linking, so a light reaches only the listed objects"""
    col = bpy.data.collections.new(name + ' receivers')
    for o in objs: col.objects.link(o)
    bpy.data.objects[name].light_linking.receiver_collection = col


if VIEW == 'exploded' and float(os.environ.get('PV_AREPA_RIM', 0)) > 0:
    # b237: a thin warm rim from behind and above the floating arepa, linked to the arepa only, so its silhouette separates from the wall
    fobj = fa if os.environ.get('PV_FOOD') == '1' else None
    if fobj is not None:
        c0 = fobj.location
        area('arepa rim', tuple(float(v) for v in os.environ.get('PV_AREPA_RIM_LOC', '%f,%f,%f' % (c0.x + .25, c0.y + .45, c0.z + .30)).split(',')), (c0.x, c0.y, c0.z), float(os.environ.get('PV_AREPA_RIM_SIZE', .2)), float(os.environ['PV_AREPA_RIM']), '#FFE8D0')   # b245: PV_AREPA_RIM_SIZE widens the rim so it wraps as a gradient, not an outline
        if os.environ.get('PV_AREPA_RIM_SPOT'):
            # b245: a soft spot in place of the area rim, aimed above the arepa's centre, so the rim fades out down the
            # silhouette (a feathered pool of light) instead of drawing an even line along the lower edge over the counter
            ro = bpy.data.objects['arepa rim']; L = bpy.data.lights['arepa rim']; e = os.environ.get
            sp = bpy.data.lights.new('arepa rim spot', 'SPOT'); sp.energy = float(os.environ['PV_AREPA_RIM']) * float(e('PV_SPOT_MUL', .5))
            sp.color = L.color; sp.shadow_soft_size = float(e('PV_SPOT_R', .08)); sp.spot_size = math.radians(float(e('PV_SPOT_DEG', 16))); sp.spot_blend = float(e('PV_SPOT_BLEND', 1))
            so = bpy.data.objects.new('arepa rim spot', sp); bpy.context.collection.objects.link(so); so.location = ro.location
            aim = Vector(tuple(float(v) for v in e('PV_SPOT_AIM', '0,0,.04').split(','))) + c0
            so.rotation_euler = (aim - so.location).to_track_quat('-Z', 'Y').to_euler()
            bpy.data.objects.remove(ro); rimname = 'arepa rim spot'
        else:
            rimname = 'arepa rim'
        _linked(rimname, _meshes(fobj))
        bpy.data.lights[rimname].cycles.max_bounces = 0   # direct light only: no warm bounce off the arepa onto the counter
if VIEW == 'exploded' and float(os.environ.get('PV_SLAB', 0)) > 0:
    # b237: a soft overhead light that reaches the stone counter only: the parts block it, so the cup and bag sit on a real contact shadow
    slab = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0].name.startswith('stone')][0]
    area('slab top', (.08, .0, float(os.environ.get('PV_SLAB_Z', .9))), (.08, .0, 0), float(os.environ.get('PV_SLAB_SIZE', .5)), float(os.environ['PV_SLAB']))
    _linked('slab top', [slab])

cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co
cam.lens = lens; co.location = cam_loc
co.rotation_euler = (tgt - co.location).to_track_quat('-Z', 'Y').to_euler()
cam.dof.use_dof = True; cam.dof.focus_distance = (tgt - co.location).length; cam.dof.aperture_fstop = fs

sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('PV_THREADS', 1))
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'Khronos PBR Neutral'; sc.view_settings.exposure = float(os.environ.get('EXP', -0.55))
if os.environ.get('PV_BORDER'):   # test renders of one region: x0,y0,x1,y1 as fractions
    sc.render.use_border = True; sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_min_y, sc.render.border_max_x, sc.render.border_max_y = (float(v) for v in os.environ['PV_BORDER'].split(','))
sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True)
print('DONE', OUT)
