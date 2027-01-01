/* FOUND FORMS: run the page's own live rules (found-forms/live.js) without a browser and save the geometry for tools/ff_table_render.py.
   usage: node tools/ff_export.js OUT.json */
const fs=require('fs'),path=require('path');let s=fs.readFileSync(path.join(__dirname,'../found-forms/live.js'),'utf8');
s=s.replace("/* ---------- bench: header","globalThis.__R=R;globalThis.__h={net,relax,catmull,top,setDraw:function(f){draw3=f}};return;\n/* ---------- bench: header");
globalThis.matchMedia=()=>({matches:false});globalThis.document={documentElement:{dataset:{}},querySelectorAll:()=>[]};
eval(s);const R=globalThis.__R,h=globalThis.__h,o={};
const run=(S,r,n)=>{let k=0;while(r.step(S)&&k++<n);return S};
o.coral=[0,1].map(seed=>{const S={seed,width:8.5};R.coral.init(S);run(S,R.coral,4000);return S.x.map((x,i)=>[x,S.y[i]])});
const N=h.net();{const S={N,load:62};run(S,R.shells,4000)}const a=h.catmull(N.V,N.F),b=h.catmull(a.V,a.F);o.shell={V:b.V,F:b.F,rise:h.top(N)};o.shellNet={V:N.V,F:N.F};
const grab=(r,S)=>{let g;h.setDraw((c,w,H,V,F)=>{g={V,F}});r.init(S);r.draw(S,null,600,400);return g};
o.vase=grab(R.vase,{freq:3.5,amp:30});
{const S={snap:24};R.clusters.init(S);run(S,R.clusters,500);o.beads=S.p.map(p=>[p[0],p[1]])}
fs.writeFileSync(process.argv[2],JSON.stringify(o));console.log(o.coral.map(c=>c.length),o.shell.V.length,o.shell.rise,o.vase.V.length,o.beads.length);
