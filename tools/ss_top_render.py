"""SOFT SYSTEMS library: top views rendered in Blender Cycles from the nine print STLs.

python3 tools/ss_top_render.py STL_DIR OUT_DIR [name ...]
STL_DIR holds ss01-a_mesh_fine.stl ... ss03-c_core_one_line.stl (Henry's print files, Drive folder
'STL' under Unit 5 SOFT SYSTEMS). Writes OUT_DIR/<name>_top.png at 1800x1200.
Look matches the 3/4 renders: warm paper sweep, one large soft key from the upper left, a weak fill,
a thin cool rim, contact shadows, Cycles bevel shader for small edge highlights.
Colour: orange PLA for the printed field; the dark parts (SS01 staples, SS02 tulle/base, SS03 base skin)
are picked from the geometry itself (loose-part size or height), not painted by hand.
"""
import sys, os, math
import bpy, bmesh
from mathutils import Vector

STL, OUT = sys.argv[1], sys.argv[2]
NAMES = sys.argv[3:] or ['ss01-a_mesh_fine', 'ss01-b_mesh_standard', 'ss01-c_mesh_plated',
                         'ss02-a_skin_voronoi', 'ss02-b_skin_field_lines', 'ss02-c_skin_image',
                         'ss03-a_core_lattice', 'ss03-b_core_honeycomb', 'ss03-c_core_one_line']
SAMPLES = int(os.environ.get('SAMPLES', 160))
W, H = 1800, 1200
ORTHO = 104.0  # mm across the frame, same for every swatch so one family reads at one scale


def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return [((x+0.055)/1.055)**2.4 if x > 0.04045 else x/12.92 for x in c] + [1]


def mat(name, hexc, rough, bevel=0.12):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = srgb(hexc)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = 0.45
    bv = nt.nodes.new('ShaderNodeBevel'); bv.inputs['Radius'].default_value = bevel; bv.samples = 8
    nt.links.new(bv.outputs['Normal'], b.inputs['Normal'])
    return m


def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6; sc.cycles.device = 'CPU'
    sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    sc.render.film_transparent = False
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = srgb('#EDE9E1')
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.25
    # paper floor (big, so the frame never sees an edge)
    bpy.ops.mesh.primitive_plane_add(size=900, location=(0, 0, -0.02))
    fl = bpy.context.object; fm = mat('paper', '#ECE7DE', 0.85, 0.0); fl.data.materials.append(fm)
    # soft gradient on the paper: a darker falloff to the lower right, like the sweep in the 3/4 renders
    nt = fm.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); gr = nt.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Location'].default_value = (-0.10, 0.08, 0)
    mp.inputs['Scale'].default_value = (1/150, 1/150, 1/150)
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = srgb('#DCD6CC'); ramp.color_ramp.elements[1].color = srgb('#EFEBE3')
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], gr.inputs['Vector'])
    nt.links.new(gr.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    # key: large soft area, upper left, about 38 degrees up so relief and gaps throw short shadows
    def area(name, loc, size, energy, col='#FFFFFF'):
        L = bpy.data.lights.new(name, 'AREA'); L.size = size; L.energy = energy; L.color = srgb(col)[:3]
        o = bpy.data.objects.new(name, L); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        return o
    area('key', (-120, 90, 190), 120, 2.8e5, '#FFF6EA')
    area('fill', (160, -60, 220), 220, 0.7e5, '#F2F4FF')
    area('rim', (40, 190, 40), 30, 0.5e5, '#EAF0FF')
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = ORTHO; cam.clip_end = 2000
    co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); co.location = (0, 0, 500)
    sc.camera = co
    return sc


ORANGE, DARK = '#F0602A', '#2E2C2B'


def tulle():
    # 60 x 60 mm sheet, 0.15 mm thick, an open hexagonal net (three crossing thread sets) the paper shows through
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0.08)); t = bpy.context.object
    m = bpy.data.materials.new('tulle'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = srgb('#2A2827'); b.inputs['Roughness'].default_value = 0.7
    tc = nt.nodes.new('ShaderNodeTexCoord'); thr = None
    for k, ang in enumerate((0, 60, 120)):
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(ang))
        wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'
        wv.wave_profile = 'TRI'; wv.inputs['Scale'].default_value = 1.0/1.1
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
        if thr is None: thr = wv.outputs['Fac']
        else:
            mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'
            nt.links.new(thr, mx.inputs[0]); nt.links.new(wv.outputs['Fac'], mx.inputs[1]); thr = mx.outputs['Value']
    gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.80
    nt.links.new(thr, gt.inputs[0]); nt.links.new(gt.outputs['Value'], b.inputs['Alpha'])
    t.data.materials.append(m)
    return t


def load(name):
    bpy.ops.wm.stl_import(filepath=os.path.join(STL, name+'.stl'))
    o = bpy.context.selected_objects[0]
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector([min(v[i] for v in bb) for i in range(3)]); mx = Vector([max(v[i] for v in bb) for i in range(3)])
    if name.startswith('ss02'):
        # centre on the 60 x 60 tulle square the relief was laid out on (x0 = 0 / 85 / 170, y 0..60), sit on the tulle
        x0 = {'a': 0, 'b': 85, 'c': 170}[name[5]]
        o.location -= Vector((x0+30, 30, mn.z-0.15))
    else:
        o.location -= Vector(((mn.x+mx.x)/2, (mn.y+mx.y)/2, mn.z))
    bpy.ops.object.transform_apply(location=True)
    return o, mx-mn


def colour(o, name):
    o.data.materials.append(mat('pla', ORANGE, 0.42))
    o.data.materials.append(mat('dark', '#4E4945' if name.startswith('ss03') else DARK, 0.55))
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    if name.startswith('ss01') and 'plated' not in name:
        # loose parts: rings are the big islands, staples the small ones
        seen = set(); parts = []
        for f in bm.faces:
            if f.index in seen: continue
            stack = [f]; seen.add(f.index); isl = []
            while stack:
                g = stack.pop(); isl.append(g)
                for e in g.edges:
                    for h in e.link_faces:
                        if h.index not in seen: seen.add(h.index); stack.append(h)
            parts.append(isl)
        def span(isl):
            vs = [v.co for g in isl for v in g.verts]
            return max(max(v.x for v in vs)-min(v.x for v in vs), max(v.y for v in vs)-min(v.y for v in vs))
        sp = [span(p) for p in parts]; cut = (max(sp)+min(sp))/2
        for p, s in zip(parts, sp):
            for g in p: g.material_index = 0 if s > cut else 1
        print(name, 'parts', len(parts), 'rings', sum(s > cut for s in sp))
    elif name.startswith('ss01'):
        for g in bm.faces: g.material_index = 0
    elif name.startswith('ss02'):
        # SS02 prints straight onto tulle: the STL is the printed relief only, the tulle is added as a sheet
        for g in bm.faces: g.material_index = 0
        # the field-line loft has a few inside-out cap triangles between neighbouring strands (a slicer closes or
        # drops them); seen from inside they render as black wedges, so back faces pass light through instead
        m = o.data.materials[0]; nt = m.node_tree; out = nt.nodes['Material Output']; b = nt.nodes['Principled BSDF']
        g = nt.nodes.new('ShaderNodeNewGeometry'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(g.outputs['Backfacing'], mx.inputs[0]); nt.links.new(b.outputs[0], mx.inputs[1])
        nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
    else:
        # base skin: faces lying in the bottom layer band
        zs = sorted(round(v.co.z, 2) for v in bm.verts)
        levels = sorted(set(zs)); base = levels[1] if len(levels) > 1 else 0
        for g in bm.faces:
            c = g.calc_center_median().z
            g.material_index = 1 if c <= base+1e-3 else 0
        print(name, 'base top z', base)
    bm.to_mesh(o.data); bm.free()
    for p in o.data.polygons: p.use_smooth = False
    if name.startswith('ss03'):
        for m in o.data.materials:
            nt = m.node_tree; out = nt.nodes['Material Output']; b = nt.nodes['Principled BSDF']
            g = nt.nodes.new('ShaderNodeNewGeometry'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
            nt.links.new(g.outputs['Backfacing'], mx.inputs[0]); nt.links.new(b.outputs[0], mx.inputs[1])
            nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])


for n in NAMES:
    sc = scene()
    o, size = load(n)
    if n.startswith('ss02'): tulle()
    if n.startswith('ss03'):
        # deep cells (10-19 mm walls on 3-5 mm pitch): an overhead softbox so the cell floors read instead of going black
        L = bpy.data.lights.new('top', 'AREA'); L.size = 160; L.energy = float(os.environ.get('TOPE', 1.6e5))
        t = bpy.data.objects.new('top', L); sc.collection.objects.link(t); t.location = (0, 0, 260)
    print(n, 'size mm', tuple(round(x, 1) for x in size))
    colour(o, n)
    sc.render.filepath = os.path.join(OUT, n+'_top.png')
    bpy.ops.render.render(write_still=True)
