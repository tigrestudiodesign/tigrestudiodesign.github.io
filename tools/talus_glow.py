"""TALUS glowing plantar-pressure film: the stride field as a dense dot cloud on black with bloom (blue → violet →
orange → white), a halo of the outline and live leader labels at the peak, rolling heel to toe.
usage: python3 tools/talus_glow.py <field.json> <out_dir>   -> glow.mp4, glow.jpg (peak frame)
"""
import sys, os, json, subprocess, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from matplotlib.path import Path

J = json.load(open(sys.argv[1])); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
L = np.array(J['lugs']); O = np.array(J['outline']); vmin, vmax = L[:, 2].min(), L[:, 2].max()
W, H = 1600, 1000; SC = 3.0; CX, CY = 800, 470            # px per mm; shoe drawn heel-up (vertical), like a footprint scan
def px(x, y): return CX + y * SC, CY + (135 - x) * SC
inside = Path(O)
G = np.array([(x, y) for x in np.arange(-4, 274, 1.9) for y in np.arange(-56, 54, 1.9) if inside.contains_point((x, y))])
ramp = np.array([[10, 20, 90], [40, 70, 230], [120, 60, 220], [235, 70, 60], [255, 150, 60], [255, 240, 210]], float)
def col(p):
    t = np.clip(p, 0, 1) * (len(ramp) - 1); i = np.minimum(t.astype(int), len(ramp) - 2); u = (t - i)[:, None]
    return ramp[i] * (1 - u) + ramp[i + 1] * u
grf = lambda f: .25 + 2.25 * np.exp(-(((f - .24) / .13) ** 2)) + 2.35 * np.exp(-(((f - .72) / .15) ** 2)) - .35 * np.exp(-(((f - .48) / .1) ** 2))
d2 = (G[:, None, 0] - L[None, :, 0]) ** 2 + (G[:, None, 1] - L[None, :, 1]) ** 2; Wg = np.exp(-d2 / (2 * 13 ** 2))
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf', 20); f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', 17)
tmp = os.path.join(OUT, '_glow'); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
N = int(os.environ.get("NF", 120)); best = (-1, None)
for k in range(N):
    ph = k / (N - 1); xc = 24 + 214 * ph
    v = L[None, :, 2] * np.exp(-(((L[None, :, 0] - xc) / 40) ** 2))
    p = (Wg * v).sum(1) / (Wg.sum(1) + 1e-6); p = p / max(((Wg * L[None, :, 2]).sum(1) / Wg.sum(1)).max(), 1e-6)
    p = np.clip(p ** 1.3 * (.25 + .9 * grf(ph) / 2.6), 0, 1)
    base = Image.new('RGB', (W, H), (0, 0, 0)); dr = ImageDraw.Draw(base)
    # faint outline halo
    Oc = [px(x, y) for x, y in np.vstack([O, O[:1]])]
    dr.line(Oc, fill=(40, 60, 150), width=3)
    C = col(p)
    for (x, y), c, q in zip(G, C, p):
        X, Y = px(x, y); r = .9 + 2.2 * q
        dr.ellipse((X - r, Y - r, X + r, Y + r), fill=tuple(int(v) for v in c * (.35 + .65 * q)))
    a = np.asarray(base).astype(float)
    bloom = (np.asarray(base.filter(ImageFilter.GaussianBlur(6))).astype(float) * 1.2 + np.asarray(base.filter(ImageFilter.GaussianBlur(22))).astype(float) * 1.6
             + np.asarray(base.filter(ImageFilter.GaussianBlur(60))).astype(float) * 1.1)
    out = Image.fromarray(np.clip(a + bloom, 0, 255).astype(np.uint8)); dr = ImageDraw.Draw(out)
    # leader labels: peak and load centre
    i = int(np.argmax(p)); X, Y = px(*G[i]); lc = (G[:, 0] * p).sum() / max(p.sum(), 1e-6)
    for (lx, ly, t1, t2) in [(X, Y, f'PEAK {p[i] * 2.6 * 100 / 2.6:4.0f} %', f'x {G[i][0]:5.1f} · y {G[i][1]:5.1f} mm')]:
        dr.line([(lx, ly), (lx + 150, ly - 70), (lx + 330, ly - 70)], fill=(230, 230, 240), width=1)
        dr.text((lx + 156, ly - 96), t1, font=fb, fill=(245, 245, 250)); dr.text((lx + 156, ly - 66), t2, font=f, fill=(170, 170, 190))
    Y2 = px(lc, 0)[1]; dr.line([(CX - 200, Y2), (CX + 200, Y2)], fill=(255, 90, 31), width=1)
    dr.text((CX - 420, Y2 - 10), f'LOAD CENTRE  {100 * lc / 272:4.0f} %', font=f, fill=(255, 140, 90))
    dr.text((40, 36), 'TALUS · PLANTAR PRESSURE · ONE STANCE', font=fb, fill=(235, 235, 245))
    dr.text((40, 66), f'{int(ph * 100):3d} % OF STANCE · {grf(ph):.2f} × BODY WEIGHT', font=f, fill=(150, 150, 175))
    dr.text((W - 40, H - 44), 'tigre / talus / pressure', font=f, fill=(110, 110, 130), anchor='ra')
    # stance bar
    dr.line([(40, H - 40), (440, H - 40)], fill=(60, 60, 80), width=2); dr.line([(40, H - 40), (40 + 400 * ph, H - 40)], fill=(255, 90, 31), width=2)
    out.save(os.path.join(tmp, f'f{k:04d}.png'))
    s = p.sum() * grf(ph)
    if s > best[0]: best = (s, k)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '30', '-i', os.path.join(tmp, 'f%04d.png'), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23',
                '-pix_fmt', 'yuv420p', '-movflags', '+faststart', os.path.join(OUT, 'glow.mp4')], check=True)
shutil.copy(os.path.join(tmp, f'f{best[1]:04d}.png'), os.path.join(OUT, 'glow.png'))
Image.open(os.path.join(OUT, 'glow.png')).convert('RGB').save(os.path.join(OUT, 'glow.jpg'), quality=88)
shutil.rmtree(tmp); print('ok', best)
