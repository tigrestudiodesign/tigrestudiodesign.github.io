/* GRASSHOPPER, BRICK BY BRICK — site script (Tigre Studio) */
(function(){
const D=window.BB, PAGE=document.body.dataset.page, ROOT=PAGE==='home'?'./':'../';
const COL={cherry:'#FF2D55',orange:'#FF8A00',yellow:'#FFD60A',lime:'#8BDB2A',cyan:'#22C7E8',blue:'#2D7BEF',grape:'#A35CFF',acid:'#D7FF3A'};
const HOT='#FF5A1F';
const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
let lang='en';
try{lang=localStorage.getItem('bb-lang')||((navigator.language||'').startsWith('es')?'es':'en')}catch(e){}
const L=v=>v==null?'':typeof v==='string'?v:(v[lang]??v.en);
const U=()=>D.ui[lang];
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const $=(s,r=document)=>r.querySelector(s), $$=(s,r=document)=>[...r.querySelectorAll(s)];

/* colour utils */
function hx(h){h=h.replace('#','');return[parseInt(h.slice(0,2),16),parseInt(h.slice(2,4),16),parseInt(h.slice(4,6),16)]}
function mix(h,t,a){const c=hx(h),d=hx(t);return'#'+c.map((v,i)=>Math.round(v+(d[i]-v)*a).toString(16).padStart(2,'0')).join('')}
const lt=(h,a)=>mix(h,'#ffffff',a), dk=(h,a)=>mix(h,'#000000',a);
function heat(t){/* turbo-ish, CDFAM-style */const s=[[48,18,59],[70,107,227],[40,187,236],[49,241,152],[164,252,60],[237,208,58],[251,128,34],[205,43,9],[122,4,3]];t=Math.max(0,Math.min(1,t))*(s.length-1);const i=Math.floor(t),f=t-i,a=s[i],b=s[Math.min(i+1,s.length-1)];return`rgb(${a.map((v,k)=>Math.round(v+(b[k]-v)*f)).join(',')})`}

/* ---------- theme + language ---------- */
function setTheme(t){document.documentElement.dataset.theme=t;try{localStorage.setItem('tigre-theme',t)}catch(e){}}
function curTheme(){return document.documentElement.dataset.theme||(matchMedia('(prefers-color-scheme: light)').matches?'light':'dark')}

/* ---------- isometric jelly bricks (SVG) ---------- */
const C30=Math.cos(Math.PI/6),S30=.5;
function P(x,y,z,u){return[(x-y)*C30*u,(x+y)*S30*u-z*u]}
const pts=a=>a.map(p=>p[0].toFixed(1)+','+p[1].toFixed(1)).join(' ');
let gid=0;
function jellyDefs(c,id){return`<linearGradient id="t${id}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${lt(c,.55)}"/><stop offset=".55" stop-color="${lt(c,.12)}"/><stop offset="1" stop-color="${c}"/></linearGradient>
<linearGradient id="l${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${c}"/><stop offset="1" stop-color="${dk(c,.35)}"/></linearGradient>
<linearGradient id="r${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${dk(c,.12)}"/><stop offset="1" stop-color="${dk(c,.5)}"/></linearGradient>`}
function brickSVG(b,ox,oy,oz,u,extra){
 const id=++gid,c=COL[b.c]||b.c,H=1.2*b.h,x0=ox,y0=oy,x1=ox+b.w,y1=oy+b.d,z0=oz,z1=oz+H;
 const op=b.ghost?.28:.93, dash=b.ghost?' stroke-dasharray="4 4"':'';
 let s=`<defs>${jellyDefs(c,id)}</defs><g opacity="${op}">`;
 const ol=`stroke="${dk(c,.45)}" stroke-width="1"${dash}`;
 if(b.round){
  const cx=ox+b.w/2,cy=oy+b.d/2,r=(b.thin?.22:b.w/2*.96);
  const [bx,by]=P(cx,cy,z0,u),[tx,ty]=P(cx,cy,z1,u),rx=1.2247*r*u,ry=.7071*r*u;
  s+=`<path d="M${bx-rx},${by} A${rx},${ry} 0 0 0 ${bx+rx},${by} L${tx+rx},${ty} L${tx-rx},${ty} Z" fill="url(#l${id})" ${ol}/>`;
  s+=`<ellipse cx="${tx}" cy="${ty}" rx="${rx}" ry="${ry}" fill="url(#t${id})" ${ol}/>`;
  s+=`<ellipse cx="${tx-rx*.35}" cy="${ty-ry*.25}" rx="${rx*.38}" ry="${ry*.3}" fill="#fff" opacity=".45"/>`;
  if(!b.tile&&!b.thin){const sr=Math.min(.3,r*.6);s+=stud(cx,cy,z1,sr,u,c,id)}
 }else{
  const top=[P(x0,y0,z1,u),P(x1,y0,z1,u),P(x1,y1,z1,u),P(x0,y1,z1,u)],
        lf=[P(x0,y1,z1,u),P(x1,y1,z1,u),P(x1,y1,z0,u),P(x0,y1,z0,u)],
        rt=[P(x1,y0,z1,u),P(x1,y1,z1,u),P(x1,y1,z0,u),P(x1,y0,z0,u)];
  s+=`<polygon points="${pts(lf)}" fill="url(#l${id})" ${ol}/><polygon points="${pts(rt)}" fill="url(#r${id})" ${ol}/><polygon points="${pts(top)}" fill="url(#t${id})" ${ol}/>`;
  /* jelly specular streak on the front edge */
  const a=P(x0+.15,y1,z1-.12,u),b2=P(x1-.4,y1,z1-.12,u);
  s+=`<line x1="${a[0]}" y1="${a[1]}" x2="${b2[0]}" y2="${b2[1]}" stroke="#fff" stroke-width="${u*.12}" stroke-linecap="round" opacity=".5"/>`;
  if(!b.tile){const st=[];for(let i=0;i<b.w;i++)for(let j=0;j<b.d;j++)st.push([i,j]);st.sort((p,q)=>(p[0]+p[1])-(q[0]+q[1]));
   st.forEach(([i,j])=>{s+=stud(x0+i+.5,y0+j+.5,z1,.3,u,c,id)})}
  if(b.print){const[cx,cy]=P(x0+b.w/2,y0+b.d/2,z1,u);s+=`<text x="${cx}" y="${cy+4}" text-anchor="middle" font-family="JBM,monospace" font-weight="700" font-size="${u*.55}" fill="${dk(c,.6)}" transform="rotate(0)">${esc(b.print)}</text>`}
  if(b.idx!=null){for(let i=0;i<b.w;i++){const[px,py]=P(x0+i+.5,y1+.9,z0,u);s+=`<text x="${px}" y="${py+10}" text-anchor="middle" font-family="JBM,monospace" font-weight="700" font-size="${u*.42}" fill="${i===b.idx?HOT:'var(--muted)'}">${i}</text>`}
   const[hx2,hy2]=P(x0+b.idx+.5,y0+.5,z1+.55,u);s+=`<circle cx="${hx2}" cy="${hy2}" r="${u*.42}" fill="none" stroke="${HOT}" stroke-width="2"/>`}
 }
 s+='</g>';return s;
}
function stud(cx,cy,z,r,u,c,id){const[bx,by]=P(cx,cy,z,u),[tx,ty]=P(cx,cy,z+.22,u),rx=1.2247*r*u,ry=.7071*r*u;
 return`<path d="M${bx-rx},${by} A${rx},${ry} 0 0 0 ${bx+rx},${by} L${tx+rx},${ty} L${tx-rx},${ty} Z" fill="url(#l${id})" stroke="${dk(c,.45)}" stroke-width=".8"/><ellipse cx="${tx}" cy="${ty}" rx="${rx}" ry="${ry}" fill="${lt(c,.45)}" stroke="${dk(c,.4)}" stroke-width=".8"/><ellipse cx="${tx-rx*.3}" cy="${ty-ry*.2}" rx="${rx*.35}" ry="${ry*.3}" fill="#fff" opacity=".6"/>`}

/* lay a set of bricks out; returns {svg,bbox,anchors} in local coords */
function brickGroup(bricks,u){
 let x=0,prev=null,parts=[],boxes=[];
 bricks.forEach(b=>{let ox,oy=0,oz=0;
  if(b.stack&&prev){ox=prev.ox+(prev.w-b.w)/2;oy=prev.oy+(prev.d-b.d)/2;oz=prev.oz+1.2*prev.h}else{ox=prev?x+ (b.bag?1.4:1):0;}
  const H=1.2*b.h;const c=[P(ox,oy,oz,u),P(ox+b.w,oy,oz,u),P(ox+b.w,oy+b.d,oz,u),P(ox,oy+b.d,oz,u),P(ox,oy,oz+H+.25,u),P(ox+b.w,oy,oz+H+.25,u),P(ox+b.w,oy+b.d,oz+H+.25,u),P(ox,oy+b.d,oz+H+.25,u)];
  const bb={x0:Math.min(...c.map(p=>p[0])),x1:Math.max(...c.map(p=>p[0])),y0:Math.min(...c.map(p=>p[1])),y1:Math.max(...c.map(p=>p[1]))};
  parts.push({b,ox,oy,oz,bb});boxes.push(bb);
  if(!b.stack)x=ox+b.w;prev={ox,oy,oz,w:b.w,d:b.d,h:b.h};
 });
 /* draw back-to-front: by depth (ox+oy) then z */
 const order=[...parts].sort((p,q)=>(p.ox+p.oy)-(q.ox+q.oy)||p.oz-q.oz);
 let svg='';order.forEach(p=>{
  if(p.b.bag){const m=8,bb=p.bb;svg+=`<rect x="${bb.x0-m}" y="${bb.y0-m}" width="${bb.x1-bb.x0+2*m}" height="${bb.y1-bb.y0+2*m}" rx="14" fill="none" stroke="var(--muted)" stroke-width="1.2" stroke-dasharray="5 5"/><text x="${(bb.x0+bb.x1)/2}" y="${bb.y1+m+16}" text-anchor="middle" class="hud">${esc(p.b.bag)}</text>`}
  svg+=brickSVG(p.b,p.ox,p.oy,p.oz,u)});
 const bbox={x0:Math.min(...boxes.map(b=>b.x0)),x1:Math.max(...boxes.map(b=>b.x1)),y0:Math.min(...boxes.map(b=>b.y0)),y1:Math.max(...boxes.map(b=>b.y1))+(parts.some(p=>p.b.bag)?30:0)+(parts.some(p=>p.b.idx!=null)?22:0)};
 return{svg,bbox};
}

/* ---------- Grasshopper nodes (SVG) ---------- */
function nodeSVG(n,x,y){
 const ports=Math.max((n.ins||[]).length,(n.outs||[]).length,1);
 let w=150,h=26+ports*20,s='',inP=[],outP=[];
 if(n.t==='comp'){
  const fill=n.warn?'#FF8A00':n.err?'#E92100':n.hot?HOT:null;
  s+=`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="6" class="ndb" ${fill?`style="fill:${fill};stroke:${fill}"`:''}/>`;
  s+=`<rect x="${x+30}" y="${y+4}" width="${w-60}" height="${h-8}" rx="3" fill="${fill?'rgba(0,0,0,.18)':'var(--card)'}"/>`;
  s+=`<text x="${x+w/2}" y="${y+h/2+4.5}" text-anchor="middle" class="ndt" ${fill?'style="fill:#0B0B0C"':''} font-size="${n.name.length>9?10.5:13}">${esc(n.name)}</text>`;
  (n.ins||[]).forEach((p,i)=>{const py=y+13+(h-26)/(n.ins.length)*(i+.5)+ (n.ins.length===1?0:0);inP.push([x,py]);s+=`<circle cx="${x}" cy="${py}" r="4.5" fill="var(--card)" stroke="var(--ink)" stroke-width="1.5"/><text x="${x+9}" y="${py+3.5}" class="ndp" ${fill?'style="fill:#0B0B0C"':''}>${esc(p)}</text>`});
  (n.outs||[]).forEach((p,i)=>{const py=y+13+(h-26)/(n.outs.length)*(i+.5);outP.push([x+w,py]);s+=`<circle cx="${x+w}" cy="${py}" r="4.5" fill="var(--card)" stroke="var(--ink)" stroke-width="1.5"/><text x="${x+w-9}" y="${py+3.5}" text-anchor="end" class="ndp" ${fill?'style="fill:#0B0B0C"':''}>${esc(p)}</text>`});
  if(n.sub)s+=`<text x="${x+w/2}" y="${y+h+16}" text-anchor="middle" class="hud">${esc(n.sub)}</text>`,h+=18;
  if(n.warn||n.err){s+=`<g transform="translate(${x+w-6},${y-12})"><rect width="20" height="20" rx="10" fill="${n.warn?'#FF8A00':'#E92100'}"/><text x="10" y="14.5" text-anchor="middle" font-family="JBM" font-weight="700" font-size="13" fill="#0B0B0C">!</text></g>`}
  if(n.menu){const mx=x+w+14,my=y+4;s+=`<rect x="${mx}" y="${my}" width="104" height="${n.menu.length*22+8}" rx="4" fill="var(--card)" stroke="var(--line)"/>`+n.menu.map((m,i)=>`<text x="${mx+12}" y="${my+21+i*22}" class="ndp" style="font-size:11px;${m.startsWith('Bake')?`fill:${HOT}`:''}">${esc(m)}</text>`).join('');w+=118}
 }else if(n.t==='param'){h=32;w=140;s+=`<path d="M${x+10},${y} h${w-20} l10,${h/2} l-10,${h/2} h-${w-20} l-10,-${h/2} z" class="ndb"/><text x="${x+w/2}" y="${y+21}" text-anchor="middle" class="ndt">${esc(n.name)}</text>`;inP.push([x,y+h/2]);outP.push([x+w,y+h/2])}
 else if(n.t==='slider'){w=230;h=34;s+=`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="5" class="ndb"/><text x="${x+10}" y="${y+21}" class="ndp" style="font-size:11px">${esc(n.name)}</text><line x1="${x+70}" y1="${y+17}" x2="${x+175}" y2="${y+17}" stroke="var(--muted)" stroke-width="2"/><polygon points="${x+118},${y+9} ${x+126},${y+17} ${x+118},${y+25} ${x+110},${y+17}" fill="${HOT}"/><text x="${x+w-8}" y="${y+21}" text-anchor="end" class="ndp" style="font-size:11px">${esc(n.v)}</text>`;outP.push([x+w,y+h/2])}
 else if(n.t==='toggle'){w=150;h=34;s+=`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="5" class="ndb"/><text x="${x+10}" y="${y+21}" class="ndp" style="font-size:11px">${esc(n.name)}</text><rect x="${x+84}" y="${y+6}" width="58" height="22" rx="3" fill="${HOT}"/><text x="${x+113}" y="${y+21}" text-anchor="middle" class="ndp" style="fill:#0B0B0C">${esc(n.v)}</text>`;outP.push([x+w,y+h/2])}
 else if(n.t==='panel'){w=150;h=70;s+=`<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="#F7E98E" stroke="#B9A73A"/><text x="${x+10}" y="${y+22}" font-family="JBM" font-size="12" fill="#0B0B0C">${esc(n.v)}</text><text x="${x+10}" y="${y+40}" font-family="JBM" font-size="10" fill="#57524B">notes, numbers, text</text>`;inP.push([x,y+h/2]);outP.push([x+w,y+h/2])}
 else if(n.t==='list'){w=130;h=26+n.items.length*17;s+=`<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="#F7E98E" stroke="#B9A73A"/><text x="${x+8}" y="${y+16}" font-family="JBM" font-size="10" fill="#57524B">{0}</text>`+n.items.map((it,i)=>`<text x="${x+10}" y="${y+34+i*17}" font-family="JBM" font-size="11" fill="${i===n.hi?'#AD3409':'#0B0B0C'}" font-weight="${i===n.hi?700:400}">${i}  ${esc(it)}${i===n.hi?'  ←':''}</text>`).join('');inP.push([x,y+h/2])}
 else if(n.t==='tree'){w=170;h=30+n.br.length*24;s+=`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="5" class="ndb"/>`+(n.label?`<text x="${x+10}" y="${y+18}" class="ndp" style="font-size:10.5px;fill:${HOT}">${esc(n.label)}</text>`:'')+
  n.br.map((b,i)=>{const yy=y+(n.label?30:12)+i*24,cnt=n.n[i];return`<text x="${x+10}" y="${yy+12}" class="ndp" style="font-size:11px">${esc(b)}</text>`+(cnt?Array.from({length:Math.min(cnt,9)},(_,k)=>`<rect x="${x+70+k*10}" y="${yy+2}" width="7" height="12" rx="1.5" fill="${heat((i+.5)/Math.max(n.br.length,1))}"/>`).join(''):'')}).join('');if(!n.label)h-=12;inP.push([x,y+h/2]);outP.push([x+w,y+h/2])}
 else if(n.t==='file'){w=110;h=130;s+=`<path d="M${x},${y} h${w-26} l26,26 v${h-26} h-${w} z" class="ndb"/><path d="M${x+w-26},${y} v26 h26" fill="none" stroke="var(--ink)" stroke-width="1.5"/><text x="${x+w/2}" y="${y+70}" text-anchor="middle" class="ndt" style="font-size:22px">.GH</text><text x="${x+w/2}" y="${y+h+18}" text-anchor="middle" class="hud">${esc(n.name)}</text>`;inP.push([x,y+h/2]);h+=22}
 return{s,w,h,inP,outP};
}

function goo(a,b,c,id,anim=true){/* tapered jelly wire a→b */
 const dx=Math.max(40,Math.abs(b[0]-a[0])*.5);const d=`M${a[0]},${a[1]} C${a[0]+dx},${a[1]} ${b[0]-dx},${b[1]} ${b[0]},${b[1]}`;
 return`<defs><linearGradient id="w${id}" gradientUnits="userSpaceOnUse" x1="${a[0]}" y1="0" x2="${b[0]}" y2="0"><stop offset="0" stop-color="${c}"/><stop offset="1" stop-color="${HOT}"/></linearGradient></defs>
 <path d="${d}" fill="none" stroke="url(#w${id})" stroke-width="7" stroke-linecap="round" opacity=".9"/><path d="${d}" fill="none" stroke="#fff" stroke-width="1.6" stroke-linecap="round" opacity=".55" ${anim?'class="flow"':''}/>
 <circle cx="${a[0]}" cy="${a[1]}" r="6" fill="${c}"/><circle cx="${b[0]}" cy="${b[1]}" r="6" fill="${HOT}"/>`}

/* the drawing sheet for one pair */
function sheet(pair,num,total,vol){
 const VW=760,VH=440;let s=`<svg class="sv" viewBox="0 0 ${VW} ${VH}" role="img" aria-label="${esc(L(pair.a)+' = '+L(pair.b))}">`;
 /* dot grid */
 s+=`<defs><pattern id="g${num}${vol}" width="20" height="20" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" class="gdot"/></pattern></defs><rect width="${VW}" height="${VH}" fill="url(#g${num}${vol})"/>`;
 /* bricks — fit into left 330×300 box */
 const g=brickGroup(pair.bricks,24),bw=g.bbox.x1-g.bbox.x0,bh=g.bbox.y1-g.bbox.y0,sc=Math.min(300/bw,250/bh,1.6),bx=40+(320-bw*sc)/2-g.bbox.x0*sc,by=90+(260-bh*sc)/2-g.bbox.y0*sc;
 s+=`<g transform="translate(${bx.toFixed(1)},${by.toFixed(1)}) scale(${sc.toFixed(3)})">${g.svg}</g>`;
 const B={x0:bx+g.bbox.x0*sc,x1:bx+g.bbox.x1*sc,y0:by+g.bbox.y0*sc,y1:by+g.bbox.y1*sc};
 /* HUD callout on the brick (jellyfish style) */
 const hx=Math.max(26,B.x0-6),hy=Math.max(52,B.y0-26),code=`BRK-${vol}${String(num).padStart(2,'0')}`;
 s+=`<rect x="${B.x0+(B.x1-B.x0)*.35-4}" y="${B.y0+10}" width="8" height="8" class="hudl"/><path d="M${B.x0+(B.x1-B.x0)*.35},${B.y0+10} L${hx+60},${hy+6} L${hx},${hy+6}" class="hudl"/><text x="${hx}" y="${hy}" class="hud">${code} · ${esc(L(pair.a))}</text>`;
 /* dimension line under the bricks (spec sheet) */
 const dy=Math.min(VH-34,B.y1+20);
 s+=`<line x1="${B.x0}" y1="${dy}" x2="${B.x1}" y2="${dy}" class="dim"/><line x1="${B.x0}" y1="${dy-6}" x2="${B.x0}" y2="${dy+6}" class="dim"/><line x1="${B.x1}" y1="${dy-6}" x2="${B.x1}" y2="${dy+6}" class="dim"/><text x="${(B.x0+B.x1)/2}" y="${dy+16}" text-anchor="middle" class="dimt">${pair.bricks.map(b=>b.w+'×'+b.d).filter((v,i,a)=>a.indexOf(v)===i).join(' + ')} · ${esc(U().nts)}</text>`;
 /* nodes — stack in right column */
 const N=pair.nodes.map(n=>nodeSVG(n,0,0));const tot=N.reduce((a,n)=>a+n.h,0)+(N.length-1)*22;let ny=Math.max(40,(VH-tot)/2),first=null,prevOut=null,html='';
 N.forEach((m,i)=>{const chain=pair.nodes.every(x=>x.t==='comp');const nx=Math.min(VW-m.w-26,(chain?440:470)+(chain?(i%2)*90:(i%2)*(pair.nodes.length>2?24:0)));const r=nodeSVG(pair.nodes[i],nx,ny);html+=r.s;
  if(i===0)first=r;
  if(prevOut&&r.inP.length&&pair.nodes[i-1].t==='comp'&&pair.nodes[i].t==='comp')html=goo(prevOut,r.inP[0],'#8a857c','n'+vol+num+i,true)+html;
  prevOut=r.outP[0]||null;ny+=r.h+22});
 const target=first.inP[0]||[first.outP[0]?first.outP[0][0]-first.w:470,ny];
 s+=goo([B.x1+8,(B.y0+B.y1)/2],[target[0]-2,target[1]],COL[pair.bricks[0].c],'b'+vol+num)+html;
 s+=`<text x="${VW-24}" y="30" text-anchor="end" class="hud">CMP · ${esc(pair.nodes[0].name||pair.nodes[0].t.toUpperCase())}</text><path d="M${VW-24},36 h-120" class="hudl"/>`;
 s+='</svg>';
 return`<figure class="sheet reveal">${s}<div class="tb"><div><small>FIG ${String(num).padStart(2,'0')}</small><b>${esc(L(pair.a))} ↔ ${esc(L(pair.b))}</b></div><div><small>${U().sheet}</small><b>${String(num).padStart(2,'0')} / ${String(total).padStart(2,'0')}</b></div><div><small>${U().scale}</small><b>NTS</b></div><div><small>${U().rev}</small><b>A</b></div></div></figure>`;
}

/* ---------- shell ---------- */
const LOGO=`<svg viewBox="0 0 22 22"><rect x="1" y="8" width="20" height="13" rx="3" fill="${HOT}"/><ellipse cx="6.5" cy="8" rx="3" ry="1.6" fill="#FFB08A"/><ellipse cx="15.5" cy="8" rx="3" ry="1.6" fill="#FFB08A"/><rect x="3.5" y="5" width="6" height="3" fill="${HOT}"/><rect x="12.5" y="5" width="6" height="3" fill="${HOT}"/></svg>`;
const SUN='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="4.5"/><path d="M12 1.5v3M12 19.5v3M1.5 12h3M19.5 12h3M4.6 4.6l2.1 2.1M17.3 17.3l2.1 2.1M4.6 19.4l2.1-2.1M17.3 6.7l2.1-2.1"/></svg>';
function bar(){const u=U();return`<div class="stripe"></div><header class="bar"><a class="logo" href="${ROOT}"><i>${LOGO}</i><span>${esc(u.series)}</span></a><nav>
 ${PAGE!=='home'?`<a class="chip" href="../">← ${esc(u.home)}</a>`:''}<a class="chip" href="${PAGE==='home'?'../':'../../'}">TIGRE STUDIO</a>
 <button class="chip" id="lang" aria-label="Español / English">${u.lang}</button><button class="chip" id="theme" aria-label="${u.theme}">${SUN}</button></nav></header>`}
function foot(){return`<footer><div class="wrap"><p class="mono" style="margin-bottom:14px;color:var(--ink)">TIGRE STUDIO · HENRY ORTEGA · <a href="${PAGE==='home'?'../':'../../'}">TIGRESTUDIO.CO</a></p><p>${esc(U().legal)}</p></div></footer><div class="grain"></div>`}

/* ---------- home ---------- */
function home(){
 const u=U();
 const tags=['CANVAS','WIRE','COMPONENT','PARAMETER','NUMBER SLIDER','BOOLEAN TOGGLE','PANEL','LIST','DATA TREE','FLATTEN','GRAFT','CLUSTER','BAKE','LONGEST LIST','PATH MAPPER','MERGE','SIMPLIFY','CLEAN TREE','PARAM VIEWER','{0;1}','LOFT','EXTRUDE','UNIT Z','CIRCLE'];
 const cols=Object.values(COL);
 const rows=Array.from({length:7},(_,r)=>{const seq=[...tags.slice(r*3),...tags.slice(0,r*3)];const one=seq.map((t,i)=>`<span class="tg" style="background:${cols[(i+r)%cols.length]}">${esc(t)}</span>`).join('');return`<div class="row">${one}${one}</div>`}).join('');
 const tk=D.vols.map(v=>{const href=v.slug?`${v.slug}/`:null;const st=v.status==='out'?u.out:v.status==='next'?u.next:u.planned;
  const bars=Array.from({length:42},(_,i)=>`<i style="width:${1+((parseInt(v.n)*7+i*13)%4)}px"></i>`).join('');
  return`<${href?'a href="'+href+'"':'div'} class="tk ${v.status}"><span class="st">${st}</span><div class="paper"><div class="top"><span>BRICK BY BRICK<br>${lang==='es'?'Rollo de tickets':'Graphic ticket roll'}</span><span>VOL <b>${v.n}</b></span></div><canvas width="40" height="40" data-c="${v.c}" data-n="${v.n}"></canvas><h3>${esc(L(v.t))}</h3><p class="s">${esc(L(v.s))}</p><div class="bc">${bars}</div></div></${href?'a':'div'}>`}).join('');
 return bar()+`<main>
 <section class="hero" aria-label="${esc(u.drag)}"><canvas id="play"></canvas>
  <p class="mono muted corner">FIG 00 · ${lang==='es'?'TU PRIMER MODELO, EN GOMITAS':'YOUR FIRST BUILD, IN JELLY'}</p>
  <p class="mono muted hint">${esc(u.drag)}</p>
  <div class="ttl"><p class="mono hot" style="margin-bottom:16px">TIGRE STUDIO · ${esc(u.free)}</p><h1>${lang==='es'?'GRASSHOPPER,<br>LADRILLO <span class="o">A</span> LADRILLO.':'GRASSHOPPER,<br>BRICK <span class="o">BY</span> BRICK.'}</h1><p class="sub">${esc(u.tag)}</p></div>
  <a class="jbh" href="#product"><img src="${ROOT}img/jb-hero.webp" width="1600" height="1000" alt="${lang==='es'?'La pieza de gomita: seis tamaños de silicona translúcida sobre su placa base, tetones cuadrados. Render de los sólidos CAD.':'The jelly brick: six translucent silicone sizes on their base plate, square nubs. Rendered from the CAD solids.'}" fetchpriority="high" decoding="async"><span class="mono">${lang==='es'?'FIG JB-01 · LA PIEZA DE GOMITA · CONCEPTO CAD →':'FIG JB-01 · THE JELLY BRICK · CAD CONCEPT →'}</span></a>
  <button class="chip reset" id="reset">↺ ${esc(u.reset)}</button></section>
 ${caseRow()}
 ${filmSec()}
 ${prodSec()}
 <section class="ribbon" aria-hidden="true"><div class="rows">${rows}</div></section>
 <section class="dither"><canvas id="dz"></canvas><div class="in"><h2>${(lang==='es'?['UNA REGLA.','MIL MODELOS.']:['ONE RULE.','ENDLESS BUILDS.']).map(t=>`<span>${t}</span>`).join('<br>')}</h2><p>${esc(u.manifesto)}</p></div></section>
 <section class="sec"><div class="wrap"><div class="sh"><div><span class="mono kick">${D.vols.length} ${lang==='es'?'VOLÚMENES':'VOLUMES'} · EN / ES</span><h2>${esc(u.vols)}</h2></div><a class="chip hot" href="vol-01/">${esc(u.start)} →</a></div><div class="roll">${tk}</div></div></section>
 ${makeSec()}
 </main>`+foot();
}

/* ---------- the case in 60 seconds ---------- */
/* ---------- the narrated film (home, under the case row) ---------- */
function filmSec(){const es=lang==='es';
 return `<style>${FILMCSS}</style><section class="tfilm" id="film" aria-labelledby="tfilm-h"><div class="tfw">
 <div class="tfk mono"><span><b id="tfilm-h">THE FILM</b> · JELLY BRICK IN 63 SECONDS</span><span>NARRATED FILM · SYNTHETIC VOICE · RENDERED FROM THE MODEL</span></div>
 <figure data-tl-off><video playsinline preload="none" poster="${ROOT}img/film.webp" width="1280" height="720" aria-label="JELLY BRICK, a 63-second narrated film: a soft brick for Grasshopper learners, one rule for six sizes, two bricks clicking together, the clutch cut in half, one shot of silicone, colour by job and what is not proven yet">
  <source src="${ROOT}img/film.mp4" type="video/mp4"><track kind="captions" src="${ROOT}img/film.vtt" srclang="en" label="English" default></video><button type="button" class="tfplay" aria-label="Play the 63-second JELLY BRICK film with sound"><i aria-hidden="true"></i>PLAY FILM · 1:03</button></figure>
 <p class="tfn mono">${es?'Narración en inglés con subtítulos · ':''}Sound on · captions in English · voice: Kokoro open-source text-to-speech (bf_emma), not a real person · every other picture is a render from this page; the shot of two 2 × 2 jelly bricks clicking together was rendered for this film in Blender Cycles from the bricks the clutch section is built from (the CAD part's numbers), with the section render's materials and light.</p>
</div></section>`}
function filmWire(){const f=document.querySelector('.tfilm figure');if(!f)return;const v=f.querySelector('video'),b=f.querySelector('.tfplay');
 b.addEventListener('click',()=>{v.controls=true;v.muted=false;const p=v.play();if(p&&p.catch)p.catch(()=>{})});
 v.addEventListener('play',()=>{b.hidden=true;v.controls=true});v.addEventListener('ended',()=>{b.hidden=false})}
const FILMCSS=`.tfilm{background:var(--ground);color:var(--ink);padding:clamp(22px,4vw,56px) clamp(16px,5vw,72px);border-bottom:1px solid var(--line)}.tfilm .tfw{max-width:1280px;margin:0 auto}.tfilm .tfk{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;font-size:11px;letter-spacing:.14em;color:var(--muted);margin-bottom:12px}.tfilm .tfk b{color:var(--hot-ink)}.tfilm figure{position:relative;margin:0;border:1px solid var(--line);border-radius:6px;overflow:hidden;background:#000}.tfilm video{display:block;width:100%;height:auto;aspect-ratio:16/9}.tfilm .tfn{font-size:11px;line-height:1.5;color:var(--muted);margin:10px 0 0;max-width:90ch}.tfilm .mono{font-family:"JetBrains Mono",ui-monospace,monospace}.tfilm .tfplay{position:absolute;left:clamp(10px,2.5vw,32px);bottom:clamp(10px,2.5vw,32px);display:flex;align-items:center;gap:12px;padding:14px 22px 14px 16px;border:0;border-radius:999px;background:#FF5A1F;color:#0B0B0C;font:700 13px/1 "JetBrains Mono",ui-monospace,monospace;letter-spacing:.12em;white-space:nowrap;cursor:pointer;box-shadow:0 6px 24px rgba(0,0,0,.35)}.tfilm .tfplay:hover,.tfilm .tfplay:focus-visible{background:#F2EEE6;outline:2px solid #FF5A1F;outline-offset:3px}.tfilm .tfplay i{display:block;width:0;height:0;border-left:16px solid currentColor;border-top:10px solid transparent;border-bottom:10px solid transparent;margin-left:4px}.tfilm .tfplay[hidden]{display:none}.tfilm video::cue{font-size:clamp(15px,2vw,26px);line-height:1.3}@media(max-width:600px){.tfilm .tfplay{gap:8px;padding:10px 14px 10px 10px;font-size:11px;letter-spacing:.08em}.tfilm .tfplay i{border-left-width:12px;border-top-width:8px;border-bottom-width:8px}}`;
function caseRow(){const es=lang==='es';
 const c=es?[['QUIÉN','DISEÑADORES GRÁFICOS','Gente que abre Grasshopper por primera vez y ve cajas grises, puertos y ninguna pista.'],['PROBLEMA','EL PRIMER DÍA ASUSTA','Entradas, salidas y árboles de datos llegan juntos, en un idioma de ingeniería.'],['DECISIÓN','CAMBIAR CAJAS POR PIEZAS','Cada componente va junto a la pieza que funciona igual. El curso también se arma con las manos: un ladrillo propio, con su ajuste, color y proceso.'],['RESULTADO','2 VOLÚMENES, 2 IDIOMAS','Gratis y sin registro. El ladrillo es un concepto en CAD: todavía no se ha moldeado.']]
 :[['WHO','GRAPHIC DESIGNERS','People who open Grasshopper for the first time and see grey boxes, ports and no clue where to start.'],['PROBLEM','DAY ONE IS SCARY','Inputs, outputs and data trees all arrive at once, in engineering language.'],['DECISION','SWAP BOXES FOR BRICKS','Each component sits beside the brick that works the same way. The idea gets an object too: my own brick, with its fit, colour and process.'],['RESULT','2 VOLUMES, 2 LANGUAGES','Free, no sign-up. The brick is a CAD concept: it has not been moulded yet.']];
 return`<section class="case4" aria-label="${es?'El caso en 60 segundos':'The case in 60 seconds'}"><div class="wrap">${c.map(x=>`<div><span class="mono hot">${x[0]}</span><h3>${x[1]}</h3><p>${x[2]}</p></div>`).join('')}</div></section>`}

/* ---------- the jelly brick as a product (home, under the hero) ---------- */
const JB={
 k:{en:'FROM COURSE TO PRODUCT · DESIGN CONCEPT',es:'DEL CURSO AL PRODUCTO · CONCEPTO DE DISEÑO'},
 h:{en:'THE JELLY BRICK, MADE REAL.',es:'LA PIEZA DE GOMITA, HECHA REAL.'},
 lead:{en:'For Grasshopper learners and studio desks: a soft brick to hold while you read a definition. The course only draws its bricks, so I turned its drawing rule into a family of six moulded bricks and a base plate, every size set by one rule. The geometry is my own: square nubs press into square sockets, with no round studs or tubes.',es:'Para quien aprende Grasshopper y para la mesa del estudio: una pieza blanda para tener en la mano mientras lees una definición. El curso solo dibuja sus piezas, así que convertí su regla de dibujo en una familia de seis piezas moldeadas y una placa base, cada tamaño definido por una regla. La geometría es propia: tetones cuadrados que entran a presión en cuencas cuadradas, sin tetones redondos ni tubos.'},
 status:{en:'DESIGN CONCEPT · MODELLED AS A CAD ASSEMBLY, RENDERED FROM THE SOLIDS · NOTHING MOULDED OR TESTED',es:'CONCEPTO DE DISEÑO · MODELADO COMO ENSAMBLE CAD, RENDERIZADO DESDE LOS SÓLIDOS · NADA MOLDEADO NI PROBADO'},
 cap:{en:'FIG JB-01 · Six sizes on the 6 × 4 base plate. The blue 2 × 2 lies upside down to show its square sockets. Blender Cycles, from the CAD solids.',es:'FIG JB-01 · Seis tamaños sobre la placa base de 6 × 4. La 2 × 2 azul está boca abajo para mostrar sus cuencas cuadradas. Blender Cycles, desde los sólidos CAD.'},
 ruleH:{en:'ONE RULE · P = 32 MM',es:'UNA REGLA · P = 32 MM'},
 rule:[['L = n × P − 0.4',{en:'length of any brick: n nubs, 0.2 mm gap a side',es:'largo de cualquier pieza: n tetones, 0,2 mm de holgura por lado'}],
  ['H = 0.75 × P',{en:'24 mm body; a nub adds 0.15 × P = 4.8 mm',es:'cuerpo de 24 mm; el tetón suma 0,15 × P = 4,8 mm'}],
  ['0.5 × P',{en:'square nub, 16 mm, 3° draft, 1.6 mm round',es:'tetón cuadrado de 16 mm, 3° de salida, radio 1,6 mm'}],
  ['nub − 0.4',{en:'socket 15.6 mm: soft rubber grips by squeeze',es:'cuenca de 15,6 mm: el caucho blando sujeta por presión'}],
  ['0.1 × P',{en:'3.2 mm wall, open underneath',es:'pared de 3,2 mm, abierta por debajo'}],
  ['0.25 × P',{en:'8 mm plan corners, 1° draft on the sides',es:'esquinas de 8 mm en planta, 1° de salida en los lados'}]],
 famH:{en:'THE FAMILY · ONE RULE, SIX SIZES',es:'LA FAMILIA · UNA REGLA, SEIS TAMAÑOS'},
 famC:{en:['SIZE','L × W × H MM','MASS · EST','COLOUR · COURSE ROLE'],es:['TAMAÑO','L × A × H MM','MASA · EST','COLOR · FUNCIÓN EN EL CURSO']},
 fam:[['1 × 1','31.6 × 31.6 × 28.8','13.9 g','yellow',{en:'Numbers in · slider',es:'Números que entran · slider'}],
  ['1 × 2','63.6 × 31.6 × 28.8','25.4 g','grape',{en:'Points',es:'Puntos'}],
  ['1 × 3','95.6 × 31.6 × 28.8','37.0 g','cyan',{en:'What comes out',es:'Lo que sale'}],
  ['2 × 2','63.6 × 63.6 × 28.8','44.2 g','cherry',{en:'First shape · also in blue: switch',es:'Primera forma · también en azul: interruptor'}],
  ['3 × 2','95.6 × 63.6 × 28.8','62.9 g','lime',{en:'Ground · direction',es:'Suelo · dirección'}],
  ['2 × 4','127.6 × 63.6 × 28.8','81.6 g','orange',{en:'The operation',es:'La operación'}],
  ['6 × 4 '+'PLATE','192 × 128 × 11.2','133.5 g','#5E5A55',{en:'Base plate: same nubs, same rule',es:'Placa base: mismos tetones, misma regla'}]],
 famN:{en:'H includes the nub. Mass is the CAD volume × 1.12 g/cm³ for LSR (1.15 for the plate): an estimate, not a weighed part.',es:'H incluye el tetón. La masa es el volumen CAD × 1,12 g/cm³ para LSR (1,15 la placa): una estimación, no una pieza pesada.'},
 cutH:{en:'THE CLUTCH · CUT THROUGH TWO BRICKS',es:'EL AGARRE · CORTE A TRAVÉS DE DOS PIEZAS'},
 cutCap:{en:'FIG JB-02 · Half-section through two seated 2 × 2 bricks, cut on the centre line of the front nubs. Flat faces are the cut: pale on the upper brick, deep teal on the lower. Where nub and socket overlap by the 0.2 mm squeeze, the drawing gives the overlap to the nub. Modelled to the CAD part\u2019s numbers, Blender Cycles. Design concept, not moulded.',es:'FIG JB-02 · Media sección de dos piezas 2 × 2 encajadas, cortada por el eje de los tetones delanteros. Las caras planas son el corte: claro en la pieza de arriba, verde azulado oscuro en la de abajo. Donde tetón y cuenca se solapan por los 0,2 mm de presión, el dibujo le da el solape al tetón. Modelado con las medidas de la pieza CAD, Blender Cycles. Concepto de diseño, no moldeado.'},
 cutLab:{nub:[28,640,'NUB 16.0→15.5','4.8 TALL · 3°'],ring:[28,440,'RING WALL 1.6','18.8 OUTSIDE'],wall:[28,900,'WALL 3.2 MM','0.1 × P, ROOF TOO'],fit:[1620,700,'FIT −0.4 MM','SOCKET 15.6'],body:[1620,500,'BODY 24 MM','0.75 × P · 1° DRAFT']},
 cutPts:{nub:[0.3055,0.4927],fit:[0.6295,0.5345],wall:[0.1984,0.7165],ring:[0.2378,0.3678],body:[0.6837,0.3987]},
 cut:[['nub',{en:'NUB',es:'TETÓN'},{en:'16.0 mm square at the root, 15.5 mm at the top: 4.8 mm tall, 3° draft, 1.6 mm round.',es:'16,0 mm de lado en la base, 15,5 mm arriba: 4,8 mm de alto, 3° de salida, radio 1,6 mm.'}],
  ['fit',{en:'FIT',es:'AJUSTE'},{en:'Socket 15.6 mm inside, 0.4 mm under the nub root: 0.2 mm a side of squeeze over the lower 3.8 mm. The draft lets the top 1 mm run clear, so the nub finds the socket before it grips.',es:'Cuenca de 15,6 mm por dentro, 0,4 mm menos que la base del tetón: 0,2 mm de presión por lado en los 3,8 mm de abajo. La salida deja libre el último milímetro, así el tetón encuentra la cuenca antes de agarrar.'}],
  ['wall',{en:'WALL',es:'PARED'},{en:'3.2 mm (0.1 × P) on every side and on the roof; open underneath, one even wall for the LSR to fill.',es:'3,2 mm (0,1 × P) en los lados y en el techo; abierta por debajo, una pared uniforme para que la LSR llene.'}],
  ['ring',{en:'SOCKET RING',es:'ANILLO'},{en:'1.6 mm wall, 18.8 mm outside. Hangs 20.2 mm from the roof and stops 0.6 mm above the foot, so a brick always sits on its outer wall.',es:'Pared de 1,6 mm, 18,8 mm por fuera. Cuelga 20,2 mm del techo y termina 0,6 mm sobre el pie, así la pieza siempre apoya en su pared exterior.'}],
  ['body',{en:'BODY',es:'CUERPO'},{en:'24 mm tall (0.75 × P), 1° draft a side, 4 mm top round, 1 mm foot round.',es:'24 mm de alto (0,75 × P), 1° de salida por lado, radio superior de 4 mm, radio inferior de 1 mm.'}]],
 cmfH:{en:'CMF + MAKE · DESIGN TARGETS, NOT SAMPLED',es:'CMF + FABRICACIÓN · OBJETIVOS DE DISEÑO, SIN MUESTRA'},
 cmfC:{en:['PART · HEX','MATERIAL','PROCESS','FINISH · GLOSS AT 60° · TARGET','WHY THIS CHOICE','FIRST TEST · PLANNED'],es:['PARTE · HEX','MATERIAL','PROCESO','ACABADO · BRILLO A 60° · OBJETIVO','POR QUÉ ESTA ELECCIÓN','PRIMERA PRUEBA · PLANEADA']},
 cmf:[[{en:'BRICK BODY · 6 SIZES',es:'CUERPO · 6 TAMAÑOS'},'#FF8A00',{en:'Translucent liquid silicone (LSR), Shore 50A, tinted',es:'Silicona líquida (LSR) translúcida, Shore 50A, teñida'},{en:'LSR injection moulding, straight pull: nubs up, sockets cored from below, parting line at the foot edge, no side actions',es:'Moldeo por inyección de LSR, desmoldeo recto: tetones arriba, cuencas con machos desde abajo, línea de partición en el borde inferior, sin correderas'},{en:'Gloss skin from an SPI A-2 polished cavity. TARGET ≥ 80 GU at 60°; colour to the course hex at ΔE ≤ 2 (D65)',es:'Piel brillante con cavidad pulida SPI A-2. OBJETIVO ≥ 80 GU a 60°; color al hex del curso con ΔE ≤ 2 (D65)'},{en:'Shore 50A holds a stack yet gives under a thumb; translucent so the brick looks like the jelly the course draws; LSR keeps colour and stays soft',es:'Shore 50A aguanta una torre y cede bajo el pulgar; translúcida para que se vea como la gomita que dibuja el curso; la LSR mantiene el color y sigue blanda'},{en:'Fill and flash check on the 2 × 4, the longest flow; no visible knit line on the top face',es:'Revisión de llenado y rebaba en la 2 × 4, el flujo más largo; sin línea de unión visible arriba'}],
  [{en:'NUB + SOCKET',es:'TETÓN + CUENCA'},'#FFBF73',{en:'Same shot as the body: one material, no inserts',es:'Misma inyección que el cuerpo: un material, sin insertos'},{en:'0.4 mm interference, square in square; 3° draft on the nub, socket walls 1.6 mm',es:'0,4 mm de interferencia, cuadrado en cuadrado; 3° de salida en el tetón, paredes de cuenca de 1,6 mm'},{en:'Nubs polished, TARGET ≥ 80 GU at 60°. Socket walls VDI 3400 Ref 21, TARGET 10 to 20 GU, so they leave the core and still grip',es:'Tetones pulidos, OBJETIVO ≥ 80 GU a 60°. Paredes de cuenca VDI 3400 Ref 21, OBJETIVO 10 a 20 GU, para que salgan del macho y sigan sujetando'},{en:'One shot, so nothing can come loose. Square in square is my own clutch: soft rubber grips by squeeze, no stud-and-tube copy',es:'Una sola inyección, nada se suelta. Cuadrado en cuadrado es mi propio agarre: el caucho blando sujeta por presión, sin copiar tetón y tubo'},{en:'Pull-apart force of one nub, then 500 press-and-pull cycles. TARGET: 2 to 4 N, under 20 % loss',es:'Fuerza para separar un tetón, luego 500 ciclos de presionar y tirar. OBJETIVO: 2 a 4 N, menos de 20 % de pérdida'}],
  [{en:'BASE PLATE',es:'PLACA BASE'},'#5E5A55',{en:'LSR, Shore 70A, warm grey, opaque',es:'LSR, Shore 70A, gris cálido, opaco'},{en:'LSR moulding, 3.2 mm floor over a shallow pocket so the wall stays even',es:'Moldeo de LSR, piso de 3,2 mm sobre un rebaje para mantener la pared uniforme'},{en:'Matte, VDI 3400 Ref 27. TARGET ≤ 8 GU at 60°, so the bricks are the only gloss on the desk',es:'Mate, VDI 3400 Ref 27. OBJETIVO ≤ 8 GU a 60°, para que las piezas sean lo único brillante en la mesa'},{en:'Harder 70A so it stays flat under a full build; warm grey and matte so the coloured bricks lead',es:'Más dura, 70A, para quedar plana bajo un modelo completo; gris cálido y mate para que manden las piezas de color'},{en:'24 h at 40 °C on a flat desk. TARGET: lies flat, under 0.5 mm warp',es:'24 h a 40 °C sobre una mesa plana. OBJETIVO: queda plana, menos de 0,5 mm de alabeo'}],
  [{en:'COLOUR SET',es:'SET DE COLOR'},'#22C7E8',{en:'Seven colour pastes, the course hexes',es:'Siete pastas de color, los hex del curso'},{en:'Paste dosed at the LSR mixer; one tool per size, colours run in sequence',es:'Pasta dosificada en el mezclador de LSR; un molde por tamaño, los colores en secuencia'},{en:'Translucent, same ≥ 80 GU skin: light passes through the 3.2 mm wall, the nubs read darker. Each hex held at ΔE ≤ 2',es:'Translúcido, la misma piel ≥ 80 GU: la luz atraviesa la pared de 3,2 mm, los tetones se leen más oscuros. Cada hex con ΔE ≤ 2'},{en:'The hexes are the course colour roles, so a brick in the hand means what it means on screen',es:'Los hex son las funciones de color del curso, así una pieza en la mano significa lo mismo que en pantalla'},{en:'Colour-blind simulation of the seven: size must tell the risk pairs apart (yellow/lime, cherry/orange)',es:'Simulación de daltonismo de los siete: el tamaño debe distinguir los pares de riesgo (amarillo/lima, cereza/naranja)'}]],
 cwH:{en:'COLOURWAY LOGIC · ONE SET, SEVEN COLOURS',es:'LÓGICA DE COLOR · UN SET, SIETE COLORES'},
 cw:[[{en:'1 · COLOUR = JOB',es:'1 · COLOR = OFICIO'},{en:'Each size takes the colour its job has in the course: yellow #FFD60A numbers in, orange #FF8A00 the operation, cyan #22C7E8 what comes out.',es:'Cada tamaño lleva el color de su oficio en el curso: amarillo #FFD60A números que entran, naranja #FF8A00 la operación, cian #22C7E8 lo que sale.'}],
  [{en:'2 · SIZE = BACKUP CODE',es:'2 · TAMAÑO = CÓDIGO DE RESPALDO'},{en:'Pairs that merge for colour-blind eyes never share a size: yellow 1 × 1 vs lime 3 × 2, cherry 2 × 2 vs orange 2 × 4.',es:'Los pares que se confunden con daltonismo nunca comparten tamaño: amarillo 1 × 1 y lima 3 × 2, cereza 2 × 2 y naranja 2 × 4.'}],
  [{en:'3 · ONE NEUTRAL',es:'3 · UN NEUTRO'},{en:'Only the base plate is grey #5E5A55, opaque and matte (≤ 8 GU), so every gloss and every colour on the desk is a brick.',es:'Solo la placa base es gris #5E5A55, opaca y mate (≤ 8 GU), así todo brillo y todo color en la mesa es una pieza.'}],
  [{en:'4 · SAME GLOSS, ANY COLOUR',es:'4 · MISMO BRILLO, CUALQUIER COLOR'},{en:'All seven bricks share one ≥ 80 GU skin and one 3.2 mm wall, so a set reads as one family; only the hex changes.',es:'Las siete piezas comparten una piel ≥ 80 GU y una pared de 3,2 mm, así el set se lee como una familia; solo cambia el hex.'}]],
 honest:{en:'DESIGN CONCEPT: modelled and rendered, not moulded. No samples, no grip test and no tool quote yet. Every TARGET is a goal and every EST is an estimate.',es:'CONCEPTO DE DISEÑO: modelado y renderizado, no moldeado. Aún no hay muestras, ni prueba de sujeción, ni cotización de molde. Cada OBJETIVO es una meta y cada EST una estimación.'}
};
function cutSvg(){
 const P=JB.cutPts,LB=JB.cutLab;
 const lab=JB.cut.map(([k],i)=>{const [x,y,t1,t2]=LB[k],px=P[k][0]*2000,py=P[k][1]*1250,left=x<1000,ex=left?352:1606;
  return `<g><polyline points="${ex},${y-9} ${left?ex+30:ex-30},${y-9} ${px.toFixed(0)},${py.toFixed(0)}" fill="none" stroke="#0B0B0C" stroke-width="2.5"/><circle cx="${px.toFixed(0)}" cy="${py.toFixed(0)}" r="7" fill="#0B0B0C" stroke="#F2EEE6" stroke-width="3"/>
  <circle cx="${x+17}" cy="${y-11}" r="17" fill="#FF5A1F" stroke="#0B0B0C" stroke-width="2.5"/><text x="${x+17}" y="${y-3}" text-anchor="middle" class="jb-sn">${i+1}</text>
  <text x="${x+44}" y="${y}" class="jb-st">${esc(t1)}</text><text x="${x+44}" y="${y+32}" class="jb-ss">${esc(t2)}</text></g>`}).join('');
 const t=Math.tan(15*Math.PI/180)*72;
 const ins=`<g><rect x="1612" y="50" width="356" height="330" rx="10" fill="#F2EEE6" fill-opacity=".9" stroke="#0B0B0C" stroke-width="2"/>
  <text x="1636" y="92" class="jb-st">NUB DRAFT</text><text x="1636" y="124" class="jb-ss">ANGLE DRAWN 5× STEEPER</text>
  <line x1="1660" y1="300" x2="1930" y2="300" stroke="#0B0B0C" stroke-width="2"/>
  <polygon points="1670,300 ${1670+t},228 ${1910-t},228 1910,300" fill="#22C7E8" stroke="#0B0B0C" stroke-width="2.5"/>
  <line x1="1670" y1="300" x2="1670" y2="214" stroke="#0B0B0C" stroke-width="2" stroke-dasharray="6 5"/>
  <text x="1650" y="248" text-anchor="end" class="jb-ss">3°</text>
  <text x="1790" y="334" text-anchor="middle" class="jb-ss">16.0 ROOT</text><text x="1790" y="216" text-anchor="middle" class="jb-ss">15.5 TOP</text>
  <text x="1922" y="270" class="jb-ss">4.8</text></g>`;
 return `<svg class="jb-lbl" viewBox="0 0 2000 1250" preserveAspectRatio="xMidYMid meet" aria-hidden="true">${lab}${ins}</svg>`;
}
function prodSec(){
 const fc=L(JB.famC),cc=L(JB.cmfC);
 const rule=JB.rule.map(([a,b])=>`<li><b class="mono">${esc(a)}</b><span>${esc(L(b))}</span></li>`).join('');
 const fam=JB.fam.map(([sz,dim,ms,c,role])=>{const hx2=(COL[c]||c).toUpperCase();return`<tr><td class="mono jb-sz">${esc(sz)}</td><td class="mono">${esc(dim)}</td><td class="mono">${esc(ms)}</td><td><span class="jb-dot" style="background:${hx2}"></span><span class="mono jb-hex">${hx2}</span> ${esc(L(role))}</td></tr>`}).join('');
 const cmf=JB.cmf.map(([n,hx2,m,pr,f,why,t])=>`<details class="jb-d" data-dopen><summary class="jb-n"><span class="jb-dot" style="background:${hx2}"></span><span>${esc(L(n))}<span class="mono jb-hex jb-hexb">${hx2}</span></span></summary><div class="jb-c"><div><span class="mono muted jb-lab">${esc(cc[1])}</span>${esc(L(m))}</div><div><span class="mono muted jb-lab">${esc(cc[2])}</span>${esc(L(pr))}</div><div><span class="mono muted jb-lab">${esc(cc[3])}</span>${esc(L(f))}</div><div><span class="mono muted jb-lab">${esc(cc[4])}</span>${esc(L(why))}</div><div><span class="mono muted jb-lab">${esc(cc[5])}</span>${esc(L(t))}</div></div></details>`).join('');
 const cw=JB.cw.map(([h,t])=>`<li><b class="mono">${esc(L(h))}</b><span>${esc(L(t))}</span></li>`).join('');
 return`<section class="sec jb" id="product"><div class="wrap">
 <div class="jb-top"><div class="jb-head"><span class="mono kick">${esc(L(JB.k))}</span><h2>${esc(L(JB.h))}</h2></div>
 <figure class="jb-fig"><img src="${ROOT}img/jb-family.webp" width="2200" height="1375" alt="${esc(L(JB.cap))}" loading="eager" decoding="async"><figcaption class="mono">${esc(L(JB.cap))}</figcaption></figure>
 <div class="jb-copy"><p class="jb-lead">${esc(L(JB.lead))}</p><p class="mono jb-status">${esc(L(JB.status))}</p>
 <h3 class="jb-h3 mono">${esc(L(JB.ruleH))}</h3><ul class="jb-rule">${rule}</ul></div></div>
 <h3 class="mk-h jb-h">${esc(L(JB.famH))}</h3>
 <div class="jb-famrow"><div><div class="jb-tw"><table class="jb-fam"><thead><tr>${fc.map(c=>`<th class="mono">${esc(c)}</th>`).join('')}</tr></thead><tbody>${fam}</tbody></table></div>
 <p class="mono mk-note">${esc(L(JB.famN))}</p></div>
 <div><h3 class="jb-h3 mono jb-cuth">${esc(L(JB.cutH))}</h3>
 <figure class="jb-fig jb-cutfig"><div class="jb-cutimg"><img src="${ROOT}img/jb-section.webp" width="2000" height="1250" alt="${esc(L(JB.cutCap))}" loading="lazy" decoding="async">${cutSvg()}${JB.cut.map(([k],i)=>`<span class="jb-pin mono" aria-hidden="true" style="left:${(JB.cutPts[k][0]*100).toFixed(2)}%;top:${(JB.cutPts[k][1]*100).toFixed(2)}%">${i+1}</span>`).join('')}</div><figcaption class="mono">${esc(L(JB.cutCap))}</figcaption></figure></div></div>
 <ol class="jb-cutl">${JB.cut.map(([k,n,t],i)=>`<li><span class="jb-pin mono">${i+1}</span><div><b class="mono">${esc(L(n))}</b><span>${esc(L(t))}</span></div></li>`).join('')}</ol>
 <h3 class="mk-h jb-h">${esc(L(JB.cmfH))}</h3>
 <div class="jb-cmf"><div class="jb-row jb-hd mono muted">${cc.map(c=>`<span>${esc(c)}</span>`).join('')}</div>${cmf}</div>
 <details class="jb-cwf" data-dopen><summary class="mono">${esc(L(JB.cwH))}</summary><ol class="jb-cw">${cw}</ol></details>
 <p class="mono mk-gap">${esc(L(JB.honest))}</p>
 </div></section>`;
}

/* ---------- how it is made: fit · CMF · make (home) ---------- */
const MK={
 k:{en:'CMF · MAKE · FIT',es:'CMF · FABRICACIÓN · ENCAJE'},
 h:{en:'HOW IT IS MADE.',es:'CÓMO ESTÁ HECHO.'},
 fitH:{en:'WHAT THIS PROVES',es:'QUÉ DEMUESTRA'},
 fit:[
  [{en:'A VISUAL SYSTEM',es:'UN SISTEMA VISUAL'},{en:'One drawing rule for every brick, eight colours with jobs, the same hexes in light and dark.',es:'Una regla de dibujo para cada pieza, ocho colores con oficio, los mismos hex en claro y oscuro.'},{en:'→ colour-role and CMF thinking for a product line',es:'→ pensar colores por función y CMF para una línea de producto'}],
  [{en:'EXPLAINING A TOOL',es:'EXPLICAR UNA HERRAMIENTA'},{en:'25 brick ↔ component pairs (14 + 11) across two volumes, in English and Español.',es:'25 pares pieza ↔ componente (14 + 11) en dos volúmenes, en English y Español.'},{en:'→ instructions, onboarding, packaging inserts',es:'→ instrucciones, onboarding, insertos de empaque'}],
  [{en:'PROTOTYPING A BEHAVIOUR',es:'PROTOTIPAR UN COMPORTAMIENTO'},{en:'A drag-and-snap wire toy and live sliders, hand-coded, so the idea can be tried, not just read.',es:'Un juguete de cables que se estiran y rompen y sliders en vivo, a mano, para probar la idea, no solo leerla.'},{en:'→ testing how a thing feels before tooling',es:'→ probar cómo se siente algo antes del molde'}],
  [{en:'SHIPPING IT',es:'PUBLICARLO'},{en:'2 volumes out, 3 free PDFs, 5 more volumes on the roll.',es:'2 volúmenes publicados, 3 PDF gratis, 5 volúmenes más en el rollo.'},{en:'→ finishing and publishing, not just starting',es:'→ terminar y publicar, no solo empezar'}]],
 gap:{en:'WHAT IT DOES NOT PROVE: physical making. No moulded brick exists and no learner has been tested yet.',es:'LO QUE NO DEMUESTRA: fabricación física. No existe una pieza moldeada y aún no se ha probado con alumnos.'},
 cmfH:{en:'CMF · THE JELLY BRICK',es:'CMF · LA PIEZA DE GOMITA'},
 cmfS:{en:'Every brick on this site is drawn by one function from these rules. Hexes shown for the orange brick (#FF8A00); every colour follows the same recipe.',es:'Cada pieza del sitio la dibuja una sola función con estas reglas. Hex de la pieza naranja (#FF8A00); todos los colores siguen la misma receta.'},
 cols:{en:['PART','MATERIAL READ','PROCESS · HOW IT IS DRAWN','FINISH · TARGET','REASON'],es:['PARTE','LECTURA DE MATERIAL','PROCESO · CÓMO SE DIBUJA','ACABADO · OBJETIVO','RAZÓN']},
 parts:[
  ['A',{en:'TOP FACE',es:'CARA SUPERIOR'},'#FFCA8C',{en:'Tinted jelly, lit',es:'Gomita teñida, iluminada'},{en:'SVG gradient, 3 stops: base +55% white → +12% → base',es:'Degradado SVG, 3 paradas: base +55% blanco → +12% → base'},{en:'TARGET: brightest face, top stop 55% toward white',es:'OBJETIVO: la cara más clara, parada superior 55% hacia blanco'},{en:'Key light from the top so the stud grid reads first',es:'Luz principal desde arriba para leer primero los tetones'}],
  ['B',{en:'FRONT FACE',es:'CARA FRONTAL'},'#A65A00',{en:'Body colour',es:'Color de cuerpo'},{en:'Vertical gradient: base → 35% black',es:'Degradado vertical: base → 35% negro'},{en:'TARGET: mid value, starts on the true hex',es:'OBJETIVO: valor medio, empieza en el hex exacto'},{en:'Carries the colour name; kept closest to the swatch',es:'Lleva el nombre del color; la más fiel a la muestra'}],
  ['C',{en:'SIDE FACE',es:'CARA LATERAL'},'#804500',{en:'Shadow side',es:'Lado en sombra'},{en:'Vertical gradient: 12% → 50% black',es:'Degradado vertical: 12% → 50% negro'},{en:'TARGET: darkest face, bottom at 50% black',es:'OBJETIVO: la cara más oscura, base a 50% negro'},{en:'Depth without a drop shadow on drawing sheets',es:'Profundidad sin sombra proyectada en las láminas'}],
  ['D',{en:'STUDS',es:'TETONES'},'#FFBF73',{en:'Moulded cylinder',es:'Cilindro moldeado'},{en:'Side gradient + top ellipse at +45% white + glint at 60% white',es:'Degradado lateral + elipse superior +45% blanco + brillo 60% blanco'},{en:'TARGET: Ø 0.60 × 0.22 unit, readable at 24 px per stud',es:'OBJETIVO: Ø 0,60 × 0,22 unidad, legible a 24 px por tetón'},{en:'The stud is the rule. It must read at the smallest size',es:'El tetón es la regla. Debe leerse en el tamaño más pequeño'}],
  ['E',{en:'SPECULAR STREAK',es:'REFLEJO'},'#FFFFFF',{en:'High-gloss jelly',es:'Gomita de alto brillo'},{en:'One white line, 0.12 unit wide, 50% opacity, on the front top edge',es:'Una línea blanca de 0,12 unidad, 50% de opacidad, en el borde frontal'},{en:'TARGET: exactly one streak per brick',es:'OBJETIVO: exactamente un reflejo por pieza'},{en:'Reads as a gummy toy, not a matte CAD part, with no noise',es:'Se lee como juguete de gomita, no como pieza CAD mate, sin ruido'}],
  ['F',{en:'OUTLINE',es:'CONTORNO'},'#8C4C00',{en:'Edge',es:'Arista'},{en:'1 px stroke, base +45% black; ghost bricks dashed 4/4 at 28%',es:'Trazo de 1 px, base +45% negro; piezas fantasma punteadas 4/4 al 28%'},{en:'TARGET: 1 px at 1×, same hue as the body',es:'OBJETIVO: 1 px a 1×, mismo tono que el cuerpo'},{en:'Crisp edges on both #0B0B0C and #F2EEE6 grounds',es:'Aristas nítidas sobre fondo #0B0B0C y #F2EEE6'}],
  ['G',{en:'CONTACT SHADOW',es:'SOMBRA DE CONTACTO'},'#000000',{en:'Ground contact (hero only)',es:'Contacto con el suelo (solo portada)'},{en:'Canvas ellipse, black at 25%, offset 8 px right',es:'Elipse en canvas, negro al 25%, desplazada 8 px'},{en:'TARGET: 25% opacity, 0.55 × brick width',es:'OBJETIVO: 25% de opacidad, 0,55 × ancho de pieza'},{en:'Grounds the bricks you drag so they feel heavy',es:'Asienta las piezas que arrastras para que pesen'}]],
 mould:{en:'IF IT WERE EVER MOULDED AS A TEACHING SET · TARGET, NOT SAMPLED: translucent tinted PC, SPI A-2 polish, ≥ 85 GU at 60°, the eight hexes below as colour standards at ΔE ≤ 2.',es:'SI ALGÚN DÍA SE MOLDEARA COMO KIT · OBJETIVO, SIN MUESTRA: PC translúcido teñido, pulido SPI A-2, ≥ 85 GU a 60°, los ocho hex de abajo como estándar de color con ΔE ≤ 2.'},
 cwH:{en:'COLOURWAY · COLOUR = ROLE',es:'COLORES · COLOR = FUNCIÓN'},
 cw:[['yellow',{en:'NUMBERS IN',es:'NÚMEROS QUE ENTRAN'},{en:'Radius, Height, Turntable = slider',es:'Radio, Altura, Tornamesa = slider'}],
  ['cherry',{en:'FIRST SHAPE · ERROR',es:'PRIMERA FORMA · ERROR'},{en:'Circle, the won’t-click brick, Vol 01',es:'Círculo, la pieza que no encaja, Vol 01'}],
  ['orange',{en:'THE OPERATION · WARNING',es:'LA OPERACIÓN · AVISO'},{en:'Extrude, 2×4 brick = component',es:'Extrude, pieza 2×4 = componente'}],
  ['lime',{en:'GROUND · DIRECTION',es:'SUELO · DIRECCIÓN'},{en:'Baseplate = canvas, Unit Z, Vol 03',es:'Placa base = canvas, Unit Z, Vol 03'}],
  ['cyan',{en:'WHAT COMES OUT',es:'LO QUE SALE'},{en:'Result, Panel, Bake',es:'Resultado, Panel, Bake'}],
  ['grape',{en:'POINTS · PACKED GROUPS',es:'PUNTOS · GRUPOS'},{en:'Point, 1×1 round, Cluster, Vol 02',es:'Punto, redonda 1×1, Cluster, Vol 02'}],
  ['blue',{en:'SWITCHES',es:'INTERRUPTORES'},{en:'Lever = Boolean toggle',es:'Palanca = Boolean toggle'}],
  ['acid',{en:'THE MANIFESTO',es:'EL MANIFIESTO'},{en:'“One rule” band, never a part',es:'Franja “Una regla”, nunca una pieza'}],
  ['#FF5A1F',{en:'THE ONE ACTION',es:'LA ÚNICA ACCIÓN'},{en:'Wire ends, Start, Reset',es:'Fin de cable, Empezar, Reiniciar'}]],
 cwL:{en:'Colour logic: numbers going in are yellow, what comes out is cyan, and Tigre orange #FF5A1F is kept for the one thing to press or the end of a wire. The hexes never change between light and dark; only the ground flips (#0B0B0C ↔ #F2EEE6).',es:'Lógica: lo que entra es amarillo, lo que sale es cian, y el naranja Tigre #FF5A1F se reserva para lo único que hay que pulsar o el final de un cable. Los hex no cambian entre claro y oscuro; solo cambia el fondo (#0B0B0C ↔ #F2EEE6).'},
 siteF:{en:'THE COURSE SITE · FILES, BUILD ORDER, DRAWING TOLERANCES, PLANNED TESTS',es:'EL SITIO DEL CURSO · ARCHIVOS, ORDEN, TOLERANCIAS DE DIBUJO, PRUEBAS PLANEADAS'},
 mkH:{en:'MAKE · HOW IT IS BUILT',es:'FABRICACIÓN · CÓMO SE CONSTRUYE'},
 mcols:{en:['PART','WHAT IT IS','PROCESS','SIZE · MEASURED'],es:['PARTE','QUÉ ES','PROCESO','TAMAÑO · MEDIDO']},
 mparts:[[{en:'CONTENT',es:'CONTENIDO'},'content.js',{en:'Every word in EN + ES; each brick as numbers (w × d studs, height, colour key); each node as type + ports',es:'Cada palabra en EN + ES; cada pieza como números (w × d tetones, altura, color); cada nodo como tipo + puertos'},{en:'Hand-written data, no CMS',es:'Datos escritos a mano, sin CMS'},'30 KB'],
  [{en:'RENDERER',es:'RENDERIZADOR'},'brick.js',{en:'Draws every brick, node, wire and drawing sheet from that data; the hero toy runs on canvas',es:'Dibuja cada pieza, nodo, cable y lámina desde esos datos; el juguete de portada corre en canvas'},{en:'Plain JavaScript → SVG, no framework; every course brick drawn in code',es:'JavaScript simple → SVG, sin framework; cada pieza del curso dibujada en código'},'47 KB'],
  [{en:'STYLE',es:'ESTILO'},'brick.css',{en:'Light + dark tokens, the eight colours, layout',es:'Tokens claro + oscuro, los ocho colores, maquetación'},{en:'CSS variables, one file',es:'Variables CSS, un archivo'},'16 KB'],
  [{en:'PDF EDITIONS',es:'EDICIONES PDF'},'downloads/',{en:'Vol 01 EN, Vol 01 ES, Vol 02 EN',es:'Vol 01 EN, Vol 01 ES, Vol 02 EN'},{en:'PDF edition of the same pairs, free download',es:'Edición PDF de los mismos pares, descarga gratis'},{en:'3 × 11 pages · 380–455 KB',es:'3 × 11 páginas · 380–455 KB'}],
  [{en:'PAGE IMAGES',es:'IMÁGENES DE PÁGINA'},'img/gb…',{en:'The PDF pages for the on-page gallery',es:'Las páginas del PDF para la galería'},{en:'Served as webp',es:'Servidas en webp'},{en:'26 webp files',es:'26 archivos webp'}]],
 asH:{en:'ORDER OF ASSEMBLY · ONE PAIR, IDEA TO PAGE',es:'ORDEN DE MONTAJE · UN PAR, DE IDEA A PÁGINA'},
 as:[{en:'Pick a brick that behaves like the component',es:'Elegir una pieza que se comporte como el componente'},{en:'Write it twice: EN + ES',es:'Escribirlo dos veces: EN + ES'},{en:'Spec the brick (w, d, h, colour) and the node’s ports',es:'Especificar la pieza (w, d, h, color) y los puertos del nodo'},{en:'Render the sheet: title block, BRK code, NTS',es:'Renderizar la lámina: cajetín, código BRK, sin escala'},{en:'Add a live demo: slider or toggle',es:'Añadir demo en vivo: slider o toggle'},{en:'Cheat sheet + numbers',es:'Resumen + números'},{en:'Export the PDF and page images',es:'Exportar el PDF y las imágenes'}],
 tolH:{en:'DRAWING TOLERANCES · FROM THE CODE',es:'TOLERANCIAS DE DIBUJO · DEL CÓDIGO'},
 tol:[['1 stud',{en:'= 1 unit; 24 px per unit on sheets, scaled to fit, never above 1.6×',es:'= 1 unidad; 24 px por unidad en láminas, escalado, nunca más de 1,6×'}],['1.2 u',{en:'brick height; a plate is 0.34 of a brick',es:'altura de pieza; una placa es 0,34 de pieza'}],['Ø 0.6 u',{en:'stud, 0.22 u tall',es:'tetón, 0,22 u de alto'}],['30°',{en:'isometric axes, every sheet',es:'ejes isométricos, todas las láminas'}],['760 × 440',{en:'drawing sheet viewBox',es:'viewBox de la lámina'}],['7 px',{en:'wire, with a 1.6 px highlight',es:'cable, con brillo de 1,6 px'}],['min(560 px, 42% W)',{en:'wire stretch before it snaps (× screen scale)',es:'estiramiento antes de que el cable se rompa (× escala)'}],['26 / 40 px',{en:'pick-up radius of a broken wire / snap radius to a port',es:'radio para recoger un cable roto / radio de enganche al puerto'}]],
 tstH:{en:'WHAT I WOULD TEST FIRST · PLANNED, NOT DONE',es:'QUÉ PROBARÍA PRIMERO · PLANEADO, NO HECHO'},
 tst:[{en:'Five Rhino beginners, Vol 01 only, no help: do they build the first extrude? TARGET: 4 of 5 in under 20 min.',es:'Cinco principiantes de Rhino, solo Vol 01, sin ayuda: ¿logran el primer extrude? OBJETIVO: 4 de 5 en menos de 20 min.'},
  {en:'Phone thumb test on the hero at 390 px: drop a broken wire back on a port. TARGET: 8 of 10 tries land first time.',es:'Prueba con el pulgar en el móvil a 390 px: devolver un cable roto a un puerto. OBJETIVO: 8 de 10 al primer intento.'},
  {en:'Colour-blind simulation of the eight hexes; yellow/lime and cherry/orange are the risk pairs. TARGET: no meaning carried by hue alone.',es:'Simulación de daltonismo de los ocho hex; amarillo/lima y cereza/naranja son los pares de riesgo. OBJETIVO: ningún significado solo por el tono.'},
  {en:'Print the PDF in greyscale on A4. TARGET: top, front and side faces still read as 3 distinct greys.',es:'Imprimir el PDF en grises en A4. OBJETIVO: las caras superior, frontal y lateral se leen como 3 grises distintos.'},
  {en:'A Spanish-speaking Grasshopper user reads the ES terms against the Spanish Rhino interface.',es:'Un usuario de Grasshopper hispanohablante revisa los términos ES contra la interfaz de Rhino en español.'}],
 honest:{en:'UNTESTED: no learner testing has been run, and there are no download or completion numbers. Every TARGET above is a goal, not a result.',es:'SIN PROBAR: no se ha hecho prueba con alumnos y no hay cifras de descargas ni de finalización. Cada OBJETIVO es una meta, no un resultado.'}
};
function specBrick(){
 const u=34,b={w:4,d:2,h:1,c:'orange'};let s=brickSVG(b,0,0,0,u);
 const pts2=[['A',P(1.4,.6,1.2,u),[-150,-118]],['D',P(3.5,.5,1.42,u),[120,-92]],['E',P(1.6,2,1.08,u),[-176,30]],['B',P(1.2,2,.45,u),[-150,118]],['C',P(4,1.2,.6,u),[150,40]],['F',P(4,2,0,u),[120,126]],['G',P(2.4,2.6,0,u),[-20,160]]];
 const [gx,gy]=P(2,1,0,u);
 s=`<ellipse cx="${gx+8}" cy="${gy+u*.9}" rx="${u*4*.55*1.2}" ry="${u*.5}" fill="#000" opacity=".25"/>`+s;
 pts2.forEach(([k,[x,y],[lx,ly]])=>{s+=`<circle cx="${x}" cy="${y}" r="3.5" fill="${HOT}"/><path d="M${x},${y} L${lx},${ly}" class="hudl"/><circle cx="${lx}" cy="${ly}" r="11" fill="var(--ground)" stroke="var(--ink)"/><text x="${lx}" y="${ly+4}" text-anchor="middle" class="hud">${k}</text>`});
 return`<svg class="mk-svg" viewBox="-200 -150 400 330" role="img" aria-label="${esc(L(MK.cmfH))}"><defs><pattern id="mkg" width="20" height="20" patternUnits="userSpaceOnUse" x="-200" y="-150"><circle cx="1" cy="1" r="1" class="gdot"/></pattern></defs><rect x="-200" y="-150" width="400" height="330" fill="url(#mkg)"/>${s}<text x="-190" y="-132" class="hud" style="fill:var(--muted)">FIG MK · 2×4 · #FF8A00 · NTS</text></svg>`;
}
function makeSec(){
 const fit=MK.fit.map(([h,p,w])=>`<div class="mk-fit"><h3>${esc(L(h))}</h3><p>${esc(L(p))}</p><p class="mono hot">${esc(L(w))}</p></div>`).join('');
 const cols=L(MK.cols);
 const parts=MK.parts.map(([k,n,hx2,m,pr,f,r])=>`<details class="mkr" data-dopen><summary><b class="mono hot">${k}</b><span class="mk-n">${esc(L(n))}</span><span class="mono mk-hx"><i style="background:${hx2}"></i>${hx2}</span></summary><div class="mkc"><div><span class="mono muted">${esc(cols[1])}</span>${esc(L(m))}</div><div><span class="mono muted">${esc(cols[2])}</span>${esc(L(pr))}</div><div><span class="mono muted">${esc(cols[3])}</span>${esc(L(f))}</div><div><span class="mono muted">${esc(cols[4])}</span>${esc(L(r))}</div></div></details>`).join('');
 const cw=MK.cw.map(([c,role,use])=>{const hx2=(COL[c]||c).toUpperCase();return`<div class="mk-sw"><i style="background:${hx2}"></i><span class="mono">${hx2}</span><b>${esc(L(role))}</b><span class="muted">${esc(L(use))}</span></div>`}).join('');
 const mc=L(MK.mcols);
 const mparts=MK.mparts.map(([n,f,w,pr,sz])=>`<details class="mkr" data-dopen><summary><span class="mk-n">${esc(L(n))}</span><span class="mono mk-hx">${esc(L(sz))}</span></summary><div class="mkc mkc3"><div><span class="mono muted">${esc(mc[1])}</span><code class="mono hot">${esc(f)}</code> ${esc(L(w))}</div><div><span class="mono muted">${esc(mc[2])}</span>${esc(L(pr))}</div><div class="mk-dsz"><span class="mono muted">${esc(mc[3])}</span>${esc(L(sz))}</div></div></details>`).join('');
 const as=MK.as.map((a,i)=>`<li><b class="mono hot">${String(i+1).padStart(2,'0')}</b><span>${esc(L(a))}</span></li>`).join('');
 const tol=MK.tol.map(([a,b])=>`<li><b class="mono">${esc(a)}</b><span>${esc(L(b))}</span></li>`).join('');
 const tst=MK.tst.map((a,i)=>`<li><b class="mono hot">T${i+1}</b><span>${esc(L(a))}</span></li>`).join('');
 return`<section class="sec mk" id="made"><div class="wrap">
 <div class="sh"><div><span class="mono kick">${esc(L(MK.k))}</span><h2>${esc(L(MK.h))}</h2></div></div>
 <h3 class="mk-h">${esc(L(MK.fitH))}</h3><div class="mk-fits">${fit}</div><p class="mono mk-gap">${esc(L(MK.gap))}</p>
 <h3 class="mk-h">${esc(L(MK.cmfH))}</h3><p class="mk-sub mk-cmfs">${esc(L(MK.cmfS))}</p>
 <div class="mk-cmf"><div class="mk-fig">${specBrick()}</div><div class="mk-rows"><div class="mk-head mono muted"><span>${esc(cols[0])}</span><span>${esc(cols[1])}</span><span>${esc(cols[2])}</span><span>${esc(cols[3])}</span><span>${esc(cols[4])}</span></div>${parts}</div></div>
 <p class="mono mk-note">${esc(L(MK.mould))}</p>
 <h3 class="mk-h mk-h2">${esc(L(MK.cwH))}</h3><div class="mk-sws">${cw}</div><p class="mk-sub">${esc(L(MK.cwL))}</p>
 <details class="mk-fold mk-site"><summary class="mono">${esc(L(MK.siteF))}</summary>
 <h3 class="mk-h">${esc(L(MK.mkH))}</h3>
 <div class="mk-rows mk-mrows"><div class="mk-head mk-head3 mono muted"><span>${esc(mc[0])}</span><span>${esc(mc[1])}</span><span>${esc(mc[2])}</span><span>${esc(mc[3])}</span></div>${mparts}</div>
 <details class="mk-fold mk-asf" data-dopen><summary class="mono">${esc(L(MK.asH))}</summary><ol class="mk-as">${as}</ol></details>
 <div class="mk-two"><details class="mk-fold" data-dopen><summary class="mono">${esc(L(MK.tolH))}</summary><ul class="mk-list">${tol}</ul></details>
 <details class="mk-fold" data-dopen><summary class="mono">${esc(L(MK.tstH))}</summary><ul class="mk-list mk-tst">${tst}</ul></details></div>
 </details>
 <p class="mono mk-gap">${esc(L(MK.honest))}</p>
 </div></section>`;
}

/* ---------- volume page ---------- */
function vol(key){
 const u=U(),V=D[key],meta=D.vols.find(v=>v.slug===key.replace('v','vol-')),n=meta.n,total=V.pairs.length;
 const pdf='../'+(L(meta.pdf)||meta.pdf.en);
 const heroBricks=key==='v01'?[{w:4,d:2,h:1,c:'orange'},{w:2,d:2,h:1,c:'cherry',stack:1},{w:1,d:1,h:1,c:'yellow',round:1,stack:1}]:[{w:2,d:2,h:1,c:'cherry',bag:'{0;0}'},{w:2,d:2,h:1,c:'yellow',bag:'{0;1}'},{w:2,d:2,h:1,c:'blue',bag:'{0;2}'}];
 const g=brickGroup(heroBricks,40),w=g.bbox.x1-g.bbox.x0,h=g.bbox.y1-g.bbox.y0;
 const art=`<svg viewBox="${g.bbox.x0-30} ${g.bbox.y0-60} ${w+60} ${h+100}" role="img" aria-label="${esc(L(meta.t))}">${g.svg}<text x="${g.bbox.x0-20}" y="${g.bbox.y0-34}" class="hud">FIG 00 · ${key==='v01'?'STUDS, TUBES AND WIRES':'THREE BAGS, ONE TREE'}</text><text x="${g.bbox.x0-20}" y="${g.bbox.y0-18}" class="dimt">ISO 30° · ${esc(u.nts)}</text></svg>`;
 const pairs=V.pairs.map((p,i)=>`<article class="pair" id="p${i+1}"><div class="ptext reveal"><div class="pnum">${String(i+1).padStart(2,'0')}</div><span class="mono kick">${esc(L(p.k))}</span><h3>${esc(L(p.a))} <span class="eq">=</span> ${esc(L(p.b))}.</h3><div class="pt"><div><b>${esc(u.brick)}</b><p>${esc(L(p.x))}</p></div><div><b>${esc(u.gh2)}</b><p>${esc(L(p.y))}</p></div></div></div>${sheet(p,i+1,total,n)}</article>`+(p.demo==='match'?matchDemo():'')).join('');
 const cheat=`<table class="cheat"><thead><tr><th>#</th><th>${esc(u.col1)}</th><th>${esc(u.col2)}</th><th>${esc(key==='v01'?u.col3:u.col3b)}</th></tr></thead><tbody>${V.pairs.map((p,i)=>`<tr><td>${String(i+1).padStart(2,'0')}</td><td><span class="sw" style="background:${COL[p.bricks[0].c]}"></span>${esc(L(p.a))}</td><td>${esc(L(p.b))}</td><td>${esc(L(p.cs))}</td></tr>`).join('')}</tbody></table>`;
 const pg=Array.from({length:10},(_,i)=>{const f=`${ROOT}../img/${meta.pages}__${String(i+2).padStart(2,'0')}.webp`;return`<a href="${f}" target="_blank" rel="noopener"><img src="${f}" alt="${esc(L(meta.t))} · ${i+2}" loading="lazy" width="864" height="1080"></a>`}).join('');
 const idx=D.vols.findIndex(v=>v.slug===meta.slug),pv=D.vols[idx-1],nx=D.vols[idx+1];
 return bar()+`<main>
 <section class="vhero"><div class="wrap vgrid"><div><p class="mono kick">${esc(u.series)} · VOL. ${n}</p><h1>${esc(L(meta.t))}.</h1><p class="lead">${esc(L(meta.s))}</p>
  <div class="btns"><a class="chip hot" href="${esc(pdf)}" download>↓ ${esc(u.pdf)}${lang==='es'&&!meta.pdf.es?' (EN)':''}</a><a class="chip" href="#p1">${total} ${esc(u.pairs)} ↓</a></div>
  <div class="tblock"><div><small>DWG NO</small><b>BB-${n}</b></div><div><small>${u.rev}</small><b>A</b></div><div><small>${u.scale}</small><b>NTS</b></div><div><small>${u.sheet}</small><b>${total}</b></div><div><small>RHINO</small><b>9</b></div><div><small>LANG</small><b>${lang.toUpperCase()}</b></div><div><small>${lang==='es'?'DIBUJO':'DRAWN'}</small><b>H. ORTEGA</b></div><div><small>${lang==='es'?'ESTADO':'STATUS'}</small><b>${esc(u.out)}</b></div></div></div>
  <div class="vart reveal">${art}</div></div></section>
 <section class="sec intro"><div class="wrap"><span class="mono kick">${esc(L(V.intro.k))}</span><h2 style="font-size:clamp(40px,6vw,92px);margin-bottom:28px">${esc(L(V.intro.h))}</h2><p class="big">${esc(L(V.intro.p))}</p>
  <div class="cmp"><div><h3>${esc(L(V.intro.a)[0])}</h3><p class="muted">${esc(L(V.intro.a)[1])}</p></div><div style="border-color:var(--hot)"><h3 class="hot">${esc(L(V.intro.b)[0])}</h3><p class="muted">${esc(L(V.intro.b)[1])}</p></div></div></div></section>
 <section><div class="wrap">${pairs}</div></section>
 ${key==='v02'?recipe(V):''}
 ${key==='v01'?buildV01(V):buildV02(V)}
 <section class="sec"><div class="wrap"><div class="sh"><div><span class="mono kick">${esc(u.cheatSub)}</span><h2>${esc(u.cheat)}</h2></div></div>${cheat}</div></section>
 <section class="sec"><div class="wrap"><div class="sh"><h2>${esc(u.numbers)}</h2></div><div class="nums">${V.numbers.map(([a,b])=>`<div class="reveal"><b>${esc(a)}</b><p>${esc(L(b))}</p></div>`).join('')}</div></div></section>
 <section class="sec"><div class="wrap"><div class="sh"><div><span class="mono kick">${esc(u.pagesSub)}</span><h2>${esc(u.pages)}</h2></div><a class="chip hot" href="${esc(pdf)}" download>↓ ${esc(u.pdf)}</a></div><div class="pages">${pg}</div></div></section>
 <div class="wrap vnav">${pv?`<a href="../${pv.slug}/"><span class="mono muted">← ${esc(u.prev)}</span><b>VOL. ${pv.n} · ${esc(L(pv.t))}</b></a>`:'<span></span>'}${nx?`<a href="${nx.slug?`../${nx.slug}/`:'../'}" style="text-align:right"><span class="mono muted">${esc(u.nextv)} →</span><b>VOL. ${nx.n} · ${esc(L(nx.t))}</b></a>`:''}</div>
 </main>`+foot();
}

/* v01 first build */
function buildV01(V){const B=V.build,u=U();
 return`<section class="sec" id="build"><div class="wrap"><div class="sh"><div><span class="mono kick">${esc(L(B.k))}</span><h2>${esc(L(B.h))}</h2></div></div>
 <div class="demo"><div class="panel"><svg id="fbg" viewBox="0 0 560 330"></svg><div class="sl"><label class="mono" for="fr">${esc(L(B.r))}</label><input id="fr" type="range" min="1" max="10" step=".5" value="5"><output id="frv">5.000</output></div><div class="sl"><label class="mono" for="fh">${esc(L(B.hh))}</label><input id="fh" type="range" min="1" max="20" step=".5" value="10"><output id="fhv">10.000</output></div></div>
 <div class="panel"><svg id="fbt" viewBox="0 0 480 420"></svg><p class="mono muted" style="margin-top:8px">${esc(L(B.res))}</p></div></div>
 <ol class="steps" style="margin-top:36px">${L(B.steps).map(s=>`<li><div><b>${esc(s[0])}</b><small>${esc(s[1])}</small><p class="muted" style="margin-top:4px">${esc(s[2])}</p></div></li>`).join('')}</ol>
 <div class="tips">${L(B.tips).map(t=>`<div><b>${esc(t[0])}</b><p class="muted">${esc(t[1])}</p></div>`).join('')}</div></div></section>`}
function drawV01(){const g=$('#fbg'),t=$('#fbt');if(!g)return;
 const r=+$('#fr').value,h=+$('#fh').value;$('#frv').textContent=r.toFixed(3);$('#fhv').textContent=h.toFixed(3);
 const nodes=[[{t:'slider',name:L(D.v01.build.r),v:r.toFixed(3)},10,40],[{t:'comp',name:'CIRCLE',ins:['P','R'],outs:['C']},280,20],[{t:'slider',name:L(D.v01.build.hh),v:h.toFixed(3)},10,200],[{t:'comp',name:'UNIT Z',ins:['F'],outs:['V']},280,190],[{t:'comp',name:'EXTRUDE',ins:['B','D'],outs:['E']},420,110]];
 const R=nodes.map(([n,x,y])=>nodeSVG(n,x,y));
 let s=goo(R[0].outP[0],R[1].inP[1],COL.yellow,'f1')+goo(R[2].outP[0],R[3].inP[0],COL.yellow,'f2')+goo(R[1].outP[0],R[4].inP[0],COL.cherry,'f3')+goo(R[3].outP[0],R[4].inP[1],COL.lime,'f4')+R.map(x=>x.s).join('');
 [[1,30,'1'],[2,180,'2'],[3,300,'3'],[4,420,'4']].forEach(([i,x,l],k)=>{});
 g.innerHTML=s;
 /* iso tube, heat-coloured by height (CDFAM nod) */
 const u=15,cx=240,cy=330;const rx=1.2247*r*u,ry=.7071*r*u,H=h*u*.9;
 let o=`<defs><linearGradient id="tube" x1="0" y1="1" x2="0" y2="0">${[0,.25,.5,.75,1].map(k=>`<stop offset="${k}" stop-color="${heat(.15+k*.75)}"/>`).join('')}</linearGradient><pattern id="tg" width="20" height="20" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" class="gdot"/></pattern></defs><rect width="480" height="420" fill="url(#tg)"/>`;
 o+=`<ellipse cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}" fill="none" class="dim" stroke-dasharray="4 4"/>`;
 o+=`<path d="M${cx-rx},${cy} A${rx},${ry} 0 0 0 ${cx+rx},${cy} L${cx+rx},${cy-H} A${rx},${ry} 0 0 1 ${cx-rx},${cy-H} Z" fill="url(#tube)" opacity=".92"/>`;
 o+=`<ellipse cx="${cx}" cy="${cy-H}" rx="${rx}" ry="${ry}" fill="var(--card2)" stroke="${heat(.9)}" stroke-width="2"/>`;
 o+=`<line x1="${cx-rx*.55}" y1="${cy-6}" x2="${cx-rx*.55}" y2="${cy-H+ry*.6}" stroke="#fff" stroke-width="3" opacity=".35" stroke-linecap="round"/>`;
 o+=`<line x1="${cx}" y1="${cy-H}" x2="${cx+rx}" y2="${cy-H}" stroke="${HOT}" stroke-width="1.5"/><text x="${cx+rx/2}" y="${cy-H-8}" text-anchor="middle" class="hud">R ${r.toFixed(1)}</text>`;
 o+=`<line x1="${cx+rx+18}" y1="${cy}" x2="${cx+rx+18}" y2="${cy-H}" class="dim"/><line x1="${cx+rx+12}" y1="${cy}" x2="${cx+rx+24}" y2="${cy}" class="dim"/><line x1="${cx+rx+12}" y1="${cy-H}" x2="${cx+rx+24}" y2="${cy-H}" class="dim"/><text x="${cx+rx+28}" y="${cy-H/2}" class="dimt">H ${h.toFixed(1)}</text>`;
 o+=`<text x="18" y="28" class="hud">EXTRUDE · E</text><text x="18" y="44" class="dimt">WORLD XY · ${esc(U().nts)}</text>`;
 t.innerHTML=o;
}

/* v02 demos */
function matchDemo(){const m=lang==='es'?['LONGEST LIST','SHORTEST LIST','CROSS REFERENCE']:['LONGEST LIST','SHORTEST LIST','CROSS REFERENCE'];
 return`<div class="panel reveal" style="margin:10px 0 60px"><div class="seg" id="mm">${m.map((x,i)=>`<button aria-pressed="${i===0}" data-m="${i}">${x}</button>`).join('')}<button aria-pressed="false" data-b="1">B = 4</button><button aria-pressed="true" data-b="0">B = 2</button></div><svg id="mt" viewBox="0 0 760 220"></svg><p class="says" id="ms"></p></div>`}
let mMode=0,mFull=false;
function drawMatch(){const s=$('#mt');if(!s)return;const A=[0,1,2,3],Bn=mFull?4:2,B=Array.from({length:Bn},(_,i)=>i);
 const ax=i=>110+i*170,bx=i=>110+i*170;let pairs=[];
 if(mMode===0)A.forEach(i=>pairs.push([i,Math.min(i,Bn-1)]));else if(mMode===1)for(let i=0;i<Math.min(4,Bn);i++)pairs.push([i,i]);else A.forEach(i=>B.forEach(j=>pairs.push([i,j])));
 let o=pairs.map(([i,j],k)=>`<line x1="${ax(i)}" y1="50" x2="${bx(j)}" y2="170" stroke="${heat(k/Math.max(pairs.length-1,1))}" stroke-width="3" stroke-linecap="round" opacity=".9"/>`).join('');
 o+=A.map(i=>`<circle cx="${ax(i)}" cy="50" r="13" fill="${COL.cherry}"/><text x="${ax(i)}" y="25" text-anchor="middle" class="hud">A${i}</text>`).join('');
 o+=B.map(j=>`<circle cx="${bx(j)}" cy="170" r="13" fill="${COL.blue}"/><text x="${bx(j)}" y="205" text-anchor="middle" class="hud">B${j}</text>`).join('');
 s.innerHTML=o;const n=pairs.length;
 $('#ms').textContent=lang==='es'?`${n} LÍNEAS${mMode===0&&!mFull?' · B REPITE SU ÚLTIMO PUNTO':''}`:`${n} LINES${mMode===0&&!mFull?' · B REPEATS ITS LAST POINT':''}`}
function recipe(V){const R=V.recipe;
 const nodes=[[{t:'param',name:'RECTANGLES'},10,40],[{t:'param',name:'CIRCLES'},10,170],[{t:'comp',name:'GRAFT',ins:['T'],outs:['T']},200,30],[{t:'comp',name:'GRAFT',ins:['T'],outs:['T']},200,160],[{t:'comp',name:'MERGE',ins:['D1','D2'],outs:['R']},390,90],[{t:'comp',name:'LOFT',ins:['C'],outs:['L'],hot:1},580,100]];
 const N=nodes.map(([n,x,y])=>nodeSVG(n,x,y));
 const s=goo(N[0].outP[0],N[2].inP[0],COL.lime,'r1')+goo(N[1].outP[0],N[3].inP[0],COL.grape,'r2')+goo(N[2].outP[0],N[4].inP[0],COL.lime,'r3')+goo(N[3].outP[0],N[4].inP[1],COL.grape,'r4')+goo(N[4].outP[0],N[5].inP[0],COL.cyan,'r5')+N.map(n=>n.s).join('')+`<text x="400" y="230" class="hud">{0} = RECT 0 + CIRCLE 0</text><text x="580" y="190" class="hud" style="fill:${HOT}">${lang==='es'?'UN LOFT POR PAR':'ONE LOFT PER PAIR'}</text>`;
 return`<section class="sec"><div class="wrap"><span class="mono kick">${esc(L(R.k))}</span><h2 style="font-size:clamp(40px,6vw,92px);margin-bottom:26px">${esc(L(R.h))}</h2><p class="big" style="font-size:clamp(18px,1.8vw,23px);max-width:980px">${esc(L(R.p))}</p>
 <figure class="sheet reveal" style="margin-top:36px"><svg class="sv" viewBox="0 0 760 250">${s}</svg><div class="tb"><div><small>FIG 10</small><b>${lang==='es'?'EMPAREJA, LUEGO LOFT':'PAIR, THEN LOFT'}</b></div><div><small>${U().sheet}</small><b>10 / 11</b></div><div><small>${U().scale}</small><b>NTS</b></div><div><small>${U().rev}</small><b>A</b></div></div></figure>
 <div class="tips"><div><b>${esc(L(R.still)[0])}</b><p class="muted">${esc(L(R.still)[1])}</p></div></div></div></section>`}
function buildV02(V){const B=V.build;
 return`<section class="sec" id="build"><div class="wrap"><div class="sh"><div><span class="mono kick">${esc(L(B.k))}</span><h2>${esc(L(B.h))}</h2></div></div>
 <div class="demo"><div class="panel"><div class="seg" id="tm">${L(B.modes).map((x,i)=>`<button aria-pressed="${i===0}" data-t="${i}">${esc(x)}</button>`).join('')}</div><svg id="tt" viewBox="0 0 480 420"></svg><p class="says" id="ts"></p></div>
 <div><ol class="steps">${L(B.steps).map(s=>`<li><div><b>${esc(s[0])}</b><small>${esc(s[1])}</small><p class="muted" style="margin-top:4px">${esc(s[2])}</p></div></li>`).join('')}</ol><div class="panel" style="margin-top:18px"><svg id="tv" viewBox="0 0 420 120"></svg></div></div></div></div></section>`}
let tMode=0;
function drawTrays(){const s=$('#tt');if(!s)return;const cx=240,cy=210,sc=30;
 const br=[2,4,6].map(r=>Array.from({length:6},(_,k)=>{const a=k/6*Math.PI*2-Math.PI/2;return[cx+Math.cos(a)*r*sc,cy+Math.sin(a)*r*sc]}));
 let o=`<defs><pattern id="tg2" width="20" height="20" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" class="gdot"/></pattern></defs><rect width="480" height="420" fill="url(#tg2)"/>`;
 o+=[2,4,6].map(r=>`<circle cx="${cx}" cy="${cy}" r="${r*sc}" fill="none" class="dim" stroke-dasharray="3 5"/>`).join('');
 if(tMode===0)br.forEach((b,i)=>{o+=`<polygon points="${b.map(p=>p.join(',')).join(' ')}" fill="none" stroke="${heat(.2+i*.32)}" stroke-width="4" stroke-linejoin="round"/>`});
 if(tMode===1){const all=br.flat();o+=`<polyline points="${all.map(p=>p.join(',')).join(' ')} ${all[0].join(',')}" fill="none" stroke="${HOT}" stroke-width="3.5" stroke-linejoin="round"/>`}
 br.forEach((b,i)=>b.forEach((p,k)=>{o+=`<circle cx="${p[0]}" cy="${p[1]}" r="6" fill="${tMode===2?heat((i*6+k)/17):heat(.2+i*.32)}" stroke="var(--card)" stroke-width="1.5"/>`}));
 o+=`<text x="16" y="26" class="hud">POLYLINE · V ${['','· FLATTEN','· GRAFT'][tMode]}</text>`;
 s.innerHTML=o;$('#ts').textContent=L(D.v02.build.says)[tMode];
 const tree=[{br:['{0;0}','{0;1}','{0;2}'],n:[6,6,6]},{br:['{0}'],n:[18]},{br:['{0;0;0}','{0;0;1}','…','{0;2;5}'],n:[1,1,0,1]}][tMode];
 $('#tv').innerHTML=nodeSVG({t:'tree',label:'PARAM VIEWER',...tree,n:tree.n.map(x=>Math.min(x,9))},10,6).s+(tMode===1?`<text x="250" y="60" class="hud">N = 18</text>`:'');
}

/* ---------- hero playground (canvas, jelly bricks on wires) ---------- */
function playground(){
 const cv=$('#play');if(!cv)return;const ctx=cv.getContext('2d');let W=0,Hh=0,dpr=1,S=1,t0=performance.now();
 const css=getComputedStyle(document.documentElement);
 const spec=[
  {id:'r',name:'RADIUS 5.0',c:'yellow',ins:[],outs:['N'],fx:.06,fy:.13,studs:4},
  {id:'h',name:'HEIGHT 10.0',c:'yellow',ins:[],outs:['N'],fx:.08,fy:.33,studs:4},
  {id:'ci',name:'CIRCLE',c:'cherry',ins:['P','R'],outs:['C'],fx:.33,fy:.12,studs:4},
  {id:'uz',name:'UNIT Z',c:'lime',ins:['F'],outs:['V'],fx:.36,fy:.33,studs:3},
  {id:'ex',name:'EXTRUDE',c:'orange',ins:['B','D'],outs:['E'],fx:.6,fy:.22,studs:4},
  {id:'pt',name:'POINT',c:'grape',ins:[],outs:['P'],fx:.86,fy:.04,studs:1,round:1},
  {id:'out',name:'RESULT',c:'cyan',ins:['IN'],outs:[],fx:.8,fy:.3,studs:3}];
 /* phone: a staggered layout so each brick is big enough to read and to grab */
 const SMALL={r:[.03,.0],ci:[.36,.09],ex:[.61,.2],uz:[.36,.3],h:[.03,.39],out:[.72,.42],pt:[.44,.47]};
 const links0=[['r',0,'ci',1],['h',0,'uz',0],['ci',0,'ex',0],['uz',0,'ex',1],['ex',0,'out',0]];
 let B=[],links=[],drag=null,tip=null;
 function layout(){const r=cv.getBoundingClientRect();dpr=Math.min(2,devicePixelRatio||1);W=r.width;Hh=r.height;cv.width=W*dpr;cv.height=Hh*dpr;S=Math.max(W<700?Math.min(.8,W/600):.62,Math.min(1.15,W/1300));const jc=$('.hero .jbh'),tl=$('.hero .ttl');if(jc&&tl){jc.style.top=innerWidth<=900?Math.max(60,tl.offsetTop-jc.offsetHeight-14)+'px':''}}
 function reset(){layout();const tt=$('.hero .jbh'),k=W<700&&tt?Math.max(.55,Math.min(1,(tt.offsetTop-70-118)/(.47*Hh))):1;B=spec.map(s=>(W<700?{...s,fx:SMALL[s.id][0],fy:SMALL[s.id][1]*k}:s)).map(s=>({...s,x:0,y:s.fy*Hh+70,vx:0,vy:0,wob:0}));B.forEach(b=>{b.x=Math.max(10,Math.min(b.fx*W,W-bw(b)-34*S))});links=links0.map(l=>({a:l[0],ao:l[1],b:l[2],bi:l[3],broken:false,tx:0,ty:0,tvx:0,tvy:0}))}
 const get=id=>B.find(b=>b.id===id);
 const bw=b=>(b.round?64:Math.max(118,b.studs*38))*S,bh=b=>(b.round?64:70)*S;
 function port(b,side,i){const n=side==='in'?b.ins.length:b.outs.length,h=bh(b);return[side==='in'?b.x:b.x+bw(b),b.y+h*(i+1)/(n+1)]}
 function rr(x,y,w,h,r){ctx.beginPath();ctx.moveTo(x+r,y);ctx.arcTo(x+w,y,x+w,y+h,r);ctx.arcTo(x+w,y+h,x,y+h,r);ctx.arcTo(x,y+h,x,y,r);ctx.arcTo(x,y,x+w,y,r);ctx.closePath()}
 function warnOf(b){return b.ins.some((_,i)=>!links.some(l=>l.b===b.id&&l.bi===i&&!l.broken))&&b.id!=='pt'&&b.id!=='ci'}
 function chainOK(){return links.every(l=>!l.broken)}
 function drawBrick(b,now){
  const w=bw(b),h=bh(b),c=COL[b.c],wob=b.wob*Math.sin(now/55)*.07;
  ctx.save();ctx.translate(b.x+w/2,b.y+h);ctx.scale(1+wob,1-wob);ctx.translate(-(b.x+w/2),-(b.y+h));
  const dx=16*S,dy=-14*S;
  /* shadow */
  ctx.fillStyle='rgba(0,0,0,.25)';ctx.beginPath();ctx.ellipse(b.x+w/2+8,b.y+h+10,w*.55,9*S,0,0,7);ctx.fill();
  if(b.round){const cx=b.x+w/2,cy=b.y+h/2,r=w/2;
   let gr=ctx.createRadialGradient(cx-r*.35,cy-r*.4,r*.1,cx,cy,r);gr.addColorStop(0,lt(c,.7));gr.addColorStop(.5,c);gr.addColorStop(1,dk(c,.35));ctx.fillStyle=gr;ctx.beginPath();ctx.arc(cx,cy,r,0,7);ctx.fill();
   ctx.fillStyle='rgba(255,255,255,.5)';ctx.beginPath();ctx.ellipse(cx-r*.35,cy-r*.45,r*.32,r*.18,-.5,0,7);ctx.fill();
  }else{
   /* top + side (oblique) */
   ctx.fillStyle=lt(c,.25);ctx.beginPath();ctx.moveTo(b.x,b.y);ctx.lineTo(b.x+dx,b.y+dy);ctx.lineTo(b.x+w+dx,b.y+dy);ctx.lineTo(b.x+w,b.y);ctx.closePath();ctx.fill();
   ctx.fillStyle=dk(c,.3);ctx.beginPath();ctx.moveTo(b.x+w,b.y);ctx.lineTo(b.x+w+dx,b.y+dy);ctx.lineTo(b.x+w+dx,b.y+h+dy);ctx.lineTo(b.x+w,b.y+h);ctx.closePath();ctx.fill();
   for(let i=0;i<b.studs;i++){const sx=b.x+w*(i+.5)/b.studs+dx*.5,sy=b.y+dy*.5,sr=11*S;ctx.fillStyle=dk(c,.15);ctx.fillRect(sx-sr,sy-7*S,sr*2,7*S);ctx.beginPath();ctx.ellipse(sx,sy,sr,sr*.45,0,0,7);ctx.fill();ctx.fillStyle=lt(c,.45);ctx.beginPath();ctx.ellipse(sx,sy-7*S,sr,sr*.45,0,0,7);ctx.fill();ctx.fillStyle='rgba(255,255,255,.6)';ctx.beginPath();ctx.ellipse(sx-sr*.35,sy-8*S,sr*.35,sr*.16,0,0,7);ctx.fill()}
   const gr=ctx.createLinearGradient(0,b.y,0,b.y+h);gr.addColorStop(0,lt(c,.35));gr.addColorStop(.45,c);gr.addColorStop(1,dk(c,.28));ctx.fillStyle=gr;rr(b.x,b.y,w,h,10*S);ctx.fill();
   ctx.fillStyle='rgba(255,255,255,.42)';rr(b.x+8*S,b.y+6*S,w*.55,9*S,5*S);ctx.fill();
   ctx.fillStyle='rgba(255,255,255,.18)';rr(b.x+6*S,b.y+h-16*S,w-12*S,8*S,4*S);ctx.fill();
  }
  ctx.fillStyle='#0B0B0C';ctx.font=`900 ${Math.round((b.round?11:15)*S)}px "Inter Display",Inter,sans-serif`;ctx.textAlign='center';ctx.fillText(b.name,b.x+w/2-(b.outs.length&&!b.ins.length?6*S:0),b.y+h/2+5*S);
  ctx.font=`700 ${Math.round(10*S)}px JBM,monospace`;
  b.ins.forEach((p,i)=>{const[x,y]=port(b,'in',i);ctx.fillStyle='#0B0B0C';ctx.textAlign='left';ctx.fillText(p,x+7*S,y+3.5*S)});
  b.outs.forEach((p,i)=>{const[x,y]=port(b,'out',i);ctx.textAlign='right';ctx.fillStyle='#0B0B0C';ctx.fillText(p,x-7*S,y+3.5*S)});
  if(warnOf(b)){ctx.strokeStyle='#FF8A00';ctx.lineWidth=3;rr(b.x-5,b.y-5,w+10,h+10,14*S);ctx.setLineDash([6,5]);ctx.stroke();ctx.setLineDash([]);
   ctx.fillStyle='#FF8A00';ctx.beginPath();ctx.arc(b.x+w+2,b.y-6,10*S,0,7);ctx.fill();ctx.fillStyle='#0B0B0C';ctx.textAlign='center';ctx.font=`700 ${Math.round(12*S)}px JBM,monospace`;ctx.fillText('!',b.x+w+2,b.y-2)}
  ctx.restore();
  /* HUD callout: desktop only, the labels are too small to read on a phone */
  if(W<700)return;
  const ink=css.getPropertyValue('--ink').trim()||'#F2EEE6';ctx.strokeStyle=ink;ctx.fillStyle=ink;ctx.lineWidth=1;
  const ax=b.x+w*.7,ay=b.y-(b.round?0:16*S),hx=ax+28*S,hy=ay-24*S;ctx.strokeRect(ax-3,ay-3,6,6);ctx.beginPath();ctx.moveTo(ax,ay);ctx.lineTo(hx,hy);ctx.lineTo(hx+60*S,hy);ctx.stroke();
  ctx.font=`700 ${Math.round(9.5*S)}px JBM,monospace`;ctx.textAlign='left';ctx.fillText(`CMP-${(B.indexOf(b)+1).toString().padStart(4,'0')} · ${b.name.split(' ')[0]}`,hx+2,hy-5*S);
 }
 function tube(a,bp,c1,c2,stretch){/* tapered goo */
  const dx=Math.max(50,Math.abs(bp[0]-a[0])*.5),p0=a,p1=[a[0]+dx,a[1]],p2=[bp[0]-dx,bp[1]],p3=bp,N=40,base=9*S;
  const pt=t=>{const u=1-t;return[u*u*u*p0[0]+3*u*u*t*p1[0]+3*u*t*t*p2[0]+t*t*t*p3[0],u*u*u*p0[1]+3*u*u*t*p1[1]+3*u*t*t*p2[1]+t*t*t*p3[1]]};
  const L1=[],L2=[];for(let i=0;i<=N;i++){const t=i/N,p=pt(t),q=pt(Math.min(1,t+.01)),r0=pt(Math.max(0,t-.01));let nx=-(q[1]-r0[1]),ny=q[0]-r0[0];const m=Math.hypot(nx,ny)||1;nx/=m;ny/=m;
   const th=base*(1-(1-stretch)*Math.sin(Math.PI*t)*.85)*.5;L1.push([p[0]+nx*th,p[1]+ny*th]);L2.push([p[0]-nx*th,p[1]-ny*th])}
  const gr=ctx.createLinearGradient(a[0],a[1],bp[0],bp[1]);gr.addColorStop(0,c1);gr.addColorStop(1,c2);ctx.fillStyle=gr;ctx.beginPath();L1.forEach((p,i)=>i?ctx.lineTo(...p):ctx.moveTo(...p));L2.reverse().forEach(p=>ctx.lineTo(...p));ctx.closePath();ctx.fill();
  ctx.strokeStyle='rgba(255,255,255,.55)';ctx.lineWidth=1.6;ctx.beginPath();for(let i=2;i<=N-2;i++){const p=pt(i/N);i===2?ctx.moveTo(p[0],p[1]-base*.18):ctx.lineTo(p[0],p[1]-base*.18)}ctx.stroke();
  [[a,c1],[bp,c2]].forEach(([p,c])=>{ctx.fillStyle=c;ctx.beginPath();ctx.arc(p[0],p[1],base*.85,0,7);ctx.fill()});
 }
 function frame(now){
  const dt=Math.min(.05,(now-t0)/1000);t0=now;ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,W,Hh);
  const brk=W<700?250:Math.min(560,W*.42)*S;
  links.forEach(l=>{const A=get(l.a),Bb=get(l.b),a=port(A,'out',l.ao),b=port(Bb,'in',l.bi);
   if(!l.broken){const len=Math.hypot(b[0]-a[0],b[1]-a[1]);if(len>brk&&drag){l.broken=true;l.tx=(a[0]+b[0])/2;l.ty=(a[1]+b[1])/2;l.tvx=0;l.tvy=0;Bb.wob=1;A.wob=1}
    else tube(a,b,COL[A.c],COL[Bb.c],Math.max(.15,Math.min(1,260*S/Math.max(len,1))))}
   if(l.broken){if(tip!==l){/* spring toward a droop under the port */const rx=a[0]+70*S,ry=a[1]+90*S;l.tvx+=(rx-l.tx)*18*dt;l.tvy+=(ry-l.ty)*18*dt+260*dt;l.tvx*=.9;l.tvy*=.9;l.tx+=l.tvx*dt*10;l.ty+=l.tvy*dt*10}
    tube(a,[l.tx,l.ty],COL[A.c],'#8a857c',.7);ctx.strokeStyle=HOT;ctx.lineWidth=2;ctx.beginPath();ctx.arc(l.tx,l.ty,13*S,0,7);ctx.stroke()}});
  B.forEach(b=>{b.wob*=Math.pow(.02,dt);drawBrick(b,now)});
  /* RESULT readout */
  const o=get('out'),ok=chainOK(),ink=css.getPropertyValue('--ink').trim()||'#F2EEE6';ctx.font=`700 ${Math.round(11*S)}px JBM,monospace`;ctx.textAlign='left';ctx.fillStyle=ok?ink:'#FF8A00';
  ctx.fillText(ok?(lang==='es'?'→ TUBO ABIERTO · R 5 · H 10':'→ OPEN TUBE · R 5 · H 10'):(lang==='es'?'→ ADVERTENCIA · ENTRADA VACÍA':'→ WARNING · EMPTY INPUT'),o.x,o.y+bh(o)+(W<700?34:26)*S);
  if(!reduce||drag||tip)requestAnimationFrame(frame);else setTimeout(()=>requestAnimationFrame(frame),250);
 }
 function hit(x,y){for(let i=B.length-1;i>=0;i--){const b=B[i];if(x>=b.x-6&&x<=b.x+bw(b)+16*S&&y>=b.y-18*S&&y<=b.y+bh(b)+6)return b}return null}
 function pos(e){const r=cv.getBoundingClientRect();return[e.clientX-r.left,e.clientY-r.top]}
 cv.addEventListener('pointerdown',e=>{const[x,y]=pos(e);tip=links.find(l=>l.broken&&Math.hypot(l.tx-x,l.ty-y)<26*S)||null;
  if(tip){cv.setPointerCapture(e.pointerId);cv.classList.add('grab');return}
  const b=hit(x,y);if(b){drag={b,ox:x-b.x,oy:y-b.y};B.splice(B.indexOf(b),1);B.push(b);cv.setPointerCapture(e.pointerId);cv.classList.add('grab')}});
 cv.addEventListener('pointermove',e=>{const[x,y]=pos(e);if(tip){tip.tx=x;tip.ty=y;return}if(drag){drag.b.x=Math.max(-20,Math.min(W-60,x-drag.ox));drag.b.y=Math.max(30,Math.min(Hh-40,y-drag.oy))}});
 cv.addEventListener('pointerup',e=>{if(tip){/* snap into the nearest free input */let best=null,bd=40*S;B.forEach(b=>b.ins.forEach((_,i)=>{const p=port(b,'in',i),d=Math.hypot(p[0]-tip.tx,p[1]-tip.ty);if(d<bd&&b.id!==tip.a&&!links.some(l=>!l.broken&&l.b===b.id&&l.bi===i)){bd=d;best=[b,i]}}));
   if(best){tip.broken=false;tip.b=best[0].id;tip.bi=best[1];best[0].wob=1}tip=null}
  if(drag){drag.b.wob=1;drag=null}cv.classList.remove('grab')});
 $('#reset').onclick=()=>reset();
 addEventListener('resize',()=>{const fx=B.map(b=>[b.x/W,b.y/Hh]);layout();B.forEach((b,i)=>{b.x=fx[i][0]*W;b.y=fx[i][1]*Hh})});
 reset();requestAnimationFrame(frame);
}

/* ---------- dither manifesto (ordered Bayer, acid on carbon) ---------- */
function dither(){const cv=$('#dz');if(!cv)return;const ctx=cv.getContext('2d');const M=[0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5];let run=true,w=0,h=0,img;
 function size(){const r=cv.getBoundingClientRect();w=Math.ceil(r.width/4);h=Math.ceil(r.height/4);cv.width=w;cv.height=h;img=ctx.createImageData(w,h)}
 function draw(t){const d=img.data,acid=[215,255,58];for(let y=0;y<h;y++)for(let x=0;x<w;x++){const u=x/w,v=y/h;
   let f=.5+.25*Math.sin(u*9+t*.7+Math.sin(v*5+t*.3)*2)+.25*Math.sin(v*11-t*.5+u*3);const cx=u-.5,cy=v-.5;f*=1-Math.min(1,Math.hypot(cx*1.3,cy)*1.25);
   const on=f*1.25>(M[(y%4)*4+x%4]+.5)/16;const i=(y*w+x)*4;d[i]=on?acid[0]:11;d[i+1]=on?acid[1]:11;d[i+2]=on?acid[2]:12;d[i+3]=255}ctx.putImageData(img,0,0)}
 size();draw(1.5);addEventListener('resize',size);
 const io=new IntersectionObserver(es=>{run=es[0].isIntersecting});io.observe(cv);
 let last=0;(function loop(now){if(run&&(now-last>66)){draw(now/1000);last=now}if(!reduce)requestAnimationFrame(loop);else draw(2)})(0);
}

/* ---------- pixel-art bricks for the tickets ---------- */
function tickets(){$$('.tk canvas').forEach(cv=>{const ctx=cv.getContext('2d'),c=COL[cv.dataset.c],N=40;ctx.fillStyle='#FBF9F5';ctx.fillRect(0,0,N,N);
 const M=[0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5];
 const face=(poly,col,shade)=>{ctx.fillStyle=col;ctx.beginPath();poly.forEach((p,i)=>i?ctx.lineTo(...p):ctx.moveTo(...p));ctx.closePath();ctx.fill();
  const img=ctx.getImageData(0,0,N,N);const tmp=document.createElement('canvas');tmp.width=N;tmp.height=N;const t=tmp.getContext('2d');t.fillStyle='#000';t.beginPath();poly.forEach((p,i)=>i?t.lineTo(...p):t.moveTo(...p));t.closePath();t.fill();const m=t.getImageData(0,0,N,N).data;
  for(let y=0;y<N;y++)for(let x=0;x<N;x++){const i=(y*N+x)*4;if(m[i+3]>128&&shade*(y/N+.2)>(M[(y%4)*4+x%4]+.5)/16){img.data[i]=img.data[i]*.55;img.data[i+1]=img.data[i+1]*.55;img.data[i+2]=img.data[i+2]*.55}}ctx.putImageData(img,0,0)};
 const k=parseInt(cv.dataset.n);const w=k%2?4:2;
 const T=(x,y,z)=>[20+(x-y)*4.6,15+(x+y)*2.6-z*4.6];
 face([T(0,0,2),T(w,0,2),T(w,2,2),T(0,2,2)],lt(c,.3),.1);face([T(0,2,2),T(w,2,2),T(w,2,0),T(0,2,0)],c,.6);face([T(w,0,2),T(w,2,2),T(w,2,0),T(w,0,0)],dk(c,.2),.9);
 for(let i=0;i<w;i++)for(let j=0;j<2;j++){const[x,y]=T(i+.5,j+.5,2);ctx.fillStyle=lt(c,.6);ctx.fillRect(Math.round(x)-1,Math.round(y)-2,3,2)}
 ctx.fillStyle='#0B0B0C';ctx.fillRect(2,36,3,2);ctx.fillRect(35,2,3,2);
})}

/* ---------- mount ---------- */
function mount(){
 document.documentElement.lang=lang;
 const app=$('#app');app.innerHTML=PAGE==='home'?home():vol(PAGE);
 document.title=PAGE==='home'?`${U().series} · Tigre Studio`:`VOL. ${D.vols.find(v=>v.slug===PAGE.replace('v','vol-')).n} · ${L(D.vols.find(v=>v.slug===PAGE.replace('v','vol-')).t)} · ${U().series}`;
 $('#lang').onclick=()=>{lang=lang==='en'?'es':'en';try{localStorage.setItem('bb-lang',lang)}catch(e){}const y=scrollY;mount();scrollTo(0,y)};
 $('#theme').onclick=()=>{setTheme(curTheme()==='dark'?'light':'dark');if(PAGE==='home'){}};
 if(PAGE==='home'){playground();dither();tickets();filmWire();if(matchMedia('(min-width:901px)').matches)$$('[data-dopen]').forEach(d=>d.open=true)}
 if(PAGE==='v01'){['fr','fh'].forEach(i=>$('#'+i).addEventListener('input',drawV01));drawV01()}
 if(PAGE==='v02'){drawMatch();drawTrays();
  $$('#mm button').forEach(b=>b.onclick=()=>{if(b.dataset.m!=null){mMode=+b.dataset.m;$$('#mm [data-m]').forEach(x=>x.setAttribute('aria-pressed',x===b))}else{mFull=b.dataset.b==='1';$$('#mm [data-b]').forEach(x=>x.setAttribute('aria-pressed',x===b))}drawMatch()});
  $$('#tm button').forEach(b=>b.onclick=()=>{tMode=+b.dataset.t;$$('#tm button').forEach(x=>x.setAttribute('aria-pressed',x===b));drawTrays()})}
 const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}}),{rootMargin:'0px 0px -8% 0px'});
 $$('.reveal').forEach(el=>io.observe(el));
}
mount();
})();
