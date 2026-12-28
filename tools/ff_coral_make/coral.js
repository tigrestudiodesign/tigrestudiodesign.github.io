const TAU=Math.PI*2;
function rnd(seed){var s=seed>>>0;return function(){s=(s+0x6D2B79F5)>>>0;var t=s;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return((t^t>>>14)>>>0)/4294967296}}
const src=require('fs').readFileSync(process.argv[2],'utf8');
// extract init and step bodies of coral verbatim
const a=src.indexOf("init:function(S){S.r=rnd(S.seed?11:4)");
const b=src.indexOf("draw:function(S,c,w,h){var s=h*.47/112");
const body=src.slice(a,b).trim().replace(/,$/,'');
const coral=eval('({'+body+'})');
const out={};
for(const seed of [0,1]){const S={seed,width:8.5};coral.init(S);let it=0;while(coral.step(S)&&it<20000)it++;out[seed?'free':'circle']={x:S.x,y:S.y,steps:it,len:S.len,L0:S.L0};}
require('fs').writeFileSync('coral.json',JSON.stringify(out));
console.log(Object.entries(out).map(([k,v])=>k+' pts '+v.x.length+' steps '+v.steps).join('\n'));
