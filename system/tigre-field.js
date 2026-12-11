/* TIGRE · FIELD (embeddable). The homepage's live coat field, as a section background.
   Put data-field on the section's <img class="stripes"> (the static fallback). When WebGL2 is there, a canvas is
   inserted behind the section, the image hides, and the coat runs: isocurves of a warped noise field, a pointer
   attractor the stripes part around, a comb-in intro, and quiet zones so text always sits on clean ground.
   Same shader as / (index.html), coat stage only. Pauses off-screen; one still frame with reduced motion.
   Used by /full/ (portfolio hero and page headers). Mounts into views a hash router renders later. */
(function(){
if(window.TigreField)return;
var RM=matchMedia('(prefers-reduced-motion: reduce)').matches,FINE=matchMedia('(pointer:fine)').matches;
var VS='#version 300 es\nin vec2 p;void main(){gl_Position=vec4(p,0.,1.);}';
var FS='#version 300 es\nprecision highp float;\n'
+'uniform vec2 u_res;uniform float u_t;uniform vec2 u_m;uniform float u_iso;uniform float u_intro;uniform vec3 u_g;uniform vec3 u_i;uniform float u_dim;uniform vec4 u_q[10];\n'
+'out vec4 o;\n'
+'float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}\n'
+'float n(vec2 p){vec2 i=floor(p),f=fract(p);vec2 u=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),u.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),u.x),u.y);}\n'
+'float fbm(vec2 p){float s=0.,a=.5;for(int k=0;k<4;k++){s+=a*n(p);p=p*2.03+vec2(1.7,9.2);a*=.5;}return s;}\n'
+'void main(){\n'
+' vec2 uv=gl_FragCoord.xy/u_res;float ar=u_res.x/u_res.y;vec2 p=vec2(uv.x*ar,uv.y);vec2 m=vec2(u_m.x*ar,u_m.y);float t=u_t*.035;\n'
+' vec2 w=vec2(fbm(vec2(p.x*1.4,p.y*2.2)+t),n(vec2(p.x*2.1,p.y*3.3)-t+3.1));\n'
+' float f=p.x*1.0+.34*fbm(vec2(p.x*2.2,p.y*1.3)+w*1.3+vec2(0.,t*.5))+.06*sin(p.y*6.+p.x*3.);\n'
+' float r=length(p-m);f+=.28*exp(-r*r*9.);\n'
+' float s=fract(f*u_iso);float wn=fbm(vec2(p.x*3.,p.y*2.4)+7.+t*.3);float wv=smoothstep(.36,.72,wn)*.62;\n'
+' float aa=fwidth(f*u_iso)*1.2;float band=1.-smoothstep(wv*.5-aa,wv*.5+aa,abs(s-.5));\n'
+' float reveal=smoothstep(u_intro*1.25-.25,u_intro*1.25,uv.x+.06*sin(uv.y*30.));band*=1.-reveal;\n'
+' float quiet=0.;for(int k=0;k<10;k++){vec4 q=u_q[k];if(q.z<=q.x)continue;vec2 dq=max(max(q.xy-uv,uv-q.zw),0.);float e=length(dq*vec2(ar,1.));float qq=1.-smoothstep(0.,.045,e);quiet=max(quiet,qq*qq*(3.-2.*qq));}\n'
+' band*=1.-quiet;float vg=smoothstep(1.25,.25,length((uv-vec2(.6,.5))*vec2(1.2,1.)));\n'
+' vec3 col=mix(u_g,u_i,band*(.55+.45*vg)*u_dim);\n'
+' float ring=smoothstep(.006,0.,abs(r-.018-.004*sin(u_t*2.)))*.9;col=mix(col,u_i,ring*(1.-reveal)*(1.-quiet));\n'
+' o=vec4(col,1.);}';
var QSEL='h1,h2,h3,p,dl,table,.btns,.ctas,.who,.stats,.hero-soc,.social,.contact-list,.eyebrow,.ct-me,a.cta,a.btn,button';
var live=[];
function hex(c){var m=/rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)/.exec(c||'');return m?[m[1]/255,m[2]/255,m[3]/255]:[.043,.043,.047]}
function mount(img){
 var sec=img.closest('section,.band')||img.parentElement;if(!sec||sec.__tf)return;sec.__tf=1;
 var cv=document.createElement('canvas');cv.className='tf-cv';cv.setAttribute('aria-hidden','true');
 cv.style.cssText='position:absolute;inset:0;width:100%;height:100%;z-index:-1;pointer-events:none;display:block';
 var gl=null;try{gl=cv.getContext('webgl2',{antialias:false,alpha:false,powerPreference:'high-performance'})}catch(e){}
 if(!gl)return;
 function sh(t,s){var x=gl.createShader(t);gl.shaderSource(x,s);gl.compileShader(x);if(!gl.getShaderParameter(x,gl.COMPILE_STATUS))throw gl.getShaderInfoLog(x);return x}
 var pr;try{pr=gl.createProgram();gl.attachShader(pr,sh(gl.VERTEX_SHADER,VS));gl.attachShader(pr,sh(gl.FRAGMENT_SHADER,FS));gl.linkProgram(pr);if(!gl.getProgramParameter(pr,gl.LINK_STATUS))throw gl.getProgramInfoLog(pr)}catch(e){console.warn('tigre-field',e);return}
 img.parentNode.insertBefore(cv,img);img.style.display='none';
 if(getComputedStyle(sec).position==='static')sec.style.position='relative';
 gl.useProgram(pr);var b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);
 var loc=gl.getAttribLocation(pr,'p');gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,2,gl.FLOAT,false,0,0);
 var U={};['u_res','u_t','u_m','u_iso','u_intro','u_g','u_i','u_dim','u_q'].forEach(function(k){U[k]=gl.getUniformLocation(pr,k)});
 var dpr=Math.min(window.devicePixelRatio||1,FINE?1.5:1.25),q=FINE?.75:.55,slow=0;
 var S={mx:.68,my:.45,tx:.68,ty:.45,time:Math.random()*40,intro:RM?1:0,vis:true,last:-1e9,W:0,H:0};
 function size(){var r=sec.getBoundingClientRect();S.W=Math.max(1,r.width);S.H=Math.max(1,r.height);cv.width=Math.round(S.W*dpr*q);cv.height=Math.round(S.H*dpr*q);gl.viewport(0,0,cv.width,cv.height)}
 size();if('ResizeObserver'in window)new ResizeObserver(function(){size();if(RM)frame(0)}).observe(sec);
 var QA=new Float32Array(40);
 function quiet(){QA.fill(0);var r0=sec.getBoundingClientRect(),pd=8,list=[];
  sec.querySelectorAll(QSEL).forEach(function(el){if(el.closest('.tf-cv'))return;var r=el.getBoundingClientRect();if(r.width<2||r.height<2||r.bottom<r0.top||r.top>r0.bottom)return;
   for(var i=0;i<list.length;i++){var o=list[i];if(r.left>=o.left-1&&r.right<=o.right+1&&r.top>=o.top-1&&r.bottom<=o.bottom+1)return}list.push(r)});
  list.sort(function(a,b){return b.width*b.height-a.width*a.height});
  for(var k=0;k<Math.min(10,list.length);k++){var r=list[k];QA[k*4]=(r.left-pd-r0.left)/r0.width;QA[k*4+1]=1-(r.bottom+pd-r0.top)/r0.height;QA[k*4+2]=(r.right+pd-r0.left)/r0.width;QA[k*4+3]=1-(r.top-pd-r0.top)/r0.height}
  return QA}
 function frame(dt){
  if(!RM)S.time+=dt;
  if(dt>.024){if(++slow>20&&q>.3){q*=.8;size();slow=0}}else slow=Math.max(0,slow-1);
  if(!RM&&performance.now()-S.last>2600){S.tx=.62+.2*Math.cos(S.time*.23);S.ty=.5+.18*Math.sin(S.time*.31)}
  var k=1-Math.pow(.0016,dt||.016);S.mx+=(S.tx-S.mx)*k;S.my+=(S.ty-S.my)*k;
  if(S.intro<1&&!RM)S.intro=Math.min(1,S.intro+dt/1.6);
  var light=document.documentElement.dataset.theme==='light';
  var g=hex(getComputedStyle(sec).backgroundColor);
  gl.uniform2f(U.u_res,cv.width,cv.height);gl.uniform1f(U.u_t,S.time);gl.uniform2f(U.u_m,S.mx,S.my);gl.uniform1f(U.u_iso,6.);
  gl.uniform1f(U.u_intro,S.intro);gl.uniform3fv(U.u_g,g);
  var lum=.3*g[0]+.6*g[1]+.1*g[2];gl.uniform3fv(U.u_i,lum<.5?[1,.24,0]:[.91,.31,.12]);
  gl.uniform1f(U.u_dim,RM?.45:(lum<.5?.9:.72));
  gl.uniform4fv(U.u_q,quiet());gl.drawArrays(gl.TRIANGLES,0,3)}
 if('IntersectionObserver'in window)new IntersectionObserver(function(es){S.vis=es[0].isIntersecting},{threshold:0}).observe(sec);
 var me={sec:sec,S:S,frame:frame,cv:cv};live.push(me);
 if(RM)requestAnimationFrame(function(){frame(0)});
}
addEventListener('pointermove',function(e){if(e.pointerType==='touch')return;for(var i=0;i<live.length;i++){var L=live[i],r=L.sec.getBoundingClientRect();
 if(e.clientY<r.top||e.clientY>r.bottom)continue;L.S.last=performance.now();L.S.tx=(e.clientX-r.left)/r.width;L.S.ty=1-(e.clientY-r.top)/r.height}},{passive:true});
var t0=performance.now();
function loop(t){var dt=Math.min((t-t0)/1000,.05);t0=t;live=live.filter(function(L){return L.cv.isConnected});
 if(!RM)for(var i=0;i<live.length;i++)if(live[i].S.vis&&!document.hidden)live[i].frame(dt);requestAnimationFrame(loop)}
requestAnimationFrame(loop);
function scan(){var l=document.querySelectorAll('img.stripes[data-field]');for(var i=0;i<l.length;i++)if(!l[i].__tf){l[i].__tf=1;mount(l[i])}}
window.TigreField={scan:scan};
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',scan);else scan();
new MutationObserver(function(){scan()}).observe(document.documentElement,{childList:true,subtree:true});
})();
