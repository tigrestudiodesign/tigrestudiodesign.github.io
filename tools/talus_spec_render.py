"""TALUS Lab: three lattice specimens in a row (gyroid, BCC struts, Voronoi), ivory printed elastomer on light grey.
usage: python3 tools/talus_spec_render.py <lab_dir> <out.png> [W H spp]"""
import sys, os, math
import bpy
from mathutils import Vector
LAB, OUT = sys.argv[1], sys.argv[2]; W = int(sys.argv[3]) if len(sys.argv) > 3 else 2400; H = int(sys.argv[4]) if len(sys.argv) > 4 else 1350; SPP = int(sys.argv[5]) if len(sys.argv) > 5 else 64
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)
m = bpy.data.materials.new('resin'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
b.inputs['Roughness'].default_value = .38; b.inputs['Subsurface Weight'].default_value = .5; b.inputs['Subsurface Radius'].default_value = (1, .7, .45); b.inputs['Subsurface Scale'].default_value = .003
ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .012
mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['A'].default_value = lin('#4A3320'); mx.inputs['B'].default_value = lin('#EFE6D2')
pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = .55
nt.links.new(ao.outputs['AO'], pw.inputs[0]); nt.links.new(pw.outputs[0], mx.inputs['Factor']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
for i, (k, rot) in enumerate((('gyroid', (20, 35, 10)), ('bcc', (35, 10, 45)), ('voronoi', (10, 40, 20)))):
    bpy.ops.wm.ply_import(filepath=os.path.join(LAB, f'spec_{k}.ply')); o = bpy.context.selected_objects[0]
    o.scale = (.001,) * 3; o.location = (-.085 + i * .085, .02 * (i - 1) * 0, .045); o.rotation_euler = [math.radians(r) for r in rot]
    bpy.ops.object.shade_smooth(); o.data.materials.append(m)
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('#E4E4E2'); w.node_tree.nodes['Background'].inputs[1].default_value = 1.0; sc.world = w
for n, loc, size, e in (('key', (.15, -.3, .4), .5, 12), ('fill', (-.3, -.2, .15), .6, 4), ('rim', (0, .35, .25), .4, 6)):
    l = bpy.data.lights.new(n, 'AREA'); l.size = size; l.energy = e; o = bpy.data.objects.new(n, l); bpy.context.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, 0, .045)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co
cam.type = 'PERSP'; cam.lens = 85; co.location = (.02, -.52, .21); t = Vector((0, 0, .045)); co.rotation_euler = (t - co.location).to_track_quat('-Z', 'Y').to_euler()
cam.dof.use_dof = True; cam.dof.focus_distance = (t - co.location).length; cam.dof.aperture_fstop = 7
sc.render.film_transparent = False; sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Base Contrast'
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('DONE')
