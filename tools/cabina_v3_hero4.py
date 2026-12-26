"""CABINA 01 v3_C · hero 4, 6:5 (Dec 26 2026). Lesson from b104/b114: a 16:9 frame cannot hold the wheel at ~1.6x the
r8 size, the whole screen pod, the whole driver cushion and a grounded floor at once. This keeps the r8 camera position
and direction (same perspective and light) and zooms in (lens 28 -> 42, so the wheel is 1.5x wider) with a lens shift,
in a 6:5 frame that holds the whole pod, the driver cushion and the floor (final: lens 44, CAB_SX -.08, CAB_SY -.03, 1600 x 1334, 96 spp). The sweep, plinth and floor carpet get an Ambient Occlusion multiply so the cabin
leaves a readable contact shadow on the floor. Same model, wheel, materials and studio light as r8/r9.
Runs on top of tools/cabina_v3_hero3.py (wheel, formfix, capfix) and Henry's v3_C scripts in /home/claude/cab.
usage: python3.11 tools/cabina_v3_hero4.py SIGNAL [W H SPP] [out]
env: CAB_K CAB_LENS CAB_SX CAB_SY CAB_AO
"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cabina_v3_hero3 as H
import numpy as np
shot4 = H.shot4; FF = H.FF

# camera: the r8 hero position and direction (shot4.V['hero']), dollied in by CAB_K and zoomed with CAB_LENS, with a
# lens shift (CAB_SX, CAB_SY, fractions of frame width) instead of a new target, so perspective and light stay r8's.
l0, t0 = np.array(shot4.V['hero'][0], float), np.array(shot4.V['hero'][1], float)
k = float(os.environ.get('CAB_K', '1')); lens = float(os.environ.get('CAB_LENS', '42'))
shot4.V['hero4'] = (tuple(t0 + (l0 - t0) * k), tuple(t0), lens) + shot4.V['hero'][3:]
SX, SY = float(os.environ.get('CAB_SX', '-.094')), float(os.environ.get('CAB_SY', '-.019'))
_cam = shot4.cam
def cam(*a, **kw):
    o = _cam(*a, **kw); o.data.shift_x = SX; o.data.shift_y = SY; o.data.sensor_fit = 'HORIZONTAL'; return o
shot4.cam = cam
print('hero4 cam', shot4.V['hero4'][:3], SX, SY)

_studio = shot4.studio
def studio(bg, dark=False, k=1.0):
    m = _studio(bg, dark, k)
    N = m.node_tree.nodes; L = m.node_tree.links; pb = N['Principled BSDF']
    base = tuple(pb.inputs['Base Color'].default_value)
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = float(os.environ.get('CAB_AO', '.12'))
    ao.only_local = False
    mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = .18; mr.inputs['To Max'].default_value = 1
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
    mx.inputs['A'].default_value = base; L.new(ao.outputs['AO'], mr.inputs['Value'])
    L.new(mr.outputs['Result'], mx.inputs['B']); L.new(mx.outputs['Result'], pb.inputs['Base Color'])
    return m
shot4.studio = studio

# the cabin stands on PLINTH (material SHELL, shared) under the FLOOR carpet (CARPET, shared with other parts): give both
# their own copies with an AO multiply, so the tub, seat base and mat leave contact shadows where they meet the floor.
P = H.P
for k_, nm_ in (('PLINTH', 'SHELL_PLINTH'), ('FLOOR', 'CARPET_FLOOR')):
    if k_ in P: V_, F_, U_, mt, sh = P[k_]; P[k_] = (V_, F_, U_, nm_, sh)
def ao_mul(m, dist, lo=.12):
    N = m.node_tree.nodes; L = m.node_tree.links; pb = [n for n in N if n.type == 'BSDF_PRINCIPLED'][0]
    inp = pb.inputs['Base Color']
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = dist; ao.only_local = False
    mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = lo; mr.inputs['To Max'].default_value = 1
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
    if inp.is_linked:
        src = inp.links[0].from_socket; L.new(src, mx.inputs['A'])
    else:
        mx.inputs['A'].default_value = tuple(inp.default_value)
    L.new(ao.outputs['AO'], mr.inputs['Value']); L.new(mr.outputs['Result'], mx.inputs['B']); L.new(mx.outputs['Result'], inp)
_mats = shot4.materials
def materials(cw):
    m = _mats(cw)
    c = m['SHELL'].copy(); c.name = 'SHELL_PLINTH'; ao_mul(c, float(os.environ.get('CAB_AO', '.25'))); m['SHELL_PLINTH'] = c
    c = m['CARPET'].copy(); c.name = 'CARPET_FLOOR'; ao_mul(c, float(os.environ.get('CAB_AO_FLOOR', '.15')), .3); m['CARPET_FLOOR'] = c
    return m
shot4.materials = materials

if __name__ == '__main__':
    a = sys.argv; cw = a[1]
    w, h, spp = (int(a[2]), int(a[3]), int(a[4])) if len(a) > 4 else (1500, 1000, 96)
    out = a[5] if len(a) > 5 else 'v3/hero4'
    FF.go2(cw, ['hero4'], w, h, spp, .03, out)
