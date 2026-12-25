"""TWISTED RIBBED LAMP · film shot 'DROP IT HOME' (Dec 25 2026). Tigre Studio.
Step 5 of the page's 'How a lamp grows': the shade drops into the groove of its turned base, then the LED comes on.
Scene, geometry, materials and studio come from tools/twisted_lamp_form_views.py (exec'd up to its render settings):
the shade is the page's lamp-data.json preset ORIGINAL, the base is the page's lathe profile with the fit-table groove,
pocket, hole and slot, the puck is the same stand-in. Only these move: the shade's height (eased drop, frames 0-62 %),
the camera (a slow swing and sink), and the light (puck emission and two warm points inside the shade fade up while
the studio key dims, frames 62-100 %).
usage: FN=48 FSPP=10 python3.11 tools/film/twisted_lamp_drop.py OUTDIR [first last]
"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
OUTD = sys.argv[1]; os.makedirs(OUTD, exist_ok=True)
FN = int(os.environ.get('FN', '48')); SPP = int(os.environ.get('FSPP', '10'))
W, H = int(os.environ.get('FW', '1280')), int(os.environ.get('FH', '720'))
FIRST, LAST = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, FN - 1)
src = open(os.path.join(HERE, '..', 'twisted_lamp_form_views.py')).read()
head = src[:src.index("sc.render.resolution_x = W")]
sys.argv = ['x', 'hero', os.path.join(OUTD, 'unused.png'), str(W), str(H), str(SPP)]
g = {'__file__': os.path.join(HERE, '..', 'twisted_lamp_form_views.py'), '__name__': 'tl_head'}
exec(compile(head, 'twisted_lamp_form_views_head', 'exec'), g)
bpy = g['bpy']; Vector = g['Vector']; sc = g['sc']; lin = g['lin']
shade, puck, cam, co = g['shade'], g['puck'], g['cam'], g['co']
pbs = g['pbs']
# the cove is 4 m wide; the 16:9 swing needs more room left and right (mesh x only, so the grid keeps its pitch)
cyc = bpy.data.objects['cyc']
for v in cyc.data.vertices: v.co.x *= 6
# the page's studio lights sit where a near-frontal 16:9 swing would see them: re-place the same three
# (key left, fill right, rim behind and above) outside the camera's view, same energies and colours
K = g['K']; area = g['area']
for o in [o for o in sc.objects if o.type == 'LIGHT']: bpy.data.objects.remove(o)
area('key', (-.75, -.25, .42), .6, K * float(os.environ.get('KEYK', '.55')), tgt=(0, 0, .12), sy=.45)
area('fill', (.75, -.45, .2), .5, K * .1, '#EEF3FF')
area('rim', (.3, .55, .95), .25, K * 1.6, tgt=(0, 0, .14))
lights = {o.name: (o, o.data.energy) for o in sc.objects if o.type == 'LIGHT'}
for o, _ in lights.values(): o.visible_camera = False
for nm in os.environ.get("HIDE", "").split(","):
    if nm in lights: lights[nm][0].hide_render = True
# warm points inside the shade, as the page's 'lit' view (2700 K target, opal puck)
def point(name, z, col, soft):
    l = bpy.data.lights.new(name, 'POINT'); l.color = lin(col)[:3]; l.shadow_soft_size = soft
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = (0, 0, z); return l
b1 = point('bulb', .03, '#FFC27A', .02); b2 = point('bulb2', .09, '#FFD39A', .03)
pbs.inputs['Emission Color'].default_value = lin('#FFB35C')
# translucency of the shade (the page's LIT view uses .55): blend toward it as the light comes up
mix = [n for n in g['PLA'].node_tree.nodes if n.type == 'MIX_SHADER'][0]
ease = lambda u: u * u * (3 - 2 * u)
LIFT = float(os.environ.get('LIFT', '.13')); DROP_END = .62
BULB = float(os.environ.get('BULB', '.75'))
sc.render.resolution_x = W; sc.render.resolution_y = H
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 10; sc.cycles.transmission_bounces = 10; sc.cycles.volume_bounces = 2
sc.render.threads_mode = 'FIXED'; sc.render.threads = 2
sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = float(os.environ.get('EXP', '0'))
sc.render.image_settings.file_format = 'PNG'
cam.lens = float(os.environ.get('FLENS', '50')); cam.shift_x = float(os.environ.get('FSX', '-0.17'))
A0, A1 = math.radians(-14), math.radians(10); R0, R1 = 1.08, .84; Z0, Z1 = .32, .21; T0, T1 = .16, .118
for f in range(FIRST, LAST + 1):
    u = f / max(1, FN - 1)
    ud = ease(min(1, u / DROP_END)); ul = ease(max(0, (u - DROP_END) / (1 - DROP_END)))
    shade.location.z = LIFT * (1 - ud)
    uc = ease(u); a = A0 + (A1 - A0) * uc; r = R0 + (R1 - R0) * uc
    loc = Vector((r * math.sin(a), -r * math.cos(a), Z0 + (Z1 - Z0) * uc)); tgt = Vector((0, 0, T0 + (T1 - T0) * uc))
    co.location = loc; co.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
    for name, (o, e) in lights.items(): o.data.energy = e * (1 - .6 * ul)
    b1.energy = BULB * ul; b2.energy = BULB * .6 * ul
    pbs.inputs['Emission Strength'].default_value = 2.5 * ul
    mix.inputs['Fac'].default_value = .18 + (.42 - .18) * ul
    sc.render.filepath = os.path.join(OUTD, 'x_%03d.png' % f)
    bpy.ops.render.render(write_still=True)
    print('frame', f, 'u=%.2f drop=%.2f light=%.2f' % (u, ud, ul), flush=True)
