/* TIGRE MOOD FIELD: floating collage of reference images by Tatiana Tsiguleva (MJ Pro by ciguleva). */
(function(){
var IMG='https://img.mjpro-img.com/', PG='https://mjpro.ai/image/';
var css=`
.tmood{--m-bg:#F2EEE6;--m-ink:#0B0B0C;--m-mut:#5d5a54;--m-line:rgba(11,11,12,.14);--m-hot:#FF5A1F;position:relative;overflow:hidden;background:var(--m-bg);color:var(--m-ink);padding:clamp(56px,8vw,112px) clamp(18px,5vw,64px) clamp(48px,7vw,96px);font-family:Inter,system-ui,sans-serif;isolation:isolate}
html[data-theme=dark] .tmood{--m-bg:#0B0B0C;--m-ink:#F2EEE6;--m-mut:#9a958c;--m-line:rgba(242,238,230,.14)}
@media (prefers-color-scheme:dark){html:not([data-theme=light]) .tmood{--m-bg:#0B0B0C;--m-ink:#F2EEE6;--m-mut:#9a958c;--m-line:rgba(242,238,230,.14)}}
.tmood:before{content:"";position:absolute;inset:0;z-index:-1;background-image:linear-gradient(var(--m-line) 1px,transparent 1px),linear-gradient(90deg,var(--m-line) 1px,transparent 1px);background-size:48px 48px;mask-image:radial-gradient(ellipse at 50% 55%,#000 30%,transparent 80%)}
.tmood-hd{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-end;gap:16px 40px;max-width:1280px;margin:0 auto clamp(28px,4vw,56px)}
.tmood-k{font:500 11px/1.4 "JetBrains Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--m-hot);margin:0 0 10px}
.tmood h2{font-family:Anton,Impact,sans-serif;font-weight:400;text-transform:uppercase;font-size:clamp(44px,8vw,120px);line-height:.86;margin:0;letter-spacing:.005em}
.tmood h2 em{font-style:normal;color:transparent;-webkit-text-stroke:1.5px var(--m-ink)}
.tmood-note{max-width:360px;font-size:14px;line-height:1.6;color:var(--m-mut);margin:0}
.tmood-field{position:relative;max-width:1280px;margin:0 auto;container-type:inline-size;height:calc(var(--h,640) / 1280 * min(100vw - 2*clamp(18px,5vw,64px),1280px))}
.tmood-c{position:absolute;display:block;width:calc(var(--w) / 1280 * 100cqw);left:var(--x);top:calc(var(--y) / 1280 * 100cqw);transform:translate3d(0,var(--py,0px),0) rotate(var(--r));transition:transform .5s cubic-bezier(.2,.8,.2,1),filter .4s;will-change:transform;color:inherit;text-decoration:none;z-index:var(--z,1)}
.tmood-c img{display:block;width:100%;aspect-ratio:4/5;height:auto;object-fit:cover;border-radius:3px;background:var(--m-line);filter:saturate(.92)}
.tmood-c:after{content:"";position:absolute;inset:-7px;border:1px solid var(--m-hot);border-radius:6px;opacity:0;transition:opacity .3s}
.tmood-c figcaption{display:flex;justify-content:space-between;gap:8px;margin-top:8px;font:500 10.5px/1.35 "JetBrains Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--m-mut)}
.tmood-c figcaption b{color:var(--m-hot);font-weight:500}
.tmood-c:hover,.tmood-c:focus-visible{transform:translate3d(0,calc(var(--py,0px) - 10px),0) rotate(0deg) scale(1.04);z-index:20;outline:none}
.tmood-c:hover:after,.tmood-c:focus-visible:after{opacity:1}
.tmood-x{position:absolute;width:22px;height:22px;pointer-events:none;color:var(--m-hot)}
.tmood-x:before,.tmood-x:after{content:"";position:absolute;background:currentColor}.tmood-x:before{left:10px;top:0;width:1.5px;height:22px}.tmood-x:after{top:10px;left:0;height:1.5px;width:22px}
.tmood-ft{max-width:1280px;margin:clamp(28px,4vw,48px) auto 0;padding-top:16px;border-top:1px solid var(--m-line);display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px 24px;font:500 11px/1.5 "JetBrains Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--m-mut)}
.tmood-ft a{color:var(--m-ink);text-decoration:underline;text-decoration-color:var(--m-hot);text-underline-offset:3px}
@media (max-width:760px){.tmood-field{height:auto!important;display:grid;grid-template-columns:1fr 1fr;gap:18px 14px}.tmood-c{position:relative;left:auto!important;top:auto!important;width:auto!important}.tmood-c:nth-child(odd){margin-top:28px}.tmood-x{display:none}}
@media (prefers-reduced-motion:reduce){.tmood-c{transition:none;--py:0px!important}}`;
var st=document.createElement('style');st.textContent=css;document.head.appendChild(st);
/* layout slots: x%, y px, width px, rotate deg, depth */
var SLOTS=[[2,40,250,-4,.10],[24,0,290,2,-.06],[50,70,230,-2,.14],[72,10,270,3,-.04],[10,430,230,3,-.10],[36,410,270,-3,.08],[62,450,240,2,-.12],[82,400,200,-5,.05]];
document.querySelectorAll('[data-tmood]').forEach(function(sec){
  var items;try{items=JSON.parse(sec.getAttribute('data-tmood'))}catch(e){return}
  var title=sec.getAttribute('data-tmood-title')||'MOOD <em>FIELD</em>';
  var note=sec.getAttribute('data-tmood-note')||'The feeling around the project, not the project. AI reference images, not my renders.';
  sec.classList.add('tmood');sec.setAttribute('aria-label','Mood reference images');
  var h='<div class="tmood-hd"><div><p class="tmood-k">// REFERENCE · NOT GEOMETRY</p><h2>'+title+'</h2></div><p class="tmood-note">'+note+'</p></div><div class="tmood-field">';
  var maxB=0;
  items.forEach(function(it,i){var b=SLOTS[i%SLOTS.length],s=[b[0],b[1]+860*Math.floor(i/SLOTS.length),b[2],b[3],b[4]];maxB=Math.max(maxB,s[1]+s[2]*1.25+40);
    h+='<a class="tmood-c" href="'+PG+it.id+'" target="_blank" rel="noopener" data-d="'+s[4]+'" style="--x:'+s[0]+'%;--y:'+s[1]+';--w:'+s[2]+';--r:'+s[3]+'deg;--z:'+(i+1)+'"><figure style="margin:0"><img loading="lazy" decoding="async" src="'+IMG+'t400/'+it.id+'.webp" srcset="'+IMG+'t400/'+it.id+'.webp 400w, '+IMG+'v1600/'+it.id+'.webp 1600w" sizes="(max-width:760px) 45vw, 300px" alt="'+(it.c||'Reference image').replace(/"/g,'')+' (AI image by Tatiana Tsiguleva)"><figcaption><span>'+(it.c||'')+'</span><b>MJ·'+String(i+1).padStart(2,'0')+'</b></figcaption></figure></a>';});
  h+='<i class="tmood-x" style="left:47%;top:30cqw" aria-hidden="true"></i><i class="tmood-x" style="left:92%;top:3cqw" aria-hidden="true"></i><i class="tmood-x" style="left:1%;top:59cqw" aria-hidden="true"></i></div>';
  h+='<div class="tmood-ft"><span>Images: Tatiana Tsiguleva · <a href="https://mjpro.ai" target="_blank" rel="noopener">MJ Pro by ciguleva</a></span><span>AI-generated reference · tap an image for its page</span></div>';
  sec.innerHTML=h;sec.querySelector('.tmood-field').style.setProperty('--h',Math.round(maxB+40));
});
if(matchMedia('(prefers-reduced-motion:reduce)').matches)return;
var cards=[].slice.call(document.querySelectorAll('.tmood-c')),tick=false;
function run(){tick=false;if(innerWidth<=760)return;var vh=innerHeight;cards.forEach(function(c){var r=c.getBoundingClientRect();if(r.bottom<-400||r.top>vh+400)return;var p=(r.top-parseFloat(c.style.getPropertyValue('--py')||0)+r.height/2-vh/2);var v=Math.max(-56,Math.min(56,p*parseFloat(c.dataset.d)));c.style.setProperty('--py',v.toFixed(1)+'px')})}
addEventListener('scroll',function(){if(!tick){tick=true;requestAnimationFrame(run)}},{passive:true});addEventListener('resize',run);run();
})();
