"""BASECAMP BC-01 · renders from the CAD solids (Dec 23 2026). Tigre Studio.
Reads one STL per body (mm, Z up, front toward -Y), exported from the 3D Builds design 'BASECAMP BC-01 radio'.
usage: python3.11 tools/basecamp_cad_render.py <stl_dir> <hero|exploded|back|clay> <out.png> [W H spp]
Writes <out.png>.json with the projected centre of each numbered group (for callouts).
STLs (Dec 31): the CAD command's model.export to a .json with fine:true, then tools/tg3_built_parts.py built.json <stl_dir>.
"""
import sys, os, json, math, glob
import bpy, bmesh
from mathutils import Vector
SRC, SHOT, OUT = sys.argv[1:4]
W, H, SPP = [int(v) for v in (sys.argv[4:7] or (2000, 1600, 64))]
MM = .001; EX = SHOT == 'exploded'; CLAY = SHOT == 'clay'
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene

def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]+[1]
def mat(n, col, rough=.5, metal=0, coat=0, spec=.4, grain=0, scale=2600, trans=0, sss=0, emit=0, emit_col=None):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .1; b.inputs['Specular IOR Level'].default_value = spec
    b.inputs['Transmission Weight'].default_value = trans; b.inputs['Subsurface Weight'].default_value = sss
    if emit:
        b.inputs['Emission Color'].default_value = lin(emit_col or col); b.inputs['Emission Strength'].default_value = emit
    if grain:
        n1 = nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = scale; n1.inputs['Detail'].default_value = 4
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = grain; bp.inputs['Distance'].default_value = .0001
        nt.links.new(n1.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
SAND = mat('sand', '#DDD4C2', .62, spec=.3, grain=.18, scale=1800)
GRAPH = mat('graphite', '#222326', .5, spec=.35, grain=.08)
ORANGE = mat('orange', '#FF5A1F', .45, spec=.25, grain=.1)
CREAM_INK = mat('cream_ink', '#F1ECE1', .55, spec=.3)
INK = mat('ink', '#1A1A1C', .55, spec=.3)
ALU = mat('alu', '#C9CBCD', .3, 1)
GRAPH_AN = mat('graph_an', '#3A3C40', .38, .6, grain=.06)
CREAM = mat('cream', '#F1ECE1', .45, spec=.3)
RED = mat('red', '#E8321A', .55, spec=.25)
STEEL = mat('steel', '#9A9DA1', .35, 1)
RUBBER = mat('rubber', '#202124', .85, spec=.2)
DIFF = mat('diffuser', '#EFE6D2', .35, sss=.4, emit=float(os.environ.get('LANT', '0.22')), emit_col='#FFD9A0')
PCB = mat('pcb', '#1D3B33', .45, spec=.3)
CHIP = mat('chip', '#141416', .4)
CAN = mat('can', '#B9BDC3', .32, 1)
CELL = mat('cell', '#FF5A1F', .3, coat=.6)
CONE = mat('cone', '#18181A', .75, spec=.2)
LEDM = mat('led', '#FF8A3D', .3, emit=4)
M = dict(shell=SAND, back_cover=SAND, faceplate=GRAPH, face_print=CREAM_INK, speaker_plate=ORANGE, plate_print=INK, back_print=INK,
         dial=ALU, dial_cap=GRAPH_AN, dial_mark=ORANGE, key_light=ORANGE, key_radio=CREAM, key_bezels=ALU, band_slider=ORANGE, leds=LEDM,
         lantern_collar=ALU, lantern_diffuser=DIFF, lantern_cap=GRAPH_AN, lantern_ring=ORANGE, lantern_led=PCB, sos_key=RED, sos_ring=ALU,
         crank_hub=ALU, crank_arm=GRAPH_AN, crank_knob=ORANGE, crank_motor=STEEL, feet=RUBBER, driver=CONE, board=PCB, components=CHIP,
         radio_module=CAN, cells=CELL)
def pick(n):
    if n[:2] in ('fs', 'ps', 'bs') and n[2:].isdigit(): return STEEL
    return M[n]
# exploded view: one axis per group (mm); numbers match the callouts on the page
GROUP = {'dial': 1, 'dial_cap': 1, 'dial_mark': 1, 'key_light': 1, 'key_radio': 1, 'key_bezels': 1, 'band_slider': 1,
         'ps1': 2, 'ps2': 2, 'ps3': 2, 'ps4': 2, 'fs1': 2, 'fs2': 2, 'fs3': 2, 'fs4': 2,
         'speaker_plate': 3, 'plate_print': 3, 'faceplate': 4, 'face_print': 4, 'leds': 4, 'driver': 5, 'board': 6, 'components': 6, 'radio_module': 6,
         'shell': 7, 'feet': 7, 'cells': 8, 'back_cover': 9, 'back_print': 9, 'bs1': 9, 'bs2': 9, 'bs3': 9, 'bs4': 9,
         'crank_hub': 10, 'crank_arm': 10, 'crank_knob': 10, 'crank_motor': 10,
         'lantern_collar': 11, 'lantern_diffuser': 11, 'lantern_cap': 11, 'lantern_ring': 11, 'lantern_led': 11, 'sos_key': 12, 'sos_ring': 12}
OFF = {1: (0, -200, 0), 2: (0, -168, 0), 3: (0, -150, 0), 4: (0, -118, 0), 5: (0, -82, 0), 6: (0, -48, 0), 7: (0, 0, 0), 8: (0, 40, 100),
       9: (0, 118, 0), 10: (70, 30, 0), 11: (0, 0, 70), 12: (0, 0, 46)}
SUB = {'ps1': (0, -16, 0), 'ps2': (0, -16, 0), 'ps3': (0, -16, 0), 'ps4': (0, -16, 0), 'bs1': (0, 22, 0), 'bs2': (0, 22, 0), 'bs3': (0, 22, 0), 'bs4': (0, 22, 0),
       'crank_motor': (-40, -30, 0), 'lantern_cap': (0, 0, 18), 'lantern_ring': (0, 0, 18), 'lantern_led': (0, 0, -10), 'cells': (0, 0, 0),
       'components': (0, 0, 0), 'leds': (0, 14, 0)}
parts = []
for f in sorted(glob.glob(os.path.join(SRC, '*.stl'))):
    n = os.path.basename(f)[:-4]
    bpy.ops.wm.stl_import(filepath=f, global_scale=MM); o = bpy.context.object; o.name = n; me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bm.to_mesh(me); bm.free()
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(32))
    me.materials.clear(); me.materials.append(pick(n))
    if EX:
        g = GROUP[n]; d = Vector(OFF[g]) + Vector(SUB.get(n, (0, 0, 0))); o.location += d * MM
    o['grp'] = GROUP[n]; parts.append(o)
if not EX and SHOT != 'back':
    for o in parts:
        if o.name in ('board', 'components', 'radio_module', 'cells', 'crank_motor', 'driver', 'lantern_led'): o.hide_render = True
if SHOT == 'back':
    for o in parts: o.rotation_euler.z = math.pi
if CLAY:
    CL = mat('clay', '#ECE8E0', .7, spec=.25)
    for o in parts: o.data.materials.clear(); o.data.materials.append(CL)

# ---- studio: Tigre grid cove, a shade greyer than the page paper, falling darker toward the back
FLOOR = os.environ.get('FLOOR', '#E3DED4'); GRIDC = '#CDC6B9'
def cove():
    bm = bmesh.new()
    prof = [(-1.6, 0.0)] + [(0.18 + 0.28*math.sin(math.radians(90*i/24)), 0.28 - 0.28*math.cos(math.radians(90*i/24))) for i in range(25)] + [(0.46, 1.6)]
    rows = [[bm.verts.new((x, y, z)) for (y, z) in prof] for x in (-2, 2)]
    for j in range(len(prof)-1): bm.faces.new((rows[0][j], rows[1][j], rows[1][j+1], rows[0][j+1]))
    me = bpy.data.meshes.new('cyc'); bm.to_mesh(me); o = bpy.data.objects.new('cyc', me); sc.collection.objects.link(o)
    for p in me.polygons: p.use_smooth = True
    m = bpy.data.materials.new('floor'); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; b = N['Principled BSDF']
    b.inputs['Roughness'].default_value = .85; b.inputs['Specular IOR Level'].default_value = .2
    tc = N.new('ShaderNodeTexCoord'); br = N.new('ShaderNodeTexBrick'); br.offset = 0; br.squash = 1
    br.inputs['Scale'].default_value = 1; br.inputs['Brick Width'].default_value = .02; br.inputs['Row Height'].default_value = .02; br.inputs['Mortar Size'].default_value = .00025
    for k in ('Color1', 'Color2'): br.inputs[k].default_value = lin(FLOOR)
    br.inputs['Mortar'].default_value = lin(GRIDC); L.new(tc.outputs['Object'], br.inputs['Vector'])
    # contact shadow helper: ambient occlusion darkens the floor under the feet
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = float(os.environ.get('AOD', '.03')); ao.samples = 16
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0; mr.inputs['From Max'].default_value = 1; mr.inputs['To Min'].default_value = float(os.environ.get('AOMIN', '.35')); mr.inputs['To Max'].default_value = 1
    L.new(ao.outputs['AO'], mr.inputs['Value'])
    mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
    L.new(br.outputs['Color'], mul.inputs['A']); L.new(mr.outputs['Result'], mul.inputs['B']); L.new(mul.outputs['Result'], b.inputs['Base Color'])
    o.data.materials.append(m); return o
cy = cove()
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True
wd.node_tree.nodes['Background'].inputs['Color'].default_value = lin('#D9D3C7'); wd.node_tree.nodes['Background'].inputs['Strength'].default_value = float(os.environ.get('WSTR', '0.06'))
prod = bpy.data.collections.new('prod'); sc.collection.children.link(prod)
for o in parts:
    for c in o.users_collection: c.objects.unlink(o)
    prod.objects.link(o)
def area(name, loc, size, energy, col='#ffffff', tgt=(0, 0, .08), sx=None, link=False, shape='RECTANGLE'):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = shape; l.size = size
    if sx: l.size_y = sx
    l.energy = energy; l.color = lin(col)[:3]
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if link: o.light_linking.receiver_collection = prod
    return o
K = float(os.environ.get('KEY', '7'))
LS = os.environ.get('LIGHTSET', 'dec23')
E = lambda k, d: float(os.environ.get(k, d))
if LS == 'product':
    # Dec 31 product light (manual-page hero: LIGHTSET=product AOMIN=.2 AOD=.04 FLOOR=#C9C3B7 WSTR=.03 EXP=-.1, 2000x1600, 80 spp): one big soft key from front-left above, so the front and top read lit and the crank-side face
    # falls into shade (front/top about 1.8x the crank side); fill at 0.15 of the key's power, from the shaded side; a thin rim from behind-right linked to the product only, drawing the
    # shell's back edge on the shaded side (keep it in front of the cove wall at y=.46 or it is blocked); no top light.
    area('key', (E('KX', '-.45'), E('KY', '-.38'), E('KZ', '.62')), E('KS', '.7'), K, tgt=(0, 0, .07), sx=E('KSY', '.5'))
    area('fill', (.62, -.3, .14), .5, K*E('FILL', '.15'), '#EEF3FF')
    area('rim', (E('RX', '.07'), E('RY', '.40'), E('RZ', '.03')), E('RS', '.08'), K*E('RIM', '12'), tgt=(.06, 0, E('RTZ', '.06')), sx=E('RSY', '.2'), link=True)
    area('rim2', (-.4, .38, .38), .2, K*E('RIM2', '.3'), tgt=(-.02, 0, .1), link=True)
    if E('BOUNCE', '0') > 0:
        # Dec 31 b250: a low white bounce card in front, linked to the product only, lifts the lower shell and the front bezel
        # (they read ~45% grey) without brightening the cove or flattening the key/crank-side ratio
        area('bounce', (E('BX', '.05'), -.55, E('BZ', '.02')), E('BS', '.6'), K*E('BOUNCE', '0'), '#FFF6EA', tgt=(0, 0, .06), sx=.25, link=True)
elif True:
    area('key', (-.5, -.42, .55), .55, K, tgt=(0, 0, .07), sx=.4)
    area('fill', (.62, -.3, .18), .5, K*.08, '#EEF3FF')
    area('rim', (.35, .45, .3), .22, K*.9, tgt=(.02, 0, .1), link=True)
    area('rim2', (-.4, .38, .38), .2, K*.5, tgt=(-.02, 0, .1), link=True)
    area('top', (0, .05, .7), .3, K*.25, tgt=(0, 0, .1), link=True)
# lantern glow
lb = bpy.data.lights.new('lant', 'POINT'); lb.energy = float(os.environ.get('LANTW', '0.15')); lb.color = lin('#FFD2A0')[:3]; lb.shadow_soft_size = .008
lo = bpy.data.objects.new('lant', lb); sc.collection.objects.link(lo); lo.location = (-.038 if SHOT == 'back' else .038, 0, .135 + (.07 if EX else 0))

cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
def look(loc, tgt, lens, f=None):
    co.location = loc; d = Vector(tgt)-Vector(loc); co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens
    if f: cam.dof.use_dof = True; cam.dof.aperture_fstop = f; cam.dof.focus_distance = d.length
if SHOT in ('hero', 'clay'): look((.40, -.64, .27), (.006, 0, .088), 85, 11)
elif SHOT == 'back': look((-.44, -.62, .30), (-.004, 0, .085), 85, 11)
elif SHOT == 'exploded': look((.86, -.42, .44), (-.005, -.02, .095), 70, 22)
sc.render.resolution_x = W; sc.render.resolution_y = H
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 8; sc.cycles.transmission_bounces = 8
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = os.environ.get('LOOK', 'None'); sc.view_settings.exposure = float(os.environ.get('EXP', '0'))
# callout anchors
from bpy_extras.object_utils import world_to_camera_view as w2c
sc.view_layers[0].update(); A = {}
for g in sorted(set(GROUP.values())):
    pts = [o.matrix_world @ Vector(v) for o in parts if o['grp'] == g and not o.hide_render for v in o.bound_box]
    if not pts: continue
    c = sum(pts, Vector())/len(pts); p = w2c(sc, co, c); A[g] = [round(p.x, 4), round(1-p.y, 4)]
O = {}
for o in parts:
    if o.hide_render: continue
    bb = [o.matrix_world @ Vector(v) for v in o.bound_box]; c = sum(bb, Vector())/8
    # the cells: anchor on the right cell's visible end, not the pair's middle
    if o.name == 'cells': c = Vector((max(v.x for v in bb) - .008, c.y, c.z))
    p = w2c(sc, co, c); O[o.name] = [round(p.x, 4), round(1-p.y, 4)]
A['obj'] = O
json.dump(A, open(os.path.abspath(OUT)+'.json', 'w'))
if os.environ.get('EXR'):
    # Dec 31 b250: scene-linear EXR, toned by tools/tg3_hero_tone.py (EXPO stops, soft knee) so the cream can be lifted
    # about 1/3 stop without the lit top clipping; the view exposure is then ignored
    sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'
sc.render.filepath = os.path.abspath(OUT); bpy.ops.render.render(write_still=True)
