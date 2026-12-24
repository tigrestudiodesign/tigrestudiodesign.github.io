"""LinkedIn carousel, 11 slides 1080x1350 -> PNGs and one PDF. Usage: python3 tools/linkedin_carousel_multidisciplinary.py OUTDIR  (needs http.server on 8799 at the repo root)"""
import sys,os
from playwright.sync_api import sync_playwright
from PIL import Image
import segno
from pypdf import PdfReader,PdfWriter
from pypdf.annotations import Link
LK={1:'',3:'irbis/',4:'pantera/',5:'tg-01/',6:'soft-systems/evo/',7:'cabina-01/',8:'rt-01/',9:'attractor-systems/',10:'full/#arepa-ai',11:'hire/'}
QR=segno.make('https://tigrestudio.co/hire/',error='m').svg_data_uri(scale=10,border=3,dark='#0B0B0C',light='#FFFFFF')
O=sys.argv[1]; os.makedirs(O,exist_ok=True); U='http://localhost:8799/'
T='<svg viewBox="0 0 24 28"><path d="M0 0H20.75A3.25 3.25 0 0 1 24 3.25V7H15.75V28H8.25V7H0Z" fill="#FF5A1F"/></svg>'
CSS='''*{box-sizing:border-box;margin:0}body{width:1080px;height:1350px;overflow:hidden;background:#0B0B0C}
.s{position:relative;width:1080px;height:1350px;overflow:hidden;font-family:Inter;color:#F5F2EC;background:#0B0B0C}.s.p{background:#F1EDE5;color:#0B0B0C}
.g{position:absolute;inset:0;background-image:linear-gradient(rgba(128,128,128,.16) 1px,transparent 1px),linear-gradient(90deg,rgba(128,128,128,.16) 1px,transparent 1px);background-size:54px 54px}
.m{font:700 23px/1.4 'JetBrains Mono';letter-spacing:.05em;text-transform:uppercase}.o{color:#FF5A1F}.p .o{color:#C93A0A}
.top{position:absolute;left:64px;right:64px;top:50px;display:flex;justify-content:space-between;align-items:center;z-index:3}.top b{display:flex;gap:14px;align-items:center;font:800 27px/1 'Inter Tight'}.top svg{height:34px}
.bar{position:absolute;left:0;right:0;bottom:0;height:14px;background:linear-gradient(90deg,#58BFE6,#0138F8 28%,#81176C 46%,#E92100 66%,#FCA000)}
h1,h2{font-family:'Inter Tight';font-weight:900;letter-spacing:-.035em;text-transform:uppercase;line-height:.9}
.im{position:absolute;left:0;top:124px;width:1080px;height:648px;object-fit:cover}
.tx{position:absolute;left:64px;top:812px;width:610px}.tx h2{font-size:84px;margin:14px 0 20px}.tx p{font:500 33px/1.34 Inter}
.in{position:absolute;right:64px;top:826px;width:300px;height:300px;object-fit:cover;border-radius:0 40px 0 0}
.u{position:absolute;left:64px;bottom:34px;font:800 31px/1 'Inter Tight';color:#FF5A1F}.p .u{color:#C93A0A}.f{position:absolute;left:64px;right:64px;bottom:88px;display:flex;border-top:2px solid currentColor;padding-top:16px}.f div{flex:1}.f b{display:block;font:900 58px/1 'Inter Tight';letter-spacing:-.02em}.f span{font:700 24px/1.4 'JetBrains Mono';text-transform:uppercase;letter-spacing:.02em}'''
def fr(n,body,p=''): return f'<div class="s {p}"><div class=g></div><div class=top><b>{T}HENRY ORTEGA</b><span class=m>{n:02d} / 11</span></div>{body}<div class=bar></div></div>'
def pj(n,img,ins,k,t,d,F,p='',pos='50% 50%',ip='50% 50%'):
    return fr(n,f'<img class=im src="{U}{img}" style="object-position:{pos}"><div class=tx><div class="m o">{k}</div><h2>{t}</h2><p>{d}</p></div><img class=in src="{U}{ins}" style="object-position:{ip}"><div class=f>{"".join(f"<div><b>{a}</b><span>{b}</span></div>" for a,b in F)}</div><div class=u>tigrestudio.co/{LK[n].split("#")[0].rstrip("/")} →</div>',p)
S=[
fr(1,f'''<img src="{U}irbis/img/hero.webp" style="position:absolute;left:0;top:124px;width:1080px;height:560px;object-fit:cover;object-position:60% 60%"><div style="position:absolute;left:0;top:692px;width:1080px;display:grid;grid-template-columns:repeat(4,1fr);gap:8px">{"".join(f'<img src="{U}{a}" style="width:100%;height:210px;object-fit:cover;object-position:{b}">' for a,b in (("soft-systems/evo/img/e8_studio_door.webp","30% 100%"),("tg-01/img/colourways.webp","50% 6%"),("rt-01/img/back.webp","50% 50%"),("img/ar__3d_arepito.webp","50% 50%")))}</div><div style="position:absolute;left:64px;top:944px;right:64px"><h1 style="font-size:100px;white-space:nowrap">One designer.<br><span class=o>More than shoes.</span></h1><p style="font:500 36px/1.35 Inter;margin-top:30px">16.5 years in footwear at Nike.<br>Here is what that taught me to design.</p></div><div class=u style="bottom:44px">tigrestudio.co</div><div class=m style="position:absolute;right:64px;bottom:44px">Swipe →</div>'''),
fr(2,'''<div style="position:absolute;left:64px;right:64px;top:210px"><div class="m o">Nike · 2010 – 2026</div><h2 style="font-size:132px;margin:20px 0 34px">First,<br>the factory.</h2><p style="font:500 38px/1.38 Inter;max-width:900px">I took new footwear ideas from concept to production, and wrote the documents factories build from.</p></div><div style="position:absolute;left:64px;right:64px;top:760px">'''+''.join(f'<div style="display:grid;grid-template-columns:330px 1fr;align-items:center;border-top:2px solid #0B0B0C;padding:22px 0"><b style="font:900 104px/1 \'Inter Tight\';letter-spacing:-.04em">{a}</b><span style="font:600 33px/1.3 Inter">{b}</span></div>' for a,b in (('16.5','years at Nike, concept to production'),('~3','years living in Taichung, on the floor with tier-1 factories'),('50+','tech manuals factories build from')))+'</div>','p'),
pj(3,'irbis/img/cw_ember.webp','irbis/img/mold_core.webp','Footwear · pattern + tooling','IRBIS TR-01','A trainer from the last to the mold. The pattern, the texture and the tooling come from one model.',[('7','cut parts'),('7','emboss plates'),('3','part mold')],'p','60% 50%'),
pj(4,'pantera/img/boot_away.webp','pantera/img/boot_tread.webp','Footwear · pattern engineering','PANTERA','A basketball boot patterned on a 3D last, then checked the way a factory would check it.',[('11','pattern parts'),('19/19','checks pass'),('0.4 %','max girth gap')],'','50% 50%','32% 50%'),
pj(5,'tg-01/img/layers.webp','tg-01/img/colourways.webp','Robotics · soft goods','TG-01 UPPER','A home robot with a skin built like a shoe upper: knit, overlays, counters and laces.',[('7','layers'),('172','parts'),('3','colorways')],'p','50% 22%','50% 8%'),
pj(6,'soft-systems/evo/img/e8_studio_door.webp','soft-systems/evo/img/e8_studio_family.webp','Car interior · CMF','SOFT EVO','A printable armrest. One pressure map sets how firm it is and what color it is.',[('11,222','struts'),('3','load cases'),('3','colorways')],'','20% 100%','62% 50%'),
pj(7,'cabina-01/img/signal_seats.webp','cabina-01/img/c_seat_signal.webp','Car interior · CMF','CABINA 01','A concept EV cabin dressed in materials I design with code: knit, perforation and print.',[('3','colorways'),('8','materials'),('1','cabin')],'p'),
pj(8,'rt-01/img/hero.webp','rt-01/img/exploded.webp','Product · electronics','RT-01','A Bluetooth speaker with a face. Modeled inside and out, down to the screws.',[('119','parts'),('7','print plates'),('3','colorways')],'','50% 45%'),
pj(9,'attractor-systems/img/s01_hero_l.webp','attractor-systems/img/s01_explode.webp','Product · computational','S-01 SPEAKER','The grille is a rule: holes open over the driver and close around the knob.',[('342','holes'),('3','drill sizes'),('14','parts')],'p','50% 50%','50% 30%'),
pj(10,'img/ar__still_hero.webp','img/ts__ex_mark.webp','Graphic design · brand','BRANDS TOO','I started as a graphic designer. Arepa.AI and Tigre Studio: name, mark, packaging, 3D.',[('2','full brands'),('30','page brand book'),('1','very happy arepa')],'','50% 60%','50% 50%'),
fr(11,f'''<img src="{U}pantera/img/stripes.webp" style="position:absolute;right:0;top:0;width:1080px;height:760px;object-fit:cover;opacity:.95"><div style="position:absolute;left:64px;right:64px;top:430px"><h1 style="font-size:150px">Looking<br>for my<br><span class=o>next team.</span></h1></div><div style="position:absolute;left:64px;width:560px;top:905px"><p style="font:600 36px/1.36 Inter">Footwear, soft goods, CMF and product design.<br>Portland, OR.<br>Open to relocation.</p><div style="display:inline-block;margin-top:30px;background:#FF5A1F;color:#0B0B0C;padding:22px 28px;font:800 40px/1 'Inter Tight'">tigrestudio.co/hire</div></div><img src="{QR}" style="position:absolute;right:64px;top:900px;width:330px;height:330px;border-radius:0 40px 0 0"><div class=m style="position:absolute;left:64px;right:64px;bottom:44px;font-size:22px;opacity:.85;text-transform:none;letter-spacing:0">Slides 3–10 are studio concepts and digital studies, not client work.</div>''')]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome'); g=b.new_page(viewport=dict(width=1080,height=1350),device_scale_factor=1.5)
    g.goto(U+'404.html'); I=[]
    for i,s in enumerate(S,1):
        g.set_content(f'<!doctype html><meta charset=utf-8><link rel=stylesheet href="{U}ts/ts-fonts.css"><style>{CSS}</style>{s}'); g.wait_for_timeout(500); g.evaluate('document.fonts.ready')
        f=f'{O}/{i:02d}.png'; g.screenshot(path=f); I.append(Image.open(f).convert('RGB'))
        print(i,g.evaluate("[...document.querySelectorAll('.tx')].map(e=>e.getBoundingClientRect().bottom)"),[x for x in g.evaluate("[...document.images].filter(i=>!i.naturalWidth).map(i=>i.src)")])
    b.close()
I[0].save(f'{O}/HENRY-ORTEGA-ONE-DESIGNER-MORE-THAN-SHOES.pdf',save_all=True,append_images=I[1:],quality=82,resolution=150)
F=f'{O}/HENRY-ORTEGA-ONE-DESIGNER-MORE-THAN-SHOES.pdf'; R=PdfReader(F); w=PdfWriter(clone_from=R)
for n,u in LK.items():
    H=float(w.pages[n-1].mediabox.height); q=float(w.pages[n-1].mediabox.width); w.add_annotation(n-1,Link(rect=(0,0,q,H if n in(1,11) else H*.09),url='https://tigrestudio.co/'+u))
w.write(F)
W=Image.new('RGB',(6*360,900),'#888')
for i,a in enumerate(I): W.paste(a.resize((350,437)),((i%6)*360,(i//6)*450))
W.save(f'{O}/sheet.png')
