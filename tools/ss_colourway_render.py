"""SOFT SYSTEMS CMF: one kit (MESH, SKIN, CORE swatches) rendered in three colourways with one camera and one light set.

/usr/bin/python3.11 tools/ss_colourway_render.py STL_DIR OUT_DIR [colourway ...]
STL_DIR holds Henry's print files ss01-a_mesh_fine.stl, ss02-a_skin_voronoi.stl, ss03-a_core_lattice.stl
(Drive folder 'STL' under Unit 5 SOFT SYSTEMS, read only). Writes OUT_DIR/ss_cw_<name>.png.
Colour rule (same as the page): the ACTIVE colour goes on the parts that move, grip or cushion
(SS01 rings, SS02 relief islands, SS03 struts); the HOLD colour on what holds them (SS01 staples,
SS02 tulle, SS03 base skin). Parts are picked from the geometry (loose-part size, base layer), as in
tools/ss_top_render.py. Camera, lights and backdrop are identical for every colourway.
"""
import sys, os, math
import bpy, bmesh
from mathutils import Vector

STL, OUT = sys.argv[1], sys.argv[2]
CW = {
    'signal':  dict(active='#E75A26', hold='#2E2E30', tulle='#37393D'),
    'glacier': dict(active='#86B4C6', hold='#2E2E30', tulle='#37393D'),
    'oxide':   dict(active='#9C4A2C', hold='#DCD4C4', tulle='#D6CFC0'),
}
PICK = sys.argv[3:] or list(CW)
SAMPLES = int(os.environ.get('SAMPLES', 96))
W, H = int(os.environ.get('W', 2000)), int(os.environ.get('H', 1000))
PITCH = 70.0   # mm between swatch centres
SMOOTH = {'ss01': 60, 'ss02': 50, 'ss03': 60}   # smooth-by-angle per kit part (degrees)


def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return [((x+0.055)/1.055)**2.4 if x > 0.04045 else x/12.92 for x in c] + [1]


def mat(name, hexc, rough, bevel=0.12):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = srgb(hexc)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = 0.45
    if bevel:
        bv = nt.nodes.new('ShaderNodeBevel'); bv.inputs['Radius'].default_value = bevel; bv.samples = 8
        nt.links.new(bv.outputs['Normal'], b.inputs['Normal'])
    return m


def backface_clear(m):
    nt = m.node_tree; out = nt.nodes['Material Output']; b = nt.nodes['Principled BSDF']
    g = nt.nodes.new('ShaderNodeNewGeometry'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(g.outputs['Backfacing'], mx.inputs[0]); nt.links.new(b.outputs[0], mx.inputs[1])
    nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])


def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6; sc.cycles.device = 'CPU'
    sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = srgb('#EDE9E1')
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.22
    bpy.ops.mesh.primitive_plane_add(size=3000, location=(0, 0, -0.02))
    fl = bpy.context.object; fm = mat('paper', '#E6E1D8', 0.85, 0.0); fl.data.materials.append(fm)
    nt = fm.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); gr = nt.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Location'].default_value = (0.05, -0.05, 0)
    mp.inputs['Scale'].default_value = (1/320, 1/320, 1/320)
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = srgb('#CFC9BE'); ramp.color_ramp.elements[1].color = srgb('#ECE8E0')
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], gr.inputs['Vector'])
    nt.links.new(gr.outputs['Fac'], ramp.inputs['Fac'])
    # thin swatches (1-4 mm) cast almost no shadow from big soft lights: darken the paper where the kit sits on it
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.samples = 16; ao.inputs['Distance'].default_value = 12.0
    ao.only_local = False
    aor = nt.nodes.new('ShaderNodeMapRange'); aor.inputs['From Min'].default_value = 0.55; aor.inputs['To Min'].default_value = 0.30
    mul = nt.nodes.new('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs['Fac'].default_value = 1.0
    nt.links.new(ao.outputs['AO'], aor.inputs['Value'])
    nt.links.new(ramp.outputs['Color'], mul.inputs['Color1']); nt.links.new(aor.outputs['Result'], mul.inputs['Color2'])
    nt.links.new(mul.outputs['Color'], b.inputs['Base Color'])

    def area(name, loc, size, energy, col='#FFFFFF', tgt=(0, 0, 0)):
        L = bpy.data.lights.new(name, 'AREA'); L.size = size; L.energy = energy; L.color = srgb(col)[:3]
        o = bpy.data.objects.new(name, L); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        return o
    # one large soft key from the left side, a weak fill from the camera's right, a thin cool rim behind
    area('key', (-260, -40, 230), 95, 1.25e6, '#FFF6EA')   # smaller key: crisper cast shadow under thin parts
    area('fill', (200, -260, 200), 300, 1.6e5, '#F2F4FF')
    area('rim', (60, 300, 90), 120, 3.0e5, '#EAF0FF', (0, 0, 8))
    cam = bpy.data.cameras.new('c'); cam.lens = 70; cam.clip_end = 5000
    co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co)
    tgt = Vector((5, 2, 4)); el, az, dist = math.radians(36), math.radians(-90), 490
    co.location = tgt + Vector((math.cos(el)*math.cos(az), math.cos(el)*math.sin(az), math.sin(el)))*dist
    co.rotation_euler = (tgt - co.location).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = co
    return sc


def islands(bm):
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
    return parts


def load(name, x, rotz, c):
    bpy.ops.wm.stl_import(filepath=os.path.join(STL, name+'.stl'))
    o = bpy.context.selected_objects[0]
    bb = [o.matrix_world @ Vector(v) for v in o.bound_box]
    mn = Vector([min(v[i] for v in bb) for i in range(3)]); mx = Vector([max(v[i] for v in bb) for i in range(3)])
    if name.startswith('ss02'):
        o.location -= Vector((30, 30, mn.z-0.15))
    else:
        o.location -= Vector(((mn.x+mx.x)/2, (mn.y+mx.y)/2, mn.z))
    bpy.ops.object.transform_apply(location=True)
    o.rotation_euler = (0, 0, math.radians(rotz)); o.location = (x, 0, 0)
    bpy.ops.object.transform_apply(location=True, rotation=True)
    o.data.materials.append(mat('act', c['active'], 0.40 if not name.startswith('ss03') else 0.55))
    o.data.materials.append(mat('hold', c['hold'], 0.62))
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    if name.startswith('ss01'):
        parts = islands(bm)
        def span(isl):
            vs = [v.co for g in isl for v in g.verts]
            return max(max(v.x for v in vs)-min(v.x for v in vs), max(v.y for v in vs)-min(v.y for v in vs))
        sp = [span(p) for p in parts]; cut = (max(sp)+min(sp))/2
        for p, s in zip(parts, sp):
            for g in p: g.material_index = 0 if s > cut else 1
        print(name, 'parts', len(parts), 'rings', sum(s > cut for s in sp))
    elif name.startswith('ss02'):
        for g in bm.faces: g.material_index = 0
        backface_clear(o.data.materials[0])
    else:
        # 0.8 mm base skin: every face that lies inside the bottom 0.85 mm band
        for g in bm.faces: g.material_index = 1 if max(v.co.z for v in g.verts) <= 0.85 else 0
        print(name, 'skin faces', sum(g.material_index for g in bm.faces))
        for m in o.data.materials: backface_clear(m)
    bm.to_mesh(o.data); bm.free()
    for p in o.data.polygons: p.use_smooth = False
    # every print STL is a ring of narrow flat facets (SS01 ring tubes, SS02 island walls, SS03 strut nodes):
    # smooth by angle (sharp top/bottom edges stay crisp) and weight normals by face area so flat tops stay flat
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(SMOOTH.get(name[:4], 50)))
    wn = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); wn.keep_sharp = True
    print(name, 'size', tuple(round(v, 1) for v in (mx-mn)))
    return o


def tulle(x, hexc):
    bpy.ops.mesh.primitive_plane_add(size=60, location=(x, 0, 0.08)); t = bpy.context.object
    m = bpy.data.materials.new('tulle'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = srgb(hexc); b.inputs['Roughness'].default_value = 0.75
    tc = nt.nodes.new('ShaderNodeTexCoord'); thr = None
    for ang in (0, 60, 120):
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(ang))
        wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'
        wv.wave_profile = 'TRI'; wv.inputs['Scale'].default_value = 1.0/1.1
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
        if thr is None: thr = wv.outputs['Fac']
        else:
            mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'
            nt.links.new(thr, mx.inputs[0]); nt.links.new(wv.outputs['Fac'], mx.inputs[1]); thr = mx.outputs['Value']
    gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.74
    nt.links.new(thr, gt.inputs[0]); nt.links.new(gt.outputs['Value'], b.inputs['Alpha'])
    t.data.materials.append(m)


for k in PICK:
    c = CW[k]; sc = scene()
    load('ss01-a_mesh_fine', -PITCH, 0, c)
    load('ss02-a_skin_voronoi', 0, 0, c); tulle(0, c['tulle'])
    load('ss03-a_core_lattice', PITCH, 0, c)
    sc.render.filepath = os.path.join(OUT, 'ss_cw_'+k+'.png')
    bpy.ops.render.render(write_still=True)
