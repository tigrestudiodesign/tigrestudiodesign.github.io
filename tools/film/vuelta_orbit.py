"""VUELTA 03 film shots: the studio set of tools/vuelta3_render.py with the camera orbiting the chair.
Usage: FILM_FRAMES=72 FILM_ARC=40 FILM_W=1280 FILM_H=720 FILM_SPP=12 python3.11 tools/film/vuelta_orbit.py MODELDIR OUTDIR view:colour
Writes OUTDIR/<view>_<colour>_####.png, one frame per step of the arc (degrees, eased)."""
import sys, math, os, time, numpy as np, bpy, rhino3dm as r
from mathutils import Vector
SRC, OUT, JOBS = sys.argv[1:4]; PREVIEW = '--preview' in sys.argv
Z = np.load(f'{SRC}/parts.npz'); m = r.File3dm.Read(f'{SRC}/VUELTA_02.3dm')
CW = {  # frame, inner braid, outer braid, cord, backdrop
 'signal': ('#0E0E10', '#FF5510', '#FF5510', '#FF5510', '#CBC8C2'), 'cana': ('#5A2E1C', '#141312', '#D9C49A', '#141312', '#CFC4B4'),
 'papel': ('#EDE8DF', '#121214', '#121214', '#121214', '#8E9399'), 'clay': ('#B9B6B0',)*5, 'dark': ('#0E0E10', '#FF5510', '#FF5510', '#FF5510', '#1B1B1E')}
VIEW = {  # camera, aim, lens, w, h, fstop
 'hero': ((-2.55, -4.05, 1.75), (0, .05, .43), 100, 2000, 1400, 0), 'studio': ((-2.75, -3.9, 1.45), (0, .06, .43), 100, 2000, 1400, 0),
 'back': ((-2.5, 4.1, 1.55), (0, .1, .46), 95, 2000, 1400, 0), 'top': ((-1.0, -2.6, 4.2), (0, .10, .42), 98, 2000, 1500, 0),
 'center': ((-.62, -1.25, 1.35), (.02, .0, .335), 92, 1600, 1200, 5.6), 'lace': ((-1.0, -.95, .82), (-.27, -.10, .345), 118, 1600, 1200, 5.6),
 'seam': ((.95, -.75, .98), (.25, .0, .345), 100, 1600, 1200, 5.6), 'explode': ((-3.05, -4.1, 2.25), (-.02, .08, .655), 82, 2400, 1800, 0)}
def lin(h): return tuple((c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4) for c in (int(h[i:i+2], 16)/255 for i in (1, 3, 5)))
for job in JOBS.split(','):
    view, _, cw = job.partition(':'); cw = cw or 'signal'; c = CW[cw]; bpy.ops.wm.read_factory_settings(use_empty=True); D = bpy.data; scn = bpy.context.scene
    def mat(n, h, rough, **k):
        mt = D.materials.new(n); mt.use_nodes = True; b = mt.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*lin(h), 1); b.inputs['Roughness'].default_value = rough
        for a, v in k.items(): b.inputs[a.replace('_', ' ')].default_value = v
        return mt, mt.node_tree, b
    def cordmat(n, h, pitch, depth):   # twisted yarn: diagonal plies along the cord, darker in the grooves
        mt, t, b = mat(n, h, .82, Sheen_Weight=.08, Specular_IOR_Level=.3); N = t.nodes.new; uv = N('ShaderNodeUVMap'); sx = N('ShaderNodeSeparateXYZ'); ma = N('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'; ma.inputs[1].default_value = 1/pitch; w = N('ShaderNodeMath'); w.operation = 'MULTIPLY'; w.inputs[1].default_value = 3*2*math.pi
        s = N('ShaderNodeMath'); s.operation = 'SINE'; ab = N('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; t.links.new(uv.outputs[0], sx.inputs[0]); t.links.new(sx.outputs[0], ma.inputs[0]); t.links.new(sx.outputs[1], ma.inputs[2]); w.inputs[1].default_value = 3*math.pi; t.links.new(ma.outputs[0], w.inputs[0]); t.links.new(w.outputs[0], s.inputs[0]); t.links.new(s.outputs[0], ab.inputs[0])
        bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .8; bp.inputs['Distance'].default_value = depth; t.links.new(ab.outputs[0], bp.inputs['Height']); t.links.new(bp.outputs[0], b.inputs['Normal'])
        rp = N('ShaderNodeMapRange'); rp.inputs['To Min'].default_value = .62; rp.inputs['From Max'].default_value = .6; t.links.new(ab.outputs[0], rp.inputs['Value']); mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; mx.inputs[6].default_value = (*lin(h), 1); t.links.new(rp.outputs[0], mx.inputs[7]); t.links.new(mx.outputs[2], b.inputs['Base Color']); return mt
    clay = cw == 'clay'; Mf = mat('frame', c[0], .6 if clay else .30, Coat_Weight=0 if clay else .35, Coat_Roughness=.12)[0]
    M = {'braid3': cordmat('b3', c[1], 11, .0007), 'braid5': cordmat('b5', c[2], 11, .0007), 'cord': cordmat('cd', c[3], 5, .0003)}; M['tack'] = M['cord']
    LIFT = .52 if view == 'explode' else 0
    for k, mt in M.items():
        V, F, U = Z[k+'_V']*.001, Z[k+'_F'], Z[k+'_U']; me = D.meshes.new(k); me.vertices.add(len(V)); me.loops.add(F.size); me.polygons.add(len(F))
        V = V.copy()
        if LIFT and k != 'cord': V[:, 2] += LIFT
        me.vertices.foreach_set('co', V.ravel()); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4)); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', U.ravel()); me.update(); me.materials.append(mt); scn.collection.objects.link(D.objects.new(k, me))
    vs, fs = [], []
    for o in m.Objects:
        if m.Layers[o.Attributes.LayerIndex].FullPath.endswith('02 FRAME'):
            g = o.Geometry; n0 = len(vs); vs += [(g.Vertices[i].X*.001, g.Vertices[i].Y*.001, g.Vertices[i].Z*.001) for i in range(len(g.Vertices))]
            for i in range(len(g.Faces)): q = g.Faces[i]; fs.append([n0+q[0], n0+q[1], n0+q[2]] + ([] if q[2] == q[3] else [n0+q[3]]))
    me = D.meshes.new('frame'); me.from_pydata(vs, [], fs); import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0008); bmesh.ops.holes_fill(bm, edges=bm.edges, sides=40); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); me.materials.append(Mf); scn.collection.objects.link(D.objects.new('frame', me))
    l, tg, lens, W, H, fs_ = VIEW[view]; a = math.atan2(tg[1]-l[1], tg[0]-l[0]); d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-d.y, d.x, 0)); C = Vector((0, .08, .4))
    P = [(-14, 0)]+[(2.6+2.4*math.sin(q), 2.4*(1-math.cos(q))) for q in [i*math.pi/2/40 for i in range(41)]]+[(5.0, 14)]; V = [(x*d.x+y*s.x, x*d.y+y*s.y, h) for x, h in P for y in (-22, 22)]; F = [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(len(P)-1)]
    me = D.meshes.new('cove'); me.from_pydata(V, [], F); me.polygons.foreach_set('use_smooth', [True]*len(F)); me.materials.append(mat('bg', c[4], .42 if cw == 'dark' else .5)[0]); scn.collection.objects.link(D.objects.new('cove', me))
    def area(p, aim, sx, sy, e, col=(1, 1, 1)):
        q = D.lights.new('A', 'AREA'); q.shape = 'RECTANGLE'; q.size = sx; q.size_y = sy; q.energy = e; q.color = col; o = D.objects.new('A', q); o.location = p; o.rotation_euler = (Vector(aim)-Vector(p)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; scn.collection.objects.link(o)
    up = lambda z: Vector((0, 0, z))
    if cw == 'dark':
        area(C-s*2.4-d*.6+up(1.9), C, .9, 1.8, 170); area(C+s*2.6+d*.6+up(.9), C, .35, 2.6, 90, (.80, .88, 1)); area(C+d*1.9-s*.6+up(2.3), C, 2.4, .35, 170, (1, .93, .85)); area(C+d*3.0+up(1.2), C+d*5+up(1.0), 2.6, 1.0, 95, (1, .90, .82))
    else:
        area(C-s*2.6-d*.5+up(2.3), C, 1.1, 1.5, 165); area(C+s*3.0-d*.6+up(1.0), C, .3, 2.6, 26, (.92, .96, 1)); area(C+d*2.2+s*.8+up(2.0), C, 2.6, .3, 120, (1, .97, .93)); area(C+d*3.2+up(4.2), C+d*5+up(1.6), 4, 1.4, 170)
    w = D.worlds.new('w'); scn.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (*lin(c[4]), 1); w.node_tree.nodes['Background'].inputs[1].default_value = .3 if cw == 'dark' else .12
    cd = D.cameras.new('c'); cd.lens = lens; co = D.objects.new('c', cd); co.location = l; co.rotation_euler = (Vector(tg)-Vector(l)).to_track_quat('-Z', 'Y').to_euler(); scn.collection.objects.link(co); scn.camera = co
    if fs_: cd.dof.use_dof = True; cd.dof.aperture_fstop = fs_; cd.dof.focus_distance = (Vector(tg)-Vector(l)).length
    scn.render.engine = 'CYCLES'; cy = scn.cycles; cy.samples = 16 if PREVIEW else 36; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .1 if PREVIEW else .05; cy.use_denoising = True; cy.max_bounces = 6
    k = .5 if PREVIEW else 1; scn.render.resolution_x = int(W*k); scn.render.resolution_y = int(H*k); scn.view_settings.view_transform = 'Khronos PBR Neutral'; scn.view_settings.exposure = .1 if cw == 'dark' else -.22
    scn.render.image_settings.file_format = 'PNG'; scn.render.filepath = f'{OUT}/v3_{view}_{cw}.png'
    if view == 'explode':
        import json; from bpy_extras.object_utils import world_to_camera_view as wc; bpy.context.view_layer.update()
        A = {'1': (-.359, .47, .56), '2': (.15, -.248, .011), '3s': (.30, -.10, .345+LIFT), '3b': (.31, .38, .66+LIFT), '4': (.359, -.06, .352)}; json.dump({n: [round(wc(scn, co, Vector(p)).x*100, 1), round(100-wc(scn, co, Vector(p)).y*100, 1)] for n, p in A.items()}, open(f'{OUT}/explode.json', 'w'))
    NF = int(os.environ.get('FILM_FRAMES', 72)); ARC = math.radians(float(os.environ.get('FILM_ARC', 40)))
    scn.render.resolution_x = int(os.environ.get('FILM_W', 1280)); scn.render.resolution_y = int(os.environ.get('FILM_H', 720)); cy.samples = int(os.environ.get('FILM_SPP', 12)); cy.adaptive_threshold = .08
    cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36 * H / W * float(os.environ.get('FILM_ZOOM', 1.0)); cd.shift_x = float(os.environ.get('FILM_SHIFTX', 0))  # keep the still's vertical framing at 16:9; zoom out and shift the chair sideways for type
    piv = Vector((tg[0], tg[1], 0)); l0 = Vector(l) - piv
    for f in range(NF):
        u = f / max(1, NF - 1); e = u * u * (3 - 2 * u); ang = -ARC / 2 + ARC * e
        R = Vector((l0.x * math.cos(ang) - l0.y * math.sin(ang), l0.x * math.sin(ang) + l0.y * math.cos(ang), l0.z))
        co.location = piv + R; co.rotation_euler = (Vector(tg) - co.location).to_track_quat('-Z', 'Y').to_euler()
        scn.render.filepath = f'{OUT}/{view}_{cw}_{f:04d}.png'
        t0 = time.time(); bpy.ops.render.render(write_still=True); print('FRAME', f, round(time.time() - t0, 1), flush=True)
