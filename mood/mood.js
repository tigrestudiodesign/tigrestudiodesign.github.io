/* TIGRE MOOD FIELD: floating collage of AI-generated reference images made for each project by Tigre Studio.
   <section data-tmood='["caption", ...]' data-tmood-slug="trama">: images live in mood/img/<slug>/01.webp ... */
(function(){
var BASE=(document.currentScript&&document.currentScript.src||location.origin+'/mood/mood.js').replace(/mood\.js.*$/,'img/');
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
var SLOTS=[[2,40,250,-4,.10],[25,0,290,2,-.06],[51,70,230,-2,.14],[73,10,270,3,-.04],[6,468,290,3,-.08],[37,480,260,-3,.06],[66,462,300,2,-.08],[1,935,260,-2,.05],[31,935,300,3,-.05],[64,945,280,-3,.06]];
/* 16-image boards: two more rows of three under the first ten */
var SLOTS16=SLOTS.concat([[5,1400,280,2,-.06],[36,1385,290,-2,.05],[67,1410,260,3,-.05],[2,1865,270,-3,.05],[33,1875,280,2,-.06],[65,1860,290,-2,.05]]);
var cards=[];
function build(){document.querySelectorAll('[data-tmood]:not(.tmood)').forEach(function(sec){
  var slug=sec.getAttribute('data-tmood-slug');
  var items;try{items=JSON.parse(sec.getAttribute('data-tmood'))}catch(e){return}
  var title=sec.getAttribute('data-tmood-title')||'MOOD <em>FIELD</em>';
  var note=sec.getAttribute('data-tmood-note')||'The feeling around the project, not the project. AI-generated references, not my renders.';
  sec.classList.add('tmood');sec.setAttribute('aria-label','Mood reference images');
  var h='<div class="tmood-hd"><div><p class="tmood-k">// REFERENCE · NOT GEOMETRY</p><h2>'+title+'</h2></div><p class="tmood-note">'+note+'</p></div><div class="tmood-field">';
  var maxB=0;
  var SL=items.length>10?SLOTS16:SLOTS;items.forEach(function(it,i){var b=SL[i%SL.length],s=[b[0],b[1]+1390*Math.floor(i/SL.length),b[2],b[3],b[4]];maxB=Math.max(maxB,s[1]+s[2]*1.25+40);
    var c=(it||'').replace(/"/g,'&quot;'),n=String(i+1).padStart(2,'0'),u=BASE+slug+'/'+n+'.webp';
    h+='<a class="tmood-c" href="'+u+'" target="_blank" rel="noopener" data-d="'+s[4]+'" style="--x:'+s[0]+'%;--y:'+s[1]+';--w:'+s[2]+';--r:'+s[3]+'deg;--z:'+(i+1)+'"><figure style="margin:0"><img loading="lazy" decoding="async" width="800" height="1000" src="'+u+'" alt="'+c+' (AI-generated reference image)"><figcaption><span>'+c+'</span><b>AI·'+n+'</b></figcaption></figure></a>';});
  h+='<i class="tmood-x" style="left:47%;top:30cqw" aria-hidden="true"></i><i class="tmood-x" style="left:92%;top:3cqw" aria-hidden="true"></i><i class="tmood-x" style="left:1%;top:59cqw" aria-hidden="true"></i></div>';
  h+='<div class="tmood-ft"><span>Moodboard: Henry Ortega · Tigre Studio</span><span>AI-generated reference · tap an image to open it</span></div>';
  sec.innerHTML=h;sec.querySelector('.tmood-field').style.setProperty('--h',Math.round(maxB+40));
});cards=[].slice.call(document.querySelectorAll('.tmood-c'));}
window.TigreMood=function(){build();run()};
build();
var tick=false;
var still=matchMedia('(prefers-reduced-motion:reduce)').matches;
function run(){tick=false;if(still||innerWidth<=760)return;var vh=innerHeight;cards.forEach(function(c){var r=c.getBoundingClientRect();if(r.bottom<-400||r.top>vh+400)return;var p=(r.top-parseFloat(c.style.getPropertyValue('--py')||0)+r.height/2-vh/2);var v=Math.max(-56,Math.min(56,p*parseFloat(c.dataset.d)));c.style.setProperty('--py',v.toFixed(1)+'px')})}
addEventListener('scroll',function(){if(!tick){tick=true;requestAnimationFrame(run)}},{passive:true});addEventListener('resize',run);run();
})();
