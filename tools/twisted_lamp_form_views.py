"""TWISTED RIBBED LAMP · FORM views from the model (Dec 23 2026). Tigre Studio.
Geometry: twisted-lamp/lamp-data.json, the rings sampled from Henry's Grasshopper definition that the page's
3D engine draws (preset ORIGINAL: 41 rings x 384 outer points, 96 inner points, 120 deg twist, 200 mm).
The shade is rebuilt exactly as the page's JS does (same decode, same twist, same inner-skin interpolation),
then refined with Catmull-Rom interpolation (x3 around, x4 up) so the loft reads as a smooth surface.
Base: the page's lathe profile (R 62, 28 high, 6 mm seat) carved with the stated features:
groove = shade footprint + 0.3 mm, LED pocket 50 x 8, centre hole 6, underside cable slot (6 wide, modelled).
usage: python3.11 tools/twisted_lamp_form_views.py <rib|joint|elev|elevlit|clay> <out.png> [W H spp] [--obj out.obj]
Writes <out.png>.json with mm->px mapping for the elevation views.
"""
import sys, os, json, math, base64, array
import bpy, bmesh
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'twisted-lamp', 'lamp-data.json')
argv = sys.argv[1:]
OBJ = None
if '--obj' in argv:
    k = argv.index('--obj'); OBJ = argv[k+1]; argv = argv[:k] + argv[k+2:]
SHOT, OUT = argv[0], argv[1]
W, H, SPP = [int(v) for v in (argv[2:5] or (1400, 1400, 64))]
MM = .001
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene

# ---------------- shade, as the page builds it ----------------
d = json.load(open(DATA)); P = d['presets'][0]; M, L, Mi, HT = d['M'], d['L'], d['Mi'], d['H']
dec = lambda s: [v/100 for v in array.array('h', base64.b64decode(s))]
o_ = dec(P['ro']); i_ = dec(P['ri']); tw = P['tw']
RO = [[o_[i*M+j] for j in range(M)] for i in range(L)]
RI = []
for i in range(L):
    row = []
    for j in range(M):
        u = j/4; j0 = int(math.floor(u)) % Mi; j1 = (j0+1) % Mi; f = u-math.floor(u)
        row.append(i_[i*Mi+j0]*(1-f)+i_[i*Mi+j1]*f)
    RI.append(row)
def cr(p0, p1, p2, p3, t):
    return .5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t*t*t)
SA, SU = 3, 4   # refine around, up
def refine_ring(r):
    n = len(r); out = []
    for j in range(n):
        for s in range(SA): out.append(cr(r[j-1], r[j], r[(j+1) % n], r[(j+2) % n], s/SA))
    return out
RO = [refine_ring(r) for r in RO]; RI = [refine_ring(r) for r in RI]; MA = M*SA
def up(rows, k, t):
    g = lambda q: rows[max(0, min(L-1, q))]
    return [cr(g(k-1)[j], g(k)[j], g(k+1)[j], g(k+2)[j], t) for j in range(len(rows[0]))] if isinstance(rows[0], list) else cr(g(k-1), g(k), g(k+1), g(k+2), t)
ROF, RIF, TWF = [], [], []
for k in range(L-1):
    for s in range(SU):
        t = s/SU; ROF.append(up(RO, k, t)); RIF.append(up(RI, k, t)); TWF.append(up(tw, k, t))
ROF.append(RO[-1]); RIF.append(RI[-1]); TWF.append(tw[-1]); LF = len(ROF)
bm = bmesh.new(); VO = []; VI = []
for i in range(LF):
    z = i/(LF-1)*HT; a0 = TWF[i]; ro = []; ri = []
    for j in range(MA):
        a = 2*math.pi*j/MA + a0; c, s = math.cos(a), math.sin(a)
        # page: three (o c, y, -o s) -> Blender Z-up (o c, o s, y)
        ro.append(bm.verts.new((ROF[i][j]*c*MM, ROF[i][j]*s*MM, z*MM)))
        ri.append(bm.verts.new((RIF[i][j]*c*MM, RIF[i][j]*s*MM, z*MM)))
    VO.append(ro); VI.append(ri)
for i in range(LF-1):
    for j in range(MA):
        k = (j+1) % MA
        bm.faces.new((VO[i][j], VO[i][k], VO[i+1][k], VO[i+1][j]))
        bm.faces.new((VI[i][j], VI[i+1][j], VI[i+1][k], VI[i][k]))
for j in range(MA):
    k = (j+1) % MA
    bm.faces.new((VO[0][j], VI[0][j], VI[0][k], VO[0][k]))
    bm.faces.new((VO[-1][j], VO[-1][k], VI[-1][k], VI[-1][j]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new('shade'); bm.to_mesh(me); bm.free()
shade = bpy.data.objects.new('shade', me); sc.collection.objects.link(shade)
for p in me.polygons: p.use_smooth = True
bx = [v.co.x/MM for v in me.vertices]; by = [v.co.y/MM for v in me.vertices]
BBOX = dict(w=max(bx)-min(bx), d=max(by)-min(by), xmin=min(bx), xmax=max(bx), ymin=min(by), ymax=max(by))
# footprint of ring 0 (raw page samples) for the groove
F_O = [(RO[0][j], 2*math.pi*j/MA + tw[0]) for j in range(MA)]
F_I = [(RI[0][j], 2*math.pi*j/MA + tw[0]) for j in range(MA)]

# ---------------- base, the page's lathe profile ----------------
R, Hb, seat = 62, 28, 6; zb = seat-Hb
X = [0, .80, .76, 1, .97, 0]; Z = [0, 0, .35, .8, 1, 1]
raw = [Vector((x*R, zb+Z[i]*Hb)) for i, x in enumerate(X)]; prof = []
for i, p in enumerate(raw):
    if i in (0, len(raw)-1): prof.append(p); continue
    a, b = raw[i-1], raw[i+1]; r = 4
    # page uses r = 4 on every corner; on the short top segment (5.9 mm) the two fillets overlap, so cap r at 45 % of each side
    p1 = p+(a-p).normalized()*min(r, .45*(a-p).length); p2 = p+(b-p).normalized()*min(r, .45*(b-p).length)
    for k in range(7):
        t = k/6; prof.append(p1*(1-t)**2 + p*(2*t*(1-t)) + p2*t*t)
def lathe(name, prof, seg=192):
    bm = bmesh.new(); rings = []
    for (r, z) in prof:
        if r < 1e-6: rings.append([bm.verts.new((0, 0, z*MM))]); continue
        rings.append([bm.verts.new((r*math.cos(2*math.pi*k/seg)*MM, r*math.sin(2*math.pi*k/seg)*MM, z*MM)) for k in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            k1 = (k+1) % seg
            if len(a) == 1: bm.faces.new((a[0], b[k], b[k1]))
            elif len(b) == 1: bm.faces.new((a[k], b[0], a[k1]))
            else: bm.faces.new((a[k], b[k], b[k1], a[k1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    for p in me.polygons: p.use_smooth = True
    return o
base = lathe('base', [(p.x, p.y) for p in prof])
def prism(name, poly, z0, z1):
    bm = bmesh.new(); b0 = [bm.verts.new((x*MM, y*MM, z0*MM)) for x, y in poly]; b1 = [bm.verts.new((x*MM, y*MM, z1*MM)) for x, y in poly]
    n = len(poly)
    for k in range(n): bm.faces.new((b0[k], b0[(k+1) % n], b1[(k+1) % n], b1[k]))
    bm.faces.new(b0[::-1]); bm.faces.new(b1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
def circ(r, n=96, cx=0, cy=0): return [(cx+r*math.cos(2*math.pi*k/n), cy+r*math.sin(2*math.pi*k/n)) for k in range(n)]
def boolean(o, cutter, op='DIFFERENCE'):
    m = o.modifiers.new('b', 'BOOLEAN'); m.operation = op; m.object = cutter; m.solver = 'EXACT'
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='b')
    bpy.data.objects.remove(cutter)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-6); bm.to_mesh(o.data); bm.free()
CL = .3
def ring_prism(name, outer, inner, z0, z1):
    # groove cutter: closed annular solid between the two footprints (same point count, same angles)
    bm = bmesh.new(); n = len(outer)
    lv = lambda poly, z: [bm.verts.new((x*MM, y*MM, z*MM)) for x, y in poly]
    o0, o1, i0, i1 = lv(outer, z0), lv(outer, z1), lv(inner, z0), lv(inner, z1)
    for k in range(n):
        q = (k+1) % n
        bm.faces.new((o0[k], o0[q], o1[q], o1[k])); bm.faces.new((i0[k], i1[k], i1[q], i0[q]))
        bm.faces.new((o1[k], o1[q], i1[q], i1[k])); bm.faces.new((o0[k], i0[k], i0[q], o0[q]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
CAP_EARLY = SHOT == 'joint'
if CAP_EARLY:
    capm = bpy.data.materials.new('cap_early')
    base.data.materials.append(bpy.data.materials.new('walnut_slot')); base.data.materials.append(capm)
    cut = prism('cut', [(-200, -200), (200, -200), (200, 0), (-200, 0)], -60, 260); cut.rotation_euler.z = math.radians(.7); cut.location.y = -.00005
    cut.data.materials.append(capm)
    m = base.modifiers.new('b', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = cut; m.solver = 'EXACT'; m.material_mode = 'TRANSFER'
    bpy.context.view_layer.objects.active = base; bpy.ops.object.modifier_apply(modifier='b'); bpy.data.objects.remove(cut)

boolean(base, prism('pocket', circ(25), seat-8, seat+2))
boolean(base, ring_prism('groove', [((r+CL)*math.cos(a), (r+CL)*math.sin(a)) for r, a in F_O[::2]],
                         [((r2-CL)*math.cos(a2), (r2-CL)*math.sin(a2)) for (r2, a2) in F_I[::2]], 0, seat+2))
boolean(base, prism('hole', circ(3, 48), zb-2, seat))
boolean(base, prism('slot', [(0, -3), (R+5, -3), (R+5, 3), (0, 3)], zb-2, zb+6))
for p in base.data.polygons: p.use_smooth = True
bpy.context.view_layer.objects.active = base; base.select_set(True)
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35)); base.select_set(False)
# LED puck stand-in (bought in: 49 x <= 8 mm), sits in the pocket
puck = lathe('puck', [(0, seat-8), (24.5, seat-8), (24.5, seat-1.2), (23.5, seat-.9), (0, seat-.9)], 96)
if OBJ:
    for o in (shade, base, puck): o.select_set(True)
    bpy.ops.wm.obj_export(filepath=OBJ, export_selected_objects=True, export_materials=False, forward_axis='NEGATIVE_Y', up_axis='Z', global_scale=1000)
    for o in (shade, base, puck): o.select_set(False)

# ---------------- materials ----------------
def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]+[1]
def mat(n, col, rough=.5, spec=.4, grain=0, scale=2600, coat=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = spec
    b.inputs['Coat Weight'].default_value = coat
    if grain:
        n1 = nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = scale; n1.inputs['Detail'].default_value = 4
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = grain; bp.inputs['Distance'].default_value = .0001
        nt.links.new(n1.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m, nt, b
LIT = SHOT == 'elevlit'
def pla():
    # matte PLA #F4F1E9 (CMF spec, <= 10 GU): diffuse + translucent surface, absorbing volume so thick fins pass less light than 1.6 mm valleys
    m = bpy.data.materials.new('pla'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links
    N.remove(N['Principled BSDF']); out = N['Material Output']
    pb = N.new('ShaderNodeBsdfPrincipled'); pb.inputs['Base Color'].default_value = lin('#F4F1E9'); pb.inputs['Roughness'].default_value = .62; pb.inputs['Specular IOR Level'].default_value = .3
    # layer lines (0.2 mm), as printed: fine horizontal bump
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); Lk.new(tc.outputs['Object'], sep.inputs[0])
    mth = N.new('ShaderNodeMath'); mth.operation = 'MULTIPLY'; mth.inputs[1].default_value = math.pi*2/0.0002; Lk.new(sep.outputs['Z'], mth.inputs[0])
    sn = N.new('ShaderNodeMath'); sn.operation = 'SINE'; Lk.new(mth.outputs[0], sn.inputs[0])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .06; bp.inputs['Distance'].default_value = .00003
    Lk.new(sn.outputs[0], bp.inputs['Height']); Lk.new(bp.outputs['Normal'], pb.inputs['Normal'])
    tr = N.new('ShaderNodeBsdfTranslucent'); tr.inputs['Color'].default_value = lin('#FFF1DC')
    mx = N.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = .55 if LIT else .18
    Lk.new(pb.outputs[0], mx.inputs[1]); Lk.new(tr.outputs[0], mx.inputs[2]); Lk.new(mx.outputs[0], out.inputs['Surface'])
    va = N.new('ShaderNodeVolumeAbsorption'); va.inputs['Color'].default_value = lin('#F6E7CF'); va.inputs['Density'].default_value = 520
    Lk.new(va.outputs[0], out.inputs['Volume'])
    return m
PLA = pla()
WAL, wnt, wb = mat('walnut', '#8B5A3C', .5, .35)
# turned walnut: grain bands running across the base (wave texture), hard-wax oil 10-15 GU
wtc = wnt.nodes.new('ShaderNodeTexCoord'); wv = wnt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'; wv.inputs['Scale'].default_value = 140; wv.inputs['Distortion'].default_value = 5; wv.inputs['Detail'].default_value = 3
wnt.links.new(wtc.outputs['Object'], wv.inputs['Vector']); ramp = wnt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = lin('#5E3A24'); ramp.color_ramp.elements[1].color = lin('#9C6846')
wnt.links.new(wv.outputs['Fac'], ramp.inputs[0]); wnt.links.new(ramp.outputs[0], wb.inputs['Base Color'])
PUCK, pnt, pbs = mat('puck', '#EDEAE4', .35, .3)
if LIT:
    pbs.inputs['Emission Color'].default_value = lin('#FFB35C'); pbs.inputs['Emission Strength'].default_value = 6
CAP, _, _ = mat('cap', '#FF5A1F', .55, .25)
CAPB, _, _ = mat('cap_base', '#4A2F1F', .6, .25)
CAPP, _, _ = mat('cap_puck', '#B9BBBE', .5, .25)
shade.data.materials.append(PLA); puck.data.materials.append(PUCK)
if CAP_EARLY:
    base.data.materials[0] = WAL; base.data.materials[1] = CAPB
    for p in base.data.polygons:
        if p.material_index == 1: p.use_smooth = False
else: base.data.materials.append(WAL)
if SHOT == 'clay':
    CLm, _, _ = mat('clay', '#ECE8E0', .7, .25)
    for o in (shade, base, puck): o.data.materials.clear(); o.data.materials.append(CLm)

# ---------------- section for the joint view ----------------
if SHOT == 'joint':
    # cut away the half facing camera on a plane through the axis (turned 0.7 deg so it misses the lathe's meridian edges);
    # the cut faces take the orange cap
    for o in (shade, puck):
        cut = prism('cut', [(-200, -200), (200, -200), (200, 0), (-200, 0)], -60, 260); cut.rotation_euler.z = math.radians(.7); cut.location.y = -.00005
        cm = CAP if o is shade else CAPP
        cut.data.materials.append(cm)
        o.data.materials.append(cm)
        m = o.modifiers.new('b', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = cut; m.solver = 'EXACT'; m.material_mode = 'TRANSFER'
        bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='b'); bpy.data.objects.remove(cut)
        for p in o.data.polygons:
            if o.data.materials[p.material_index].name == cm.name: p.use_smooth = False
        print('SECT', o.name, len(o.data.vertices))

# ---------------- studio ----------------
DARK = LIT
FLOOR = '#1A1918' if DARK else '#E3DED4'; GRIDC = '#262422' if DARK else '#CDC6B9'
def cove():
    bm = bmesh.new()
    pr = [(-1.6, 0.0)] + [(0.18 + 0.28*math.sin(math.radians(90*i/24)), 0.28 - 0.28*math.cos(math.radians(90*i/24))) for i in range(25)] + [(0.46, 1.6)]
    rows = [[bm.verts.new((x, y, z - .022)) for (y, z) in pr] for x in (-2, 2)]
    for j in range(len(pr)-1): bm.faces.new((rows[0][j], rows[1][j], rows[1][j+1], rows[0][j+1]))
    me = bpy.data.meshes.new('cyc'); bm.to_mesh(me); o = bpy.data.objects.new('cyc', me); sc.collection.objects.link(o)
    for p in me.polygons: p.use_smooth = True
    m = bpy.data.materials.new('floor'); m.use_nodes = True; N = m.node_tree.nodes; Lk = m.node_tree.links; b = N['Principled BSDF']
    b.inputs['Roughness'].default_value = .85; b.inputs['Specular IOR Level'].default_value = .2
    tc = N.new('ShaderNodeTexCoord'); br = N.new('ShaderNodeTexBrick'); br.offset = 0; br.squash = 1
    br.inputs['Scale'].default_value = 1; br.inputs['Brick Width'].default_value = .02; br.inputs['Row Height'].default_value = .02; br.inputs['Mortar Size'].default_value = .00025
    for k in ('Color1', 'Color2'): br.inputs[k].default_value = lin(FLOOR)
    br.inputs['Mortar'].default_value = lin(GRIDC); Lk.new(tc.outputs['Object'], br.inputs['Vector'])
    Lk.new(br.outputs['Color'], b.inputs['Base Color'])
    o.data.materials.append(m); return o
ELEV = SHOT in ('elev', 'elevlit')
if not ELEV: cove()
else:
    # true elevation: vertical grid backdrop behind, a floor that takes the contact shadow but casts none on the backdrop
    cy = cove(); cy.location.y = 10   # keep the material, park the cove out of view
    def plane(name, verts):
        me = bpy.data.meshes.new(name); me.from_pydata(verts, [], [(0, 1, 2, 3)]); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
        o.data.materials.append(cy.data.materials[0]); return o
    wm, _, _ = mat('wall', '#1A1918' if DARK else '#E6E1D7', .9, .2)
    w_ = plane('wall', [(-1, .25, -1), (1, .25, -1), (1, .25, 1), (-1, .25, 1)]); w_.data.materials[0] = wm
    fl = plane('floor', [(-1, -.25, -.022), (1, -.25, -.022), (1, .25, -.022), (-1, .25, -.022)]); fl.visible_shadow = False; fl.visible_camera = False
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True
wd.node_tree.nodes['Background'].inputs['Color'].default_value = lin('#D9D3C7'); wd.node_tree.nodes['Background'].inputs['Strength'].default_value = .01 if DARK else .06
def area(name, loc, size, energy, col='#ffffff', tgt=(0, 0, .09), sy=None):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size = size; l.size_y = sy or size
    l.energy = energy; l.color = lin(col)[:3]
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
K = float(os.environ.get('KEY', '14'))
if not LIT:
    if SHOT == 'rib':
        # raking key from the side so every fin throws a shadow line
        area('key', (-.55, -.12, .22), .35, K*1.1, tgt=(0, 0, .14), sy=.6)
        area('fill', (.5, -.45, .2), .5, K*.07, '#EEF3FF')
        area('rim', (.3, .45, .35), .2, K*.6, tgt=(0, 0, .15))
    else:
        area('key', (-.5, -.45, .5), .55, K, tgt=(0, 0, .08), sy=.4)
        area('fill', (.62, -.3, .18), .5, K*.08, '#EEF3FF')
        area('rim', (.35, .45, .3), .22, K*.7, tgt=(0, 0, .1))
        area('top', (0, .05, .7), .3, K*.2, tgt=(0, 0, .1))
else:
    bl = bpy.data.lights.new('bulb', 'POINT'); bl.energy = float(os.environ.get('BULB', '2')); bl.color = lin('#FFC27A')[:3]; bl.shadow_soft_size = .02
    bo = bpy.data.objects.new('bulb', bl); sc.collection.objects.link(bo); bo.location = (0, 0, .03)
    bl2 = bpy.data.lights.new('bulb2', 'POINT'); bl2.energy = float(os.environ.get('BULB', '2'))*.6; bl2.color = lin('#FFD39A')[:3]; bl2.shadow_soft_size = .03
    bo2 = bpy.data.objects.new('bulb2', bl2); sc.collection.objects.link(bo2); bo2.location = (0, 0, .09)
    area('rim', (-.4, .4, .3), .3, 1.2, '#FFE0C0', tgt=(0, 0, .02))

cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
def look(loc, tgt, lens, f=None):
    co.location = loc; dv = Vector(tgt)-Vector(loc); co.rotation_euler = dv.to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens
    if f: cam.dof.use_dof = True; cam.dof.aperture_fstop = f; cam.dof.focus_distance = dv.length
info = dict(bbox=BBOX)
if SHOT in ('rib', 'clay'):
    # three-quarter from above the open top rim: the cut end shows the fin profile and the inner skin
    look((.13, -.27, .30), (.004, -.04, .182), 135, 9)
elif SHOT == 'joint':
    look((.20, -.46, .17), (0, 0, .006), 120, 11)
elif SHOT in ('elev', 'elevlit'):
    cam.type = 'ORTHO'; OS = .34; cam.ortho_scale = OS; cz = .089
    co.location = (0, -1.2, cz); co.rotation_euler = (math.radians(90), 0, 0)
    k = max(W, H)/(OS/MM); info.update(px_per_mm=k, cx=W/2, cz_mm=cz/MM, cy=H/2)
sc.render.resolution_x = W; sc.render.resolution_y = H
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 10; sc.cycles.transmission_bounces = 10; sc.cycles.volume_bounces = 2
sc.render.threads_mode = 'FIXED'; sc.render.threads = 2
sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = float(os.environ.get('EXP', '0'))
sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
json.dump(info, open(OUT+'.json', 'w'))
bpy.ops.render.render(write_still=True)
print('done', OUT, BBOX)
