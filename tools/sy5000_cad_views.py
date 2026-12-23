"""TIGRE SY-5000 HW-01 · FORM views from the CAD solids (Dec 23 2026). Tigre Studio.
Same STL export, materials, cove and lights as tools/sy5000_cad_render.py; adds the views that prove the form:
  under   turned over, floating over the cove: tray belly fillet, four feet, counterbored lid screws
  rear    turned round: USB-B and barrel-jack openings split across lid and tray, the paper gasket line
  section cut at x = 4 mm (through the vibrato knob and the F key), seen square to the cut
  edge    close-up of the front-right corner: 3.5 mm shoulder, key chamfers, knurl, gasket shadow line
placement.json = {"bodies":[{"body","stl","offset_mm"}]} built from main.asm (all placements are translations).
usage: python3.11 tools/sy5000_cad_views.py <export_dir> <under|rear|section|edge> <out.png> [W H spp]
"""
import sys, os, json, math
import bpy, bmesh
from mathutils import Vector
SRC, SHOT, OUT = sys.argv[1:4]
W, H, SPP = [int(v) for v in (sys.argv[4:7] or (1600, 1200, 64))]
MM = .001
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene

def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]+[1]
def mat(n, col, rough=.5, metal=0, coat=0, spec=.4, grain=0, emit=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .05; b.inputs['Specular IOR Level'].default_value = spec
    if emit: b.inputs['Emission Color'].default_value = lin(col); b.inputs['Emission Strength'].default_value = emit
    if grain:
        n1 = nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 2600; n1.inputs['Detail'].default_value = 5
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = grain; bp.inputs['Distance'].default_value = .0002
        nt.links.new(n1.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
SHELL = mat('shell', '#FF5A1F', .55, spec=.25, grain=.08); INK = mat('ink', '#121214', .5, grain=.08); PAPER = mat('paper', '#E9E4DA', .5, grain=.05)
MATS = dict(lid=SHELL, tray=INK, key_frame=mat('frame', '#1A1A1D', .55, grain=.05), gasket=mat('gasket', '#F2EEE6', .6), legends=mat('legend', '#0B0B0C', .7),
  strip=mat('strip', '#0B0B0C', .5), control_board=mat('control pcb', '#17181B', .4, coat=.4), uno_pcb=mat('uno pcb', '#0E6E8A', .4, coat=.4), uno_plastic=mat('header', '#141416', .45),
  uno_usb=mat('usb', '#C2C6CC', .28, 1), key_c=INK, key=PAPER, switch=mat('switch', '#2A2A2E', .5), switch_stem=mat('stem', '#D9D4C8', .5), mode_cap=INK, mode_ring=mat('ring', '#0B0B0C', .5),
  led=mat('led', '#FF5A1F', .2, emit=4), led_bezel=mat('bezel', '#C9CCD1', .25, 1), piezo=mat('brass', '#D9B45A', .3, 1), grille_cloth=mat('cloth', '#151517', .9),
  collar=mat('collar', '#C9CCD1', .3, 1), pot=mat('pot', '#A9ADB3', .32, 1), pot_shaft=mat('shaft', '#C9CCD1', .25, 1),
  knob=mat('k blue', '#2F5BFF', .16, coat=.6), knob_vib=mat('k green', '#1FA35C', .16, coat=.6), knob_dec=mat('k white', '#F4F1EA', .18, coat=.5), knob_tmp=mat('k orange', '#FF5A1F', .16, coat=.6),
  pointer_light=mat('pl', '#F4F1EA', .4), pointer_dark=mat('pd', '#0B0B0C', .4), foot=mat('foot', '#1C1C1F', .8), lid_screw=mat('steel', '#A9ADB3', .3, 1), insert=mat('insert', '#D9B45A', .3, 1),
  uno_screw=mat('steel2', '#A9ADB3', .3, 1), board_screw=mat('steel3', '#A9ADB3', .3, 1))
if os.environ.get('CLAY'): MATS = {k: mat('clay', '#BDB8B0', .6) for k in MATS}   # clay check
cache = {}; parts = []
for e in json.load(open(os.path.join(SRC, 'placement.json')))['bodies']:
    s = os.path.basename(e['stl'])[:-4]
    if s not in cache:
        bpy.ops.wm.stl_import(filepath=os.path.join(SRC, e['stl'])); o = bpy.context.object; me = o.data
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(me); bm.free()
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(28)); me.materials.clear(); me.materials.append(MATS[s]); cache[s] = me; bpy.data.objects.remove(o)
    o = bpy.data.objects.new(e['body'], cache[s]); bpy.context.collection.objects.link(o); o.scale = (MM,)*3
    x, y, z = e['offset_mm']; o.location = (x*MM, y*MM, z*MM); parts.append(o)
pivot = bpy.data.objects.new('pivot', None); bpy.context.collection.objects.link(pivot)
for o in parts: o.parent = pivot
CUT_X = 4.0
if SHOT == 'section':   # keep x < 4 mm, then turn the cut face toward the camera
    bpy.context.view_layer.update()
    cut = bpy.data.objects.new('cutter', bpy.data.meshes.new('cutter')); bpy.context.collection.objects.link(cut)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bm.to_mesh(cut.data); bm.free()
    cut.scale = (.2, .4, .4); cut.location = (CUT_X*MM+.1, 0, 0); cut.hide_render = True; cut.display_type = 'WIRE'; cut.parent = pivot
    bpy.context.view_layer.update()
    for o in list(parts):
        xs = [(o.matrix_world @ Vector(c)).x for c in o.bound_box]
        if min(xs) >= CUT_X*MM: bpy.data.objects.remove(o); parts.remove(o); continue
        if max(xs) > CUT_X*MM:
            o.data = o.data.copy(); m = o.modifiers.new('cut', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.object = cut
    pivot.rotation_euler = (0, 0, math.radians(-90))
if SHOT == 'rear': pivot.rotation_euler = (0, 0, math.radians(180))
if SHOT == 'under': pivot.rotation_euler = (0, math.radians(180), math.radians(180))
bpy.context.view_layer.update()
zlow = min((o.matrix_world @ Vector(c)).z for o in parts for c in o.bound_box)
pivot.location.z = -zlow + (.03 if SHOT == 'under' else 0)
bpy.context.view_layer.update()
zmin = 0 if SHOT == 'under' else min((o.matrix_world @ Vector(c)).z for o in parts for c in o.bound_box)

# seamless cove, one grey
R = .3; Y0 = .22
prof = [(-2, 0)]+[(Y0+R*math.sin(a), R-R*math.cos(a)) for a in [i*math.pi/80 for i in range(41)]]+[(Y0+R, 2.5)]
bm = bmesh.new(); A = [bm.verts.new((-3, y, z+zmin)) for y, z in prof]; B = [bm.verts.new((3, y, z+zmin)) for y, z in prof]
for i in range(len(prof)-1): bm.faces.new((A[i], B[i], B[i+1], A[i+1]))
me = bpy.data.meshes.new('cove'); bm.to_mesh(me); bm.free(); cv = bpy.data.objects.new('cove', me); bpy.context.collection.objects.link(cv)
for f in me.polygons: f.use_smooth = True
me.materials.append(mat('cove', os.environ.get('COVE', '#A7A39C'), .95, spec=.1))
w = bpy.data.worlds.new('w'); w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = lin('#B9B6B0'); bg.inputs[1].default_value = float(os.environ.get('AMB', .22)); sc.world = w
prod = bpy.data.collections.new('product')
for o in parts: prod.objects.link(o)
def soft(loc, look, sx, sy, p, col='#FFFFFF', only=False, spread=180):
    l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = lin(col)[:3]; l.spread = math.radians(spread)
    o = bpy.data.objects.new('l', l); bpy.context.collection.objects.link(o); o.location = loc; o.visible_camera = False
    o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if only: o.light_linking.receiver_collection = prod
mid = .06 if SHOT == 'under' else .012
k = 1
soft((-.42*k, -.16*k, .34*k+mid*.4), (0, 0, mid), .45, .32, 7.5*k*k, '#FFF8F0')
soft((.5*k, -.36*k, .16*k), (0, 0, mid), .5, .5, 1.3*k*k, '#EAF0FF')
soft((.12, .34, .10+mid), (0, 0, mid), .6, .06, 3.2*k, only=True)
soft((0, .06, .62+mid), (0, 0, mid), .55, .3, 2.2*k)
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co; cam.clip_start = .005
def aim(loc, look, lens, f=None):
    co.location = loc; d = Vector(look)-Vector(loc); co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens
    if f: cam.dof.use_dof = True; cam.dof.focus_distance = d.length; cam.dof.aperture_fstop = f
if SHOT == 'under': aim((.15, -.24, .27), (0, .002, .045), 70, 20)
if SHOT == 'rear': aim((.17, -.27, .105), (.004, .0, .012), 78, 18)
if SHOT == 'section': aim((.05, -.255, .075), (-.006, .0, .015), 90, 28)
if SHOT == 'edge': aim((.180, -.175, .095), (.050, -.004, .022), 100, 22)
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(os.environ.get('EXPO', -1.0))
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
print('DONE', OUT)
