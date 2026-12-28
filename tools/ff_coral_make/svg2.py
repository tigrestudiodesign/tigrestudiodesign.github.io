import json,math
from shapely.geometry import Polygon
from shapely import affinity
R=json.load(open('parts.json'));N=json.load(open('nest.json'));C=json.load(open('cost.json'))
pr=N['proof'];W,H=pr['W'],pr['H']
def pd(coords):
    c=list(coords);return 'M'+' '.join('%.1f %.1f'%(x,y) for x,y in c[:-1])+'Z'
base={k:Polygon(v['Q']) for k,v in R.items()}
simp={k:p.simplify(0.12) for k,p in base.items()}
off={k:(simp[k].bounds[0],simp[k].bounds[1]) for k in simp}
loc={k:affinity.translate(simp[k],-off[k][0],-off[k][1]) for k in simp}
uses=[];firstA=None
for p in pr['parts']:
    P=Polygon(p['xy']);dx,dy=P.bounds[0],P.bounds[1]
    uses.append('<use href="#cmk-%s" x="%.1f" y="%.1f"/>'%('a' if p['k']==0 else 'b',dx,dy))
    if p['k']==0 and firstA is None: firstA=(dx,dy)
nA=sum(1 for p in pr['parts'] if p['k']==0);nB=len(pr['parts'])-nA
g=R['circle']['gap_pts'];gx=(g[0][0]+g[1][0])/2-off['circle'][0]+firstA[0];gy=(g[0][1]+g[1][1])/2-off['circle'][1]+firstA[1]
gap=R['circle']['gap'];yl=pr['yield_']*100
sheet=f'''<svg class="cmk-svg" viewBox="-30 -34 {W+40} {H+44}" role="img" aria-labelledby="cmk-t1"><title id="cmk-t1">Nest drawing: {nA} copies of coral part A and {nB} of part B on one 600 by 400 mm proof sheet of 3 mm cast acrylic, {pr['gap']} mm between parts, yield {yl:.1f} percent</title>
<defs><path id="cmk-a" class="cmk-pa" d="{pd(loc['circle'].exterior.coords)}"/><path id="cmk-b" class="cmk-pb" d="{pd(loc['free'].exterior.coords)}"/></defs>
<rect class="cmk-sheet" x="0" y="0" width="{W}" height="{H}"/><rect class="cmk-mg" x="{pr['margin']}" y="{pr['margin']}" width="{W-2*pr['margin']}" height="{H-2*pr['margin']}"/>
{''.join(uses)}
<g class="cmk-dim"><path d="M0 -24V-8M{W} -24V-8M0 -16H{W}M-24 0H-8M-24 {H}H-8M-16 0V{H}"/></g>
<text class="cmk-tx" x="{W/2}" y="-21" text-anchor="middle">600 MM</text><text class="cmk-tx" x="-21" y="{H/2}" text-anchor="middle" transform="rotate(-90 -21 {H/2})">400 MM</text>
<text class="cmk-tx cmk-k" x="{W-pr['margin']-4}" y="{H-pr['margin']-12}" text-anchor="end">{nA} × A + {nB} × B · YIELD {yl:.1f} %</text>
<circle class="cmk-ring" cx="{gx:.1f}" cy="{gy:.1f}" r="8"/><text class="cmk-tx cmk-k" x="{gx+12:.1f}" y="{gy-10:.1f}">DETAIL</text>
</svg>'''
S=8;r=70;c=r
fine=affinity.translate(base['circle'].simplify(0.03),-off['circle'][0]+firstA[0],-off['circle'][1]+firstA[1])
from shapely.geometry import Point
clip=fine.intersection(Point(gx,gy).buffer(r/S+0.6,64))
geoms=list(clip.geoms) if hasattr(clip,'geoms') else [clip]
fpath=''.join(pd(q.exterior.coords) for q in geoms if q.area>0)
ux,uy=g[1][0]-g[0][0],g[1][1]-g[0][1];L=math.hypot(ux,uy);ux/=L;uy/=L
a=(c-ux*gap/2*S,c-uy*gap/2*S);b=(c+ux*gap/2*S,c+uy*gap/2*S)
detail=f'''<svg class="cmk-det" viewBox="0 0 {2*r} {2*r}" role="img" aria-labelledby="cmk-t2"><title id="cmk-t2">Detail at 8 times: the narrowest gap in part A, {gap:.2f} mm, with a 1.0 mm waterjet stream and a 0.2 mm laser beam drawn to the same scale inside it</title>
<defs><clipPath id="cmk-clip"><circle cx="{c}" cy="{c}" r="{r-1}"/></clipPath></defs><circle class="cmk-dbg" cx="{c}" cy="{c}" r="{r-1}"/>
<g clip-path="url(#cmk-clip)"><path class="cmk-pa" transform="translate({c-gx*S:.2f} {c-gy*S:.2f}) scale({S})" d="{fpath}" style="stroke-width:{1/S:.3f}"/></g>
<line class="cmk-gap" x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}"/>
<circle class="cmk-jet" cx="{c:.1f}" cy="{c:.1f}" r="{0.5*S}"/><circle class="cmk-las" cx="{c:.1f}" cy="{c:.1f}" r="{0.1*S}"/>
<circle class="cmk-dring" cx="{c}" cy="{c}" r="{r-1}"/></svg>'''
open('sheet.svg','w').write(sheet);open('detail.svg','w').write(detail)
json.dump(dict(nA=nA,nB=nB,yl=yl,gapA=gap,gapB=R['free']['gap'],webA=R['circle']['web'],webB=R['free']['web'],perimA=R['circle']['perim'],perimB=R['free']['perim'],acr=dict(n=N['acrylic']['n'],y=N['acrylic']['yield_']*100),alu=dict(n=N['alu']['n'],y=N['alu']['yield_']*100)),open('facts.json','w'))
print(len(sheet),len(detail),json.load(open('facts.json')))
