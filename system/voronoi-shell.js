/* TIGRE · GROW THE SHELL — live Voronoi keypad top face.
   Drop <div data-vk="eyebrow"></div> into any page that loads this file (also into views a hash router renders later).
   Geometry: the Parametric Keypad top view (case outline, 2x2 key block, power key, knob, USB-C), traced from Henry's Rhino wireframe (img/kp__top-wire.webp).
   The rule is the Grasshopper definition's, simplified to the top face: seeded Voronoi cells, each tile inset by half the groove,
   keep-out zones (pocket + margin) left plain. Used by / (#/work/parametric-keypad). */
(function(){
if(window.TigreVK)return;
var CSS=".vk{--vk-ink:#0B0B0C;--vk-or:#FF5A1F;--vk-pap:#ECE8DF;--vk-mono:'JetBrains Mono',ui-monospace,'SF Mono',Menlo,Consolas,monospace;margin-top:clamp(56px,7vw,104px);display:grid;grid-template-columns:minmax(0,4fr) minmax(0,8fr);gap:clamp(16px,2.4vw,32px);align-items:start}"
+".vk-e{font:600 11.5px/1.4 var(--vk-mono);letter-spacing:.08em;text-transform:uppercase;color:var(--vk-or)}"
+".vk .vk-hh{font-family:var(--disp,var(--display,inherit));font-weight:800;font-size:clamp(28px,3vw,40px)!important;margin:10px 0 14px!important;text-transform:uppercase;line-height:1;letter-spacing:-.01em}"
+".vk p{margin:0 0 14px;max-width:44ch}"
+".vk-sp{display:grid;grid-template-columns:1fr 1fr;border-top:2px solid currentColor;margin-top:18px}"
+".vk-sp div{padding:9px 10px 9px 0;border-bottom:1px solid color-mix(in srgb,currentColor 25%,transparent)}"
+".vk-sp small{display:block;font:500 9.5px/1.3 var(--vk-mono);letter-spacing:.1em;text-transform:uppercase;opacity:.7}"
+".vk-sp b{font:600 15px/1.35 var(--vk-mono);letter-spacing:.02em;font-variant-numeric:tabular-nums}"
+".vk-p{margin:0;background:var(--vk-pap);color:var(--vk-ink);padding:12px;border:2px solid var(--vk-ink);background-image:linear-gradient(#d9d4c8 1px,transparent 1px),linear-gradient(90deg,#d9d4c8 1px,transparent 1px);background-size:24px 24px}"
+".vk-hd{display:flex;justify-content:space-between;gap:12px;font:600 10.5px/1 var(--vk-mono);letter-spacing:.1em;text-transform:uppercase;padding:2px 2px 10px}"
+".vk-hd b{color:var(--vk-or)}"
+".vk-c{display:block;width:100%;height:auto;aspect-ratio:1087/684}"
+".vk-ctl{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px 18px;margin-top:12px;border-top:2px solid var(--vk-ink);padding-top:12px}"
+".vk-ctl label{display:grid;grid-template-columns:1fr auto;align-items:center;gap:4px 10px;font:600 10.5px/1.2 var(--vk-mono);letter-spacing:.08em;text-transform:uppercase}"
+".vk-ctl output{font-variant-numeric:tabular-nums;color:var(--vk-ink);background:#fff;border:1px solid var(--vk-ink);padding:3px 6px;min-width:52px;text-align:right}"
+".vk-ctl input{grid-column:1/-1;width:100%;accent-color:var(--vk-or);margin:0}"
+".vk-ft{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-top:12px;font:500 10px/1.4 var(--vk-mono);letter-spacing:.08em;text-transform:uppercase;opacity:.85}"
+".vk-ft button{font:700 10.5px/1 var(--vk-mono);letter-spacing:.12em;text-transform:uppercase;padding:10px 14px;border:2px solid var(--vk-ink);background:var(--vk-or);color:var(--vk-ink);cursor:pointer}"
+".vk-ft button:focus-visible{outline:2px solid var(--vk-ink);outline-offset:3px}"
+"@media(max-width:820px){.vk{grid-template-columns:minmax(0,1fr)}.vk-ctl{grid-template-columns:minmax(0,1fr)}}";
var st=document.createElement('style');st.textContent=CSS;document.head.appendChild(st);

/* case geometry in the wireframe's units (top view, y down) */
var W=1087,H=684,RAD=70,X0=0,Y0=0;
var KEYS=[[117,107,228,228],[360,107,228,228],[117,349,228,228],[360,349,228,228]];
var PWR=[733,342,230,230], KNOB=[855,184,100], USB=[613,0,114,92];
var BLOCK=[98,88,509,508]; /* the 2x2 pocket */
function rrPoly(x,y,w,h,r,seg){var p=[],c=[[x+w-r,y+r,-90],[x+w-r,y+h-r,0],[x+r,y+h-r,90],[x+r,y+r,180]];
 for(var k=0;k<4;k++)for(var i=0;i<=seg;i++){var a=(c[k][2]+90*i/seg)*Math.PI/180;p.push([c[k][0]+r*Math.cos(a),c[k][1]+r*Math.sin(a)])}return p}
var OUT=rrPoly(4,4,W-8,H-8,RAD,8);
function inRR(px,py,x,y,w,h,r){var cx=Math.max(x+r,Math.min(px,x+w-r)),cy=Math.max(y+r,Math.min(py,y+h-r));return (px-cx)*(px-cx)+(py-cy)*(py-cy)<=r*r&&px>=x&&px<=x+w&&py>=y&&py<=y+h}
function rng(a){return function(){a|=0;a=a+0x6D2B79F5|0;var t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
/* clip polygon by half-plane n.p <= d */
function clip(P,nx,ny,d){var R=[],L=P.length;for(var i=0;i<L;i++){var a=P[i],b=P[(i+1)%L],da=nx*a[0]+ny*a[1]-d,db=nx*b[0]+ny*b[1]-d;
 if(da<=0)R.push(a);if((da<0)!==(db<0)&&da!==db){var t=da/(da-db);R.push([a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])])}}return R}
function cells(n,seed,gap){var r=rng(seed*7919+13),S=[],tries=0;
 while(S.length<n&&tries<n*40){tries++;var x=4+r()*(W-8),y=4+r()*(H-8);if(inRR(x,y,4,4,W-8,H-8,RAD))S.push([x,y])}
 var out=[];for(var i=0;i<S.length;i++){var si=S[i],o=[];for(var j=0;j<S.length;j++)if(j!==i)o.push([(S[j][0]-si[0])*(S[j][0]-si[0])+(S[j][1]-si[1])*(S[j][1]-si[1]),j]);
  o.sort(function(a,b){return a[0]-b[0]});var P=OUT.slice(),R2=1e12;
  for(var k=0;k<o.length&&P.length;k++){if(o[k][0]>4*R2)break;var sj=S[o[k][1]],dx=sj[0]-si[0],dy=sj[1]-si[1],dl=Math.sqrt(o[k][0]);
   var nx=dx/dl,ny=dy/dl,mx=(si[0]+sj[0])/2,my=(si[1]+sj[1])/2;P=clip(P,nx,ny,nx*mx+ny*my-gap/2);
   R2=0;for(var q=0;q<P.length;q++){var ex=P[q][0]-si[0],ey=P[q][1]-si[1];R2=Math.max(R2,ex*ex+ey*ey)}}
  out.push({s:si,p:P})}
 return out}
function keepouts(m){return [[BLOCK[0]-m,BLOCK[1]-m,BLOCK[2]+2*m,BLOCK[3]+2*m,24+m],[PWR[0]-19-m,PWR[1]-19-m,PWR[2]+38+2*m,PWR[3]+38+2*m,24+m],[USB[0]-m,-50,USB[2]+2*m,USB[3]+50+m,10+m],['c',KNOB[0],KNOB[1],KNOB[2]+12+m]]}
function inKO(x,y,K){for(var i=0;i<K.length;i++){var k=K[i];if(k[0]==='c'){if((x-k[1])*(x-k[1])+(y-k[2])*(y-k[2])<=k[3]*k[3])return true}else if(inRR(x,y,k[0],k[1],k[2],k[3],Math.min(k[4],k[2]/2,k[3]/2)))return true}return false}
function rr(g,x,y,w,h,r){r=Math.min(r,w/2,h/2);g.beginPath();g.moveTo(x+r,y);g.arcTo(x+w,y,x+w,y+h,r);g.arcTo(x+w,y+h,x,y+h,r);g.arcTo(x,y+h,x,y,r);g.arcTo(x,y,x+w,y,r);g.closePath()}
function draw(cv,v){var g=cv.getContext('2d'),dpr=Math.min(2,window.devicePixelRatio||1),cw=cv.clientWidth||600;cv.width=Math.round(cw*dpr);cv.height=Math.round(cw*H/W*dpr);
 var s=cv.width/W;g.setTransform(s,0,0,s,0,0);g.clearRect(0,0,W,H);
 var m=v.margin*18,gap=v.gap*13,K=keepouts(m),C=cells(v.n,v.seed,gap),kept=0;
 /* groove floor */
 g.save();rr(g,4,4,W-8,H-8,RAD);g.clip();g.fillStyle='#141416';g.fillRect(0,0,W,H);
 /* tiles */
 g.fillStyle='#F4F2EE';g.strokeStyle='rgba(11,11,12,.10)';g.lineWidth=1/s;
 for(var i=0;i<C.length;i++){var P=C[i].p;if(P.length<3)continue;if(!inKO(C[i].s[0],C[i].s[1],K))kept++;
  g.beginPath();g.moveTo(P[0][0],P[0][1]);for(var q=1;q<P.length;q++)g.lineTo(P[q][0],P[q][1]);g.closePath();g.fill();g.stroke()}
 /* keep-out zones stay plain */
 g.fillStyle='#F4F2EE';for(var k=0;k<K.length;k++){var z=K[k];if(z[0]==='c'){g.beginPath();g.arc(z[1],z[2],z[3],0,7);g.fill()}else{rr(g,z[0],z[1],z[2],z[3],z[4]);g.fill()}}
 g.setLineDash([6,5]);g.strokeStyle='rgba(255,90,31,.9)';g.lineWidth=2;for(k=0;k<K.length;k++){z=K[k];if(z[0]==='c'){g.beginPath();g.arc(z[1],z[2],z[3],0,7);g.stroke()}else{rr(g,z[0],z[1],z[2],z[3],z[4]);g.stroke()}}g.setLineDash([]);
 g.restore();
 /* parts */
 g.fillStyle='#1B1B1E';rr(g,BLOCK[0]+6,BLOCK[1]+6,BLOCK[2]-12,BLOCK[3]-12,22);g.fill();
 for(k=0;k<4;k++){var kk=KEYS[k];g.fillStyle='#F7F6F2';rr(g,kk[0]+4,kk[1]+4,kk[2]-8,kk[3]-8,22);g.fill();g.strokeStyle='#d9d5cc';g.lineWidth=2;rr(g,kk[0]+26,kk[1]+26,kk[2]-52,kk[3]-52,18);g.stroke();g.fillStyle='#0B0B0C';g.font='700 46px "JetBrains Mono",ui-monospace,monospace';g.textBaseline='top';g.fillText('0'+(k+1),kk[0]+34,kk[1]+38);g.font='600 18px "JetBrains Mono",ui-monospace,monospace';g.fillText('LAUNCH \u2197',kk[0]+34,kk[1]+96);g.fillRect(kk[0]+34,kk[1]+kk[3]-52,70,4)}
 g.fillStyle='#1B1B1E';rr(g,PWR[0]-12,PWR[1]-12,PWR[2]+24,PWR[3]+24,24);g.fill();
 g.fillStyle='#FF5A1F';rr(g,PWR[0]+4,PWR[1]+4,PWR[2]-8,PWR[3]-8,22);g.fill();var pc=[PWR[0]+PWR[2]/2,PWR[1]+PWR[3]/2-14];g.strokeStyle='#0B0B0C';g.lineWidth=7;g.lineCap='round';g.beginPath();g.arc(pc[0],pc[1],34,-Math.PI/2+0.7,-Math.PI/2-0.7+2*Math.PI);g.stroke();g.beginPath();g.moveTo(pc[0],pc[1]-46);g.lineTo(pc[0],pc[1]-8);g.stroke();g.lineCap='butt';g.fillStyle='#0B0B0C';g.font='700 17px "JetBrains Mono",ui-monospace,monospace';g.textAlign='center';g.fillText('PWR \u00b7 ON/OFF',pc[0],pc[1]+50);g.textAlign='left';
 g.fillStyle='#0B0B0C';g.beginPath();g.arc(KNOB[0],KNOB[1],KNOB[2],0,7);g.fill();
 g.strokeStyle='#3a3a3e';g.lineWidth=2;for(k=0;k<60;k++){var a=k*Math.PI/30;g.beginPath();g.moveTo(KNOB[0]+(KNOB[2]-12)*Math.cos(a),KNOB[1]+(KNOB[2]-12)*Math.sin(a));g.lineTo(KNOB[0]+KNOB[2]*Math.cos(a),KNOB[1]+KNOB[2]*Math.sin(a));g.stroke()}
 g.fillStyle='#FF5A1F';g.beginPath();g.arc(KNOB[0]+28,KNOB[1]-48,9,0,7);g.fill();
 g.fillStyle='#2a2a2e';rr(g,USB[0]+22,6,USB[2]-44,30,12);g.fill();
 g.strokeStyle='#0B0B0C';g.lineWidth=3;rr(g,4,4,W-8,H-8,RAD);g.stroke();
 return {n:C.length,kept:kept,cleared:C.length-kept}}
function mount(el){el.setAttribute('data-vk-on','1');
 var eb=el.getAttribute('data-vk')||'Live · Grow the shell';
 el.className=(el.className?el.className+' ':'')+'vk';
 el.innerHTML='<div><div class="vk-e">'+eb+'</div><h3 class="vk-hh">GROW THE SHELL</h3>'
 +'<p>In Grasshopper five sliders drive the whole case. This is the same rule on the top face, live: seeded Voronoi cells, each tile inset by half the groove, and keep-out zones around the key pockets, knob and USB-C left plain.</p>'
 +'<p>Drag a slider and the texture re-grows; the parts never move.</p>'
 +'<div class="vk-sp"><div><small>Cells seeded</small><b data-o="n">107</b></div><div><small>Tiles on the face</small><b data-o="kept">0</b></div><div><small>Cleared by keep-outs</small><b data-o="cl">0</b></div><div><small>Parts moved</small><b>0</b></div></div></div>'
 +'<figure class="vk-p"><div class="vk-hd"><span>Top face · <b>live</b></span><span data-o="lab">Seed 70</span></div><canvas class="vk-c" role="img" aria-label="Top view of the keypad case covered in Voronoi tiles, with clear zones around four keys, an orange power key, a knurled knob and the USB-C port"></canvas>'
 +'<div class="vk-ctl"><label>Cell count<output data-v="n">107</output><input type="range" min="30" max="260" step="1" value="107" data-k="n" aria-label="Cell count"></label>'
 +'<label>Seed<output data-v="seed">70</output><input type="range" min="1" max="100" step="1" value="70" data-k="seed" aria-label="Seed"></label>'
 +'<label>Groove width<output data-v="gap">0.75</output><input type="range" min="0.25" max="2" step="0.05" value="0.75" data-k="gap" aria-label="Groove width"></label>'
 +'<label>Keep-out margin<output data-v="margin">1.00</output><input type="range" min="0" max="2.5" step="0.05" value="1" data-k="margin" aria-label="Keep-out margin"></label></div>'
 +'<div class="vk-ft"><span>Starts where the Grasshopper canvas does: 107 cells, seed 70</span><button type="button">Reseed</button></div></figure>';
 var cv=el.querySelector('canvas'),v={n:107,seed:70,gap:.75,margin:1},q=function(s){return el.querySelector(s)},pend=0;
 function go(){pend=0;var r=draw(cv,v);q('[data-o=n]').textContent=r.n;q('[data-o=kept]').textContent=r.kept;q('[data-o=cl]').textContent=r.cleared;q('[data-o=lab]').textContent='Seed '+v.seed;
  for(var k in v){var o=q('[data-v='+k+']');if(o)o.textContent=(k==='gap'||k==='margin')?(+v[k]).toFixed(2):v[k]}}
 function req(){if(!pend){pend=1;requestAnimationFrame(go)}}
 el.querySelectorAll('input').forEach(function(i){i.addEventListener('input',function(){v[i.dataset.k]=+i.value;req()})});
 q('.vk-ft button').addEventListener('click',function(){v.seed=1+Math.floor(Math.random()*100);q('[data-k=seed]').value=v.seed;req()});
 if('ResizeObserver'in window)new ResizeObserver(req).observe(cv);
 go();
 /* one slow grow when it first comes into view */
 var RM=matchMedia('(prefers-reduced-motion: reduce)').matches;
 if(!RM&&'IntersectionObserver'in window){var io=new IntersectionObserver(function(es){if(!es[0].isIntersecting)return;io.disconnect();
  var t0=performance.now(),D=1800,inp=q('[data-k=n]'),touched=false;el.addEventListener('input',function(){touched=true},{once:true});
  (function f(t){if(touched)return;var k=Math.min(1,(t-t0)/D),e=1-Math.pow(1-k,3);v.n=Math.round(30+77*e);inp.value=v.n;go();if(k<1)requestAnimationFrame(f)})(t0)},{threshold:.45});io.observe(cv)}
}
function scan(){var l=document.querySelectorAll('[data-vk]:not([data-vk-on])');for(var i=0;i<l.length;i++)mount(l[i])}
window.TigreVK={scan:scan};
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',scan);else scan();
new MutationObserver(function(){scan()}).observe(document.documentElement,{childList:true,subtree:true});
})();
