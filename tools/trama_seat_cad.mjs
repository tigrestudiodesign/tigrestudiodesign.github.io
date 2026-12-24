// TRAMA seat: woven membrane over an open rim, weave changing by zone
import fs from 'fs';
const P='./project/';fs.mkdirSync(P,{recursive:true});
export const PT=5,A=1.05,RT=.85,RIM=8,RS=10.25,R=RS+A+RT+.1; // yarn pitch, wave height, half thickness, rim radius, wrap radius
const cl=t=>Math.max(0,Math.min(1,t)),sm=t=>{t=cl(t);return t*t*(3-2*t)};
const w=x=>{const s=(x+125)/250;if(s<=0||s>=1)return 0;let b=25.5+47*(1-sm((s-.2)/.5));if(s<.2)b*=Math.pow(1-Math.pow(1-s/.2,2.5),1/2.5);if(s>.9)b*=Math.sqrt(1-((s-.9)/.1)**2);return b};
// tensioned shape: the rim sets the height, and the cover between is the soap film (Laplace) on that edge
const Eb=x=>{const s=cl((x+125)/250),c=.0015+.004*sm((s-.3)/.5);return -c*Math.max(0,w(x)-R)**2+14*Math.max(0,1-s/.4)**2+4*Math.max(0,(s-.7)/.3)**2};
const GX=261,GY=161,HG=(()=>{const u=new Float64Array(GX*GY),f=new Uint8Array(GX*GY);for(let i=0;i<GX;i++)for(let j=0;j<GY;j++){const x=i-130,y=j-80;u[i*GY+j]=Eb(x);f[i*GY+j]=Math.abs(y)<w(x)-R?1:0}for(let k=0;k<2500;k++)for(let i=1;i<GX-1;i++)for(let j=1;j<GY-1;j++){const q=i*GY+j;if(f[q])u[q]+=1.9*((u[q-1]+u[q+1]+u[q-GY]+u[q+GY])/4-u[q])}return u})();
export const h=(x,y)=>{const a=Math.max(0,Math.min(GX-1.001,x+130)),b=Math.max(0,Math.min(GY-1.001,y+80)),i=Math.floor(a),j=Math.floor(b),p=a-i,q=b-j,g=(m,n)=>HG[m*GY+n];return(1-p)*((1-q)*g(i,j)+q*g(i,j+1))+p*((1-q)*g(i+1,j)+q*g(i+1,j+1))};
const nr=(x,y)=>{const e=1.5,a=(h(x+e,y)-h(x-e,y))/(2*e),b=(h(x,y+e)-h(x,y-e))/(2*e),l=Math.hypot(a,b,1);return[-a/l,-b/l,1/l]};
const cr=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],un=a=>{const l=Math.hypot(...a)||1;return a.map(v=>v/l)};
// outline by length, counter-clockwise, with outward normals
const N=1600,O=(()=>{let p=[];for(let i=0;i<=3000;i++){const x=-125*Math.cos(Math.PI*i/3000);p.push([x,-w(x)])}p=[...p,...p.slice(1,-1).reverse().map(([x,y])=>[x,-y])];p.push(p[0]);const L=[0];for(let i=1;i<p.length;i++)L.push(L[i-1]+Math.hypot(p[i][0]-p[i-1][0],p[i][1]-p[i-1][1]));const T=L.at(-1),o=[];let k=0;for(let i=0;i<N;i++){const t=T*i/N;while(L[k+1]<t)k++;const f=(t-L[k])/(L[k+1]-L[k]||1);o.push([0,1].map(m=>p[k][m]+f*(p[k+1][m]-p[k][m])))}o.T=T;const g=o.map((_,i)=>{let a=0,b=0,c=0;for(let k=-36;k<=36;k++){const v=Math.exp(-k*k/288),q=o[(i+k+N)%N];a+=v*q[0];b+=v*q[1];c+=v}return[a/c,b/c]});g.T=T;return g})();
const at=i=>O[((Math.round(i)%N)+N)%N];
const nout=i=>{const a=at(i-9),b=at(i+9);return un([b[1]-a[1],a[0]-b[0],0])};
const lerpO=i=>{const k=Math.floor(i),f=i-k,a=at(k),b=at(k+1);return[a[0]+f*(b[0]-a[0]),a[1]+f*(b[1]-a[1])]};
const near=(x,y)=>{let m=1e9,k=0;for(let i=0;i<N;i++){const d=(O[i][0]-x)**2+(O[i][1]-y)**2;if(d<m){m=d;k=i}}return[Math.abs(y)>=w(x)?-1:Math.sqrt(m),k]};
// point on the wrap round the rim: i = place along the outline, q = angle from the top, e = extra lift
const wrap=(i,q,e)=>{const n=nout(i),p=lerpO(i),c=[p[0]-n[0]*R,p[1]-n[1]*R],z=h(...c)-R,r=R+e;const m=[n[0]*Math.sin(q),n[1]*Math.sin(q),Math.cos(q)];return{p:[c[0]+m[0]*r,c[1]+m[1]*r,z+m[2]*r],n:m}};
// zones
const chan=(x,y)=>sm((17-Math.abs(y))/5)*sm((x+82)/8)*sm((66-x)/8);
const X1=-37.5,X2=42.5;
const plain=(i,j)=>(i+j)%2==0,twill=(i,j)=>(((i+j)%4)+4)%4<2,satin=(i,j)=>(((i*2+j)%5)+5)%5!=0;
const up=(i,j)=>{const x=j*PT,y=i*PT;if(chan(x,y)>.5)return plain(i+100,j+100);return x<X1?plain(i+100,j+100):x<X2?twill(i,j):satin(i,j)};
const RWf=(x,y)=>2.25-1.25*chan(x,y);
const NR=8;
export const SX=[-82.5,-45.5,-19,8],BX=-66,NX=88;
const cnt={loop:0,hoop:0,strap:0,leg:0,tip:0};
// how far round the rim each yarn end goes: a full loop, unless a strap, a leg or the nose is in the way
const kind=(x,y)=>{const m=w(x)-R,side=Math.abs(y)>m*.6;if(side&&Math.abs(x-BX)<17)return'leg';if(Math.abs(x-NX)<13)return'leg';if(x>101)return'tip';if(side&&SX.some(s=>Math.abs(x-s)<11.4))return'strap';return m<27?'hoop':'loop'};
const QM={loop:292,hoop:180,strap:198,leg:122,tip:180};
function yarn(warp,c){const pos=t=>warp?[t,c*PT]:[c*PT,t],lim=warp?125:75;
 let run=[];for(let t=-lim;t<=lim;t+=.25)if(near(...pos(t))[0]>=R)run.push(t);if(run.length<4*14)return null;
 const t0=run[0],t1=run.at(-1),z=m=>{const v=warp?up(c,m):up(m,c);return v==warp?A:-A};
 const lvl=t=>{const u=t/PT,k=Math.floor(u),f=u-k;return z(k)+(z(k+1)-z(k))*(1-Math.cos(Math.PI*f))/2};
 const S=[];const end=(t,sgn)=>{const p=pos(t),i0=near(...p)[1],n=nout(i0),tn=[-n[1],n[0]],d=warp?[sgn,0]:[0,sgn];const pn=d[0]*n[0]+d[1]*n[1],pt=d[0]*tn[0]+d[1]*tn[1];const cot=Math.max(-.9,Math.min(.9,pt/Math.max(.2,pn)));const e0=lvl(t),o=[];
  const kd=kind(...p);cnt[kd]++;const Q=QM[kd],m=Math.round(Q/19);
  for(let g=0;g<=m;g++){const q=(12+(Q-12)*g/m)*Math.PI/180,sp=at(i0+R*Math.min(q,2.6)*cot/O.T*N),ks=kind(sp[0],sp[1]*.95);if(q*57.3>QM[ks]+4&&ks!='hoop'&&ks!='tip')break;o.push(wrap(i0+R*Math.min(q,2.6)*cot/O.T*N,q,e0+((warp?.92:-.92)-e0)*sm(q/.7)))}
  // narrow nose: the crosswise yarn carries on under both sides, so the two ends make one hoop
  if(kd=='hoop'&&!warp){const l=o.at(-1).p;for(const u of[.5,.02])o.push({p:[l[0],l[1]*u,l[2]],n:[0,0,-1]})}
  return o};
 S.push(...end(t0,-1).reverse());
 const ts=[t0];for(let q=Math.ceil(t0/2.5)*2.5;q<t1-.6;q+=2.5)if(q>t0+.6)ts.push(q);ts.push(t1);
 for(const t of ts){const[x,y]=pos(t),n=nr(x,y),e=lvl(t);S.push({p:[x+n[0]*e,y+n[1]*e,h(x,y)+n[2]*e],n})}
 S.push(...end(t1,1));
 const rings=S.map((s,i)=>{const a=S[Math.max(0,i-1)].p,b=S[Math.min(S.length-1,i+1)].p,t=un([b[0]-a[0],b[1]-a[1],b[2]-a[2]]),l=un(cr(s.n,t)),n=un(cr(t,l));const W=RWf(s.p[0],s.p[1]);
  return[...Array(NR)].map((_,k)=>{const g=2*Math.PI*(k+.5)/NR,H=Math.pow(Math.abs(Math.cos(g))**3+Math.abs(Math.sin(g))**3,1/3),u=W*Math.cos(g)/H,v=RT*Math.sin(g)/H;return[0,1,2].map(m=>s.p[m]+l[m]*u+n[m]*v)})});
 const tr=[];for(let i=0;i+1<rings.length;i++)for(let k=0;k<NR;k++){const m=(k+1)%NR,p=rings[i],q=rings[i+1];tr.push([p[k],p[m],q[m]],[p[k],q[m],q[k]])}
 for(let k=1;k+1<NR;k++){tr.push([rings[0][0],rings[0][k+1],rings[0][k]],[rings.at(-1)[0],rings.at(-1)[k],rings.at(-1)[k+1]])}
 let v=0;for(const[p,q,r]of tr)v+=p[0]*(q[1]*r[2]-q[2]*r[1])-p[1]*(q[0]*r[2]-q[2]*r[0])+p[2]*(q[0]*r[1]-q[1]*r[0]);
 return v<0?tr.map(([p,q,r])=>[p,r,q]):tr}
const stl=tr=>{const b=Buffer.alloc(84+50*tr.length);b.writeUInt32LE(tr.length,80);let o=84;for(const t of tr){o+=12;for(const v of t)for(const c of v){b.writeFloatLE(c,o);o+=4}o+=2}return b.toString('base64')};
const f=v=>`[${v.map(n=>+n.toFixed(2)).join(', ')}]`;
const part=(id,name,mat,col,made,body,x='')=>fs.writeFileSync(P+id+'.part.txt',`partdown 2\npart "${name}" {\n  material ${mat}\n  color "${col}"\n  ${made}\n${body}\n${x}  frame o = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])\n}\n`);
const Y='"Polyester yarn" (density: 1.1 g/cm3)';
const sets={urdimbre:[],trama_firme:[],trama_elastica:[],trama_lisa:[]};
for(let c=-14;c<=14;c++){const y=yarn(true,c);if(y)sets.urdimbre.push(...y)}
for(let c=-24;c<=24;c++){const y=yarn(false,c);if(y)sets[c*PT<X1?'trama_firme':c*PT<X2?'trama_elastica':'trama_lisa'].push(...y)}
const META={urdimbre:['Urdimbre: hilos a lo largo','#F2EEE6','why: the lengthwise yarns run whole from tail to nose; only the weave changes'],trama_firme:['Trama firme: tafetán, bajo los isquiones','#FF5A1F','why: plain weave has the most crossings, so it should stretch least where the sit bones rest'],trama_elastica:['Trama elástica: sarga, zona de paso','#58BFE6','why: twill has fewer crossings, so it should give more'],trama_lisa:['Trama lisa: satén, nariz','#FFC83D','why: satin floats are smooth, so the thighs should rub less']};
for(const k in sets){const m=META[k];fs.writeFileSync(P+k+'.stl.txt',stl(sets[k]));console.log(k,sets[k].length);part(k,m[0],Y,m[1],'made by "weaving"',`  // ${m[2]}\n  hilos = import("${k}.stl")`)}
// rim: centre curve and parts
const ringPts=(n,dz)=>{const o=[];for(let k=0;k<n;k++){const i=k*N/n,a=nout(i),p=at(i),c=[p[0]-a[0]*R,p[1]-a[1]*R];o.push([c[0],c[1],h(...c)-R+dz])}return o};
const closed=p=>`spline([${[...p,p[0]].map(f).join(', ')}])`;
const zr=(x)=>{const y=w(x)-R;return h(x,y)-R};
const f2=v=>+v.toFixed(2),yb=w(BX)-R,zb=zr(BX),BZ=-55,RZ=-55;
const legs=`[[${BX}, ${f2(-yb)}, ${f2(zb)}], [${BX}, ${f2(-yb+14)}, ${f2(zb-16)}], [${BX}, -30, ${BZ}], [${BX}, 30, ${BZ}], [${BX}, ${f2(yb-14)}, ${f2(zb-16)}], [${BX}, ${f2(yb)}, ${f2(zb)}]]`;
const sc=[];for(const sd of[-1,1])for(const X of[-111,-32,24,47,71]){let i=0,b=1e9;for(let k=0;k<N;k++){const c=wrap(k,164*Math.PI/180,3.67).p;if(c[1]*sd>0&&Math.abs(c[0]-X)<b){b=Math.abs(c[0]-X);i=k}}sc.push(wrap(i,164*Math.PI/180,3.67).p)}
const nw=2*(w(NX)-R);
part('aro','Aro abierto','"PA66-CF30" (density: 1.28 g/cm3, modulus: 13 GPa, yield: 110 MPa)','#2E3036','made by injection_mold',
`  param d_aro: length = ${2*RIM} "Grueso del aro"\n  param d_puente: length = 22 "Grueso del puente"
  // why: an open ring, so nothing stiff sits under the rider's bones\n  aro = tube(along: ${closed(ringPts(80,0))}, d: d_aro)
  // why: a deep U-shaped bridge leaves room for the cover and the straps to sink\n  puente = tube(along: ${legs}, d: d_puente, bend: 14)
  // why: softens the corner where the bridge meets the rim, the most loaded spot\n  union_puente = fillet(edges(aro, puente), 5)\n  // why: one solid block across the back takes the rear ends of the rails\n  sketch cunas_s on yz(${BX-14}) { c = rect(72, 24, center: [0, ${BZ}], corner: 11) }
  cunas = extrude(cunas_s, 28)
  // why: softens the corner between the bridge and the sockets
  union_cunas = fillet(edges(puente, cunas), 5)
  // why: joins both sides of the nose and takes the front ends of the rails\n  sketch nariz_s on yz(${NX-8}) { n = rect(${f2(nw)}, 24, center: [0, ${f2(zr(NX)-13)}], corner: 5) }
  nariz = extrude(nariz_s, 16)`);
const R2=11;
const boxes=SX.map(x=>`rect(${x<-80?13:19}, 180, center: [${x}, 0])`).join(' + ');
part('funda','Funda blanda del aro','"TPU 95A" (density: 1.21 g/cm3)','#F2EEE6','made by injection_mold\n  or made by print, material "TPU"',
`  // why: soft all round, so wide hips meet rubber and not the hard rim\n  funda = tube(along: ${closed(ringPts(80,0))}, d: ${2*RS})
  hueco = cut(along: ${closed(ringPts(80,0))}, d: ${2*RIM+.1})
  // why: the straps lie on the rim itself here\n  sketch pasos_s on xy(40) { p = ${boxes} }
  pasos = cut(pasos_s, depth: 120)
  // why: room for the bridge and the nose block\n  paso_puente = cut(along: ${legs}, d: 26, bend: 14)
  sketch paso_n on yz(${NX+8.2}) { n = rect(${f2(nw+.4)}, 24.4, center: [0, ${f2(zr(NX)-13)}], corner: 5.1) }
  paso_nariz = cut(paso_n, depth: 16.4)\n`+sc.map((c,k)=>`  sketch t${k}_s on xy(${f2(c[2]+11)}) { c = circle(d: 6.2, center: [${f2(c[0])}, ${f2(c[1])}]) }\n  t${k} = cut(t${k}_s, depth: 16)`).join('\n'));
const ring=[...Array(48)].map((_,k)=>wrap(k*N/48,164*Math.PI/180,1.27+2.4).p);
part('aro_tensor','Aro tensor','"6061-T6"','#FF5A1F','made by bend then weld\n  or made by machine',
`  // why: ten screws pull this ring up against the loops, which only tightens the cover; the loops hold it\n  tensor = tube(along: ${closed(ring)}, d: 5)
`+sc.map((c,k)=>`  sketch o${k}_s on xy(${f2(c[2]-3)}) { c = circle(d: 11, center: [${f2(c[0])}, ${f2(c[1])}]) }\n  o${k} = extrude(o${k}_s, 5.2)`).join('\n')+`\n  // why: 4.4 mm holes leave over 3 mm of metal round each M4 screw\n  sketch pasos_s on xy(${f2(Math.max(...sc.map(c=>c[2]))+8)}) { c = repeat(circle(d: 4.4), at: [${sc.map(c=>`[${f2(c[0])}, ${f2(c[1])}]`).join(', ')}]) }\n  pasos = cut(pasos_s, depth: 60)`);
part('tornillos','Tornillos del tensor (10)','"304 stainless"','#C9CCD2','bought\n  designation "ISO 7380 M4 x 16"',sc.map((c,k)=>`  sketch c${k}_s on xy(${f2(c[2]-5.2)}) { c = circle(d: 7.6, center: [${f2(c[0])}, ${f2(c[1])}]) - ngon(6, across: 2.5) }\n  c${k} = extrude(c${k}_s, 2.2)\n  sketch v${k}_s on xy(${f2(c[2]-3.1)}) { v = circle(d: 4, center: [${f2(c[0])}, ${f2(c[1])}]) }\n  v${k} = extrude(v${k}_s, 16)`).join('\n'));
part('insertos','Insertos roscados (10)','"360 brass"','#C9A15A','bought\n  designation "M4 x 6 heat-set insert"',sc.map((c,k)=>`  sketch i${k}_s on xy(${f2(c[2]+6.6)}) { c = circle(d: 5.6, center: [${f2(c[0])}, ${f2(c[1])}]) - circle(d: 4, center: [${f2(c[0])}, ${f2(c[1])}]) }\n  i${k} = extrude(i${k}_s, 6)`).join('\n'));
part('rieles','Rieles','"Tempered spring steel 51CrV4" (density: 7850 kg/m3, modulus: 206 GPa, yield: 1200 MPa)','#C9CCD2','made by bend then "heat treating"',`  // why: standard 7 mm rails, 44 mm apart, so any two-rail seatpost clamps them\n`+[1,-1].map((s,i)=>`  riel_${i?'d':'i'} = tube(along: [[${BX-10}, ${s*22}, ${BZ}], [32, ${s*22}, ${RZ}], [66, ${s*8}, -44], [${NX+4}, ${s*6}, ${f2(zr(NX)-16)}]], d: 7, bend: 12)`).join('\n'));
// nose cap: covers the corner between the last crosswise yarn and the tip
const cap=[];for(let k=-6;k<=6;k++){const i=N/2+k*24*N/O.T/6;cap.push([...Array(8)].map((_,g)=>wrap(i,(78+(g-3.5)*17*(1-.55*(k/6)**4))*Math.PI/180,2.6).p))}
part('puntera','Puntera cosida','"Coated aramid fabric" (density: 1.3 g/cm3)','#FFC83D','made by laser then sew',`  // why: covers the rim at the tip and takes the scuffs\n  puntera = skin([${cap.map(l=>'['+l.map(f).join(', ')+']').join(', ')}], thick: 1)`);
// backup straps: each end goes right round the rim and is sewn back on itself
const RR=RIM+.75;
const strapPts=x=>{const ob=Math.hypot(1,(w(x+1)-w(x-1))/2);const c=w(x)-R,zc=zr(x),J=Math.min(26,c-4),E=Math.min(46,c-1),o=[];const P=(d,z)=>[c-d,zc+z];const arc=[];for(let q=-30;q<=212;q+=11)arc.push(q);const pol=q=>{q*=Math.PI/180;return P(-RR*Math.sin(q)*ob,RR*Math.cos(q))};
 o.push(P(c,-4.2),P(E,-4.2),P(J,-4.0));for(const q of arc)o.push(pol(q));o.push(P(J,-5.6),P(E,-5.8));return o};
part('cintas','Cintas de respaldo','"Aramid webbing" (density: 1.2 g/cm3)','#A78BD6','made by "weaving" then sew',`  // why: if the cover tears, these straps are meant to hold the rider clear of the rails; each end loops the rim and is sewn back on itself\n`+SX.map((x,i)=>[...Array(i?6:4)].map((_,g)=>{const X=x-(i?7.5:4.5)+3*g,p=strapPts(X),full=[...p.slice().reverse().map(([y,z])=>[-y,z]).slice(0,-1),...p];return`  sketch s${i}_${g} on yz(${f2(X-1.5)}) { c = stroke([${full.map(q=>`[${f2(q[0])}, ${f2(q[1])}]`).join(', ')}], width: 1.3) }\n  cinta_${i}_${g} = extrude(s${i}_${g}, 3.02)`}).join('\n')).join('\n'));
const Q=['rieles','funda','cintas','aro_tensor','insertos','tornillos','puntera',...Object.keys(sets)];
fs.writeFileSync(P+'silla.asm.txt',`partdown 2\nassembly "Silla TRAMA" {\n${['aro',...Q].map(k=>`  use ${k} = part("${k}.part")`).join('\n')}\n${Q.map(k=>`  joint ${k}_fix = fixed(aro.o, ${k}.o, same_way: true)`).join('\n')}\n  // why: the rail ends are moulded into the rim\n  fit rieles_en_aro = pressed(rieles, aro, by: 8)\n  fit inserto_en_aro = pressed(insertos, aro, by: 6)\n  fit rosca = threaded(tornillos, insertos)\n  fit punta_rosca = threaded(tornillos, aro)\n}\n`);
const mid=x=>h(x,0);console.log('cover middle/edge',[-90,-62,-20,20,70].map(x=>[x,mid(x).toFixed(1),Eb(x).toFixed(1)].join(':')).join(' '),'ends',JSON.stringify(cnt),'screws',sc.map(c=>c.map(f2).join(',')).join(' | '));
export{w,near,zr};
