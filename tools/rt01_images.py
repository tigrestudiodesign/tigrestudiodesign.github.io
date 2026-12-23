"""Turns the finished RT-01 renders into page images and writes the callout anchors. usage: python3 tools/rt01_images.py <render_dir> [prefix]"""
import sys, json, os, re
from PIL import Image
S = sys.argv[1]; F = sys.argv[2] if len(sys.argv) > 2 else 'f_'; O = 'rt-01/img/'
W = dict(hero=2000, back=1800, macro=1800, open=1800, exploded=1800, night=1800, trio=2000, plates=2000)
for n, w in W.items():
    p = f'{S}/{F}{n}.png'
    if not os.path.exists(p): print('missing', n); continue
    im = Image.open(p).convert('RGB')
    if n == 'exploded': im = im.crop((0, 0, im.width, round(im.height*.9)))
    im.resize((w, round(im.height*w/im.width)), Image.LANCZOS).save(O+n+'.webp', quality=86, method=6)
    if n == 'hero': im.resize((1200, 750), Image.LANCZOS).crop((0, 50, 1200, 680)).save(O+'og.jpg', quality=88); im.resize((1800, 1125), Image.LANCZOS).crop((0, 56, 1800, 1069)).save('img/sel__rt-01.webp', quality=86, method=6)
a = f'{S}/{F}exploded.png.json'
if os.path.exists(a):
    t = open('rt-01/rt01.js').read(); open('rt-01/rt01.js', 'w').write(re.sub(r'/\*PINS\*/.*?/\*END\*/', lambda m: '/*PINS*/'+json.dumps(json.load(open(a)), separators=(',', ':'))+'/*END*/', t, flags=re.S))
print(sum(os.path.getsize(O+f) for f in os.listdir(O))//1024, 'KB')
