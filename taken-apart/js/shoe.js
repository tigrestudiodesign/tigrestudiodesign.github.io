/* Tigre Studio shoe: a lasted upper drawn from the bite line to the top line, in mm, sitting on the sole.
   u runs around the foot (0 heel, .5 toe), v runs from the sole to the opening. */
const Shoe=(()=>{const{T,K,surf,tube,sh,lerp,clamp,PI}=T3;
const cr=(P,u)=>{const n=P.length,x=((u%1)+1)%1*n,i=Math.floor(x),f=x-i,g=k=>P[((k%n)+n)%n];return P[0].map((_,c)=>{const a=g(i-1)[c],b=g(i)[c],d=g(i+1)[c],e=g(i+2)[c];return .5*(2*b+(d-a)*f+(2*a-5*b+4*d-e)*f*f+(3*b-a-3*d+e)*f*f*f)})};
const bed=(x,y)=>28-3*Math.sin(PI/2*clamp(x/90,-1,1))+13*Math.pow(Math.max(0,x-55)/95,2)+6*Math.pow(Math.max(0,-108-x)/42,2)+6*Math.pow(y/50,2);
const OUT=[[-150,0],[-142,-29],[-114,-45],[-74,-45],[-28,-42],[18,-46],[62,-54],[102,-51],[133,-33],[150,2],[143,31],[112,51],[70,53],[24,42],[-26,34],[-76,38],[-118,42],[-143,27]];
const LOW=[[-127,0,112],[-121,-20,108],[-101,-31,98],[-75,-33,89],[-47,-28,90],[-18,-20,91],[8,-16,84],[32,-13,75],[52,-9,68],[62,1,63],[54,11,68],[34,15,75],[10,18,84],[-17,21,91],[-47,28,91],[-75,32,91],[-101,30,99],[-121,19,108]];
const make=(o={})=>{const k=o.inset??.935,lift=o.lift??-1,base=o.base||bed,B=OUT.map(([x,y])=>[x*k+(o.dx??-1),y*k,base(x*k,y*k)+lift]),Q=o.top||LOW,dz=o.dz||0;
const S=(u,v,off=0)=>{const a=cr(B,u),d=cr(Q,u).slice();d[2]+=dz;const w=Math.exp(-Math.pow((((u%1)+1)%1-.5)/.115,2)),hl=Math.exp(-Math.pow(((((u%1)+1.5)%1)-.5)/.13,2));let ox=a[0]-d[0]*.0-(-1),l;const c=[clamp(a[0],-112,104),1];ox=a[0]-c[0];let oy=a[1]-c[1];l=Math.hypot(ox,oy)||1;ox/=l;oy/=l;
const h=d[2]-a[2],p1=[a[0]+ox*(3+4*hl+2*w),a[1]+oy*(4+3*hl),a[2]+h*lerp(.42,.62,w)],p2=[lerp(d[0]+ox*(5+hl*1),lerp(d[0],a[0],.56),w),lerp(d[1]+oy*13*(1-hl*.7),lerp(d[1],a[1],.5),w),lerp(d[2]-h*lerp(.17,.4,hl),d[2]-h*.02,w)];
const m=1-v,f=i=>m*m*m*a[i]+3*m*m*v*p1[i]+3*m*v*v*p2[i]+v*v*v*d[i];return[f(0),f(1),f(2)]};
const N=(u,v)=>{const e=.004,a=S(u-e,v),b=S(u+e,v),c=S(u,clamp(v-e)),d=S(u,clamp(v+e)),x=[b[0]-a[0],b[1]-a[1],b[2]-a[2]],y=[d[0]-c[0],d[1]-c[1],d[2]-c[2]],n=[x[1]*y[2]-x[2]*y[1],x[2]*y[0]-x[0]*y[2],x[0]*y[1]-x[1]*y[0]],l=Math.hypot(...n)||1;return n.map(q=>q/l)};
const at=(u,v,off=0)=>{const p=S(u,v);if(!off)return p;const n=N(u,v);return p.map((q,i)=>q+n[i]*off)};
const shell=(m,off=0,o2={})=>{const{u0=0,u1=1,v0=0,v1=1,nu=150,nv=34}=o2,full=u1-u0>=1;return surf((a,b)=>{const u=lerp(u0,u1,a),t=typeof v1=='function'?v1(u,a):v1,s=typeof v0=='function'?v0(u,a):v0;return at(u,lerp(s,t,b),typeof off=='function'?off(a,b):off)},nu,nv,m,full)};
/* a path laid on the upper: list of [u,v] */
const path=(l,r,m,off=1,n=26)=>{const p=[];for(let i=0;i<=n;i++){const x=i/n*(l.length-1),j=Math.min(l.length-2,Math.floor(x)),f=x-j;const g=q=>l[clamp(q,0,l.length-1)],h=c=>{const a=g(j-1)[c],b=g(j)[c],d=g(j+1)[c],e=g(j+2)[c];return .5*(2*b+(d-a)*f+(2*a-5*b+4*d-e)*f*f+(3*b-a-3*d+e)*f*f*f)};p.push(at(h(0),clamp(h(1),0,1),off))}return tube(p,r,m,n*2)};
/* soft tongue under the throat */
const tongue=(m,z1=6)=>surf((a,b)=>{const x=lerp(66,-37,a),t=clamp((58-x)/70),w=lerp(9,19,t),y=lerp(-w,w,b)+1.5,zc=lerp(63,93,clamp((62-x)/80))+dz+z1*Math.pow(clamp((-14-x)/36),1.4);return[x-6*clamp((-14-x)/36),y,zc-1-Math.pow((y-1.5)/w,2)*7]},40,16,m);
const lace=(m,rows=5,r=1.9)=>{const g=new T.Group(),e=(i,s)=>{const u=s<0?lerp(5.05,8.1,i/(rows-1))/18:1-lerp(5.05,8.1,i/(rows-1))/18;return at(u,.955,1.6)};const X=(p,q)=>{const c=p.map((v,i)=>(v+q[i])/2);c[2]+=5.5;const l=[];for(let i=0;i<=10;i++){const t=i/10,m1=1-t;l.push([0,1,2].map(k=>m1*m1*p[k]+2*m1*t*c[k]+t*t*q[k]))}const t=tube(l,r,m,30);g.add(t)};for(let i=0;i<rows-1;i++){X(e(i,-1),e(i+1,1));X(e(i,1),e(i+1,-1))}X(e(rows-1,-1),e(rows-1,1));for(let i=0;i<rows;i++)for(const s of[-1,1]){const p=e(i,s),k=sh(new T.Mesh(new T.TorusGeometry(2.6,.9,10,20),K.plastic('#26282b')));k.position.set(...p);k.rotation.x=s*.9;g.add(k)}
/* bow */
const a=e(0,-1),b=e(0,1),c=[(a[0]+b[0])/2-1,(a[1]+b[1])/2,(a[2]+b[2])/2+6];X(a,c);X(b,c);for(const s of[-1,1]){g.add(tube([c,[c[0]+9,c[1]+s*13,c[2]+7],[c[0]+17,c[1]+s*25,c[2]-3],[c[0]+10,c[1]+s*20,c[2]-1],[c[0]+1,c[1]+s*3,c[2]+1]],r,m,60));g.add(tube([c,[c[0]+13,c[1]+s*8,c[2]+3],[c[0]+27,c[1]+s*16,c[2]-9],[c[0]+36,c[1]+s*24,c[2]-26]],r,m,50))}const kn=sh(new T.Mesh(new T.SphereGeometry(3.6,16,12),m));kn.position.set(...c);g.add(kn);return g};
/* cuff that rises from the collar and hugs the ankle */
const CU=[[-124,0],[-116,-20],[-96,-29.5],[-72,-31],[-50,-25],[-36,-12],[-33,1],[-36,14],[-50,26],[-72,31],[-96,29],[-116,19]];
const cuff=(m,h=32,z0=-6)=>surf((a,b)=>{const p=cr(CU,a),bk=clamp((-60-p[0])/60),fr=clamp((p[0]+60)/26),z=lerp(78,96,bk)+dz+fr*3+z0,s=1+Math.sin(b*PI)*.05-b*.03+.0*fr;return[(p[0]+80)*s-80-b*h*.05,p[1]*s,z+b*(h+bk*6)]},90,14,m,true);
const insole=m=>surf((a,b)=>{const p=cr(B,a),q=Math.sqrt(b),x=lerp(-5,p[0],q),y=lerp(0,p[1],q);return[x,y,base(x,y)+.6]},80,12,m,true);
return{S,N,at,shell,path,tongue,lace,cuff,insole,B,Q}};
return{make,cr,bed,OUT,LOW}})();
