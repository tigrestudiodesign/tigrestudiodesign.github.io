"""Draw numbered call-outs on a formed-headrest render (b142). Tigre Studio.
usage: python3 tools/lattice_formed_callouts.py RENDER.png RENDER.png.json OUT.webp WIDTH 'k:dx,dy;...'
Each call-out: a small white target dot on the point the render script projected, a leader line,
and an orange disc with the number, offset by dx,dy (in pixels of the full render)."""
import sys, json
from PIL import Image, ImageDraw, ImageFont
src, pts, out, W, offs = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3], int(sys.argv[4]), sys.argv[5]
im = Image.open(src).convert('RGB'); s0 = im.width
im = im.resize((W, round(im.height*W/s0)), Image.LANCZOS); k = W/s0
big = W < 1400           # phone copy: larger marks
R = (46 if big else 33); lw = 4 if big else 3
F = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', int(R*1.15))
d = ImageDraw.Draw(im)
for item in offs.split(';'):
    n, o = item.split(':'); dx, dy = map(float, o.split(','))
    x, y = pts[n][0]*k, pts[n][1]*k; cx, cy = x + dx*k, y + dy*k
    d.line([(x, y), (cx, cy)], fill=(11, 11, 12), width=lw+3); d.line([(x, y), (cx, cy)], fill=(242, 238, 230), width=lw-1)
    r = (9 if big else 7); d.ellipse([x-r, y-r, x+r, y+r], fill=(242, 238, 230), outline=(11, 11, 12), width=3)
    d.ellipse([cx-R, cy-R, cx+R, cy+R], fill=(255, 90, 31), outline=(11, 11, 12), width=lw)
    d.text((cx, cy+1), n, font=F, fill=(11, 11, 12), anchor='mm')
im.save(out, 'WEBP', quality=88, method=6); print(out, im.size)
