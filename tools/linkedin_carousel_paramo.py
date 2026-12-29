"""PÁRAMO LinkedIn carousel, 10 slides 1080x1350 -> PNGs and one PDF. Usage: python3 tools/linkedin_carousel_paramo.py OUTDIR (needs http.server on 8799 at the repo root). Renders stay uncropped so the Houdini Apprentice mark is always visible."""
import sys,os
from playwright.sync_api import sync_playwright
from PIL import Image
O=sys.argv[1]; os.makedirs(O,exist_ok=True); U='http://localhost:8799/'; N=10
T='<svg viewBox="0 0 24 28"><path d="M0 0H20.75A3.25 3.25 0 0 1 24 3.25V7H15.75V28H8.25V7H0Z" fill="#FF5A1F"/></svg>'
CSS='''*{box-sizing:border-box;margin:0}body{width:1080px;height:1350px;overflow:hidden}
.s{position:relative;width:1080px;height:1350px;overflow:hidden;font-family:Inter;color:#F5F2EC;background:#1B0B2E}.s.p{background:#F1EDE5;color:#0B0B0C}.s.k{background:#0B0B0C}
.top{position:absolute;left:64px;right:64px;top:50px;display:flex;justify-content:space-between;align-items:center;z-index:3;font:700 23px/1.4 'JetBrains Mono'}.top b{display:flex;gap:14px;align-items:center;font:800 27px/1 'Inter Tight'}.top svg{height:34px}
.bar{position:absolute;left:0;right:0;bottom:0;height:14px;background:linear-gradient(90deg,#58BFE6,#0138F8 28%,#81176C 46%,#E92100 66%,#FCA000)}
h1,h2{font-family:'Inter Tight';font-weight:900;letter-spacing:-.035em;text-transform:uppercase;line-height:.9}
.im{position:absolute;left:0;width:1080px;height:607.5px;display:block}.tx{position:absolute;left:64px;right:64px}.tx p{font:500 38px/1.34 Inter}.tx h2{font-size:118px;margin-bottom:26px}
.o{color:#FF5A1F}.p .o{color:#C93A0A}.tag{position:absolute;background:#0B0B0C;color:#F5F2EC;font:900 40px/1 'Inter Tight';padding:14px 18px;text-transform:uppercase}'''
def fr(n,b,c=''): return f'<div class="s {c}"><div class=top><b>{T}TIGRE STUDIO</b><span>{n} / {N}</span></div>{b}<div class=bar></div></div>'
def im(f,y): return f'<img class=im src="{U}paramo/img/{f}.webp" style="top:{y}px">'
def w(n,f,h,x,c): return fr(n,im(f,130)+f'<div class=tx style="top:790px"><h2>{h}</h2><p>{x}</p></div>',c)
S=[
fr(1,'<div class=tx style="top:150px"><h1 style="font-size:136px">What if a city drank like <span class=o>a plant?</span></h1></div>'+im('city',640)+'<div class=tx style="top:1268px;display:flex;justify-content:space-between;font:800 32px/1 \'Inter Tight\'"><span>My first Houdini worlds</span><span>Swipe →</span></div>'),
w(2,'drop','It starts with a leaf',"I'm from Bogotá. Most of its water comes from the páramo, a cold, foggy highland. The frailejón grows there, and its hairy leaves catch the fog.",'p'),
w(3,'tower','So I made it a building','The plant keeps its dead leaves as a coat. Here that coat is the façade, and the crown on top harvests water.','k'),
w(4,'sponge','The ground holds it',"Páramo soil works like a sponge. What if foundations did the same? These three store water and hold up what's above.",'p'),
w(5,'reservoir','A flower drinks the lake','36 petals around one hole, made with the same leaf as the tower. People live in the ring.','k'),
w(6,'throat','The tunnel is alive','Bone ribs, veins of light and homes on the walls. The orange is always the water moving.','p'),
w(7,'city','The drop arrives','It stands in the middle of the city, as big as a building, and the streets light up from it.','k'),
fr(8,im('throat_steps',130)+'<div class=tx style="top:790px"><h2>Built from rules</h2><p>Skin, ribs, veins, river, homes. Every step has a colour and a note, so I can learn from it. I direct, and Claude builds the networks with me.</p></div>','p'),
fr(9,'<div class=tx style="top:140px"><h2 style="font-size:104px">One definition per world</h2></div><div style="position:absolute;left:64px;right:64px;top:380px;height:900px;overflow:hidden;border-radius:0 48px 0 0"><img src="%sparamo/img/throat_def.webp" style="width:100%%;display:block"></div>'%U,'k'),
fr(10,im('parts',130)+'<div class=tx style="top:790px"><h2>Your turn</h2><p>Eight pieces, six worlds, one drop of water.<br><b>What would you add to a city that saves its water?</b></p></div><div class=tx style="top:1190px;font:800 40px/1 \'Inter Tight\';color:#FF5A1F">tigrestudio.co/paramo</div><div class=tx style="top:1262px;font:500 21px/1.3 Inter;opacity:.85">Personal study in Houdini Apprentice. The water route is real, the buildings aren\'t.</div>','')]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome'); g=b.new_page(viewport=dict(width=1080,height=1350),device_scale_factor=1.5); g.goto(U+'404.html'); I=[]
    for i,s in enumerate(S,1):
        g.set_content(f'<!doctype html><meta charset=utf-8><link rel=stylesheet href="{U}ts/ts-fonts.css"><style>{CSS}</style>{s}'); g.wait_for_timeout(600); g.evaluate('document.fonts.ready'); f=f'{O}/{i:02d}.png'; g.screenshot(path=f); I.append(Image.open(f).convert('RGB'))
        print(i,g.evaluate("[...document.querySelectorAll('.tx')].map(e=>Math.round(e.getBoundingClientRect().bottom))"),g.evaluate("[...document.images].filter(i=>!i.naturalWidth).map(i=>i.src)"))
    b.close()
I[0].save(f'{O}/PARAMO-LinkedIn-Carousel.pdf',save_all=True,append_images=I[1:],quality=88,resolution=150)
W=Image.new('RGB',(5*500,1240),'#888')
for i,a in enumerate(I): W.paste(a.resize((490,612)),((i%5)*500,(i//5)*622))
W.save(f'{O}/sheet.png')
