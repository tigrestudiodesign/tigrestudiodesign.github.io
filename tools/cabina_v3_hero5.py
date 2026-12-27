"""CABINA 01 v3_C · hero 5 (Dec 26 2026, Henry: 'yes, get it done' to showing a windscreen and door-frame outline for scale).
Same camera, light, model and materials as hero 4 (tools/cabina_v3_hero4.py, r10_*). The only change: the hero no longer
hides every ROOF part. Henry's own v3_C model (model3.py) already has the A-pillars (ROOF_PILLAR, ROOF_PILLAR_P), the
windscreen header (ROOF_HEADER) and the mirror; they are shown again so the cabin reads inside a car, not as a buck on a
plinth. The roof lining (ROOF_LINER) and the near-side door stay hidden so the camera can still see in.
env CAB_NEAR=0 also hides the near A-pillar (ROOF_PILLAR, camera side).
Shipped r11_*: CAB_FRAME=1 CAB_LENS=37 CAB_SX=-.075 CAB_SY=.075, 1600 x 1334, 96 spp.
usage: python3.11 tools/cabina_v3_hero5.py SIGNAL [W H SPP] [out]
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cabina_v3_hero4 as H4
shot4 = H4.shot4; FF = H4.FF
hide = tuple(h for h in shot4.V['hero4'][5] if h not in shot4.RF) + ('ROOF_LINER',)
if os.environ.get('CAB_NEAR', '1') == '0': hide += ('ROOF_PILLAR$',)
# The header's ends stop 12-15 mm proud of the pillars' outer faces in model3.py; hidden in every earlier view, at hero size
# that shows as a notch where the bar meets each pillar. Pull the ends in (y x .92) so they end inside the pillar section.
P = H4.P
V_, F_, U_, mt_, sh_ = P['ROOF_HEADER']; V_ = V_.copy().astype(float); V_[:, 1] *= float(os.environ.get('CAB_HDR', '.92'))
P['ROOF_HEADER'] = (V_, F_, U_, mt_, sh_)
shot4.V['hero5'] = shot4.V['hero4'][:5] + (hide,) + shot4.V['hero4'][6:]
# Optional (CAB_CUT, mm): end both pillars just inside the windscreen header, so the frame reads as two A-pillars and a
# header instead of roof rails running out of the frame. Faces past the cut are dropped and the open end is capped.
import numpy as np
CUT = os.environ.get('CAB_CUT')
if CUT:
    cut = float(CUT) / 1000 if abs(float(CUT)) > 10 else float(CUT)
    for k in ('ROOF_PILLAR', 'ROOF_PILLAR_P'):
        V_, F_, U_, mt_, sh_ = P[k]; V_ = np.asarray(V_, float); F_ = np.asarray(F_)
        xs = V_[:, 0]; sc = 1000.0 if np.abs(xs).max() > 10 else 1.0
        keep = (xs[F_] >= cut * sc).all(1); F2 = F_[keep]
        # cap: vertices used by kept faces that touch a dropped face form the open ring; fan them around their centroid
        used = np.unique(F2); dropped = np.unique(F_[~keep]); ring = np.intersect1d(used, dropped)
        if len(ring) > 2:
            c = V_[ring].mean(0); d = V_[ring] - c; ax = np.cross(d[0], d[len(d)//4]); ax /= np.linalg.norm(ax) + 1e-12
            e1 = d[0] / np.linalg.norm(d[0]); e2 = np.cross(ax, e1); ang = np.arctan2(d @ e2, d @ e1); ring = ring[np.argsort(ang)]
            ci = len(V_); V_ = np.vstack([V_, c]); U_ = np.vstack([np.asarray(U_), np.asarray(U_)[ring].mean(0)])
            F2 = np.vstack([F2, [(ci, ring[i], ring[(i + 1) % len(ring)]) for i in range(len(ring))]])
        P[k] = (V_, F2, U_, mt_, sh_)
# Optional (CAB_FRAME=1): the windscreen frame as ONE swept tube. In model3.py the A-pillars run on back as roof rails
# and the header is a separate bar whose ends crash into them (never seen: every earlier view hid the roof). Here the
# centreline is the model's own pillar points up to the header corner, then the header's own points across, then the far
# pillar back down, smoothed through the two corners; one section (58 x 22 mm superellipse) all the way round.
if os.environ.get('CAB_FRAME') == '1':
    import model3 as M3, geom
    pts = [(330, 735, 850), (190, 716, 950), (-60, 672, 1112), (-300, 632, 1246), (-385, 470, 1300), (-404, 0, 1322),
           (-385, -470, 1300), (-300, -632, 1246), (-60, -672, 1112), (190, -716, 950), (330, -735, 850)]
    c_ = geom.smooth_open(pts, 260); secs = []; sec = geom.superellipse(58, 22, 3.2, 64)
    for i_, q in enumerate(c_):
        tg = c_[min(i_ + 1, len(c_) - 1)] - c_[max(i_ - 1, 0)]; tg = tg / np.linalg.norm(tg)
        sv = np.cross(tg, [0, 0, 1.0]); sv /= np.linalg.norm(sv); uv_ = np.cross(sv, tg)
        secs.append(q + np.outer(sec[:, 0], sv) + np.outer(sec[:, 1], uv_))
    m, uvs, _ = geom.loft(secs); geom.orient_out(m); M3.addm('ROOF_FRAME', m, uvs, 'HEADLINER', 60)
    hide_ = shot4.V['hero5'][5] + ('ROOF_PILLAR', 'ROOF_HEADER')
    shot4.V['hero5'] = shot4.V['hero5'][:5] + (hide_,) + shot4.V['hero5'][6:]
DZ = float(os.environ.get('CAB_DZ', '0'))
if DZ:
    l_, t_ = shot4.V['hero5'][0], shot4.V['hero5'][1]
    shot4.V['hero5'] = ((l_[0], l_[1], l_[2] + DZ), (t_[0], t_[1], t_[2] + DZ * float(os.environ.get('CAB_DZT', '0.5')))) + shot4.V['hero5'][2:]
if __name__ == '__main__':
    a = sys.argv; cw = a[1]
    w, h, spp = (int(a[2]), int(a[3]), int(a[4])) if len(a) > 4 else (1600, 1334, 96)
    out = a[5] if len(a) > 5 else 'v3/hero5'
    FF.go2(cw, ['hero5'], w, h, spp, .03, out)
