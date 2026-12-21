"""TIGRE SY-5000 · hardware edition (renders). Tigre Studio 2026.
A concept enclosure built around the Tinkercad circuit on the SY-5000 page: Arduino Uno R3, eight keys,
four 10 kOhm pots under knurled knobs, MODE button, piezo and LED. Every part is placed from the same
pin list as the wiring sheet; the Uno is drawn at its real 68.6 x 53.4 mm footprint.
STUDIO=1 (Dec 21 2026): seamless grey cove, key softbox, weak fill, product-only strip rim, top card, a knob softbox
    on the hero camera's mirror line, gloss clear-coated knobs with a 1.2 mm domed top, flat pad-printed legends.
    Run with VIEW=Standard EXPO=-1.4 so #FF5A1F stays #FF5A1F. Same camera and light for every colourway.
usage: python3 tools/sy5000_hw_render.py <hero|exploded|top|macro> <out.png> [res_x] [res_y] [spp]
env WAY=paper|ink|tigre|sage picks the colourway (body colours change; the knob/C-key function code never does).
env LENS / FSTOP / VIEW / EXPO (optional) adjust the hero camera and colour transform. The page opener is
    WAY=tigre LENS=64 FSTOP=14 VIEW=Standard EXPO=-1.1 ... hero img 2000 1500  (4:3, so phones show the whole box)
"""
import sys, math, os
import bpy, bmesh
from mathutils import Vector

SHOT = sys.argv[1]; OUT = sys.argv[2]
RX = int(sys.argv[3]) if len(sys.argv) > 3 else 1920
RY = int(sys.argv[4]) if len(sys.argv) > 4 else 1200
SPP = int(sys.argv[5]) if len(sys.argv) > 5 else 96
MM = 0.001
WAY = os.environ.get('WAY', 'paper')
STUDIO = os.environ.get('STUDIO') == '1'   # Dec 21 2026 studio set: cove, softboxes, gloss knobs, flat pad-printed legends
# colourways: shell, tray, split line, keys, key-C, legends, sweep, sweep grid
WAYS = {
    'paper': dict(shell='#F2EEE6', tray='#0B0B0C', split='#FF5A1F', keys='#E4DED2', keyC='#FF5A1F', ink='#0B0B0C', sweep='#9C9488', grid='#867E71'),
    'ink':   dict(shell='#1B1B1E', tray='#0B0B0C', split='#FF5A1F', keys='#2B2B2F', keyC='#FF5A1F', ink='#F2EEE6', sweep='#8F8A82', grid='#7C776F'),
    'tigre': dict(shell='#FF5A1F', tray='#0B0B0C', split='#F2EEE6', keys='#F2EEE6', keyC='#0B0B0C', ink='#0B0B0C', sweep='#2A2A2E', grid='#38383D'),
    'sage':  dict(shell='#7F8C78', tray='#26292A', split='#FF5A1F', keys='#E4DED2', keyC='#FF5A1F', ink='#F2EEE6', sweep='#D9D2C5', grid='#C3BBAD'),
}
WC = WAYS[WAY]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0]

def mat(name, col, rough=0.5, metal=0.0, coat=0.0, emit=0.0, sss=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat
    if emit:
        b.inputs['Emission Color'].default_value = lin(col); b.inputs['Emission Strength'].default_value = emit
    return m

def grained(name, col, rough=0.62, scale=2600, strength=0.08):
    """moulded plastic with a fine texture (MT-11000-ish), so the paper shell does not read as CG white"""
    m = mat(name, col, rough); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 6
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = 0.0002
    nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

M = dict(
    paper=grained('paper shell', WC['shell']), ink=grained('ink tray', WC['tray'], 0.55), orange=mat('orange', WC['split'], 0.42), legend=mat('legend', WC['ink'], 0.85 if STUDIO else 0.5),
    keys=grained('key caps', WC['keys'], 0.5, strength=0.05), keyO=mat('key C', WC['keyC'], 0.45), accent=mat('accent', '#FF5A1F', 0.42), modeink=grained('mode cap', '#0B0B0C', 0.5),
    blue=mat('knob blue', '#2F5BFF', 0.38), green=mat('knob green', '#1FA35C', 0.38), white=mat('knob white', '#F4F1EA', 0.4), orangeK=mat('knob orange', '#FF5A1F', 0.38),
    alu=mat('aluminium', '#C9CCD1', 0.28, 1.0), dark=mat('grille dark', '#151517', 0.7), led=mat('LED', '#FF5A1F', 0.2, emit=6.0),
    pcb=mat('Uno PCB', '#0E6E8A', 0.45, coat=0.3), hdr=mat('header', '#111113', 0.5), gold=mat('pins', '#D9B45A', 0.25, 1.0),
    tact=mat('tact', '#2A2A2D', 0.5), perf=mat('perfboard', '#C9A46A', 0.6), steel=mat('steel', '#9EA2A8', 0.3, 1.0), cable=mat('wire', '#FF5A1F', 0.5))
if STUDIO:
    # gloss ABS knobs: low roughness plus a clear coat, so the knob-top softbox reads as a shape
    for k, h in (('blue', '#2F5BFF'), ('green', '#1FA35C'), ('white', '#F4F1EA'), ('orangeK', '#FF5A1F')):
        M[k] = mat('knob ' + k, h, 0.12, coat=0.7)
        M[k].node_tree.nodes['Principled BSDF'].inputs['Coat Roughness'].default_value = 0.04
    M['pointerD'] = mat('pointer dark', '#0B0B0C', 0.35); M['pointerL'] = mat('pointer light', '#F4F1EA', 0.35)
    # low-sheen grain on shell, tray and keys: a white specular sheen is what pulled the Tigre orange off its hex
    for k in ('paper', 'keys', 'keyO', 'orange'):
        bs = M[k].node_tree.nodes['Principled BSDF']; bs.inputs['Specular IOR Level'].default_value = float(os.environ.get('SPEC', 0.18))
        bs.inputs['Roughness'].default_value = max(bs.inputs['Roughness'].default_value, 0.68)

def put(ob, m):
    ob.data.materials.append(m); return ob

def rbox(name, cx, cy, cz, sx, sy, sz, r, m, seg=6):
    """rounded box centred at cx,cy with bottom at cz (all mm)"""
    bpy.ops.mesh.primitive_cube_add(location=(cx * MM, cy * MM, (cz + sz / 2) * MM)); ob = bpy.context.object; ob.name = name
    ob.scale = (sx / 2 * MM, sy / 2 * MM, sz / 2 * MM); bpy.ops.object.transform_apply(scale=True)
    bv = ob.modifiers.new('bevel', 'BEVEL'); bv.width = r * MM; bv.segments = seg; bv.limit_method = 'ANGLE'
    bpy.ops.object.shade_smooth(); return put(ob, m)

def cyl(name, cx, cy, cz, r, h, m, n=64, bevel=0.3):
    bpy.ops.mesh.primitive_cylinder_add(radius=r * MM, depth=h * MM, vertices=n, location=(cx * MM, cy * MM, (cz + h / 2) * MM)); ob = bpy.context.object; ob.name = name
    if bevel:
        bv = ob.modifiers.new('bevel', 'BEVEL'); bv.width = bevel * MM; bv.segments = 3; bv.limit_method = 'ANGLE'
    bpy.ops.object.shade_smooth(); return put(ob, m)

def knurled(name, cx, cy, cz, r, h, m, ridges=60, depth=0.45):
    """knurled knob: a straight-knurl skirt (alternating radii), a smooth domed top and an engraved pointer"""
    bm = bmesh.new(); n = ridges * 2
    rings = []
    for z, sc_ in ((0.0, 1.0), (h * 0.78, 1.0)):
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n; rr = (r if i % 2 == 0 else r - depth) * sc_
            ring.append(bm.verts.new((cx * MM + rr * MM * math.cos(a), cy * MM + rr * MM * math.sin(a), (cz + z) * MM)))
        rings.append(ring)
    for i in range(n):
        j = (i + 1) % n; bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i]))
    bm.faces.new(list(reversed(rings[0])))
    top = bm.faces.new(rings[1])
    bmesh.ops.inset_region(bm, faces=[top], thickness=0.7 * MM, depth=0)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); put(ob, m)
    if STUDIO:
        # shallow domed top, 1.2 mm crown: the curve is what draws the softbox as a shape on every knob
        zt = cz + h * 0.78; R2 = r - 0.7; c = 1.6
        bpy.ops.mesh.primitive_uv_sphere_add(radius=R2 * MM, segments=96, ring_count=48, location=(cx * MM, cy * MM, (zt - 0.4) * MM))
        cap = bpy.context.object; cap.scale.z = c / R2; cap.name = name + ' cap'; bpy.ops.object.transform_apply(scale=True)
        bpy.ops.object.shade_smooth(); put(cap, m)
        # paint-filled engraved pointer, wrapped flush onto the dome
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=4, y_subdivisions=40, size=1, location=(cx * MM, (cy + r * 0.45) * MM, (zt + 2.0) * MM))
        pt = bpy.context.object; pt.name = name + ' pointer'; pt.scale = (0.9 * MM, r * 0.72 * MM, 1); bpy.ops.object.transform_apply(scale=True)
        sw = pt.modifiers.new('wrap', 'SHRINKWRAP'); sw.target = cap; sw.wrap_method = 'PROJECT'; sw.use_negative_direction = True; sw.use_project_z = True; sw.offset = 0.03 * MM
        bpy.ops.object.shade_smooth(); put(pt, M['pointerL'] if m in (M['blue'], M['green']) else M['pointerD'])
        return ob
    # domed cap
    bpy.ops.mesh.primitive_uv_sphere_add(radius=(r - 0.9) * MM, segments=64, ring_count=32, location=(cx * MM, cy * MM, (cz + h * 0.78 - (r - 0.9) * 0.82) * MM))
    cap = bpy.context.object; cap.scale.z = 0.32; cap.name = name + ' cap'
    bpy.ops.object.shade_smooth(); put(cap, m)
    # pointer line
    rbox(name + ' pointer', cx, cy + r * 0.45, cz + h * 0.78 + 0.25, 0.9, r * 0.75, 0.8, 0.3, M['modeink'] if m is not M['blue'] and m is not M['green'] else M['white'], seg=2)
    return ob

def label(txt, x, y, z, size, m, rot=0.0, align='LEFT'):
    bpy.ops.object.text_add(location=(x * MM, y * MM, z * MM)); t = bpy.context.object
    t.data.body = txt; t.data.size = size * MM; t.data.extrude = 0.08 * MM; t.data.align_x = align
    if STUDIO:   # pad-printed: flat ink, no extrude, a touch larger, sitting 0.03 mm on the shell
        t.data.extrude = 0; t.data.size = size * 1.3 * MM; t.location.z = (z + 0.08) * MM; t.data.fill_mode = 'BOTH'
        f = '/usr/share/fonts/opentype/inter/Inter-' + ('ExtraBold' if size >= 5 else 'Bold') + '.otf'
        if os.path.exists(f): t.data.font = bpy.data.fonts.load(f, check_existing=True)
    t.rotation_euler = (0, 0, rot); put(t, m); return t

# ------------------------------------------------------------------ geometry (mm). Body 168 x 96, tray 10 mm + shell 16 mm
W, D, HT, HS = 168, 96, 10, 16
LIFT = 70 if SHOT == 'exploded' else 0           # exploded: shell and its parts rise together
UNO_LIFT = 16 if SHOT == 'exploded' else 0
Z_TOP = HT + HS + LIFT

def shell_parts():
    rbox('tray', 0, 0, 0, W, D, HT, 8, M['ink'])
    sl = rbox('split line', 0, 0, HT - 0.5, W - 5.0, D - 5.0, 1.0, 6.0, M['orange'], seg=4)
    cut = rbox('split cut', 0, 0, HT - 2, W - 12, D - 12, 4, 3, M['orange'], seg=2)
    bo = sl.modifiers.new('ring', 'BOOLEAN'); bo.object = cut; bo.operation = 'DIFFERENCE'; cut.hide_render = True; cut.hide_viewport = True
    rbox('shell', 0, 0, HT + LIFT, W, D, HS, 8, M['paper'])
    # feet
    for fx in (-70, 70):
        for fy in (-36, 36): cyl('foot', fx, fy, -1.6, 5, 1.8, M['dark'], bevel=0.6)
    # piezo grille: 5 x 5 holes
    for i in range(5):
        for j in range(5):
            cyl('grille', -75.4 + i * 4.2, 13 + j * 4.2, Z_TOP - 0.6, 1.1, 0.8, M['dark'], n=24, bevel=0)
    # LED (D13) and MODE (D10)
    cyl('LED bezel', -67, -2, Z_TOP - 0.2, 3.4, 0.9, M['alu'])
    bpy.ops.mesh.primitive_uv_sphere_add(radius=2.3 * MM, location=(-67 * MM, -2 * MM, (Z_TOP + 0.7) * MM)); led = bpy.context.object; led.scale.z = 0.8; bpy.ops.object.shade_smooth(); put(led, M['led'])
    cyl('MODE', -67, -22, Z_TOP - 0.2, 6.2, 3.2, M['modeink'], bevel=0.8)
    cyl('MODE ring', -67, -22, Z_TOP - 0.3, 7.6, 0.8, M['accent'] if WAY != 'tigre' else M['legend'], bevel=0.3)
    # four knobs on A0..A3: octave, vibrato, decay, tempo (blue, green, white, orange, like the phone)
    for i, m in enumerate((M['blue'], M['green'], M['white'], M['orangeK'])):
        x = -26 + i * 30
        cyl('knob collar', x, 20, Z_TOP - 0.2, 11.2, 0.8, M['alu'])
        knurled(f'knob {i}', x, 20, Z_TOP + 0.6, 9.5, 11, m)
    # eight keys D2..D9; C keys in orange
    for i in range(8):
        x = -45.5 + i * 16.4
        rbox('key well', x, -24, Z_TOP - 0.4, 15.0, 26.0, 0.6, 2.6, M['modeink'], seg=3)
        rbox(f'key {i}', x, -24, Z_TOP + 0.2, 13.6, 24.4, 3.6, 2.2, M['keyO'] if i in (0, 7) else M['keys'])
    # wordmark + micro-type, printed
    label('SY-5000', -78, -44 + 2.5, Z_TOP, 5.2, M['legend'])
    for i, t in enumerate(('OCT', 'VIB', 'DEC', 'TMP')):
        label(t, -26 + i * 30, 6.8, Z_TOP, 2.4, M['legend'], align='CENTER')
    for i, t in enumerate(('C', 'D', 'E', 'F', 'G', 'A', 'B', 'C')):
        label(t, -45.5 + i * 16.4, -40.2, Z_TOP, 2.4, M['legend'], align='CENTER')
    label('MODE', -67, -32.6, Z_TOP, 2.8 if STUDIO else 2.2, M['legend'], align='CENTER')
    # orange top stripe (Tigre accent)
    rbox('accent', -40, 41.0, Z_TOP - 0.1, 60, 1.4, 0.3, 0.6, M['accent'] if WAY != 'tigre' else M['legend'], seg=2)

def internals():
    z0 = 3 + UNO_LIFT
    # Arduino Uno R3: 68.6 x 53.4 x 1.6 mm board, headers along both long edges, USB-B and barrel jack on the back edge
    ux, uy = 30, -6
    rbox('Uno', ux, uy, z0, 68.6, 53.4, 1.6, 1.5, M['pcb'], seg=3)
    rbox('USB-B', ux - 26, uy + 26.7 - 3, z0 + 1.6, 12, 16, 11, 0.6, M['steel'], seg=2)
    rbox('DC jack', ux + 18, uy + 26.7 - 4, z0 + 1.6, 9, 13.5, 11, 0.6, M['hdr'], seg=2)
    rbox('MCU', ux - 4, uy - 6, z0 + 1.6, 35, 7.5, 3.6, 0.4, M['hdr'], seg=2)
    for (hx, hy, ln) in ((ux - 2, uy + 24.5, 56), (ux - 2, uy - 24.5, 44)):
        rbox('header', hx, hy, z0 + 1.6, ln, 2.6, 8.4, 0.2, M['hdr'], seg=1)
        for k in range(int(ln / 2.54)):
            cyl('pin', hx - ln / 2 + 1.27 + k * 2.54, hy, z0 + 1.6 + 8.0, 0.32, 0.6, M['gold'], n=8, bevel=0)
    # key board: perfboard with eight 12 mm tact switches, sitting under the keys
    rbox('key perfboard', 11.9, -24, 6 + LIFT * 0.5, 134, 22, 1.6, 1, M['perf'], seg=2)
    for i in range(8):
        x = -45.5 + i * 16.4
        rbox('tact', x, -24, 7.6 + LIFT * 0.5, 12, 12, 3.4, 0.6, M['tact'], seg=2)
        cyl('tact stem', x, -24, 11 + LIFT * 0.5, 3.2, 2.2, M['tact'], bevel=0.3)
    # four 10 kOhm pots with knurled shafts under the knobs
    for i in range(4):
        x = -26 + i * 30
        rbox('pot', x, 20, 6 + LIFT * 0.5, 16, 16, 7, 1, M['steel'], seg=2)
        cyl('pot shaft', x, 20, 13 + LIFT * 0.5, 3, 9, M['alu'], bevel=0.2)
    # piezo disc
    cyl('piezo', -67, 21.4, 5 + LIFT * 0.5, 13.5, 2.4, M['hdr'], bevel=0.4)
    cyl('piezo brass', -67, 21.4, 7.4 + LIFT * 0.5, 11, 0.3, M['gold'], bevel=0)

before = set(bpy.data.objects); shell_parts()
if SHOT == 'exploded':
    # slide the lid back as well as up, so the pots, keyboard and Uno read in one view
    for ob in set(bpy.data.objects) - before:
        if ob.name.split('.')[0] not in ('tray', 'split line', 'split cut', 'foot'): ob.location.y += 0.05
internals()

# ------------------------------------------------------------------ studio: paper sweep, grid on the floor (Tarka-ish), soft key
def sweep():
    bpy.ops.mesh.primitive_plane_add(size=4, location=(0, 0, -1.8 * MM)); fl = bpy.context.object
    m = mat('floor', WC['sweep'], 0.85); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); br = nt.nodes.new('ShaderNodeTexBrick')
    br.inputs['Scale'].default_value = 1.0; br.inputs['Mortar Size'].default_value = 0.0007; br.offset = 0.0; br.squash = 1.0
    br.inputs['Brick Width'].default_value = 0.024; br.inputs['Row Height'].default_value = 0.024
    br.inputs['Color1'].default_value = lin(WC['sweep']); br.inputs['Color2'].default_value = lin(WC['sweep']); br.inputs['Mortar'].default_value = lin(WC['grid'])
    nt.links.new(tc.outputs['Object'], br.inputs['Vector']); nt.links.new(br.outputs['Color'], b.inputs['Base Color'])
    fl.data.materials.append(m)
    bpy.ops.mesh.primitive_plane_add(size=4, location=(0, 0.42, 0)); wl = bpy.context.object; wl.rotation_euler = (math.radians(90), 0, 0); wl.data.materials.append(m)
    w = bpy.data.worlds.new('w'); w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = lin(WC['sweep']); bg.inputs['Strength'].default_value = 0.12; sc.world = w

def area(name, loc, look, size, power, col='#FFFFFF', sy=None):
    l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.energy = power; l.color = lin(col)[:3]
    if sy: l.shape = 'RECTANGLE'; l.size_y = sy
    ob = bpy.data.objects.new(name, l); bpy.context.collection.objects.link(ob); ob.location = loc
    ob.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

def cam(loc, look, lens, fstop=None):
    c = bpy.data.cameras.new('cam'); c.lens = lens; c.clip_start = 0.005
    ob = bpy.data.objects.new('cam', c); bpy.context.collection.objects.link(ob)
    ob.location = loc; d = Vector(look) - Vector(loc); ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); sc.camera = ob
    if fstop: c.dof.use_dof = True; c.dof.focus_distance = d.length; c.dof.aperture_fstop = fstop

def cove(col):
    """seamless studio cove: floor, 0.22 m radius bend, back wall; one neutral grey for every colourway"""
    prof = [(-1.2, 0.0)] + [(0.16 + 0.22 * math.sin(a), 0.22 - 0.22 * math.cos(a)) for a in [i * math.pi / 2 / 24 for i in range(25)]] + [(0.38, 1.2)]
    bm = bmesh.new(); A = []; B = []
    for (y, z) in prof:
        A.append(bm.verts.new((-1.5, y, z - 1.8 * MM))); B.append(bm.verts.new((1.5, y, z - 1.8 * MM)))
    for i in range(len(prof) - 1): bm.faces.new((A[i], B[i], B[i + 1], A[i + 1]))
    me = bpy.data.meshes.new('cove'); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('cove', me); bpy.context.collection.objects.link(ob)
    for f in me.polygons: f.use_smooth = True
    ob.data.materials.append(mat('cove', col, 0.9))
    w = bpy.data.worlds.new('w'); w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = lin(col); bg.inputs['Strength'].default_value = 0.05; sc.world = w

PRODUCT = [o for o in bpy.data.objects if o.type in ('MESH', 'FONT')]
def linked(ob, who='product'):
    """light only the product (rims must not paint the cove) or only the knob tops (the knob softbox must not wash the shell)"""
    col = bpy.data.collections.get(who) or bpy.data.collections.new(who)
    if not col.objects:
        for o in PRODUCT:
            cap = o.name.startswith('knob ') and (' cap' in o.name or 'pointer' in o.name)
            if who == 'product' or (who == 'knobs' and o.name.startswith('knob ') and 'collar' not in o.name) or (who == 'nocaps' and not cap): col.objects.link(o)
        if who == 'nocaps':
            for o in bpy.data.objects:
                if o.name in ('cove', 'grey card'): col.objects.link(o)
    ob.light_linking.receiver_collection = col

def softbox(name, loc, look, sx, sy, power, col='#FFFFFF', product_only=False, knobs_only=False, skip_caps=False):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = power; l.color = lin(col)[:3]
    ob = bpy.data.objects.new(name, l); bpy.context.collection.objects.link(ob); ob.location = loc
    ob.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); ob.visible_camera = False
    if product_only: linked(ob)
    if knobs_only: linked(ob, 'knobs')
    if skip_caps: linked(ob, 'nocaps')   # the gloss knob tops see only the knob softbox, so its shape reads even on the white knob
    return ob

if STUDIO:
    cove('#8C8984')
    # neutral grey bounce card, front right, so the orange shell is not the only thing the white knob sees
    bpy.ops.mesh.primitive_plane_add(size=0.40, location=(0.26, -0.10, 0.10)); gc = bpy.context.object; gc.name = 'grey card'
    gc.rotation_euler = (Vector((0, 0, 0.03)) - Vector(gc.location)).to_track_quat('Z', 'Y').to_euler(); gc.data.materials.append(mat('grey card', '#BDBDBD', 0.9))
    gc.visible_camera = False; gc.visible_shadow = False
    softbox('key', tuple(float(v) for v in os.environ.get('KEYP', '-0.34,-0.12,0.24').split(',')), (0, 0, 0.01), 0.40, 0.26, float(os.environ.get('KEYW', 15)), '#FFFFFF', skip_caps=True)
    softbox('fill', (0.40, -0.30, 0.10), (0, 0, 0.01), 0.50, 0.50, 0.7, '#FFFFFF')
    softbox('rim', (0.10, 0.30, 0.07), (0, 0, 0.01), 0.50, 0.04, 3.0, '#FFFFFF', product_only=True)
    softbox('top card', (0.0, 0.0, 0.55), (0, 0, 0), 0.50, 0.30, float(os.environ.get('TOPW', 1.5)), '#FFFFFF', skip_caps=True)
    # knob softbox: placed on the mirror of the hero camera about the knob tops, so its shape lands on every knob
    # dim cap fill: lifts the gloss knob domes so the white knob reads white, not chrome
    softbox('cap fill', (0.05, -0.05, 0.45), (0.02, 0.02, 0.037), 0.40, 0.40, float(os.environ.get('CAPW', 1.2)), '#FFFFFF', knobs_only=True)
    softbox('knob box', (-0.16, 0.30, 0.25), (0.02, 0.02, 0.037), 0.22, 0.09, float(os.environ.get('KNOBW', 6)), '#FFFFFF', knobs_only=True)
else:
    sweep()
    area('key', (-0.32, -0.36, 0.42), (0, 0, 0.01), 0.45, 9, '#FFF3E4')
    area('fill', (0.42, -0.2, 0.18), (0, 0, 0.01), 0.5, 2.5, '#E6EEFF')
    area('top', (0.02, 0.06, 0.6), (0, 0, 0), 0.6, 5, '#FFFFFF', sy=0.3)
    area('rim', (0.25, 0.35, 0.2), (0, 0, 0.02), 0.2, 3.5, '#FFD8B0')

sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6; sc.render.resolution_x = RX; sc.render.resolution_y = RY
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(os.environ.get('EXPO', -0.55))
if os.environ.get('VIEW'): sc.view_settings.look = 'None'; sc.view_settings.view_transform = os.environ['VIEW']

if SHOT == 'hero':
    cam((0.19, -0.29, 0.2), (0.004, -0.004, 0.012), float(os.environ.get('LENS', 70)), fstop=float(os.environ.get('FSTOP', 6.3)))
if SHOT == 'exploded':
    cam((0.25, -0.33, 0.44), (0.004, 0.004, 0.05), 56)
if SHOT == 'macro' and not STUDIO:
    cam((0.075, -0.115, 0.105), (0.012, 0.012, 0.03), 90, fstop=7.1)
if SHOT == 'macro' and STUDIO:
    # knob, key and split line in one frame: the tempo knob, the top C key and the front-right corner of the split
    cam(tuple(float(v) for v in os.environ.get('MCAM', '0.16,-0.15,0.085').split(',')), tuple(float(v) for v in os.environ.get('MLOOK', '0.05,-0.012,0.016').split(',')), float(os.environ.get('MLENS', 85)), fstop=float(os.environ.get('MF', 9)))
if SHOT == 'top':
    cam((0.0, -0.035, 0.52), (0.0, -0.003, 0.0), 60)

os.makedirs(os.path.dirname(OUT) or '.', exist_ok=True)
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print('DONE', OUT)
