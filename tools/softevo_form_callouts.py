import sys
from PIL import Image, ImageDraw, ImageFont
im=Image.open(sys.argv[1]).convert('RGB'); d=ImageDraw.Draw(im)
F='/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'
try: f=ImageFont.truetype(F,44)
except: f=ImageFont.load_default()
P=eval(sys.argv[3])  # [(n,(tx,ty),(cx,cy)),...]
for n,(tx,ty),(cx,cy) in P:
    d.line([(tx,ty),(cx,cy)],fill=(11,11,12),width=7); d.line([(tx,ty),(cx,cy)],fill=(242,238,230),width=3)
    d.ellipse([tx-11,ty-11,tx+11,ty+11],outline=(242,238,230),width=3,fill=(255,90,31))
    r=36; d.ellipse([cx-r,cy-r,cx+r,cy+r],fill=(11,11,12),outline=(242,238,230),width=4)
    d.text((cx,cy),str(n),font=f,fill=(255,90,31),anchor='mm')
im.save(sys.argv[2],'WEBP',quality=93,method=6)
