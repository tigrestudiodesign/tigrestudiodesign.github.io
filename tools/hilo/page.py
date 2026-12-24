import json,re
SITE='/home/claude/tigrestudiodesign.github.io/'; v=open(SITE+'vuelta/index.html').read(); R=json.load(open('out/run.json')); S=R['sizes']; M=json.load(open('out/models.json')); X=json.load(open('out/explode.json')); m9=[s for s in S if s['size']==9][0]
head=v[:v.index('<header')]; tail=v[v.index('<div class="spectrum"'):]
def sub(a,b):
    global head; assert re.search(a,head),a; head=re.sub(a,lambda m:b,head,count=1)
sub(r'<title>.*?</title>','<title>HILO FB-01 · One-thread football boot · Henry Ortega</title>'); D='A football boot upper laid by a robot as one continuous thread, solved again for every size from US M6 to M13, with a module library, robot path, bill of materials and factory manual. By Tigre Studio.'
sub(r'<meta name="description"[^>]*>',f'<meta name="description" content="{D}">'); sub(r'<meta property="og:title"[^>]*>','<meta property="og:title" content="HILO FB-01 · A football boot from one thread">'); sub(r'<meta property="og:description"[^>]*>','<meta property="og:description" content="One continuous thread, laid by a robot and solved again for every size. Concept, computed and rendered by Henry Ortega.">'); sub(r'<meta property="og:image"[^>]*>','<meta property="og:image" content="https://tigrestudio.co/hilo/img/og.jpg">'); head=head.replace('tigrestudio.co/vuelta/','tigrestudio.co/hilo/')
css='''.vw{position:relative;border:1px solid var(--line);background:#F2EEE6;color:#0B0B0C;height:min(74svh,680px);touch-action:pan-y;overflow:hidden}.vw canvas{width:100%;height:100%;display:block;cursor:grab}.vw canvas:active{cursor:grabbing}.vw .rd{position:absolute;left:16px;top:14px;font:700 12px/1.6 var(--mono);letter-spacing:.06em;text-transform:uppercase}.vw .rd b{color:#B02C00}.vw .hn{position:absolute;right:14px;bottom:12px;font:500 11px/1.3 var(--mono);letter-spacing:.06em;color:#4F4B45;text-transform:uppercase;pointer-events:none}
.ctl{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:14px 28px;margin-top:16px;align-items:end}.ctl label{display:block;font:700 12px/1.4 var(--mono);letter-spacing:.08em;text-transform:uppercase}.ctl input[type=range]{width:100%;height:44px;accent-color:#FF5A1F;margin:0}.ctl .chips{margin:0}.chip{min-height:44px}@media(max-width:800px){.ctl{grid-template-columns:1fr}.vw{height:52svh}}
.mods{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}.mods .fig figcaption b{display:block;font:400 24px/1 var(--disp);color:var(--ink);text-transform:uppercase;letter-spacing:0;margin-bottom:6px}@media(max-width:1000px){.mods{grid-template-columns:1fr 1fr}}@media(max-width:560px){.mods{grid-template-columns:1fr}}
.chart{border:1px solid var(--line);background:var(--card);padding:20px;margin-top:8px}.chart svg{width:100%;height:auto;display:block;overflow:visible}.chart text{font-family:var(--mono);fill:var(--ink)}
.dl{display:flex;flex-wrap:wrap;gap:12px;margin-top:22px}.dl a{display:inline-flex;align-items:center;min-height:44px;padding:0 16px;border:1.5px solid currentColor;color:inherit;text-decoration:none;font:700 12px/1.2 var(--mono);letter-spacing:.06em;text-transform:uppercase}.dl a:hover{color:var(--hot-ink)}
.rc{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}.rc article{border:1px solid var(--line);background:var(--card);padding:24px}.rc h3{font-size:30px}.rc p{margin-top:12px;font-size:16px}.rc p b{display:block;font:700 11px/1.3 var(--mono);letter-spacing:.1em;text-transform:uppercase;color:var(--hot-ink);margin-bottom:3px}@media(max-width:800px){.rc{grid-template-columns:1fr}}
.heroimg{height:auto;aspect-ratio:4/3}.heroimg img{object-position:46% 50%}@media(max-width:900px){.heroimg{height:auto}}.brand svg{border-radius:0}@media(max-width:600px){.brand small{display:none}}
'''
i=head.rindex('</style>'); head=head[:i]+css+head[i:]
F=lambda src,alt,cap,w=1920,h=1080,c='fig',ex='loading="lazy"': f'<figure class="{c}"><img src="img/{src}.webp" width="{w}" height="{h}" alt="{alt}" {ex}><figcaption>{cap}</figcaption></figure>'
# chart: gap by size
W,H=1100,360; lo,hi=5.3,6.9; xs=lambda k: 90+k*(W-130)/(len(S)-1); ys=lambda g: 30+(hi-g)/(hi-lo)*(H-90); pts=lambda key: ' '.join(f'{xs(k):.0f},{ys(s[key]):.1f}' for k,s in enumerate(S))
ch=f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Thread gap by size. Solved per size it stays between {min(s["gap"] for s in S):.2f} and {max(s["gap"] for s in S):.2f} mm. Stretching the size 9 drawing it runs from {S[0]["gap_stretch"]:.2f} to {S[-1]["gap_stretch"]:.2f} mm.">'
for g in (5.5,6,6.5): ch+=f'<line x1="90" x2="{W-40}" y1="{ys(g):.1f}" y2="{ys(g):.1f}" stroke="currentColor" stroke-opacity="{.5 if g==6 else .16}"/><text x="78" y="{ys(g)+5:.1f}" text-anchor="end" font-size="15">{g:.1f}</text>'
for k,s in enumerate(S): ch+=f'<text x="{xs(k):.0f}" y="{H-24}" text-anchor="middle" font-size="15">{s["size"]:g}</text>'
ch+=f'<text x="90" y="{H-2}" font-size="13" opacity=".7">US MEN\'S SIZE · GAP AT THE BOND LINE, MM</text><polyline points="{pts("gap_stretch")}" fill="none" stroke="currentColor" stroke-width="3" stroke-dasharray="9 7" opacity=".6"/><polyline points="{pts("gap")}" fill="none" stroke="#FF5A1F" stroke-width="5"/>'+''.join(f'<circle cx="{xs(k):.0f}" cy="{ys(s["gap"]):.1f}" r="6" fill="#FF5A1F"/>' for k,s in enumerate(S))
ch+=f'<text x="{xs(9):.0f}" y="{ys(6.52):.0f}" font-size="16" text-anchor="middle">STRETCHED DRAWING</text><text x="{xs(10):.0f}" y="{ys(5.82):.0f}" font-size="16" text-anchor="middle" style="fill:var(--hot-ink)" font-weight="700">SOLVED PER SIZE</text></svg>'
pc=lambda a: f'{100*(a/6-1):+.0f}'.replace('-','−')
rows=''.join(f'<tr><td data-l="US size"><b>{s["size"]:g}</b></td><td data-l="Passes">{s["K"]}</td><td data-l="Solved gap">{s["gap"]:.2f} mm</td><td data-l="Stretched">{s["gap_stretch"]:.2f} mm ({pc(s["gap_stretch"])} %)</td><td data-l="Thread">{s["L"]:.1f} m</td><td data-l="Mass">{s["g"]:.0f} g</td><td data-l="Cycle">{s["t"]//60}:{s["t"]%60:02d}</td></tr>' for s in S)
rng=lambda k: f'{min(s[k] for s in S):.2f} to {max(s[k] for s in S):.2f}'
mod=[('net','Base net','6.0 mm between threads at the bond line. Two families cross, so it holds shape both ways.'),('heel','Heel cup','Rows 3.0 mm apart, wide at the base, narrow at the top.'),('lock','Lockdown bands','Three ribbons of four threads a side, arch to throat. They do the work of laces.'),('strike','Strike ribs','Raised ribs on the inside and outside of the forefoot, where the ball is hit.'),('toe','Toe bumper','Tight rows over the toe, 2.7 mm target.'),('collar','Collar','Six turns, 1.9 mm apart, just below the knit cuff.'),('mark','Tigre T','The logo is laid with the same thread, 27 mm tall in every size.')]
mods=''.join(F('m_'+k,f'Side drawing of the boot last with only the {n.lower()} threads in orange',f'<b>{n}</b>{t}',750,310) for k,n,t in mod)
mdl=[('boot','FB-01 · Football boot','All seven modules'),('indoor','Indoor shoe','Tighter net and toe, no lockdown bands'),('run','Training shoe','Open net, wider heel cup, four bands a side, no strike ribs')]
mdls=''.join(F('model_'+k,f'Side drawing of the {n} thread pattern',f'<b>{n}</b>{t} · {M[k]["L"]:.0f} m · {M[k]["g"]:.0f} g',750,310) for k,n,t in mdl)
xn=lambda k,n,t,l='': f'<p class="xn{l}" style="--x:{X[k][0]}%;--y:{X[k][1]}%;--mx:{X[k][0]}%;--my:{X[k][1]}%"><b>{n}</b><span>{t}</span></p>'
main=f'''<header class="bar" id="bar">
 <a class="brand" href="../#/work" aria-label="Tigre Studio, all work">{re.search(r'<svg.*?</svg>',v[v.index('<header'):],re.S).group(0)}TIGRE<small>/ HILO FB-01</small></a>
 <nav class="nav" aria-label="Sections"><a href="#thread"><b>01</b><span>Thread</span></a><a href="#modules"><b>02</b><span>Modules</span></a><a href="#sizes"><b>03</b><span>Sizes</span></a><a href="#robot"><b>04</b><span>Robot</span></a><a href="#handoff"><b>05</b><span>Hand-off</span></a><a href="#trouble"><b>06</b><span>Fixes</span></a><a href="#test"><b>07</b><span>Test</span></a></nav>
 <button class="knurl" id="theme" type="button" aria-label="Switch theme"></button>
</header>
<main id="content" tabindex="-1">
<section class="hero" aria-labelledby="h1">
 <div>
  <p class="mono hot">COMPUTATIONAL FOOTWEAR · FOOTBALL · 2026</p>
  <h1 id="h1">HILO<br><span class="hl">FB-01</span></h1>
  <p class="cap">A football boot whose upper is <b>one continuous thread</b>, laid on the last by a robot. No seams, no laces. The drawing is a set of rules, so every size gets its own solved path instead of a stretched copy.</p>
  <div class="read mono"><div><span>Threads</span><b>1</b></div><div><span>Length, M9</span><b>{m9["L"]:.0f} M</b></div><div><span>Upper, M9</span><b>{m9["g"]:.0f} G</b></div><div><span>Sizes solved</span><b>{len(S)}</b></div></div>
  <p class="mono muted" style="margin-top:16px">Digital concept · computed and rendered, not made yet</p>
 </div>
 <figure class="heroimg"><img src="img/hero.webp" width="1920" height="1080" alt="HILO FB-01 football boot: an orange open thread upper over a black knit liner with a ribbed cuff, a T laid in thread at the heel, and a black plate with white-tipped studs" fetchpriority="high"><figcaption class="mono">SIGNAL COLOURWAY · RENDERED FROM THE SOLVED THREAD</figcaption></figure>
</section>
<section class="case" aria-labelledby="case-h"><div class="wrap">
 <div class="case-h"><h2 id="case-h">THE CASE IN 60 SECONDS</h2><p class="mono muted">FROM A 3D CONCEPT TO A FILE A ROBOT AND A FACTORY CAN READ</p></div>
 <div class="case-g">
  <div><span class="mono">WHO</span><p>A player who wants a <b>light, close boot</b>, and a factory that has to build it in every size.</p></div>
  <div><span class="mono">PROBLEM</span><p>A thread has one width. Stretch the size 9 drawing and the holes run from <b>{pc(S[0]["gap_stretch"])} % to {pc(S[-1]["gap_stretch"])} %</b>, so each size is a different shoe.</p></div>
  <div><span class="mono">DECISION</span><p>Write the upper as <b>modules in millimetres</b>. The size changes the number of passes, never the spacing.</p></div>
  <div><span class="mono">RESULT</span><p>{len(S)} sizes, main gap held at <b>{rng("gap")} mm</b>. Robot path, parts list and factory manual to download. <b>Not made or worn yet.</b></p></div>
 </div>
 <div class="proves"><p class="mono">WHAT THIS PROVES</p><ul>
  <li><b>Concept to scale</b>A 3D idea turned into a Rhino file, a robot path and a parts list by size.<a href="#robot">04 ROBOT →</a></li>
  <li><b>Algorithmic grading</b>A full run from one recipe, with every size measured against its target.<a href="#sizes">03 SIZES →</a></li>
  <li><b>Modular library</b>Seven modules that already build three different shoes.<a href="#modules">02 MODULES →</a></li>
  <li><b>Factory hand-off</b>Item numbers, sign-offs and a manual with cause and fix for each fault.<a href="#handoff">05 HAND-OFF →</a></li>
 </ul></div>
</div></section>
<section id="thread" class="band"><div class="wrap">
 <div class="sh"><p class="num">01 · Thread</p><div><h2>ONE LINE, START TO FINISH</h2><p class="lead">Drag to turn it. Move the slider to lay the thread. Change the size and it solves again: <b>more passes, same gap</b>. Every module is joined along the bottom edge, where the plate covers it, so the robot never has to cut.</p></div></div>
 <div class="vw" id="vw"><canvas id="cv" role="img" aria-label="Interactive 3D drawing of the thread upper. Drag to turn."></canvas><div class="rd" id="rd" aria-live="polite">Loading the thread…</div><div class="hn">Drag to turn</div></div>
 <div class="ctl"><div><label for="lay">Lay the thread <span id="layv">100 %</span></label><input id="lay" type="range" min="0" max="1000" value="1000"></div><div><label for="sz">US men's size <span id="szv">9</span></label><input id="sz" type="range" min="0" max="7" value="3" step="1"></div>
  <div class="chips" role="group" aria-label="How the size is made"><button class="chip" data-st="0" aria-pressed="true">Solve per size</button><button class="chip" data-st="1" aria-pressed="false">Stretch size 9</button></div><div class="chips" role="group" aria-label="View"><button class="chip" id="play">Play the robot</button><button class="chip" id="col" aria-pressed="true">Show modules</button></div></div>
 <div class="split" style="margin-top:28px">{F("strike","Close-up of the forefoot: raised orange ribs over the open net, black liner behind","STRIKE ZONE · RAISED RIBS OVER THE BASE NET")}{F("heel","Close-up of the heel: collar turns, the T laid in thread, heel cup rows and the ribbed knit cuff","HEEL · COLLAR, T AND HEEL CUP, ALL THE SAME THREAD")}</div>
</div></section>
<section id="modules" class="band"><div class="wrap">
 <div class="sh"><p class="num">02 · Modules</p><div><h2>SEVEN PARTS IN THE LIBRARY</h2><p class="lead">Each module is a small function with its spacing in millimetres and its place on the foot, not a fixed drawing. Give it another last or another size and it finds its own way.</p></div></div>
 <div class="mods">{mods}</div>
 <h3 style="font-size:clamp(30px,3.4vw,48px);margin:clamp(40px,5vw,70px) 0 18px">SAME LIBRARY, THREE SHOES</h3>
 <div class="mods">{mdls}</div>
 <p class="muted" style="margin-top:14px;max-width:70ch">All three are drawn on the same last for a fair comparison. Only the recipe changes, and the recipe is a short text file. I set the brief and the direction. The Python library, the checks and the renders were built with Claude, Anthropic's AI, working to that brief.</p>
</div></section>
<section id="sizes" class="band"><div class="wrap">
 <div class="sh"><p class="num">03 · Sizes</p><div><h2>GRADE THE RULE, NOT THE DRAWING</h2><p class="lead">The last grows by standard steps: 8.47 mm in length and 6.35 mm in ball girth per full size. The thread does not. So the code picks a new number of passes for each size, and only accepts numbers that <b>close as a single line</b>.</p></div></div>
 {F("sizes","Four HILO boots in a row in US sizes 6, 8, 10 and 13, alternating orange on black and white on orange","US 6 · 8 · 10 · 13 · EACH ONE SOLVED FROM THE SAME RECIPE")}
 <div class="chart" style="margin-top:22px">{ch}</div>
 <details class="origin"><summary class="mono hot">ALL {len(S)} SIZES, IN NUMBERS</summary><div class="scroll"><table class="tbl stack"><thead><tr><th>US size</th><th>Passes</th><th>Solved gap</th><th>Stretched gap</th><th>Thread</th><th>Mass</th><th>Robot time</th></tr></thead><tbody>{rows}</tbody></table></div><p>Mass is for a 1.0 mm TPU thread at 1.20 g/cm³. Time is an estimate, see 04.</p></details>
 <p style="margin-top:20px;max-width:72ch"><b>Where it is weakest:</b> the toe bumper. Its rows have to end on whole numbers in a short space, so the measured gap runs {rng("g_TOE")} mm across the run. That also misses its 2.7 mm target. The heel ({rng("g_HEEL")}, target 3.0) and the strike ribs ({rng("g_STRIKE")} measured where they fan in) stay steadier. The toe is the next one to fix.</p>
</div></section>
<section id="robot" class="band"><div class="wrap">
 <div class="sh"><p class="num">04 · Robot</p><div><h2>THE PATH IS THE PATTERN</h2><p class="lead">For each point the file gives a position, the direction of the tool, a speed and the module. Three checks run on every size before a file is written.</p></div></div>
 {F("robot","A nozzle lays orange thread on the toe of a grey last held from above by a steel post; the base net, heel and bands are already in place","LAYING THE STRIKE ZONE, SIZE 9 · NOZZLE AND POST ARE A GENERIC SET-UP, NOT A REAL MACHINE")}
 <ol class="steps2"><li><div><h3>One line</h3><p>No cuts and no jumps. If a pass count would split the thread into two loops, the code rejects it.</p></div></li><li><div><h3>Room for the tool</h3><p>A 34 mm wide head is walked along the whole path. It stays more than 2 mm off the last in all {len(S)} sizes, with no tilt needed.</p></div></li><li><div><h3>Speed the wrist can follow</h3><p>400 mm/s at most, and less wherever the tool would turn faster than 180° a second. On a size 9 that slows {m9["slow"]} % of the path and gives {m9["t"]//60} min {m9["t"]%60:02d} s. The limits are my assumptions, so the time is an estimate.</p></div></li></ol>
 <div class="dl"><a href="files/HILO_FB-01_M9.3dm" download>Rhino file, size 9 · 3DM ↓</a><a href="files/HILO_FB-01_M9_robot-path.csv" download>Robot path, size 9 · CSV ↓</a><a href="files/HILO_recipes.json" download>Module recipes · JSON ↓</a></div>
</div></section>
<section id="handoff" class="band"><div class="wrap">
 <div class="sh"><p class="num">05 · Hand-off</p><div><h2>FOUR PARTS, ONE LANGUAGE</h2><p class="lead">The upper meets the plate on a 9 mm band all the way round. That band is a rule in the code, so the plate supplier and the upper line read the same edge in every size.</p></div></div>
 <figure class="fig xpl"><div class="xpw"><img src="img/explode.webp" width="1920" height="1080" alt="HILO FB-01 exploded: thread upper on top, knit liner with cuff, plate, and eleven stud tips" loading="lazy">{xn("1",1,"Thread upper"," l")}{xn("2",2,"Knit liner"," l")}{xn("3",3,"Plate"," l")}{xn("4",4,"Stud tips"," l")}</div><figcaption>1 UPPER, ONE THREAD · 2 KNIT LINER WITH CUFF · 3 PLATE · 4 STUD TIPS ×11 · NUMBERS MATCH THE PARTS LIST</figcaption></figure>
 <div class="scroll"><table class="tbl stack"><thead><tr><th>#</th><th>Part</th><th>Item number, size 9</th><th>Material (target)</th><th>Made by</th><th>Must match</th></tr></thead><tbody>
 <tr><td data-l="#">1</td><td data-l="Part"><b>Upper, one thread</b></td><td data-l="Item">HILO-FB01-UP-090</td><td data-l="Material">TPU, 1.0 mm, {m9["L"]:.1f} m, {m9["g"]:.0f} g</td><td data-l="Made by">Upper line, robot cell</td><td data-l="Match">9 mm bond band, collar height</td></tr>
 <tr><td data-l="#">2</td><td data-l="Part"><b>Knit liner with cuff</b></td><td data-l="Item">HILO-FB01-SK-090</td><td data-l="Material">Recycled PET + elastane knit</td><td data-l="Made by">Knit supplier</td><td data-l="Match">Last size, cuff length</td></tr>
 <tr><td data-l="#">3</td><td data-l="Part"><b>Plate, 11 stud bases</b></td><td data-l="Item">HILO-FB01-PL-090</td><td data-l="Material">Injected polyamide, 1.8 mm with 4.4 mm ribs</td><td data-l="Made by">Tooling supplier</td><td data-l="Match">Edge follows the bond band</td></tr>
 <tr><td data-l="#">4</td><td data-l="Part"><b>Stud tips ×11</b></td><td data-l="Item">HILO-FB01-ST-090</td><td data-l="Material">TPU</td><td data-l="Made by">Tooling supplier</td><td data-l="Match">Same tip in every size</td></tr></tbody></table></div>
 <h3 style="font-size:clamp(30px,3.4vw,48px);margin:clamp(40px,5vw,70px) 0 0">WHO SIGNS WHAT</h3><p class="muted" style="margin-top:10px;max-width:64ch">My proposal for the sign-offs, based on how I moved innovation programs into production for 16 years.</p>
 <div class="scroll"><table class="tbl stack"><thead><tr><th>Gate</th><th>Question</th><th>What I bring</th><th>Who signs</th></tr></thead><tbody>
 <tr><td data-l="Gate"><b>1 · Concept</b></td><td data-l="Question">Does the thread do the job of each zone?</td><td data-l="I bring">3D view, module map, one test patch per zone</td><td data-l="Signs">Innovation + footwear design</td></tr>
 <tr><td data-l="Gate"><b>2 · Base size</b></td><td data-l="Question">Can the cell lay size 9 without a stop?</td><td data-l="I bring">Rhino file, path, set-up sheet</td><td data-l="Signs">Innovation + upper line (Tier 1)</td></tr>
 <tr><td data-l="Gate"><b>3 · Size run</b></td><td data-l="Question">Is size 6 the same shoe as size 13?</td><td data-l="I bring">Gap report, path and parts list for {len(S)} sizes</td><td data-l="Signs">Design + Tier 1 + fit team</td></tr>
 <tr><td data-l="Gate"><b>4 · Suppliers</b></td><td data-l="Question">Do thread, liner and plate meet the same edge?</td><td data-l="I bring">Bond band per size, item numbers for the ERP</td><td data-l="Signs">Tier 2 suppliers + sourcing</td></tr>
 <tr><td data-l="Gate"><b>5 · Release</b></td><td data-l="Question">Can the line run it without me there?</td><td data-l="I bring">Factory manual, fault list, first-article sheet</td><td data-l="Signs">Factory manager + quality</td></tr></tbody></table></div>
 <div class="dl"><a href="files/HILO_FB-01_BOM-by-size.csv" download>Parts list, {len(S)} sizes · CSV ↓</a><a href="files/HILO_FB-01_Factory-Manual.pdf">Factory manual · PDF ↗</a></div>
</div></section>
<section id="trouble" class="band"><div class="wrap">
 <div class="sh"><p class="num">06 · Fixes</p><div><h2>WHAT WENT WRONG, AND WHY</h2><p class="lead">Three faults found while building the model, and one shown by a test. For each one, the cause came before the change.</p></div></div>
 <div class="rc">
  <article><h3>THE TOE CAME OUT EMPTY</h3><p><b>What it showed</b>In the first mapping, passes bunched at the heel and thinned out at the toe.</p><p><b>Cause</b>They were spaced by angle around the foot. The toe is a long edge seen from a small angle.</p><p><b>Fix</b>Space them by millimetres along the edge, at every height.</p></article>
  <article><h3>THE INSIDE BANDS CROSSED</h3><p><b>What it showed</b>Clean bands outside, an X on the inside.</p><p><b>Cause</b>The order of the bands was mirrored at the bottom but not at the throat.</p><p><b>Fix</b>Count both ends in the same direction round the foot, on both sides.</p></article>
  <article><h3>THE T LEANED OVER</h3><p><b>What it showed</b>A slanted logo on the first size 9.</p><p><b>Cause</b>It was drawn in the flow of the thread, and the flow leans at the ankle.</p><p><b>Fix</b>Draw the T square to the shoe, then drop it onto the last. Now it is 27 mm in every size.</p></article>
  <article><h3>A STRETCHED COPY FAILS</h3><p><b>What the test showed</b>Stretch size 9 and size 6 closes up, size 13 opens.</p><p><b>Cause</b>The foot grows, the nozzle does not.</p><p><b>Fix</b>Scale the last, keep the millimetres, solve the passes again.</p></article>
 </div>
 <p style="margin-top:22px;max-width:70ch">The <a href="files/HILO_FB-01_Factory-Manual.pdf">factory manual</a> uses the same format for the shop floor: what you see, likely cause, what to check first, how to fix it.</p>
</div></section>
<section id="test" class="band"><div class="wrap">
 <div class="sh"><p class="num">07 · Test first</p><div><h2>WHAT IS NOT PROVEN YET</h2><p class="lead">This is a computed and rendered design. No thread has been laid and nobody has worn it. Before a real pair:</p></div></div>
 <div class="split">{F("pair","Two HILO boots: orange thread on black in front, white thread on orange behind","SIGNAL + PAPEL · SAME PATH, TWO COLOURWAYS")}{F("sole","The plate from below: a central spine that forks to the forefoot studs, four heel studs, white tips","PLATE · THE SPINE FORKS TO EACH STUD")}</div>
 <ol class="steps2"><li><div><h3>Thread on thread</h3><p>How well two crossing threads weld. A flat 100 × 100 mm patch comes first.</p></div></li><li><div><h3>Hold without laces</h3><p>Whether the bands and the collar keep the foot still in a hard turn. Needs a wear test.</p></div></li><li><div><h3>Bond to the plate</h3><p>Pull test on the 9 mm band, dry and wet.</p></div></li><li><div><h3>Real robot limits</h3><p>Speeds and reach on the actual cell. My numbers are working assumptions.</p></div></li><li><div><h3>Grasshopper version</h3><p>The rules run in Python today and export to Rhino. Next step: the same modules as Grasshopper components.</p></div></li></ol>
 <a class="back" href="../#/work">&larr; All work</a>
</div></section>
</main>
'''
tail=tail.replace('Python + Rhino geometry · Blender Cycles renders · 1:1 coil templates (DXF)','Python geometry · Rhino export · Blender Cycles renders').replace('Every image on this page is rendered from the model.','Personal concept. Not affiliated with any brand.')
i=tail.index("const IM="); j=tail.index("const mq="); k=tail.index("})();",j)
js='''
/* thread viewer */
const cv=D.getElementById('cv'),cx=cv.getContext('2d'),rd=D.getElementById('rd'),lay=D.getElementById('lay'),sz=D.getElementById('sz');let J,B,cur,ax=-.42,ay=.30,stretch=0,col=1,raf=0,playing=0;
const C={NET:'#6E675D',LINK:'#A9A297',HEEL:'#1F3BFF',LOCK:'#E8480C',STRIKE:'#8A1C7C',TOE:'#C4200A',MARK:'#0B0B0C',COLLAR:'#0B7A5E'},LN={NET:'Base net',HEEL:'Heel cup',LOCK:'Lockdown',STRIKE:'Strike ribs',TOE:'Toe bumper',MARK:'Tigre T',COLLAR:'Collar',LINK:'Joined under the plate'};
const get=i=>{const m=J.sizes[i];return m.c||(m.c={m,p:new Int16Array(B,m.o,m.n*3),n:new Int8Array(B,m.o+m.n*6,m.n*3),k:new Uint8Array(B,m.o+m.n*9,m.n)})};
function draw(){raf=0;if(!J)return;const r=cv.getBoundingClientRect(),dp=Math.min(2,devicePixelRatio||1),w=r.width,h=r.height;if(!w)return;if(cv.width!==Math.round(w*dp)){cv.width=Math.round(w*dp);cv.height=Math.round(h*dp)}cx.setTransform(dp,0,0,dp,0,0);cx.clearRect(0,0,w,h);
 const m=J.sizes[+sz.value],d=stretch?get(3):get(+sz.value),dz=m.size-9,ky=stretch?1+dz*8.467/287.5:1,kg=stretch?1+dz*6.35/252:1,s=Math.min(w/345,h/215),ca=Math.cos(ax),sa=Math.sin(ax),cb=Math.cos(ay),sb=Math.sin(ay),N=Math.max(2,Math.round(d.m.n*lay.value/1000)),X=new Float32Array(N),Y=new Float32Array(N),F=new Uint8Array(N),cyy=(143.7+dz*4.23);
 for(let i=0;i<N;i++){const j=i*3,x=d.p[j]/20*kg,y=d.p[j+1]/20*ky-cyy,z=d.p[j+2]/20*kg-45;const u=-y*ca-x*sa,q=-y*sa+x*ca;X[i]=w/2+u*s;Y[i]=h/2+8-(z*cb+q*sb)*s;const nx=d.n[j],ny=d.n[j+1],nz=d.n[j+2];F[i]=(-(-ny*sa+nx*ca)*cb+0*sb-0+nz*sb)>-6?1:0}
 cx.lineJoin='round';cx.lineCap='round';
 for(let f=0;f<2;f++)for(let k=0;k<J.mods.length;k++){const nm=J.mods[k];cx.beginPath();let on=0;for(let i=1;i<N;i++){if(d.k[i]===k&&F[i]===f){if(!on){cx.moveTo(X[i-1],Y[i-1]);on=1}cx.lineTo(X[i],Y[i])}else on=0}cx.strokeStyle=col?C[nm]:'#E8480C';cx.globalAlpha=f?1:.13;cx.lineWidth=Math.max(.7,(nm==='NET'||nm==='LINK'?.85:1.25)*s);cx.stroke()}
 cx.globalAlpha=1;if(N<d.m.n){cx.fillStyle='#0B0B0C';cx.beginPath();cx.arc(X[N-1],Y[N-1],6,0,7);cx.fill()}
 const g=stretch?m.st:m.gap,nm=J.mods[d.k[N-1]];rd.innerHTML='US '+m.size+' · gap <b>'+g.toFixed(2)+' mm</b><br>'+(stretch?'Stretched drawing':m.K+' passes · '+(m.L*lay.value/1000).toFixed(1)+' m')+(N<d.m.n?'<br>Laying: '+LN[nm]:'');D.getElementById('szv').textContent=m.size;D.getElementById('layv').textContent=Math.round(lay.value/10)+' %'}
const ask=()=>{if(!raf)raf=requestAnimationFrame(draw)};
const load=()=>Promise.all([fetch('files/thread.json').then(r=>r.json()),fetch('files/thread.bin').then(r=>r.arrayBuffer())]).then(([a,b])=>{J=a;B=b;ask()}).catch(()=>{rd.textContent='The 3D thread could not load. The images below show the same upper.'});
new IntersectionObserver((e,o)=>{if(e[0].isIntersecting){o.disconnect();load()}},{rootMargin:'600px'}).observe(cv);addEventListener('resize',ask);
let px,py,dn=0;cv.addEventListener('pointerdown',e=>{dn=1;px=e.clientX;py=e.clientY;cv.setPointerCapture(e.pointerId)});cv.addEventListener('pointermove',e=>{if(!dn)return;ax+=(e.clientX-px)*.008;ay=Math.max(-.5,Math.min(1.45,ay+(e.clientY-py)*.006));px=e.clientX;py=e.clientY;ask()});['pointerup','pointercancel'].forEach(t=>cv.addEventListener(t,()=>dn=0));
const pb=D.getElementById('play'),stop=()=>{playing=0;pb.textContent='Play the robot'};lay.addEventListener('input',()=>{stop();ask()});sz.addEventListener('input',ask);
D.querySelectorAll('[data-st]').forEach(b=>b.addEventListener('click',()=>{stretch=+b.dataset.st;D.querySelectorAll('[data-st]').forEach(x=>x.setAttribute('aria-pressed',x===b?'true':'false'));if(stretch&&+sz.value===3)sz.value=7;ask()}));
D.getElementById('col').addEventListener('click',e=>{col=1-col;e.currentTarget.setAttribute('aria-pressed',col?'true':'false');ask()});
pb.addEventListener('click',()=>{if(playing){stop();return}playing=1;pb.textContent='Pause';if(+lay.value>=1000)lay.value=0;let t0=performance.now(),v0=+lay.value;const st=t=>{if(!playing)return;const v=v0+(t-t0)/14;lay.value=Math.min(1000,v);draw();v<1000?requestAnimationFrame(st):stop()};requestAnimationFrame(st)});
'''
tail=tail[:i]+js+tail[k:]
open(SITE+'hilo/index.html','w').write(head+main+tail); print(len(head+main+tail), re.findall(r'(?i)vuelta',head+main+tail)[:5])
