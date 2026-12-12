// Tiny linear 3D frame (Euler-Bernoulli) solver: CSR assembly + Jacobi-PCG.
function buildModel(N,E,G,opt){
  const Em=opt.E,nu=opt.nu,b=opt.b,Gm=Em/(2*(1+nu)),A=b*b,I=b**4/12,J=0.1406*b**4;
  const nN=N.length/3,nE=E.length/2,nd=6*nN;
  const fixed=new Uint8Array(nd);for(const g of G)for(let k=0;k<3;k++)fixed[6*g+k]=1;
  const rows=Array.from({length:nd},()=>new Map());const T=[],L=[];
  for(let e=0;e<nE;e++){const a=E[2*e],c=E[2*e+1];
    const dx=N[3*c]-N[3*a],dy=N[3*c+1]-N[3*a+1],dz=N[3*c+2]-N[3*a+2],l=Math.hypot(dx,dy,dz);
    const ex=[dx/l,dy/l,dz/l];let v=Math.abs(ex[2])>0.9?[1,0,0]:[0,0,1];
    let ey=[v[1]*ex[2]-v[2]*ex[1],v[2]*ex[0]-v[0]*ex[2],v[0]*ex[1]-v[1]*ex[0]];const ny=Math.hypot(...ey);ey=ey.map(x=>x/ny);
    const ez=[ex[1]*ey[2]-ex[2]*ey[1],ex[2]*ey[0]-ex[0]*ey[2],ex[0]*ey[1]-ex[1]*ey[0]];
    const R=[ex,ey,ez];T.push(R);L.push(l);
    const k=localK(Em,Gm,A,I,I,J,l);
    // global = Tt k T, T = blockdiag(R x4)
    const kg=rot(k,R);const dofs=[];for(let i=0;i<6;i++)dofs.push(6*a+i);for(let i=0;i<6;i++)dofs.push(6*c+i);
    for(let i=0;i<12;i++){const di=dofs[i];if(fixed[di])continue;const row=rows[di];for(let j=0;j<12;j++){const dj=dofs[j];if(fixed[dj])continue;const val=kg[i*12+j];if(val!==0)row.set(dj,(row.get(dj)||0)+val)}}}
  // tiny diagonal stabiliser on free rotational dofs of nodes with weak rotation stiffness
  const ptr=new Int32Array(nd+1);let nnz=0;for(let i=0;i<nd;i++){nnz+=fixed[i]?1:rows[i].size;ptr[i+1]=nnz}
  const col=new Int32Array(nnz),val=new Float64Array(nnz),diag=new Float64Array(nd);
  for(let i=0;i<nd;i++){let p=ptr[i];if(fixed[i]){col[p]=i;val[p]=1;diag[i]=1;continue}
    const ent=[...rows[i].entries()].sort((x,y)=>x[0]-y[0]);for(const [j,vv] of ent){col[p]=j;val[p]=vv;if(j===i)diag[i]=vv;p++}}
  for(let i=0;i<nd;i++)if(!(diag[i]>0)){diag[i]=1}
  return {nN,nE,nd,ptr,col,val,diag,fixed,T,L,E:E,A,I,J,b,Em,Gm};
}
function localK(E,G,A,Iy,Iz,J,l){const k=new Float64Array(144),s=(i,j,v)=>{k[i*12+j]+=v;if(i!==j)k[j*12+i]+=v};
  const a=E*A/l,t=G*J/l,z12=12*E*Iz/l**3,z6=6*E*Iz/l**2,z4=4*E*Iz/l,z2=2*E*Iz/l,y12=12*E*Iy/l**3,y6=6*E*Iy/l**2,y4=4*E*Iy/l,y2=2*E*Iy/l;
  s(0,0,a);s(0,6,-a);s(6,6,a);s(3,3,t);s(3,9,-t);s(9,9,t);
  s(1,1,z12);s(1,5,z6);s(1,7,-z12);s(1,11,z6);s(5,5,z4);s(5,7,-z6);s(5,11,z2);s(7,7,z12);s(7,11,-z6);s(11,11,z4);
  s(2,2,y12);s(2,4,-y6);s(2,8,-y12);s(2,10,-y6);s(4,4,y4);s(4,8,y6);s(4,10,y2);s(8,8,y12);s(8,10,y6);s(10,10,y4);
  return k}
function rot(k,R){const T=new Float64Array(144);for(let b=0;b<4;b++)for(let i=0;i<3;i++)for(let j=0;j<3;j++)T[(3*b+i)*12+3*b+j]=R[i][j];
  const tmp=new Float64Array(144),out=new Float64Array(144);
  for(let i=0;i<12;i++)for(let j=0;j<12;j++){let s=0;for(let m=0;m<12;m++)s+=k[i*12+m]*T[m*12+j];tmp[i*12+j]=s}
  for(let i=0;i<12;i++)for(let j=0;j<12;j++){let s=0;for(let m=0;m<12;m++)s+=T[m*12+i]*tmp[m*12+j];out[i*12+j]=s}return out}
function spmv(M,x,y){const {ptr,col,val,nd}=M;for(let i=0;i<nd;i++){let s=0;for(let p=ptr[i];p<ptr[i+1];p++)s+=val[p]*x[col[p]];y[i]=s}}
function solve(M,f,x0,tol=1e-6,maxIt=4000){const n=M.nd,x=x0?Float64Array.from(x0):new Float64Array(n),r=new Float64Array(n),z=new Float64Array(n),p=new Float64Array(n),q=new Float64Array(n);
  for(let i=0;i<n;i++)if(M.fixed[i])f[i]=0;
  spmv(M,x,q);for(let i=0;i<n;i++)r[i]=f[i]-q[i];let bn=0;for(let i=0;i<n;i++)bn+=f[i]*f[i];bn=Math.sqrt(bn)||1;
  for(let i=0;i<n;i++){z[i]=r[i]/M.diag[i];p[i]=z[i]}let rz=0;for(let i=0;i<n;i++)rz+=r[i]*z[i];let it=0;
  for(;it<maxIt;it++){spmv(M,p,q);let pq=0;for(let i=0;i<n;i++)pq+=p[i]*q[i];const al=rz/pq;let rn=0;for(let i=0;i<n;i++){x[i]+=al*p[i];r[i]-=al*q[i];rn+=r[i]*r[i]}
    if(Math.sqrt(rn)/bn<tol)break;let rz2=0;for(let i=0;i<n;i++){z[i]=r[i]/M.diag[i];rz2+=r[i]*z[i]}const be=rz2/rz;rz=rz2;for(let i=0;i<n;i++)p[i]=z[i]+be*p[i]}
  return {x,it}}
function stresses(M,N,x,fy){const out=new Float32Array(M.nE);const c=M.b/2;
  for(let e=0;e<M.nE;e++){const a=M.E[2*e],b=M.E[2*e+1],R=M.T[e],l=M.L[e];const ug=[];for(let i=0;i<6;i++)ug.push(x[6*a+i]);for(let i=0;i<6;i++)ug.push(x[6*b+i]);
    const ul=new Float64Array(12);for(let blk=0;blk<4;blk++)for(let i=0;i<3;i++){let s=0;for(let j=0;j<3;j++)s+=R[i][j]*ug[3*blk+j];ul[3*blk+i]=s}
    const k=localK(M.Em,M.Gm,M.A,M.I,M.I,M.J,l);const f=new Float64Array(12);for(let i=0;i<12;i++){let s=0;for(let j=0;j<12;j++)s+=k[i*12+j]*ul[j];f[i]=s}
    let m=0;const Nn=Math.abs(f[0]),Tt=Math.abs(f[3]),tau=Tt/(0.208*M.b**3);for(const sg of [0.2113,0.7887]){const My=Math.abs(-f[4]*(1-sg)+f[10]*sg),Mz=Math.abs(-f[5]*(1-sg)+f[11]*sg);const sgm=Nn/M.A+(My+Mz)*c/M.I;m=Math.max(m,Math.sqrt(sgm*sgm+3*tau*tau))}
    out[e]=m/fy}return out}


let M=null,N=null,X=null;
onmessage=e=>{const m=e.data;
 if(m.t==='init'){N=m.n;const t0=performance.now();M=buildModel(m.n,m.e,m.g,{E:26,nu:0.44,b:2.6282});postMessage({t:'ready',ms:performance.now()-t0,nd:M.nd});return}
 if(m.t==='solve'){let tot=0;for(const v of m.forces)tot+=v;if(tot<1.5){X=null;postMessage({t:'res',u:new Float32Array(3*M.nN),s:new Float32Array(M.nE),dm:0,um:0,ms:0,it:0,id:m.id});return}const f=new Float64Array(M.nd);for(let i=0;i<m.nodes.length;i++)f[6*m.nodes[i]+2]=-m.forces[i];const t0=performance.now();const r=solve(M,f,X,2e-5,1500);X=r.x;
   const s=stresses(M,N,X,8*2.14);const u=new Float32Array(3*M.nN);let dm=0;for(let i=0;i<M.nN;i++){u[3*i]=X[6*i]*0.727;u[3*i+1]=X[6*i+1]*0.727;u[3*i+2]=X[6*i+2]*0.727;dm=Math.max(dm,Math.hypot(u[3*i],u[3*i+1],u[3*i+2]))}
   let um=0;for(let k=0;k<s.length;k++)um=Math.max(um,s[k]);postMessage({t:'res',u,s,dm,um,ms:performance.now()-t0,it:r.it,id:m.id},[u.buffer,s.buffer])}};
