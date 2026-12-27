"""SOFT SYSTEMS SS01-B section A-A (b156): dimension marks and a tight crop on the ortho section render (14 mm across 2000 px, centre x -18 / z 1.7 mm).
usage: python3 tools/ss01_section_dims.py IN.png OUT.webp"""
import sys
from PIL import Image, ImageDraw, ImageFont
im = Image.open(sys.argv[1]).convert('RGB'); d = ImageDraw.Draw(im); W, H = im.size; K = W/14
X = lambda x: W/2+(x+18)*K; Z = lambda z: H/2-(z-1.7)*K
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf', 66)
HOT, INK = (255, 90, 31), (11, 11, 12)
def dim(a, b, horiz, at, label, lx, ly):
    if horiz: p, q = (X(a), Z(at)), (X(b), Z(at)); t = [((X(a), Z(at)-18), (X(a), Z(at)+18)), ((X(b), Z(at)-18), (X(b), Z(at)+18))]
    else: p, q = (X(at), Z(a)), (X(at), Z(b)); t = [((X(at)-18, Z(a)), (X(at)+18, Z(a))), ((X(at)-18, Z(b)), (X(at)+18, Z(b)))]
    d.line([p, q], fill=HOT, width=8)
    for s in t: d.line(s, fill=HOT, width=8)
    bx = d.textbbox((lx, ly), label, font=F, anchor='mm'); d.rounded_rectangle((bx[0]-10, bx[1]-8, bx[2]+10, bx[3]+8), 10, fill=(242, 238, 230))
    d.text((lx, ly), label, font=F, fill=INK, anchor='mm')
# left hump inside the staple loop: x -20.6..-19, z 1.4..2.6; loop inside x -21.2..-14.8, z 0.8..3.2
dim(-21.2, -20.6, True, 2.0, '0.6', X(-20.9), Z(2.0)-62)
dim(2.6, 3.2, False, -19.8, '0.6', X(-19.8)+100, Z(2.9))
dim(0.8, 1.4, False, -19.8, '0.6', X(-19.8)+100, Z(1.1))
# right hump: x -17..-15.4
dim(-15.4, -14.8, True, 2.0, '0.6', X(-15.1), Z(2.0)-62)
im = im.crop((int(X(-24.2)), int(Z(4.9)), int(X(-11.8)), int(Z(-0.9))))  # tight crop: loop, plate edge, a margin of backdrop
im.save(sys.argv[2], 'WEBP', quality=92, method=6)
