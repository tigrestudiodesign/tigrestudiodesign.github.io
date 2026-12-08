"""TALUS Lab renders: lattice midsole + last-built upper (+ outsole, laces, eyelets, pull loop from the site model).
usage: python3 tools/talus_lab_render.py <lab_dir> <raw.glb> <mid=gyroid|voronoi|hex> <upper=knit|hexscale|ripstop|none|wire>
                                          <shot> <out.png> [W H spp] [cw=bone|basalt|ember]
shots: hero, side, top, macro, mid_only (sculptural, ref-1 style), back
"""
import sys, os, math, json
import bpy, bmesh
from mathutils import Vector
LAB, GLB, MID, UP, SHOT, OUT = sys.argv[1:7]
W = int(sys.argv[7]) if len(sys.argv) > 7 else 1600
H = int(sys.argv[8]) if len(sys.argv) > 8 else 1000
SPP = int(sys.argv[9]) if len(sys.argv) > 9 else 32
CW = sys.argv[10] if len(sys.argv) > 10 else 'basalt'
PAL = {'basalt': dict(upper='#3B3F44', upper2='#24272B', mid='#E9E2D2', rub='#F26A1B', lace='#F2EEE6', acc='#F26A1B', bg='#E6E5E1'),
       'ember':  dict(upper='#C8322B', upper2='#7E1A16', mid='#ECE6DA', rub='#17181A', lace='#F2EEE6', acc='#17181A', bg='#E8E7E3'),
       'hp_ember':  dict(upper='#D8321F', upper2='#7A140D', mid='#F1ECE3', rub='#17181A', lace='#F4F1EA', acc='#17181A', bg='#E8E7E3', liner='#2A0E0B'),
       'hp_glacier': dict(upper='#DCE5E8', upper2='#9FB4BC', mid='#F3F5F4', rub='#0E6E7E', lace='#0E6E7E', acc='#0E6E7E', bg='#E6E8E8', liner='#163A44'),
       'hp_lichen': dict(upper='#5E6266', upper2='#2E3134', mid='#B9C48C', rub='#F26A1B', lace='#F26A1B', acc='#17181A', bg='#E4E4E0', liner='#141516'),
       'hp_volt':   dict(upper='#1B1C1F', upper2='#0E0F11', mid='#D7F23A', rub='#1B1C1F', lace='#D7F23A', acc='#D7F23A', bg='#E3E3E1', liner='#050505'),
       'bone':   dict(upper='#E8E2D6', upper2='#C9C0B0', mid='#E9E2D2', rub='#2A9AA8', lace='#2A9AA8', acc='#2A9AA8', bg='#E2E1DD')}[CW]

if os.environ.get('MIDCOL'): PAL['mid'] = os.environ['MIDCOL']
if os.environ.get('BG'): PAL['bg'] = os.environ['BG']
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)
def newmat(n):
    m = bpy.data.materials.new(n); m.use_nodes = True; return m, m.node_tree, m.node_tree.nodes['Principled BSDF']
def plain(n, col, r=.5, coat=0., sheen=0., sss=0.):
    m, nt, b = newmat(n); b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = r
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Sheen Weight'].default_value = sheen
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (1, .7, .5); b.inputs['Subsurface Scale'].default_value = .002
    return m

def resin():   # ref-1: ivory printed elastomer, soft subsurface, fine stipple
    m, nt, b = newmat('printed elastomer'); b.inputs['Base Color'].default_value = lin(PAL['mid']); b.inputs['Roughness'].default_value = .42
    b.inputs['Subsurface Weight'].default_value = .35; b.inputs['Subsurface Radius'].default_value = (1, .75, .5); b.inputs['Subsurface Scale'].default_value = .0015
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 9000; n.inputs['Detail'].default_value = 3
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .15; bp.inputs['Distance'].default_value = .00008
    nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .004
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['A'].default_value = lin('#5A4630'); mx.inputs['B'].default_value = lin(PAL['mid'])
    pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = .6
    nt.links.new(ao.outputs['AO'], pw.inputs[0]); nt.links.new(pw.outputs[0], mx.inputs['Factor']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    return m

def upper_mat(kind):
    m, nt, b = newmat('upper ' + kind); tc = nt.nodes.new('ShaderNodeTexCoord')
    b.inputs['Roughness'].default_value = .7; b.inputs['Sheen Weight'].default_value = .4
    if kind == 'ripstop':   # ripstop grid over a fine plain weave
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(45)); nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
        br = nt.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 140; br.inputs['Mortar Size'].default_value = .06; br.offset = 0
        br.inputs['Brick Width'].default_value = 1; br.inputs['Row Height'].default_value = 1
        br.inputs['Color1'].default_value = lin(PAL['upper']); br.inputs['Color2'].default_value = lin(PAL['upper']); br.inputs['Mortar'].default_value = lin(PAL['upper2'])
        nt.links.new(mp.outputs['Vector'], br.inputs['Vector']); nt.links.new(br.outputs['Color'], b.inputs['Base Color'])
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; bp.inputs['Distance'].default_value = .0003
        nt.links.new(br.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
        b.inputs['Roughness'].default_value = .45; b.inputs['Coat Weight'].default_value = .25
        return m
    # knit: fine stitch wave on top of the displaced ribs, two-tone heather from the rib height
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 900; wv.bands_direction = 'Z'; nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    # diagonal gradient: dark heel/base -> main colour at the vamp and collar (Generated coords 0..1)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    gx = nt.nodes.new('ShaderNodeMath'); gx.operation = 'MULTIPLY_ADD'; gx.inputs[1].default_value = .55
    nt.links.new(sep.outputs['X'], gx.inputs[0]); nt.links.new(sep.outputs['Z'], gx.inputs[2])
    pt = nt.nodes.new('ShaderNodeValToRGB'); pt.color_ramp.elements[0].color = lin(PAL['upper2']); pt.color_ramp.elements[1].color = lin(PAL['upper'])
    pt.color_ramp.elements[0].position = .42; pt.color_ramp.elements[1].position = .78
    nt.links.new(gx.outputs[0], pt.inputs['Fac'])
    gm = nt.nodes.new('ShaderNodeNewGeometry'); cav = nt.nodes.new('ShaderNodeMapRange'); cav.inputs['From Min'].default_value = .44; cav.inputs['From Max'].default_value = .56
    cav.inputs['To Min'].default_value = .55; cav.inputs['To Max'].default_value = 1.15; nt.links.new(gm.outputs['Pointiness'], cav.inputs['Value'])
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
    nt.links.new(pt.outputs['Color'], mul.inputs['A']); nt.links.new(cav.outputs['Result'], mul.inputs['B'])
    if os.environ.get('LIGHTKNIT'):   # HP-02 light knit: open-mesh vent zone over the forefoot, holes show the dark liner; two-yarn mélange
        ob = nt.nodes.new('ShaderNodeTexCoord'); so = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(ob.outputs['Object'], so.inputs[0])
        def M(op, a_, b_=None, v=None):
            n_ = nt.nodes.new('ShaderNodeMath'); n_.operation = op
            for k_, x_ in enumerate((a_, b_)):
                if x_ is None: continue
                if isinstance(x_, (int, float)): n_.inputs[k_].default_value = x_
                else: nt.links.new(x_, n_.inputs[k_])
            return n_.outputs[0]
        S_ = 2 * math.pi / .0042                                     # engineered-mesh pitch 4.2 mm, diamond grid on the side
        u_ = M('MULTIPLY', M('ADD', so.outputs['X'], so.outputs['Z']), S_); v_ = M('MULTIPLY', M('SUBTRACT', so.outputs['X'], so.outputs['Z']), S_)
        g_ = M('ABSOLUTE', M('MULTIPLY', M('SINE', u_), M('SINE', v_)))
        hole = nt.nodes.new('ShaderNodeMapRange'); hole.inputs['From Min'].default_value = .62; hole.inputs['From Max'].default_value = .7; nt.links.new(g_, hole.inputs['Value'])
        sx = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sx.inputs[0])
        zx = nt.nodes.new('ShaderNodeMapRange'); zx.inputs['From Min'].default_value = .42; zx.inputs['From Max'].default_value = .56; nt.links.new(sx.outputs['X'], zx.inputs['Value'])
        zz = nt.nodes.new('ShaderNodeMapRange'); zz.inputs['From Min'].default_value = .92; zz.inputs['From Max'].default_value = .62; nt.links.new(sx.outputs['Z'], zz.inputs['Value'])
        zm = nt.nodes.new('ShaderNodeMath'); zm.operation = 'MULTIPLY'; nt.links.new(zx.outputs['Result'], zm.inputs[0]); nt.links.new(zz.outputs['Result'], zm.inputs[1])
        hm = nt.nodes.new('ShaderNodeMath'); hm.operation = 'MULTIPLY'; nt.links.new(hole.outputs['Result'], hm.inputs[0]); nt.links.new(zm.outputs[0], hm.inputs[1])
        mel = nt.nodes.new('ShaderNodeTexNoise'); mel.inputs['Scale'].default_value = 1800; mel.inputs['Detail'].default_value = 2
        mm = nt.nodes.new('ShaderNodeMix'); mm.data_type = 'RGBA'; mm.blend_type = 'OVERLAY'; mm.inputs['Factor'].default_value = .35
        nt.links.new(mul.outputs['Result'], mm.inputs['A']); nt.links.new(mel.outputs['Fac'], mm.inputs['B'])
        dk = nt.nodes.new('ShaderNodeMix'); dk.data_type = 'RGBA'; dk.inputs['B'].default_value = lin(PAL.get('liner', '#1A1416'))
        nt.links.new(hm.outputs[0], dk.inputs['Factor']); nt.links.new(mm.outputs['Result'], dk.inputs['A']); nt.links.new(dk.outputs['Result'], b.inputs['Base Color'])
        b.inputs['Sheen Weight'].default_value = .7; b.inputs['Sheen Tint'].default_value = lin('#FFFFFF')
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; bp.inputs['Distance'].default_value = .0003
        ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'SUBTRACT'; nt.links.new(wv.outputs['Fac'], ad.inputs[0]); nt.links.new(hm.outputs[0], ad.inputs[1])
        nt.links.new(ad.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
        return m
    nt.links.new(mul.outputs['Result'], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; bp.inputs['Distance'].default_value = .0002
    nt.links.new(wv.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def imp_ply(p, name):
    bpy.ops.wm.ply_import(filepath=p); o = bpy.context.selected_objects[0]; o.name = name
    o.scale = (.001, .001, .001); bpy.ops.object.transform_apply(scale=True); bpy.ops.object.shade_smooth(); return o

parts = []
mid = imp_ply(os.path.join(LAB, f'mid_{MID}.ply'), 'midsole'); parts.append(mid)
if os.environ.get('HEAT') == '1':   # analysis view: wall thickness from the stride-pressure grading, turbo colour map
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import talus_lab as TL, numpy as np
    import matplotlib as _mpl
    me = mid.data; co_ = np.array([v.co[:] for v in me.vertices]) * 1000
    pv = TL.pressure(co_[:, 0], co_[:, 1]); pv = np.clip(pv / np.percentile(pv, 97), 0, 1); rgb = _mpl.colormaps['turbo'](.05 + .9 * pv)
    ca = me.color_attributes.new('heat', 'FLOAT_COLOR', 'POINT')
    for i, c in enumerate(rgb): ca.data[i].color = (c[0] ** 2.2, c[1] ** 2.2, c[2] ** 2.2, 1)
    hm, nt, b = newmat('heat'); at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'heat'
    nt.links.new(at.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .6; b.inputs['Coat Weight'].default_value = 0
    mid.data.materials.append(hm)
else:
    mid.data.materials.append(resin())
if UP not in ('none',):
    RIB = os.environ.get('RIBMAP')       # path to upper_ribmap.ply: rib-depth analysis colours instead of the knit
    up = imp_ply(RIB if RIB else os.path.join(LAB, 'upper.ply'), 'upper')
    pass
    if UP == 'wire':
        wm = up.modifiers.new('w', 'WIREFRAME'); wm.thickness = .00035; up.data.materials.append(plain('wire', '#D8231E', .4))
    elif RIB:
        rm, nt_, b_ = newmat('rib map'); at_ = nt_.nodes.new('ShaderNodeAttribute'); at_.attribute_name = up.data.color_attributes[0].name if up.data.color_attributes else 'Col'
        nt_.links.new(at_.outputs['Color'], b_.inputs['Base Color']); b_.inputs['Roughness'].default_value = .6; up.data.materials.append(rm)
    else:
        up.data.materials.append(upper_mat(UP))
    parts.append(up)
    if UP == 'hexscale':   # TPU hex scales on the lateral/medial midfoot + heel cage (ref 14), from the upper surface
        bm = bmesh.new(); bm.from_mesh(up.data); bm.verts.ensure_lookup_table()
        import random; random.seed(2)
        sc_mat = plain('TPU scale', PAL['acc'], .3, coat=.6)
        kd_pts = [v for v in bm.verts if .03 < v.co.x < .2 and v.co.z < (.075 if v.co.x < .12 else .062)]
        step = .0062; placed = []
        for i in range(0, 60):
            for j in range(0, 40):
                x = .022 + i * step * .866; zoff = (step / 2) if i % 2 else 0
                for side in (-1, 1):
                    target = Vector((x, side * .2, .035 + j * step + zoff))
                    best = min(kd_pts, key=lambda v: (v.co.x - target.x) ** 2 + (v.co.z - target.z) ** 2 + (0 if v.co.y * side > 0 else 9)) if False else None
        bm.free()
    for nm, th in (('heelclip', .0012), ('toecap', .0009), ('cage', .0010), ('eyestay', .0010)):
        f = os.path.join(LAB, nm + '.ply')
        if os.path.exists(f):
            o = imp_ply(f, nm)
            if os.environ.get('OVVOL') != '1': sl = o.modifiers.new('s', 'SOLIDIFY'); sl.thickness = th; sl.offset = 0   # old open overlays need thickness; volume overlays don't
            o.data.materials.append(plain('TPU ' + nm, PAL['acc'], .55 if nm in ('toecap', 'eyestay') else .38, coat=.15 if nm in ('toecap', 'eyestay') else .4, sheen=.3 if nm == 'eyestay' else 0)); parts.append(o)
    cj = os.path.join(LAB, 'collar.json')
    if os.path.exists(cj):
        P = json.load(open(cj)); cd = bpy.data.curves.new('collar', 'CURVE'); cd.dimensions = '3D'; cd.bevel_depth = .0027; cd.bevel_resolution = 6
        sp = cd.splines.new('POLY'); sp.points.add(len(P) - 1)
        nP = len(P)
        for k, (x, y, z) in enumerate(P):
            sp.points[k].co = (x * .001, y * .001, z * .001 - .001, 1)
            e = min(k, nP - 1 - k); sp.points[k].radius = .25 + .75 * min(1, e / 7) ** .7     # taper into the eyestay at both ends
        sp.use_cyclic_u = False; cd.use_fill_caps = True; co_ = bpy.data.objects.new('collar', cd); bpy.context.collection.objects.link(co_)
        co_.data.materials.append(plain('collar tricot', PAL['upper2'], .85, sheen=.6)); parts.append(co_)
    # site model accessories, scaled from site units (cm/10) to metres
    bpy.ops.import_scene.gltf(filepath=GLB)
    for o in list(bpy.data.objects):
        if o.type != 'MESH' or o in parts: continue
        if o.name == 'bow1' and os.path.exists(os.path.join(LAB, 'laces.json')) and os.environ.get('LACES', 'multi') == 'multi': bpy.data.objects.remove(o); continue
        if o.name in ('bow1', 'pull_loop', 'lugs') + (('tongue',) if os.environ.get('TONGUE', '1') == '1' else ()) or o.name.startswith('Torus'):
            from mathutils import Matrix
            o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix.Identity(4); o.data.transform(Matrix.Scale(.1, 4))
            if o.name.startswith('Torus') and os.path.exists(os.path.join(LAB, 'eyestay.ply')): o.data.transform(Matrix.Translation((0, 0, .0016)))   # seat the eyelets on the eyestay
            o.data.materials.clear()
            if o.name == 'bow1' and os.environ.get('TONGUE', '1') == '0':   # no tongue: trim the lace ends that dropped into the old tongue pocket
                bm2 = bmesh.new(); bm2.from_mesh(o.data)
                bmesh.ops.delete(bm2, geom=[v for v in bm2.verts if (v.co.z < .091 and v.co.x < .118) or (v.co.z < .1005 and .1145 < v.co.x < .1215)], context='VERTS'); bm2.to_mesh(o.data); bm2.free()
            o.data.materials.append(plain('rubber', PAL['rub'], .7) if o.name == 'lugs' else plain('lace', PAL['lace'], .55, sheen=.4) if o.name == 'bow1' else plain('tongue', PAL['upper2'], .8, sheen=.5) if o.name == 'tongue' else plain('acc', PAL['acc'], .4, coat=.3))
            parts.append(o)
        else:
            bpy.data.objects.remove(o)
    LJ = os.path.join(LAB, 'laces.json')
    if os.path.exists(LJ) and os.environ.get('LACES', 'multi') == 'multi':   # braided multi-pipe lace
        Ld = json.load(open(LJ)); cd = bpy.data.curves.new('bow1', 'CURVE'); cd.dimensions = '3D'; cd.bevel_depth = Ld['r'] * .001; cd.bevel_resolution = 3; cd.use_fill_caps = True
        for S in Ld['strands']:
            sp = cd.splines.new('POLY'); sp.points.add(len(S) - 1)
            for k, (x, y, z) in enumerate(S): sp.points[k].co = (x * .001, y * .001, z * .001, 1)
        lo = bpy.data.objects.new('bow1', cd); bpy.context.collection.objects.link(lo)
        lm, lnt, lb = newmat('braided lace'); lb.inputs['Base Color'].default_value = lin(PAL['lace']); lb.inputs['Roughness'].default_value = .62
        lb.inputs['Sheen Weight'].default_value = .6; lb.inputs['Sheen Roughness'].default_value = .4
        lao = lnt.nodes.new('ShaderNodeAmbientOcclusion'); lao.inputs['Distance'].default_value = .0012
        lmx = lnt.nodes.new('ShaderNodeMix'); lmx.data_type = 'RGBA'; lmx.inputs['A'].default_value = lin('#8E8A82'); lmx.inputs['B'].default_value = lin(PAL['lace'])
        lnt.links.new(lao.outputs['AO'], lmx.inputs['Factor']); lnt.links.new(lmx.outputs['Result'], lb.inputs['Base Color'])
        lo.data.materials.append(lm); parts.append(lo)
        for a, b in Ld['aglets']:
            ad = bpy.data.curves.new('aglet', 'CURVE'); ad.dimensions = '3D'; ad.bevel_depth = .0021; ad.bevel_resolution = 4; ad.use_fill_caps = True
            sp = ad.splines.new('POLY'); sp.points.add(1); sp.points[0].co = (*[v * .001 for v in a], 1); sp.points[1].co = (*[v * .001 for v in b], 1)
            ao = bpy.data.objects.new('bow1_aglet', ad); bpy.context.collection.objects.link(ao); ao.data.materials.append(plain('aglet', PAL['acc'], .3, coat=.6)); parts.append(ao)
    bpy.context.view_layer.update()

if SHOT == 'explode':
    OFF = {'lugs': -.03, 'midsole': 0, 'upper': .045, 'heelclip': .075, 'toecap': .075, 'eyestay': .08, 'cage': .085, 'collar': .06, 'tongue': .1, 'bow1': .105, 'pull_loop': .07}
    for o in parts:
        k = o.name.split('.')[0]; dz = OFF.get(k, .135 if k.startswith('Torus') else 0)
        o.location.z += dz
ctr = Vector((.135, 0, .045 if UP != 'none' else .02))
def area(n, loc, size, e, col='#FFFFFF', tgt=None):
    l = bpy.data.lights.new(n, 'AREA'); l.size = size; l.energy = e; l.color = lin(col)[:3]
    o = bpy.data.objects.new(n, l); bpy.context.collection.objects.link(o); o.location = loc; o.rotation_euler = ((tgt or ctr) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
if SHOT == 'rock':
    # wet basalt (same recipe as tools/talus_render.py, at 1/10 scale): displaced slab, glossy where water pools, moss in the cracks
    ctr = Vector((.135, 0, .045))
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=300, y_subdivisions=240, size=1, location=(.13, .02, -.004)); r = bpy.context.object; r.scale = (.9, .7, 1)
    d = r.modifiers.new('d', 'DISPLACE'); t = bpy.data.textures.new('basalt', 'VORONOI'); t.noise_scale = .09; t.distance_metric = 'DISTANCE'; d.texture = t; d.strength = .045; d.mid_level = .6
    d2 = r.modifiers.new('d2', 'DISPLACE'); t2 = bpy.data.textures.new('grit', 'CLOUDS'); t2.noise_scale = .025; d2.texture = t2; d2.strength = .005
    bpy.ops.object.shade_smooth()
    m, nt, b = newmat('wet basalt'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 30; n.inputs['Detail'].default_value = 8
    wet = nt.nodes.new('ShaderNodeMapRange'); wet.inputs['From Min'].default_value = .45; wet.inputs['From Max'].default_value = .55; wet.inputs['To Min'].default_value = .62; wet.inputs['To Max'].default_value = .05
    nt.links.new(n.outputs['Fac'], wet.inputs['Value']); nt.links.new(wet.outputs['Result'], b.inputs['Roughness'])
    g = nt.nodes.new('ShaderNodeTexNoise'); g.inputs['Scale'].default_value = 600; g.inputs['Detail'].default_value = 10
    rr = nt.nodes.new('ShaderNodeValToRGB'); rr.color_ramp.elements[0].color = lin('#0C0D0E'); rr.color_ramp.elements[1].position = .7; rr.color_ramp.elements[1].color = lin('#222325')
    mo = rr.color_ramp.elements.new(.97); mo.color = lin('#2F3A1C')
    nt.links.new(g.outputs['Fac'], rr.inputs['Fac']); nt.links.new(rr.outputs['Color'], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .4; bp.inputs['Distance'].default_value = .001; nt.links.new(g.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    r.data.materials.append(m); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); re_ = r.evaluated_get(dg); rmi = r.matrix_world.inverted()
    lg = [o for o in parts if o.name.startswith('lugs')][0]; lift = -1e9
    if os.environ.get('ZBLIFT'):   # HP-03: the outsole follows the trimmed bottom
        import numpy as _np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import talus_lab as _TL; LX, LZ = _TL.HP03_LIFT
        for v in lg.data.vertices: v.co.z += float(_np.interp(v.co.x * 1000, LX, LZ)) / 1000
        lg.data.update()
    for v in list(lg.data.vertices)[::25]:
        p_ = lg.matrix_world @ v.co
        ok, loc, nn, i = re_.ray_cast(rmi @ Vector((p_.x, p_.y, .5)), Vector((0, 0, -1)))
        if ok: lift = max(lift, (r.matrix_world @ loc).z - p_.z)
    for o in parts: o.location.z += lift - .0004
    ctr = Vector((.135, 0, .045 + lift))
    print('lift', round(lift, 4))
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('#6E7C88'); w.node_tree.nodes['Background'].inputs[1].default_value = .55; sc.world = w
    E = float(os.environ.get('ROCK_E', .03))
    area('sky', (.1, -.25, .4), .5, 260 * E, '#DCE6F0'); area('rim', (-.28, .2, .16), .2, 420 * E, '#FFB27A'); area('kick', (.45, -.1, .08), .25, 70 * E)
    import random; random.seed(3)
    for k in range(9):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=random.uniform(.05, .13), location=(random.uniform(-.3, .6), random.uniform(.18, .6), random.uniform(-.03, .01)))
        bo = bpy.context.object; bo.scale = (1.3, 1, .55)
        dd = bo.modifiers.new('d', 'DISPLACE'); dd.texture = t; dd.strength = .035
        bpy.ops.object.shade_smooth(); bo.data.materials.append(m)
    mist = bpy.data.materials.new('mist'); mist.use_nodes = True; nt2 = mist.node_tree; nt2.nodes.remove(nt2.nodes['Principled BSDF'])
    vs = nt2.nodes.new('ShaderNodeVolumeScatter'); vs.inputs['Density'].default_value = float(os.environ.get('ROCK_FOG', .25)); vs.inputs['Color'].default_value = lin('#B8C4CE')
    nt2.links.new(vs.outputs[0], nt2.nodes['Material Output'].inputs['Volume'])
    bpy.ops.mesh.primitive_cube_add(location=(.13, .3, .15)); fog = bpy.context.object; fog.scale = (1.4, .7, .4); fog.data.materials.append(mist)
else:
    # studio: soft grey cyc like the references
    bg = PAL['bg']
    bpy.ops.mesh.primitive_plane_add(size=3, location=(.14, .2, -.002)); fl = bpy.context.object
    bv = fl.data; bm_ = bmesh.new(); bm_.from_mesh(bv)
    for v in bm_.verts:
        if v.co.y > .1: v.co.z += (v.co.y - .1) ** 2 * 1.4                    # curved sweep behind the shoe: no horizon line
    bm_.to_mesh(bv); bm_.free()
    sd = fl.modifiers.new('s', 'SUBSURF'); sd.levels = 3; sd.render_levels = 3; bpy.ops.object.shade_smooth()
    fl.data.materials.append(plain('cyc', bg, .85))
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin(bg); w.node_tree.nodes['Background'].inputs[1].default_value = 1.0; sc.world = w
    ctr = Vector((.135, 0, .045 if UP != 'none' else .02))
    area('key', (.35, -.45, .6), .6, 7, '#FFF6EC'); area('fill', (-.3, -.4, .2), .7, 1.8, '#E8EEF6'); area('rim', (-.2, .45, .35), .4, 4)

if os.environ.get('VIEWPORT'):   # Rhino-style viewport: shaded white, cavity + outlines, section curves with control points, bite line
    import numpy as _np
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import talus_lab as TL
    def vcol(o, hexc):
        m = bpy.data.materials.new('vp ' + hexc); m.diffuse_color = lin(hexc); o.data.materials.clear(); o.data.materials.append(m)
    for o in list(bpy.data.objects):
        if o.type in ('MESH', 'CURVE'): vcol(o, '#E2E2E0' if o.name.startswith('midsole') else '#D4D4D2' if o.name.startswith(('upper', 'collar')) else '#B9B9B7')
    def tube(P, r, hexc, name='crv', cyclic=False):
        cd = bpy.data.curves.new(name, 'CURVE'); cd.dimensions = '3D'; cd.bevel_depth = r; cd.bevel_resolution = 3
        sp = cd.splines.new('POLY'); sp.points.add(len(P) - 1)
        for k, (x, y, z) in enumerate(P): sp.points[k].co = (x * .001, y * .001, z * .001 + ZL, 1)
        sp.use_cyclic_u = cyclic; ob = bpy.data.objects.new(name, cd); bpy.context.collection.objects.link(ob); vcol(ob, hexc); return ob
    def dot(p, r, hexc):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=12, ring_count=8, location=(p[0] * .001, p[1] * .001, p[2] * .001 + ZL)); vcol(bpy.context.object, hexc)
    ZL = 0.0
    L = TL.G['last']; lx, lw, lh, lc, lz = (_np.array(L[k]) for k in ('x', 'w', 'h', 'c', 'zb'))
    off = 3.6
    for j, xi in enumerate(range(6, len(lx) - 3, 9)):
        x, w, h, c, z0 = lx[xi], lw[xi] / 2 + off, lh[xi] / 2 + off, lc[xi], lz[xi]
        if w < 6: continue
        zt_ = float(TL.zt(_np.array([x]))[0]); n = 2.7; T = _np.linspace(0, 2 * _np.pi, 120)
        ys = c + w * _np.sign(_np.cos(T)) * _np.abs(_np.cos(T)) ** (2 / n); zs = z0 + lh[xi] / 2 + h * _np.sign(_np.sin(T)) * _np.abs(_np.sin(T)) ** (2 / n)
        keep = zs > zt_ + 1.0
        if keep.sum() < 10: continue
        Pp = _np.c_[_np.full(keep.sum(), x), ys[keep], zs[keep]]
        o = _np.argsort(_np.arctan2(Pp[:, 2] - (z0 + lh[xi] / 2), Pp[:, 1] - c)); Pp = Pp[o]
        hl = (j == 4)
        tube(Pp, .00045 if not hl else .0007, '#FF5A1F' if hl else '#2B2C2E')
        for q in Pp[::12]: dot(q, .0011 if not hl else .0015, '#111214' if not hl else '#FF5A1F')
    O = TL.OUT; Ob = _np.c_[O[:, 0], O[:, 1], TL.zt(O[:, 0]) - .2]
    tube(Ob[::2], .0006, '#FF5A1F', 'bite', cyclic=True)
    for q in Ob[::14]: dot(q, .0013, '#FF5A1F')
    Os = _np.c_[O[:, 0], O[:, 1], TL.zb(O[:, 0]) - 4]
    tube(Os[::2], .0004, '#6E6F72', 'plan', cyclic=True)
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co
V = {'hero': ((.52, -.47, .21), (.135, 0, .045), 62, 9), 'side': ((.137, -.72, .05), (.137, 0, .045), 50, 16), 'lace': ((.215, -.15, .175), (.14, 0, .092), 85, 8), 'toe': ((.36, -.16, .07), (.245, -.005, .035), 85, 7), 'heel': ((-.09, -.15, .09), (.035, -.01, .05), 80, 7), 'knit': ((.085, -.2, .07), (.085, -.03, .055), 90, 6), 'lattice': ((.2, -.16, .03), (.15, -.035, .022), 95, 5), 'ribs': ((.205, -.175, .035), (.175, -.05, .02), 80, 11), 'vent': ((.27, -.17, .13), (.2, -.03, .062), 80, 11), 'turn': ((.137, -.66, .17), (.137, 0, .036), 66, 16), 'back': ((-.32, -.3, .2), (.08, 0, .045), 60, 9),
     'top': ((.137, -.001, .72), (.137, 0, 0), 50, 16), 'macro': ((.2, -.16, .05), (.11, -.035, .024), 100, 5.6),
     'mid_only': ((.47, -.44, .32), (.135, 0, .02), 58, 11), 'mid_side': ((.137, -.62, .07), (.137, 0, .02), 50, 16), 'mid_macro': ((.21, -.13, .05), (.15, -.03, .018), 90, 4.0), 'explode': ((.66, -.66, .36), (.135, 0, .065), 50, 14), 'rock': ((.44, -.36, .13 + ctr.z - .045), (.13, 0, ctr.z + .028), 38, 5.6)}[SHOT]
co.location = V[0]; tg = Vector(V[1]); cam.lens = V[2]; co.rotation_euler = (tg - co.location).to_track_quat('-Z', 'Y').to_euler()
cam.dof.use_dof = True; cam.dof.focus_distance = (tg - co.location).length; cam.dof.aperture_fstop = V[3]; cam.clip_start = .005
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
if os.environ.get('VIEWPORT'):
    sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'
    sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_object_outline = True; sh.object_outline_color = (0.07, 0.07, 0.08)
    sc.display.render_aa = '16'; cam.dof.use_dof = False
    w2 = bpy.data.worlds.new('vpw'); w2.color = lin('#E9E9E7')[:3]; sc.world = w2
    for o in list(bpy.data.objects):
        if o.name.startswith('Plane') or o.name == 'fl': o.hide_render = True
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
if os.environ.get('ZEBRA'):   # surface-continuity check: reflection stripes on every part, like Rhino's Zebra
    zm = bpy.data.materials.new('zebra'); zm.use_nodes = True; nt = zm.node_tree; nt.nodes.clear()
    tc = nt.nodes.new('ShaderNodeTexCoord'); sp_ = nt.nodes.new('ShaderNodeSeparateXYZ'); wv = nt.nodes.new('ShaderNodeMath'); wv.operation = 'SINE'
    mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 34.0
    st_ = nt.nodes.new('ShaderNodeMath'); st_.operation = 'GREATER_THAN'; st_.inputs[1].default_value = 0.0
    em = nt.nodes.new('ShaderNodeEmission'); mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['A'].default_value = lin('#111214'); mx.inputs['B'].default_value = lin('#F4F4F2')
    out_ = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(tc.outputs['Reflection'], sp_.inputs[0]); nt.links.new(sp_.outputs['Z'], mu.inputs[0]); nt.links.new(mu.outputs[0], wv.inputs[0]); nt.links.new(wv.outputs[0], st_.inputs[0])
    nt.links.new(st_.outputs[0], mx.inputs['Factor']); nt.links.new(mx.outputs['Result'], em.inputs['Color']); nt.links.new(em.outputs[0], out_.inputs['Surface'])
    for o in parts:
        if o.type in ('MESH', 'CURVE') and not o.name.startswith(('lugs',)):
            o.data.materials.clear(); o.data.materials.append(zm)
if os.environ.get('TRANSP'):   # cut-out for composites: transparent film, no floor
    sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and o.name.startswith('Plane'): o.hide_render = True
PITCH = float(os.environ.get('PITCH', '0'))
if PITCH:   # roll the shoe through the stride: rotate about the contact point (PIVX mm along the sole, on the ground)
    import math as _m
    pp = bpy.data.objects.new('pitch', None); bpy.context.collection.objects.link(pp); pp.location = (float(os.environ.get('PIVX', '135')) * .001, 0, 0); bpy.context.view_layer.update()
    for o in parts:
        if o.parent is None: mw = o.matrix_world.copy(); o.parent = pp; o.matrix_world = mw
    pp.rotation_euler = (0, _m.radians(PITCH), 0)
TURN = int(os.environ.get('TURN', '0'))
if TURN:   # turntable: spin the shoe about its centre, one session, frames OUT % i
    import math as _m
    pv = bpy.data.objects.new('turn', None); bpy.context.collection.objects.link(pv); pv.location = (.135, 0, 0); bpy.context.view_layer.update()
    for o in parts:
        if o.parent is None: mw = o.matrix_world.copy(); o.parent = pv; o.matrix_world = mw
    for i in range(int(os.environ.get('TURN0', '0')), TURN):
        pv.rotation_euler = (0, 0, 2 * _m.pi * i / TURN); sc.render.filepath = OUT % i
        bpy.ops.render.render(write_still=True); print('FRAME', i, flush=True)
else:
    bpy.ops.render.render(write_still=True); print('DONE', OUT)
