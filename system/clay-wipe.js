/* TIGRE · CLAY / FINAL wipe.
   Drop <div data-cw="eyebrow" data-a="img/clay.webp" data-b="img/final.webp" data-specs="K:V|K:V"></div>
   into any page that loads this file. Both images must come from the same camera (same size).
   Needs data-a and data-b: pages also use data-cw on colourway buttons, which must stay untouched.
   Mounts itself, also into views a hash router renders later. Used by / (#/work/arepa-ai) and /full/#arepa-ai. */
(function(){
if(window.TigreCW)return;
var CSS=".cw{--cw-ink:#0B0B0C;--cw-or:#FF5A1F;--cw-pap:#ECE8DF;--cw-mono:'JetBrains Mono',ui-monospace,'SF Mono',Menlo,Consolas,monospace;margin-top:clamp(56px,7vw,104px);display:grid;grid-template-columns:minmax(0,4fr) minmax(0,8fr);gap:clamp(16px,2.4vw,32px);align-items:start}"
+".cw-e{font:600 11.5px/1.4 var(--cw-mono);letter-spacing:.08em;text-transform:uppercase;color:var(--cw-or)}"
+".cw .cw-hh{font-family:var(--disp,var(--display,inherit));font-weight:var(--cw-hw,800);font-size:clamp(28px,3vw,40px)!important;margin:10px 0 14px!important;text-transform:uppercase;line-height:1;letter-spacing:-.01em}"
+".cw p{margin:0 0 14px;max-width:44ch}"
+".cw-sp{display:grid;grid-template-columns:1fr 1fr;border-top:2px solid currentColor;margin-top:18px}"
+".cw-sp div{padding:9px 10px 9px 0;border-bottom:1px solid color-mix(in srgb,currentColor 25%,transparent)}"
+".cw-sp small{display:block;font:500 9.5px/1.3 var(--cw-mono);letter-spacing:.1em;text-transform:uppercase;opacity:.7}"
+".cw-sp b{font:600 12.5px/1.35 var(--cw-mono);letter-spacing:.02em}"
+".cw-p{margin:0;background:var(--cw-pap);color:var(--cw-ink);padding:12px;border:2px solid var(--cw-ink);background-image:linear-gradient(#d9d4c8 1px,transparent 1px),linear-gradient(90deg,#d9d4c8 1px,transparent 1px);background-size:24px 24px}"
+".cw-hd{display:flex;justify-content:space-between;gap:12px;font:600 10.5px/1 var(--cw-mono);letter-spacing:.1em;text-transform:uppercase;padding:2px 2px 10px}"
+".cw-hd b{color:var(--cw-or)}"
+".cw-v{position:relative;overflow:hidden;aspect-ratio:var(--cw-ar,16/10);background:#d8d2c6;user-select:none;-webkit-user-select:none;border:1px solid var(--cw-ink)}"
+".cw-v img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block;pointer-events:none}"
+".cw-v .cw-a{clip-path:inset(0 calc(100% - var(--x,50%)) 0 0)}"
+".cw-t{position:absolute;top:10px;font:700 10px/1 var(--cw-mono);letter-spacing:.12em;text-transform:uppercase;padding:6px 8px;background:var(--cw-ink);color:#F2EEE6;pointer-events:none;transition:opacity .2s}"
+".cw-t.l{left:10px}.cw-t.r{right:10px;background:var(--cw-or);color:var(--cw-ink)}"
+".cw-h{position:absolute;top:0;bottom:0;left:var(--x,50%);width:2px;margin-left:-1px;background:var(--cw-or);pointer-events:none}"
+".cw-k{position:absolute;top:50%;left:50%;width:22px;height:58px;margin:-29px 0 0 -11px;border:2px solid var(--cw-ink);border-radius:11px;background:repeating-linear-gradient(0deg,var(--cw-ink) 0 1.5px,var(--cw-or) 1.5px 4px);box-shadow:0 2px 0 rgba(11,11,12,.35)}"
+".cw-r{position:absolute;inset:0;width:100%;height:100%;margin:0;opacity:0;cursor:ew-resize;touch-action:pan-y;-webkit-appearance:none;appearance:none}"
+".cw-r:focus-visible+.cw-h .cw-k{outline:2px solid var(--cw-or);outline-offset:3px}"
+".cw-ru{position:relative;height:16px;margin-top:6px;background:repeating-linear-gradient(90deg,var(--cw-ink) 0 1px,transparent 1px 10%) 0 0/100% 8px no-repeat,repeating-linear-gradient(90deg,var(--cw-ink) 0 1px,transparent 1px 2.5%) 0 0/100% 4px no-repeat}"
+".cw-ru i{position:absolute;top:0;left:var(--x,50%);width:0;height:0;margin-left:-5px;border:5px solid transparent;border-top:7px solid var(--cw-or)}"
+".cw-ft{display:flex;justify-content:space-between;gap:12px;font:500 10px/1.3 var(--cw-mono);letter-spacing:.08em;text-transform:uppercase;padding:4px 2px 0}"
+"@media (max-width:820px){.cw{grid-template-columns:1fr}.cw-p{padding:8px}.cw-hd{font-size:9.5px}.cw-ft span+span{display:none}}";
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function mount(host){if(!host||host.dataset.cwOn)return;host.dataset.cwOn='1';
 if(!document.getElementById('cw-css')){var se=document.createElement('style');se.id='cw-css';se.textContent=CSS;document.head.appendChild(se)}
 var d=host.dataset,specs=(d.specs||'').split('|').filter(Boolean).map(function(s){var i=s.indexOf(':');return '<div><small>'+esc(s.slice(0,i))+'</small><b>'+esc(s.slice(i+1))+'</b></div>'}).join('');
 var uid='cw'+Math.random().toString(36).slice(2,7);
 host.innerHTML='<section class="cw" aria-labelledby="'+uid+'"><div data-r><span class="cw-e">'+esc(d.cw||'Live · Clay / Final')+'</span>'
  +'<h3 class="cw-hh" id="'+uid+'">'+esc(d.h||'SEE UNDER THE SHOT')+'</h3><p>'+esc(d.t||'')+'</p>'+(specs?'<div class="cw-sp">'+specs+'</div>':'')+'</div>'
  +'<figure class="cw-p"><div class="cw-hd"><span>FIG · <b>CLAY</b> / FINAL</span><span class="cw-o">X 050%</span></div>'
  +'<div class="cw-v" style="--cw-ar:'+esc(d.ar||'16/10')+'"><img class="cw-b" src="'+esc(d.b)+'" alt="'+esc(d.bAlt||'Final render')+'" loading="lazy" decoding="async">'
  +'<img class="cw-a" src="'+esc(d.a)+'" alt="'+esc(d.aAlt||'Clay render, same camera')+'" loading="lazy" decoding="async">'
  +'<span class="cw-t l">'+esc(d.la||'Clay')+'</span><span class="cw-t r">'+esc(d.lb||'Final')+'</span>'
  +'<input class="cw-r" type="range" min="0" max="100" step="1" value="50" aria-label="Wipe between the clay pass and the final render">'
  +'<span class="cw-h"><span class="cw-k"></span></span></div><div class="cw-ru"><i></i></div>'
  +'<figcaption class="cw-ft"><span>DRAG · ARROW KEYS</span><span>'+esc(d.cap||'Same camera, same lights, same geometry')+'</span></figcaption></figure></section>';
 var fig=host.querySelector('.cw-p'),r=host.querySelector('.cw-r'),o=host.querySelector('.cw-o'),tl=host.querySelector('.cw-t.l'),tr=host.querySelector('.cw-t.r'),touched=false;
 function set(v){v=Math.max(0,Math.min(100,v));fig.style.setProperty('--x',v+'%');o.textContent='X '+String(Math.round(v)).padStart(3,'0')+'%';tl.style.opacity=v<12?0:1;tr.style.opacity=v>88?0:1}
 r.addEventListener('input',function(){touched=true;set(+r.value)});set(50);
 /* one sweep when it first comes into view, so people see it moves */
 var RM=matchMedia('(prefers-reduced-motion: reduce)').matches;
 if(!RM&&'IntersectionObserver'in window){var io=new IntersectionObserver(function(es){if(!es[0].isIntersecting)return;io.disconnect();
  var t0=performance.now(),D=2600;(function f(t){if(touched)return;var k=Math.min(1,(t-t0)/D),v=50+34*Math.sin(k*Math.PI*2)*(1-k*.25)*(k<1?1:0);set(v);r.value=Math.round(v);if(k<1)requestAnimationFrame(f);else{set(50);r.value=50}})(t0)},{threshold:.5});io.observe(fig)}
}
function scan(){var l=document.querySelectorAll('div[data-cw][data-a][data-b]:not([data-cw-on])');for(var i=0;i<l.length;i++)mount(l[i])}
window.TigreCW={scan:scan};
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',scan);else scan();
new MutationObserver(function(){scan()}).observe(document.documentElement,{childList:true,subtree:true});
})();
