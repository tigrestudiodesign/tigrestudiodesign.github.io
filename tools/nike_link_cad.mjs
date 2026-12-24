// Beaverton to Taichung diorama: writes the Partdown files. All parts are drawn in world coordinates (mm, base top at z = 0).
import fs from 'fs';
const P='/home/claude/w/cad-687e/project/';fs.mkdirSync(P,{recursive:true});
for(const f of fs.readdirSync(P))if(/\.(part|asm)\.txt$/.test(f)||f==='design.json')fs.unlinkSync(P+f);
const O='#FF5A1F',B='#F2EEE6',K='#26272B',G='#8C8C8C',L='#58BFE6';
const n=v=>String(+(+v).toFixed(3));const pt=p=>`[${p.map(n).join(', ')}]`;
const place=(x,y,z)=>`place(origin: ${pt([x,y,z])}, z: [0, 0, 1], x: [1, 0, 0])`;
const MAT={paint:'material "Painted resin" (density: 0.0012 g/mm3)',clear:'material "Clear acrylic" (density: 0.00119 g/mm3)',ink:'material "UV ink" (density: 0.001 g/mm3)',steel:'material "Brushed steel" (density: 0.00785 g/mm3)',card:'material "Kraft card" (density: 0.0007 g/mm3)',paper:'material "Paper" (density: 0.0008 g/mm3)'};
let c=0,uses=[];
const ex=(s,z0,z1)=>{const i=c++;return `  sketch s${i} on xy(${n(z0)}) { a = ${s} }\n  e${i} = extrude(s${i}, ${n(z1-z0)})`};
const ey=(s,y0,y1)=>{const i=c++;return `  sketch s${i} on xz(${n(-y1)}) { a = ${s} }\n  e${i} = extrude(s${i}, ${n(y1-y0)})`};
const ex_=(s,x0,x1)=>{const i=c++;return `  sketch s${i} on yz(${n(x0)}) { a = ${s} }\n  e${i} = extrude(s${i}, ${n(x1-x0)})`};
const rc=(x0,y0,x1,y1,r=0)=>`rect(${n(x1-x0)}, ${n(y1-y0)}, center: ${pt([(x0+x1)/2,(y0+y1)/2])}${r?`, corner: ${r}`:''})`;
const ci=(x,y,d)=>`circle(d: ${n(d)}, center: ${pt([x,y])})`;
const poly=(p,r)=>`polygon([${p.map(pt).join(', ')}]${r?`, corner: ${r}`:''})`;
const st=(p,w)=>`stroke([${p.map(pt).join(', ')}], width: ${w})`;
const part=(id,name,mat,col,body,frames='')=>{fs.writeFileSync(P+id+'.part.txt',`partdown 2\npart "${name}" {\n  ${MAT[mat]}\n  color "${col}"\n${body.join('\n')}\n  frame foot = ${place(0,0,0)}\n${frames}}\n`)};
const use=(id,name,at=[0,0,0])=>uses.push(`  use ${name} = part("${id}.part")\n  joint ${name}_on = fixed(world, ${name}.foot, same_way: true, offset_a: ${place(...at)})`);
const add=(id,name,mat,col,body)=>{part(id,name,mat,col,body);use(id,id)};

// ---- table
const gx=[];for(let x=-280;x<=280;x+=40)gx.push(rc(x-.35,-125,x+.35,125));for(let y=-120;y<=120;y+=40)gx.push(rc(-300,y-.35,300,y+.35));
const grid=gx.join(' + ');
part('table','Table: dark board',"paint",K,[ex(rc(-320,-145,320,145,24),-16,0),`  soft = fillet(edges(e${c-1}.end, e${c-1}.sides), 2)`,`  sketch lines on xy(0) { a = ${grid} }\n  grooves = cut(lines, depth: 0.4)`]);use('table','table');
add('grid','Table: grid lines','ink','#4A4B51',[ex(grid,-.4,0)]);
const T=(s,x,y,h,f='bold')=>`text("${s}", height: ${h}, font: ${f}, at: ${pt([x,y])}, align: center)`;
add('words','Table: words','ink',B,[ex([T('BEAVERTON',-218,-76,13),T('TAICHUNG',218,-76,13)].join(' + '),0,.12)]);
add('words_out','Table: DESIGN INTENT','ink',O,[ex(T('DESIGN INTENT',40,-49,9)+' + '+st([[96,-44.5],[118,-44.5]],1.8)+' + '+st([[112,-38.5],[118,-44.5],[112,-50.5]],1.8),0,.12)]);
add('words_back','Table: FIXES','ink','#C9C6BF',[ex(T('FIXES',-72,-49,9)+' + '+st([[-96,-44.5],[-118,-44.5]],1.8)+' + '+st([[-112,-38.5],[-118,-44.5],[-112,-50.5]],1.8),0,.12)]);

// ---- studio (left)
const wallL=[[-50,8],[120,8],[120,96],[62,96],[-50,30]];
add('studio','Design studio: walls','paint',B,[ex(rc(-304,-50,-132,128,10),0,8),ey(`${rc(-304,8,-132,96,6)} - ${rc(-218,46,-146,84,8)}`,120,128),ex_(poly(wallL,8),-304,-296)]);
add('studio_glass','Design studio: window','clear','#BFE4F2',[ey(rc(-218,46,-146,84,8),122.5,125.5)]);
const sw=[];[0,1,2].forEach(i=>[0,1].forEach(j=>sw.push([-282+i*19,58+j*19])));
part('swatch_a','Swatches: orange','paint',O,[0,3].map(i=>ey(rc(sw[i][0],sw[i][1],sw[i][0]+15,sw[i][1]+15,3),118.6,120)));use('swatch_a','swatch_a');
part('swatch_b','Swatches: grey','paint',G,[1,4].map(i=>ey(rc(sw[i][0],sw[i][1],sw[i][0]+15,sw[i][1]+15,3),118.6,120)));use('swatch_b','swatch_b');
part('swatch_c','Swatches: blue','paint',L,[2,5].map(i=>ey(rc(sw[i][0],sw[i][1],sw[i][0]+15,sw[i][1]+15,3),118.6,120)));use('swatch_c','swatch_c');
// drafting table, tilted 24 degrees toward the front; board plane origin at the board's middle
const a=24*Math.PI/180,bo=[-232,52,46];const pl=h=>`place(origin: ${pt([bo[0],bo[1]-Math.sin(a)*h,bo[2]+Math.cos(a)*h])}, z: [0, ${n(-Math.sin(a))}, ${n(Math.cos(a))}], x: [1, 0, 0])`;
const onb=(s,h0,h1)=>{const i=c++;return `  sketch s${i} on ${pl(h0)} { a = ${s} }\n  e${i} = extrude(s${i}, ${n(h1-h0)})`};
const under=y=>bo[2]+(y-bo[1])*Math.tan(a); // board underside height at depth y
const leg=poly([[bo[1]-22,8],[bo[1]-16,8],[bo[1]-13,under(bo[1]-13)],[bo[1]-19,under(bo[1]-19)]]),leg2=poly([[bo[1]+16,8],[bo[1]+22,8],[bo[1]+20,under(bo[1]+20)],[bo[1]+14,under(bo[1]+14)]]);
add('desk','Drafting table','paint',K,[onb(rc(-47,-32,47,32,5),0,3),ex_(leg,-270,-265),ex_(leg2,-270,-265),ex_(leg,-199,-194),ex_(leg2,-199,-194),ex_(rc(bo[1]-19,18,bo[1]+21,21),-269,-266),ex_(rc(bo[1]-19,18,bo[1]+21,21),-198,-195)]);
add('sheet','Drawing sheet','paper','#FFFFFF',[onb(rc(-39,-25,39,25,2),3,3.4)]);
const sole=(k=1,dx=0,dy=0)=>`spline([${[[-25,0],[-21,7],[-10,7.2],[2,6.4],[14,9.6],[23,7],[27,0],[23,-7],[12,-9],[0,-7.4],[-12,-7.6],[-21,-6.6]].map(p=>pt([p[0]*k+dx,p[1]*k+dy])).join(', ')}])`;
add('sheet_ink','Drawing: sole outline','ink',O,[onb(`(${sole(1.12,-1,5)} - ${sole(1.02,-1,5)})`+' + '+st([[-29,-13],[29,-13]],.8)+' + '+st([[-29,-16],[-29,-10]],.8)+' + '+st([[29,-16],[29,-10]],.8)+' + '+rc(12,-22,34,-18.5,.5),3.4,3.52)]);
add('stool','Stool','paint',O,[ex(ci(-226,2,24),32,37),ex(ci(-226,2,4),11,32),ex(ci(-226,2,20),8,11)]);
// lamp
part('lamp','Desk lamp','paint',O,[ex(ci(-160,40,20),8,11),`  arm = tube(along: [[-160, 40, 11], [-160, 40, 78], [-179, 46, 90]], d: 3, bend: 8)`,`  sketch cone on place(origin: [-181, 46.5, 72], z: [0, 1, 0], x: [1, 0, 0]) { a = polygon([[0, 0], [15, 0], [5, -19], [0, -19]]) }\n  shade = revolve(cone, axis: y)`]);use('lamp','lamp');
add('bulb','Lamp light','paint','#FFE9A8',[ex(ci(-181,46.5,22),70,72)]);
// rolled drawings
add('bin','Roll bin','paint',G,[ex(`${ci(-156,102,26)} - ${ci(-156,102,22)}`,8,34),ex(ci(-156,102,26),8,10)]);
add('rolls','Rolled drawings','paper','#FFFFFF',[[-160,106,58],[-151,104,50],[-158,96,54]].map(([x,y,z])=>ex(`${ci(x,y,8)} - ${ci(x,y,5.4)}`,10,z)));
// generic shoe last on a post
add('last','Shoe last on a post','paint','#FFC83D',[ey(poly([[-23,0],[-25,9],[-20,20],[-20,33],[-6,33],[-3,21],[12,14],[27,9],[29,0]],4),-8,8)]);
{const f=P+'last.part.txt';let s=fs.readFileSync(f,'utf8');const e='e'+(c-1);s=s.replace('  frame foot',`  soft = fillet(edges(${e}.end, ${e}.sides), 3)\n  soft2 = fillet(edges(${e}.start, ${e}.sides), 3)\n  frame foot`);fs.writeFileSync(f,s);uses.pop();use('last','last',[-264,-22,29.5])}
add('last_post','Last post','steel','#B9BBC0',[ex(ci(-272,-22,18),8,10.5),ex(ci(-272,-22,4),10.5,29.5)]);

// ---- factory (right)
const X0=132,X1=304,W=(X1-X0)/3,saw=[];for(let i=0;i<3;i++)saw.push([X0+W*i,i?96:96],[X0+W*i,126]);
const top=[];for(let i=0;i<3;i++){top.push([X0+W*i+(i?0:0),126]);top.push([X0+W*(i+1),96])}
const prof=(z)=>poly([[X0,z],...top.filter((p,i)=>i<5),[X1,96],[X1,z]],1.6);
add('factory','Shoe factory: walls','paint',O,[ex(rc(132,-50,304,128,10),0,8),ey(`${rc(132,8,304,92,3)} - ${rc(150,48,196,80,8)}`,120,128),ex_(poly([[-50,8],[120,8],[120,92],[62,92],[-50,30]],6),296,304),ex(ci(140,44,8),8,92)]);
add('roof','Saw-tooth roof','paint',O,[ey(prof(92),36,128)]);
add('roof_glass','Roof lights','clear','#FFE3B8',[0,1,2].map(i=>ex_(rc(42,101,122,121,3),X0+W*i-1.4,X0+W*i)));
add('fac_glass','Factory window','clear','#FFE3B8',[ey(rc(150,48,196,80,8),122.5,125.5)]);
// generic press
add('press','Press: frame','paint',B,[ex(rc(216,54,272,104,5),8,24),ex(rc(216,54,272,104,5),66,80),ex(rc(224,62,264,96,3),44,49)]);
add('press_steel','Press: columns and ram','steel','#B9BBC0',[...[[222,60],[266,60],[222,98],[266,98]].map(([x,y])=>ex(ci(x,y,6),24,66)),ex(ci(244,79,16),49,66),ex(rc(228,66,260,92,2),24,28)]);
add('press_sole','Sole in the press','paint',L,[ex(sole(.5,244,79),28,32)]);
// conveyor
add('conveyor','Conveyor','paint',K,[ey(`slot(from: [162, 22], to: [282, 22], width: 10)`,-6,26),...[172,272].flatMap(x=>[ex(rc(x-3,-4,x+3,0),8,17.4),ex(rc(x-3,20,x+3,24),8,17.4)])]);
add('rollers','Conveyor rollers','steel','#B9BBC0',[...Array(7)].flatMap((_,i)=>[ey(ci(162+i*20,22,6),-7.2,-6),ey(ci(162+i*20,22,6),26,27.2)]));
part('sole','Shoe sole, generic','paint',B,[ex(sole(.52),0,5)]);[180,216,252].forEach((x,i)=>use('sole','sole_'+i,[x,10,27]));
part('carton','Carton','card','#C99A62',[ex(rc(-13,-10,13,10,1.5),0,15)]);part('carton_lid','Carton lid','card','#DDB27B',[ex(rc(-13.8,-10.8,13.8,10.8,1.5),15,18.6)]);
[[276,-32,8],[244,-32,8],[260,-32,26.6]].forEach((p,i)=>{use('carton','carton_'+i,p);use('carton_lid','carton_lid_'+i,p)});
// two pegs people
part('person_a','Peg person, studio','paint',O,[`  sketch h on xz { a = path([0, 0], line([7, 0]), line([4.6, 22]), arc([0, 26], radius: 4.8, way: ccw)) }\n  body = revolve(h, axis: y)`]);
part('person_b','Peg person, factory','paint',B,[`  sketch h on xz { a = path([0, 0], line([7, 0]), line([4.6, 22]), arc([0, 26], radius: 4.8, way: ccw)) }\n  body = revolve(h, axis: y)`]);
part('head','Peg head','paint','#C98F62',[`  sketch h on xz { a = path([0, 0], arc([0, 11], radius: 5.5, way: ccw)) }\n  body = revolve(h, axis: y)`]);
use('person_a','person_a',[-184,-8,8]);use('head','head_a',[-184,-8,33.9]);use('person_b','person_b',[176,-34,8]);use('head','head_b',[176,-34,33.9]);

// ---- lanes
const HC=126;const lanes=[];
const lane=(id,name,col,mk,mkcol,y,h,marks)=>{const R=(HC*HC+h*h)/(2*h),zc=h-R;const band=(r0,r1)=>`(circle(r: ${n(R+r1)}, center: ${pt([0,zc])}) - circle(r: ${n(R+r0)}, center: ${pt([0,zc])})) & ${rc(-160,0,160,120)}`;
 const f=`  frame hub = place(origin: ${pt([0,y,zc])}, z: [0, 1, 0], x: [1, 0, 0])\n`;
 part(id,name,'paint',col,[ey(band(-4,0),y-15,y+15),ey(band(-4,2.2),y-15,y-12.6),ey(band(-4,2.2),y+12.6,y+15)],f);use(id,id);
 const i=c++;part(id+'_marks',mk,'ink',mkcol,[`  sketch m on xy(${n(h+6)}) { a = ${marks(y)} }\n  tall = extrude(m, ${n(h+30)}, down: true)`,`  sketch o on xz(${n(-(y-20))}) { a = ${rc(-200,-80,200,150)} - ((circle(r: ${n(R+.5)}, center: ${pt([0,zc])}) - circle(r: ${n(R)}, center: ${pt([0,zc])})) & ${rc(-160,1,160,120)}) }\n  rest = cut(o, depth: 40)`]);use(id+'_marks',id+'_marks');return R};
const R1=lane('lane_out','Lane out: design intent',O,'Lane out: arrows',B,70,48,y=>[...Array(9)].map((_,i)=>{const x=-104+i*26;return st([[x-3,y+6],[x+3,y],[x-3,y-6]],2.6)}).join(' + '));
const R2=lane('lane_back','Lane back: fixes','#5B5D64','Lane back: dashes','#D9D6CE',10,30,y=>[...Array(12)].map((_,i)=>rc(-114+i*19.8,y-1.6,-104+i*19.8,y+1.6,1.4)).join(' + '));
const cart=(id,R,col,name)=>{const zw=Math.sqrt((R+4.05)**2-81);const f=`  frame hub = place(origin: [0, 0, 0], z: [0, 1, 0], x: [1, 0, 0])\n`;
 part(id,name,'paint',col,[ey(rc(-14,zw-1.5,14,zw+5,1.4),-7.5,7.5),ex(rc(-17,-11,17,11,3),zw+5,zw+8)],f);
 part(id+'_wheels',name+': wheels','paint','#141416',[-9,9].flatMap(x=>[ey(ci(x,zw,8),-10.7,-7.5),ey(ci(x,zw,8),7.5,10.7)]));return zw+8};
const z1=cart('cart_out',R1,B,'Cart with drawings'),z2=cart('cart_back',R2,O,'Cart with a sample');
part('load_sheets','Drawings on the cart','paper','#FFFFFF',[ex(rc(-15,-9.5,15,9.5,1),0,3)]);
part('load_ink','Drawing on the cart: outline','ink',O,[ex(`${sole(.48)} - ${sole(.36)}`,3,3.12)]);
part('load_sample','Sample sole on the cart','paint',B,[ex(sole(.6),0,6)]);
part('load_flag','Correction flag on the cart','paint',L,[ex(ci(-9,0,1.8),6,24),ey(poly([[-9,24],[-9,14],[8,14],[8,24]],2),-.8,.8)]);
let A=`partdown 2\nassembly "Beaverton to Taichung" {\n  param out_at: angle = 15 deg in -31..31 "Drawings cart, along its lane"\n  param back_at: angle = -7 deg in -21..21 "Sample cart, along its lane"\n`;
// ---- four blocks
part('block','Platform block','paint',B,[ex(rc(-28,-28,28,28,11),0,18),`  soft = fillet(edges(e${c-1}.end, e${c-1}.sides), 2)`]);
const bx=[-111,-37,37,111];bx.forEach((x,i)=>use('block','block_'+(i+1),[x,-98,0]));
const V=[];for(let i=0;i<6;i++)for(let j=0;j<6;j++){const x=-17.5+i*7,y=-16+j*6.4;V.push(st([[x-2.5,y+2.4],[x,y-1.4],[x+2.5,y+2.4]],2))}
part('knit','Block 1: knit stitches','paint',O,[ex(rc(-23,-23,23,23,8),18,20.5),ex(V.join(' + '),20.5,22.5)]);use('knit','knit',[bx[0],-98,0]);
part('tubes','Block 2: air tubes','clear','#9ADCF5',[ex([...Array(5)].map((_,i)=>`slot(from: [${n(-18+i*9)}, -17], to: [${n(-18+i*9)}, 17], width: 8)`).join(' + '),18,26),`  soft = fillet(edges(e${c-1}.end, e${c-1}.sides), 3.8)`]);use('tubes','tubes',[bx[1],-98,0]);
part('foam','Block 3: foam beads','paint','#FFC83D',[ex(rc(-23,-23,23,23,8),18,20.5),ex(`repeat(circle(d: 5.8), at: spread(rect(42, 42, corner: 6), step: 6.4, stagger: true, margin: 2.9))`,20.5,23.4),`  soft = fillet(edges(e${c-1}.end, e${c-1}.sides), 2.6)`]);use('foam','foam',[bx[2],-98,0]);
part('capsule','Block 4: air capsule','clear','#DDF1F8',[ex(rc(-22,-17,22,17,12),18.6,29),`  soft = fillet(edges(e${c-1}.end), 5)`]);use('capsule','capsule',[bx[3],-98,0]);
part('capsule_base','Block 4: colour under the capsule','paint',O,[ex(rc(-22,-17,22,17,12),18,18.6)]);use('capsule_base','capsule_base',[bx[3],-98,0]);
A+=uses.join('\n')+'\n';
for(const[id,ln,y,p,lim,z,loads]of[['cart_out','lane_out',70,'out_at',31,z1,['load_sheets','load_ink']],['cart_back','lane_back',10,'back_at',21,z2,['load_sample','load_flag']]]){
 A+=`  use ${id} = part("${id}.part")\n  use ${id}_wheels = part("${id}_wheels.part")\n  joint ${id}_run = revolute(${ln}.hub, ${id}.hub, same_way: true, at: ${p}, limit: ${-lim}..${lim} deg)\n  joint ${id}_wheels_on = fixed(${id}.foot, ${id}_wheels.foot, same_way: true)\n`;
 for(const l of loads)A+=`  use ${l} = part("${l}.part")\n  joint ${l}_on = fixed(${id}.foot, ${l}.foot, same_way: true, offset_a: ${place(0,0,z)})\n`}
A+='}\n';fs.writeFileSync(P+'main.asm.txt',A);
fs.writeFileSync(P+'design.json',JSON.stringify({v:1,createdOnFiles:{v:1,at:'2026-12-24T00:00:00Z'},title:'🟧 A · PORTFOLIO · Beaverton to Taichung',units:'metric',couldInjure:false,hideNote:true,suggest:[{title:'Try it',about:'Run both carts along their lanes'}]},null,1));
