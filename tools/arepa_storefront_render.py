"""Arepa.AI storefront at dusk, built in Blender from the flat storefront illustration (SE Division St).
Lit Caribe fascia with the wordmark as light-up channel letters, Maíz/Masa scalloped awning, warm window,
Ají door, round blade sign with the seal, dusk sky. Print textures from tools/arepa_print_art.py style.
usage: python3 tools/arepa_storefront_render.py <fonts_dir> <art_dir> <out.png> [W H spp]
"""
import sys, os, math
FD, ART, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
W = int(sys.argv[4]) if len(sys.argv) > 4 else 1920
H = int(sys.argv[5]) if len(sys.argv) > 5 else 1200
SPP = int(sys.argv[6]) if len(sys.argv) > 6 else 64
from PIL import Image, ImageDraw, ImageFont
MAIZ, CARIBE, AJI, MASA = '#FFC232', '#1737D2', '#F2452B', '#FFF3D9'
F = lambda n, s: ImageFont.truetype(os.path.join(FD, n), s)

# ---- textures
wm = Image.new('L', (2400, 400), 0); d = ImageDraw.Draw(wm)
f = F('BricolageCond-XB.ttf', 300); tw = d.textlength('AREPA.', font=f); cw = 260; x0 = (2400 - tw - 20 - cw) / 2
d.text((x0, 330), 'AREPA.', font=f, fill=255, anchor='ls')
cx = x0 + tw + 20; d.rounded_rectangle((cx, 330 - 200, cx + cw, 330), radius=36, fill=255)
d.text((cx + cw / 2, 230), 'AI', font=F('SpaceMono-B.ttf', 130), fill=0, anchor='mm')
wm.save('/tmp/ar_sf_wm.png')
pn = Image.new('RGB', (600, 1400), CARIBE); d = ImageDraw.Draw(pn)
for i, t in enumerate(('BUENAS', 'AREPAS.', 'BUEN', 'MOOD.')):
    d.text((300, 260 + i * 260), t, font=F('BricolageCond-XB.ttf', 150), fill=MAIZ, anchor='mm')
pn.save('/tmp/ar_sf_panel.png')
dr = Image.new('RGB', (600, 600), '#2a1a10'); d = ImageDraw.Draw(dr)
d.text((300, 250), 'ABIERTO', font=F('SpaceMono-B.ttf', 70), fill='#FFE6B0', anchor='mm'); d.text((300, 350), '7AM–3PM', font=F('SpaceMono-B.ttf', 60), fill='#FFE6B0', anchor='mm')
dr.save('/tmp/ar_sf_door.png')
wl = Image.new('RGB', (1600, 900), '#E89A4E'); d = ImageDraw.Draw(wl)
for y in range(900): d.line((0, y, 1600, y), fill=(int(240 - y * .06), int(170 - y * .08), int(95 - y * .05)))
for x in (300, 800, 1300):
    d.line((x, 0, x, 150), fill='#2a1a10', width=6); d.ellipse((x - 70, 150, x + 70, 230), fill='#FFE9B8')
d.rectangle((0, 620, 1600, 900), fill='#1737D2'); d.rectangle((0, 600, 1600, 625), fill='#3b2213')
for i in range(6): d.ellipse((150 + i * 230, 520, 330 + i * 230, 600), fill='#C98A3A')
d.text((800, 760), 'NOW TRAINING: AREPA DE HUEVO', font=F('SpaceMono-B.ttf', 64), fill='#FFF3D9', anchor='mm')
wl.save('/tmp/ar_sf_window.png')

import bpy
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene


def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)


def mat(name, col, rough=.5, emit=0., metal=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = lin(col); b.inputs['Emission Strength'].default_value = emit
    return m


def img(name, path, rough=.5, emit=0., mask_col=None, base=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path)
    if mask_col:   # greyscale mask: lit letters (mask_col) on base colour
        t.image.colorspace_settings.name = 'Non-Color'
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['A'].default_value = lin(base); mx.inputs['B'].default_value = lin(mask_col)
        nt.links.new(t.outputs['Color'], mx.inputs['Factor']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
        b.inputs['Emission Color'].default_value = lin(mask_col)
        em = nt.nodes.new('ShaderNodeMath'); em.operation = 'MULTIPLY'; em.inputs[1].default_value = emit
        nt.links.new(t.outputs['Color'], em.inputs[0]); nt.links.new(em.outputs[0], b.inputs['Emission Strength'])
    else:
        nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if emit: nt.links.new(t.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
        if path.endswith('.png') and t.image.channels == 4: nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
    b.inputs['Roughness'].default_value = rough
    return m


def box(loc, size, m, bev=0.):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.object; o.scale = [s / 2 for s in size]
    bpy.ops.object.transform_apply(scale=True)
    if bev: b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 3
    o.data.materials.append(m); return o


def plane(loc, size, m, rot=(math.radians(90), 0, 0)):
    bpy.ops.mesh.primitive_plane_add(location=loc, rotation=rot); o = bpy.context.object; o.scale = (size[0] / 2, size[1] / 2, 1)
    o.data.materials.append(m); return o


# facade: front face at y = 0, building 7.2 m wide, 4.6 m tall
plaster = mat('masa plaster', MASA, .9)
box((0, .15, 2.3), (7.2, .3, 4.6), plaster)
box((-6, 1.5, 2.2), (4.8, 3, 4.4), mat('neighbour', '#55535a', .9)); box((6, 1.5, 2.0), (4.8, 3, 4.0), mat('neighbour b', '#4a4c55', .9))
# fascia: Caribe box with lit channel letters
box((0, -.12, 3.85), (7.2, .3, 1.1), mat('caribe', CARIBE, .45), bev=.02)
plane((0, -.275, 3.85), (5.4, .9), img('wordmark', '/tmp/ar_sf_wm.png', .4, emit=9, mask_col='#FFF6E2', base=CARIBE))
# awning: alternating Maíz / Masa scallops
N = 18
for i in range(N):
    x = -3.6 + 7.2 * (i + .5) / N; m = mat(f'awn{i%2}', MAIZ if i % 2 == 0 else MASA, .7)
    box((x, -.55, 3.18), (7.2 / N, .9, .06), m).rotation_euler = (math.radians(-18), 0, 0)
    bpy.ops.mesh.primitive_cylinder_add(radius=7.2 / N / 2, depth=.04, vertices=48, location=(x, -.98, 3.02), rotation=(math.radians(72), 0, 0))
    bpy.context.object.data.materials.append(m)
# window with warm interior
glass = bpy.data.materials.new('glass'); glass.use_nodes = True; gb = glass.node_tree.nodes['Principled BSDF']
gb.inputs['Transmission Weight'].default_value = 1; gb.inputs['Roughness'].default_value = .02; gb.inputs['IOR'].default_value = 1.45
for fx, fz, sx, sz in ((-1.55, 2.57, 3.2, .1), (-1.55, .53, 3.2, .1), (-3.1, 1.55, .1, 2.1), (0, 1.55, .1, 2.1)): box((fx, -.1, fz), (sx, .12, sz), mat('window frame', CARIBE, .45))
plane((-1.55, -.075, 1.55), (3.0, 1.9), img('interior', '/tmp/ar_sf_window.png', .6, emit=2.2))
plane((-1.55, -.1, 1.55), (3.0, 1.9), glass)
# door
box((1.45, -.03, 1.25), (1.2, .1, 2.5), mat('aji door', AJI, .45), bev=.01)
plane((1.45, -.085, 1.65), (.8, .8), img('door window', '/tmp/ar_sf_door.png', .5, emit=2.5))
bpy.ops.mesh.primitive_uv_sphere_add(radius=.05, location=(1.9, -.1, 1.2)); bpy.context.object.data.materials.append(mat('knob', '#d9b45a', .25, metal=1))
# side panel
box((2.85, -.02, 1.55), (.95, .08, 2.1), mat('panel frame', CARIBE, .5))
plane((2.85, -.065, 1.55), (.8, 1.9), img('panel', '/tmp/ar_sf_panel.png', .5, emit=.6))
# blade sign with the seal, on a bracket
box((-3.75, -.5, 3.05), (.06, 1.0, .06), mat('bracket', '#1a1a1c', .4, metal=.6))
bpy.ops.mesh.primitive_cylinder_add(radius=.42, depth=.06, vertices=96, location=(-3.75, -.85, 2.55), rotation=(0, math.radians(90), 0))
bs = bpy.context.object; bs.data.materials.append(mat('blade', AJI, .45))
for sx in (-1, 1):
    plane((-3.75 + sx * .032, -.85, 2.55), (.8, .8), img(f'seal{sx}', os.path.join(ART, 'seal.png'), .5, emit=.8), rot=(math.radians(90), 0, math.radians(90 * sx)))
# sidewalk, curb, street
box((0, -1.6, -.05), (20, 3.2, .1), mat('sidewalk', '#8d8a85', .85))
box((0, -3.25, -.12), (20, .15, .24), mat('curb', '#76736e', .85))
box((0, -6, -.25), (20, 5.5, .1), mat('asphalt', '#1e1f22', .55))
# warm spill on the sidewalk from the window, cool dusk sky
for p, e in (((-1.55, -.9, 1.5), 260), ((1.45, -.9, 1.6), 90)):
    l = bpy.data.lights.new('spill', 'AREA'); l.size = 2.4; l.energy = e; l.color = (1, .62, .3)
    o = bpy.data.objects.new('spill', l); bpy.context.collection.objects.link(o); o.location = p; o.rotation_euler = (math.radians(-80), 0, 0)
l = bpy.data.lights.new('fascia', 'AREA'); l.size = 6; l.energy = 420; l.color = (1, .95, .85)
o = bpy.data.objects.new('fascia', l); bpy.context.collection.objects.link(o); o.location = (0, -1.2, 3.6); o.rotation_euler = (math.radians(-110), 0, 0)
for x in (-3.3, -.05, 3.35):
    pl = bpy.data.lights.new('sconce', 'POINT'); pl.energy = 60; pl.color = (1, .72, .42); pl.shadow_soft_size = .1
    po = bpy.data.objects.new('sconce', pl); bpy.context.collection.objects.link(po); po.location = (x, -1.2, 2.8)
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = lin('#1A2550'); w.node_tree.nodes['Background'].inputs['Strength'].default_value = .5; sc.world = w
sky = Image.new('RGB', (64, 512)); dd = ImageDraw.Draw(sky)
stops = [(0, (12, 20, 48)), (.55, (40, 62, 128)), (.82, (190, 110, 90)), (1, (240, 150, 85))]
for y in range(512):
    t = y / 511
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t0 <= t <= t1: k = (t - t0) / (t1 - t0); dd.line((0, y, 64, y), fill=tuple(int(c0[i] + (c1[i] - c0[i]) * k) for i in range(3)))
sky.save('/tmp/ar_sf_sky.png')
plane((0, 30, 6), (160, 40), img('sky', '/tmp/ar_sf_sky.png', 1, emit=1.0))
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co
cam.lens = 30; co.location = (3.6, -9.5, 1.55); t = Vector((.1, 0, 2.15)); co.rotation_euler = (t - co.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = -.3
sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True); print('DONE', OUT)
