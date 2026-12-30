"""FOUND FORMS · RIPPLE PLATES and RIPPLE VASE as lit product shots (Blender Cycles), built from the page's own rules.
Geometry comes straight from found-forms/live.js:
  plates: the ripple rule (every vertex measures its distance to one or two drops, the distance goes through a cosine
          that fades with distance, the vertex moves in Z). Page sliders: WAVES 5, HEIGHT 22 % (PAMP). Size: 240 x 240 mm
          (AT REAL SIZE). To make a castable plate the field is faded to zero into a flat 12 mm rim, the top sits on a
          flat-bottomed 8 mm slab with a 1 deg drafted side wall and a 1 mm round (modelling values, labelled on the page).
  vase:   the vase rule (Catmull-Rom profile, ripple along the surface normals from the point [.95,-.35,.5]),
          page sliders WAVES 3.5, DEPTH 65 % (VAMP), scaled to 200 mm across x 124 mm tall, 4 mm wall, flat foot; orange lip.
Nothing has been cast: these are renders of the rule.
Light: one large soft key from camera-left, a weak fill (~a tenth), a rim from behind-right linked to the parts only,
a dim overhead panel for the gloss to reflect, a graded sweep darker toward the back, contact shadows from the key.
usage: /usr/bin/python3.11 tools/ff_ripple_lead_render.py plates|vase OUT.png [W H SPP]
env: KEY RIM EXPO CAM_EL CAM_AZ DIST LENS
Shipped look (Dec 29 2026, EXR toned with tools/tg3_hero_tone.py): plates WIN0=.40 PAMP=22 TRANS=.15 KEY=28 DIST=1.55 CAM_EL=46, tone EXPO=-1.0 KNEE=.85;
vase KEYSZ=1.0 VROUGH=.16 COATR=.06 VAMP=65 LIP0=.70 LIP1=.80 KEY=9 DIST=0.95, tone EXPO=-1.3 KNEE=.78; both 1800x1200, 128 spp,
exposure set so no part pixel clips; highlights roll off above the knee instead of clipping.
"""
import sys, os, math, bpy, bmesh
from mathutils import Vector

MODE, OUT = sys.argv[1], sys.argv[2]
W, H, SPP = (int(x) for x in (sys.argv[3:6] or (1800, 1200, 96)))
E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene

def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]+[1]

def smoothstep(a, b, x):
    t = min(1, max(0, (x-a)/(b-a))); return t*t*(3-2*t)

# ---------------- materials
def resin(hexc, name):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(hexc); b.inputs['Roughness'].default_value = E('RROUGH', .07)
    b.inputs['Transmission Weight'].default_value = E('TRANS', .35); b.inputs['IOR'].default_value = 1.5
    b.inputs['Subsurface Weight'].default_value = E('SSSW', .45); ss = E('SSSR', 1.0); b.inputs['Subsurface Radius'].default_value = (.006*ss, .002*ss, .0008*ss)
    b.inputs['Subsurface Scale'].default_value = 1.0
    b.inputs['Coat Weight'].default_value = .6; b.inputs['Coat Roughness'].default_value = E('RCOATR', .03)
    return m

def glaze(hexc, name, rough=.12):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(hexc); b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = E('COATW', 1.0); b.inputs['Coat Roughness'].default_value = E('COATR', .04); b.inputs['Coat IOR'].default_value = 1.52
    return m

def sweep_mat():
    m = bpy.data.materials.new('sweep'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = .85
    tc = t.nodes.new('ShaderNodeTexCoord'); sep = t.nodes.new('ShaderNodeSeparateXYZ'); ramp = t.nodes.new('ShaderNodeValToRGB')
    t.links.new(tc.outputs['Generated'], sep.inputs['Vector']); t.links.new(sep.outputs['Y'], ramp.inputs['Fac'])
    ramp.color_ramp.elements[0].position = .25; ramp.color_ramp.elements[0].color = lin('#5E5A54')
    ramp.color_ramp.elements[1].position = .95; ramp.color_ramp.elements[1].color = lin('#1C1B19')
    t.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    return m

# ---------------- plates (live.js ripple rule)
def ripple(x, y, drops, freq=5.0, amp=float(os.environ.get('PAMP', 18))):
    z = 0.0
    for ax, ay in drops:
        d = math.hypot(x-ax, y-ay); z += math.cos(d*freq*math.pi)*max(0.0, 1-d/1.45)
    return z*amp/100*.26/len(drops)

def plate(name, drops, mat, N=260, SIZE=.240, T=.008, RIM=.10, DRAFT=1.0):
    half = SIZE/2; nexp = 10.0                      # superellipse footprint: square with soft corners
    def foot(u, v):
        r = max(abs(u), abs(v))
        if r < 1e-9: return 0.0, 0.0, 0.0
        s = (abs(u)**nexp+abs(v)**nexp)**(1/nexp); k = r/s
        return u*k, v*k, r
    bm = bmesh.new(); top = {}; bot = {}
    for i in range(N+1):
        for j in range(N+1):
            u, v = i/N*2-1, j/N*2-1; x, y, r = foot(u, v)
            w = 1-smoothstep(E('WIN0', 1-RIM-.28), 1-RIM, r)    # field fades to zero, then a flat rim band
            z = T+ripple(x, y, drops)*half*w
            top[i, j] = bm.verts.new((x*half, y*half, z))
            ins = T*math.tan(math.radians(DRAFT))/half  # drafted wall: the foot is a little smaller
            bot[i, j] = bm.verts.new((x*half*(1-ins), y*half*(1-ins), 0))
    for i in range(N):
        for j in range(N):
            bm.faces.new((top[i, j], top[i+1, j], top[i+1, j+1], top[i, j+1]))
            bm.faces.new((bot[i, j], bot[i, j+1], bot[i+1, j+1], bot[i+1, j]))
    ring = [(i, 0) for i in range(N)]+[(N, j) for j in range(N)]+[(i, N) for i in range(N, 0, -1)]+[(0, j) for j in range(N, 0, -1)]
    for a, b in zip(ring, ring[1:]+ring[:1]):
        bm.faces.new((bot[a], bot[b], top[b], top[a]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    bv = o.modifiers.new('round', 'BEVEL'); bv.width = .001; bv.segments = 3; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(40)
    bv.harden_normals = False
    return o

# ---------------- vase (live.js vase rule)
def vase(name, body, lipm, freq=3.5, amp=float(os.environ.get('VAMP', 30)), nu=260, nv=160):
    K = [[.34, -.62], [.74, -.42], [.98, -.05], [.9, .34], [.6, .56], [.42, .53], [.4, .3]]
    def pr(t):
        q = t*(len(K)-1); a = min(len(K)-2, int(math.floor(q))); u = q-a
        p0 = K[max(0, a-1)]; p1 = K[a]; p2 = K[a+1]; p3 = K[min(len(K)-1, a+2)]
        return [.5*(2*p1[d]+(p2[d]-p0[d])*u+(2*p0[d]-5*p1[d]+4*p2[d]-p3[d])*u*u+(3*p1[d]-p0[d]-3*p2[d]+p3[d])*u*u*u) for d in (0, 1)]
    at = (.95, -.35, .5); S = .200/1.96       # page: 200 mm across
    V = []; tv = []
    for j in range(nv+1):
        t = j/nv; p = pr(t); q0 = pr(max(0, t-.005)); q1 = pr(min(1, t+.005))
        tx, tz = q1[0]-q0[0], q1[1]-q0[1]; m = math.hypot(tx, tz) or 1; nr, nz = tz/m, -tx/m
        for i in range(nu):
            a = i/nu*2*math.pi; x, y, z = p[0]*math.cos(a), p[0]*math.sin(a), p[1]
            d = math.dist((x, y, z), at); f = math.sin(d*freq*math.pi)*amp/100*.13*max(0, 1-d/2.6)
            V.append(((x+nr*math.cos(a)*f)*S, (y+nr*math.sin(a)*f)*S, (z+nz*f+.62)*S)); tv.append(t)
    F = [(j*nu+i, j*nu+(i+1) % nu, (j+1)*nu+(i+1) % nu, (j+1)*nu+i) for j in range(nv) for i in range(nu)]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update()
    me.materials.append(body); me.materials.append(lipm)
    for k, p in enumerate(me.polygons):
        p.use_smooth = True; j = k//nu
        tt = (j+.5)/nv; p.material_index = 1 if E('LIP0', .655) < tt < E('LIP1', .845) else 0      # lip band: the rolled rim only, the inside stays pink
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    # flat foot: close the bottom ring with a disc (page: slip-cast, 4 mm wall)
    bm = bmesh.new(); ring = [bm.verts.new(V[i]) for i in range(nu)]; c = bm.verts.new((0, 0, 0))
    for i in range(nu): bm.faces.new((ring[(i+1) % nu], ring[i], c))
    fm = bpy.data.meshes.new(name+' foot'); bm.to_mesh(fm); bm.free(); fm.materials.append(body)
    fo = bpy.data.objects.new(name+' foot', fm); sc.collection.objects.link(fo)
    so = o.modifiers.new('wall', 'SOLIDIFY'); so.thickness = .004; so.offset = -1; so.use_even_offset = True; so.use_rim = True
    o.modifiers.new('sub', 'SUBSURF').levels = 1
    return [o, fo]

parts = []
if MODE == 'plates':
    A = plate('plate one drop', [(0, 0)], resin('#FF6A1A', 'resin orange A'))
    B = plate('plate two drops', [(-.55, -.4), (.6, .45)], resin('#FF6A1A', 'resin orange B'))
    A.location = (-.135, .02, 0); A.rotation_euler.z = math.radians(8)
    B.location = (.135, -.03, 0); B.rotation_euler.z = math.radians(-14)
    parts = [A, B]; tgt = Vector((0, -.005, .006)); DEF = dict(CAM_EL=38, CAM_AZ=-6, DIST=1.25, LENS=85)
    SW = 2.4; KEYLOC = (-.85, -.20, .62); KEYSZ = .9; KEYE = 120
else:
    pink = glaze('#F2A3C0', 'glaze candy pink', E('VROUGH', .12)); orange = glaze('#FF5A1F', 'glaze orange lip', .10)
    parts = vase('ripple vase', pink, orange)
    for p_ in parts: p_.rotation_euler.z = math.radians(E('VROT', 0))   # turn the vase on its foot; the rule is unchanged
    tgt = Vector((0, 0, .055)); DEF = dict(CAM_EL=24, CAM_AZ=-12, DIST=.72, LENS=85)
    SW = 1.6; KEYLOC = (-.50, -.12, .38); KEYSZ = .55; KEYE = 45

# ---------------- sweep (floor curving up into a wall behind)
bpy.ops.mesh.primitive_plane_add(size=1); sw = bpy.context.object; sw.name = 'sweep'
sw.scale = (SW, SW*.75, 1); bpy.ops.object.transform_apply(scale=True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=60); bpy.ops.object.mode_set(mode='OBJECT')
Y0 = SW*.1; R = SW*.2
for v in sw.data.vertices:
    y = v.co.y
    if y > Y0:
        d = y-Y0; a = min(d/R, math.pi/2); v.co.y = Y0+R*math.sin(a); v.co.z = R*(1-math.cos(a))+max(0, d-R*math.pi/2)
sw.data.materials.append(sweep_mat()); bpy.ops.object.shade_smooth()

# ---------------- lights
def area(name, size, energy, loc, aim, col=(1, 1, 1), shape='DISK'):
    L = bpy.data.lights.new(name, 'AREA'); L.size = size; L.energy = energy; L.color = col; L.shape = shape
    if shape == 'RECTANGLE': L.size_y = size*.5
    o = bpy.data.objects.new(name, L); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(aim)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
KEYSZ = E('KEYSZ', KEYSZ); k = E('KEY', KEYE); s = KEYSZ/.45
area('key', KEYSZ, k, KEYLOC, tgt, (1, .97, .93), 'RECTANGLE')
area('fill', KEYSZ*1.3, k*.08, (KEYLOC[0]*-.7, KEYLOC[0]*1.3, KEYLOC[2]*.8), tgt, (.93, .96, 1))
rim = area('rim', KEYSZ*.3, E('RIM', k*.3), (-KEYLOC[0]*.55, -KEYLOC[0]*.85, KEYLOC[2]*.35), tgt+Vector((0, 0, .004)))
area('top', KEYSZ*2, k*.03, (tgt.x-.05*s, tgt.y+.1*s, KEYLOC[2]*1.8), tgt, (1, 1, 1), 'RECTANGLE')
col = bpy.data.collections.new('parts')
for p in parts: col.objects.link(p)
rim.light_linking.receiver_collection = col
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (.02, .02, .021, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = .3

# ---------------- camera
EL, AZ = math.radians(E('CAM_EL', DEF['CAM_EL'])), math.radians(E('CAM_AZ', DEF['CAM_AZ'])); D = E('DIST', DEF['DIST'])
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.location = tgt+Vector((D*math.cos(EL)*math.sin(AZ), -D*math.cos(EL)*math.cos(AZ), D*math.sin(EL)))
cam.rotation_euler = (tgt-cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.lens = E('LENS', DEF['LENS']); cam.data.sensor_width = 36
cam.data.dof.use_dof = True; cam.data.dof.focus_distance = (tgt-cam.location).length; cam.data.dof.aperture_fstop = E('FSTOP', 11)

# ---------------- render
r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = W, H; r.resolution_percentage = 100
sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
sc.cycles.max_bounces = 10; sc.cycles.transmission_bounces = 10
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = E('EXPO', 0)
if OUT.endswith('.exr'):   # scene-linear; tone with tools/tg3_hero_tone.py (same exposure, soft highlight knee)
    r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_depth = '32'
else:
    r.image_settings.file_format = 'PNG'; r.image_settings.color_depth = '16'
r.filepath = OUT
bpy.ops.render.render(write_still=True)
print('wrote', OUT)
