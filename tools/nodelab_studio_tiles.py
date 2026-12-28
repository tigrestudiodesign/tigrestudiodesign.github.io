"""NODE LAB: the ten seat-cluster joints re-rendered in ONE studio light recipe, same camera and lens for all ten (Dec 28 2026).
Geometry: the page's own viewer models node-lab/models/V01..V10.glb (exported from Henry's Grasshopper + Karamba3D study).
Finishes follow the page's CMF table (#cmf): satin cast steel, gloss enamel, bead-blast anodised aluminium, raw / etched
titanium, hemp tow under satin clear, white powder coat, open-grain ash under hard-wax oil, 2x2 carbon twill under gloss clear,
electropolished stainless. The PASS/MARGINAL badge (material 0) is removed; the white analysis supports sit out of frame.

Recipe (b171, Dec 28 retry of b169): one large soft key from the upper left and a little more frontal, fill at about a
tenth of the key from the right, a thin vertical rim strip from the right that grazes the frame (light-linked to the joint
only), and the backdrop wall set right at the back face of the frame (the stays rest on it, WALLY m) in each tile's
existing colour, so every part's shadow meets the part instead of landing on a wall 8 cm behind (b169's rejection).
V10's electropolished plate gets a slightly softer finish and a bigger, dimmer reflection card so it shows a gradient
rather than a hard white band. View transform Standard.

b172 (Dec 28): V09 twill rebuilt as flat light/dark tow bands (near-black dark tows) at a larger repeat with the gloss from the
clear coat only; V08 ash: grain along each tube, fine noise figure on the node face, dark glue lines of the ply stack.

usage: python3 tools/nodelab_studio_tiles.py OUTDIR [V01 V02 ...]     env SPP (96) W H (1400 933) KEY FILL RIM
"""
import sys, os, math
import bpy, bmesh, mathutils
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTD = sys.argv[1]; os.makedirs(OUTD, exist_ok=True)
WHICH = sys.argv[2:] or ['V%02d' % k for k in range(1, 11)]
SPP = int(os.environ.get('SPP', 96)); W = int(os.environ.get('W', 1400)); H = int(os.environ.get('H', 933))

BG = {'V01': '#C9B6AC', 'V02': '#CEBDB5', 'V03': '#DB8F6D', 'V04': '#D0B684', 'V05': '#DB7150',
      'V06': '#BBBFB5', 'V07': '#A4B7BE', 'V08': '#59859D', 'V09': '#BCBEC0', 'V10': '#CDAEAB'}


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c] + [1]


def twill_image():
    """2x2 carbon twill tile (8 tows per repeat), built in numpy: tow direction shading + a soft gap between tows."""
    n = 512; t = 8; px = n // t
    y, x = np.mgrid[0:n, 0:n]
    cx, cy = x // px, y // px
    warp_on_top = ((cx + cy) % 4) < 2
    fx = (x % px) / px; fy = (y % px) / px
    # inside a tow: brightness varies across its width (round tow) and fibre streaks along it
    rng = np.random.default_rng(3)
    streak_v = rng.normal(0, 1, n)[x] * .015
    streak_h = rng.normal(0, 1, n)[y] * .015
    warp = .55 + .08 * np.sin(np.pi * fx) + streak_v  # b172: tows read as flat bands so the 2x2 steps run diagonally
    weft = .012 + .015 * np.sin(np.pi * fy) + streak_h
    v = np.where(warp_on_top, warp, weft)
    edge = np.minimum(np.minimum(fx, 1 - fx), np.minimum(fy, 1 - fy))
    v = v * (0.9 + 0.1 * np.clip(edge * 10, 0, 1))
    v = np.clip(v, 0, 1)
    img = bpy.data.images.new('twill', n, n, alpha=False)
    v = .008 + v * float(os.environ.get('TWV', .26))
    rgba = np.stack([v * .92, v * .95, v, np.ones_like(v)], -1).astype(np.float32)
    img.pixels.foreach_set(rgba[::-1].ravel()); img.pack()
    return img


def principled(name, col, rough, metal=0., coat=0., coat_rough=.04, aniso=0., bump=None, tex=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = coat_rough
    if aniso: b.inputs['Anisotropic'].default_value = aniso
    tc = nt.nodes.new('ShaderNodeTexCoord')
    if bump:  # fine surface texture (bead blast, powder orange-peel, as-printed grain)
        scale, strength = bump
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 6
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = .0004
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    if tex:
        tex(nt, b, tc)
    return m


def wood_tex(col_a, col_b, axis='X', scale=40., distort=6., plies=None, rings=False, bump=.3):
    """open grain: wave bands along one axis, distorted, mixed between two tones; optional ply lines along Y."""
    def f(nt, b, tc):
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 1)
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
        wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS' if rings else 'BANDS'; wv.bands_direction = axis; wv.rings_direction = 'Y'
        wv.inputs['Scale'].default_value = scale; wv.inputs['Distortion'].default_value = distort
        wv.inputs['Detail'].default_value = 8; wv.inputs['Detail Scale'].default_value = 1.2; wv.wave_profile = 'SAW'
        nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].color = lin(col_a); ramp.color_ramp.elements[1].color = lin(col_b)
        ramp.color_ramp.elements[0].position = .05; ramp.color_ramp.elements[1].position = .6
        fac = wv.outputs['Fac']
        if plies:
            pw = nt.nodes.new('ShaderNodeTexWave'); pw.wave_type = 'BANDS'; pw.bands_direction = 'Y'
            pw.wave_profile = 'SAW'; pw.inputs['Scale'].default_value = plies; pw.inputs['Distortion'].default_value = 0
            nt.links.new(mp.outputs['Vector'], pw.inputs['Vector'])
            mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MINIMUM'
            gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'MULTIPLY_ADD'
            gt.inputs[1].default_value = 6; gt.inputs[2].default_value = -.1
            nt.links.new(pw.outputs['Fac'], gt.inputs[0]); nt.links.new(fac, mx.inputs[0]); nt.links.new(gt.outputs[0], mx.inputs[1])
            fac = mx.outputs[0]
        nt.links.new(fac, ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .0003
        nt.links.new(fac, bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return f


def fibre_tex(col_a, col_b, scale=90.):
    """hemp tow / bamboo fibre: stretched noise streaks."""
    def f(nt, b, tc):
        nz = nt.nodes.new('ShaderNodeTexWave'); nz.wave_type = 'RINGS'; nz.inputs['Scale'].default_value = scale
        nz.inputs['Distortion'].default_value = 14; nz.inputs['Detail'].default_value = 6
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].color = lin(col_a); ramp.color_ramp.elements[1].color = lin(col_b)
        nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .25; bp.inputs['Distance'].default_value = .0004
        nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return f


def ash_tex(axis, scale, distort, plies=None, light='#DCCDB0', dark='#BCA27E'):
    """b172 ash: fine figure (soft SIN bands, high-frequency), open pores, optional dark glue lines of a ply stack along Y.
    Blender wave period = 0.314/scale local units: scale 12.5 gives about six plies over the 0.15-unit node thickness."""
    def f(nt, b, tc):
        if axis == 'NOISE':  # node face: fine streaky figure from stretched noise (grain along Z), no regular stripes
            mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale * .08)
            nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
            wv = nt.nodes.new('ShaderNodeTexNoise'); wv.inputs['Scale'].default_value = 1; wv.inputs['Detail'].default_value = 8
            wv.inputs['Roughness'].default_value = .62; wv.inputs['Distortion'].default_value = distort
            nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
        else:
            wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = axis; wv.wave_profile = 'SIN'
            wv.inputs['Scale'].default_value = scale; wv.inputs['Distortion'].default_value = distort
            wv.inputs['Detail'].default_value = 6; wv.inputs['Detail Scale'].default_value = 2.5; wv.inputs['Detail Roughness'].default_value = .6
            nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].color = lin(dark); ramp.color_ramp.elements[1].color = lin(light)
        ramp.color_ramp.elements[0].position = .15; ramp.color_ramp.elements[1].position = .85
        nt.links.new(wv.outputs['Fac'], ramp.inputs['Fac'])
        col = ramp.outputs['Color']
        pore = nt.nodes.new('ShaderNodeTexNoise'); pore.inputs['Scale'].default_value = 420; pore.inputs['Detail'].default_value = 2
        nt.links.new(tc.outputs['Object'], pore.inputs['Vector'])
        pm = nt.nodes.new('ShaderNodeMapRange'); pm.inputs['From Min'].default_value = .62; pm.inputs['From Max'].default_value = .7
        pm.inputs['To Min'].default_value = 1; pm.inputs['To Max'].default_value = .82
        nt.links.new(pore.outputs['Fac'], pm.inputs['Value'])
        m1 = nt.nodes.new('ShaderNodeMix'); m1.data_type = 'RGBA'; m1.blend_type = 'MULTIPLY'; m1.inputs['Factor'].default_value = 1
        nt.links.new(col, m1.inputs[6]); nt.links.new(pm.outputs[0], m1.inputs[7]); col = m1.outputs[2]
        if plies:
            pw = nt.nodes.new('ShaderNodeTexWave'); pw.wave_type = 'BANDS'; pw.bands_direction = 'Y'; pw.wave_profile = 'SAW'
            pw.inputs['Scale'].default_value = plies; pw.inputs['Distortion'].default_value = 0
            nt.links.new(tc.outputs['Object'], pw.inputs['Vector'])
            gl = nt.nodes.new('ShaderNodeMapRange'); gl.inputs['From Min'].default_value = 0; gl.inputs['From Max'].default_value = .28
            gl.inputs['To Min'].default_value = .06; gl.inputs['To Max'].default_value = 1
            nt.links.new(pw.outputs['Fac'], gl.inputs['Value'])
            m2 = nt.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.blend_type = 'MULTIPLY'; m2.inputs['Factor'].default_value = 1
            nt.links.new(col, m2.inputs[6]); nt.links.new(gl.outputs[0], m2.inputs[7]); col = m2.outputs[2]
        nt.links.new(col, b.inputs['Base Color'])
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .05; bp.inputs['Distance'].default_value = .0003
        nt.links.new(wv.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return f


TWILL = None


def carbon_tex(nt, b, tc):
    im = nt.nodes.new('ShaderNodeTexImage'); im.image = TWILL; im.projection = 'BOX'; im.projection_blend = .25
    mp = nt.nodes.new('ShaderNodeMapping'); TS = float(os.environ.get('TWS', 7)); mp.inputs['Scale'].default_value = (TS, TS, TS)  # b172: one 8-tow repeat ~ 0.125 local units (the glb carries a 0.386 object scale), like the first V09 tile
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], im.inputs['Vector'])
    nt.links.new(im.outputs['Color'], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .03
    nt.links.new(im.outputs['Color'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])


def mats_for(code):
    seat = lambda: principled('seat', '#121416', .12, coat=1)
    steel_tube_ti = lambda: principled('ti_tube', '#B4B3B2', .3, metal=1)
    if code == 'V01':
        return {2: principled('tube', '#175B43', .14, coat=1), 3: seat(), 4: principled('lug', '#A5A5A7', .3, metal=1, bump=(900, .05))}
    if code == 'V02':
        return {2: principled('frame', '#DE6948', .16, coat=1), 3: seat()}
    if code == 'V03':
        return {2: seat(), 3: principled('alu', '#A9ABAE', .5, metal=1, bump=(1600, .12))}
    if code == 'V04':
        return {2: steel_tube_ti(), 3: principled('ti_node', '#A3A19F', .55, metal=1, bump=(700, .45))}
    if code == 'V05':
        return {2: steel_tube_ti(), 3: principled('ti_cage', '#858381', .58, metal=1, bump=(700, .45))}
    if code == 'V06':
        return {2: principled('culm', '#CAB18C', .4, coat=.4, coat_rough=.25, tex=fibre_tex('#C2A77E', '#D6BF9A', 60)),
                3: principled('culm_node', '#A68A5E', .45, coat=.4, coat_rough=.25), 4: seat(),
                5: principled('hemp', '#AE8557', .5, coat=.5, coat_rough=.2, tex=wood_tex('#6E4A2A', '#C99A62', 'Z', 26, 1.2))}
    if code == 'V07':
        return {2: principled('culm', '#C2A674', .4, coat=.4, coat_rough=.25, tex=fibre_tex('#B79A66', '#CFB584', 60)),
                3: principled('culm_node', '#A08656', .45, coat=.4, coat_rough=.25), 4: seat(),
                5: principled('powder', '#E4E4E2', .34, bump=(700, .06))}
    if code == 'V08':
        # b172: tubes take Y bands so the grain runs along every tube lying in the frame plane; the node face takes fine
        # X figure and the ply stack shows as dark glue lines on its edges
        tm = principled('ash_tube', '#C3B099', .78, tex=ash_tex('Y', float(os.environ.get('ASHT', 34)), 2.5, light='#D0BC98', dark='#B0936C'))
        tm.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .35  # oiled, not lacquered: no hot band on the tube
        return {2: tm, 3: seat(),
                4: principled('ash_node', '#C3B099', .66, tex=ash_tex('NOISE', float(os.environ.get('ASHN', 45)), .6, plies=float(os.environ.get('PLY', 12.5)), light='#D8C29C', dark='#B4956A')),}
    if code == 'V09':
        cm = principled('carbon', '#2A2B2E', .45, coat=1, coat_rough=.015, tex=carbon_tex)
        cm.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .08  # b172: the gloss comes from the clear coat, not a grey resin sheen
        return {2: cm}
    if code == 'V10':
        return {2: principled('ss', '#C9CBCD', float(os.environ.get('SSR', .22)), metal=1), 3: seat()}


def area(sc, name, loc, look, sx, sy, p, col='#FFFFFF'):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = lin(col)[:3]
    ob = bpy.data.objects.new(name, l); sc.collection.objects.link(ob); ob.visible_camera = False; ob.location = loc
    ob.rotation_euler = (mathutils.Vector(look) - mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return ob


def render(code):
    global TWILL
    k = int(code[1:])
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    TWILL = twill_image() if code == 'V09' else None
    bpy.ops.import_scene.gltf(filepath=os.path.join(REPO, 'node-lab', 'models', code + '.glb'))
    o = [x for x in sc.objects if x.type == 'MESH'][0]; me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in (0, 1)], context='FACES'); bm.to_mesh(me); bm.free()
    # depth only: the far seat stay runs 7 cm back from the frame plane; the camera looks along +y, so pressing the part
    # of the tubes behind YC towards the backdrop changes no outline in frame but lets the backdrop sit right behind the
    # joint, so every shadow meets its part (b169 was rejected for shadows landing 8 cm behind)
    SC = o.matrix_world[1][1]; OY = o.matrix_world[1][3]  # glb object scale: work in world metres
    Vy = np.array([v.co.y for v in me.vertices]) * SC + OY; mi = np.array([pl.material_index for pl in me.polygons])
    vm = np.full(len(me.vertices), -1)
    for pl in me.polygons:
        for vi in pl.vertices: vm[vi] = max(vm[vi], pl.material_index)
    nodes_y = Vy[(vm >= 3)].max() if (vm >= 3).any() else .02
    global WALL_Y
    WALL_Y = max(nodes_y, .016) + .0015
    YC = .012; lim = WALL_Y - .0012
    tub = Vy[vm == 2]; far = tub.max()
    sc_ = (lim - YC) / max(far - YC, 1e-6)
    if far > lim:
        for v, t in zip(me.vertices, vm):
            wy = v.co.y * SC + OY
            if t == 2 and wy > YC: v.co.y = (YC + (wy - YC) * sc_ - OY) / SC
    print('wall', code, round(WALL_Y, 4), 'stay scale', round(sc_, 3), flush=True)
    for i, m in mats_for(code).items(): me.materials[i] = m
        # split by material; the low-poly tubes (a few hundred faces) are welded and fully smooth-shaded so gloss reflections
    # run smooth instead of in facet stripes; the dense node meshes keep their own geometry and a 35 degree auto-smooth
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='MATERIAL'); bpy.ops.object.mode_set(mode='OBJECT')
    parts = [x for x in sc.objects if x.type == 'MESH']
    prod = bpy.data.collections.new('product'); sc.collection.children.link(prod)
    for x in parts:
        bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = x; x.select_set(True)
        if len(x.data.polygons) < 3000:
            # glTF import splits vertices at every normal seam; weld so the smooth normals run across them
            wb = bmesh.new(); wb.from_mesh(x.data); bmesh.ops.remove_doubles(wb, verts=wb.verts, dist=1e-5); wb.to_mesh(x.data); wb.free()
            bpy.ops.object.shade_smooth()
        else:
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
        for c in list(x.users_collection): c.objects.unlink(x)
        prod.objects.link(x)
    NODE = mathutils.Vector((0.8 * (k - 1) - .015, 0, 0))
    # wall behind the frame plane, in the tile's own colour
    bpy.ops.mesh.primitive_plane_add(size=4, location=(NODE.x, float(os.environ.get('WALLY', WALL_Y)), 0), rotation=(math.radians(90), 0, 0)); wall = bpy.context.object
    wm = principled('wall', BG[code], .85); wall.data.materials.append(wm)
    w = bpy.data.worlds.new('w'); w.use_nodes = True; sc.world = w
    w.node_tree.nodes['Background'].inputs[0].default_value = lin(BG[code]); w.node_tree.nodes['Background'].inputs[1].default_value = float(os.environ.get('WORLD', .25))
    D = float(os.environ.get('DIST', 1.05)); AZ = math.radians(float(os.environ.get('AZ', -102))); EL = math.radians(float(os.environ.get('ELEV', 6)))
    look = NODE + mathutils.Vector((float(os.environ.get('LOOKX', -.02)), 0, float(os.environ.get('LOOKZ', -.03))))
    vdir = mathutils.Vector((math.cos(AZ) * math.cos(EL), math.sin(AZ) * math.cos(EL), math.sin(EL)))
    pos = look + vdir * D
    CARDPOS = NODE + vdir * 1.7 + mathutils.Vector((0, 0, .12))
    key = float(os.environ.get('KEY', 22))
    area(sc, 'key', NODE + mathutils.Vector((-.62, -1.0, .5)), NODE, .7, .5, key, '#FFF6EC')
    area(sc, 'fill', NODE + mathutils.Vector((.9, -.9, -.1)), NODE, .6, .6, key * float(os.environ.get('FILL', .08)))
    rim = area(sc, 'rim', NODE + mathutils.Vector((.55, -.02, .12)), NODE + mathutils.Vector((0, .01, .05)), .05, .45, float(os.environ.get('RIM', 30)), '#E6EEFF')
    # a white card behind the camera seen only in reflections (polished and satin metal need something bright to mirror);
    # it lights no diffuse surface, so the key/fill ratio stays as set
    big = code == 'V10'
    card = area(sc, 'card', CARDPOS, NODE, 2.6 if big else 1.6, 1.6 if big else 1.0, float(os.environ.get('CARD', 8 if big else 30)))
    card.visible_diffuse = False; card.visible_transmission = False; card.visible_volume_scatter = False
    rim.light_linking.receiver_collection = prod; rim.light_linking.blocker_collection = prod
    cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
    cam.lens = float(os.environ.get('LENS', 85)); cam.clip_start = .01
    cam.dof.use_dof = True; cam.dof.aperture_fstop = float(os.environ.get('FSTOP', 8))
    co.location = pos; co.rotation_euler = (look - pos).to_track_quat('-Z', 'Y').to_euler(); cam.dof.focus_distance = (NODE - pos).length
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8; sc.cycles.glossy_bounces = 6; sc.cycles.sample_clamp_indirect = 2.0
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'
    exr = os.path.join(OUTD, code + '.exr'); sc.render.filepath = exr; bpy.ops.render.render(write_still=True)
    # highlight roll-off above a knee (keeps specular cores off pure white), then the sRGB curve = the Standard view
    im = bpy.data.images.load(exr); a = np.array(im.pixels[:], dtype=np.float32).reshape(H, W, 4)[::-1, :, :3]
    KNEE = float(os.environ.get('KNEE', .6)); top = float(os.environ.get('TOP', .87))
    hi = a > KNEE; a[hi] = KNEE + (top - KNEE) * (1 - np.exp(-(a[hi] - KNEE) / (top - KNEE)))
    srgb = np.where(a <= .0031308, a * 12.92, 1.055 * np.power(np.clip(a, 0, None), 1 / 2.4) - .055)
    from PIL import Image
    Image.fromarray((np.clip(srgb, 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(OUTD, code + '.png'))
    print('DONE', code, flush=True)


for c in WHICH:
    render(c)
