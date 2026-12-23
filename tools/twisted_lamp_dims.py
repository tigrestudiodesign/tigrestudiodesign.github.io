"""TWISTED RIBBED LAMP · dimension overlay for the orthographic elevation (Dec 23 2026). Tigre Studio.
usage: python3 tools/twisted_lamp_dims.py <elev.png> <out.png>
Reads <elev.png>.json (px per mm and the shade's measured bounding box) written by twisted_lamp_form_views.py.
All numbers drawn are measured from the model (shade bbox) or come from the page (base 124 x 28, 6 mm seat).
"""
import sys, json, os
from PIL import Image, ImageDraw, ImageFont
SRC, OUT = sys.argv[1:3]
im = Image.open(SRC).convert('RGB'); info = json.load(open(SRC+'.json'))
k, cx, cy, cz = info['px_per_mm'], info['cx'], info['cy'], info['cz_mm']; bb = info['bbox']
X = lambda x: cx + x*k
Z = lambda z: cy - (z-cz)*k
d = ImageDraw.Draw(im)
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fonts')
def font(sz, bold=True):
    for f in (os.path.join(FONTS, 'JetBrainsMono-700.woff2' if bold else 'JetBrainsMono-400.woff2'), '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'):
        try: return ImageFont.truetype(f, sz)
        except Exception: pass
    return ImageFont.load_default()
INK = (11, 11, 12); HOT = (176, 44, 0); MUT = (110, 104, 96)
S = im.width/1200
F = font(int(26*S)); FS = font(int(19*S), False)
lw = max(2, int(2*S))
def arrow(x, y, dx, dy, c):
    a = 12*S; w = 5*S
    if dx: d.polygon([(x, y), (x-dx*a, y-w), (x-dx*a, y+w)], fill=c)
    else: d.polygon([(x, y), (x-w, y-dy*a), (x+w, y-dy*a)], fill=c)
def vdim(x, z0, z1, label, c=INK, side=1, sub=None):
    y0, y1 = Z(z0), Z(z1)
    d.line([(x, y0), (x, y1)], fill=c, width=lw); arrow(x, y0, 0, 1, c); arrow(x, y1, 0, -1, c)
    txt = Image.new('RGBA', (int(400*S), int(70*S)), (0, 0, 0, 0)); td = ImageDraw.Draw(txt)
    td.text((0, 0), label, font=F, fill=c)
    if sub: td.text((0, int(32*S)), sub, font=FS, fill=MUT)
    txt = txt.rotate(90, expand=True)
    bbx = txt.getbbox(); txt = txt.crop(bbx)
    px = int(x + (10*S if side > 0 else -10*S-txt.width)); py = int((y0+y1)/2 - txt.height/2)
    im.paste(txt, (px, py), txt)
def hdim(y, x0, x1, label, c=INK, sub=None, above=True):
    d.line([(X(x0), y), (X(x1), y)], fill=c, width=lw); arrow(X(x0), y, -1, 0, c); arrow(X(x1), y, 1, 0, c)
    tw = d.textlength(label, font=F); ty = y - 38*S if above else y + 10*S
    d.text(((X(x0)+X(x1))/2 - tw/2, ty), label, font=F, fill=c)
    if sub:
        sw = d.textlength(sub, font=FS); d.text(((X(x0)+X(x1))/2 - sw/2, ty + (-24*S if above else 34*S)), sub, font=FS, fill=MUT)
def ext_h(z, x0, x1, c=MUT):
    d.line([(X(x0), Z(z)), (X(x1), Z(z))], fill=c, width=max(1, int(1.4*S)))
def ext_v(x, z0, z1, c=MUT):
    d.line([(X(x), Z(z0)), (X(x), Z(z1))], fill=c, width=max(1, int(1.4*S)))
# ground line
d.line([(0, Z(-22)), (im.width, Z(-22))], fill=INK, width=lw)
# heights, right side
xr = 74
ext_h(200, bb['xmax']+3, 110); ext_h(0, 40, xr+6); ext_h(-22, 63, 110)
vdim(X(xr), 0, 200, 'SHADE 200', side=1, sub='6 SEATED IN THE GROOVE')
vdim(X(106), -22, 200, 'OVERALL 222', side=1)
ext_h(6, 63, xr+6)
# shade width, top
yt = Z(200) - 70*S
ext_v(bb['xmin'], 200, 200+70*S/k+4); ext_v(bb['xmax'], 200, 200+70*S/k+4)
hdim(yt, bb['xmin'], bb['xmax'], f"SHADE {bb['w']:.1f} WIDE", sub=f"{bb['d']:.1f} DEEP (MEASURED FROM THE MODEL)")
# base, bottom
yb = Z(-22) + 56*S
ext_v(-62, -22-56*S/k-4, -6); ext_v(62, -22-56*S/k-4, -6)
hdim(yb, -62, 62, 'BASE Ø124 × 28', above=False, c=INK)
# twist note, left
tx = X(bb['xmin']) - 30*S
for i, (t, f, c) in enumerate([('TWIST 120°', F, HOT), ('OVER 200 MM', FS, MUT), ('SLOW AT THE ENDS,', FS, MUT), ('FAST IN THE MIDDLE', FS, MUT)]):
    w_ = d.textlength(t, font=f); d.text((tx - w_, Z(150) + i*30*S), t, font=f, fill=c)
for i, (t, f, c) in enumerate([('96 RIBS', F, HOT), ('1.6 MM VALLEYS', FS, MUT), ('3.6 MM AT THE FINS', FS, MUT)]):
    w_ = d.textlength(t, font=f); d.text((tx - w_, Z(70) + i*30*S), t, font=f, fill=c)
d.text((24*S, im.height - 40*S), 'FRONT ELEVATION · MM · ORTHOGRAPHIC · FROM lamp-data.json, PRESET ORIGINAL', font=FS, fill=MUT)
im.save(OUT); print('ok', OUT)
