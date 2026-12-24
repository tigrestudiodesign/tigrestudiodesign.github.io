"""1200 x 630 JPG share cards for the case pages (LinkedIn and email do not reliably show .webp).
Run: python3 tools/share_cards.py   writes <folder>/img/og-card.jpg from images already on the site."""
import os,sys
from playwright.sync_api import sync_playwright
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C={ # folder: (image, focus, title, line)
'irbis':('irbis/img/hero.webp','55% 50%','IRBIS<br>TR-01','A trainer, from the pattern to the mold that textures it'),
'jv-pattern-study':('jv-pattern-study/img/jv-tr01-cw-ember.webp','60% 50%','JV PATTERN STUDY','Three uppers, from the last to graded cut parts'),
'attractor-systems':('img/sel__attractor-s01.webp','50% 50%','S-01 SPEAKER','A grille sized by distance, drilled with three bits'),
'soft-systems':('soft-systems/img/ss01-b_mesh_drape.webp','60% 50%','SOFT SYSTEMS','Nine printable materials, one set of rules'),
'soft-systems/evo':('soft-systems/evo/img/e8_studio_door.webp','60% 50%','SOFT SYSTEMS EVO','An EV armrest shaped by the load of an elbow'),
'cabina-01':('cabina-01/img/signal_driver.webp','50% 50%','CABINA 01','An EV cockpit dressed in eight computed materials'),
'texture-lab':('texture-lab/img/weave_hero_dark.webp','60% 50%','TEXTURE LAB','Eight recipes, each a render and a production file'),
'lattice-textiles':('img/sel__lattice-textiles.webp','60% 50%','LATTICE TEXTILES','Eight computed materials in three colourways'),
'found-forms':('img/sel__found-forms.webp','60% 50%','FOUND FORMS','Eight objects the solver shaped and CMF finished'),
'pinta-01':('img/sel__pinta-01.webp','50% 50%','LA PINTA','A Colombian look, from the pattern to 3D'),
'jk-harrington':('img/sel__jk-harrington.webp','50% 50%','JK-02 HARRINGTON','A men’s jacket, from body measurements to 3D'),
'nike':('hire/img/nk_pad_3d.webp','60% 50%','NIKE, 2010 – 2026','Henry Ortega: 16.5 years from concept to factory floor'),
}
H='''<meta charset=utf-8><link rel=stylesheet href="file://%s/ts/ts-fonts.css"><style>*{box-sizing:border-box;margin:0}body{width:1200px;height:630px;position:relative;background:#0B0B0C;overflow:hidden;font-family:Inter,sans-serif}img{position:absolute;inset:0;width:100%%;height:500px;object-fit:cover;object-position:%s}.b{position:absolute;left:0;right:0;bottom:0;height:160px;background:#0B0B0C;color:#F2EEE6;padding:24px 40px;display:grid;grid-template-columns:1fr auto;gap:30px;align-items:center;border-top:8px solid #FF5A1F}h1{font-weight:900;font-size:58px;line-height:1;letter-spacing:-.035em;white-space:nowrap}p{font-size:25px;font-weight:500;line-height:1.25;margin-top:10px;color:#D8D3CA;white-space:nowrap}.r{text-align:right;font:700 20px/1.4 "JetBrains Mono",monospace}svg{width:44px;height:52px;fill:#FF5A1F}</style><img src="file://%s"><div class=b><div><h1>%s</h1><p>%s</p></div><div class=r><svg viewBox="0 0 24 28"><path d="M0 0H20.75A3.25 3.25 0 0 1 24 3.25V7H15.75V28H8.25V7H0Z"/></svg><br>HENRY ORTEGA</div></div>'''
SIDE={'irbis','jk-harrington','attractor-systems'} # tall subjects: text plate on the left, picture on the right
HS=H.replace('img{position:absolute;inset:0;width:100%%;height:500px','img{position:absolute;left:400px;top:0;width:800px;height:630px').replace('left:0;right:0;bottom:0;height:160px','left:0;top:0;bottom:0;width:400px').replace('grid-template-columns:1fr auto','grid-template-rows:1fr auto').replace('border-top:8px','border-right:8px').replace('font-size:58px','font-size:50px').replace('white-space:nowrap','').replace('.r{text-align:right','.r{text-align:left')
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None)
    for k,(im,fo,t,l) in C.items():
        if len(sys.argv)>1 and k not in sys.argv[1:]: continue
        g=b.new_page(viewport={'width':1200,'height':630});open('/tmp/og.html','w').write((HS if k in SIDE else H)%(R,fo,os.path.join(R,im),t,l));g.goto('file:///tmp/og.html');g.wait_for_timeout(500)
        if k=='irbis': # whole shoe in view: the picture fits, a blurred copy fills above and below
            g.evaluate("()=>{const i=document.querySelector('img'),c=i.cloneNode();c.style.cssText='filter:blur(40px);transform:scale(1.2)';i.before(c);const w=document.createElement('div');i.style.cssText='object-fit:contain;-webkit-mask:linear-gradient(transparent 15%,#000 26%,#000 78%,transparent 86%)'}");g.wait_for_timeout(300)
        os.makedirs(f'{R}/{k}/img',exist_ok=True);g.screenshot(path=f'{R}/{k}/img/og-card.jpg',type='jpeg',quality=86);g.close()
