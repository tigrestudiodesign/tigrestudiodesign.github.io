/* one row of nodes cut through the middle: carrier with real round openings, half nodes, layer, foot and ground */
const Node=(()=>{const{T,K,M,poly,ext,wall,box,cyl,tube,surf,sh,grp,mv,lerp,clamp,ease,PI}=T3;
const C={n:'#FF5A1F',c:'#B5222F',l:'#58BFE6',f:'#F2EEE6',t:'#D8D1C4',g:'#FCA000'},P=[-48,0,48],W=78,D=34,RT=16,RB=11.5,H=30;
const fm=(c,o)=>K.foam(c,Object.assign({roughness:.72},o));
/* tapered profile with soft edges */
const prof=(t,b,h,r=3)=>{const p=[[0,0]],n=6;for(let i=0;i<=n;i++){const a=i/n*PI/2;p.push([b-r+r*Math.sin(a),r-r*Math.cos(a)])}for(let i=0;i<=n;i++){const a=i/n*PI/2;p.push([t-1.6+1.6*Math.cos(a),h-1.6+1.6*Math.sin(a)])}p.push([0,h]);return p};
const lathe=(p,m,half)=>{const g=new T.LatheGeometry(p.map(q=>new T.Vector2(...q)),half?36:56,half?PI/2:0,half?PI:PI*2);g.rotateX(PI/2);return sh(new T.Mesh(g,m))};
const cap=(p,m)=>{const s=new T.Shape();p.forEach((q,i)=>i?s.lineTo(q[0],q[1]):s.moveTo(q[0],q[1]));for(let i=p.length-1;i>=0;i--)s.lineTo(-p[i][0],p[i][1]);const g=new T.ShapeGeometry(s);g.rotateX(PI/2);return sh(new T.Mesh(g,m))};
/* origin at the centre of the top, so it tilts from there */
const node=(o={})=>{const t=o.t||RT,b=o.b||RB,h=o.h||H,p=prof(t,b,h,o.r),m=o.m||fm(o.c||C.n),i=new T.Group();i.add(lathe(p,m,!o.full));if(!o.full)i.add(cap(p,o.m||fm(o.c||'#ff7440')));i.position.z=-h;const g=new T.Group();g.add(i);return g};
const put=(x,z=H,a=0,o)=>{const n=node(o);n.position.set(x,0,z);n.rotation.y=a*PI/180;return n};
const plate=(z,h,c,o={})=>{const r=o.r??RT+1.9,w=o.w||W,xs=o.x||P,s=new T.Shape();s.moveTo(-w,D);s.lineTo(-w,0);for(const x of xs){s.lineTo(x-r,0);s.absarc(x,0,r,PI,0,true)}s.lineTo(w,0);s.lineTo(w,D);s.closePath();return mv(ext(s,h,o.m||fm(c),.7),0,0,z)};
/* a sheet that follows f(x, y), with thickness and closed edges */
const sheet=(f,t,m,o={})=>{const w=o.w||W,d=o.d||D,g=new T.Group(),n=o.n||90,q=(a,b,k)=>{const x=lerp(-w,w,a),y=lerp(0,d,b);return[x,y,f(x,y)+k]};g.add(surf((a,b)=>q(a,b,t),n,18,m),surf((a,b)=>q(a,b,0),n,18,m),surf((a,b)=>q(a,0,b*t),n,3,m),surf((a,b)=>q(a,1,b*t),n,3,m),surf((a,b)=>q(0,a,b*t),18,3,m),surf((a,b)=>q(1,a,b*t),18,3,m));return g};
const layer=(f,o={})=>sheet(f||(()=>H),o.t||3.4,o.m||K.rubber(o.c||C.l,{roughness:.4,clearcoat:.3}),o);
const flat=(z,t,c,o={})=>{const w=o.w||W;return mv(box(w*2,D,t,o.m||fm(c),1.2,Math.min(.6,t/3)),0,D/2,z)};
/* tops of nodes lift the layer over them */
const over=(ns,z=H)=>(x,y)=>{let h=0;for(const n of ns){const d=Math.hypot(x-n.x,y),k=1-ease((d-RT*.9)/14),up=(n.dz||0)-Math.sin((n.a||0)*PI/180)*clamp(x-n.x,-RT,RT);h+=k*up}return z+h};
const ground=()=>{const B=[[-48,3,15,7],[4,2,12,10.5],[52,4,15,5],[-22,24,11,4],[27,24,11,4]],f=(x,y)=>B.reduce((s,b)=>s+b[3]*Math.exp(-(Math.pow(x-b[0],2)+Math.pow(y-b[1],2))/b[2]/b[2]*1.4),0)+.5*Math.sin(x*.7+y)*Math.sin(y*.6)-15;return sheet(f,-6,K.rubber('#8b8478',{roughness:.95}),{w:W+6,n:140})};
const foot=f=>sheet((x,y)=>f(x,y)+.3,13,K.skin(),{w:W-4});
const glue=(pts,m)=>tube(pts,.9,m||K.gloss(C.g),60);
return{C,P,W,D,RT,RB,H,fm,prof,lathe,node,put,plate,sheet,layer,flat,over,ground,foot,glue}})();
