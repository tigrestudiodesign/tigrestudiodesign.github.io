"""Computational portfolio PDF, 12 landscape pages. Every number comes from the project pages. Run: python3 tools/computational_portfolio.py"""
import os, segno
from playwright.sync_api import sync_playwright
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F={f.lower():f for f in os.listdir(R+'/fonts')}
def font(*k): return next((F[f] for f in F if all(x in f for x in k) and f.endswith('woff2')),None)
qr=segno.make('https://tigrestudio.co/hire/#cd',error='m').svg_data_uri(scale=6,border=2,light='#fff')
T='<svg class="t" viewBox="0 0 24 28"><path d="M0 0H20.75A3.25 3.25 0 0 1 24 3.25V7H15.75V28H8.25V7H0Z"/></svg>'
N=12;pages=[]
import hashlib
from PIL import Image
TMP='/tmp/fwimg'; os.makedirs(TMP,exist_ok=True)
def img(p,s='',c='',w=1500):
    if 'grid-column' not in s and 'inset' not in s: w=1000
    o=f"{TMP}/{hashlib.md5((p+str(w)).encode()).hexdigest()}.jpg"
    x=Image.open(R+'/'+p).convert('RGB'); x.thumbnail((w,w*2)); x.save(o,quality=84)
    return f'<div class="i {c}" style="background-image:url(file://{o});{s}"></div>'
def pg(cls,body,url=''):
    n=len(pages)+1
    pages.append(f'<section class="p {cls}">{body}<footer><span>HENRY ORTEGA · COMPUTATIONAL PORTFOLIO</span><a href="https://tigrestudio.co/{url}">tigrestudio.co/{url.split("/")[0]} →</a><span>{n:02d} / {N}</span></footer></section>')
def nums(*a): return '<div class="n">'+''.join(f'<div><b>{x}</b><i>{y}</i></div>' for x,y in a)+'</div>'
def pd(*a): return ''.join(f'<h4>{x}</h4><p>{y}</p>' for x,y in a)

LT=sorted((f for f in os.listdir(R+'/lattice-textiles/img') if 'board' in f or 'macro' in f or 'close' in f),key=len)[0]
def hero(im,pos,k,t,d,note,ns,u): pg('d',f'''{img(im,f"position:absolute;inset:0 0 260px;background-position:{pos}")}<div class="cap"><div><h5>{k}</h5><h2>{t}</h2></div><div><p>{d}</p><small>{note}</small></div>{nums(*ns)}</div>''',u)
def wide(p,r):
    """studio backdrop extended to the sides (edge columns stretched), so nobody loses head or feet"""
    x=Image.open(R+'/'+p).convert('RGB');w,h=x.size;e=(int(h*r)-w)//2
    m=Image.new('RGB',(w+2*e,h));m.paste(x.crop((0,0,2,h)).resize((e,h)),(0,0));m.paste(x.crop((w-2,0,w,h)).resize((e,h)),(w+e,0));m.paste(x,(e,0))
    m.save(TMP+'/wide.png');return os.path.relpath(TMP+'/wide.png',R)
def side(im,pos,k,t,d,ns,note,u): pg('d',f'''{img(im,f"position:absolute;inset:0 520px 62px 0;background-position:{pos}")}<div class="side"><h5>{k}</h5><h2 class="s">{t}</h2><p>{d}</p>{nums(*ns[:2])}{nums(*ns[2:])}<small>{note}</small></div>''',u)

J=[f'node-lab/img/{v}_hero.webp' for v in ('V01','V05','V08','V09','V06','V10')]
pg('d',f'''<div class="cov"><div class="brand">{T}TIGRE STUDIO</div><div><h5>COMPUTATIONAL PORTFOLIO · DEC 2026</h5><h1>HENRY<br>ORTEGA</h1><p class="l">I turn design rules into parts people can make. Rhino, Grasshopper and Python, after 16.5 years of learning what a factory needs from a file.</p></div><small>PORTLAND, OR · OPEN TO RELOCATION<br>ORTEGATOHENRY@GMAIL.COM · 971.217.0821</small></div>
<div class="covi" style="grid-template-rows:1.5fr 1fr">{img("texture-lab/img/data_macro_dark.webp","grid-column:1/4")}{img(J[1])}{img("city-shells/img/hero_lamp_milan.webp")}{img("hilo/img/strike.webp")}</div>''')

pg('',f'''<div class="pad"><h5>WHAT I BRING TO A COMPUTATIONAL TEAM</h5><h2>RULES IN,<br>PARTS OUT.</h2><div class="c3">
<div><h5>01 · RULE</h5><h3>ONE DEFINITION</h3><p>A curve, a pressure map or a load drives the form. Move the input and the whole family of parts updates.</p></div>
<div><h5>02 · CHECK</h5><h3>NUMBERS BEFORE LOOKS</h3><p>Structure in Karamba3D, a drill set, a print nozzle, a tool head. The rule has to pass before it gets a render.</p></div>
<div><h5>03 · FILE</h5><h3>THE MAKER CAN START</h3><p>Each definition ends in a flat file, a robot path, a mold or a print. At Nike, factories built from more than 50 of my manuals.</p></div></div>
<div class="strip">{img("texture-lab/img/field_hero_dark.webp")}{img("attractor-systems/img/sel__attractor-s01.webp" if os.path.exists(R+"/attractor-systems/img/sel__attractor-s01.webp") else "img/sel__attractor-s01.webp")}{img(J[2])}{img("irbis/img/mold_core.webp")}{img("vuelta/img/v3_center_signal.webp")}{img("found-forms/img/growth.webp")}</div>
{nums(("30","STRUCTURAL ANALYSES IN NODE LAB"),("8","TEXTURE RECIPES, 86 WRITTEN STEPS"),("169","SHELLS COMPARED FOR ONE ROOF"),("16.5","YEARS AT NIKE, CONCEPT TO PRODUCTION"))}</div>''','hire/#cd')

pg('d',f'''<div style="position:absolute;inset:0 0 260px;display:grid;grid-template-columns:repeat(3,1fr);grid-template-rows:1fr 1fr;gap:4px">{"".join(img(x) for x in J)}</div><div class="cap"><div><h5>STRUCTURE · DECISION MAKING</h5><h2>NODE LAB</h2></div><div><p>Every bike frame has a hidden pressure point: the joint under the saddle. Ten designs, one rider, one pothole.</p><small>Beam model, cross-checked with shells on three joints. Not a certified frame test.</small></div>{nums(("10","JOINTS"),("3","LOAD CASES"),("30","ANALYSES"))}</div>''','node-lab')

pg('',f'''<div class="two"><div class="g" style="grid-template-rows:1fr 1fr">{img(J[0],"grid-column:1/3;background-position:50% 45%")}{img(J[1])}{img("node-lab/img/V04_hero.webp")}</div>
<div><h5>NODE LAB · RESULT</h5><h2 class="s">THE OLD LUG WON</h2>{pd(("PROBLEM","Printed titanium looks like the future. Does it do more work per gram than a 1970s steel lug?"),("DECISION","Same tubes, same supports, same loads. Only the joint changes, and stiffness per gram ranks them."),("RESULT","The 125 g brazed lug came first. It beat a printed titanium joint that weighs almost four times more."))}
{nums(("300 KG","POTHOLE LOAD"),("0 / 10","JOINTS BROKE"),("111 – 965 G","LIGHTEST TO HEAVIEST"))}<small>Five passed with room to spare and five came close to the limit.</small></div></div>''','node-lab')

hero('hilo/img/pair.webp','50% 66%','FOOTBALL BOOT · COMPUTATIONAL','HILO FB-01','A football boot whose upper is one continuous thread, laid on the last by a robot. No seams, no laces.','Digital concept. Not made or worn yet.',(("1","THREAD"),("34 M","LENGTH, SIZE 9"),("32 G","UPPER, SIZE 9")),'hilo')

pg('',f'''<div class="two r"><div><h5>HILO FB-01 · GRADING</h5><h2 class="s">GRADE THE RULE, NOT THE DRAWING</h2>{pd(("PROBLEM","A thread has one width. Stretch the size 9 drawing and the gaps run from −10 % to +12 %, so every size is a different shoe."),("DECISION","Write the upper in millimetres. The size changes the number of passes, never the spacing."))}
<table><tr><th>US SIZE</th><th>PASSES</th><th>SOLVED GAP</th><th>IF STRETCHED</th></tr><tr><td>6</td><td>90</td><td>5.97 mm</td><td>5.43 mm</td></tr><tr class="b"><td>9</td><td>99</td><td>6.00 mm</td><td>6.00 mm</td></tr><tr><td>11</td><td>105</td><td>6.01 mm</td><td>6.37 mm</td></tr><tr><td>13</td><td>111</td><td>6.02 mm</td><td>6.75 mm</td></tr></table><small>14 sizes solved. Brief and direction are mine; the Python library was built with Claude to that brief.</small></div>
<div class="g" style="grid-template-rows:1.3fr 1fr">{img("hilo/img/sizes.webp","grid-column:1/3")}{img("hilo/img/robot.webp","background-position:35% 50%")}{img("hilo/img/explode.webp","background-position:42% 50%")}</div></div>''','hilo')

pg('d',f'''<div class="pad"><h5>TEXTURE LAB · COMPUTED CMF</h5><h2 class="s">ONE CHAIN, TWO OUTPUTS</h2><div class="c3 im">
<div>{img("texture-lab/img/weave_hero_dark.webp")}<h3>KNIT ON A BOLSTER</h3><p>The yarn gets thicker toward the seam, so the surface firms up where it is sewn.</p></div>
<div>{img("texture-lab/img/field_hero_dark.webp")}<h3>FIELD LINES</h3><p>Charges placed on the part draw a quiet raised print.</p></div>
<div>{img("texture-lab/img/data_hero_dark.webp")}<h3>DATA TEXTILE</h3><p>A CSV sets the yarn colors. The lap data here is invented.</p></div></div>
<p class="foot">Eight recipes. Each one makes a render on the part and a flat file for the laser, the printer, the knit machine or the mold. Nothing cut or knitted yet.</p></div>''','texture-lab')

side('img/sel__attractor-s01.webp','50% 50%','SPEAKER · ATTRACTOR LOGIC','DISTANCE IS<br>AN INPUT','The cone needs open holes, the finger needs a solid spot. Every hole takes its size from its distance to both, then snaps to a real drill.',(("342","HOLES"),("3","DRILL SIZES"),("14","PARTS"),("120 MM","DRUM DIAMETER")),'Design concept around parts you can buy. Not built or tested.','attractor-systems')

pg('',f'''<div class="two"><div class="g" style="grid-template-rows:1.5fr 1fr">{img("city-shells/img/hero_lamp_milan.webp","grid-column:1/3;background-position:50% 50%")}{img("city-shells/img/lamps.webp")}{img("city-shells/img/lamp_tokyo.webp")}</div>
<div><h5>CITY SHELLS · OPTIMISATION</h5><h2 class="s">12 CITIES, ONE ROOF</h2>{pd(("PROBLEM","A city map is usually just printed on. Can the streets carry the roof?"),("DECISION","Let the analysis pick the shape. Karamba3D and Galapagos compared 169 shells, then 12 street plans became its ribs."),("RESULT","The lightest shell that passes uses 3.3× less concrete than a flat plate. The same model, at 1 : 25, is a lamp."))}
{nums(("169","SHELLS COMPARED"),("12","STREET PLANS"),("3.3×","LESS CONCRETE"))}<small>Analysed in software. The lamp is a concept, not built.</small></div></div>''','city-shells')

pg('d',f'''{img("soft-systems/evo/img/e8_studio_door.webp","position:absolute;inset:0 520px 62px 0;background-position:50% 50%")}<div class="side"><h5>SOFT SYSTEMS EVO · PRINTED CUSHION</h5><h2 class="s">SOFT WHERE THE ELBOW LANDS</h2><p>An armrest made of one printable lattice. A pressure map sets how thick each strut is, and the color follows the same map.</p>
{pd(("PROBLEM","As first drawn, it sank 7.95 mm under a 50 N elbow. The goal was 4 mm."),("DECISION","Scale the struts, then check a hand at the far end and a lean on the edge."))}
{nums(("4.05 MM","UNDER THE ELBOW"),("235 G","IN TPU"))}<small>Simulated in Karamba3D. Not printed or sat on yet. The door is a stand-in modeled for this picture.</small></div>''','soft-systems/evo')

H='hire/img/nk_'
pg('',f'''<div class="two"><div class="g" style="grid-template-rows:1fr 1fr">{img(H+"pad_3d.webp","grid-column:1/3")}{img(H+"link_3d.webp","grid-column:1/3")}</div>
<div><h5>NIKE · 2010 – 2026</h5><h2 class="s" style="font-size:46px">WHERE I LEARNED TO MAKE IT REAL</h2><dl>
<dt>2010</dt><dd><b>Nike iD, color and customization</b>3D models, CMF specs and tech packs, ready for the factory.</dd>
<dt>2010 – 14</dt><dd><b>Nike Air, bonding and decoration</b>Developed pad printing onto Flyknit. Nike Milestone Award, 2014.</dd>
<dt>2014 – 17</dt><dd><b>Engineering technical lead, Taichung</b>Feasibility, material trials and tooling with tier-1 factories: Flyknit, VaporMax, React and Air.</dd>
<dt>2017 – 19</dt><dd><b>Process improvement manager</b>Production tech packs for VaporMax and React. Team across the US, Korea and Taiwan.</dd>
<dt>2019 – 24</dt><dd><b>Product innovation manager</b>The link between design, materials and tooling. Powered footwear with Hyperice.</dd>
<dt>2024 – 26</dt><dd><b>Lead innovation engineer, then systems lead</b>Tooling blueprints, tolerances, material grading specs. Tuned Air manuals.</dd></dl>
<small>Pad printing and Beaverton to Taichung: CAD scenes redrawn by me, not Nike files.</small></div></div>''','nike')

pg('d end',f'''{img("pantera/img/stripes.webp","position:absolute;inset:0 0 0 45%")}<div class="pad" style="position:relative"><h1>LET’S BUILD<br><em>SOMETHING<br>REAL.</em></h1><p class="l">I’m looking for a team that needs computational design in products, materials or footwear. Portland, OR. Open to relocation.</p><p class="ct">ortegatohenry@gmail.com<br>971.217.0821<br>linkedin.com/in/henryortega</p><a class="btn" href="https://tigrestudio.co/hire/#cd">tigrestudio.co/hire</a></div><img class="qr" src="{qr}"><small class="qn">Studio work here is concept and digital study.</small>''','hire/#cd')
assert len(pages)==N
def ttf(n):
    """Inter as TrueType outlines: Chrome then embeds real fonts, sharp in every PDF viewer"""
    from fontTools.ttLib import TTFont,newTable; from fontTools.pens.cu2quPen import Cu2QuPen; from fontTools.pens.ttGlyphPen import TTGlyphPen
    o=f'{TMP}/{n}.ttf'
    if os.path.exists(o): return o
    f=TTFont(f'/usr/share/fonts/opentype/inter/{n}.otf');gs=f.getGlyphSet();order=f.getGlyphOrder();G={}
    for g in order:
        p=TTGlyphPen(gs);gs[g].draw(Cu2QuPen(p,1.0,reverse_direction=True));G[g]=p.glyph()
    f['loca']=newTable('loca');f['glyf']=t=newTable('glyf');t.glyphOrder=order;t.glyphs=G
    del f['CFF ']
    if 'VORG' in f: del f['VORG']
    t.compile(f)
    m=f['maxp'];m.tableVersion=0x00010000
    for k,v in dict(maxZones=1,maxTwilightPoints=0,maxStorage=0,maxFunctionDefs=0,maxInstructionDefs=0,maxStackElements=0,maxSizeOfInstructions=0,maxComponentElements=0,maxComponentDepth=0,maxPoints=0,maxContours=0,maxCompositePoints=0,maxCompositeContours=0).items(): setattr(m,k,v)
    f['post'].formatType=2.0;f['post'].extraNames=[];f['post'].mapping={};f['post'].glyphOrder=order;f.sfntVersion='\x00\x01\x00\x00';f.save(o);return o
css=''.join(f'@font-face{{font-family:{n};src:url(file://{ttf(l)});font-weight:{w}}}' for n,l,w in (('H','InterDisplay-ExtraBold','800'),('B','Inter-Medium','500'),('B','Inter-Bold','700 900')))+''.join(f'@font-face{{font-family:M;src:url(../fonts/JetBrainsMono-{w}.woff2);font-weight:{w}}}' for w in (400,700))+'''
@page{size:1440px 900px;margin:0}*{box-sizing:border-box;margin:0}body{font:500 20px/1.5 B;color:#141414;-webkit-print-color-adjust:exact}
.p{width:1440px;height:900px;position:relative;overflow:hidden;break-after:page;background:#F3EEE6;--mut:#55504a;--ln:#141414;--ac:#B4360A}.p:last-child{break-after:auto}.d{background:#0B0B0B;color:#F3EEE6;--mut:#b9b3a9;--ln:#F3EEE6;--ac:#FF5A1F}
.p:before{content:"";position:absolute;inset:0;background:linear-gradient(#8882 1px,transparent 1px),linear-gradient(90deg,#8882 1px,transparent 1px);background-size:36px 36px;opacity:.45}.p>*{position:relative}
.p:after{content:"";position:absolute;left:0;right:0;bottom:0;height:7px;background:linear-gradient(90deg,#34A7FF,#2b3bff 25%,#7a3cff 45%,#FF3D3D 70%,#FF9A1F)}
.i{background-size:cover;background-position:50%;min-height:0}footer{position:absolute!important;left:56px;right:56px;bottom:22px;display:flex;justify-content:space-between;font:700 11.5px M;color:var(--mut)}footer a{color:var(--ac);text-decoration:none}
h1,h2,h3{font-family:H;font-weight:800;letter-spacing:-.025em;line-height:.98}h1{font-size:98px}h2{font-size:80px}h2.s{font-size:58px}h3{font-size:25px;letter-spacing:-.01em;margin:0 0 10px;line-height:1.1}h5{font:700 13px M;color:var(--ac);letter-spacing:.06em;margin-bottom:16px}h4{font:700 13px M;color:var(--ac);letter-spacing:.06em;margin:30px 0 8px}small{display:block;font:700 13px/1.5 M;color:var(--mut);margin-top:18px}
.pad{padding:58px 56px}.c3{display:grid;grid-template-columns:repeat(3,1fr);gap:32px;margin:44px 0 34px}.c3>div{border-top:2px solid var(--ln);padding-top:16px}.im>div{border:0;padding:0}.im .i{height:430px;margin-bottom:20px}.foot{font-size:21px;max-width:900px}
.strip{display:grid;grid-template-columns:repeat(6,1fr);gap:8px;height:190px;margin-bottom:30px}
.n{display:flex;gap:30px;border-top:2px solid var(--ln);padding-top:12px;margin-top:24px}.n>div{flex:1}.n b{display:block;font:800 40px/1.1 H;letter-spacing:-.02em;white-space:nowrap}.n i{font:700 12px/1.4 M;color:var(--mut);font-style:normal;display:block;margin-top:5px}
.cov{position:absolute!important;left:0;top:0;bottom:0;width:560px;padding:56px 40px 64px 56px;display:flex;flex-direction:column;justify-content:space-between}.brand{font:800 22px H;display:flex;gap:12px;align-items:center}.t{width:22px}.t path{fill:#FF5A1F}.l{font-size:24px;line-height:1.42;margin-top:26px}.covi{position:absolute!important;left:560px;right:0;top:0;bottom:62px;display:grid;grid-template-columns:repeat(3,1fr);grid-template-rows:1.9fr 1fr;gap:6px}
.cap{position:absolute!important;left:0;right:0;bottom:0;height:260px;background:#0B0B0B;padding:30px 56px;display:grid;grid-template-columns:400px 1fr 430px;gap:44px}.cap .n{margin:0;gap:20px;align-self:start}.cap h2{font-size:64px}.cap small{margin-top:10px}
.two{display:grid;grid-template-columns:750px 1fr;gap:52px;padding:52px 56px 0;height:828px}.two.r{grid-template-columns:1fr 720px}.g{display:grid;grid-template-columns:1fr 1fr;gap:8px;height:776px}
table{width:100%;border-collapse:collapse;margin-top:14px;font-size:20px}th{font:700 12px M;color:var(--mut);text-align:left;padding:0 0 9px}td{border-top:1px solid #8886;padding:12px 0}.b td{font-weight:800}.up{margin-top:26px}
.side{position:absolute!important;right:0;top:0;bottom:0;width:520px;padding:52px 48px 0 40px;background:#0B0B0B}.side h2{margin-bottom:22px}
dl{display:grid;grid-template-columns:96px 1fr;margin-top:18px;font-size:16.5px;line-height:1.38}dt{font:700 13px/1.8 M;color:var(--mut)}dt,dd{border-top:1px solid #8886;padding:10px 0;margin:0}dd b{display:block}
.c4{display:grid;grid-template-columns:repeat(4,1fr);gap:22px 20px;margin-top:28px}.c4 .i{height:212px;margin-bottom:12px}.c4 h3{font-size:20px;margin-bottom:5px}.c4 p{font-size:16px;line-height:1.4}
.end h1{font-size:112px;margin-top:36px}.end em{font-style:normal;color:#FF5A1F}.end .l{max-width:600px}.ct{font:700 19px/1.8 M;margin:44px 0 26px}.btn{display:inline-block;background:#FF5A1F;color:#0B0B0B;font:800 24px H;padding:14px 22px;text-decoration:none}.end footer{background:#0B0B0B;left:0!important;right:0!important;bottom:7px!important;padding:14px 56px}.qr{position:absolute!important;right:56px;bottom:84px;width:190px}.qn{position:absolute!important;left:56px;bottom:84px}
'''
tmp=R+'/tools/_cd.html'; open(tmp,'w').write(f'<!doctype html><html lang="en"><meta charset=utf-8><title>Henry Ortega · Computational Portfolio</title><style>{css}</style><body>{"".join(pages)}')
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome');g=b.new_page(viewport={'width':1440,'height':900});g.goto('file://'+tmp);g.wait_for_timeout(2500)
    print('OVERFLOW',g.evaluate('''()=>[...document.querySelectorAll('.p')].flatMap((p,i)=>{const r=p.getBoundingClientRect(),f=p.querySelector('footer').getBoundingClientRect().top;return [...p.querySelectorAll('p,small,table,dl,.n,h2,h1,h3')].filter(e=>{const q=e.getBoundingClientRect();return q.bottom>f-4||q.right>r.right-20||e.scrollWidth>e.clientWidth+2}).map(e=>(i+1)+': '+e.tagName+' '+e.textContent.slice(0,40))})'''))
    g.pdf(path=R+'/downloads/Henry-Ortega-Portfolio-Computational.pdf',width='1440px',height='900px',print_background=True,tagged=True);b.close()
os.remove(tmp)
