"""TIGRE SY-5000 HW-01 · renders from the CAD solids (Dec 22 2026). Tigre Studio.
Reads the per-part STLs and placement.json exported from the CAD assembly (mm, Z up) and renders them in Blender Cycles.
usage: python3.11 tools/sy5000_cad_render.py <export_dir> <hero|exploded|macro> <out.png> [W H spp]
"""
import sys, os, json, math
import bpy, bmesh
from mathutils import Vector
SRC, SHOT, OUT = sys.argv[1:4]
W, H, SPP = [int(v) for v in (sys.argv[4:7] or (2000, 1500, 96))]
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
# WAY=paper|ink|tigre|sage (Dec 2026): the page's four colourways (SY_CW in full/index.html) on these same CAD parts
WAY = os.environ.get('WAY', '')
if WAY:
    sh, tr, sp, ke, kc, lg = dict(paper=('#F2EEE6', '#0B0B0C', '#FF5A1F', '#E4DED2', '#FF5A1F', '#0B0B0C'), ink=('#1B1B1E', '#0B0B0C', '#FF5A1F', '#2B2B2F', '#FF5A1F', '#F2EEE6'),
        tigre=('#FF5A1F', '#0B0B0C', '#F2EEE6', '#F2EEE6', '#0B0B0C', '#0B0B0C'), sage=('#7F8C78', '#26292A', '#FF5A1F', '#E4DED2', '#FF5A1F', '#0B0B0C'))[WAY]
    MATS.update(lid=mat('lid way', sh, .55, spec=.25, grain=.08), tray=mat('tray way', tr, .5, grain=.08), gasket=mat('split way', sp, .6), key=mat('keys way', ke, .5, grain=.05), key_c=mat('keyc way', kc, .5, grain=.05), legends=mat('legend way', lg, .7))
# exploded: one vertical axis, lift per body in mm
def lift(b):
    if SHOT != 'exploded': return 0
    for keys, z in ((('knob', 'pointer'), 168), (('mode_ring', 'mode_cap', 'led_bezel', 'collar'), 150), (('lid_screw',), -34), (('lid', 'legends', 'strip'), 118), (('insert',), 104),
                    (('key_frame',), 90), (('key_',), 146), (('grille',), 98), (('board_screw',), 78),
                    (('control', 'switch', 'stem', 'pot', 'shaft', 'led', 'piezo'), 58), (('uno_screw',), 40), (('uno',), 26), (('gasket',), 12), (('foot',), -14)):
        if any(b.startswith(k) for k in keys): return z
    return 0
cache = {}; parts = []
for e in json.load(open(os.path.join(SRC, 'placement.json')))['bodies']:
    s = e['stl']; stem = e.get('stem') or os.path.basename(s)[:-4]
    if s not in cache:
        bpy.ops.wm.stl_import(filepath=os.path.join(SRC, e['stl'])); o = bpy.context.object; me = o.data
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(me); bm.free()
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(28)); me.materials.clear(); me.materials.append(MATS[stem]); cache[s] = me; bpy.data.objects.remove(o)
    o = bpy.data.objects.new(e['body'], cache[s]); bpy.context.collection.objects.link(o); o.scale = (MM,)*3
    x, y, z = e['offset_mm']; o.location = (x*MM, y*MM, (z+lift(e['body']))*MM); parts.append(o)
bpy.context.view_layer.update()
zmin = min((o.matrix_world @ Vector(c)).z for o in parts for c in o.bound_box)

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
mid = .085 if SHOT == 'exploded' else .012
k = 1.9 if SHOT == 'exploded' else 1
soft((-.42*k, -.16*k, .34*k+mid*.4), (0, 0, mid), .45, .32, 7.5*k*k, '#FFF8F0')
soft((.5*k, -.36*k, .16*k), (0, 0, mid), .5, .5, 1.3*k*k, '#EAF0FF')
soft((.12, .34, .10+mid), (0, 0, mid), .6, .06, 3.2*k, only=True)
soft((0, .06, .62+mid), (0, 0, mid), .55, .3, 2.2*k)
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co; cam.clip_start = .005
def aim(loc, look, lens, f=None):
    co.location = loc; d = Vector(look)-Vector(loc); co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens
    if f: cam.dof.use_dof = True; cam.dof.focus_distance = d.length; cam.dof.aperture_fstop = f
if SHOT == 'hero': aim((.20, -.30, .215), (.002, -.004, .008), float(os.environ.get('LENS', 66)), 16)
if SHOT == 'macro': aim((.165, -.155, .095), (.052, -.01, .018), 85, 14)
if SHOT == 'exploded': aim((.40, -.66, .43), (0, 0, .079), 80)
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(os.environ.get('EXPO', -1.0))
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
if SHOT == 'exploded':   # callout anchors, as fractions of the frame
    from bpy_extras.object_utils import world_to_camera_view as wv
    an = {}
    for o in parts:
        c = sum((o.matrix_world @ Vector(v) for v in o.bound_box), Vector())/8; p = wv(sc, co, c); an[o.name] = [round(p.x, 4), round(1-p.y, 4)]
    json.dump(an, open(OUT+'.json', 'w'))
print('DONE', OUT)
