"""CABINA 01 · wheel rim sections, drawn from the same numbers tools/cabina_v3_wheel.py lofts (b93 retry).
Prints an inline SVG (1:1 mm, three sections side by side: top centre, grip, thumb rest) for the FORM close-up.
usage: python3.11 tools/cabina_v3_wheel_section.py > /tmp/section.svg"""
import sys, os, io, contextlib, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()): import cabina_v3_wheel as W
x, z = W.x, W.z
top = int(np.argmin(np.abs(x) + (z < 0) * 1e3))                      # rim top centre
th = int(np.argmax(W.thumb))                                          # thumb-rest crown
gr = int(np.nonzero(W.grip_mask & (W.thumb < .05) & (z < 0))[0][0])   # grip below the spoke, no swell
def sec(i):
    r = W.ar[i] + W.thumb[i] * ((1 + W.ca) / 2) ** 3
    a = W.ax[i] + 4 * W.thumb[i] / 12 * ((1 - W.sa) / 2) ** 3 * ((1 + W.ca) / 2)
    return np.c_[W.cs * r, -W.ss * a]                                  # inner side to the right, driver side down
S = [('TOP CENTRE', sec(top)), ('GRIP', sec(gr)), ('THUMB REST', sec(th))]
out = []; X0 = 0
for k, (name, p) in enumerate(S):
    w = p[:, 0].max() - p[:, 0].min(); h = p[:, 1].max() - p[:, 1].min()
    cx = 30 + k * 62
    d = 'M' + ' L'.join(f'{cx + a:.2f},{40 + b:.2f}' for a, b in np.vstack([p, p[:1]])) + 'Z'
    out.append(f'<path d="{d}" class="ws-s{" ws-h" if k == 2 else ""}"/>'
               f'<line x1="{cx}" y1="18" x2="{cx}" y2="62" class="ws-c"/><line x1="{cx-24}" y1="40" x2="{cx+24}" y2="40" class="ws-c"/>'
               f'<text x="{cx}" y="73" class="ws-t">{name}</text><text x="{cx}" y="80.5" class="ws-d">{w:.0f} × {h:.0f} MM</text>')
def wh(p): return p[:, 0].max() - p[:, 0].min(), p[:, 1].max() - p[:, 1].min()
lab = ', '.join(f'{n.lower()} {wh(p)[0]:.0f} by {wh(p)[1]:.0f} mm' for n, p in S)
print(f'<svg class="wsec" viewBox="0 12 184 74" role="img" aria-label="Rim sections at 1:1 from the wheel model: {lab}; the thumb-rest swell is on the inner side">' + ''.join(out) + '</svg>')
