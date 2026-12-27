"""SOFT SYSTEMS EVO, CMF on the part: the E3 zone geometry (SS03-A_EVO_E3_SIGNAL.glb, meshes LATTICE_SOFT / MID / FIRM and SKIN,
from Henry's Drive) rendered in Blender Cycles in the three colourways with one fixed camera, matte TPU finish (satin-matte struts,
matte skin), so the CMF table's zones can be pointed at on the part. Colour values are the page's CMF table / tools/soft_evo_render.py.
usage: python3 tools/softevo_cmf_part.py GLB OUTDIR signal,oxide,glacier [test]
       env C_PROJ=1 prints the pixel position of each zone marker point (no render)."""
import sys, os, math, numpy as np, bpy, mathutils, trimesh
GLB, OUT, CWS = sys.argv[1], sys.argv[2], sys.argv[3].split(',')
TEST = len(sys.argv) > 4
E = lambda k, d: float(os.environ.get('C_' + k, d))
CW = dict(signal=dict(soft='54575E', mid='FF4A12', firm='FFB62E', skin='1B1C1F'),
          oxide=dict(soft='5E5450', mid='BE1E33', firm='E8933A', skin='1F1A19'),
          glacier=dict(soft='7C8893', mid='5FC0EE', firm='F1F6F9', skin='2B3238'))
BG = '#C9C3B8'
def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]
# marker points on the part (m, Blender frame: X along the part, Y across, Z up), one per zone, chosen on visible struts
PTS = dict(firm=(.050, .040, .029), mid=(.098, .058, .024), soft=(.150, .074, .012), skin=(.006, .010, .0006))

def build(cw):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    s = trimesh.load(GLB, process=False)
    for n, g in s.geometry.items():
        z = n.split('_')[-1].lower(); v = np.array(g.vertices, np.float64); v = np.c_[v[:, 0], -v[:, 2], v[:, 1]]
        f = np.array(g.faces)
        me = bpy.data.meshes.new(n); me.from_pydata(v.tolist(), [], f.tolist()); me.update()
        me.polygons.foreach_set('use_smooth', np.full(len(f), z != 'skin', bool))
        m = bpy.data.materials.new(cw + z); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = lin(CW[cw][z]) + [1]
        b.inputs['Roughness'].default_value = .82 if z == 'skin' else E('ROUGH', .62)   # 4 GU matte skin, 10 GU satin-matte struts
        b.inputs['Specular IOR Level'].default_value = E('SPEC', .32)
        if z in ('mid', 'firm'):
            b.inputs['Subsurface Weight'].default_value = .06; b.inputs['Subsurface Radius'].default_value = (.002, .001, .0006)
        me.materials.append(m); ob = bpy.data.objects.new(n, me); sc.collection.objects.link(ob)
        if z != 'skin':
            ob.modifiers.new('ws', 'WEIGHTED_NORMAL') if False else None
    # sweep: floor curving up into a back wall
    bpy.ops.mesh.primitive_plane_add(size=3, location=(.12, .04, -.00002)); fl = bpy.context.object
    fm = bpy.data.materials.new('bg'); fm.use_nodes = True; fb = fm.node_tree.nodes['Principled BSDF']
    fb.inputs['Base Color'].default_value = lin(BG) + [1]; fb.inputs['Roughness'].default_value = .9; fb.inputs['Specular IOR Level'].default_value = .2
    fl.data.materials.append(fm)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = lin('#D8D3CA') + [1]; w.node_tree.nodes['Background'].inputs[1].default_value = E('WORLD', .10)
    tgt = mathutils.Vector((E('TX', .085), E('TY', .045), E('TZ', .010)))
    pos = mathutils.Vector((E('CX', -.085), E('CY', -.135), E('CZ', .135)))
    k = (tgt - pos).length
    def area(loc, sx, sy, p, col='#FFFFFF'):
        l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = lin(col)
        o = bpy.data.objects.new('l', l); sc.collection.objects.link(o); o.location = loc; o.visible_camera = False
        o.rotation_euler = (tgt - mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
    # key: big soft box from the camera's left and above; fill: weak, camera right; rim: wide soft strip behind
    area(tgt + mathutils.Vector((-.30, .02, .32)), .40, .28, E('KEY', 30), '#FFF6EC')
    area(tgt + mathutils.Vector((.25, -.30, .12)), .40, .40, E('FILL', 3), '#EEF2FF')
    area(tgt + mathutils.Vector((.10, .38, .20)), .45, .10, E('RIM', 10), '#E6EEFF')
    cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
    cam.lens = E('LENS', 85); cam.clip_start = .005; co.location = pos; co.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler()
    cam.dof.use_dof = True; cam.dof.aperture_fstop = E('FSTOP', 5.6); cam.dof.focus_distance = k
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(E('SPP', 12 if TEST else 64)); sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    W, H = int(E('W', 1200)), int(E('H', 900))
    if TEST: W, H = W // 2, H // 2
    sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    sc.view_settings.exposure = E('EXP', 0)
    return sc, co

for cw in CWS:
    sc, co = build(cw)
    if os.environ.get('C_ID'):   # zone-ID pass: flat emission per zone, used only to place the markers inside each zone
        ids = dict(firm=(1, 0, 0), mid=(0, 1, 0), soft=(0, 0, 1), skin=(1, 1, 0))
        for o in sc.objects:
            if o.type == 'MESH' and o.data.materials:
                z = o.name.split('_')[-1].lower(); m = o.data.materials[0]; nt = m.node_tree
                em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = list(ids.get(z, (0, 0, 0))) + [1]
                nt.links.new(em.outputs[0], nt.nodes['Material Output'].inputs[0])
        sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0; sc.cycles.samples = 4; sc.cycles.use_denoising = False
        sc.render.filter_size = 0.01; sc.camera.data.dof.use_dof = False
        sc.render.filepath = os.path.join(OUT, 'id.png'); bpy.ops.render.render(write_still=True); break
    if os.environ.get('C_PROJ'):
        from bpy_extras.object_utils import world_to_camera_view
        bpy.context.view_layer.update()
        for z, p in PTS.items():
            v = world_to_camera_view(sc, co, mathutils.Vector(p)); print('PROJ', z, round(v.x, 4), round(1 - v.y, 4))
        break
    sc.render.filepath = os.path.join(OUT, cw + ('_t' if TEST else '') + '.png'); bpy.ops.render.render(write_still=True); print('DONE', cw, flush=True)
