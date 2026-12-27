"""Draw numbered call-outs on a LATTICE TEXTILES render and save webp.
usage: python3 tools/lt07_callouts.py IN.png OUT.webp "label:px,py:cx,cy" ...   (p = point on the model, from M_PROJ; c = chip centre)"""
import sys
from PIL import Image, ImageDraw, ImageFont
im = Image.open(sys.argv[1]).convert('RGB'); d = ImageDraw.Draw(im); W = im.width
R = int(W * 0.024)                       # chip radius: about 15 px when the image is drawn 350 px wide on a phone
for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf'):
    try: font = ImageFont.truetype(f, int(R * 1.15)); break
    except OSError: font = ImageFont.load_default()
for spec in sys.argv[3:]:
    lab, p, c = spec.split(':'); px, py = map(int, p.split(',')); cx, cy = map(int, c.split(','))
    d.line([(px, py), (cx, cy)], fill=(11, 11, 12), width=max(3, R // 9))
    d.line([(px, py), (cx, cy)], fill=(242, 238, 230), width=max(1, R // 20))
    rr = max(5, R // 5); d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=(11, 11, 12), outline=(242, 238, 230), width=max(2, R // 14))
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(11, 11, 12), outline=(242, 238, 230), width=max(3, R // 8))
    d.text((cx, cy + 1), lab, font=font, fill=(255, 90, 31), anchor='mm')
im.save(sys.argv[2], 'WEBP', quality=86, method=6); print('saved', sys.argv[2])
