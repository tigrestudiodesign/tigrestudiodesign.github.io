const $=s=>document.querySelector(s),D=document,NS='http://www.w3.org/2000/svg';
$('#tog').onclick=()=>{const e=D.documentElement,dark=e.dataset.theme==='dark';e.dataset.theme=dark?'light':'dark';try{localStorage.setItem('tigre-theme',e.dataset.theme)}catch(x){}};
// weave recipes: '#' = long thread (warp) on top
const W=[
 ['Plain','#FF5A1F',['#.','.#'],'Over one, under one. Nothing locks threads together more often, so it’s the firmest of the six.','Under the sit bones, and on the shock sleeve'],
 ['Twill','#58BFE6',['##..','#..#','..##','.##.'],'Over two, under two, one step across each row. The diagonal lets threads slide a little.','The middle of the saddle, and the battery cover'],
 ['Satin','#FFC83D',['.####','###.#','#.###','####.','##.##'],'Over four, under one. Long floats feel smooth, and they snag more easily.','The nose of the saddle'],
 ['Basket','#A78BD6',['##..','##..','..##','..##'],'Plain weave with threads in pairs. Softer in the hand, with bigger blocks to hold on to.','The grips'],
 ['Herringbone','#7FB069',['##..##..','#..#.##.','..##..##','.##.#..#'],'Twill that turns around. The zigzag stops the cloth twisting to one side.','The tool straps'],
 ['Honeycomb','#2D7BEF',['.#.....#','#.#...#.','##.#.#.#','###.#.##','##.#.#.#','#.#...#.','.#.....#','#.......'],'Long and short floats pull the cloth into small hollows.','Still looking for a job on this bike']];
const el=(n,a,p)=>{const e=D.createElementNS(NS,n);for(const k in a)e.setAttribute(k,a[k]);p&&p.append(e);return e};
const at=(d,r,c)=>d[r%d.length][c%d[0].length]==='#';
function stats(d){const R=d.length,C=d[0].length;let ch=0,mx=0;const run=(f,n)=>{for(let s=0;s<n;s++){let k=1;while(k<n&&f(s+k)===f(s))k++;mx=Math.max(mx,k)}};
 for(let c=0;c<C;c++)for(let r=0;r<R;r++)if(at(d,r,c)!==at(d,r+1,c))ch++;for(let r=0;r<R;r++)for(let c=0;c<C;c++)if(at(d,r,c)!==at(d,r,c+1))ch++;
 for(let c=0;c<C;c++)run(r=>at(d,r,c),R);for(let r=0;r<R;r++)run(c=>at(d,r,c),C);return[Math.round(ch/(2*R*C)*100),mx]}
function weave(i){const[n,col,d,t,j]=W[i],b=$('#big');b.replaceChildren();const S=52,w=42,m=(S-w)/2,X=13,Y=10;
 b.setAttribute('aria-label',n+' weave, drawn thread by thread');
 const df=el('defs',{},b);[['a',0,1],['b',1,0]].forEach(([id,x2,y2])=>{const g=el('linearGradient',{id,x1:0,y1:0,x2:y2,y2:x2},df);[[0,.34],[.28,0],[.72,0],[1,.38]].forEach(([o,k])=>el('stop',{offset:o,'stop-color':'#000','stop-opacity':k},g))});
 [['c',0],['d',1]].forEach(([id,v])=>{const g=el('linearGradient',{id,x1:0,y1:0,x2:v?0:1,y2:v?1:0},df);[[0,.3],[.3,0],[.7,0],[1,.3]].forEach(([o,k])=>el('stop',{offset:o,'stop-color':'#000','stop-opacity':k},g))});
 el('rect',{width:640,height:520,fill:'#1B1C20'},b);
 // each top float is one bar that runs until the thread dives under
 const bar=(x,y,W_,H,f,v)=>{el('rect',{x,y,width:W_,height:H,rx:13,fill:f},b);el('rect',{x,y,width:W_,height:H,rx:13,fill:v?'url(#c)':'url(#d)'},b);el('rect',{x,y,width:W_,height:H,rx:13,fill:v?'url(#a)':'url(#b)',opacity:.55},b)};
 for(let r=0;r<Y;r++)el('rect',{x:-10,y:r*S+m,width:700,height:w,fill:'#8d887c'},b);
 for(let c=0;c<X;c++)el('rect',{x:c*S+m-14,y:-10,width:w,height:560,fill:col,opacity:.25},b);
 for(let r=0;r<Y;r++)for(let c=0;c<X;c++)if(!at(d,r,c)&&(c===0||at(d,r,c+d[0].length*2-1))){let k=1;while(c+k<X&&!at(d,r,c+k))k++;bar(c*S-14-3,r*S+m,k*S+6,w,'#F2EEE6',false)}
 for(let c=0;c<X;c++)for(let r=0;r<Y;r++)if(at(d,r,c)&&(r===0||!at(d,r-1,c))){let k=1;while(r+k<Y&&at(d,r+k,c))k++;bar(c*S+m-14,r*S-3,w,k*S+6,col,true)}
 const g=$('#draft');g.replaceChildren();g.setAttribute('aria-label',n+' recipe grid');for(let r=0;r<8;r++)for(let c=0;c<8;c++)el('rect',{x:c*20+.5,y:r*20+.5,width:19,height:19,fill:at(d,r,c)?col:'#F2EEE6'},g);
 const[cr,fl]=stats(d);$('#wn').textContent=n;$('#wd').textContent=t;$('#wc').textContent=cr+' of every 100 possible';$('#wf').textContent=fl+(fl===1?' thread':' threads');$('#wj').textContent=j;
 [...$('#wp').children].forEach((x,k)=>x.setAttribute('aria-pressed',k===i))}
W.forEach((x,i)=>{const b=D.createElement('button');b.type='button';b.textContent=x[0];b.onclick=()=>weave(i);$('#wp').append(b)});weave(0);
// sink: one-line membrane estimate from the CAD study
function sag(){const kg=+$('#kg').value,T=+$('#ten').value,z=.125*kg*9.81/T,GAP=15,hit=z>=GAP,s=$('#sag');$('#kgo').textContent=kg+' kg';$('#teno').textContent=T+' N/mm';
 const K=3.6,cx=320,top=120,R=56*K,zz=Math.min(z,GAP)*K;s.replaceChildren();
 el('path',{d:`M${cx-R} ${top} C${cx-R*.5} ${top+zz*1.33} ${cx+R*.5} ${top+zz*1.33} ${cx+R} ${top}`,fill:'none',stroke:'#FF5A1F','stroke-width':11,'stroke-linecap':'round'},s);
 el('line',{x1:cx-R,y1:top,x2:cx+R,y2:top,stroke:'currentColor','stroke-width':1.5,'stroke-dasharray':'5 6',opacity:.5},s);
 const sy=top+GAP*K+11;el('path',{d:`M${cx-R} ${top+22} C${cx-R*.8} ${sy} ${cx-R*.7} ${sy} ${cx-R*.55} ${sy} H${cx+R*.55} C${cx+R*.7} ${sy} ${cx+R*.8} ${sy} ${cx+R} ${top+22}`,fill:'none',stroke:'#A78BD6','stroke-width':8},s);
 for(const x of[-R,R])el('circle',{cx:cx+x,cy:top+14,r:8*K,fill:'#3A3C44'},s);
 el('rect',{x:cx-150,y:sy+19*K,width:300,height:46,rx:12,fill:'#8e9199'},s);
 const t=(x,y,c,a)=>{const e=el('text',{x,y,'text-anchor':a||'middle',fill:'currentColor','font-size':19,'font-weight':600},s);e.textContent=c};
 t(cx,64,(hit?'about 15 mm or more':'about '+z.toFixed(0)+' mm'));t(cx,sy+32,'backup strap');t(cx,sy+19*K+30,'saddle clamp');
 $('#sagsay').textContent=hit?'Too far. The cover reaches the strap, so this rider needs a tighter weave.':z>11?'Close to the strap. A bump would touch it.':z<4?'Barely moves. It would feel like a plank.':'It sinks and still clears the strap.'}
$('#kg').oninput=$('#ten').oninput=sag;sag();
const C={hero:['Orange frame with blue and white weaves','Taller, “workshop”: orange tubes, bare steel, tan tyres.'],night:['Dark frame with yellow and grey weaves, black tyres','Noche, “night”: dark tubes and tyres, with yellow where your hands and feet go.'],colombia:['Yellow frame with blue and red weaves','Colombia: yellow, blue and red, for where its designer comes from.']};
$('#cp').onclick=e=>{const b=e.target.closest('button');if(!b)return;const k=b.dataset.i;$('#cw').src='img/'+k+'.webp';$('#cw').alt=C[k][0];$('#cc').textContent=C[k][1];[...$('#cp').children].forEach(x=>x.setAttribute('aria-pressed',x===b))};
