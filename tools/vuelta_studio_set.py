"""VUELTA 02 studio set: hero in four colourways, back, top and two close-ups, Blender Cycles from VUELTA_02.3dm.
Usage: python3.11 tools/vuelta_studio_set.py VUELTA_02.3dm OUTDIR view[:colour],... [--preview]"""
import sys, math, os, time
SRC, OUT, JOBS = sys.argv[1:4]; PREVIEW = '--preview' in sys.argv
here = os.path.dirname(os.path.abspath(__file__))
geo = open(os.path.join(here, 'vuelta_explode_render.py')).read().split('# ---- set: floor')[0]
geo = geo.replace("src, out = sys.argv[1], sys.argv[2]", "src, out = SRC, OUT").replace("LIFT = {'lash': 0.38, 'coil': 0.84}", "LIFT = {'lash': 0, 'coil': 0}")
geo = geo.replace("add_pipe(nm, g, rad, M_BRAID, LIFT['coil'])", "add_pipe(nm, g, rad, M_BRAID if '3-PLY' in nm else M_B5, LIFT['coil'])").replace("M_CORD = ", "M_B5 = mat('braid5', '#FF5A1F', 0.62)\nM_CORD = ")
CW = {  # frame, inner braid, outer braid, cord, backdrop
 'signal': ('#0E0E10', '#FF5A1F', '#FF5A1F', '#FF5A1F', '#CBC8C2'),
 'cana':   ('#5A2E1C', '#141312', '#D9C49A', '#141312', '#CFC4B4'),
 'papel':  ('#EDE8DF', '#121214', '#121214', '#121214', '#8E9399'),
 'clay':   ('#B9B6B0', '#B9B6B0', '#B9B6B0', '#B9B6B0', '#B9B6B0')}
VIEW = {'hero': ((-2.55, -4.05, 1.75), (0.0, 0.02, 0.425), 97, 2000, 1400), 'back': ((-2.5, 4.1, 1.55), (0, .1, .46), 92, 2000, 1400), 'top': ((-1.0, -2.6, 4.2), (0, .10, .42), 98, 2000, 1500),
        'center': ((-.62, -1.25, 1.35), (.02, .02, .335), 92, 1600, 1200), 'lace': ((-1.05, -.85, .95), (-.33, -.06, .345), 105, 1600, 1200)}
def lin(h): return tuple((c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4) for c in (int(h[i:i+2], 16)/255 for i in (1, 3, 5)))
for job in JOBS.split(','):
    view, _, cw = job.partition(':'); cw = cw or 'signal'; g = dict(globals()); exec(geo, g)
    import bpy; from mathutils import Vector; D = bpy.data; scn = bpy.context.scene; c = CW[cw]
    for n, h in zip(('frame', 'braid', 'braid5', 'cord'), c): D.materials[n].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*lin(h), 1)
    fb = D.materials['frame'].node_tree.nodes['Principled BSDF']; fb.inputs['Roughness'].default_value = .6 if cw == 'clay' else .30; fb.inputs['Coat Weight'].default_value = 0 if cw == 'clay' else .35; fb.inputs['Coat Roughness'].default_value = .12
    for n in ('braid', 'braid5', 'cord'):   # twisted cotton: fine fibre bump and a soft sheen
        t = D.materials[n].node_tree; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .85; b.inputs['Sheen Weight'].default_value = .3; b.inputs['Specular IOR Level'].default_value = .25
        x = t.nodes.new('ShaderNodeTexCoord'); w = t.nodes.new('ShaderNodeTexNoise'); w.inputs['Scale'].default_value = 900; w.inputs['Detail'].default_value = 3; bp = t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; bp.inputs['Distance'].default_value = .0006
        t.links.new(x.outputs['Object'], w.inputs['Vector']); t.links.new(w.outputs[0], bp.inputs['Height']); t.links.new(bp.outputs[0], b.inputs['Normal'])
    l, tg, lens, W, H = VIEW[view]; a = math.atan2(tg[1]-l[1], tg[0]-l[0]); d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-d.y, d.x, 0)); C = Vector((0, .08, .4))
    P = [(-14, 0)] + [(2.6+2.4*math.sin(q), 2.4*(1-math.cos(q))) for q in [i*math.pi/2/40 for i in range(41)]] + [(5.0, 14)]; V = []; F = []
    for x, h in P:
        for y in (-22, 22): V.append((x*d.x+y*s.x, x*d.y+y*s.y, h))
    for i in range(len(P)-1): k = 2*i; F.append((k, k+1, k+3, k+2))
    me = D.meshes.new('cove'); me.from_pydata(V, [], F); me.polygons.foreach_set('use_smooth', [True]*len(F)); bg = D.materials.new('bg'); bg.use_nodes = True; bb = bg.node_tree.nodes['Principled BSDF']; bb.inputs['Base Color'].default_value = (*lin(c[4]), 1); bb.inputs['Roughness'].default_value = .5; me.materials.append(bg); scn.collection.objects.link(D.objects.new('cove', me))
    def area(p, aim, sx, sy, e, col=(1, 1, 1)):
        q = D.lights.new('A', 'AREA'); q.shape = 'RECTANGLE'; q.size = sx; q.size_y = sy; q.energy = e; q.color = col; o = D.objects.new('A', q); o.location = p; o.rotation_euler = (Vector(aim)-Vector(p)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; scn.collection.objects.link(o)
    area(C-s*2.6-d*.5+Vector((0, 0, 2.3)), C, 1.1, 1.5, 165); area(C+s*3.0-d*.6+Vector((0, 0, 1.0)), C, .3, 2.6, 26, (.92, .96, 1)); area(C+d*2.2+s*.8+Vector((0, 0, 2.0)), C, 2.6, .3, 120, (1, .97, .93)); area(C+d*3.2+Vector((0, 0, 4.2)), C+d*5+Vector((0, 0, 1.6)), 4, 1.4, 170)
    w = D.worlds.new('w'); scn.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (*lin(c[4]), 1); w.node_tree.nodes['Background'].inputs[1].default_value = .12
    cd = D.cameras.new('c'); cd.lens = lens; co = D.objects.new('c', cd); co.location = l; co.rotation_euler = (Vector(tg)-Vector(l)).to_track_quat('-Z', 'Y').to_euler(); scn.collection.objects.link(co); scn.camera = co
    if view in ('center', 'lace'): cd.dof.use_dof = True; cd.dof.aperture_fstop = 5.6; cd.dof.focus_distance = (Vector(tg)-Vector(l)).length
    scn.render.engine = 'CYCLES'; cy = scn.cycles; cy.samples = 20 if PREVIEW else 24; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .08 if PREVIEW else .07; cy.use_denoising = True; cy.max_bounces = 6
    k = .45 if PREVIEW else 1; scn.render.resolution_x = int(W*k); scn.render.resolution_y = int(H*k); scn.view_settings.view_transform = 'Khronos PBR Neutral'; scn.view_settings.exposure = -.22
    scn.render.image_settings.file_format = 'PNG'; scn.render.filepath = f'{OUT}/v2_{view}_{cw}.png'; t0 = time.time(); bpy.ops.render.render(write_still=True); print('RENDER', view, cw, round(time.time()-t0), flush=True)
