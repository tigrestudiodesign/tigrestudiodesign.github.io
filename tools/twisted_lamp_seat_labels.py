"""TWISTED RIBBED LAMP · callouts on the section render (Dec 23 2026). Tigre Studio.
usage: python3 tools/twisted_lamp_seat_labels.py <joint.png 1500x1200> <out.png>
Anchor points were picked on the 1500 x 1200 render of twisted_lamp_form_views.py joint; sizes are the page's fit table.
"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
SRC, OUT = sys.argv[1:3]
im = Image.open(SRC).convert('RGB'); d = ImageDraw.Draw(im); S = im.width/1500
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fonts')
F = ImageFont.truetype(os.path.join(FONTS, 'JetBrainsMono-700.woff2'), int(27*S)); FS = ImageFont.truetype(os.path.join(FONTS, 'JetBrainsMono-400.woff2'), int(21*S))
INK = (11, 11, 12); HOT = (176, 44, 0); MUT = (90, 85, 78)
LW = max(3, int(3*S))
def call(anchor, x, y, lines, rule='below'):
    """text block at (x, y) (top-left, 1500 px space): first line bold, rest regular; a rule under (or over) it, leader to the anchor"""
    x, y = x*S, y*S; ax, ay = [v*S for v in anchor]; cy = y; w = 0
    if rule == 'above': cy += 16*S
    for i, t in enumerate(lines):
        f = F if i == 0 else FS; d.text((x, cy), t, font=f, fill=INK if i == 0 else MUT); w = max(w, d.textlength(t, font=f)); cy += (36 if i == 0 else 28)*S
    ry = y if rule == 'above' else cy + 8*S
    d.line([(x, ry), (x + w, ry)], fill=INK, width=LW)
    ex = x if abs(ax - x) < abs(ax - (x + w)) else x + w
    d.line([(ex, ry), (ax, ay)], fill=INK, width=LW)
    d.ellipse([ax-7*S, ay-7*S, ax+7*S, ay+7*S], fill=HOT, outline=INK, width=max(2, int(2*S)))
call((422, 592), 40, 250, ['GROOVE', 'SHADE FOOTPRINT', '±0.3 · 6 DEEP'])
call((700, 600), 560, 330, ['LED PUCK, BOUGHT IN', 'Ø50 × 8 POCKET, +1 MM'])
call((1200, 560), 1290, 120, ['SHADE WALL', '1.6 VALLEY', '3.6 AT A FIN'])
call((738, 790), 330, 960, ['Ø6 CABLE HOLE', 'THROUGH TO THE UNDERSIDE'], rule='above')
call((1000, 815), 1010, 960, ['CABLE SLOT', 'EXITS SIDEWAYS,', 'SO THE BASE SITS FLAT'], rule='above')
im.save(OUT); print('ok')
