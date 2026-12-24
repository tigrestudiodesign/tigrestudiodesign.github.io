"""Share card for tigrestudio.co/hire: one designer, more than shoes. python3 tools/og_range.py -> hire/img/og-range.jpg"""
import base64, io; from pathlib import Path; from PIL import Image; from playwright.sync_api import sync_playwright
R = Path(__file__).resolve().parents[1]
def im(p, w=900): i = Image.open(R/p).convert('RGB'); i.thumbnail((w, w*2)); b = io.BytesIO(); i.save(b, 'JPEG', quality=92); return 'data:image/jpeg;base64,'+base64.b64encode(b.getvalue()).decode()
H = f'''<style>*{{margin:0;box-sizing:border-box}}body{{width:1200px;height:630px;background:#0B0B0C;color:#F2EEE6;font-family:Inter;position:relative;overflow:hidden}}
.g{{position:absolute;inset:0;background:linear-gradient(#ffffff0d 1px,transparent 1px) 0 0/40px 40px,linear-gradient(90deg,#ffffff0d 1px,transparent 1px) 0 0/40px 40px}}
.l{{position:absolute;left:52px;top:50px;width:540px}}.m{{font:600 19px 'JetBrains Mono';letter-spacing:.06em;color:#FF6A32}}h1{{font:900 86px/.9 Inter;letter-spacing:-.045em;margin:22px 0 24px}}h2{{font:800 37px/1.02 Inter;letter-spacing:-.025em;color:#FF6A32}}p{{font:500 25px/1.32 Inter;margin-top:22px;width:500px}}.b{{position:absolute;left:52px;bottom:42px;font:600 20px 'JetBrains Mono'}}
.i{{position:absolute;right:0;top:0;width:560px;height:620px;display:grid;grid-template:1fr 1fr/1fr 1fr;gap:6px;background:#0B0B0C}}.i div{{background-size:cover;background-position:center}}.s{{position:absolute;left:0;bottom:0;height:10px;width:100%;background:linear-gradient(90deg,#5FC3E8,#1F3BFF 28%,#8A1C7C 48%,#E3260B 68%,#FF9A1F)}}</style>
<div class=g></div><div class=l><div class=m>PORTFOLIO · 2026</div><h1>HENRY<br>ORTEGA</h1><h2>MULTIDISCIPLINARY<br>DESIGNER</h2><p>Footwear, soft goods, CMF and product. 16.5 years at Nike, concept to factory.</p></div><div class=b>TIGRESTUDIO.CO/HIRE</div>
<div class=i>{''.join(f'<div style="background-image:url({im(p)});{x}"></div>' for p, x in (('hire/img/irbis_hero.webp', ''), ('hire/img/md_evo.webp', ''), ('hire/img/tg01.webp', 'background-position:100% 50%'), ('hire/img/md_rt01.webp', '')))}</div><div class=s></div>'''
with sync_playwright() as p:
    b = p.chromium.launch(); g = b.new_page(viewport={'width': 1200, 'height': 630}); g.set_content(H); g.wait_for_timeout(500); g.screenshot(path='/tmp/og.png'); Image.open('/tmp/og.png').convert('RGB').save(R/'hire/img/og-range.jpg', quality=90)
