import re,json
src=open('page.py').read().split('\n'); R=json.load(open('out/run.json')); S=R['sizes']; ns=dict(S=S)
a=next(i for i,l in enumerate(src) if l.startswith('# chart: gap')); b=next(i for i,l in enumerate(src) if l.startswith('rng=')); exec('\n'.join(src[a:b]),ns)
P='/home/claude/tigrestudiodesign.github.io/hilo/index.html'; s=open(P).read(); m=[x for x in S if x['size']==9][0]
q=lambda k: f'{min(x[k] for x in S):.2f} to {max(x[k] for x in S):.2f}'
def r(x,y,n=1):
    global s; assert s.count(x)==n,(x,s.count(x)); s=s.replace(x,y)
i=s.index('<div class="chart" style="margin-top:22px">'); j=s.index('</svg>',i)+6; s=s[:i]+'<div class="chart" style="margin-top:22px">'+ns['ch']+s[j:]
i=s.index('<tbody>',s.index('ALL 14 SIZES')); j=s.index('</tbody>',i); s=s[:i]+'<tbody>'+ns['rows']+s[j:]
g=f"{m['g']:.0f}"; t=f"{m['t']//60} min {m['t']%60} s"; L=f"{m['L']:.1f}"; print(g,t,L,m['slow'])
r('<b>31 G</b>',f'<b>{g} G</b>'); r('−9 % to +12 %',ns['pc'](S[0]['gap_stretch'])+' % to '+ns['pc'](S[-1]['gap_stretch'])+' %'); r('5.97 to 6.03 mm</b>','5.97 to 6.02 mm</b>')
r('All seven modules · 33 m · 31 g',f'All seven modules · {L[:2] if L[-1]<"5" else round(m["L"])} m · {g} g'); r('no strike ribs · 27 m · 26 g','no strike ribs · 27 m · 25 g')
r('that slows 59 % of the path and gives 3 min 27 s',f"that slows {m['slow']} % of the path and gives {t}"); r('TPU, 1.0 mm, 33.3 m, 31 g',f'TPU, 1.0 mm, {L} m, {g} g')
i=s.index('<p style="margin-top:20px;max-width:72ch"><b>Where it is weakest:</b>'); j=s.index('</p>',i)+4
s=s[:i]+'<p style="margin-top:20px;max-width:72ch"><b>How each zone holds its gap, sizes 6 to 13:</b> '+f'toe bumper {q("g_TOE")} mm (target 2.7), heel cup {q("g_HEEL")} (target 3.0), collar {q("g_COLLAR")} (target 1.9). Strike ribs are spaced 3.8 mm along the shoe, and because they lean, the space across them is {q("g_STRIKE")} mm.'+'</p>'+s[j:]
r('<h2>WHAT WENT WRONG, AND WHY</h2><p class="lead">Three faults found while building the model, and one shown by a test.','<h2>WHAT WENT WRONG, AND WHY</h2><p class="lead">Five faults found while building and checking the model, and one shown by a test.')
r('  <article><h3>A STRETCHED COPY FAILS</h3>','''  <article><h3>THE TOE MISSED ITS TARGET</h3><p><b>What it showed</b>Toe rows measured 3.15 to 3.44 mm apart. The target was 2.7.</p><p><b>Cause</b>The zone had a fixed height, so the last whole row pushed all the gaps open.</p><p><b>Fix</b>Hold the gap and let the edge of the zone move. Now it measures '+q('g_TOE')+' in every size.</p></article>
  <article><h3>THE EDGE MEASURED TOO LONG</h3><p><b>What it showed</b>The bond line of a size 9 came out at 621 mm, and the net got four passes too many.</p><p><b>Cause</b>It was measured along the cut edge of a mesh, which is a tiny saw-tooth.</p><p><b>Fix</b>Fit one smooth surface first and measure on that: 594 mm, 99 passes.</p></article>
  <article><h3>A STRETCHED COPY FAILS</h3>''')
r("files/thread.json'","files/thread.json?v=2'"); r("files/thread.bin'","files/thread.bin?v=2'"); r('Tight rows over the toe, 2.7 mm target.','Tight rows over the toe, 2.7 mm apart.')
open(P,'w').write(s)
