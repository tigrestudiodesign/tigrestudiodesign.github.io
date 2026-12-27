"""SOFT SYSTEMS · SS01-B MESH, form up close (b156): a patch of rings and staples from SS01_MESH_STEPS.3dm step 05,
laid flat as printed, rendered close in Blender Cycles. Geometry = parts.json from tools/ss01_parts.py (the exact boxes of the file),
unioned per part; a 0.12 mm edge break (proposed, as a 0.4 mm nozzle would leave anyway) is the only change.
usage: python3 tools/ss01_link_closeup.py parts.json OUT.png SPP W H
env: L_X0 L_X1 L_Y0 L_Y1 (mm window of parts kept), L_CX L_CY L_CZ (camera, mm), L_TX L_TY L_TZ (target, mm), L_LENS, L_FSTOP, L_EXP"""
import bpy, bmesh, json, sys, math, mathutils, os
PJ, OUT, SPP, W, H = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
E = lambda k, d: float(os.environ.get(k, d))
S = .1  # 1 blender unit = 10 mm
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
P = json.load(open(PJ))
X0, X1, Y0, Y1 = E('L_X0', -30), E('L_X1', 6), E('L_Y0', -30), E('L_Y1', 6)
def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    return tuple(x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c) + (1,)
def mat(n, h, r, spec=.5, coat=0, bump=0, bs=180, edge=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(h); b.inputs['Roughness'].default_value = r
    b.inputs['Specular IOR Level'].default_value = spec; b.inputs['Coat Weight'].default_value = coat
    if edge:  # render-time edge break (Cycles bevel node): rounds every edge by `edge` units without touching the mesh
        bv = m.node_tree.nodes.new('ShaderNodeBevel'); bv.inputs['Radius'].default_value = edge; bv.samples = 16
        m.node_tree.links.new(bv.outputs[0], b.inputs['Normal'])
    if bump:
        t = m.node_tree.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = bs; t.inputs['Detail'].default_value = 6
        bp = m.node_tree.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .002
        m.node_tree.links.new(t.outputs[0], bp.inputs['Height']); m.node_tree.links.new(bp.outputs[0], b.inputs['Normal'])
    return m
EB = E('L_EDGE', .15)*S
M = {'ring': mat('ring', '#F4511A', .42, .45, 0, 0, edge=EB), 'staple': mat('staple', '#1E1F22', .38, .5, 0, 0, edge=EB)}
def inside(q):
    lo = [min(b[0][a] for b in q['b']) for a in range(2)]; hi = [max(b[1][a] for b in q['b']) for a in range(2)]
    return lo[0] >= X0 and hi[0] <= X1 and lo[1] >= Y0 and hi[1] <= Y1
n = {'ring': 0, 'staple': 0}
SEC = float(os.environ['L_SECTION']) if 'L_SECTION' in os.environ else None
SECB = float(os.environ['L_SECTION_BACK']) if 'L_SECTION_BACK' in os.environ else None
for q in P:
    if not inside(q): continue
    n[q['t']] += 1
    # exact union of the part's boxes: cells between the box planes, outer faces only, shared vertices (no internal faces)
    A = [sorted({round(e[k], 3) for bx in q['b'] for e in bx}) for k in range(3)]; oc = set()
    mid = lambda k, i: (A[k][i]+A[k][i+1])/2
    for i in range(len(A[0])-1):
        for j in range(len(A[1])-1):
            for l in range(len(A[2])-1):
                m_ = (mid(0, i), mid(1, j), mid(2, l))
                if any(all(lo[k] < m_[k] < hi[k] for k in range(3)) for lo, hi in q['b']): oc.add((i, j, l))
    V = []; F = []; ix = {}
    def vid(t):
        if t not in ix: ix[t] = len(V); V.append(tuple(A[k][t[k]] for k in range(3)))
        return ix[t]
    for i, j, l in oc:
        for d, f in (((1,0,0),((1,0,0),(1,1,0),(1,1,1),(1,0,1))),((-1,0,0),((0,0,0),(0,0,1),(0,1,1),(0,1,0))),((0,1,0),((0,1,0),(0,1,1),(1,1,1),(1,1,0))),((0,-1,0),((0,0,0),(1,0,0),(1,0,1),(0,0,1))),((0,0,1),((0,0,1),(1,0,1),(1,1,1),(0,1,1))),((0,0,-1),((0,0,0),(0,1,0),(1,1,0),(1,0,0)))):
            if (i+d[0], j+d[1], l+d[2]) not in oc: F.append(tuple(vid((i+u, j+v, l+w_)) for u, v, w_ in f))
    me = bpy.data.meshes.new('p'); me.from_pydata([[v[a]*S for a in range(3)] for v in V], [], F)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if n[q['t']] == 1:
        nm = sum(1 for e in bm.edges if not e.is_manifold); print(q['t'], 'verts', len(bm.verts), 'non-manifold edges', nm, flush=True)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(q['t'], me); sc.collection.objects.link(o)
    me.materials.append(M[q['t']])
    for p in me.polygons: p.use_smooth = False
    if SEC is not None:  # section: cut away everything in front of y = SEC (exact boolean, capped)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, (SEC-50)*S, 0)); cb = bpy.context.object; cb.scale = (20, 100*S, 20)
        bpy.context.view_layer.update()
        bo = o.modifiers.new('cut', 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.object = cb; bo.solver = 'EXACT'
        dg = bpy.context.evaluated_depsgraph_get(); m2 = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        o.modifiers.clear(); o.data = m2; bpy.data.objects.remove(cb)
        if SECB is not None:  # and behind y = SECB, leaving a thin slab
            bpy.ops.mesh.primitive_cube_add(size=1, location=(0, (SECB+50)*S, 0)); cb = bpy.context.object; cb.scale = (20, 100*S, 20)
            bpy.context.view_layer.update()
            bo = o.modifiers.new('cut', 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.object = cb; bo.solver = 'EXACT'
            dg = bpy.context.evaluated_depsgraph_get(); m2 = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            o.modifiers.clear(); o.data = m2; bpy.data.objects.remove(cb)
print('parts', n, flush=True)
# build plate: dark graphite PEI-like sheet, then a graded sweep behind
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0)); fl = bpy.context.object
fl.data.materials.append(mat('plate', '#2A2A2D', .62, .35, 0, .25, 900))
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 14, 8), rotation=(math.radians(90), 0, 0)); bk = bpy.context.object
bk.data.materials.append(mat('back', os.environ.get('L_BACK', '#1A1A1C'), .9, .1))
if E('L_BACKEMIT', 0):  # section only: a softly glowing backdrop so the air gaps read as light
    bb = bk.data.materials[0].node_tree.nodes['Principled BSDF']; bb.inputs['Emission Color'].default_value = lin(os.environ.get('L_BACK', '#1A1A1C')); bb.inputs['Emission Strength'].default_value = E('L_BACKEMIT', 0)
if SEC is not None and SECB is not None:  # the build plate, cut by the same slab
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-18*S, (SEC+SECB)/2*S, -.6*S)); bed = bpy.context.object; bed.scale = (40*S, (SECB-SEC)*S, 1.2*S)
    bed.data.materials.append(mat('bed', '#3A3A3E', .55, .35))
    fl.hide_render = True
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = lin('#141416'); w.node_tree.nodes['Background'].inputs[1].default_value = E('L_WORLD', .25)
def area(loc, size, sy, pw, col=(1, 1, 1), look=(0, 0, 0)):
    L = bpy.data.lights.new('a', 'AREA'); L.shape = 'RECTANGLE'; L.size = size; L.size_y = sy; L.energy = pw; L.color = col
    o = bpy.data.objects.new('a', L); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (mathutils.Vector(look)-mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
T = mathutils.Vector((E('L_TX', -12)*S, E('L_TY', -12)*S, E('L_TZ', 1.5)*S))
area((T.x-4.5, T.y-1.5, 3.2), 2.2, 1.6, E('L_KEY', 260), (1, .97, .93), T)       # soft key, left
area((T.x+3.5, T.y-3.0, 1.6), 3.0, 1.2, E('L_FILL', 45), (.92, .95, 1), T)        # weak fill, right front
area((T.x+1.0, T.y+5.0, 2.4), 4.0, .5, E('L_RIM', 220), (1, .95, .9), T)         # thin rim from behind
c = bpy.data.cameras.new('c'); c.lens = E('L_LENS', 70); co = bpy.data.objects.new('c', c); sc.collection.objects.link(co); sc.camera = co
co.location = (E('L_CX', 10)*S, E('L_CY', -60)*S, E('L_CZ', 40)*S)
co.rotation_euler = (T-co.location).to_track_quat('-Z', 'Y').to_euler()
c.dof.use_dof = True; c.dof.focus_distance = (co.location-T).length; c.dof.aperture_fstop = E('L_FSTOP', 8)
c.sensor_width = 36
if SEC is not None:
    c.type = 'ORTHO'; c.ortho_scale = E('L_ORTHO', 14)*S; c.dof.use_dof = False
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 8
sc.render.resolution_x = W; sc.render.resolution_y = H
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = E('L_EXP', 0)
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
