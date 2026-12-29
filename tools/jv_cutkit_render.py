"""JV-TR01 cut kit: the trainer's 15 cut parts as solids, rendered in Blender Cycles.

Geometry: the closed outlines of the step-6 PARTS drawing in jv-pattern-study/index.html
(aria-label "JV-TR01 step 6"), scaled 2.083 mm per SVG unit (areas match sheet 12),
each part extruded to its MATERIAL + SKIVE SPEC thickness, EMBER colourway.
Backing parts sit under the part they support (25F under 25, 29R under 29, 02L under 02, 09R under 09),
lifted apart by LIFT so the layers read. Positions are laid out for the picture; outlines and gauges are not changed.
Perforations and T marks come from the same drawing. Nothing here is a photo of a cut part.

Lighting (Dec 23 b): low camera (32 deg), one large soft key from the left, fill about a tenth of it,
a back rim linked to the parts only, and a mat that darkens toward the back so far edges read.
Hero (to Dec 28): JV_DIST=1.6 ... OUT.png 40 1440x940 -> jv-pattern-study/img/jv-tr01-kit-lit.webp (now in the fold-out)
Hero (b186, Dec 29): JV_EXR=1 JV_DIST=1.6 JV_STUDIO=1 JV_KX=0.75 JV_KY=0.15 JV_KZ=1.5 JV_KMUL=0.5 JV_RIMMUL=1.5 JV_MORTAR=#ADAAA4 JV_LINE100=#A39F99 ... OUT.exr 64 1440x940,
  then python3 tools/jv_knee.py OUT.exr img/jv-tr01-kit-studio.webp -0.6 0.86 40,110,1400,900
Colourways: JV_CW=paper|ink|ember JV_DIST=1.6 ... OUT.png 40 1200x784 -> jv-pattern-study/img/jv-tr01-cw-<name>.webp

Run:  /usr/bin/python3.11 tools/jv_cutkit_render.py OUT.png [samples] [WxH]
"""
import re, sys, math
import bpy, bmesh
from shapely.geometry import Polygon
from shapely.validation import make_valid
from shapely.affinity import translate

HERE = __file__.rsplit('/tools/', 1)[0]
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/jv_cutkit.png'
SPP = int(sys.argv[2]) if len(sys.argv) > 2 else 96
W, H = (map(int, sys.argv[3].split('x')) if len(sys.argv) > 3 else (2400, 1800))
U = 0.002083  # metres per SVG unit
import os
ELEV = float(os.environ.get('JV_ELEV', 32)); DIST = float(os.environ.get('JV_DIST', 1.6)); LENS = float(os.environ.get('JV_LENS', 85))
KEY = float(os.environ.get('JV_KEY', 58)); RIM = float(os.environ.get('JV_RIM', 28))
STUDIO = os.environ.get('JV_STUDIO') == '1'  # b186 product light for the hero (see the light block)

src = open(HERE + '/jv-pattern-study/index.html', encoding='utf-8').read()
a = src.find('aria-label="JV-TR01 step 6"'); b = src.find('</svg>', a)
svg = src[a:b]

labels = [(float(x), float(y), t) for x, y, t in re.findall(r'<text[^>]*x="([\d.]+)" y="([\d.]+)"[^>]*>([^<]*)</text>', svg) if len(t) <= 4]
outlines, logos = [], []
for p in re.findall(r'<path([^>]*)>', svg):
    d = re.search(r'd="([^"]*)"', p).group(1)
    if 'Z' not in d:
        continue
    pts = [tuple(map(float, q.split(','))) for q in re.findall(r'[-\d.]+,[-\d.]+', d)]
    (logos if 'fill="rgb' in p else outlines).append(pts)
circles = [tuple(map(float, c)) for c in re.findall(r'<circle cx="([\d.]+)" cy="([\d.]+)" r="([\d.]+)"', svg)]
assert len(outlines) == 15 and len(labels) == 15, (len(outlines), len(labels))

# label order = outline order (01, 25, 25F, 11, 15, 29, 29R, 02, 02L, 11R, 26, 09, 37, 09R, 35)
names = [t for _, _, t in labels]

# thickness in mm and material per part (MATERIAL + SKIVE SPEC; EMBER colourway)
SPEC = {
    '01': (1.3, 'leather'), '29': (1.3, 'leather'), '09': (1.3, 'leather'),
    '11': (0.95, 'micro'), '15': (0.95, 'micro'), '35': (0.95, 'micro'), '37': (0.95, 'micro'),
    '02': (3.0, 'mesh'),
    '25': (0.8, 'tricot'), '26': (0.8, 'tricot'), '02L': (0.8, 'tricot'),
    '09R': (0.6, 'nonwoven'), '29R': (1.5, 'tpu'), '11R': (0.8, 'tpu'),
    '25F': (8.0, 'foam'),
}

def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1,)

# ---------- scene
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = SPP
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.film_transparent = False
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'None'
sc.view_settings.exposure = float(os.environ.get('JV_EXP', 0.0))
sc.cycles.max_bounces = 8

world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.012, 0.012, 0.013, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = 1.0

def mat(name, base, rough, spec=0.5, bump=None, trans=0.0, sheen=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = srgb(base)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Specular IOR Level'].default_value = spec
    bsdf.inputs['Transmission Weight'].default_value = trans
    bsdf.inputs['Sheen Weight'].default_value = sheen
    bsdf.inputs['Coat Weight'].default_value = coat
    if bump:
        scale, strength, kind = bump
        tc = nt.nodes.new('ShaderNodeTexCoord')
        if kind == 'voronoi':
            tx = nt.nodes.new('ShaderNodeTexVoronoi'); tx.inputs['Scale'].default_value = scale
            out = tx.outputs['Distance']
        elif kind == 'mesh':
            tx = nt.nodes.new('ShaderNodeTexVoronoi'); tx.inputs['Scale'].default_value = scale
            tx.feature = 'DISTANCE_TO_EDGE'; out = tx.outputs['Distance']
        else:
            tx = nt.nodes.new('ShaderNodeTexNoise'); tx.inputs['Scale'].default_value = scale
            tx.inputs['Detail'].default_value = 6; out = tx.outputs['Fac']
        nt.links.new(tc.outputs['Object'], tx.inputs['Vector'])
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength
        bp.inputs['Distance'].default_value = 0.0004
        nt.links.new(out, bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], bsdf.inputs['Normal'])
    return m

# colourway (COLOURWAY LOGIC on the page): body + counter take the colour, overlays stay ink,
# lining stays paper, T is the contrast hit.  JV_CW=ember (default, the hero) | paper | ink
CW = os.environ.get('JV_CW', 'ember')
BODY, TLOGO = {'ember': ('#FF5A1F', '#F2EEE6'), 'paper': ('#F2EEE6', '#FF5A1F'), 'ink': ('#0B0B0C', '#FF5A1F')}[CW]
M = {
    'leather': mat('leather', BODY, 0.42, 0.5, (2600, 0.18, 'voronoi'), coat=0.08),
    'micro': mat('micro', '#141416', 0.78, 0.25, (4000, 0.05, 'noise')),
    'mesh': mat('mesh', '#17181A', 0.85, 0.2, (900, 0.55, 'mesh')),
    'tricot': mat('tricot', '#F2EEE6', 0.88, 0.3, (5000, 0.06, 'noise'), sheen=0.3),
    'nonwoven': mat('nonwoven', '#8C8A84', 0.95, 0.2, (3000, 0.12, 'noise')),
    'tpu': mat('tpu', '#DCD6CA', 0.32, 0.5, None, trans=0.35),
    'foam': mat('foam', '#E6D7A6', 1.0, 0.0, None),
    'logo': mat('logo', TLOGO, 0.6, 0.4),
}

def poly_of(pts):
    pg = Polygon([(x * U, -y * U) for x, y in pts]).simplify(0.00008, preserve_topology=True)
    pg = make_valid(pg)
    if pg.geom_type != 'Polygon':
        pg = max(pg.geoms, key=lambda g: g.area)
    # smooth the 0.1-unit quantisation steps of the drawing (about 0.2 mm) so side walls shade clean:
    # round-trip offset, then two Chaikin passes
    pg = pg.buffer(0.0008, join_style=1, quad_segs=6).buffer(-0.0016, join_style=1, quad_segs=6).buffer(0.0008, join_style=1, quad_segs=6)
    if pg.geom_type != 'Polygon':
        pg = max(pg.geoms, key=lambda g: g.area)
    ext = pg.exterior; step = 0.0012  # even 1.2 mm spacing, so the edge bevel keeps one width all round
    ring = [tuple(ext.interpolate(i * ext.length / max(8, int(ext.length / step))).coords[0]) for i in range(max(8, int(ext.length / step)))]
    # Gaussian along the outline (sigma about 2 mm) takes out the drawing's low wobble that read as banding
    import numpy as np
    R = np.array(ring); n = len(R); sig = 0.002 / step; k = int(3 * sig) + 1
    wts = np.exp(-0.5 * (np.arange(-k, k + 1) / sig) ** 2); wts /= wts.sum()
    R = sum(w * np.roll(R, -o, axis=0) for o, w in zip(range(-k, k + 1), wts))
    ring = [tuple(r) for r in R]
    for _ in range(1):
        nr = []
        for i in range(len(ring)):
            (x0, y0), (x1, y1) = ring[i], ring[(i + 1) % len(ring)]
            nr += [(0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1), (0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1)]
        ring = nr
    return Polygon(ring).buffer(0)

def solid(name, pg, z0, t, material, bevel=0.00025):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    ring = list(pg.exterior.coords)[:-1]
    if Polygon(ring).exterior.is_ccw is False:
        ring = ring[::-1]
    vb = [bm.verts.new((x, y, z0)) for x, y in ring]
    vt = [bm.verts.new((x, y, z0 + t)) for x, y in ring]
    bm.faces.new(vb[::-1]); bm.faces.new(vt)
    n = len(ring)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vb[i], vb[j], vt[j], vt[i]))
    bm.normal_update(); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    ob.data.materials.append(material)
    bv = ob.modifiers.new('bv', 'BEVEL'); bv.width = min(bevel, t * 0.4); bv.segments = 3
    bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(50); bv.harden_normals = False
    bv.use_clamp_overlap = True
    # flat shading: wall faces are 0.6 mm wide (below a pixel at hero size), and smooth normals across
    # the long top n-gon streaked the 8 mm foam wall
    for f in me.polygons:
        f.use_smooth = False
    return ob

# picture layout: top-left corner of each part in mm (x right, y down) and its lift; None = resting on the mat
LIFT = 34.0
LAY = {'01': (0, 0, 0), '25F': (303, 4, 0), '25': (300, 0, LIFT), '29R': (308, 168, 0), '29': (305, 165, LIFT * .8),
       '11R': (492, 140, 0), '02L': (305, 290, 0), '02': (304, 289, LIFT * .8), '26': (482, 285, 0), '11': (10, 318, 0),
       '15': (155, 330, 0), '09R': (315, 404, 0), '09': (311, 400, LIFT * .7), '37': (432, 388, 0), '35': (492, 398, 0)}
# macro only: JV_MOVE='11:dx,dy,dz' (mm) slides one part, e.g. an overlay laid across the vamp to compare finishes
for mv in filter(None, os.environ.get('JV_MOVE', '').split(';')):
    k, v = mv.split(':'); ddx, ddy, ddz = map(float, v.split(','))
    LAY[k] = (LAY[k][0] + ddx, LAY[k][1] + ddy, LAY[k][2] + ddz)
shift = {}
parts = {}
for nm, pts in zip(names, outlines):
    t_mm, mk = SPEC[nm]
    pg = poly_of(pts)
    lx, ly, lz = LAY[nm]; bx = pg.bounds; dx, dy = lx / 1000 - bx[0], -ly / 1000 - bx[3]
    shift[nm] = (dx, dy, lz / 1000); pg = translate(pg, dx, dy)
    parts[nm] = (solid('P' + nm, pg, lz / 1000, t_mm / 1000, M[mk], 0.0004 if mk == 'foam' else 0.00025), pg, t_mm / 1000)

# perforations through 01 (circles from the drawing; r 0.35 u = 0.73 mm)
cut = None
for cx, cy, r in circles:
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r * U, depth=0.01, location=(cx * U + shift['01'][0], -cy * U + shift['01'][1], 0))
    o = bpy.context.active_object
    bpy.ops.object.transform_apply(location=True, scale=True)
    if cut is None:
        cut = o
    else:
        cut.data  # join
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); cut.select_set(True)
        bpy.context.view_layer.objects.active = cut; bpy.ops.object.join()
if cut is not None:
    host = '01'  # all perforations sit on the vamp of part 01
    ob = parts[host][0]
    bo = ob.modifiers.new('perf', 'BOOLEAN'); bo.object = cut; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
    # boolean before bevel so the holes get the edge round too
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_move_to_index(modifier='perf', index=0)
    cut.hide_render = True; cut.hide_viewport = True

# T marks (EMBER: paper T), raised 0.25 mm on the part they sit on
logo_pgs = []
for i, pts in enumerate(logos):
    pg = poly_of(pts)
    host = max(parts, key=lambda k: translate(parts[k][1], -shift[k][0], -shift[k][1]).intersection(pg).area)
    pg = translate(pg, shift[host][0], shift[host][1]); logo_pgs.append(pg)
    t_host = parts[host][2] + shift[host][2]
    solid('T%d' % i, pg, t_host - 0.00005, 0.0003, M['logo'], 0.00008)

# ---------- cutting mat with a 10 mm grid
minx = min(p[1].bounds[0] for p in parts.values()); maxx = max(p[1].bounds[2] for p in parts.values())
miny = min(p[1].bounds[1] for p in parts.values()); maxy = max(p[1].bounds[3] for p in parts.values())
cxm, cym = (minx + maxx) / 2, (miny + maxy) / 2
bpy.ops.mesh.primitive_plane_add(size=1, location=(cxm, cym, -0.0002))
matob = bpy.context.active_object; matob.scale = (3.2, 3.2, 1)
mm = bpy.data.materials.new('mat'); mm.use_nodes = True; nt = mm.node_tree
bsdf = nt.nodes['Principled BSDF']; bsdf.inputs['Roughness'].default_value = 0.72
bsdf.inputs['Specular IOR Level'].default_value = 0.3
tc = nt.nodes.new('ShaderNodeTexCoord')
br = nt.nodes.new('ShaderNodeTexBrick'); br.offset = 0.0; br.squash = 1.0
br.inputs['Scale'].default_value = 1.0
br.inputs['Brick Width'].default_value = 0.010; br.inputs['Row Height'].default_value = 0.010
br.inputs['Mortar Size'].default_value = 0.00035; br.inputs['Mortar Smooth'].default_value = 0.2
br.inputs['Color1'].default_value = srgb('#A8A298'); br.inputs['Color2'].default_value = srgb('#A8A298')
br.inputs['Mortar'].default_value = srgb('#9F988D')
br2 = nt.nodes.new('ShaderNodeTexBrick'); br2.offset = 0.0; br2.squash = 1.0
br2.inputs['Brick Width'].default_value = 0.10; br2.inputs['Row Height'].default_value = 0.10
br2.inputs['Mortar Size'].default_value = 0.0007
br2.inputs['Color1'].default_value = (1, 1, 1, 1); br2.inputs['Color2'].default_value = (1, 1, 1, 1)
br2.inputs['Mortar'].default_value = (0, 0, 0, 1)
nt.links.new(tc.outputs['Object'], br.inputs['Vector']); nt.links.new(tc.outputs['Object'], br2.inputs['Vector'])
mix2 = nt.nodes.new('ShaderNodeMix'); mix2.data_type = 'RGBA'  # every 100 mm a warmer line
nt.links.new(br2.outputs['Fac'], mix2.inputs['Factor'])
nt.links.new(br.outputs['Color'], mix2.inputs[6]); mix2.inputs[7].default_value = srgb('#938B7F')
grad = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], grad.inputs[0])
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -0.04; mr.inputs['From Max'].default_value = 0.22
mr.inputs['To Min'].default_value = 1.0; mr.inputs['To Max'].default_value = 0.42
nt.links.new(grad.outputs['Y'], mr.inputs['Value'])
mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
nt.links.new(mix2.outputs[2], mul.inputs[6])
cm = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(mr.outputs[0], cm.inputs[0]); nt.links.new(mr.outputs[0], cm.inputs[1]); nt.links.new(mr.outputs[0], cm.inputs[2])
nt.links.new(cm.outputs[0], mul.inputs[7])
nt.links.new(mul.outputs[2], bsdf.inputs['Base Color'])
matob.data.materials.append(mm)
if STUDIO:
    # b186: a cleaner neutral mat (less warm dust), graded darker toward the back so far edges read
    br.inputs['Color1'].default_value = srgb('#B4B1AB'); br.inputs['Color2'].default_value = srgb('#B4B1AB')
    br.inputs['Mortar'].default_value = srgb(os.environ.get('JV_MORTAR', '#A6A39D')); mix2.inputs[7].default_value = srgb(os.environ.get('JV_LINE100', '#9C9892'))
    mr.inputs['To Max'].default_value = float(os.environ.get('JV_BACK', 0.34))
if os.environ.get('JV_TGT'):
    # macro: a darker mat so the #0B0B0C parts read black against it, and less sheen on the matte microfibre
    mr.inputs['To Min'].default_value = float(os.environ.get('JV_MATK', 1.0)); mr.inputs['To Max'].default_value = float(os.environ.get('JV_MATK', 1.0))
    M['micro'].node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = float(os.environ.get('JV_MSPEC', 0.25))

# labels: part numbers in paper ink on the mat or on the part they sit on
fnt = bpy.data.fonts.load('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf') if __import__('os').path.exists('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf') else None
from shapely.geometry import Point
lab_ink = mat('labink', '#F2EEE6', 0.6, 0.3); lab_dark = mat('labdark', '#0B0B0C', 0.6, 0.3)
from shapely.ops import polylabel
from shapely.geometry import box as sbox
def place(nm):
    """Label inside the part when a 16 mm text box fits there, else on the mat just below it."""
    pg = parts[nm][1]; n = len(nm)
    for lg in logo_pgs:
        pg = pg.difference(lg.buffer(0.006))
    if pg.geom_type != 'Polygon':
        pg = max(pg.geoms, key=lambda g: g.area)
    for size in (() if nm in ('25F', '29R', '02L', '09R') else (0.022, 0.018, 0.015, 0.012)):
        w, h = 0.62 * size * n + 0.003, size * 0.8 + 0.003
        c = polylabel(pg, tolerance=0.0005)
        if pg.contains(sbox(c.x - w / 2, c.y - h / 2, c.x + w / 2, c.y + h / 2)):
            return c.x, c.y, parts[nm][2] + shift[nm][2], size, (SPEC[nm][1] in ('tricot', 'foam', 'tpu', 'nonwoven') or (CW == 'paper' and SPEC[nm][1] == 'leather'))
    pg = parts[nm][1]; minx_, miny_, maxx_, _ = pg.bounds
    xs = pg.intersection(sbox(minx_, miny_, maxx_, miny_ + 0.004)).centroid.x
    return xs, miny_ - 0.014, 0.0, 0.016, True
for nm in names:
    x, y, z, size, light_bg = place(nm)
    cu = bpy.data.curves.new('L' + nm, 'FONT'); cu.body = nm; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    if fnt: cu.font = fnt
    ob = bpy.data.objects.new('L' + nm, cu); ob.location = (x, y, z + 0.00004)
    sc.collection.objects.link(ob); cu.materials.append(lab_dark if light_bg else lab_ink)
    print('LABEL', nm, round(x, 3), round(y, 3), 'on part' if z else 'on mat')

# ---------- camera + light
cam = bpy.data.cameras.new('cam'); cam.lens = LENS; cam.sensor_width = 36
camob = bpy.data.objects.new('cam', cam); sc.collection.objects.link(camob); sc.camera = camob
elev = math.radians(ELEV); dist = DIST  # low camera: the part walls and the gap under each lifted layer show
tgt = (cxm, cym + 0.035, 0.006)
# macro mode (b94): JV_TGT='x,y' in metres in the picture layout (top view: x right, y down is negative),
# with JV_ELEV/JV_DIST/JV_LENS for the close camera and JV_AZ (deg) to swing it round the target
MACRO = os.environ.get('JV_TGT')
if MACRO:
    tx, ty = map(float, MACRO.split(','))
    tgt = (tx, ty, 0.001)
AZ = math.radians(float(os.environ.get('JV_AZ', 0)))
camob.location = (tgt[0] + dist * math.cos(elev) * math.sin(AZ), tgt[1] - dist * math.cos(elev) * math.cos(AZ), tgt[2] + dist * math.sin(elev))
d = camob.location.copy(); import mathutils
dirv = mathutils.Vector(tgt) - d
camob.rotation_euler = dirv.to_track_quat('-Z', 'Y').to_euler()
cam.dof.use_dof = False

def area(name, loc, size, power, color=(1, 1, 1), look=tgt, shape='RECTANGLE', sy=None):
    L = bpy.data.lights.new(name, 'AREA'); L.energy = power; L.size = size; L.color = color
    L.shape = shape
    if sy: L.size_y = sy
    o = bpy.data.objects.new(name, L); sc.collection.objects.link(o); o.location = loc
    v = mathutils.Vector(look) - mathutils.Vector(loc); o.rotation_euler = v.to_track_quat('-Z', 'Y').to_euler()
    return o

# product-photo light: one large soft key low from the left (long readable shadows off every gauge),
# a fill about a tenth of it from camera right, and a back rim linked to the parts only so it draws
# their far edges without washing the mat
if MACRO:
    # macro: the same three lights, scaled in to the close target so the key rakes low across the grain
    # and the leather's soft gloss shows against the matte microfibre
    lx, ly = tgt[0], tgt[1]
    # a satin coat, not a lacquer: 12 GU leather spreads the softbox into a wide soft band
    M['leather'].node_tree.nodes['Principled BSDF'].inputs['Coat Roughness'].default_value = 0.22
    for nd in M['leather'].node_tree.nodes:  # deeper pebble so the grain reads at page size
        if nd.type == 'BUMP':
            nd.inputs['Strength'].default_value = float(os.environ.get('JV_GRAIN', 0.18))
    area('key', (lx - 0.85, ly + 0.30, 0.42), 0.6, KEY * float(os.environ.get('JV_MKEY', 0.22)), color=(1.0, 0.97, 0.92), look=tgt, sy=0.35)
    area('fill', (lx + 0.7, ly - 0.6, 0.45), 0.7, KEY * 0.024, look=tgt)
    rim = area('rim', (lx + 0.25, ly + 0.55, 0.16), 0.35, RIM * 0.3, color=(1.0, 0.98, 0.95), look=tgt, sy=0.12)
elif STUDIO:
    # b186 product light: a smaller, closer key so each lifted part throws a crisp-edged contact shadow,
    # fill under a tenth of it, a low back rim on the non-leather parts (on the flat leather it mirrors as a pink sheen)
    # and a long strip box behind the kit for the leather's 12 GU sheen
    area('key', (cxm - float(os.environ.get('JV_KX', 1.05)), cym + float(os.environ.get('JV_KY', 0.42)), float(os.environ.get('JV_KZ', 0.95))), float(os.environ.get('JV_KSIZE', 0.45)), KEY * float(os.environ.get('JV_KMUL', 0.75)), color=(1.0, 0.97, 0.93), sy=0.3)
    area('fill', (cxm + 1.6, cym - 1.3, 0.9), 1.4, KEY * float(os.environ.get('JV_FILL', 0.05)))
    rim = area('rim', (cxm + 0.35, cym + 1.05, 0.22), 0.9, RIM * float(os.environ.get('JV_RIMMUL', 1.3)), color=(1.0, 0.99, 0.97), sy=0.12)
else:
    area('key', (cxm - 1.7, cym + 0.55, 1.15), 1.3, KEY, color=(1.0, 0.97, 0.92), sy=0.8)
    area('fill', (cxm + 1.6, cym - 1.3, 0.9), 1.4, KEY * 0.09)
    rim = area('rim', (cxm + 0.55, cym + 1.25, 0.32), 0.7, RIM, color=(1.0, 0.98, 0.95), sy=0.2)
pc = bpy.data.collections.new('parts')
for o in list(sc.collection.objects):
    # leather is left out: the low rim put a pink sheen on its coat and broke the EMBER orange
    if o.type in (('MESH',) if STUDIO else ('MESH', 'FONT')) and o is not matob and not (o.type == 'MESH' and o.data.materials and o.data.materials[0].name == 'leather'):
        pc.objects.link(o)
rim.light_linking.receiver_collection = pc
if MACRO:
    # a broad softbox behind the target, placed for this camera's reflection and linked to the parts
    # (leather included): the 12 GU leather picks up a soft sheen, the 6 GU microfibre stays matte
    pc2 = bpy.data.collections.new('parts_all')
    for o in list(sc.collection.objects):
        if o.type == 'MESH' and o is not matob and not (o.data.materials and o.data.materials[0].name == 'logo'):
            pc2.objects.link(o)
    for o in list(pc.objects):  # the T keeps its chip colour: no rim on it in the macro
        if o.type == 'MESH' and o.data.materials and o.data.materials[0].name == 'logo':
            pc.objects.unlink(o)
    cl = mathutils.Vector(camob.location); t3 = mathutils.Vector(tgt)
    refl = t3 + mathutils.Vector((-(cl.x - t3.x), -(cl.y - t3.y), cl.z - t3.z)).normalized() * 0.9
    sb = area('sheen', tuple(refl), float(os.environ.get('JV_SBW', 0.7)), KEY * float(os.environ.get('JV_SHEEN', 0.05)), color=(1.0, 0.98, 0.95), look=tgt, sy=0.07)
    sb.light_linking.receiver_collection = pc2

sc.render.filepath = OUT
sc.render.image_settings.file_format = 'PNG'
if os.environ.get('JV_EXR') == '1':   # b186: linear EXR so tools/jv_knee.py can roll highlights off above a knee
    sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'
bpy.ops.render.render(write_still=True)
print('WROTE', OUT)
