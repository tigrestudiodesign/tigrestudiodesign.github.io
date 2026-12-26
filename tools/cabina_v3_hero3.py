"""CABINA 01 v3_C · hero 3 (Dec 25 2026). Answers the checker's FORM note on the r8 hero: "at hero size the new wheel
barely reads and the silver spokes look metal rather than moulded".
Runs on top of tools/cabina_v3_capfix.py + cabina_v3_formfix.py + cabina_v3_wheel.py and Henry's v3_C scripts in
/home/claude/cab (unchanged). Same model, same studio light and sweep as the r8 hero. What changes:
1. CAMERA. Same three-quarter direction as the r8 hero, moved in and down so the wheel, dash, console and driver seat
   fill the frame (the wheel about 1.7 x wider in pixels: 300 vs 177 px of 1600). Shipped as img/r9_*.webp with
   CAB_K=0.63 CAB_DZ=-40 CAB_T=-600,120,700, 1600 x 900, 96 spp; the left dash end and seat backs are cut on purpose.
2. SPOKES (option CAB_GRAPHITE=1, not used for r9). Graphite anodised (dark, satin, brushed) instead of clear anodised, so the three blades read as one dark
   moulded-looking part between the orange grips and the black hub, and stop mirroring the sweep as bright silver.
   The console strips, cup rings and dials keep the clear anodise.
usage: python3.11 tools/cabina_v3_hero3.py SIGNAL hero3 [W H SPP] [out]
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cabina_v3_wheel as W
FF = W.FF; P = W.P; shot4 = FF.shot4; scene3 = FF.scene3
import numpy as np

if os.environ.get('CAB_GRAPHITE') == '1':      # option, not used for the shipped r9 heroes (the close-ups, driver views and
    for k in [k for k in P if k.startswith('YOKE_SPOKE')]:   # CMF table all show clear anodise, so the hero keeps it too)
        V_, F_, U_, mt, sh = P[k]; P[k] = (V_, F_, U_, 'TRIM_GRAPHITE', sh)

_m = shot4.materials
def materials(cw):
    m = _m(cw)
    m['TRIM_GRAPHITE'] = scene3.mat('TRIM_GRAPHITE', (.045, .046, .05), .38, 1, aniso=.6)   # graphite anodised, brushed, 40-60 GU target
    return m
shot4.materials = materials

l0, t0 = np.array(shot4.V['hero'][0], float), np.array(shot4.V['hero'][1], float)
t3 = np.array([float(v) for v in os.environ.get('CAB_T', '-560,150,600').split(',')])
k = float(os.environ.get('CAB_K', '.62'))
l3 = t3 + (l0 - t0) * k + np.array([0, 0, float(os.environ.get('CAB_DZ', '-120'))])
shot4.V['hero3'] = (tuple(l3), tuple(t3), float(os.environ.get('CAB_LENS', '28'))) + shot4.V['hero'][3:]
print('hero3 cam', l3.round(), t3)

if __name__ == '__main__':
    a = sys.argv; cw, views = a[1], a[2].split(',')
    w, h, spp = (int(a[3]), int(a[4]), int(a[5])) if len(a) > 5 else (1600, 900, 64)
    out = a[6] if len(a) > 6 else 'v3/hero3'
    FF.go2(cw, views, w, h, spp, .03, out)
