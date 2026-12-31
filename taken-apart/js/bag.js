/* cargo bag, drawn as real soft goods: woven shell, foam, liner, webbing, binding tape and zipper */
const Bag=(()=>{const{T,K,M,ext,box,cyl,tube,surf,rr,grp,mv,rot,sh,lerp,clamp,ease,PI}=T3,{stitch,lines,rect}=Soft;
const W=480,D=400,H=250,SH='#FF5A1F',FO='#F2EEE6',LI='#58BFE6',WB='#2b2d31',BT='#FCA000';
const FACE={front:[[1,0,0],[0,0,1],[0,-1,0],W,H,D/2],back:[[-1,0,0],[0,0,1],[0,1,0],W,H,D/2],right:[[0,1,0],[0,0,1],[1,0,0],D,H,W/2],left:[[0,-1,0],[0,0,1],[-1,0,0],D,H,W/2],top:[[1,0,0],[0,1,0],[0,0,1],W,D,H/2],base:[[1,0,0],[0,-1,0],[0,0,-1],W,D,H/2]};
const wv=c=>K.weave(c,.045,.045,{bumpScale:1.4});
const dash=(w,h,z,c='#f2eee6',L=13)=>{const g=new T.Group(),m=K.plastic(c),b=new T.BoxGeometry(L*.62,1.9,1.5),P=rect(w,h,z);for(let i=0;i<4;i++){const[a,q]=[P[i],P[i+1]],l=Math.hypot(q[0]-a[0],q[1]-a[1]),n=Math.round(l/L);for(let k=0;k<n;k++){const f=(k+.5)/n,e=sh(new T.Mesh(b,m));e.position.set(lerp(a[0],q[0],f),lerp(a[1],q[1],f),z);e.rotation.z=Math.atan2(q[1]-a[1],q[0]-a[0]);g.add(e)}}return g};
const puff=(w,h,z,p,m)=>surf((a,b)=>{const x=lerp(-1,1,a),y=lerp(-1,1,b);return[x*w/2,y*h/2,z+p*Math.pow(Math.max(0,1-Math.pow(Math.abs(x),4)),.7)*Math.pow(Math.max(0,1-Math.pow(Math.abs(y),4)),.7)]},36,28,m);
const boxX=(z,s=30,c=SH)=>{const g=new T.Group();g.add(lines(rect(s,s,z),c));g.add(stitch([[-s/2,-s/2,z],[s/2,s/2,z]],c),stitch([[-s/2,s/2,z],[s/2,-s/2,z]],c));return g};
const web=(w,l,c=WB)=>{const e=box(w,l,3.2,K.weave(c,.16,.16,{bumpScale:1.6}),2,.8);return e};
const zip=(l,open=0)=>{const g=new T.Group();g.add(mv(box(l,26,1.6,K.weave('#3a3d42',.1,.1),3,.4),0,0,0));const m=K.plastic('#17191c'),b=new T.CylinderGeometry(1.7,1.7,7.5,8);for(let i=0;i<l/4.6;i++){const e=new T.Mesh(b,m);e.position.set(-l/2+2.3+i*4.6,(i%2?1:-1)*1.6,2.6);g.add(e)}return g};
const slider=()=>{const g=new T.Group(),m=K.brass(BT);g.add(box(22,15,6,m,4,1.4),mv(box(34,8,2.4,m,3,.7),22,0,6));return g};
const side=(n,o={})=>{const[,,,w,h]=FACE[n],s=new T.Group();s.add(ext(rr(w-4,h-4,22),5,wv(SH),1.4),puff(w-34,h-34,4.6,6,wv(SH)));
s.add(dash(w-28,h-28,5.6));
if(n=='front'||n=='back'){for(const x of[-W/4,W/4]){s.add(mv(web(27,h-8),x,0,8));const b=boxX(12);b.position.set(x,62,0);s.add(b);const b2=boxX(12);b2.position.set(x,-86,0);s.add(b2)}
const cu=[[-W/4,62,13],[-W/4+6,100,30],[-66,134,62],[0,142,72],[66,134,62],[W/4-6,100,30],[W/4,62,13]];const m=K.weave(WB,40,1,{bumpScale:1.6});const c=new T.CatmullRomCurve3(cu.map(p=>new T.Vector3(...p)),false,'centripetal');s.add(surf((a,b)=>{const p=c.getPoint(a),t=c.getTangent(a),q=lerp(-1,1,b),nx=-t.y,ny=t.x,l=Math.hypot(nx,ny)||1,gr=Math.abs(a-.5)<.18?.55:1;return[p.x+nx/l*q*13*gr,p.y+ny/l*q*13*gr,p.z+(1-gr)*Math.cos(q*PI*.9)*6]},70,8,m));
s.add(tube([[-62,136,65],[0,143,74],[62,136,65]],11,K.rubber('#3a3d42'),40))}
if(n=='right')s.add(mv(box(112,64,1.6,K.plastic('#f6f4ee'),6,.4),0,-46,9.6),...[0,1,2].map(i=>mv(box(i==1?60:82,4,.8,K.plastic('#17191c'),.5,.2),i==1?-11:0,-32-i*13,11.4)));
if(n=='top'){const y=-h/2+34,x=w/2-34;s.add(mv(zip(w-92),0,y,9));for(const q of[-1,1]){const z=zip(h-92);z.rotation.z=PI/2;z.position.set(q*x,8,9);s.add(z)}const a=slider();a.position.set(46,y,14);s.add(a);const b=slider();b.position.set(x,-h/2+90,14);b.rotation.z=PI/2;s.add(b)}
return s};
const foam=n=>{const[,,,w,h]=FACE[n];return ext(rr(w-34,h-34,16),14,K.foam(FO),2.4)},liner=n=>{const[,,,w,h]=FACE[n],g=new T.Group();g.add(ext(rr(w-44,h-44,16),2.4,wv(LI),.8),dash(w-60,h-60,3,'#1c6f96'));return g};
const place=(o,n,d)=>{const[x,y,z]=FACE[n],V=a=>new T.Vector3(...a),m=new T.Matrix4().makeBasis(V(x),V(y),V(z));o.quaternion.setFromRotationMatrix(m);o.position.set(z[0]*d,z[1]*d,z[2]*d);return o};
const binding=()=>{const g=new T.Group(),m=K.weave(BT,90,1,{bumpScale:1.4}),r=5.2,q=14,E=(p,n=60)=>g.add(tube(p,r,m,n,true));
for(const z of[-H/2,H/2]){const P=[],a=W/2-2,b=D/2-2;for(const[cx,cy,s]of[[a-q,-b+q,-PI/2],[a-q,b-q,0],[-a+q,b-q,PI/2],[-a+q,-b+q,PI]])for(let i=0;i<=4;i++){const t=s+i/4*PI/2;P.push([cx+q*Math.cos(t),cy+q*Math.sin(t),z])}E(P,240)}
for(const x of[-1,1])for(const y of[-1,1])g.add(tube([[x*(W/2-2),y*(D/2-2),-H/2],[x*(W/2),y*(D/2),0],[x*(W/2-2),y*(D/2-2),H/2]],r,m,30));return g};
return{W,D,H,FACE,SH,FO,LI,WB,BT,side,foam,liner,place,binding,web,boxX,zip,slider,dash,wv,puff}})();
