/* ONE STROKE · live labs (Tigre Studio) — grow · derby · orbit */
(function(){
const HOT='#ff3d00',INK='#f1f0ec',MUT='#77766f';
const D=window.OSDATA; if(!D) return;
const $=s=>document.querySelector(s);
const dec16=(b)=>{const s=atob(b),u=new Uint8Array(s.length);for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i);return new Int16Array(u.buffer)};
const dec8=(b,signed)=>{const s=atob(b),u=new Uint8Array(s.length);for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i);return signed?new Int8Array(u.buffer):u};
function cvFit(cv){const r=cv.getBoundingClientRect(),d=Math.min(devicePixelRatio||1,2);cv.width=Math.max(1,r.width*d|0);cv.height=Math.max(1,r.height*d|0);const x=cv.getContext('2d');x.setTransform(d,0,0,d,0,0);return[x,r.width,r.height]}
function mkSlider(box,id,label,min,max,step,val,fmt){fmt=fmt||(v=>v);const w=document.createElement('div');w.className='rng';w.innerHTML=`<label for="${id}">${label}<output></output></label><input type="range" id="${id}" min="${min}" max="${max}" step="${step}" value="${val}">`;box.appendChild(w);const inp=w.querySelector('input'),o=w.querySelector('output');const up=()=>{o.textContent=fmt(+inp.value);inp.style.setProperty('--p',((inp.value-min)/(max-min)*100)+'%')};inp.addEventListener('input',up);up();return inp}
function mkBtns(box,list){const d=document.createElement('div');d.className='btns';d.innerHTML=list.map(([id,t,c])=>`<button type="button" class="btn ${c||''}" id="${id}">${t}</button>`).join('');box.appendChild(d)}
function mkRead(box){const p=document.createElement('p');p.className='readout';box.appendChild(p);return p}
const T=s=>(window.LANG==='en'&&typeof TT==='function')?TT(s):s;
function bbox(P){let a=1e9,b=1e9,c=-1e9,d=-1e9;for(const[x,y]of P){a=Math.min(a,x);b=Math.min(b,y);c=Math.max(c,x);d=Math.max(d,y)}return[a,b,c,d]}
function inPoly(x,y,P){let c=false;for(let i=0,j=P.length-1;i<P.length;j=i++){const[xi,yi]=P[i],[xj,yj]=P[j];if(((yi>y)!=(yj>y))&&(x<(xj-xi)*(y-yi)/(yj-yi)+xi))c=!c}return c}
function arcLen(P){const s=[0];for(let i=1;i<P.length;i++)s.push(s[i-1]+Math.hypot(P[i][0]-P[i-1][0],P[i][1]-P[i-1][1]));return s}
function atLen(P,l){const s=arcLen(P);l=Math.max(0,Math.min(l,s[s.length-1]));let i=1;while(i<s.length-1&&s[i]<l)i++;const t=(l-s[i-1])/((s[i]-s[i-1])||1);return[P[i-1][0]+(P[i][0]-P[i-1][0])*t,P[i-1][1]+(P[i][1]-P[i-1][1])*t]}
const nz=v=>{const m=Math.hypot(v[0],v[1])||1;return[v[0]/m,v[1]/m]};
function nearestI(P,q){let b=0,bd=1e18;P.forEach((p,i)=>{const d=(p[0]-q[0])**2+(p[1]-q[1])**2;if(d<bd){bd=d;b=i}});return b}
function onVisible(el,fn){let last=null;const chk=()=>{const r=el.getBoundingClientRect(),v=r.bottom>0&&r.top<innerHeight&&r.width>0;if(v!==last){last=v;fn(v)}};addEventListener('scroll',chk,{passive:true});addEventListener('resize',chk);setInterval(chk,500);chk()}

/* ---------------- LAB A · GROW ---------------- */
function labGrow(root){
 const cv=root.querySelector('canvas'),ctrl=root.querySelector('.ctrl');
 let REG=D.region,side=0; let [bx0,by0,bx1,by1]=bbox(D.region.concat(D.regionMed||[]));
 let B=[];function mkB(){B=[];for(let i=0;i<REG.length;i++){const a=REG[i],b=REG[(i+1)%REG.length];const n=Math.max(1,Math.ceil(Math.hypot(b[0]-a[0],b[1]-a[1])/1.2));for(let k=0;k<n;k++)B.push([a[0]+(b[0]-a[0])*k/n,a[1]+(b[1]-a[1])*k/n])}}mkB();
 const heel=atLen(D.bclC,32); heel[0]+=14;
 let ATT=[{p:heel,R:42,w:1,lab:'CONTRAFUERTE'}].concat(D.holes.map((h,i)=>({p:[h[0],h[1]],R:15,w:.9,lab:i==0?'OJALERA':''})));
 ATT.push({p:[D.A[0]-30,D.A[1]-8],R:30,w:.55,lab:'PUNTERA'});
 const sMin=mkSlider(ctrl,'osgMin','Separación mínima (mm)',.6,2.5,.1,1.0,v=>v.toFixed(1));
 const sMax=mkSlider(ctrl,'osgMax','Separación máxima (mm)',2.5,7,.1,4.2,v=>v.toFixed(1));
 const sCap=mkSlider(ctrl,'osgCap','Nodos máximos',600,4000,100,2600);
 mkBtns(ctrl,[['osgPlay','Pausa','hot'],['osgReset','Reiniciar'],['osgHeat','Mapa'],['osgAdd','+ Atractor'],['osgSide','Lado medial'],['osgSvg','Exportar SVG']]);
 const rd=mkRead(ctrl);
 let x,W,H,sc,ox,oy,heat=true,run=true,it=0,P,heatImg=null,drag=-1,vis=false,raf=0;
 const toS=(p)=>[ox+(p[0]-bx0)*sc, oy+(by1-p[1])*sc], toW=(X,Y)=>[(X-ox)/sc+bx0, by1-(Y-oy)/sc];
 function layout(){[x,W,H]=cvFit(cv);sc=Math.min((W-24)/(bx1-bx0),(H-24)/(by1-by0));ox=(W-(bx1-bx0)*sc)/2;oy=(H-(by1-by0)*sc)/2;heatImg=null}
 const dens=(px,py)=>{let d=0;for(const a of ATT){const q=((px-a.p[0])**2+(py-a.p[1])**2)/(a.R*a.R);d=Math.max(d,a.w*Math.exp(-q))}return d};
 const rad=(px,py)=>{const a=+sMin.value,b=+sMax.value;return a+(b-a)*(1-dens(px,py))};
 function seed(){P=[];const c=[(bx0+bx1)/2,(by0+by1)/2-5];for(let i=0;i<40;i++){const t=i/40*Math.PI*2;P.push([c[0]+5*Math.cos(t),c[1]+5*Math.sin(t)])}it=0}
 function mkHeat(){const c=document.createElement('canvas'),s=3;c.width=Math.ceil(W/s);c.height=Math.ceil(H/s);const g=c.getContext('2d'),im=g.createImageData(c.width,c.height);
  for(let j=0;j<c.height;j++)for(let i=0;i<c.width;i++){const[wx,wy]=toW(i*s+1,j*s+1);const k=(j*c.width+i)*4;if(!inPoly(wx,wy,REG)){im.data[k+3]=0;continue}const d=dens(wx,wy);
   im.data[k]=27+d*228;im.data[k+1]=27+d*(d>.6?120:34);im.data[k+2]=27+d*(d>.6?150:-27);im.data[k+3]=150}
  g.putImageData(im,0,0);heatImg=c}
 function step(){const n=P.length,cell=2*(+sMax.value),G=new Map(),key=(a,b)=>a*73856093^b*19349663;
  const r=P.map(p=>rad(p[0],p[1]));const F=P.map(()=>[0,0]);
  for(let i=0;i<n;i++){const k=key(Math.floor(P[i][0]/cell),Math.floor(P[i][1]/cell));let a=G.get(k);if(!a)G.set(k,a=[]);a.push(i)}
  for(let i=0;i<n;i++){const p=P[i],a=P[(i+1)%n],b=P[(i-1+n)%n];
   for(const q of[a,b]){const dx=q[0]-p[0],dy=q[1]-p[1],L=Math.hypot(dx,dy)+1e-9,f=.3*(L-.5*r[i])/L;F[i][0]+=dx*f;F[i][1]+=dy*f}
   F[i][0]+=.15*((a[0]+b[0])/2-p[0]);F[i][1]+=.15*((a[1]+b[1])/2-p[1]);
   const cx=Math.floor(p[0]/cell),cy=Math.floor(p[1]/cell);
   for(let u=-1;u<=1;u++)for(let v=-1;v<=1;v++){const L=G.get(key(cx+u,cy+v));if(!L)continue;for(const j of L){if(j<=i)continue;let kk=Math.abs(i-j);kk=Math.min(kk,n-kk);if(kk<3)continue;
    const dx=p[0]-P[j][0],dy=p[1]-P[j][1],ds=Math.hypot(dx,dy)+1e-9,R=r[i]+r[j];if(ds<R){const f=(R-ds)/R*.6/ds;F[i][0]+=dx*f;F[i][1]+=dy*f;F[j][0]-=dx*f;F[j][1]-=dy*f}}}}
  for(let i=0;i<n;i++){let[fx,fy]=F[i];const m=Math.hypot(fx,fy);if(m>.35){fx*=.35/m;fy*=.35/m}let nx=P[i][0]+fx,ny=P[i][1]+fy;
   if(!inPoly(nx,ny,REG)){let bi=0,bd=1e9;for(let k=0;k<B.length;k+=2){const d=(B[k][0]-nx)**2+(B[k][1]-ny)**2;if(d<bd){bd=d;bi=k}}nx+=.8*(B[bi][0]-nx);ny+=.8*(B[bi][1]-ny)}
   P[i]=[nx,ny]}
  if(n<+sCap.value){const Q=[];for(let i=0;i<n;i++){Q.push(P[i]);const a=P[(i+1)%n],e=Math.hypot(a[0]-P[i][0],a[1]-P[i][1]);if(e>.6*r[i]||Math.random()<.002)Q.push([(a[0]+P[i][0])/2,(a[1]+P[i][1])/2])}P=Q}
  it++}
 function draw(){x.clearRect(0,0,W,H);if(heat){if(!heatImg)mkHeat();x.imageSmoothingEnabled=true;x.drawImage(heatImg,0,0,W,H)}
  x.beginPath();REG.forEach((p,i)=>{const[X,Y]=toS(p);i?x.lineTo(X,Y):x.moveTo(X,Y)});x.closePath();x.strokeStyle=HOT;x.lineWidth=1.2;x.stroke();
  x.beginPath();P.forEach((p,i)=>{const[X,Y]=toS(p);i?x.lineTo(X,Y):x.moveTo(X,Y)});x.closePath();x.strokeStyle=INK;x.lineWidth=1;x.lineJoin='round';x.stroke();
  x.font='700 10px ui-monospace,monospace';ATT.forEach((a,i)=>{const[X,Y]=toS(a.p);x.beginPath();x.arc(X,Y,i==drag?9:6,0,7);x.strokeStyle=HOT;x.lineWidth=2;x.stroke();x.fillStyle=HOT;if(a.lab)x.fillText(T(a.lab),X+10,Y-8)});
  if(it%12)return;let L=0;for(let i=0;i<P.length;i++){const a=P[i],b=P[(i+1)%P.length];L+=Math.hypot(b[0]-a[0],b[1]-a[1])}
  rd.innerHTML=`<b>${P.length}</b> ${T('nodos')} · <b>${(L/1000).toFixed(2)} m</b> ${T('de línea')}\n${T('iteración')} <b>${it}</b> · ${T('una sola línea cerrada')}\n${T('Arrastra los atractores: la línea se aprieta cerca de ellos.')}`}
 function loop(){if(!vis){raf=0;return}if(run){for(let k=0;k<2;k++)step()}draw();raf=requestAnimationFrame(loop)}
 const pos=e=>{const r=cv.getBoundingClientRect();return[e.clientX-r.left,e.clientY-r.top]};
 cv.addEventListener('pointerdown',e=>{const[X,Y]=pos(e);let b=-1,bd=400;ATT.forEach((a,i)=>{const[sx,sy]=toS(a.p),d=(sx-X)**2+(sy-Y)**2;if(d<bd){bd=d;b=i}});drag=b;if(b>=0){cv.setPointerCapture(e.pointerId);e.preventDefault()}});
 cv.addEventListener('pointermove',e=>{if(drag<0)return;const[X,Y]=pos(e);ATT[drag].p=toW(X,Y);heatImg=null});
 cv.addEventListener('pointerup',()=>{drag=-1});
 $('#osgPlay').onclick=e=>{run=!run;e.target.textContent=T(run?'Pausa':'Seguir')};
 $('#osgReset').onclick=()=>{seed()};
 $('#osgHeat').onclick=()=>{heat=!heat};
 if(!D.regionMed)$('#osgSide').style.display='none';
 $('#osgSide').onclick=e=>{side=1-side;REG=side?D.regionMed:D.region;mkB();heatImg=null;seed();e.target.textContent=T(side?'Lado lateral':'Lado medial')};
 $('#osgSvg').onclick=()=>{const f=v=>v.toFixed(2);const d='M'+P.map(p=>f(p[0])+' '+f(-p[1])).join(' L')+' Z';const o='M'+REG.map(p=>f(p[0])+' '+f(-p[1])).join(' L')+' Z';
  const svg=`<svg xmlns="http://www.w3.org/2000/svg" viewBox="${f(bx0-5)} ${f(-by1-5)} ${f(bx1-bx0+10)} ${f(by1-by0+10)}" width="${f(bx1-bx0+10)}mm" height="${f(by1-by0+10)}mm"><path d="${o}" fill="none" stroke="#ff3d00" stroke-width=".4"/><path d="${d}" fill="none" stroke="#111" stroke-width=".35" stroke-linejoin="round"/></svg>`;
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([svg],{type:'image/svg+xml'}));a.download='one-stroke-'+(side?'medial':'lateral')+'.svg';document.body.appendChild(a);a.click();a.remove()};
 $('#osgAdd').onclick=()=>{ATT.push({p:[(bx0+bx1)/2+(Math.random()-.5)*60,(by0+by1)/2+(Math.random()-.5)*30],R:22,w:.85,lab:''});heatImg=null};
 [sMin,sMax].forEach(s=>s.addEventListener('input',()=>{heatImg=null}));
 seed();layout();addEventListener('resize',()=>{layout()});new ResizeObserver(()=>{layout()}).observe(cv);
 onVisible(cv,v=>{vis=v;if(v&&!raf){layout();raf=requestAnimationFrame(loop)}});
}

/* ---------------- LAB B · DERBY ---------------- */
function labDerby(root){
 const cv=root.querySelector('canvas'),ctrl=root.querySelector('.ctrl');
 const sol=D.solW,fcl=D.fclW,bcl=D.bclC;const all=sol.concat(fcl,bcl);const [bx0,by0,bx1,by1]=bbox(all);
 const sC=mkSlider(ctrl,'osdC','Calzata C (mm)',-25,25,1,0,v=>(v>0?'+':'')+v);
 const sE=mkSlider(ctrl,'osdE','C → E (mm)',55,90,1,72);
 const sS=mkSlider(ctrl,'osdS','Apertura en O (mm)',0,8,.5,4,v=>v.toFixed(1));
 const sG=mkSlider(ctrl,'osdG','Altura de talón (mm)',50,75,1,61);
 const sN=mkSlider(ctrl,'osdN','Ojales',4,9,1,7);
 mkBtns(ctrl,[['osdBuild','Construir paso a paso','hot']]);
 const rd=mkRead(ctrl);
 let x,W,H,sc,ox,oy,anim=99,vis=false,t0=0;
 const iC0=nearestI(fcl,D.C), sF=arcLen(fcl);
 const toS=p=>[ox+(p[0]-bx0)*sc,oy+(by1-p[1])*sc];
 function layout(){[x,W,H]=cvFit(cv);sc=Math.min((W-60)/(bx1-bx0),(H-70)/(by1-by0));ox=(W-(bx1-bx0)*sc)/2;oy=(H-(by1-by0)*sc)/2-6}
 function rayX(p,d,P){let best=null;for(let i=0;i<P.length-1;i++){const a=P[i],b=P[i+1];const m00=d[0],m01=a[0]-b[0],m10=d[1],m11=a[1]-b[1],det=m00*m11-m01*m10;if(Math.abs(det)<1e-12)continue;const rx=a[0]-p[0],ry=a[1]-p[1];const t=(rx*m11-m01*ry)/det,u=(m00*ry-m10*rx)/det;if(u>=0&&u<=1&&t>0&&(!best||t<best[0]))best=[t,[p[0]+t*d[0],p[1]+t*d[1]]]}return best?best[1]:null}
 function linesX(p1,p2,q1,q2){const d1=[p2[0]-p1[0],p2[1]-p1[1]],d2=[q2[0]-q1[0],q2[1]-q1[1]],det=d1[0]*(-d2[1])-(-d2[0])*d1[1];const rx=q1[0]-p1[0],ry=q1[1]-p1[1];const t=(rx*(-d2[1])-(-d2[0])*ry)/det;return[p1[0]+t*d1[0],p1[1]+t*d1[1]]}
 const bez=(a,b,c,d,n=40)=>{const o=[];for(let i=0;i<=n;i++){const u=i/n,v=1-u;o.push([v*v*v*a[0]+3*v*v*u*b[0]+3*v*u*u*c[0]+u*u*u*d[0],v*v*v*a[1]+3*v*v*u*b[1]+3*v*u*u*c[1]+u*u*u*d[1]])}return o};
 const add=(a,b,k=1)=>[a[0]+b[0]*k,a[1]+b[1]*k],sub=(a,b)=>[a[0]-b[0],a[1]-b[1]],nz=v=>{const m=Math.hypot(v[0],v[1])||1;return[v[0]/m,v[1]/m]};
 function build(){const lC=sF[iC0]+(+sC.value);const C=atLen(fcl,lC);const C2=atLen(fcl,lC+2);let t=nz(sub(C2,atLen(fcl,lC-2)));
  let n=[t[1],-t[0]];const mid=sol[sol.length>>1];if((mid[0]-C[0])*n[0]+(mid[1]-C[1])*n[1]<0)n=[-n[0],-n[1]];
  const B=rayX(C,n,sol)||C;const X=[(C[0]+B[0])/2,(C[1]+B[1])/2];const E=atLen(fcl,lC+(+sE.value));const L=atLen(fcl,lC+10);
  const back=t;const D_=rayX(add(X,back,10),n,sol)||B;const G=atLen(bcl,+sG.value);const O=linesX(X,G,L,D_);
  const dLD=sub(D_,L);const seam=bez(L,add(add(L,sub(O,L),.35),back,2),add(O,dLD,-.25),O).concat(bez(O,add(O,dLD,.3),add(add(D_,dLD,-.25),back,-4),D_));
  // eyestay offset 7mm
  const iL=nearestI(fcl,L),iE=nearestI(fcl,E);const cl=fcl.slice(Math.min(iL,iE),Math.max(iL,iE)+1);const eye=cl.map((p,i)=>{const a=cl[Math.max(0,i-1)],b=cl[Math.min(cl.length-1,i+1)];let m=nz([b[1]-a[1],-(b[0]-a[0])]);if(m[0]*n[0]+m[1]*n[1]<0)m=[-m[0],-m[1]];return add(p,m,7)});
  const hl=cl.map((p,i)=>{const a=cl[Math.max(0,i-1)],b=cl[Math.min(cl.length-1,i+1)];let m=nz([b[1]-a[1],-(b[0]-a[0])]);if(m[0]*n[0]+m[1]*n[1]<0)m=[-m[0],-m[1]];return add(p,m,17)});
  const nh=+sN.value,sh=arcLen(hl),holes=[];for(let k=0;k<nh;k++)holes.push(atLen(hl,6+(sh[sh.length-1]-10)*k/(nh-1)));
  const E7=eye[eye.length-1];const top=bez(E7,add(E7,back,30),add(G,back,-35),G);
  const ang=(+sS.value)/Math.hypot(D_[0]-O[0],D_[1]-O[1])*Math.sign((D_[0]-O[0])*back[1]-(D_[1]-O[1])*back[0]);
  const rot=p=>{const dx=p[0]-O[0],dy=p[1]-O[1];return[O[0]+dx*Math.cos(ang)-dy*Math.sin(ang),O[1]+dx*Math.sin(ang)+dy*Math.cos(ang)]};
  return{C,B,X,E,L,D:D_,G,O,seam,eye,holes,top,spr:seam.map(rot),Ds:rot(D_)}}
 function poly(P,col,w,dash){x.beginPath();P.forEach((p,i)=>{const[X,Y]=toS(p);i?x.lineTo(X,Y):x.moveTo(X,Y)});x.setLineDash(dash||[]);x.strokeStyle=col;x.lineWidth=w;x.stroke();x.setLineDash([])}
 function part(P,f){if(f>=1)return P;if(f<=0)return[P[0],P[0]];const s=arcLen(P),L=s[s.length-1]*f;const o=[P[0]];for(let i=1;i<P.length;i++){if(s[i]<=L){o.push(P[i])}else{const t=(L-s[i-1])/((s[i]-s[i-1])||1);o.push([P[i-1][0]+(P[i][0]-P[i-1][0])*t,P[i-1][1]+(P[i][1]-P[i-1][1])*t]);break}}return o}
 function pt(p,l,dx=6,dy=-6){const[X,Y]=toS(p);x.beginPath();x.arc(X,Y,3.5,0,7);x.fillStyle=HOT;x.fill();x.font='700 11px ui-monospace,monospace';x.fillText(l,X+dx,Y+dy)}
 function draw(){x.clearRect(0,0,W,H);const k=build();const a=anim;const ph=(i)=>Math.max(0,Math.min(1,a-i));
  poly(sol,INK,1.2);poly(fcl,INK,1.2);poly(bcl,INK,1.2);poly([sol[sol.length-1],fcl[0]],INK,1.2);poly([bcl[0],sol[0]],INK,1.2);
  if(ph(0)>0){poly(part([k.C,k.B],ph(0)),HOT,1,[5,4]);pt(k.C,'C');}
  if(ph(1)>0){pt(k.B,'B',6,14);pt(k.X,'X',8,4)}
  if(ph(2)>0){poly(part([k.X,k.G],ph(2)),HOT,1,[5,4]);pt(k.G,'G',-14,-8)}
  if(ph(3)>0){pt(k.E,'E',-4,-10);pt(k.L,'L',6,-8);poly(part([k.L,k.D],ph(3)),HOT,1,[5,4]);pt(k.D,'D',-14,14)}
  if(ph(4)>0){pt(k.O,'O',-16,-6)}
  if(ph(5)>0){poly(part(k.seam,ph(5)),HOT,2.6)}
  if(ph(6)>0&&+sS.value>0){poly(part(k.spr,ph(6)),HOT,1.2,[2,3])}
  if(ph(7)>0){poly(part(k.eye,ph(7)),INK,1.8);poly(part(k.top,ph(7)),INK,1.8)}
  if(ph(8)>0){k.holes.slice(0,Math.ceil(k.holes.length*ph(8))).forEach(h=>{const[X,Y]=toS(h);x.beginPath();x.arc(X,Y,3.2,0,7);x.strokeStyle=HOT;x.lineWidth=1.4;x.stroke()})}
  if(a>=8.5){x.font='700 11px ui-monospace,monospace';x.fillStyle='rgba(241,240,236,.85)';
   const mid=(P)=>P[P.length>>1];const lb=(p,t,dx=0,dy=0)=>{const[X,Y]=toS(p);x.fillText(T(t),X+dx,Y+dy)};
   lb([(k.D[0]+sol[sol.length-1][0])/2+10,(k.D[1]+k.C[1])/2-10],'PALA · VAMP');lb([(bcl[0][0]+k.O[0])/2-10,(k.O[1]+sol[0][1])/2+12],'CUARTO · QUARTER');
   x.fillStyle=HOT;lb(mid(k.top),'BOCA · TOPLINE',-40,-16);lb(k.eye[k.eye.length-1],'OJALERA · EYESTAY',-150,8)}
  const ce=+sE.value,ok=ce>=70&&ce<=75;
  rd.innerHTML=`C–B <b>${Math.hypot(k.B[0]-k.C[0],k.B[1]-k.C[1]).toFixed(1)} mm</b> · X ${T('a la mitad')}\nC → E <b>${ce} mm</b> ${ok?T('· regla del libro 70–75 ✓'):T('· fuera de 70–75')}\n${T('apertura en O')} <b>${(+sS.value).toFixed(1)} mm</b> · ${T('talón')} <b>${sG.value} mm</b>\n${T('Mueve los controles: el Derby se reconstruye sobre la carcasa W real.')}`}
 function loop(){if(!vis)return;if(anim<9){anim+=(performance.now()-t0)/420;t0=performance.now()}draw();if(anim<9)requestAnimationFrame(loop)}
 [sC,sE,sS,sG,sN].forEach(s=>s.addEventListener('input',()=>{if(anim>=9)draw()}));
 $('#osdBuild').onclick=()=>{anim=0;t0=performance.now();requestAnimationFrame(loop)};
 layout();addEventListener('resize',()=>{layout();draw()});new ResizeObserver(()=>{layout();draw()}).observe(cv);
 let first=true;onVisible(cv,v=>{vis=v;if(v){layout();if(first){first=false;anim=0;t0=performance.now();requestAnimationFrame(loop)}else draw()}});
}

/* ---------------- LAB C · ORBIT ---------------- */
function labOrbit(root){
 const cv=root.querySelector('canvas'),ctrl=root.querySelector('.ctrl');
 const C=dec16(D.cloud),Nn=dec8(D.cloudN,true),In=dec8(D.cloudIn),Dd=dec8(D.cloudD),Ln=dec16(D.line);const np=C.length/3,nl=Ln.length/3;
 const DER=D.derby.map(dec16),FCL=dec16(D.fcl),BCL=dec16(D.bcl);
 const sP=mkSlider(ctrl,'osoP','Impresión de la línea',0,100,1,100,v=>v+' %');
 mkBtns(ctrl,[['osoPrint','Imprimir','hot'],['osoMode','Densidad'],['osoDerby','Derby'],['osoSpin','Girar']]);
 const rd=mkRead(ctrl);
 let x,W,H,yaw=-1.1,pitch=.3,zoom=1.15,spin=true,mode=0,derby=false,printing=false,vis=false,drag=null;
 function layout(){[x,W,H]=cvFit(cv)}
 const Z=new Float32Array(1),cell=6;
 function proj(Arr,i,cy,sy,cp,sp,s){const X=Arr[i]/10,Y=Arr[i+1]/10,Zz=Arr[i+2]/10;const x1=X*cy-Y*sy,y1=X*sy+Y*cy;const y2=y1*cp-Zz*sp,z2=y1*sp+Zz*cp;return[W/2+x1*s,H*.44-z2*s,y2]}
 function frame(){if(!vis)return;if(spin&&!drag)yaw+=.004;if(printing){const v=Math.min(100,+sP.value+.35);sP.value=v;sP.dispatchEvent(new Event('input'));if(v>=100)printing=false}
  x.clearRect(0,0,W,H);const s=Math.min(W/330,H/215)*zoom,cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);
  const gw=Math.ceil(W/cell)+1,gh=Math.ceil(H/cell)+1,zb=new Float32Array(gw*gh).fill(1e9);
  const L=[.45,-.55,.7];const ord=new Array(np);const P2=new Float32Array(np*3);
  for(let i=0;i<np;i++){const p=proj(C,3*i,cy,sy,cp,sp,s);P2[3*i]=p[0];P2[3*i+1]=p[1];P2[3*i+2]=p[2];ord[i]=i;const gx=p[0]/cell|0,gy=p[1]/cell|0;
   for(let u=-1;u<=1;u++)for(let v=-1;v<=1;v++){const k=(gy+v)*gw+gx+u;if(k>=0&&k<zb.length&&p[2]<zb[k])zb[k]=p[2]}}
  ord.sort((a,b)=>P2[3*b+2]-P2[3*a+2]);
  for(const i of ord){const nx=Nn[3*i]/127,ny=Nn[3*i+1]/127,nzv=Nn[3*i+2]/127;const x1=nx*cy-ny*sy,y1=nx*sy+ny*cy;const vy=y1*cp-nzv*sp,vz=y1*sp+nzv*cp;
   if(vy>.15)continue;let lam=Math.max(0,x1*L[0]-vy*L[1]*0+vz*L[2]+(-vy)*.35);let c;
   if(mode===1&&In[i]){const d=Dd[i]/255;c=[27+d*228,27+d*(d>.6?120:34),27+d*(d>.6?140:-20)].map(v=>v*(.55+.5*lam))}
   else{const b=(In[i]?62:38)*(.45+.75*lam);c=[b,b,b*.97]}
   x.fillStyle=`rgb(${c[0]|0},${c[1]|0},${c[2]|0})`;x.fillRect(P2[3*i]-1.3,P2[3*i+1]-1.3,2.6,2.6)}
  const vis3=(p)=>{const gx=p[0]/cell|0,gy=p[1]/cell|0,k=gy*gw+gx;return k<0||k>=zb.length||p[2]<=zb[k]+11};
  function curve(A,col,w,lim){x.strokeStyle=col;x.lineWidth=w;x.beginPath();let pen=false;const n=Math.min(A.length/3,lim??1e9);for(let i=0;i<n;i++){const p=proj(A,3*i,cy,sy,cp,sp,s);if(vis3(p)){pen?x.lineTo(p[0],p[1]):x.moveTo(p[0],p[1]);pen=true}else pen=false}x.stroke()}
  if(mode===0){const lim=Math.round(nl*(+sP.value)/100);curve(Ln,INK,1.05,lim);if(lim<nl&&lim>0){const p=proj(Ln,3*(lim-1),cy,sy,cp,sp,s);x.beginPath();x.arc(p[0],p[1],5,0,7);x.fillStyle=HOT;x.fill()}}
  if(derby){DER.forEach(A=>curve(A,HOT,2.2));curve(FCL,HOT,1.2);curve(BCL,HOT,1.2)}
  requestAnimationFrame(frame)}
 rd.innerHTML=`TS-LAST-01 · <b>${D.nodes}</b> ${T('nodos')} · <b>${D.lenm} m</b>\n${T('Arrastra para girar · rueda o pellizco para acercar.')}\n${T('Imprimir recorre la línea en el orden en que se depositaría.')}`;
 cv.addEventListener('pointerdown',e=>{drag=[e.clientX,e.clientY,yaw,pitch];cv.setPointerCapture(e.pointerId)});
 cv.addEventListener('pointermove',e=>{if(!drag)return;yaw=drag[2]-(e.clientX-drag[0])*.008;pitch=Math.max(-1.2,Math.min(1.3,drag[3]+(e.clientY-drag[1])*.006))});
 cv.addEventListener('pointerup',()=>drag=null);
 cv.addEventListener('wheel',e=>{e.preventDefault();zoom=Math.max(.6,Math.min(2.6,zoom*(e.deltaY>0?.92:1.08)))},{passive:false});
 $('#osoPrint').onclick=()=>{mode=0;sP.value=0;printing=true};
 $('#osoMode').onclick=e=>{mode=mode?0:1;e.target.textContent=T(mode?'Línea':'Densidad')};
 $('#osoDerby').onclick=()=>{derby=!derby};
 $('#osoSpin').onclick=()=>{spin=!spin};
 layout();addEventListener('resize',layout);new ResizeObserver(()=>layout()).observe(cv);
 onVisible(cv,v=>{const was=vis;vis=v;if(v&&!was){layout();requestAnimationFrame(frame)}});
}

/* ---------------- LAB D · STRAPS (2D truss, Karamba-style) ---------------- */
function labStraps(root){
 const cv=root.querySelector('canvas'),ctrl=root.querySelector('.ctrl');
 const sol=D.solW,fcl=D.fclW,bcl=D.bclC;const [bx0,by0,bx1,by1]=bbox(sol.concat(fcl,bcl));
 const sT=mkSlider(ctrl,'ossT','Tensión por ojal (N)',2,80,1,35);
 const sW=mkSlider(ctrl,'ossW','Ancho del tirante (mm)',2,20,.5,8,v=>v.toFixed(1));
 const sF=mkSlider(ctrl,'ossF','Ángulo de los tirantes (°)',0,40,1,18);
 mkBtns(ctrl,[['ossView','Ver: barras','hot'],['ossType','Tipo: V'],['ossDef','Sin deformada']]);
 const rd=mkRead(ctrl);
 let x,W,H,sc,ox,oy,type=0,showDef=false,vis=false,t=0,view=0,heat=null,heatKey='';const REG=D.region;
 const toS=p=>[ox+(p[0]-bx0)*sc,oy+(by1-p[1])*sc];
 function layout(){[x,W,H]=cvFit(cv);sc=Math.min((W-40)/(bx1-bx0),(H-40)/(by1-by0));ox=(W-(bx1-bx0)*sc)/2;oy=(H-(by1-by0)*sc)/2}
 const E=30,fy=25,thick=1.0; // TPU: E≈30 MPa, fy≈25 MPa, line height 1 mm
 function model(){const N=[],M=[],sup=[];const eye=D.holes.map(h=>[h[0],h[1]]);
  eye.forEach(p=>N.push(p));const ne=eye.length;const ang=(+sF.value)*Math.PI/180;
  const solAt=(p,dx)=>{let b=0,bd=1e9;sol.forEach((q,i)=>{const d=Math.abs(q[0]-(p[0]+dx));if(d<bd){bd=d;b=i}});return sol[b]};
  const addN=q=>{const k=N.length;N.push([q[0],q[1]]);sup.push(k);return k};
  for(let i=0;i<ne-1;i++)M.push([i,i+1,'eye']);
  eye.forEach((p,i)=>{const h=p[1]-solAt(p,0)[1];const off=Math.tan(ang)*h;
   if(type===0){M.push([i,addN(solAt(p,-off-12)),'s']);M.push([i,addN(solAt(p,off-12)),'s'])}
   else if(type===1){M.push([i,addN(solAt(p,-12-(i-(ne-1)/2)*off*.35)),'s'])}
   else{M.push([i,addN(solAt(p,-off-12)),'s']);M.push([i,addN(solAt(p,off-12)),'s']);if(i<ne-1)M.push([i,addN(solAt(eye[i+1],-12)),'s'])}});
  // heel counter anchor: first eyelet to heel top
  const G=atLen(bcl,61);const kg=addN(G);M.push([ne-1,kg,'s']);
  return{N,M,sup,ne}}
 function solve(m){const n=m.N.length,dof=2*n,K=new Float64Array(dof*dof),Fv=new Float64Array(dof);const A=(+sW.value)*thick;
  const info=m.M.map(([a,b])=>{const dx=m.N[b][0]-m.N[a][0],dy=m.N[b][1]-m.N[a][1],L=Math.hypot(dx,dy),c=dx/L,s_=dy/L,k=E*A/L;
   const kk=[[c*c,c*s_],[c*s_,s_*s_]];const id=[2*a,2*a+1,2*b,2*b+1];
   for(let i=0;i<4;i++)for(let j=0;j<4;j++){const sg=((i<2)==(j<2))?1:-1;K[id[i]*dof+id[j]]+=sg*k*kk[i%2][j%2]}return{c,s:s_,L,k}});
  // lace load: each eyelet pulled toward the centre line (perpendicular to it)
  for(let i=0;i<m.ne;i++){const p=m.N[i];const q=fcl[nearestI(fcl,p)];let d=nz([q[0]-p[0],q[1]-p[1]]);Fv[2*i]+=d[0]*(+sT.value);Fv[2*i+1]+=d[1]*(+sT.value)}
  const free=[];for(let i=0;i<n;i++)if(!m.sup.includes(i)){free.push(2*i,2*i+1)}
  const f=free.length,Kf=new Float64Array(f*(f+1));for(let i=0;i<f;i++){for(let j=0;j<f;j++)Kf[i*(f+1)+j]=K[free[i]*dof+free[j]];Kf[i*(f+1)+f]=Fv[free[i]]}
  for(let i=0;i<f;i++){let p=i;for(let r=i+1;r<f;r++)if(Math.abs(Kf[r*(f+1)+i])>Math.abs(Kf[p*(f+1)+i]))p=r;if(p!==i)for(let c=0;c<=f;c++){const tmp=Kf[i*(f+1)+c];Kf[i*(f+1)+c]=Kf[p*(f+1)+c];Kf[p*(f+1)+c]=tmp}
   const pv=Kf[i*(f+1)+i]||1e-12;for(let r=0;r<f;r++){if(r===i)continue;const fac=Kf[r*(f+1)+i]/pv;if(!fac)continue;for(let c=i;c<=f;c++)Kf[r*(f+1)+c]-=fac*Kf[i*(f+1)+c]}}
  const U=new Float64Array(dof);for(let i=0;i<f;i++)U[free[i]]=Kf[i*(f+1)+f]/(Kf[i*(f+1)+i]||1e-12);
  const Nf=m.M.map(([a,b],k)=>{const I=info[k];return I.k*((U[2*b]-U[2*a])*I.c+(U[2*b+1]-U[2*a+1])*I.s)});
  const util=Nf.map(v=>Math.abs(v)/(A*fy));return{U,Nf,util,A}}
 const col=u=>{u=Math.min(1.2,u);const k=Math.min(1,Math.sqrt(u));return u>1?'#ffd0bf':`rgb(${Math.round(60+195*k)},${Math.round(60+(k>.5?(1-k)*80:k*40))},${Math.round(60*(1-k))})`};
 function mkHeat(m,r){const key=[W,H,sT.value,sW.value,sF.value,type].join();if(heat&&heatKey===key)return;heatKey=key;
  const c=document.createElement('canvas'),st=3;c.width=Math.ceil(W/st);c.height=Math.ceil(H/st);const g=c.getContext('2d'),im=g.createImageData(c.width,c.height);
  const nmax=Math.max(...r.Nf.map(Math.abs))||1,Wd=Math.max(4,(+sW.value)*1.1);
  const segs=m.M.map(([a,b],k)=>[m.N[a],m.N[b],Math.abs(r.Nf[k])/nmax]);
  for(let j=0;j<c.height;j++)for(let i=0;i<c.width;i++){const X=(i*st-ox)/sc+bx0,Y=by1-(j*st-oy)/sc;const kk=(j*c.width+i)*4;if(!inPoly(X,Y,REG)){im.data[kk+3]=0;continue}
   let v=0;for(const[p,q,w]of segs){const dx=q[0]-p[0],dy=q[1]-p[1],L2=dx*dx+dy*dy||1;let u=((X-p[0])*dx+(Y-p[1])*dy)/L2;u=Math.max(0,Math.min(1,u));const ex=p[0]+u*dx-X,ey=p[1]+u*dy-Y;v=Math.max(v,w*Math.exp(-(ex*ex+ey*ey)/(Wd*Wd)))}
   v=Math.min(1,v);const k=v;im.data[kk]=26+k*229;im.data[kk+1]=26+k*(k>.75?140:40);im.data[kk+2]=26+(k>.75?k*120:-k*20);im.data[kk+3]=235}
  g.putImageData(im,0,0);heat=c}
 function draw(){if(!x)return;x.clearRect(0,0,W,H);const m=model(),r=solve(m);t+=.03;
  if(view===0){mkHeat(m,r);x.imageSmoothingEnabled=true;x.drawImage(heat,0,0,W,H)}
  x.lineWidth=1.1;x.strokeStyle='#3a3936';[sol,fcl,bcl].forEach(P=>{x.beginPath();P.forEach((p,i)=>{const[X,Y]=toS(p);i?x.lineTo(X,Y):x.moveTo(X,Y)});x.stroke()});
  const amp=showDef&&view===1?3*(.75+.25*Math.sin(t*2)):0;const P=(i)=>{const p=m.N[i];return toS([p[0]+r.U[2*i]*amp,p[1]+r.U[2*i+1]*amp])};
  m.M.forEach(([a,b,ty],k)=>{const u=r.util[k];x.strokeStyle=view===0?'rgba(241,240,236,.35)':col(u);x.lineWidth=view===0?1:Math.max(1.5,(+sW.value)*sc*.45)+(ty==='eye'?1:0);x.lineCap='round';const A_=P(a),B_=P(b);x.beginPath();x.moveTo(A_[0],A_[1]);x.lineTo(B_[0],B_[1]);x.stroke()});
  m.sup.forEach(i=>{const[X,Y]=toS(m.N[i]);x.fillStyle=MUT;x.beginPath();x.moveTo(X,Y);x.lineTo(X-5,Y+8);x.lineTo(X+5,Y+8);x.fill()});
  for(let i=0;i<m.ne;i++){const[X,Y]=P(i);x.beginPath();x.arc(X,Y,3.6,0,7);x.fillStyle=HOT;x.fill();
   const q=fcl[nearestI(fcl,m.N[i])];const d=nz([q[0]-m.N[i][0],q[1]-m.N[i][1]]);const L=6+(+sT.value)*.12;x.strokeStyle=HOT;x.lineWidth=1.4;x.beginPath();x.moveTo(X,Y);x.lineTo(X+d[0]*L*sc/2,Y-d[1]*L*sc/2);x.stroke()}
  const mu=Math.max(...r.util),dm=Math.max(...m.N.map((_,i)=>Math.hypot(r.U[2*i],r.U[2*i+1])));
  // legend bar
  for(let i=0;i<120;i++){x.fillStyle=col(i/100);x.fillRect(20+i,H-24,1,8)}x.fillStyle=MUT;x.font='700 10px ui-monospace,monospace';x.fillText('0 %',20,H-30);x.fillText('100 %',118,H-30);
  rd.innerHTML=`${T('utilización máx.')} <b style="color:${mu>1?'#ff3d00':'inherit'}">${(mu*100).toFixed(0)} %</b>${mu>1?' · '+T('más ancho o más tirantes'):''}\n${T('flecha máx.')} <b>${dm.toFixed(2)} mm</b> · ${T('barras')} <b>${m.M.length}</b>\nTPU E ${E} MPa · fy ${fy} MPa · ${T('sección')} <b>${(+sW.value).toFixed(1)}×${thick} mm</b>\n${T('Donde la barra se calienta, la línea tiene que apretarse.')}`;
  if(vis&&showDef)requestAnimationFrame(draw)}
 [sT,sW,sF].forEach(s_=>s_.addEventListener('input',()=>{if(!showDef)draw()}));
 const TN=['Tipo: V','Tipo: abanico','Tipo: celosía'];
 $('#ossView').onclick=e=>{view=1-view;e.target.textContent=T(view?'Ver: campo':'Ver: barras');draw()};
 $('#ossType').onclick=e=>{type=(type+1)%3;e.target.textContent=T(TN[type]);if(!showDef)draw()};
 $('#ossDef').onclick=e=>{showDef=!showDef;e.target.textContent=T(showDef?'Deformada ×3':'Sin deformada');if(showDef&&vis)requestAnimationFrame(draw);else draw()};
 layout();addEventListener('resize',()=>{layout();draw()});new ResizeObserver(()=>{layout();if(!showDef)draw()}).observe(cv);
 onVisible(cv,v=>{const was=vis;vis=v;if(v){layout();if(!was)requestAnimationFrame(draw)}});
}
const g=$('#osLabGrow'),d=$('#osLabDerby'),o=$('#osLabOrbit');
if(g)labGrow(g);if(d)labDerby(d);if(o)labOrbit(o);const st=$('#osLabStraps');if(st)labStraps(st);
/* chapter 06 sub-nav + lightbox */
(function(){
 const sub=$('#osSub');if(sub){const links=[...sub.querySelectorAll('a')],secs=links.map(a=>document.querySelector(a.getAttribute('href')));
  const upd=()=>{let k=-1;secs.forEach((el,i)=>{if(el&&el.getBoundingClientRect().top<innerHeight*.35)k=i});links.forEach((a,i)=>a.classList.toggle('on',i===k))};
  addEventListener('scroll',upd,{passive:true});upd()}
 if(typeof GAL==='undefined')return;
 const imgs=[...document.querySelectorAll('section.os figure img, section.os .cmp img.af')].filter(i=>!i.closest('.labbox'));
 const items=[];imgs.forEach(im=>{const src=(im.getAttribute('src')||'').split('?')[0];if(!src)return;items.push([src,im.getAttribute('alt')||'']);
  const host=im.closest('.cmp')?null:im;if(host){host.dataset.g=GAL.length;host.dataset.i=items.length-1;host.setAttribute('tabindex','0');host.setAttribute('role','button')}});
 GAL.push(items);
})();

})();
