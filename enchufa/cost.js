// Planning estimate per kit at 1,000 kits. Rates are my assumptions, not quotes. Same rates for V1 and V2.
const R={ply:12,maple:62,laserMin:.35,cncMin:.65,labourMin:.25,uv:.0022};
export const v1=[
['60 maple tiles, 14 mm',(60*.072*.072*1.35*R.maple)+60*1.1*R.cncMin+60*.8*R.labourMin,'60 tiles, 1.1 min of router time each, sanding and oil'],
['180 sockets with magnets',180*(.07+.05)+180*.12*R.labourMin,'moulded socket, magnet, cap, pressed by hand'],
['24 cords with steel tips',24*(2*.55+.18)+24*.7*R.labourMin,'two turned steel plugs each'],
['6 aluminium dials',6*1.4,'turned and knurled'],
['Felt mat, cards, box, tray, rulebook',4.2+84*.032+5.4+.9,'600 x 400 mat, 84 cards, 300 x 300 x 72 box'],
['Assembly and checking',15*R.labourMin,'']];
const cut=(24*3*.216+24*2.1*2*.047)/1; // metres of laser cut
export const v2=[
['24 birch tiles, three layers',24*3*.06*.048*1.35*R.ply+cut/.02/60*R.laserMin+24*.45*R.labourMin+24*.0029*R.uv*1000*.5,`${cut.toFixed(0)} m of laser cut, glue, sand, oil, print`],
['5 number wheels and pins',5*.35,'cut from the same sheet'],
['18 moulded cords',18*.42,'one shot, one material each'],
['24 cards, box, tray, rulebook',24*.04+2.9+.6,'219 x 187 x 68 box, no mat'],
['Assembly and checking',7*R.labourMin,'']];
export const sum=a=>a.reduce((s,r)=>s+r[1],0);
export const fixed=[['Cord moulds, four shapes',7000],['Samples and lab tests',3000],['Playtests and rules',1000],['Video and photos',2500],['Launch and ads',3500]];
export const freight=1.9,ship=9.5; // sea freight and duty a kit; packing and US postage a kit
const f=fixed.reduce((s,r)=>s+r[1],0);
export const plan=(p,n,c)=>{const g=p*n,fee=.08*g+.3*n;return{gross:g,fee,make:(c+freight)*n,ship:ship*n,fixed:f,left:g-fee-(c+freight+ship)*n-f}};
export const F=f;
