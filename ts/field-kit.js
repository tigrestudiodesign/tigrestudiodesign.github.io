/* TIGRE FIELD KIT · the living isocurve field from the home page, for any page.
   Usage: <script src="../ts/field-kit.js" defer></script>
   - <section data-tigre-field>…</section>  → live stripes behind that block (text keeps clean ground)
       data-tf-mode="coat|pattern|knit"  data-tf-iso="6"  data-tf-dim="1"
   - [data-r]                               → reveal on scroll (fade + rise)
   No libraries. WebGL2 with a quiet fallback. Respects reduced motion and pauses off-screen. */
(function(){
'use strict';
var D=document,W=window,R=D.documentElement;
var RM=matchMedia('(prefers-reduced-motion: reduce)').matches;
var FINE=matchMedia('(hover:hover) and (pointer:fine)').matches;

function theme(){var t=R.dataset.theme;if(t==='light'||t==='dark')return t;return matchMedia('(prefers-color-scheme: light)').matches?'light':'dark'}
function hex(h){h=(h||'').trim();var m=h.match(/rgba?\(([^)]+)\)/);if(m){var a=m[1].split(',').map(parseFloat);return[a[0]/255,a[1]/255,a[2]/255]}
 h=h.replace('#','');if(h.length===3)h=h.split('').map(function(c){return c+c}).join('');if(h.length<6)return[.043,.043,.047];
 return[parseInt(h.slice(0,2),16)/255,parseInt(h.slice(2,4),16)/255,parseInt(h.slice(4,6),16)/255]}
function groundOf(el){var n=el;while(n&&n!==D){var c=getComputedStyle(n).backgroundColor;if(c&&!/rgba\(0, 0, 0, 0\)|transparent/.test(c))return hex(c);n=n.parentElement}
 return theme()==='dark'?hex('#0B0B0C'):hex('#F2EEE6')}

var VS='#version 300 es\nin vec2 p;void main(){gl_Position=vec4(p,0.,1.);}';
var FS='#version 300 es\nprecision highp float;\n'+
'uniform vec2 u_res;uniform float u_t;uniform vec2 u_m;uniform float u_mode;uniform float u_iso;uniform float u_intro;uniform vec3 u_g;uniform vec3 u_i;uniform float u_dim;uniform vec4 u_q[8];out vec4 o;\n'+
'float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}\n'+
'float n(vec2 p){vec2 i=floor(p),f=fract(p);vec2 u=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),u.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),u.x),u.y);}\n'+
'float fbm(vec2 p){float s=0.,a=.5;for(int k=0;k<4;k++){s+=a*n(p);p=p*2.03+vec2(1.7,9.2);a*=.5;}return s;}\n'+
'void main(){vec2 uv=gl_FragCoord.xy/u_res;float ar=u_res.x/u_res.y;vec2 p=vec2(uv.x*ar,uv.y);vec2 m=vec2(u_m.x*ar,u_m.y);float t=u_t*.035;\n'+
' float coat=0.,pat=0.,knit=0.;\n'+
' if(u_mode<.999){vec2 w=vec2(fbm(vec2(p.x*1.4,p.y*2.2)+t),n(vec2(p.x*2.1,p.y*3.3)-t+3.1));coat=p.x+.34*fbm(vec2(p.x*2.2,p.y*1.3)+w*1.3+vec2(0.,t*.5))+.06*sin(p.y*6.+p.x*3.);}\n'+
' vec2 c=vec2(ar*.62,.46);vec2 d=(p-c);d.x*=.62;d.y+=.36*d.x*d.x;if(u_mode>.001&&u_mode<1.999)pat=length(d)*3.2+.08*n(p*3.+t);\n'+
' if(u_mode>1.001)knit=p.y*2.2+.045*sin(p.x*58.)*(.6+.4*sin(p.y*20.))+.05*n(p*4.+t);\n'+
' float f=mix(coat,pat,clamp(u_mode,0.,1.));f=mix(f,knit,clamp(u_mode-1.,0.,1.));\n'+
' float r=length(p-m);f+=.28*exp(-r*r*9.);\n'+
' float s=fract(f*u_iso);float wn=u_mode<.999?fbm(vec2(p.x*3.,p.y*2.4)+7.+t*.3):.5;float wv=mix(smoothstep(.36,.72,wn)*.62,.22,clamp(u_mode,0.,1.));\n'+
' float aa=fwidth(f*u_iso)*1.2;float band=1.-smoothstep(wv*.5-aa,wv*.5+aa,abs(s-.5));\n'+
' float reveal=smoothstep(u_intro*1.25-.25,u_intro*1.25,uv.x+.06*sin(uv.y*30.));band*=1.-reveal;\n'+
' float quiet=0.;for(int k=0;k<8;k++){vec4 q=u_q[k];if(q.z<=q.x)continue;vec2 dq=max(max(q.xy-uv,uv-q.zw),0.);float e=length(dq*vec2(ar,1.));float qq=1.-smoothstep(0.,.12,e);quiet=max(quiet,qq*qq*(3.-2.*qq));}\n'+
' band*=1.-quiet;float ring=smoothstep(.006,0.,abs(r-.018-.004*sin(u_t*2.)))*.9*(1.-reveal)*(1.-quiet);\n'+
' vec3 col=mix(u_g,u_i,band*.9*u_dim);col=mix(col,u_i,ring);o=vec4(col,1.);}';

function Field(host){
 var mode={coat:0,pattern:1,knit:2}[host.dataset.tfMode||'coat'];if(mode===undefined)mode=0;
 var iso=+(host.dataset.tfIso||6),dimBase=+(host.dataset.tfDim||1);
 var cs=getComputedStyle(host);if(cs.position==='static')host.style.position='relative';
 if(cs.overflow==='visible')host.style.overflow='hidden';
 var cv=D.createElement('canvas');cv.className='tf-canvas';cv.setAttribute('aria-hidden','true');
 cv.style.cssText='position:absolute;inset:0;width:100%;height:100%;z-index:0;pointer-events:none;display:block';
 host.insertBefore(cv,host.firstChild);
 [].forEach.call(host.children,function(c){if(c!==cv&&getComputedStyle(c).position==='static'){c.style.position='relative';c.style.zIndex='1'}});
 var gl=null;try{gl=cv.getContext('webgl2',{antialias:false,alpha:false,premultipliedAlpha:false})}catch(e){}
 if(!gl){cv.remove();host.classList.add('tf-no-gl');return null}
 function sh(t,s){var x=gl.createShader(t);gl.shaderSource(x,s);gl.compileShader(x);if(!gl.getShaderParameter(x,gl.COMPILE_STATUS))throw gl.getShaderInfoLog(x);return x}
 var pr;try{pr=gl.createProgram();gl.attachShader(pr,sh(gl.VERTEX_SHADER,VS));gl.attachShader(pr,sh(gl.FRAGMENT_SHADER,FS));gl.linkProgram(pr);if(!gl.getProgramParameter(pr,gl.LINK_STATUS))throw 0}catch(e){cv.remove();host.classList.add('tf-no-gl');return null}
 host.classList.add('tf-live');
 gl.useProgram(pr);var b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);
 var loc=gl.getAttribLocation(pr,'p');gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,2,gl.FLOAT,false,0,0);
 var U={};['u_res','u_t','u_m','u_mode','u_iso','u_intro','u_g','u_i','u_dim','u_q'].forEach(function(k){U[k]=gl.getUniformLocation(pr,k)});
 var dpr=Math.min(W.devicePixelRatio||1,FINE?1.5:1.25),q=FINE?.75:.55;
 var S={mx:.62,my:.45,tx:.62,ty:.45,time:0,intro:RM?1:0,vis:false,last:-1e9};
 var cg=[0,0,0],ci=[1,.24,0];
 function colors(){cg=groundOf(host);ci=theme()==='dark'?hex('#FF3D00'):hex('#E8501F')}
 function size(){var r=host.getBoundingClientRect();cv.width=Math.max(2,Math.round(r.width*dpr*q));cv.height=Math.max(2,Math.round(r.height*dpr*q));gl.viewport(0,0,cv.width,cv.height)}
 size();colors();
 if(W.ResizeObserver)new ResizeObserver(size).observe(host);else addEventListener('resize',size);
 new MutationObserver(function(){setTimeout(colors,30)}).observe(R,{attributes:true,attributeFilter:['data-theme','class']});
 host.addEventListener('pointermove',function(e){if(e.pointerType==='touch')return;var r=host.getBoundingClientRect();S.tx=(e.clientX-r.left)/r.width;S.ty=1-(e.clientY-r.top)/r.height;S.last=performance.now()});
 var QA=new Float32Array(32),qsel=host.dataset.tfQuiet||'h1,h2,h3,p,.btn,a.cta,figure,nav,ul,ol,dl,table,.tag';
 function quiet(){QA.fill(0);var k=0,hr=host.getBoundingClientRect(),pd=14;var els=host.querySelectorAll(qsel);
  for(var i=0;i<els.length&&k<8;i++){var el=els[i];if(el.closest('.tf-canvas'))continue;var r=el.getBoundingClientRect();if(r.width<2||r.bottom<hr.top||r.top>hr.bottom)continue;
   if(el.parentElement&&el.parentElement.closest(qsel)&&host.contains(el.parentElement.closest(qsel))&&el.parentElement.closest(qsel)!==host)continue;
   QA[k*4]=(r.left-hr.left-pd)/hr.width;QA[k*4+1]=1-(r.bottom-hr.top+pd)/hr.height;QA[k*4+2]=(r.right-hr.left+pd)/hr.width;QA[k*4+3]=1-(r.top-hr.top-pd)/hr.height;k++}
  return QA}
 function frame(dt){
  if(!RM)S.time+=dt;S.intro=Math.min(1,S.intro+dt*.55);
  if(!RM&&performance.now()-S.last>2600){S.tx=.6+.18*Math.cos(S.time*.23);S.ty=.48+.16*Math.sin(S.time*.31)}
  var k=1-Math.pow(.0016,dt);S.mx+=(S.tx-S.mx)*k;S.my+=(S.ty-S.my)*k;
  var lt=theme()==='light';
  gl.uniform2f(U.u_res,cv.width,cv.height);gl.uniform1f(U.u_t,S.time);gl.uniform2f(U.u_m,S.mx,S.my);gl.uniform1f(U.u_mode,mode);gl.uniform1f(U.u_iso,iso);gl.uniform1f(U.u_intro,S.intro);
  gl.uniform3fv(U.u_g,cg);gl.uniform3fv(U.u_i,ci);gl.uniform1f(U.u_dim,dimBase*(lt?.72:1)*(RM?.6:1));gl.uniform4fv(U.u_q,quiet());gl.drawArrays(gl.TRIANGLES,0,3)}
 if(W.IntersectionObserver)new IntersectionObserver(function(es){S.vis=es[0].isIntersecting}).observe(host);else S.vis=true;
 return{S:S,frame:frame,colors:colors,host:host}
}

var fields=[];
function boot(){
 [].forEach.call(D.querySelectorAll('[data-tigre-field]'),function(el){var f=Field(el);if(f)fields.push(f)});
 if(fields.length){var t0=performance.now();
  if(RM){setTimeout(function(){fields.forEach(function(f){f.S.intro=1;f.frame(0)})},60)}
  else{(function loop(n){var dt=Math.min((n-t0)/1000,.05);t0=n;if(!D.hidden)fields.forEach(function(f){if(f.S.vis)f.frame(dt)});requestAnimationFrame(loop)})(t0)}}
 var rv=D.querySelectorAll('[data-r]');
 if(rv.length&&!RM&&W.IntersectionObserver){
  var st=D.createElement('style');st.textContent='.tf-r{opacity:0;transform:translateY(28px);transition:opacity .8s cubic-bezier(.16,1,.3,1),transform .8s cubic-bezier(.16,1,.3,1)}.tf-r.tf-in{opacity:1;transform:none}';D.head.appendChild(st);
  var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('tf-in');io.unobserve(e.target)}})},{threshold:.12,rootMargin:'0px 0px -6% 0px'});
  [].forEach.call(rv,function(el){var r=el.getBoundingClientRect();if(r.top<innerHeight*.9)return;el.classList.add('tf-r');io.observe(el)});
 }
 W.TigreField={fields:fields};
}
if(D.readyState==='loading')D.addEventListener('DOMContentLoaded',boot);else boot();
})();
