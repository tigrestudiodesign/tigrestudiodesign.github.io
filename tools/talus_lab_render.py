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
       'bone':   dict(upper='#E8E2D6', upper2='#C9C0B0', mid='#E9E2D2', rub='#2A9AA8', lace='#2A9AA8', acc='#2A9AA8', bg='#E2E1DD')}[CW]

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
    up = imp_ply(os.path.join(LAB, 'upper.ply'), 'upper')
    pass
    if UP == 'wire':
        wm = up.modifiers.new('w', 'WIREFRAME'); wm.thickness = .00035; up.data.materials.append(plain('wire', '#D8231E', .4))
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
    for nm, th in (('heelclip', .0012), ('toecap', .0009), ('cage', .0010)):
        f = os.path.join(LAB, nm + '.ply')
        if os.path.exists(f):
            o = imp_ply(f, nm)
            if os.environ.get('OVVOL') != '1': sl = o.modifiers.new('s', 'SOLIDIFY'); sl.thickness = th; sl.offset = 0   # old open overlays need thickness; volume overlays don't
            o.data.materials.append(plain('TPU ' + nm, PAL['acc'] if nm in ('heelclip', 'cage') else PAL['acc'], .55 if nm == 'toecap' else .38, coat=.15 if nm == 'toecap' else .4)); parts.append(o)
    cj = os.path.join(LAB, 'collar.json')
    if os.path.exists(cj):
        P = json.load(open(cj)); cd = bpy.data.curves.new('collar', 'CURVE'); cd.dimensions = '3D'; cd.bevel_depth = .0032; cd.bevel_resolution = 6
        sp = cd.splines.new('POLY'); sp.points.add(len(P) - 1)
        for k, (x, y, z) in enumerate(P): sp.points[k].co = (x * .001, y * .001, z * .001 - .001, 1)
        sp.use_cyclic_u = True; co_ = bpy.data.objects.new('collar', cd); bpy.context.collection.objects.link(co_)
        co_.data.materials.append(plain('collar tricot', PAL['upper2'], .85, sheen=.6)); parts.append(co_)
    # site model accessories, scaled from site units (cm/10) to metres
    bpy.ops.import_scene.gltf(filepath=GLB)
    for o in list(bpy.data.objects):
        if o.type != 'MESH' or o in parts: continue
        if o.name in ('bow1', 'pull_loop', 'lugs', 'tongue') or o.name.startswith('Torus'):
            from mathutils import Matrix
            o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix.Identity(4); o.data.transform(Matrix.Scale(.1, 4))
            o.data.materials.clear()
            o.data.materials.append(plain('rubber', PAL['rub'], .7) if o.name == 'lugs' else plain('lace', PAL['lace'], .55, sheen=.4) if o.name == 'bow1' else plain('tongue', PAL['upper2'], .8, sheen=.5) if o.name == 'tongue' else plain('acc', PAL['acc'], .4, coat=.3))
            parts.append(o)
        else:
            bpy.data.objects.remove(o)
    bpy.context.view_layer.update()

if SHOT == 'explode':
    OFF = {'lugs': -.035, 'midsole': 0, 'upper': .05, 'heelclip': .085, 'toecap': .085, 'cage': .095, 'collar': .065, 'tongue': .12, 'bow1': .145, 'pull_loop': .075}
    for o in parts:
        k = o.name.split('.')[0]; dz = OFF.get(k, .135 if k.startswith('Torus') else 0)
        o.location.z += dz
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
def area(n, loc, size, e, col='#FFFFFF'):
    l = bpy.data.lights.new(n, 'AREA'); l.size = size; l.energy = e; l.color = lin(col)[:3]
    o = bpy.data.objects.new(n, l); bpy.context.collection.objects.link(o); o.location = loc; o.rotation_euler = (ctr - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
area('key', (.35, -.45, .6), .6, 7, '#FFF6EC'); area('fill', (-.3, -.4, .2), .7, 1.8, '#E8EEF6'); area('rim', (-.2, .45, .35), .4, 4)
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co
V = {'hero': ((.52, -.47, .21), (.135, 0, .045), 62, 9), 'side': ((.137, -.72, .05), (.137, 0, .045), 50, 16), 'back': ((-.32, -.3, .2), (.08, 0, .045), 60, 9),
     'top': ((.137, -.001, .72), (.137, 0, 0), 50, 16), 'macro': ((.2, -.16, .05), (.11, -.035, .024), 100, 5.6),
     'mid_only': ((.47, -.44, .32), (.135, 0, .02), 58, 11), 'explode': ((.62, -.62, .36), (.135, 0, .085), 50, 14)}[SHOT]
co.location = V[0]; tg = Vector(V[1]); cam.lens = V[2]; co.rotation_euler = (tg - co.location).to_track_quat('-Z', 'Y').to_euler()
cam.dof.use_dof = True; cam.dof.focus_distance = (tg - co.location).length; cam.dof.aperture_fstop = V[3]; cam.clip_start = .005
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True); print('DONE', OUT)
