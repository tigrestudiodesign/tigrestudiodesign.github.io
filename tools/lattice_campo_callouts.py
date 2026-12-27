"""Adds explode guides and call-outs A/B/C to the CAMPO PERFORADO exploded render (tools/lattice_campo_explode.py output).
usage: python3 tools/lattice_campo_callouts.py OUTDIR FONT.ttf OUT.webp"""
import sys, json, os
from PIL import Image, ImageDraw, ImageFont
D, FONT, OUT = sys.argv[1:4]
im = Image.open(os.path.join(D, 'explode.png')).convert('RGB'); W, H = im.size
pj = json.load(open(os.path.join(D, 'proj.json')))
ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
INK = (11, 11, 12, 200); OR = (255, 90, 31, 255)
def dashed(a, b, col, w=3, on=14, off=10):
    (x0, y0), (x1, y1) = a, b; L = ((x1-x0)**2 + (y1-y0)**2) ** .5; n = int(L // (on + off)) + 1
    for i in range(n):
        t0 = i*(on+off)/L; t1 = min((i*(on+off)+on)/L, 1)
        if t0 >= 1: break
        d.line([(x0+(x1-x0)*t0, y0+(y1-y0)*t0), (x0+(x1-x0)*t1, y0+(y1-y0)*t1)], fill=col, width=w)
for a, b in pj['guides'][0::2]:   # backing -> nappa at three corners (the thread has no corners)
    dashed((a[0]*W, a[1]*H), (b[0]*W, b[1]*H), (11, 11, 12, 120), 3)
f = ImageFont.truetype(FONT, 44)
for lab, anc, cy in (('A', (1400, 323), 300), ('B', (1560, 700), 640), ('C', (1520, 1080), 1020)):
    cx = 1850; r = 34
    d.line([anc, (cx - r, cy)], fill=INK, width=3)
    d.ellipse([anc[0]-8, anc[1]-8, anc[0]+8, anc[1]+8], fill=(11, 11, 12, 230), outline=(242, 238, 230, 255), width=3)
    d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=OR)
    d.text((cx, cy+1), lab, font=f, fill=(11, 11, 12, 255), anchor='mm')
im = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
im.save(OUT, 'WEBP', quality=86, method=6); print(OUT, os.path.getsize(OUT))
