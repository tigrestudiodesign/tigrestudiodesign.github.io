// ENCHUFA kit: tiles, types and an evaluator. One source for the page, the PDF, the checks and the cost model.
export const TYPES={n:{name:'Number',c:'#FCA000',shape:'round'},p:{name:'Point / vector',c:'#2D7BEF',shape:'square'},c:{name:'Curve',c:'#E0457B',shape:'triangle'},s:{name:'Surface',c:'#58BFE6',shape:'plus'},x:{name:'Any',c:'#FF5A1F',shape:'open'}};
// band = colour of what the tile makes. in/out = [port letter, type]
export const TILES={
 SLIDER:{q:5,in:[],out:['N','n'],say:'Turn the wheel, 0 to 11',es:'Gire la rueda, de 0 a 11'},
 SERIES:{q:2,in:[['S','n'],['C','n']],out:['N','n'],say:'Counts: 0, S, 2S … C times',es:'Cuenta: 0, S, 2S … C veces'},
 POINT:{q:1,in:[],out:['P','p'],say:'A spot at 0, 0, 0',es:'Un lugar en 0, 0, 0'},
 'UNIT X':{q:1,in:[['F','n']],out:['V','p'],say:'An arrow sideways, F long',es:'Una flecha de lado, largo F'},
 'UNIT Z':{q:2,in:[['F','n']],out:['V','p'],say:'An arrow up, F long',es:'Una flecha hacia arriba, largo F'},
 CIRCLE:{q:2,in:[['P','p'],['R','n']],out:['C','c'],say:'Circle at P, radius R',es:'Círculo en P, radio R'},
 RECTANGLE:{q:1,in:[['P','p'],['R','n']],out:['C','c'],say:'Square at P, half-side R',es:'Cuadrado en P, medio lado R'},
 POLYGON:{q:1,in:[['P','p'],['R','n']],out:['C','c'],say:'Six sides at P, radius R',es:'Seis lados en P, radio R'},
 LINE:{q:1,in:[['P','p'],['V','p']],out:['C','c'],say:'From P, along the arrow V',es:'Desde P, siguiendo la flecha V'},
 DIVIDE:{q:1,in:[['C','c'],['N','n']],out:['P','p'],say:'N even points along C',es:'N puntos iguales sobre C'},
 MOVE:{q:2,in:[['C','c'],['V','p']],out:['C','c'],say:'Slides C by the arrow V',es:'Desliza C con la flecha V'},
 ROTATE:{q:1,in:[['C','c'],['A','n']],out:['C','c'],say:'Turns C. 1 = 15 degrees',es:'Gira C. 1 = 15 grados'},
 SCALE:{q:1,in:[['C','c'],['F','n']],out:['C','c'],say:'Resizes C. 10 = same size',es:'Cambia el tamaño. 10 = igual'},
 EXTRUDE:{q:1,in:[['C','c'],['V','p']],out:['S','s'],say:'Pushes C along the arrow V',es:'Empuja C con la flecha V'},
 LOFT:{q:1,in:[['C','c']],out:['S','s'],say:'A skin over all the curves',es:'Una piel sobre todas las curvas'},
 PREVIEW:{q:1,in:[['G','x']],out:null,say:'Shows the shape',es:'Muestra la forma'}};
export const band=k=>k==='PREVIEW'?TYPES.x.c:TYPES[TILES[k].out[1]].c;
// challenge: nodes {id:[tile,value?]}, wires [from,to,inputIndex]
const C=(id,t,es,line,lineEs,nodes,wires,bug)=>({id,t,es,line,lineEs,nodes,wires:wires.split(' ').map(w=>{const[a,b]=w.split('>');const[to,i]=b.split('.');return[a,to,+i]}),bug});
export const CARDS=[
C(1,'The ring','El anillo','One circle. That is all.','Un círculo. Nada más.',{pt:['POINT'],r:['SLIDER',5],c:['CIRCLE'],o:['PREVIEW']},'pt>c.0 r>c.1 c>o.0',{set:['r',0],why:'The radius is 0, so the circle is a dot.',es:'El radio es 0: el círculo es un punto.'}),
C(2,'The can','La lata','A circle, pushed up.','Un círculo empujado hacia arriba.',{pt:['POINT'],r:['SLIDER',4],h:['SLIDER',9],c:['CIRCLE'],z:['UNIT Z'],e:['EXTRUDE'],o:['PREVIEW']},'pt>c.0 r>c.1 h>z.0 c>e.0 z>e.1 e>o.0',{set:['h',0],why:'The height is 0. Extrude has nothing to push.',es:'La altura es 0. Extrude no tiene qué empujar.'}),
C(3,'The rosette','La roseta','Six squares, each turned a little more.','Seis cuadrados, cada uno un poco más girado.',{pt:['POINT'],r:['SLIDER',5],q:['RECTANGLE'],s:['SLIDER',1],n:['SLIDER',6],k:['SERIES'],a:['ROTATE'],o:['PREVIEW']},'pt>q.0 r>q.1 s>k.0 n>k.1 q>a.0 k>a.1 a>o.0',{set:['s',6],why:'The step is 6, so each square turns 90 degrees and lands on the last one.',es:'El paso es 6: cada cuadrado gira 90 grados y cae sobre el anterior.'}),
C(4,'Coin row','Fila de monedas','Five circles in a line, two apart.','Cinco círculos en fila, cada dos.',{pt:['POINT'],r:['SLIDER',2],c:['CIRCLE'],s:['SLIDER',2],n:['SLIDER',5],k:['SERIES'],x:['UNIT X'],m:['MOVE'],o:['PREVIEW']},'pt>c.0 r>c.1 s>k.0 n>k.1 k>x.0 c>m.0 x>m.1 m>o.0',{swap:'k',why:'Step and count are swapped. Both plugs are round, so both fit.',es:'El paso y la cantidad están cambiados. Los dos son redondos, así que los dos entran.'}),
C(5,'The fence','La cerca','Posts standing on a circle.','Postes parados sobre un círculo.',{pt:['POINT'],r:['SLIDER',6],c:['CIRCLE'],n:['SLIDER',11],d:['DIVIDE'],h:['SLIDER',5],z:['UNIT Z'],l:['LINE'],o:['PREVIEW']},'pt>c.0 r>c.1 c>d.0 n>d.1 h>z.0 d>l.0 z>l.1 l>o.0',{set:['n',1],why:'Divide is set to 1, so there is one post.',es:'Divide está en 1: sale un solo poste.'}),
C(6,'The columns','Las columnas','Small circles on a big circle, pushed up.','Círculos chicos sobre uno grande, empujados hacia arriba.',{pt:['POINT'],r:['SLIDER',6],c:['CIRCLE'],n:['SLIDER',8],d:['DIVIDE'],q:['SLIDER',1],c2:['CIRCLE'],h:['SLIDER',8],z:['UNIT Z'],e:['EXTRUDE'],o:['PREVIEW']},'pt>c.0 r>c.1 c>d.0 n>d.1 d>c2.0 q>c2.1 c2>e.0 h>z.0 z>e.1 e>o.0',{set:['q',6],why:'The small radius is 6. The columns swallow each other.',es:'El radio chico es 6. Las columnas se comen entre ellas.'}),
C(7,'The funnel','El embudo','Circles that grow as they climb.','Círculos que crecen al subir.',{pt:['POINT'],r:['SLIDER',6],c:['CIRCLE'],s:['SLIDER',2],n:['SLIDER',6],k:['SERIES'],f:['SCALE'],z:['UNIT Z'],m:['MOVE'],l:['LOFT'],o:['PREVIEW']},'pt>c.0 r>c.1 s>k.0 n>k.1 c>f.0 k>f.1 k>z.0 f>m.0 z>m.1 m>l.0 l>o.0',{set:['n',2],why:'Series counts only 2, so the loft stops at the second circle.',es:'Series cuenta solo 2: la piel se detiene en el segundo círculo.'}),
C(8,'Twisted tower','La torre torcida','Squares that turn as they climb.','Cuadrados que giran al subir.',{pt:['POINT'],r:['SLIDER',3],q:['RECTANGLE'],s:['SLIDER',1],n:['SLIDER',11],k:['SERIES'],a:['ROTATE'],z:['UNIT Z'],m:['MOVE'],l:['LOFT'],o:['PREVIEW']},'pt>q.0 r>q.1 s>k.0 n>k.1 q>a.0 k>a.1 k>z.0 a>m.0 z>m.1 m>l.0 l>o.0',{swap:'k',why:'Step and count are swapped: one square, so Loft has nothing to cover.',es:'El paso y la cantidad están cambiados: hay un solo cuadrado y Loft no tiene qué cubrir.'}),
C(9,'The blinds','La persiana','A fence whose posts became walls.','Una cerca cuyos postes se volvieron muros.',{pt:['POINT'],r:['SLIDER',6],c:['CIRCLE'],n:['SLIDER',11],d:['DIVIDE'],h:['SLIDER',6],z:['UNIT Z'],l:['LINE'],w:['SLIDER',2],x:['UNIT X'],e:['EXTRUDE'],o:['PREVIEW']},'pt>c.0 r>c.1 c>d.0 n>d.1 h>z.0 d>l.0 z>l.1 l>e.0 w>x.0 x>e.1 e>o.0',{set:['w',0],why:'The width is 0. The walls went back to being posts.',es:'El ancho es 0. Los muros volvieron a ser postes.'}),
C(10,'The leaning tower','La torre inclinada','Squares that climb fast and drift slowly.','Cuadrados que suben rápido y se corren despacio.',{pt:['POINT'],r:['SLIDER',2],q:['RECTANGLE'],s:['SLIDER',1],n:['SLIDER',5],k:['SERIES'],g:['SLIDER',3],k2:['SERIES'],x:['UNIT X'],m:['MOVE'],z:['UNIT Z'],m2:['MOVE'],l:['LOFT'],o:['PREVIEW']},'pt>q.0 r>q.1 s>k.0 n>k.1 g>k2.0 n>k2.1 k>x.0 k2>z.0 q>m.0 x>m.1 m>m2.0 z>m2.1 m2>l.0 l>o.0',{set:['s',0],why:'The drift step is 0. The tower stands up straight.',es:'El paso de lado es 0. La torre queda derecha.'}),
C(11,'The staircase','La escalera','Each step moves over, then up.','Cada escalón va de lado y luego hacia arriba.',{pt:['POINT'],r:['SLIDER',1],q:['RECTANGLE'],s:['SLIDER',2],n:['SLIDER',5],k:['SERIES'],x:['UNIT X'],m:['MOVE'],z:['UNIT Z'],m2:['MOVE'],h:['SLIDER',2],z2:['UNIT Z'],e:['EXTRUDE'],o:['PREVIEW']},'pt>q.0 r>q.1 s>k.0 n>k.1 k>x.0 k>z.0 q>m.0 x>m.1 m>m2.0 z>m2.1 m2>e.0 h>z2.0 z2>e.1 e>o.0',{set:['h',0],why:'The step height is 0, so the stairs are floating sheets.',es:'La altura del escalón es 0: son hojas flotando.'}),
C(12,'The drill','El taladro','It climbs, it turns and it grows.','Sube, gira y crece.',{pt:['POINT'],r:['SLIDER',6],q:['POLYGON'],s:['SLIDER',1],n:['SLIDER',11],k:['SERIES'],g:['SLIDER',1],k2:['SERIES'],f:['SCALE'],a:['ROTATE'],z:['UNIT Z'],m:['MOVE'],l:['LOFT'],o:['PREVIEW']},'pt>q.0 r>q.1 s>k.0 n>k.1 g>k2.0 n>k2.1 q>f.0 k2>f.1 f>a.0 k>a.1 k>z.0 a>m.0 z>m.1 m>l.0 l>o.0',{set:['g',0],why:'The growth step is 0, so every curve shrinks to nothing.',es:'El paso de crecimiento es 0: todas las curvas se encogen a nada.'})];
const lm=(a,b,f)=>{if(!a.length||!b.length)return[];const n=Math.max(a.length,b.length),r=[];for(let i=0;i<n;i++)r.push(f(a[Math.min(i,a.length-1)],b[Math.min(i,b.length-1)]));return r};
const ngon=(p,r,n,o=0)=>({closed:1,pts:Array.from({length:n},(_,i)=>{const a=o+i*2*Math.PI/n;return[p[0]+r*Math.cos(a),p[1]+r*Math.sin(a),p[2]]})});
const mp=(c,f)=>({...c,pts:c.pts.map(f)});
export const FN={
 SLIDER:(_,v)=>[v],SERIES:([s,c])=>Array.from({length:Math.max(0,c[0]??0)},(_,i)=>i*(s[0]??0)),POINT:()=>[[0,0,0]],
 'UNIT X':([f])=>f.map(v=>[v,0,0]),'UNIT Z':([f])=>f.map(v=>[0,0,v]),
 CIRCLE:([p,r])=>lm(p,r,(a,b)=>ngon(a,b,48)),
 RECTANGLE:([p,r])=>lm(p,r,(a,b)=>({closed:1,pts:[[-1,-1],[1,-1],[1,1],[-1,1]].map(q=>[a[0]+q[0]*b,a[1]+q[1]*b,a[2]])})),
 POLYGON:([p,r])=>lm(p,r,(a,b)=>ngon(a,b,6)),
 LINE:([p,v])=>lm(p,v,(a,b)=>({closed:0,pts:[a,a.map((q,i)=>q+b[i])]})),
 DIVIDE:([c,n])=>c.flatMap(k=>{const N=n[0]||0,P=k.pts;let L=0;const s=P.map((a,i)=>{const b=P[(i+1)%P.length];const d=Math.hypot(...a.map((q,j)=>q-b[j]));L+=d;return[d,a,b]});const o=[];for(let i=0;i<N;i++){let t=i*L/N;for(const[d,a,b]of s){if(t<=d+1e-9){o.push(a.map((q,j)=>q+(b[j]-q)*(d?t/d:0)));break}t-=d}}return o}),
 MOVE:([c,v])=>lm(c,v,(a,b)=>mp(a,p=>p.map((q,i)=>q+b[i]))),
 ROTATE:([c,n])=>lm(c,n,(a,b)=>{const t=b*Math.PI/12,x=Math.cos(t),y=Math.sin(t);return mp(a,p=>[p[0]*x-p[1]*y,p[0]*y+p[1]*x,p[2]])}),
 SCALE:([c,n])=>lm(c,n,(a,b)=>mp(a,p=>[p[0]*b/10,p[1]*b/10,p[2]])),
 EXTRUDE:([c,v])=>lm(c,v,(a,b)=>{const u=mp(a,p=>p.map((q,i)=>q+b[i])),n=a.pts.length,f=[];for(let i=0;i<(a.closed?n:n-1);i++){const j=(i+1)%n;f.push([a.pts[i],a.pts[j],u.pts[j],u.pts[i]])}return{surf:1,f,rails:[a,u],cap:a.closed?u.pts:null}}),
 LOFT:([c])=>{if(c.length<2)return[];const f=[];for(let k=0;k<c.length-1;k++){const a=c[k].pts,b=c[k+1].pts;for(let i=0;i<a.length;i++){const j=(i+1)%a.length;f.push([a[i],a[j],b[j],b[i]])}}return[{surf:1,f,rails:c}]},
 PREVIEW:([g])=>g};
export function run(card,over={}){const memo={},src={};for(const[a,b,i]of card.wires)(src[b]??=[])[i]=a;
 const ev=id=>memo[id]??=FN[card.nodes[id][0]]((TILES[card.nodes[id][0]].in).map((_,i)=>src[id]?.[i]?ev(src[id][i]):[]),over[id]??card.nodes[id][1]);
 return ev('o')}
export function bugged(card){const b=card.bug;if(b.set)return run(card,{[b.set[0]]:b.set[1]});return run({...card,wires:card.wires.map(([a,t,i])=>t===b.swap?[a,t,1-i]:[a,t,i])})}
// Isometric drawing, painter-sorted, as an SVG string
export function draw(g,{w=300,h=240,ink='#0B0B0C',fill='#58BFE6',curve='#E0457B',pad=22,fit=null,sw=1.6}={}){
 const P=([x,y,z])=>[(x-y)*.866,(x+y)*.5-z*1.0],D=p=>p[0]+p[1]+p[2]*.6;const all=[];const add=o=>{if(o.surf){o.f.forEach(f=>all.push(...f))}else all.push(...o.pts)};(fit||g).forEach(add);
 if(!all.length)return'';const q=all.map(P),xs=q.map(a=>a[0]),ys=q.map(a=>a[1]);let x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys);if(x1-x0<4){x0-=4;x1+=4}if(y1-y0<4){y0-=4;y1+=4}
 const s=Math.min((w-2*pad)/(x1-x0),(h-2*pad)/(y1-y0)),ox=w/2-s*(x0+x1)/2,oy=h/2-s*(y0+y1)/2;const S=p=>{const a=P(p);return(ox+a[0]*s).toFixed(1)+','+(oy+a[1]*s).toFixed(1)};
 const L=[.42,.25,.87];const items=[];
 for(const o of g){if(o.surf){for(const f of o.f){const u=f[1].map((v,i)=>v-f[0][i]),v=f[3].map((a,i)=>a-f[0][i]);let u2=u;if(Math.hypot(...u)<1e-6)u2=f[2].map((a,i)=>a-f[3][i]);const n=[u2[1]*v[2]-u2[2]*v[1],u2[2]*v[0]-u2[0]*v[2],u2[0]*v[1]-u2[1]*v[0]],m=Math.hypot(...n)||1;const l=Math.abs(n[0]*.75+n[1]*.25+n[2]*.6)/m;items.push([f.reduce((a,p)=>a+D(p),0)/4,`<polygon points="${f.map(S).join(' ')}" fill="${fill}" stroke="${fill}" stroke-width=".6"/><polygon points="${f.map(S).join(' ')}" fill="${ink}" opacity="${(.42*(1-l)).toFixed(2)}"/>`])}
   if(o.cap)items.push([o.cap.reduce((a,p)=>a+D(p),0)/o.cap.length+.02,`<polygon points="${o.cap.map(S).join(' ')}" fill="${fill}" stroke="${ink}" stroke-width="${sw*.6}"/>`]);
   else o.rails.forEach(r=>{if(o.rails.length>2){const n=r.pts.length,k=n>12?1:1;for(let i=0;i<n;i+=k){const a=r.pts[i],b=r.pts[(i+1)%n];items.push([(D(a)+D(b))/2+.12,`<polyline points="${S(a)} ${S(b)}" fill="none" stroke="${ink}" stroke-width="${sw*.55}" opacity=".6"/>`])}}else items.push([r.pts.reduce((a,p)=>a+D(p),0)/r.pts.length,`<polyline points="${r.pts.map(S).join(' ')}" fill="none" stroke="${ink}" stroke-width="${sw*.6}"/>`])})}
  else items.push([r0(o),`<poly${o.closed?'gon':'line'} points="${o.pts.map(S).join(' ')}" fill="none" stroke="${curve}" stroke-width="${sw*1.7}" stroke-linejoin="round" stroke-linecap="round"/>`])}
 function r0(o){return o.pts.reduce((a,p)=>a+D(p),0)/o.pts.length}
 return items.sort((a,b)=>a[0]-b[0]).map(i=>i[1]).join('')}
// column = longest distance to PREVIEW
export function columns(card){const d={o:0};let ch=1;while(ch){ch=0;for(const[a,b]of card.wires)if(d[b]!=null&&(d[a]??-1)<d[b]+1){d[a]=d[b]+1;ch=1}}const m=Math.max(...Object.values(d));const cols=Array.from({length:m+1},()=>[]);for(const id in card.nodes)cols[m-d[id]].push(id);return cols}

// Table layout in mm: 60 x 48 tiles, 84 column pitch, 58 row pitch, y up. Outputs feed to the right.
export const W=60,H=48,PX=84,PY=58;
export const port=(id,card,i)=>{const T=TILES[card.nodes[id][0]];return i<0?[19,-6]:T.in.length>1?[-19,i?-15:3]:[-19,-6]};
export function layout(card){const cols=columns(card),col={},pos={};cols.forEach((c,i)=>c.forEach(id=>col[id]=i));
 const cost=()=>{let s=0;for(const[a,b,i]of card.wires){s+=Math.abs(pos[a][1]-6-(pos[b][1]+port(b,card,i)[1]))**1.5}for(const[a,b,i]of card.wires){const A=pos[a],B=pos[b];for(const id in pos){if(id===a||id===b)continue;const c=pos[id];if(c[0]>A[0]&&c[0]<B[0]){const t=(c[0]-A[0])/(B[0]-A[0]),y=A[1]+(B[1]-A[1])*t;if(Math.abs(y-c[1])<34)s+=900}}
  for(const[c,d,j]of card.wires){if(c===a||(c===a&&d===b))continue;if(col[c]===col[a]&&col[d]===col[b]){const y1=pos[a][1]-pos[c][1],y2=(pos[b][1]+port(b,card,i)[1])-(pos[d][1]+port(d,card,j)[1]);if(y1*y2<0)s+=250}}}return s};
 cols.forEach((c,i)=>c.forEach((id,j)=>pos[id]=[i*PX,((c.length-1)/2-j)*PY]));
 let best=cost(),seed=7;const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647;const ids=Object.keys(pos);
 for(let k=0;k<9000;k++){const T=400*(1-k/9000);const id=ids[Math.floor(rnd()*ids.length)],old=JSON.stringify(pos);if(rnd()<.4){const m=cols[col[id]];const o=m[Math.floor(rnd()*m.length)];[pos[id],pos[o]]=[pos[o],pos[id]]}else{pos[id]=[pos[id][0],Math.round((pos[id][1]+(rnd()-.5)*PY*1.5)/29)*29]}
  const bad=cols[col[id]].some(o=>o!==id&&Math.abs(pos[o][1]-pos[id][1])<PY)||Math.abs(pos[id][1])>150;const c=bad?1e9:cost();if(c<best||(!bad&&rnd()<Math.exp((best-c)/Math.max(T,1)))){best=c}else Object.assign(pos,JSON.parse(old))}
 const ys=Object.values(pos).map(p=>p[1]),mid=(Math.max(...ys)+Math.min(...ys))/2;for(const id in pos)pos[id][1]-=mid;return pos}
