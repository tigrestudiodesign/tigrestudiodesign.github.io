"""Arepa.AI premium still life: kraft takeaway bag (folded top + seal), 12 oz tinto cup, griddled arepas.
Geometry built here in Blender; print art from tools/arepa_print_art.py. Cycles.
usage: python3 tools/arepa_still_render.py <art_dir> <hero|bag|cup> <out.png> [W H spp]
"""
import sys, math, os
import bpy, bmesh
from mathutils import Vector

ART, SHOT, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
W = int(sys.argv[4]) if len(sys.argv) > 4 else 2560
H = int(sys.argv[5]) if len(sys.argv) > 5 else 1600
SPP = int(sys.argv[6]) if len(sys.argv) > 6 else 128

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)


def newmat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes['Principled BSDF']


def kraft(name, ink_img=None):
    """unbleached kraft: warm brown, long fibres (stretched noise), fine tooth bump; optional one-ink print"""
    m, nt, b = newmat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (520, 40, 520)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    fib = nt.nodes.new('ShaderNodeTexNoise'); fib.inputs['Scale'].default_value = 1.0; fib.inputs['Detail'].default_value = 8
    nt.links.new(mp.outputs['Vector'], fib.inputs['Vector'])
    blot = nt.nodes.new('ShaderNodeTexNoise'); blot.inputs['Scale'].default_value = 140; blot.inputs['Detail'].default_value = 6; nt.links.new(tc.outputs['Object'], blot.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = lin('#9C7046'); ramp.color_ramp.elements[1].color = lin('#C59866')
    mix = nt.nodes.new('ShaderNodeMath'); mix.operation = 'MULTIPLY_ADD'; mix.inputs[1].default_value = .55
    nt.links.new(fib.outputs['Fac'], mix.inputs[0]); nt.links.new(blot.outputs['Fac'], mix.inputs[2])
    nt.links.new(mix.outputs[0], ramp.inputs['Fac'])
    base = ramp.outputs['Color']
    if ink_img:
        tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(ink_img); tx.image.colorspace_settings.name = 'Non-Color'
        tx.extension = 'CLIP'
        uv = nt.nodes.new('ShaderNodeUVMap'); nt.links.new(uv.outputs['UV'], tx.inputs['Vector'])
        # ink sits in the paper: slightly mottled coverage
        cov = nt.nodes.new('ShaderNodeMath'); cov.operation = 'MULTIPLY'; nt.links.new(tx.outputs['Color'], cov.inputs[0])
        mott = nt.nodes.new('ShaderNodeMapRange'); mott.inputs['To Min'].default_value = .96; nt.links.new(fib.outputs['Fac'], mott.inputs['Value'])
        nt.links.new(mott.outputs['Result'], cov.inputs[1])
        mc = nt.nodes.new('ShaderNodeMix'); mc.data_type = 'RGBA'; mc.inputs['B'].default_value = lin('#1533B8')
        nt.links.new(cov.outputs[0], mc.inputs['Factor']); nt.links.new(base, mc.inputs['A']); base = mc.outputs['Result']
    nt.links.new(base, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .86; b.inputs['Specular IOR Level'].default_value = .2
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .32; bp.inputs['Distance'].default_value = .0005
    nt.links.new(fib.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def img_mat(name, path, rough=.45, alpha=False, coat=0.):
    m, nt, b = newmat(name)
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(path)
    uv = nt.nodes.new('ShaderNodeUVMap'); nt.links.new(uv.outputs['UV'], tx.inputs['Vector'])
    nt.links.new(tx.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat
    if alpha: nt.links.new(tx.outputs['Alpha'], b.inputs['Alpha'])
    b.inputs['Specular IOR Level'].default_value = .18
    return m


def plain(name, col, rough=.5, coat=0., sss=0., metal=0.):
    m, nt, b = newmat(name); b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Metallic'].default_value = metal
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (1, .5, .25)
    return m


def arepa_mat():
    """griddled masa: golden crust, plancha char patches (big noise) and toasted pintas (voronoi), dry crumb bump"""
    m, nt, b = newmat('arepa')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    crumb = nt.nodes.new('ShaderNodeTexNoise'); crumb.inputs['Scale'].default_value = 260; crumb.inputs['Detail'].default_value = 12; crumb.inputs['Roughness'].default_value = .75
    nt.links.new(tc.outputs['Object'], crumb.inputs['Vector'])
    patch = nt.nodes.new('ShaderNodeTexNoise'); patch.inputs['Scale'].default_value = 24; patch.inputs['Detail'].default_value = 6; patch.inputs['Roughness'].default_value = .6
    nt.links.new(tc.outputs['Object'], patch.inputs['Vector'])
    pr = nt.nodes.new('ShaderNodeMapRange'); pr.inputs['From Min'].default_value = .48; pr.inputs['From Max'].default_value = .66
    nt.links.new(patch.outputs['Fac'], pr.inputs['Value'])
    vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 140; nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
    vr = nt.nodes.new('ShaderNodeMapRange'); vr.inputs['From Min'].default_value = .0; vr.inputs['From Max'].default_value = .12
    vr.inputs['To Min'].default_value = .85; vr.inputs['To Max'].default_value = 0; nt.links.new(vor.outputs['Distance'], vr.inputs['Value'])
    mx2 = nt.nodes.new('ShaderNodeMath'); mx2.operation = 'MAXIMUM'; nt.links.new(pr.outputs['Result'], mx2.inputs[0]); nt.links.new(vr.outputs['Result'], mx2.inputs[1])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); r = ramp.color_ramp
    r.elements[0].position = .25; r.elements[0].color = lin('#95581F'); r.elements[1].position = .85; r.elements[1].color = lin('#CC913F')
    nt.links.new(crumb.outputs['Fac'], ramp.inputs['Fac'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); c2 = cr.color_ramp
    c2.elements[0].position = 0; c2.elements[0].color = (0, 0, 0, 1); c2.elements[1].position = 1; c2.elements[1].color = (1, 1, 1, 1)
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['B'].default_value = lin('#4A2410')
    nt.links.new(mx2.outputs[0], mx.inputs['Factor']); nt.links.new(ramp.outputs['Color'], mx.inputs['A'])
    nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .78; b.inputs['Specular IOR Level'].default_value = .25
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .6; bp.inputs['Distance'].default_value = .0015
    nt.links.new(crumb.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


CLAY = os.environ.get('CLAY') == '1'
M_KRAFT = kraft('kraft'); M_KRAFT_INK = kraft('kraft ink', os.path.join(ART, 'bag_ink.png'))
M_SEAL = img_mat('seal', os.path.join(ART, 'seal.png'), .5, alpha=True)
M_CUP = img_mat('cup wrap', os.path.join(ART, 'cup_wrap.png'), .42, coat=.15)
M_LID = plain('lid', '#1737D2', .32, coat=.3)
M_CUPIN = plain('cup inside', '#F4EBDD', .5)
M_COFFEE = plain('tinto', '#1C0E07', .08)
M_AREPA = arepa_mat()
M_CHEESE = plain('queso', '#F7F1E2', .55, sss=.4)
M_CLAY = plain('clay', '#C9C4BC', .7)
M_CLAY_SEAL = img_mat('clay seal', os.path.join(ART, 'seal.png'), .7, alpha=True)
_n = M_CLAY_SEAL.node_tree; _b = _n.nodes['Principled BSDF']
for _l in list(_b.inputs['Base Color'].links): _n.links.remove(_l)
_b.inputs['Base Color'].default_value = lin('#C9C4BC')


def link(o, m):
    if CLAY: m = M_CLAY_SEAL if m is M_SEAL else M_CLAY
    o.data.materials.clear(); o.data.materials.append(m); return o


def paper(o, lift=0.):
    """soft creases and a slight belly on the front: about 1 mm, only on the front face so the dimensions hold"""
    from mathutils import noise as NZ
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=90 if lift else 60, use_grid_fill=True)
    for v in bm.verts:
        w = o.matrix_world @ v.co
        if w.y < -.044:
            e = max(0, 1 - (abs(w.x) / .075) ** 6) * max(0, min(1, w.z / .02)) * max(0, min(1, (.235 - w.z) / .03))
            q = Vector((w.x * 9, w.z * 14 + w.x * 7, 3.1)); r1 = abs(NZ.noise(q)); r2 = abs(NZ.noise(q * 2.3 + Vector((4, 2, 0))))
            d = e * (.0016 * math.exp(-((w.z - .07) / .07) ** 2) + .0014 * (.35 - r1) + .0006 * (.3 - r2)); v.co.y -= d + lift
    bm.to_mesh(o.data); bm.free(); o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); o.data.set_sharp_from_angle(angle=math.radians(35))


# ---------- bag: 15 x 9 x 26 cm, folded top (two folds) closed by the seal
def bag(loc, rotz):
    BW, BD, BH = .15, .09, .26
    parts = []
    bpy.ops.mesh.primitive_cube_add(location=(0, 0, BH / 2)); body = bpy.context.object; body.scale = (BW / 2, BD / 2, BH / 2)
    bpy.ops.object.transform_apply(scale=True)
    bv = body.modifiers.new('b', 'BEVEL'); bv.width = .0025; bv.segments = 3
    link(body, M_KRAFT); parts.append(body); paper(body)
    # gusset crease: a shallow vertical groove on each side
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(location=(sx * BW / 2, 0, BH * .5)); g = bpy.context.object; g.scale = (.0008, .002, BH * .49)
        bpy.ops.object.transform_apply(scale=True); link(g, plain('crease', '#7E5A36', .9)); parts.append(g)
    # front print decal (UV = panel)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -BD / 2 - .0003, BH / 2), rotation=(math.radians(90), 0, 0))
    dec = bpy.context.object; dec.scale = (BW * .985, BH * .985, 1); bpy.ops.object.transform_apply(scale=True)
    link(dec, M_KRAFT_INK); parts.append(dec); paper(dec, .0004)
    # folded top: two flaps folded toward the front
    for i, (dz, th) in enumerate(((.0, .0035), (-.034, .0035))):
        bpy.ops.mesh.primitive_cube_add(location=(0, -BD / 2 - .003 - i * .0035, BH + dz - .017)); f = bpy.context.object
        f.scale = (BW / 2 * 1.002, th / 2, .019); bpy.ops.object.transform_apply(scale=True)
        b2 = f.modifiers.new('b', 'BEVEL'); b2.width = .0015; b2.segments = 3
        link(f, M_KRAFT); parts.append(f)
    bpy.ops.mesh.primitive_cube_add(location=(0, -BD / 4, BH + .002)); top = bpy.context.object; top.scale = (BW / 2, BD / 4 + .004, .0035)
    bpy.ops.object.transform_apply(scale=True); b3 = top.modifiers.new('b', 'BEVEL'); b3.width = .0025; b3.segments = 4; link(top, M_KRAFT); parts.append(top)
    # seal across the fold
    bpy.ops.mesh.primitive_plane_add(size=.07, location=(0, -BD / 2 - .0113, BH - .024), rotation=(math.radians(90), 0, 0))
    s = bpy.context.object; link(s, M_SEAL); parts.append(s)
    root = bpy.data.objects.new('bag', None); bpy.context.collection.objects.link(root)
    for p in parts: p.parent = root
    root.location = loc; root.rotation_euler = (0, 0, math.radians(rotz))
    return root


# ---------- cup: 12 oz, tapered, wrap UV, rolled rim, lathed snap-on lid
def cup(loc, rotz):
    Hc, R1, R2 = .118, .031, .045
    bpy.ops.mesh.primitive_cone_add(vertices=128, radius1=R1, radius2=R1 + (R2 - R1) * (Hc - .004) / Hc, depth=Hc - .004, location=(0, 0, (Hc - .004) / 2), end_fill_type='NOTHING')  # the last 4 mm of wall are part of the rim roll below
    c = bpy.context.object; bpy.ops.object.shade_smooth(); link(c, M_CUP)
    sol = c.modifiers.new('s', 'SOLIDIFY'); sol.thickness = .0006; sol.material_offset = 1; c.data.materials.append(M_CUPIN)
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=R1 - .0005, depth=.002, location=(0, 0, .001)); link(bpy.context.object, M_CUPIN)
    parts = [c, bpy.context.object]
    # rolled rim curl (Dec 30 2026): the top 4 mm of the paper wall continue up and roll outward into a hollow 2.4 mm curl
    # (one lathed 0.4 mm skin, 330 deg of roll), so the wall and the curl are one piece of paper
    rw = R1 + (R2 - R1) * (Hc - .004) / Hc; cc, cr0 = R2 + .0012, .0012
    CP = [Vector((rw, 0, -.004)), Vector((rw + .0002, 0, -.0025))]
    for k in range(0, 34):
        a = math.radians(180 - k * 10); CP.append(Vector((cc + cr0 * math.cos(a), 0, -.001 + cr0 * math.sin(a))))
    bmc = bmesh.new(); crings = []
    for pt in CP:
        crings.append([bmc.verts.new((pt.x * math.cos(2 * math.pi * j2 / 192), pt.x * math.sin(2 * math.pi * j2 / 192), pt.z)) for j2 in range(192)])
    for a1, b1 in zip(crings, crings[1:]):
        for j2 in range(192): bmc.faces.new((a1[j2], b1[j2], b1[(j2 + 1) % 192], a1[(j2 + 1) % 192]))
    mec = bpy.data.meshes.new('curl'); bmc.to_mesh(mec); bmc.free()
    rc = bpy.data.objects.new('cup curl', mec); bpy.context.collection.objects.link(rc); rc.location = (0, 0, Hc)
    mec.polygons.foreach_set('use_smooth', [True] * len(mec.polygons))
    rs = rc.modifiers.new('s', 'SOLIDIFY'); rs.thickness = .0004; rs.offset = 0
    link(rc, M_CUPIN); parts.append(rc)
    # lid (Dec 30 2026): one lathed thermoformed shell, 0.6 mm. Profile (r, z above the lip, m): recessed centre, raised ring,
    # a plug that drops just inside the rim, a bead that rests on the rim curl, an outer wall that snaps 0.9 mm in under the curl, a flared skirt.
    LP = [(0, .0078), (.020, .0078), (.0262, .0074), (.030, .006), (.0338, .0062), (.037, .010), (.0392, .0112), (.0414, .010),
          (.0424, .004), (.0428, -.0010), (.0434, -.0013), (.0442, .0002), (.0452, .0010), (.0462, .0010), (.0474, .0006), (.0481, -.0006),
          (.0481, -.0014), (.0472, -.0030), (.0481, -.0045), (.0486, -.0062), (.0494, -.0068)]
    def cr(pts, n=10):
        out = []
        P = [pts[0]] + pts + [pts[-1]]
        for i in range(1, len(P) - 2):
            p0, p1, p2, p3 = [Vector((x, 0, z)) for x, z in P[i - 1:i + 3]]
            for k in range(n):
                t = k / n
                out.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
        out.append(Vector((pts[-1][0], 0, pts[-1][1]))); return out
    prof = cr(LP); SEG = 192
    bm = bmesh.new(); pole = bm.verts.new((0, 0, prof[0].z)); rings = []
    for p in prof[1:]:
        rings.append([bm.verts.new((p.x * math.cos(2 * math.pi * j / SEG), p.x * math.sin(2 * math.pi * j / SEG), p.z)) for j in range(SEG)])
    for j in range(SEG): bm.faces.new((pole, rings[0][j], rings[0][(j + 1) % SEG]))
    for a, b in zip(rings, rings[1:]):
        for j in range(SEG): bm.faces.new((a[j], b[j], b[(j + 1) % SEG], a[(j + 1) % SEG]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('lid'); bm.to_mesh(me); bm.free()
    lid = bpy.data.objects.new('lid shell', me); bpy.context.collection.objects.link(lid); lid.location = (0, 0, Hc)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if me.polygons[len(me.polygons) // 3].normal.z < 0: me.flip_normals()
    sl = lid.modifiers.new('s', 'SOLIDIFY'); sl.thickness = .0006; sl.offset = -1
    link(lid, M_LID); parts.append(lid)
    # oval sip boss on the flat centre, with a dark drink slot
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=.0075, depth=.003, location=(.0225, 0, Hc + .0078 + .001))
    sip = bpy.context.object; sip.name = 'lid sip'; sip.scale = (1, 1.45, 1); bpy.ops.object.transform_apply(scale=True)
    b2 = sip.modifiers.new('b', 'BEVEL'); b2.width = .0012; b2.segments = 4; bpy.ops.object.shade_smooth(); link(sip, M_LID); parts.append(sip)
    bpy.ops.mesh.primitive_cube_add(location=(.0225, 0, Hc + .0078 + .0025)); sl2 = bpy.context.object; sl2.name = 'lid slot'
    sl2.scale = (.0011, .0055, .0003); bpy.ops.object.transform_apply(scale=True); bv3 = sl2.modifiers.new('b', 'BEVEL'); bv3.width = .0003
    link(sl2, plain('slot', '#0A0F2E', .6)); parts.append(sl2)
    root = bpy.data.objects.new('cup', None); bpy.context.collection.objects.link(root)
    for p in parts: p.parent = root
    root.location = loc; root.rotation_euler = (0, 0, math.radians(rotz))
    return root


# ---------- arepa: 11 cm disc, 1.6 cm thick, puffed, with a cut one showing queso
def arepa(loc, rot, cut=False):
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=.055, depth=.016, location=(0, 0, .008))
    a = bpy.context.object
    bv = a.modifiers.new('b', 'BEVEL'); bv.width = .0065; bv.segments = 8
    bpy.ops.object.shade_smooth(); link(a, M_AREPA)
    parts = [a]
    if cut:
        bpy.ops.mesh.primitive_cube_add(location=(.055, 0, .008)); k = bpy.context.object; k.scale = (.03, .07, .02); k.rotation_euler = (0, 0, math.radians(25))
        bo = a.modifiers.new('cut', 'BOOLEAN'); bo.object = k; bo.operation = 'DIFFERENCE'; k.hide_render = True; k.hide_viewport = True
        # queso layer exposed in the cut, slightly melted out
        bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=.046, depth=.004, location=(0, 0, .008)); q = bpy.context.object
        bq = q.modifiers.new('cut', 'BOOLEAN'); bq.object = k; bq.operation = 'DIFFERENCE'
        bpy.ops.object.shade_smooth(); link(q, M_CHEESE); q.scale = (1.04, 1.04, 1); parts.append(q)
    root = bpy.data.objects.new('arepa', None); bpy.context.collection.objects.link(root)
    for p in parts: p.parent = root
    root.location = loc; root.rotation_euler = rot
    return root


# ---------- set: plaster sweep in Masa, a slab of dark stone as the counter
def setdress():
    bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0)); fl = bpy.context.object
    m, nt, b = newmat('plaster')
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 6; n.inputs['Detail'].default_value = 12
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = lin('#CFCBC6'); ramp.color_ramp.elements[1].color = lin('#DBD8D3')
    nt.links.new(n.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .92
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .08; nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    fl.data.materials.append(m)
    bpy.ops.mesh.primitive_plane_add(size=6, location=(0, .55, 0), rotation=(math.radians(90), 0, 0)); bpy.context.object.data.materials.append(m)
    # stone slab
    bpy.ops.mesh.primitive_cube_add(location=(0, .02, .012)); s = bpy.context.object; s.scale = (.5, .22, .012)
    bv = s.modifiers.new('b', 'BEVEL'); bv.width = .004; bv.segments = 3
    m2, nt2, b2 = newmat('stone'); n2 = nt2.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 95; n2.inputs['Detail'].default_value = 14
    r2 = nt2.nodes.new('ShaderNodeValToRGB'); r2.color_ramp.elements[0].color = lin('#26221F'); r2.color_ramp.elements[1].color = lin('#3B3530')
    nt2.links.new(n2.outputs['Fac'], r2.inputs['Fac']); nt2.links.new(r2.outputs['Color'], b2.inputs['Base Color']); b2.inputs['Roughness'].default_value = .38
    s.data.materials.append(m2)
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('#EEEAE4'); w.node_tree.nodes['Background'].inputs[1].default_value = .06; sc.world = w


def area(name, loc, look, size, power, col='#FFFFFF', sy=None):
    l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.energy = power; l.color = lin(col)[:3]
    if sy: l.shape = 'RECTANGLE'; l.size_y = sy
    o = bpy.data.objects.new(name, l); bpy.context.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


setdress()
T = .024   # slab top
if SHOT == 'plancha':
    # the plancha: a seasoned cast-iron griddle, three arepas griddling, one opened on its queso; masa dough and queso fresco beside it
    import random; random.seed(4)
    iron, nt, bi = newmat('cast iron'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = float(os.environ.get('PL_NSCALE', 220)); n.inputs['Detail'].default_value = float(os.environ.get('PL_NDETAIL', 10))
    ri = nt.nodes.new('ShaderNodeValToRGB'); ri.color_ramp.elements[0].color = lin('#0E0D0C'); ri.color_ramp.elements[1].color = lin('#2A2522')
    nt.links.new(n.outputs['Fac'], ri.inputs['Fac']); nt.links.new(ri.outputs['Color'], bi.inputs['Base Color']); bi.inputs['Roughness'].default_value = float(os.environ.get('PL_IROUGH', .45)); bi.inputs['Metallic'].default_value = .6
    # b237: PL_BUMP lowers the cast-iron tooth (b229 used .25, which read as gritty orange peel at 100%)
    bpi = nt.nodes.new('ShaderNodeBump'); bpi.inputs['Strength'].default_value = float(os.environ.get('PL_BUMP', .25)); nt.links.new(n.outputs['Fac'], bpi.inputs['Height']); nt.links.new(bpi.outputs['Normal'], bi.inputs['Normal'])
    bpy.ops.mesh.primitive_cylinder_add(vertices=160, radius=.2, depth=.012, location=(-.03, .02, T + .006)); g = bpy.context.object
    bv = g.modifiers.new('b', 'BEVEL'); bv.width = .003; bv.segments = 3; bpy.ops.object.shade_smooth(); link(g, iron)
    bpy.ops.mesh.primitive_torus_add(major_radius=.2, minor_radius=.006, major_segments=160, minor_segments=20, location=(-.03, .02, T + .013)); bpy.ops.object.shade_smooth(); link(bpy.context.object, iron)
    G = T + .012
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import arepa_food as AF
    st = float(os.environ.get('STEP', .00045)); r3 = math.radians
    a = AF.arepa(11, step=st); a.location = (-.115, .075, G); a.rotation_euler = (0, 0, .3)
    a = AF.arepa(31, step=st); a.location = (.022, .112, G); a.rotation_euler = (0, 0, 2.1)
    a = AF.arepa(47, step=st); a.location = (-.075, -.055, G); a.rotation_euler = (0, 0, 1.1)
    a = AF.arepa(23, torn=True, step=st); a.location = (.037, -.066, G + .004); a.rotation_euler = (r3(2), r3(5), r3(-58))
    AF.crumbs(5, [(.05, -.105, .014, 20), (-.02, -.12, .02, 10)], G, AF.fmat('crumb', .8, .1))
    # board with queso fresco cubes and a bowl of masa
    wood, ntw, bw = newmat('wood'); wv = ntw.nodes.new('ShaderNodeTexWave'); wv.bands_direction = 'X'; wv.inputs['Scale'].default_value = 9; wv.inputs['Distortion'].default_value = 5; wv.inputs['Detail Scale'].default_value = .8; wv.inputs['Detail'].default_value = 8
    rw = ntw.nodes.new('ShaderNodeValToRGB'); rw.color_ramp.elements[0].color = lin('#80552F'); rw.color_ramp.elements[1].color = lin('#9A6A40')
    ntw.links.new(wv.outputs['Fac'], rw.inputs['Fac']); ntw.links.new(rw.outputs['Color'], bw.inputs['Base Color']); bw.inputs['Roughness'].default_value = .6
    bpy.ops.mesh.primitive_cube_add(location=(.25, .02, T + .009)); bd = bpy.context.object; bd.scale = (.09, .15, .009); bv = bd.modifiers.new('b', 'BEVEL'); bv.width = .003; bv.segments = 3; link(bd, wood)
    for k in range(9):
        bpy.ops.mesh.primitive_cube_add(location=(.25 + random.uniform(-.05, .05), -.05 + random.uniform(-.05, .05), T + .022), rotation=(0, 0, random.uniform(0, 3)))
        c = bpy.context.object; c.scale = [random.uniform(.007, .011)] * 3; bv = c.modifiers.new('b', 'BEVEL'); bv.width = .0025; bv.segments = 3; bpy.ops.object.shade_smooth(); link(c, M_CHEESE)
    clay, ntc, bc = newmat('terracotta'); bc.inputs['Base Color'].default_value = lin('#A9532E'); bc.inputs['Roughness'].default_value = .8
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.055, segments=96, ring_count=48, location=(.25, .085, T + .05)); bo = bpy.context.object
    bo.scale = (1, 1, .6); sl = bo.modifiers.new('s', 'SOLIDIFY'); sl.thickness = .005; bpy.ops.object.shade_smooth(); link(bo, clay)
    bpy.ops.mesh.primitive_cube_add(location=(.25, .085, T + .09)); ct = bpy.context.object; ct.scale = (.08, .08, .04)
    bb = bo.modifiers.new('cut', 'BOOLEAN'); bb.object = ct; bb.operation = 'DIFFERENCE'; ct.hide_render = True; ct.hide_viewport = True
    masa = plain('masa dough', '#EFD9A4', .75)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.04, segments=64, ring_count=32, location=(.25, .085, T + .052)); mb = bpy.context.object; mb.scale = (1, 1, .75)
    d = mb.modifiers.new('d', 'DISPLACE'); tx2 = bpy.data.textures.new('dough', 'CLOUDS'); tx2.noise_scale = .03; d.texture = tx2; d.strength = .004
    bpy.ops.object.shade_smooth(); link(mb, masa)
else:
    bag((-.07, .07, T), -14)
    cup((.115, -.005, T), 105)
    # Dec 2026: real arepas (tools/arepa_food.py): one whole, one torn open on its queso, leaning on it
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import arepa_food as AF
    cl = M_CLAY if CLAY else None; st = float(os.environ.get('STEP', .00045))
    a1 = AF.arepa(11, step=st, clay=cl); a1.location = (-.045, -.098, T); a1.rotation_euler = (0, 0, 2.0)
    a2 = AF.arepa(23, torn=True, step=st, clay=cl); a2.location = (.030, -.128, T + .0115); a2.rotation_euler = (math.radians(3), math.radians(13), math.radians(-52))
    if SHOT != 'hero0':
        a3 = AF.arepa(31, step=st, clay=cl); a3.location = (.022, -.070, T); a3.rotation_euler = (0, 0, .6)
        AF.crumbs(5, [(.055, -.165, .016, 34), (-.02, -.165, .02, 14), (.085, -.12, .014, 12)], T, cl or AF.fmat('crumb', .8, .1))

# window light: big soft key from front-left, warm; cool fill; hard little rim for the kraft edge
if SHOT == 'plancha' and os.environ.get('PL_LIGHT') == '1':
    # b229 (Dec 30 2026): plancha in product light. Side key from the left, a little behind, so the char and crumb rake;
    # a long strip softbox behind the griddle at the camera's mirror angle so the seasoned iron shows one soft sheen band;
    # dim cool fill; no top light, so every part keeps a shadow side and a contact shadow.
    e = lambda k, d: float(os.environ.get(k, d))
    area('key', (-.80, .10, .48), (0, 0, .04), .5, e('PL_KPOW', 30), '#FFF9F0', sy=.4)
    # b245: PL_SHEEN_Z raises the strip so its mirror band lands on the near half of the iron (z .30 put it on the far half)
    _sz = e('PL_SHEEN_Z', .30)
    area('sheen', (-.06, .50, _sz), (-.03, e('PL_SHEEN_AIMY', -.05), T), .7, e('PL_SPOW', 14), '#FFF6EA', sy=e('PL_SHEEN_SY', .12))
    bpy.data.objects['sheen'].visible_diffuse = False   # specular only: the iron picks up the band, the arepas do not
    area('fill', (.8, -.6, .25), (0, 0, .1), 1.4, e('PL_FPOW', 3), '#EEF2FF')
    area('rim', (.45, .40, .30), (.1, 0, .04), .25, e('PL_RPOW', 10), '#FFE8D0')
else:
    area('key', (-.85, -.30, .62), (0, 0, .08), .55, 34, '#FFF9F0', sy=.45)
    area('fill', (.8, -.6, .25), (0, 0, .1), 1.4, 9, '#EEF2FF')
    area('rim', (.35, .45, .55), (0, 0, .12), .25, 16, '#FFE8D0')
    area('top', (0, 0, 1.2), (0, 0, 0), 1.0, 6)

cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co
if SHOT == 'hero':
    cam.lens = 50; co.location = (.1, -.78, .30); tgt = Vector((.0, -.01, .14)); fs = 6.3
elif SHOT == 'bag':
    cam.lens = 70; co.location = (.03, -.62, .23); tgt = Vector((-.07, .03, .2)); fs = 4.5
elif SHOT == 'plancha':
    cam.lens = 42; co.location = (.17, -.56, .40); tgt = Vector((.06, .0, .03)); fs = 5.6
elif SHOT == 'arepa':
    cam.lens = 85; co.location = (.12, -.45, .16); tgt = Vector((.004, -.1, .034)); fs = 8
else:
    cam.lens = 100; co.location = (.2, -.5, .14); tgt = Vector((.11, 0, .08)); fs = 3.2
co.rotation_euler = (tgt - co.location).to_track_quat('-Z', 'Y').to_euler()
cam.dof.use_dof = True; cam.dof.focus_distance = (tgt - co.location).length; cam.dof.aperture_fstop = fs

sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
if os.environ.get('THREADS'): sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ['THREADS'])
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'Khronos PBR Neutral'; sc.view_settings.exposure = float(os.environ.get('EXP', -.62))
sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True)
print('DONE', OUT)
