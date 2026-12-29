"""CABINA 01 v3_C · hero 6 (Dec 28 2026). Henry, Dec 26: 'yes, get it done' to a simple windscreen / A-pillar outline
around the cabin for scale, labelled as context and not part of the design.
Same camera, light, model and materials as hero 4 (tools/cabina_v3_hero4.py, the r10_* heroes). Two earlier tries
(wip/b131-cabina-frame) showed the model's own round roof rails, then one swept hoop in the trim colour; both read as a
styled roll hoop. This version follows the review notes instead:
- CONTEXT FRAME: two A-pillars on the model's own pillar centreline (model3.py: base at x 330, y +-735, z 850, up to the
  header corner), drawn as thin FLAT strips (46 x 11 mm section) that turn into the header line with a radiused corner,
  and a flat header strip across the top of the windscreen whose ends sit inside those corners (no stubs or notches). One neutral grey (CTX_GREY, same in every colourway, matte), so it
  reads as context, not as trim.
- WINDSCREEN: a faint glass sheet spanning the opening (clear, a weak Fresnel reflection only) with a thin dark frit band
  along its edges, so the opening reads as a windscreen and not as a hoop.
- PLINTH: darkened (CAB_PLINTH multiplies its colour) so the cabin reads less like a buck on a display stand.
The model's own ROOF parts (rails, liner, mirror) stay hidden; no car body is designed here.
Shipped r12_*: CAB_LENS=44 CAB_SX=-.08 CAB_SY=.05 CAB_GREY=.10,.103,.107, 1500 x 1500 (1:1, so the header fits), 96 spp.
usage: python3.11 tools/cabina_v3_hero6.py SIGNAL [W H SPP] [out]   env: as hero 4, plus CAB_PLINTH (default .35)
"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cabina_v3_hero4 as H4
import numpy as np
shot4 = H4.shot4; FF = H4.FF; P = H4.P
import model3 as M3
from geom import smooth_open, superellipse, loft, orient_out

unit = lambda v: np.asarray(v, float) / (np.linalg.norm(v) + 1e-12)
# the model's own A-pillar centreline (model3.py pa_) up to the header corner
PILG = [(330, 735, 850), (190, 716, 950), (-60, 672, 1112), (-330, 628, 1256), (-376, 624, 1270)]
# the pillar turns into the header line with a radiused corner and ends inside the header strip (same 46 mm flat section)
PIL = [(330, 735, 850), (190, 716, 950), (-60, 672, 1112), (-330, 628, 1256), (-362, 622, 1272), (-384, 585, 1287), (-388, 520, 1293)]
HDR = [(-384, -585, 1287), (-394, -420, 1302), (-404, 0, 1314), (-394, 420, 1302), (-384, 585, 1287)]
PW, PT = float(os.environ.get('CAB_PW', '46')), float(os.environ.get('CAB_PT', '11'))

def strip(path, w, t, n, up_fn):
    c = smooth_open(path, n); secs = []; sec = superellipse(w, t, 5, 48)
    for i, q in enumerate(c):
        tg = unit(c[min(i + 1, n - 1)] - c[max(i - 1, 0)]); a, b = up_fn(q, tg)
        secs.append(q + np.outer(sec[:, 0], a) + np.outer(sec[:, 1], b))
    m, uv, _ = loft(secs); orient_out(m); return m, uv, c

# pillars: width lies in the windscreen surface (across the pillar, roughly horizontal), thickness along the surface normal
for sg, tag in ((1, ''), (-1, '_P')):
    pts = [(x, sg * y, z) for x, y, z in PIL]
    def fr(q, tg):
        s = unit(np.cross(tg, [0, 0, 1.0])); return s, np.cross(s, tg)
    m, uv, _ = strip(pts, PW, PT - .4, 110, fr); M3.addm('CTX_PILLAR' + tag, m, uv, 'CTX_GREY', 60)
def frh(q, tg):
    fx = unit(np.cross([0, 0, 1.0], tg)); return fx, np.cross(tg, fx)
m, uv, HC = strip(HDR, float(os.environ.get('CAB_HW', '46')), PT, 80, frh); M3.addm('CTX_HEADER', m, uv, 'CTX_GREY', 60)

# windscreen sheet: ruled between the two pillar centrelines, bottom on the cowl line, top just under the header
cl = smooth_open(PILG, 40)                     # near-side (+y) pillar centreline, base -> top
NU, NV = 48, 40
GV = []; GU = []
for j in range(NV):
    x, y, z = cl[j]; z -= 2
    for i in range(NU):
        u = -1 + 2 * i / (NU - 1); yy = u * (y - PW * .5)
        GV.append((x - 6 + 14 * (1 - u * u) * 0, yy, z + 10 * (1 - u * u) * (j / (NV - 1)))); GU.append((i / (NU - 1), j / (NV - 1)))
GV = np.array(GV); GU = np.array(GU)
GF = [t for j in range(NV - 1) for i in range(NU - 1) for t in ((j * NU + i, j * NU + i + 1, (j + 1) * NU + i + 1), (j * NU + i, (j + 1) * NU + i + 1, (j + 1) * NU + i))]
M3.add('CTX_GLASS', GV, GF, GU, 'CTX_GLASS', 80)
# frit: the outer band of the same sheet (about 30 mm), 1 mm in front of it, dark ceramic print
FB = float(os.environ.get('CAB_FRIT', '0.06'))
GF2 = [f for f in GF if any((GU[k, 0] < FB * .5 or GU[k, 0] > 1 - FB * .5 or GU[k, 1] < FB or GU[k, 1] > 1 - FB * 1.2) for k in f)]
nrm = unit(np.cross(cl[-1] - cl[0], [0, 1.0, 0]))
M3.add('CTX_FRIT', GV - nrm * 1.0, GF2, GU, 'CTX_FRIT', 80)

shot4.V['hero6'] = shot4.V['hero4']

_mats = shot4.materials
def materials(cw):
    m = _mats(cw); sc = FF.scene3
    m['CTX_GREY'] = sc.mat('CTX_GREY', tuple(float(v) for v in os.environ.get('CAB_GREY', '.075,.077,.08').split(',')), .7)          # one neutral mid grey, matte, every colourway
    m['CTX_FRIT'] = sc.mat('CTX_FRIT', (.012, .012, .013), .55)
    import bpy
    g = bpy.data.materials.new('CTX_GLASS'); g.use_nodes = True; N = g.node_tree.nodes; L = g.node_tree.links
    for n in list(N): N.remove(n)
    o = N.new('ShaderNodeOutputMaterial'); mx = N.new('ShaderNodeMixShader'); tr = N.new('ShaderNodeBsdfTransparent')
    gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .04; fr_ = N.new('ShaderNodeLayerWeight')
    fr_.inputs['Blend'].default_value = float(os.environ.get('CAB_GLASS', '.18')); mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = float(os.environ.get('CAB_GLK', '.35')); L.new(fr_.outputs['Fresnel'], mul.inputs[0]); L.new(mul.outputs[0], mx.inputs[0])
    L.new(tr.outputs[0], mx.inputs[1]); L.new(gl.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs['Surface'])
    g.blend_method = 'BLEND' if hasattr(g, 'blend_method') else None
    m['CTX_GLASS'] = g
    k = float(os.environ.get('CAB_PLINTH', '.35'))
    if 'SHELL_PLINTH' in m:
        pb = [n for n in m['SHELL_PLINTH'].node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
        inp = pb.inputs['Base Color']
        if inp.is_linked:
            for s_ in inp.links[0].from_node.inputs:
                if s_.name == 'A' and s_.type == 'RGBA':
                    a = s_.default_value; s_.default_value = (a[0] * k, a[1] * k, a[2] * k, 1)
        else:
            a = inp.default_value; inp.default_value = (a[0] * k, a[1] * k, a[2] * k, 1)
    return m
shot4.materials = materials

if __name__ == '__main__':
    a = sys.argv; cw = a[1]
    w, h, spp = (int(a[2]), int(a[3]), int(a[4])) if len(a) > 4 else (1600, 1334, 96)
    out = a[5] if len(a) > 5 else 'v3/hero6'
    FF.go2(cw, ['hero6'], w, h, spp, .03, out)
