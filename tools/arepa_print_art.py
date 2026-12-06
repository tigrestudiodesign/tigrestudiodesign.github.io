"""Arepa.AI print art for the 3D packaging (bag front ink mask, seal sticker, cup wrap), typeset with the brand
fonts (Bricolage Grotesque condensed XB, Space Mono Bold, DM Sans Medium) in the brand palette.
usage: python3 tools/arepa_print_art.py <fonts_dir> <out_dir>
"""
import sys, math, os
from PIL import Image, ImageDraw, ImageFont

FD, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
MAIZ, CARIBE, AJI, MASA, BRASA = '#FFC232', '#1737D2', '#F2452B', '#FFF3D9', '#3B2213'
F = lambda n, s: ImageFont.truetype(os.path.join(FD, n), s)
BIG = 'BricolageCond-XB.ttf'; MONO = 'SpaceMono-B.ttf'; SANS = 'DMSans-M.ttf'


def wordmark(d, x, y, h, ink, chip_text_col):
    """AREPA. + rounded 'AI' chip. Returns right edge."""
    f = F(BIG, h)
    d.text((x, y), 'AREPA.', font=f, fill=ink, anchor='ls')
    w = d.textlength('AREPA.', font=f)
    cx = x + w + h * 0.06; ch = h * 0.66; cw = h * 0.86
    d.rounded_rectangle((cx, y - ch, cx + cw, y), radius=h * 0.12, fill=ink)
    d.text((cx + cw / 2, y - ch / 2), 'AI', font=F(MONO, int(h * 0.42)), fill=chip_text_col, anchor='mm')
    return cx + cw


# 1) bag front: one-ink mask (white = Caribe ink) on a 1500 x 2800 px panel (15 x 28 cm at 100 px/cm)
W, H = 1500, 2800
m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
wm_h = 330
f = F(BIG, wm_h); tw = d.textlength('AREPA.', font=f) + wm_h * 0.06 + wm_h * 0.86
x0 = (W - tw) / 2; base = 1500
wordmark(d, x0, base, wm_h, 255, 0)
d.text((W / 2, base + 120), 'AREPAS COLOMBIANAS', font=F(MONO, 58), fill=255, anchor='mm')
d.text((W / 2, base + 210), 'Hechas a mano, a la plancha, al momento.', font=F(SANS, 54), fill=255, anchor='mm')
d.line((W * 0.2, base + 300, W * 0.8, base + 300), fill=255, width=4)
d.text((W / 2, base + 380), 'SE DIVISION ST  ·  PORTLAND, OR  ·  2026', font=F(MONO, 40), fill=255, anchor='mm')
d.text((W / 2, H - 170), 'NOT GENERATED. GRIDDLED.', font=F(MONO, 38), fill=255, anchor='mm')
m.save(os.path.join(OUT, 'bag_ink.png'))

# 2) seal sticker: Aji disc, Masa ring text, Arepito face from the brand sticker sheet in the middle
S = 1200
seal = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(seal)
d.ellipse((0, 0, S - 1, S - 1), fill=AJI)
d.ellipse((60, 60, S - 61, S - 61), outline=MASA, width=10)
d.ellipse((250, 250, S - 251, S - 251), fill=MASA)
txt = '  HECHO A MANO  ·  AREPA.AI  ·  NOT BY MACHINE  ·'
fm = F(MONO, 66); r = 440; n = len(txt)
for i, ch in enumerate(txt):
    a = -math.pi / 2 + 2 * math.pi * i / n
    g = Image.new('RGBA', (110, 110), (0, 0, 0, 0)); ImageDraw.Draw(g).text((55, 55), ch, font=fm, fill=MASA, anchor='mm')
    g = g.rotate(-math.degrees(a) - 90, resample=Image.BICUBIC)
    seal.alpha_composite(g, (int(S / 2 + r * math.cos(a) - 55), int(S / 2 + r * math.sin(a) - 55)))
src = Image.open('img/ar__stickers.webp').convert('RGBA')   # brand sticker sheet: top-left smug Arepito
face = src.crop((106, 157, 376, 427)).resize((640, 640), Image.LANCZOS)
mask = Image.new('L', face.size, 0); ImageDraw.Draw(mask).ellipse((6, 6, 634, 634), fill=255)
seal.paste(face, (280, 280), mask)
seal.save(os.path.join(OUT, 'seal.png'))

# 3) cup wrap: 12 oz cup unrolled to a rectangle (U = around, V = up), Masa top, Caribe band with Maiz/Aji pintas
CW, CH = 4096, 1300
cup = Image.new('RGB', (CW, CH), MASA); d = ImageDraw.Draw(cup)
band = int(CH * 0.42)
d.rectangle((0, CH - band, CW, CH), fill=CARIBE)
import random
random.seed(7)
for _ in range(900):
    x = random.uniform(0, CW); y = random.uniform(CH - band + 30, CH - 20); rr = random.uniform(6, 16)
    d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=random.choice([MAIZ, MAIZ, MAIZ, AJI, MASA]))
# front: wordmark; back: TINTO.EXE + small line
wordmark(d, 360, int(CH * 0.42), 230, CARIBE, MASA)
d.text((380, int(CH * 0.42) + 70), 'TINTO  ·  CAFÉ DE COLOMBIA  ·  HUILA', font=F(MONO, 44), fill=CARIBE, anchor='ls')
d.text((CW * 0.56, int(CH * 0.30)), 'TINTO.EXE', font=F(BIG, 170), fill=CARIBE, anchor='ls')
d.text((CW * 0.56, int(CH * 0.30) + 70), 'running... 100% colombiano', font=F(MONO, 44), fill=AJI, anchor='ls')
d.text((CW * 0.56, int(CH * 0.30) + 140), 'CAUTION: CONTENTS ARE NOT A PROMPT', font=F(MONO, 34), fill=CARIBE, anchor='ls')
cup.save(os.path.join(OUT, 'cup_wrap.png'))
print('ok')
