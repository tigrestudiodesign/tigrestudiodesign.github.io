"""Footwear portfolio PDF, 14 landscape pages. Every number comes from the project pages. Run: python3 tools/footwear_portfolio.py"""
import os, segno
from playwright.sync_api import sync_playwright
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F={f.lower():f for f in os.listdir(R+'/fonts')}
def font(*k): return next((F[f] for f in F if all(x in f for x in k) and f.endswith('woff2')),None)
qr=segno.make('https://tigrestudio.co/hire/#fw',error='m').svg_data_uri(scale=6,border=2,light='#fff')
T='<svg class="t" viewBox="0 0 24 28"><path d="M0 0H20.75A3.25 3.25 0 0 1 24 3.25V7H15.75V28H8.25V7H0Z"/></svg>'
N=14;pages=[]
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
    pages.append(f'<section class="p {cls}">{body}<footer><span>HENRY ORTEGA · FOOTWEAR PORTFOLIO</span><a href="https://tigrestudio.co/{url}">tigrestudio.co/{url.split("/")[0]} →</a><span>{n:02d} / {N}</span></footer></section>')
def nums(*a): return '<div class="n">'+''.join(f'<div><b>{x}</b><i>{y}</i></div>' for x,y in a)+'</div>'
def pd(*a): return ''.join(f'<h4>{x}</h4><p>{y}</p>' for x,y in a)

pg('d',f'''<div class="cov"><div class="brand">{T}TIGRE STUDIO</div><div><h5>FOOTWEAR PORTFOLIO · DEC 2026</h5><h1>HENRY<br>ORTEGA</h1><p class="l">I develop footwear from the last to the mold. 16.5 years at Nike, nearly three of them with factories in Taichung.</p></div><small>PORTLAND, OR · OPEN TO RELOCATION<br>ORTEGATOHENRY@GMAIL.COM · 971.217.0821</small></div>
<div class="covi">{img("irbis/img/hero.webp","grid-column:1/4")}{img("irbis/img/mold_core.webp")}{img("jv-pattern-study/img/jv-tr01-cutkit.webp","background-size:190%;background-position:18% 12%")}{img("hilo/img/robot.webp","background-position:35% 50%")}</div>''')

pg('',f'''<div class="pad"><h5>WHAT I BRING TO A FOOTWEAR TEAM</h5><h2>FROM THE LAST<br>TO THE FACTORY.</h2><div class="c3">
<div><h5>01 · PATTERN</h5><h3>IT FITS THE LAST</h3><p>I flatten the last, draft the standard, cut every part with its allowances and wrap it back on to measure the fit.</p></div>
<div><h5>02 · TOOLING</h5><h3>THE TOOL CAN MAKE IT</h3><p>I design texture on the flat pattern and check it in the mold, so what gets drawn is what gets pressed.</p></div>
<div><h5>03 · HAND-OFF</h5><h3>THE FACTORY CAN START</h3><p>Tech packs, graded sizes and technical manuals. Factories built from more than 50 of my manuals at Nike.</p></div></div>
<div class="strip">{img("irbis/img/upper_on_last.webp")}{img("irbis/img/plate_vamp.webp")}{img("irbis/img/sole_side.webp")}{img("pantera/img/boot_collar.webp")}{img("hilo/img/strike.webp")}{img("irbis/img/tread.webp")}</div>
{nums(("16.5","YEARS AT NIKE, CONCEPT TO PRODUCTION"),("~3","YEARS WITH FACTORIES IN TAICHUNG"),("50+","TECH MANUALS FACTORIES BUILD FROM"),("EN / ES","FLUENT, PLUS BASIC FRENCH"))}</div>''')

def hero(im,pos,k,t,d,note,ns,u): pg('d',f'''{img(im,f"position:absolute;inset:0 0 260px;background-position:{pos}")}<div class="cap"><div><h5>{k}</h5><h2>{t}</h2></div><div><p>{d}</p><small>{note}</small></div>{nums(*ns)}</div>''',u)
hero('irbis/img/shoe_medial.webp','50% 62%','TRAINER · PATTERN + TOOLING','IRBIS TR-01','One trainer, taken from the last to the tool that presses its texture. The snow leopard coat is the hero material.','Digital study: renders, CAD and PDFs. Not a physical sample.',(("7","PARTS AT 1:1"),("7","EMBOSS PLATES"),("1","MOLD, 3 PARTS")),'irbis')

pg('',f'''<div class="two"><div class="g" style="grid-template-rows:1.55fr 1fr">{img("irbis/img/mold.webp","grid-column:1/3")}{img("irbis/img/undercut.webp")}{img("irbis/img/plates.webp")}</div>
<div><h5>IRBIS TR-01 · TEXTURE TO TOOL</h5><h2 class="s">THE MOLD HAS TO REACH IT</h2>{pd(("PROBLEM","My first two-part mold could not reach 34 % of the forefoot texture. It sat in undercut."),("DECISION","Add a top core. Draw the texture on each flat part and stop it 1.2 mm inside every stitch line."))}
<h4>RESULT</h4><table><tr><th>FOREFOOT TEXTURE</th><th>IN UNDERCUT</th></tr><tr><td>Two-part mold</td><td>34 %</td></tr><tr class="b"><td>With the top core</td><td>13 %</td></tr></table><small>Red shows undercut, green shows what the tool can release.</small></div></div>''','irbis')

pg('d',f'''<div class="pad"><h5>IRBIS TR-01 · COLOR LOGIC</h5><h2 class="s">ONE TOOL, THREE SHOES</h2><div class="c3 im">
<div>{img("irbis/img/hero.webp","background-position:52% 50%")}<h3>SNOW</h3><p>Dark rosettes on a light coat. Orange marks the eyestay.</p></div>
<div>{img("irbis/img/cw_ember.webp","background-position:52% 50%")}<h3>EMBER</h3><p>The coat turns orange. Brass eyelets, bone laces.</p></div>
<div>{img("irbis/img/cw_night.webp","background-position:52% 50%")}<h3>NIGHT</h3><p>The rosettes become the accent on a near-black coat.</p></div></div>
<p class="foot">The rosette dye goes down in the same press stroke as the emboss, so color and texture always line up.</p></div>''','irbis')

hero('hilo/img/pair.webp','50% 66%','FOOTBALL BOOT · COMPUTATIONAL','HILO FB-01','A football boot whose upper is one continuous thread, laid on the last by a robot. No seams, no laces.','Digital concept. Not made or worn yet.',(("1","THREAD"),("33 M","LENGTH, SIZE 9"),("31 G","UPPER, SIZE 9")),'hilo')

pg('',f'''<div class="two r"><div><h5>HILO FB-01 · GRADING</h5><h2 class="s">GRADE THE RULE, NOT THE DRAWING</h2>{pd(("PROBLEM","A thread has one width. Stretch the size 9 drawing and the gaps run from −9 % to +12 %, so every size is a different shoe."),("DECISION","Write the upper in millimetres. The size changes the number of passes, never the spacing."))}
<table><tr><th>US SIZE</th><th>PASSES</th><th>SOLVED GAP</th><th>IF STRETCHED</th></tr><tr><td>6</td><td>94</td><td>5.99 mm</td><td>5.47 mm</td></tr><tr class="b"><td>9</td><td>103</td><td>6.03 mm</td><td>6.03 mm</td></tr><tr><td>11</td><td>110</td><td>5.97 mm</td><td>6.38 mm</td></tr><tr><td>13</td><td>116</td><td>5.97 mm</td><td>6.73 mm</td></tr></table><small>14 sizes solved. Brief and direction are mine; the Python library was built with Claude to that brief.</small></div>
<div class="g" style="grid-template-rows:1.3fr 1fr">{img("hilo/img/sizes.webp","grid-column:1/3")}{img("hilo/img/robot.webp","background-position:35% 50%")}{img("hilo/img/explode.webp","background-position:42% 50%")}</div></div>''','hilo')

hero('pantera/img/boot_pair.webp','50% 58%','BASKETBALL BOOT · PATTERN ENGINEERING','PANTERA','A high-top drafted by the book: Frank Jones’s basketball standard, run on a 3D last without dropping a rule.','Digital study. Nothing sewn or wear-tested yet.',(("11","PARTS AT SIZE"),("17","STEPS, ONE STANDARD"),("2","COLORWAYS")),'pantera')

pg('',f'''<div class="two"><div class="g" style="grid-template-rows:1.7fr 1fr">{img("pantera/img/boot_exploded.webp","grid-column:1/3;background-size:contain;background-repeat:no-repeat;background-color:#8b919b")}{img("pantera/img/boot_fore.webp")}{img("pantera/img/boot_tread.webp")}</div>
<div><h5>PANTERA · FIT</h5><h2 class="s">FIT, MEASURED</h2>{pd(("PROBLEM","A pattern starts as tape on a last. Whether the flat parts still fit is usually judged by eye."),("DECISION","Wrap the flat pattern back onto the last and measure it against the book."))}
{nums(("19 / 19","BOOK MEASUREMENTS IN TOLERANCE"),("0.4 %","GIRTH VS THE LAST"),("0","SHARP CORNERS LEFT, FROM 89"))}<p class="up">It ships as a tech pack, Rhino and DXF files, and a paper kit you can cut and tape to test.</p></div></div>''','pantera')

pg('d',f'''{img("jv-pattern-study/img/jv-tr01-cutkit.webp","position:absolute;inset:0 520px 62px 0;background-position:22% 40%;background-size:auto 108%")}<div class="side"><h5>CUT PARTS · RHINO 9 + JEVERO</h5><h2 class="s">THREE UPPERS, ONE METHOD</h2><p>A trainer, a basketball boot and a soccer boot in men’s 9. Each goes from a flattened last to numbered, graded cut parts.</p>
{pd(("PROBLEM","A sharp point frays, lifts and leaves a gap where seams meet. The first outlines had 203."),("DECISION","Round every corner for the knife, with 8 mm underlays and notches on every part."))}
{nums(("44","CUT PARTS"),("203 → 0","SHARP CORNERS"))}{nums(("13","SHEETS IN EACH TECH PACK"),("M + W","FULL SIZE RUNS"))}<small>Shown: the trainer’s 15 parts. Not cut yet.</small></div>''','jv-pattern-study')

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

pg('d',f'''<div class="two"><div class="g" style="grid-template-rows:1.7fr 1fr">{img(H+"hyperboot.webp","grid-column:1/3")}{img(H+"hyperslide.webp")}{img(H+"amplify.webp")}</div>
<div><h5>NIKE × HYPERICE · 2019 – 2025</h5><h2 class="s">ELECTRONICS INSIDE SOFT GOODS</h2>{pd(("PROBLEM","Batteries, heaters, air bladders and Bluetooth, inside a product that bends, gets wet and gets stepped on."),("HYPERBOOT","Electronics integration specs: power routing, insole battery units, and the air-to-heat connections inside the shoe."),("AIR ZOOM HYPERSLIDE","Specs for the removable magnetic pod, its controls and the Bluetooth module."),("PROJECT AMPLIFY","Early tooling and hardware development, and upper solutions with the footwear team."))}<small>Nike press images, © Nike, Inc.</small></div></div>''','nike')

G=[("tuned","TUNED AIR","Technical manuals and tech packs for two of the first programs."),("alphafly","ALPHAFLY 4","Upper design and documentation to bring Atomknit inline, with factories in Korea."),("am95000","AIR MAX 95000","Tech packs to move 3D-printing methods inline."),("mind","MIND 001 + 002","Tech packs for metal printing and a sensory bottom unit."),("pegasus","PEGASUS PREMIUM","Tech manual for the sculpted Air Zoom unit."),("liquidmax","AIR LIQUID MAX","Upper design and documentation for a new shaping material and knit yarn."),("picklejus","ACG TRAIL RUNNER","Upper yarn development and tech packs with the traction team."),("motiva","MOTIVA","Tech manual and tech packs for the rocker geometry.")]
pg('',f'''<div class="pad"><h5>NIKE · PROGRAMS</h5><h2 class="s">MY PART, SHOE BY SHOE</h2><div class="c4">{"".join(f"<div>{img(H+a+'.webp')}<h3>{b}</h3><p>{c}</p></div>" for a,b,c in G)}</div><small>Product images © Nike, Inc., from Nike’s public newsroom.</small></div>''','nike')

pg('d end',f'''{img("pantera/img/stripes.webp","position:absolute;inset:0 0 0 45%")}<div class="pad" style="position:relative"><h1>LET’S BUILD<br><em>SOMETHING<br>REAL.</em></h1><p class="l">I’m looking for a footwear development, tooling or advanced development team. Portland, OR. Open to relocation.</p><p class="ct">ortegatohenry@gmail.com<br>971.217.0821<br>linkedin.com/in/henryortega</p><a class="btn" href="https://tigrestudio.co/hire/#fw">tigrestudio.co/hire</a></div><img class="qr" src="{qr}"><small class="qn">Studio work here is concept and digital study.</small>''','hire/#fw')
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
tmp=R+'/tools/_fw.html'; open(tmp,'w').write(f'<!doctype html><html lang="en"><meta charset=utf-8><title>Henry Ortega · Footwear Portfolio</title><style>{css}</style><body>{"".join(pages)}')
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome');g=b.new_page(viewport={'width':1440,'height':900});g.goto('file://'+tmp);g.wait_for_timeout(2500)
    print('OVERFLOW',g.evaluate('''()=>[...document.querySelectorAll('.p')].flatMap((p,i)=>{const r=p.getBoundingClientRect(),f=p.querySelector('footer').getBoundingClientRect().top;return [...p.querySelectorAll('p,small,table,dl,.n,h2,h1,h3')].filter(e=>{const q=e.getBoundingClientRect();return q.bottom>f-4||q.right>r.right-20||e.scrollWidth>e.clientWidth+2}).map(e=>(i+1)+': '+e.tagName+' '+e.textContent.slice(0,40))})'''))
    g.pdf(path=R+'/downloads/Henry-Ortega-Portfolio-Footwear.pdf',width='1440px',height='900px',print_background=True,tagged=True);b.close()
os.remove(tmp)
