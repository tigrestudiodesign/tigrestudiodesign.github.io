/* FOUND FORMS · LIVE RULES
   Each object's rule, rewritten in plain JavaScript so it can run in the page.
   Fills <figure class="live" data-live="…">. Canvas 2D only, no libraries. A bench only draws while it is on screen. */
(function(){
'use strict';
var RM=matchMedia('(prefers-reduced-motion: reduce)').matches,TAU=Math.PI*2;
function light(){return document.documentElement.dataset.theme==='light'}
function rnd(seed){var s=seed>>>0;return function(){s=(s+0x6D2B79F5)>>>0;var t=s;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return((t^t>>>14)>>>0)/4294967296}}
function clamp(v,a,b){return v<a?a:v>b?b:v}
function fmt(n){return Math.round(n).toLocaleString('en-US')}

/* ---------- small 3D: orthographic, painter sorted, two-sided ---------- */
function draw3(c,w,h,V,F,o){
  var cy=Math.cos(o.yaw),sy=Math.sin(o.yaw),cp=Math.cos(o.pitch),sp=Math.sin(o.pitch),n=V.length,P=new Array(n),i,k;
  for(i=0;i<n;i++){var v=V[i],x=v[0]*cy-v[1]*sy,y=v[0]*sy+v[1]*cy;P[i]=[w/2+x*o.s,h*(o.cy||.5)-(v[2]*cp+y*sp)*o.s,y*cp-v[2]*sp]}
  var L=[];
  for(i=0;i<F.length;i++){var f=F[i],d=0;for(k=0;k<f.length;k++)d+=P[f[k]][2];L.push([d/f.length,f])}
  L.sort(function(a,b){return b[0]-a[0]});
  c.lineJoin='round';
  for(i=0;i<L.length;i++){
    f=L[i][1];var a=P[f[0]],b=P[f[1]],e=P[f[2]],q=P[f[f.length-1]];
    var ux=e[0]-a[0],uy=e[1]-a[1],uz=e[2]-a[2],vx=q[0]-b[0],vy=q[1]-b[1],vz=q[2]-b[2];
    if(f.length===3){vx=e[0]-b[0];vy=e[1]-b[1];vz=e[2]-b[2]}
    var ex=ux,ey=uy,ez=uz*o.s,gx=vx,gy=vy,gz=vz*o.s;
    var nx=ey*gz-ez*gy,ny=ez*gx-ex*gz,nz=ex*gy-ey*gx,m=Math.hypot(nx,ny,nz)||1;nx/=m;ny/=m;nz/=m;
    var front=nz*(o.flip||1)>0;if(nz>0){nx=-nx;ny=-ny;nz=-nz}
    var l=clamp(nx*-.45+ny*-.62+nz*-.64,0,1),col=front||!o.back?o.col:o.back,g=Math.pow(Math.max(0,l),22)*(o.gloss||0);
    var t=.34+.74*l,r=clamp(col[0]*t+255*g,0,255)|0,gg=clamp(col[1]*t+255*g,0,255)|0,bb=clamp(col[2]*t+255*g,0,255)|0,s='rgb('+r+','+gg+','+bb+')';
    c.beginPath();c.moveTo(a[0],a[1]);for(k=1;k<f.length;k++)c.lineTo(P[f[k]][0],P[f[k]][1]);c.closePath();
    c.fillStyle=s;c.fill();c.strokeStyle=o.wire||s;c.lineWidth=o.wire?.9:.8;c.stroke();
  }
  return P;
}
/* ---------- hanging net: a ring-and-spoke mesh around one opening ---------- */
var RI=9,SP=36;
function net(){
  var V=[],F=[],E=[],i,j;
  for(i=0;i<=RI;i++)for(j=0;j<SP;j++){
    var a=j/SP*TAU,ro=1+.2*Math.cos(a)+.13*Math.cos(2*a+.5)-.07*Math.sin(3*a),ox=1.1*ro*Math.cos(a)+.1,oy=.78*ro*Math.sin(a),ix=-.5+.22*Math.cos(a),iy=.02+.18*Math.sin(a),t=i/RI;
    V.push([ix+(ox-ix)*t,iy+(oy-iy)*t,0]);
  }
  function id(i,j){return i*SP+(j+SP)%SP}
  for(i=0;i<=RI;i++)for(j=0;j<SP;j++){if(i<RI){E.push([id(i,j),id(i+1,j)]);F.push([id(i,j),id(i+1,j),id(i+1,j+1),id(i,j+1)])}if(i<RI)E.push([id(i,j),id(i,j+1)])}
  E.forEach(function(e){var p=V[e[0]],q=V[e[1]];e.push(Math.hypot(p[0]-q[0],p[1]-q[1]))});
  var A=V.map(function(){return 0}),tot=0;F.forEach(function(f){var a=V[f[0]],b=V[f[1]],c=V[f[2]],d=V[f[3]],s=Math.abs((c[0]-a[0])*(d[1]-b[1])-(c[1]-a[1])*(d[0]-b[0]))/2;tot+=s;f.forEach(function(v){A[v]+=s/4})});A=A.map(function(a){return a*V.length/tot});
  return{V:V,F:F,E:E,A:A,U:V.map(function(){return[0,0,0]}),free:RI*SP,move:1};
}
function relax(N,load,fac){
  var V=N.V,U=N.U,i,m=0;
  for(i=0;i<N.free;i++)U[i][2]+=load*N.A[i];
  for(i=0;i<N.E.length;i++){var e=N.E[i],p=V[e[0]],q=V[e[1]],x=q[0]-p[0],y=q[1]-p[1],z=q[2]-p[2],l=Math.sqrt(x*x+y*y+z*z)||1e-6,d=l-e[2]*fac;
    if(d<=0)continue;var k=.2*d/l;x*=k;y*=k;z*=k;
    U[e[0]][0]+=x;U[e[0]][1]+=y;U[e[0]][2]+=z;U[e[1]][0]-=x;U[e[1]][1]-=y;U[e[1]][2]-=z}
  for(i=0;i<N.free;i++){var u=U[i],v=V[i];u[0]*=.93;u[1]*=.93;u[2]*=.93;v[0]+=u[0];v[1]+=u[1];v[2]+=u[2];m=Math.max(m,Math.abs(u[0])+Math.abs(u[1])+Math.abs(u[2]))}
  N.move=m;
}
function top(N){var m=0;N.V.forEach(function(v){if(v[2]>m)m=v[2]});return m}
/* keep the whole net in frame at any rise, pitch or flip */
function fit(o,w,h,t,f){var y=.98*Math.sin(o.pitch),z=t*Math.cos(o.pitch);o.s=Math.min(w/3.1,h*.9/(z+2*y));o.cy=.5+(Math.max(0,f)-Math.max(0,-f))*z/2*o.s/h;return o}
function tris(F){var o=[];F.forEach(function(f){o.push([f[0],f[1],f[2]],[f[0],f[2],f[3]])});return o}
/* one Catmull-Clark step on a quad mesh with open edges */
function catmull(V,F){
  var n=V.length,out=[],em={},i,k,G=[];
  var fp=F.map(function(f){return[0,1,2].map(function(a){return(V[f[0]][a]+V[f[1]][a]+V[f[2]][a]+V[f[3]][a])/4})});
  F.forEach(function(f,fi){for(var k=0;k<4;k++){var a=f[k],b=f[(k+1)%4],key=a<b?a+'_'+b:b+'_'+a;(em[key]||(em[key]={a:a,b:b,f:[]})).f.push(fi)}});
  var acc=V.map(function(){return{n:0,f:[0,0,0],r:[0,0,0],bn:0,b:[0,0,0]}});
  F.forEach(function(f,fi){f.forEach(function(v){acc[v].n++;for(var a=0;a<3;a++)acc[v].f[a]+=fp[fi][a]})});
  var keys=Object.keys(em),idx=n+F.length;
  keys.forEach(function(q){var e=em[q],A=V[e.a],B=V[e.b],m=[(A[0]+B[0])/2,(A[1]+B[1])/2,(A[2]+B[2])/2];
    [e.a,e.b].forEach(function(v){for(var a=0;a<3;a++)acc[v].r[a]+=m[a];if(e.f.length===1){acc[v].bn++;for(a=0;a<3;a++)acc[v].b[a]+=m[a]}});
    e.i=idx++;e.p=e.f.length===2?[0,1,2].map(function(a){return(A[a]+B[a]+fp[e.f[0]][a]+fp[e.f[1]][a])/4}):m});
  for(i=0;i<n;i++){var c=acc[i];
    out.push(c.bn?[0,1,2].map(function(a){return V[i][a]*.5+c.b[a]*.25}):[0,1,2].map(function(a){return(c.f[a]/c.n+2*c.r[a]/c.n+(c.n-3)*V[i][a])/c.n}))}
  fp.forEach(function(p){out.push(p)});keys.forEach(function(q){out.push(em[q].p)});
  F.forEach(function(f,fi){for(k=0;k<4;k++){var a=f[k],b=f[(k+1)%4],z=f[(k+3)%4],e1=em[a<b?a+'_'+b:b+'_'+a].i,e0=em[a<z?a+'_'+z:z+'_'+a].i;G.push([a,e1,n+fi,e0])}});
  return{V:out,F:G};
}
function rim(c,P,ids,col,w){c.beginPath();ids.forEach(function(i,k){k?c.lineTo(P[i][0],P[i][1]):c.moveTo(P[i][0],P[i][1])});c.closePath();c.strokeStyle=col;c.lineWidth=w;c.stroke()}
function ring(i){var a=[];for(var j=0;j<SP;j++)a.push(i*SP+j);return a}

var HOT='#FF5A1F';
/* ---------- the eight rules. init · step (true while moving) · draw · read ---------- */
var R={
coral:{t:'GROW IT, THEN STOP IT',run:1,
  label:'A closed curve growing into a coral shape',
  seg:['seed',['CIRCLE','FREE CURVE']],
  sl:[['width','BRANCH WIDTH',6,13,.5,8.5,function(v){return v.toFixed(1)}]],
  init:function(S){S.r=rnd(S.seed?11:4);S.x=[];S.y=[];var n=70,i;for(i=0;i<n;i++){var a=i/n*TAU,q=S.seed?24+9*Math.cos(2*a+.6)+6*Math.sin(3*a):22;S.x.push(Math.cos(a)*q);S.y.push(Math.sin(a)*q)}S.vx=S.x.map(function(){return 0});S.vy=S.vx.slice();S.L0=0;S.done=0;S.k=0;S.ext=24},
  step:function(S){
    for(var rep=0;rep<4&&!S.done;rep++){
      var x=S.x,y=S.y,n=x.length,R=S.width,R2=R*R,e=R*.42,g=new Map(),i,j,k,fx=new Float64Array(n),fy=new Float64Array(n);
      for(i=0;i<n;i++){k=Math.floor(x[i]/R)*4096+Math.floor(y[i]/R);var b=g.get(k);b?b.push(i):g.set(k,[i])}
      for(i=0;i<n;i++){var cx=Math.floor(x[i]/R),cy=Math.floor(y[i]/R);
        for(var a=-1;a<2;a++)for(var d=-1;d<2;d++){b=g.get((cx+a)*4096+cy+d);if(!b)continue;for(k=0;k<b.length;k++){j=b[k];if(j===i)continue;var gap=Math.abs(i-j);if(gap<3||gap>n-3)continue;var dx=x[i]-x[j],dy=y[i]-y[j],q=dx*dx+dy*dy;if(q<R2&&q>1e-9){q=Math.sqrt(q);var f=(R-q)/q*.22;fx[i]+=dx*f;fy[i]+=dy*f}}}
        var p=(i+n-1)%n,s=(i+1)%n,mx=(x[p]+x[s])/2-x[i],my=(y[p]+y[s])/2-y[i];fx[i]+=mx*.32;fy[i]+=my*.32;
        [p,s].forEach(function(o){var ux=x[o]-x[i],uy=y[o]-y[i],l=Math.hypot(ux,uy)||1e-6,t=(l-e)/l*.22;fx[i]+=ux*t;fy[i]+=uy*t});
      }
      var nx=[],ny=[],ext=0,len=0,l;
      for(i=0;i<n;i++){var m=Math.hypot(fx[i],fy[i]),lim=R*.16;if(m>lim){fx[i]*=lim/m;fy[i]*=lim/m}x[i]+=fx[i];y[i]+=fy[i]}
      for(i=0;i<n;i++){s=(i+1)%n;l=Math.hypot(x[s]-x[i],y[s]-y[i]);len+=l;nx.push(x[i]);ny.push(y[i]);ext=Math.max(ext,Math.hypot(x[i]*.72,y[i]));
        if(l>e*1.5||(l>e*.55&&S.r()<.012)){nx.push((x[i]+x[s])/2+(S.r()-.5)*.3);ny.push((y[i]+y[s])/2+(S.r()-.5)*.3)}}
      S.x=nx;S.y=ny;S.len=len;S.ext=ext;if(!S.L0)S.L0=len;
      if(ext>108||nx.length>3400)S.done=1;
    }
    return!S.done},
  draw:function(S,c,w,h){var s=h*.47/112,x=S.x,y=S.y,n=x.length;c.save();c.translate(w/2,h/2);c.scale(s,s);
    c.beginPath();c.moveTo((x[n-1]+x[0])/2,(y[n-1]+y[0])/2);for(var i=0;i<n;i++){var j=(i+1)%n;c.quadraticCurveTo(x[i],y[i],(x[i]+x[j])/2,(y[i]+y[j])/2)}c.closePath();
    c.fillStyle=S.seed?'#7EC3E6':'#FF5A3C';c.fill();c.strokeStyle=light()?'rgba(11,11,12,.55)':'rgba(255,255,255,.5)';c.lineWidth=.6/s*1.2;c.stroke();c.restore()},
  read:function(S){return fmt(S.x.length)+' POINTS · CURVE ×'+((S.len||1)/(S.L0||1)).toFixed(1)+(S.done?' · FULL SIZE':'')}},
shells:{t:'ONE NET, THREE FINISHES',orbit:1,
  label:'A relaxed shell shown as a raw mesh, as quads and subdivided',
  seg:['mode',['EX4 RAW','EX5 QUADS','EX6 SMOOTH']],def:{mode:0},
  sl:[['load','LOAD',20,100,1,62,function(v){return v+' %'}]],
  init:function(S,soft){if(!S.N||!soft)S.N=net();S.N.move=1;S.yaw=S.yaw==null?.75:S.yaw;S.pitch=S.pitch==null?.6:S.pitch;S.cc=null},
  step:function(S){for(var i=0;i<5;i++)relax(S.N,S.load*.000016,1);S.cc=null;return S.N.move>.00025},
  draw:function(S,c,w,h){var N=S.N,o=fit({yaw:S.yaw,pitch:S.pitch,flip:1},w,h,top(S.N),1),P,V=N.V,F=N.F;
    if(S.mode===0){o.col=[190,58,48];o.wire='rgba(150,215,235,.75)';F=tris(F);P=draw3(c,w,h,V,F,o);rim(c,P,ring(RI),HOT,2);rim(c,P,ring(0),HOT,2)}
    else if(S.mode===1){o.col=[250,190,30];o.wire='rgba(70,45,0,.28)';o.gloss=.5;P=draw3(c,w,h,V,F,o);rim(c,P,ring(RI),HOT,2);rim(c,P,ring(0),HOT,2)}
    else{if(!S.cc){var a=catmull(V,F);S.cc=S.N.move>.004?a:catmull(a.V,a.F)}o.col=[158,217,180];o.gloss=.18;draw3(c,w,h,S.cc.V,S.cc.F,o)}
    S.nf=S.mode===2?S.cc.F.length:F.length},
  read:function(S){return fmt(S.nf||0)+(S.mode===0?' TRIANGLES':' QUADS')+' · RISE '+(top(S.N)*100/2.4).toFixed(0)+' % OF LENGTH'}},
oculus:{t:'HANG IT, FLIP IT',orbit:1,
  label:'A net hanging from its edge, then flipped into a standing shell',
  seg:['up',['HANGING','STANDING']],def:{up:1},
  sl:[['fac','NET LENGTH',100,160,1,118,function(v){return'×'+(v/100).toFixed(2)}]],
  init:function(S,soft){if(!S.N||!soft){S.N=net()}S.N.move=1;if(S.f==null||!soft)S.f=-1;S.yaw=S.yaw==null?.6:S.yaw;S.pitch=S.pitch==null?.46:S.pitch},
  step:function(S){for(var i=0;i<5;i++)relax(S.N,.0007,S.fac/100);var settled=S.N.move<.0006,go=S.up?(settled||S.flipped?1:-1):-1;if(S.up&&settled)S.flipped=1;S.f+=(go-S.f)*(RM?1:.09);if(Math.abs(go-S.f)<.004)S.f=go;return!settled||S.f!==go},
  draw:function(S,c,w,h){var f=S.f,V=S.N.V.map(function(v){return[v[0],v[1],v[2]*f]}),o=fit({yaw:S.yaw,pitch:S.pitch,col:[238,234,226],back:[176,170,160],flip:-1},w,h,top(S.N),f);
    var m=catmull(V,S.N.F),P=draw3(c,w,h,m.V,m.F,o);rim(c,P,ring(RI),HOT,2.4);rim(c,P,ring(0),HOT,2.4)},
  read:function(S){return(S.f>0?'STANDING':'HANGING')+' · '+(S.f>0?'RISE ':'SAG ')+(top(S.N)*100/2.4).toFixed(0)+' % OF LENGTH'}},
clusters:{t:'PULL THE BEADS TOGETHER',
  label:'Beads pulled into packed clusters inside a tray',again:'NEW SCATTER',
  sl:[['snap','SNAP RANGE',11,40,1,24,function(v){return(v/10).toFixed(1)+' Ø'}]],
  init:function(S,soft){if(soft&&S.p){S.n=0;S.q=1;return}S.sd=(S.sd||6)+1;var r=rnd(S.sd*97);S.p=[];for(var i=0;i<130;i++)S.p.push([14+r()*272,12+r()*156,0,0]);S.n=0;S.q=1},
  step:function(S){var p=S.p,D=10,R=S.snap,i,j,k;S.n++;
    for(k=0;k<2;k++){var m=0;
      for(i=0;i<p.length;i++)for(j=i+1;j<p.length;j++){var x=p[j][0]-p[i][0],y=p[j][1]-p[i][1],d=x*x+y*y;if(d>R*R||d<1e-9)continue;d=Math.sqrt(d);if(d>D+.02){var f=.012*Math.min(1,(d-D)/4)/d*D;p[i][2]+=x*f;p[i][3]+=y*f;p[j][2]-=x*f;p[j][3]-=y*f}}
      for(i=0;i<p.length;i++){var a=p[i];a[2]*=.8;a[3]*=.8;a[0]+=a[2];a[1]+=a[3]}
      for(var it=0;it<3;it++)for(i=0;i<p.length;i++){for(j=i+1;j<p.length;j++){x=p[j][0]-p[i][0];y=p[j][1]-p[i][1];d=x*x+y*y;if(d<D*D){d=Math.sqrt(d)||.01;f=(D-d)/d/2;x*=f;y*=f;p[i][0]-=x;p[i][1]-=y;p[j][0]+=x;p[j][1]+=y}}p[i][0]=clamp(p[i][0],9,291);p[i][1]=clamp(p[i][1],9,171)}
      for(i=0;i<p.length;i++)m=Math.max(m,Math.abs(p[i][2])+Math.abs(p[i][3]))}
    /* union-find: beads that touch are one cluster */
    var u=p.map(function(_,i){return i});function fd(i){while(u[i]!==i)i=u[i]=u[u[i]];return i}
    for(i=0;i<p.length;i++)for(j=i+1;j<p.length;j++){x=p[j][0]-p[i][0];y=p[j][1]-p[i][1];if(x*x+y*y<126)u[fd(i)]=fd(j)}
    var ct={};p.forEach(function(_,i){var r=fd(i);ct[r]=(ct[r]||0)+1});S.sz=Object.keys(ct).map(function(q){return ct[q]}).sort(function(a,b){return b-a});
    return S.n<420&&(S.n<20||m>.02)},
  draw:function(S,c,w,h){var s=Math.min(w/316,h/196);c.save();c.translate((w-300*s)/2,(h-180*s)/2);c.scale(s,s);
    c.fillStyle=light()?'#fff':'#e9e7e1';c.strokeStyle=light()?'#0b0b0c':'#fff';c.lineWidth=1;c.beginPath();c.roundRect?c.roundRect(0,0,300,180,7):c.rect(0,0,300,180);c.fill();c.stroke();
    S.p.forEach(function(a){c.fillStyle='rgba(60,10,16,.22)';c.beginPath();c.arc(a[0]+1.8,a[1]+2.4,5,0,TAU);c.fill()});
    S.p.forEach(function(a){var g=c.createRadialGradient(a[0]-1.7,a[1]-2,.3,a[0],a[1],5);g.addColorStop(0,'#ffd9d6');g.addColorStop(.2,'#d8283a');g.addColorStop(.72,'#8e0f1b');g.addColorStop(1,'#4b0510');c.fillStyle=g;c.beginPath();c.arc(a[0],a[1],4.95,0,TAU);c.fill()});c.restore()},
  read:function(S){var z=S.sz||[],k=z.filter(function(n){return n>2}).length;return'130 BEADS · '+k+' CLUSTERS · LARGEST '+(z[0]||1)}},
ripple:{t:'DROP IT IN',orbit:1,
  label:'A plate rippled by the distance to one or two drops',
  seg:['drops',['ONE DROP','TWO DROPS']],
  sl:[['freq','WAVES',2,9,.5,5,function(v){return v.toFixed(1)}],['amp','HEIGHT',0,100,1,55,function(v){return v+' %'}]],
  init:function(S){if(S.yaw==null){S.yaw=.62;S.pitch=.62}},step:function(){return false},
  draw:function(S,c,w,h){var n=46,V=[],F=[],i,j,A=S.drops?[[-.55,-.4],[.6,.45]]:[[0,0]],zm=0;
    for(i=0;i<=n;i++)for(j=0;j<=n;j++){var x=i/n*2-1,y=j/n*2-1,z=0;A.forEach(function(a){var d=Math.hypot(x-a[0],y-a[1]);z+=Math.cos(d*S.freq*Math.PI)*Math.max(0,1-d/1.45)});z*=S.amp/100*.26/A.length;zm=Math.max(zm,Math.abs(z));V.push([x,y,z])}
    for(i=0;i<n;i++)for(j=0;j<n;j++){var a=i*(n+1)+j;F.push([a,a+n+1,a+n+2,a+1])}
    draw3(c,w,h,V,F,{yaw:S.yaw,pitch:S.pitch,s:Math.min(w/3,h/2.05),col:[255,106,26],back:[190,66,10],gloss:.55})},
  read:function(S){return fmt(47*47)+' VERTICES · MOVED IN Z ONLY'}},
vase:{t:'SAME RULE, NEW MESH',orbit:1,
  label:'A vase rippled along its surface normals',
  sl:[['freq','WAVES',0,7,.5,3.5,function(v){return v.toFixed(1)}],['amp','DEPTH',0,100,1,30,function(v){return v+' %'}]],
  init:function(S){if(S.yaw==null){S.yaw=.5;S.pitch=.42}},step:function(){return false},
  draw:function(S,c,w,h){var nu=84,nv=36,V=[],F=[],i,j,at=[.95,-.35,.5];
    function pr(t){/* profile: base, belly, shoulder, lip, then inside */var k=[[.34,-.62],[.74,-.42],[.98,-.05],[.9,.34],[.6,.56],[.42,.53],[.4,.3]],q=t*(k.length-1),a=Math.min(k.length-2,Math.floor(q)),u=q-a,p0=k[Math.max(0,a-1)],p1=k[a],p2=k[a+1],p3=k[Math.min(k.length-1,a+2)];
      return[0,1].map(function(d){return .5*(2*p1[d]+(p2[d]-p0[d])*u+(2*p0[d]-5*p1[d]+4*p2[d]-p3[d])*u*u+(3*p1[d]-p0[d]-3*p2[d]+p3[d])*u*u*u)})}
    for(j=0;j<=nv;j++){var t=j/nv,p=pr(t),q0=pr(Math.max(0,t-.01)),q1=pr(Math.min(1,t+.01)),tx=q1[0]-q0[0],tz=q1[1]-q0[1],m=Math.hypot(tx,tz)||1,nr=tz/m,nz=-tx/m;
      for(i=0;i<nu;i++){var a=i/nu*TAU,x=p[0]*Math.cos(a),y=p[0]*Math.sin(a),z=p[1],d=Math.hypot(x-at[0],y-at[1],z-at[2]),f=Math.sin(d*S.freq*Math.PI)*S.amp/100*.13*Math.max(0,1-d/2.6);V.push([x+nr*Math.cos(a)*f,y+nr*Math.sin(a)*f,z+nz*f])}}
    for(j=0;j<nv;j++)for(i=0;i<nu;i++)F.push([j*nu+i,j*nu+(i+1)%nu,(j+1)*nu+(i+1)%nu,(j+1)*nu+i]);
    draw3(c,w,h,V,F,{yaw:S.yaw,pitch:S.pitch,s:Math.min(w/2.5,h/1.85),cy:.5,col:[242,163,192],gloss:.32})},
  read:function(S){return fmt(84*37)+' VERTICES · MOVED ALONG NORMALS'}},
rods:{t:'REPEAT ONE STEP',
  label:'A row of rods, each one a shortened and turned copy of the last',
  sl:[['n','PASSES',1,16,1,11,function(v){return v}],['f','SHORTEN',60,95,1,80,function(v){return'×'+(v/100).toFixed(2)}],['a','TURN',0,12,.5,5,function(v){return v+'°'}]],
  init:function(){},step:function(){return false},
  draw:function(S,c,w,h){var L=100,x=0,y=0,A=0,Q=[],i,b=[1e9,1e9,-1e9,-1e9];
    for(i=0;i<=S.n;i++){var q=[x,y,x+L*Math.cos(A),y-L*Math.sin(A)];Q.push(q);b=[Math.min(b[0],q[0],q[2]),Math.min(b[1],q[1],q[3]),Math.max(b[2],q[0],q[2]),Math.max(b[3],q[1],q[3])];x+=L*.5;y-=24*Math.pow(S.f/100,i*.3);L*=S.f/100;A+=S.a*Math.PI/180}
    var s=Math.min((w-56)/(b[2]-b[0]),(h-44)/Math.max(30,b[3]-b[1]),2.6);S.last=Math.pow(S.f/100,S.n);
    c.save();c.translate(w/2-(b[0]+b[2])/2*s,h/2-(b[1]+b[3])/2*s);c.lineCap='butt';
    Q.forEach(function(q){var ax=q[0]*s,ay=q[1]*s,bx=q[2]*s,by=q[3]*s,l=Math.hypot(bx-ax,by-ay),ux=(bx-ax)/l,uy=(by-ay)/l,t=Math.min(8,l*.4);
      c.strokeStyle='#8a6a24';c.lineWidth=8;c.beginPath();c.moveTo(ax,ay);c.lineTo(bx,by);c.stroke();
      c.strokeStyle='#d9b35a';c.lineWidth=4;c.beginPath();c.moveTo(ax,ay-1);c.lineTo(bx,by-1);c.stroke();
      c.strokeStyle=HOT;c.lineWidth=8;c.beginPath();c.moveTo(bx-ux*t,by-uy*t);c.lineTo(bx,by);c.stroke()});c.restore()},
  read:function(S){return(S.n+1)+' RODS · LAST ONE '+((S.last||1)*100).toFixed(0)+' % OF THE FIRST'}},
sierpinski:{t:'SAME STEP, EVERY TRIANGLE',
  label:'A triangle with its centre removed again and again',
  sl:[['n','PASSES',0,7,1,5,function(v){return v}]],
  init:function(){},step:function(){return false},
  draw:function(S,c,w,h){var W=Math.min(w-40,(h-36)*2.05),H=W/2.05*.96,x=(w-W)/2,y=(h-H)/2;c.fillStyle=light()?'#1e1e20':'#F2EEE6';c.beginPath();
    (function t(a,b,d,n){if(!n){c.moveTo(a[0],a[1]);c.lineTo(b[0],b[1]);c.lineTo(d[0],d[1]);c.closePath();return}
      function m(p,q){return[(p[0]+q[0])/2,(p[1]+q[1])/2]}var ab=m(a,b),bd=m(b,d),da=m(d,a);t(a,ab,da,n-1);t(ab,b,bd,n-1);t(da,bd,d,n-1)})([x,y+H],[x+W*.5,y],[x+W,y+H],S.n);c.fill();
    c.strokeStyle=HOT;c.lineWidth=1.5;c.beginPath();c.moveTo(x,y+H);c.lineTo(x+W*.5,y);c.lineTo(x+W,y+H);c.closePath();c.stroke()},
  read:function(S){return fmt(Math.pow(3,S.n))+(S.n?' TRIANGLES · ':' TRIANGLE · ')+(Math.pow(.75,S.n)*100).toFixed(0)+' % OF THE PLATE LEFT'}}
};

/* ---------- bench: header, canvas, controls ---------- */
function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e}
document.querySelectorAll('[data-live]').forEach(function(fig){
  var key=fig.dataset.live,r=R[key];if(!r)return;
  var S=Object.assign({},r.def),hd=el('div','lv-h'),cv=el('canvas'),c=cv.getContext('2d'),bar=el('div','lv-c'),out=el('p','lv-r'),vis=false,raf=0,moving=true,dirty=true,W=0,H=0,paused=false,go=null,re2=null;
  hd.appendChild(el('b','','LIVE RULE'));hd.appendChild(el('span','',r.t));
  cv.setAttribute('role','img');cv.setAttribute('aria-label',r.label);
  if(r.seg){S[r.seg[0]]=S[r.seg[0]]||0;var g=el('div','lv-s');g.setAttribute('role','group');g.setAttribute('aria-label',r.t);
    r.seg[1].forEach(function(n,i){var b=el('button','',n);b.type='button';b.setAttribute('aria-pressed',i===S[r.seg[0]]);b.onclick=function(){S[r.seg[0]]=i;[].forEach.call(g.children,function(q,k){q.setAttribute('aria-pressed',k===i)});if(key==='coral')fresh();else kick()};g.appendChild(b)});bar.appendChild(g)}
  (r.sl||[]).forEach(function(d){S[d[0]]=d[5];var l=el('label','lv-k'),n=el('span','',d[1]),i=el('input'),v=el('output','',d[6](d[5]));i.type='range';i.min=d[2];i.max=d[3];i.step=d[4];i.value=d[5];i.setAttribute('aria-label',d[1]+', '+r.label);
    i.oninput=function(){S[d[0]]=+i.value;v.textContent=d[6](+i.value);if(key==='coral'){if(S.done)fresh();else dirty=true}else{r.init(S,true);kick()}};l.appendChild(n);l.appendChild(i);l.appendChild(v);bar.appendChild(l)});
  if(r.run||r.again){var br=el('div','lv-b');
    if(r.run){go=el('button','hot','STOP');go.type='button';go.onclick=function(){if(S.done)return fresh();paused=!paused;state();kick()};br.appendChild(go)}
    var re=el('button','',r.again||'START AGAIN');re.type='button';re.onclick=fresh;re2=re;br.appendChild(re);bar.appendChild(br)}
  fig.appendChild(hd);fig.appendChild(cv);fig.appendChild(out);fig.appendChild(bar);
  function state(){if(re2&&r.run)re2.hidden=!!S.done;if(go)go.textContent=S.done?'GROW AGAIN':paused?'KEEP GROWING':'STOP'}
  function fresh(){paused=false;r.init(S);state();kick()}
  function kick(){moving=true;dirty=true;if(vis&&!raf)raf=requestAnimationFrame(frame)}
  function size(){var b=cv.getBoundingClientRect(),d=Math.min(2,devicePixelRatio||1);W=cv.clientWidth;H=cv.clientHeight;cv.width=Math.round(W*d);cv.height=Math.round(H*d);c.setTransform(d,0,0,d,0,0);c.clearRect(0,0,W,H);r.draw(S,c,W,H);out.textContent=r.read(S);if(vis&&moving)kick()}
  function frame(){raf=0;if(!W)return;
    if(moving&&!paused){if(RM){var n=0;while(r.step(S)&&n++<900);moving=false}else moving=r.step(S);dirty=true;if(!moving)state()}
    if(dirty){c.clearRect(0,0,W,H);r.draw(S,c,W,H);out.textContent=r.read(S);dirty=false}
    if(vis&&moving&&!paused)raf=requestAnimationFrame(frame)}
  r.init(S);
  if(r.orbit){cv.classList.add('orb');var px=null,py;hd.appendChild(el('i','','DRAG TO TURN'));
    cv.addEventListener('pointerdown',function(e){px=e.clientX;py=e.clientY;cv.setPointerCapture(e.pointerId)});
    cv.addEventListener('pointermove',function(e){if(px===null)return;S.yaw+=(e.clientX-px)*.01;S.pitch=clamp(S.pitch+(e.clientY-py)*.006,.12,1.35);px=e.clientX;py=e.clientY;dirty=true;if(!raf)raf=requestAnimationFrame(frame)});
    ['pointerup','pointercancel'].forEach(function(t){cv.addEventListener(t,function(){px=null})})}
  new ResizeObserver(size).observe(cv);
  new IntersectionObserver(function(es){vis=es[es.length-1].isIntersecting;if(vis&&(moving||dirty)&&!raf)raf=requestAnimationFrame(frame)},{rootMargin:'320px 0px'}).observe(cv);
  new MutationObserver(function(){dirty=true;if(vis&&!raf)raf=requestAnimationFrame(frame)}).observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});
});
})();
