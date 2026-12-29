"""SOFT SYSTEMS EVO form close-up, step 3: numbered call-outs on the Cycles render (sized to stay legible at 390 px wide).
usage: python3 tools/softevo_form_callouts.py IN.png OUT.webp "[(n,(tx,ty),(cx,cy)),...]" [SCALE] [CROP x0,y0,x1,y1]   tx,ty = point on the part, cx,cy = marker (after the crop)
Used for FIG F.1 (b153): M_KF=1.4 softevo_form_sdf.py ... -1 84 -1.5 81.5 -1 31 0.1; render M_TX=26 M_TY=27 M_TZ=8 M_CX=-24 M_CY=-62
M_CZ=50 M_LENS=48 M_FSTOP=32. FIG F.2: M_KF=1.4 ... 0 60 10 66 9 31 0.07; render M_TX=27 M_TY=40 M_TZ=22 M_CX=50 M_CY=6 M_CZ=66 M_LENS=50 M_FSTOP=40."""
import sys
from PIL import Image, ImageDraw, ImageFont
im = Image.open(sys.argv[1]).convert('RGB')
K = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
if len(sys.argv) > 5: im = im.crop(tuple(int(v) for v in sys.argv[5].split(',')))
d = ImageDraw.Draw(im)
F = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'
try: f = ImageFont.truetype(F, int(76 * K))
except Exception: f = ImageFont.load_default()
P = eval(sys.argv[3])
for n, (tx, ty), (cx, cy) in P:
    d.line([(tx, ty), (cx, cy)], fill=(11, 11, 12), width=max(3, int(12 * K))); d.line([(tx, ty), (cx, cy)], fill=(242, 238, 230), width=max(2, int(5 * K)))
    q = 16 * K; d.ellipse([tx-q, ty-q, tx+q, ty+q], outline=(242, 238, 230), width=max(2, int(5 * K)), fill=(255, 90, 31))
    r = 62 * K; d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=(11, 11, 12), outline=(242, 238, 230), width=max(3, int(7 * K)))
    d.text((cx, cy+2), str(n), font=f, fill=(255, 90, 31), anchor='mm')
im.save(sys.argv[2], 'WEBP', quality=92, method=6)
