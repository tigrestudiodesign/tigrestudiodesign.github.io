/* NODE KIT configurator. The bike is rebuilt in code from the same numbers as the Blender model (metres, Z up). */
import * as THREE from 'three';
import {OrbitControls} from '../textile-park/vendor/OrbitControls.js';
import {RoomEnvironment} from '../node-lab/vendor/RoomEnvironment.js';
const D=document,W=window,$=id=>D.getElementById(id);
const RM=matchMedia('(prefers-reduced-motion: reduce)').matches;
const V=(x,y,z)=>new THREE.Vector3(x,y,z);

/* ---------- data ---------- */
const STYLES={
 cromo:{code:'V01',name:'Cromo lug',sub:'Thin 4130 steel, cast lugs, silver brazed. The Node Lab winner per gram.',peak:55,tube:{TT:.0286,DT:.0318,ST:.0286,HT:.034,CS:.02,SS:.015,FK:.026},rho:7850,wall:.0009,joint:'lug'},
 fillet:{code:'V02',name:'Fillet fat',sub:'Oversize steel, hand-built bronze fillets sanded smooth. No lugs, all curves.',peak:51,tube:{TT:.0318,DT:.038,ST:.0318,HT:.038,CS:.022,SS:.017,FK:.028},rho:7850,wall:.0009,joint:'fillet'},
 gusset:{code:'V03',name:'Alu gusset',sub:'Fat 7005 aluminium, TIG welds and laser-cut gussets with lightening holes.',peak:40,tube:{TT:.038,DT:.044,ST:.0349,HT:.044,CS:.024,SS:.018,FK:.03},rho:2700,wall:.0014,joint:'gusset'},
 bamboo:{code:'V06',name:'Bamboo hemp',sub:'Bamboo culms joined with hand-wound hemp tow in bio-epoxy.',peak:56,tube:{TT:.036,DT:.04,ST:.034,HT:.042,CS:.024,SS:.02,FK:.028},rho:700,wall:.005,joint:'wrap'},
 carbon:{code:'V09',name:'Carbon mono',sub:'Bladder-moulded carbon with flared, seamless junctions. The lightest.',peak:65,tube:{TT:.038,DT:.048,ST:.034,HT:.046,CS:.024,SS:.017,FK:.03},rho:1550,wall:.0014,joint:'flare'}};
const PARTS=[['frame','Frame'],['joint','Joints / lugs'],['clip','Clip shoes'],['latch','Latch tabs'],['wall','Tyre walls'],['touch','Saddle + grips'],['acc','Your accessories']];
const PAL={frame:['#E8E1D3','#0B0B0C','#FF3D00','#2D7BEF','#3E5A44','#F2C14E','#C9CBCE','#E2A99B'],joint:['#2A2B2E','#E8E1D3','#C9CBCE','#B87333','#FF3D00','#F2C14E'],clip:['#F2C14E','#FF3D00','#2D7BEF','#0B0B0C','#9AD3A8','#E8E1D3'],latch:['#FF3D00','#C6EE3A','#FF4FD8','#0B0B0C','#2D7BEF'],
 wall:['#1A1A1A','#B98B5A','#E8E1D3'],touch:['#3B2A20','#B98B5A','#0B0B0C','#E8E1D3','#FF3D00'],acc:['#2D7BEF','#9AD3A8','#FF9C7A','#F2C14E','#E8E1D3','#0B0B0C']};
const WAYS={'Bone · Hot':{frame:'#E8E1D3',joint:'#2A2B2E',clip:'#F2C14E',latch:'#FF3D00',wall:'#B98B5A',touch:'#3B2A20',acc:'#2D7BEF'},
 'Night shift':{frame:'#0B0B0C',joint:'#0B0B0C',clip:'#FF3D00',latch:'#C6EE3A',wall:'#1A1A1A',touch:'#0B0B0C',acc:'#FF3D00'},
 'Glacier':{frame:'#E6EBED',joint:'#C9CBCE',clip:'#2D7BEF',latch:'#FF3D00',wall:'#E8E1D3',touch:'#E8E1D3',acc:'#9AD3A8'},
 'Mango':{frame:'#F2C14E',joint:'#0B0B0C',clip:'#0B0B0C',latch:'#FF4FD8',wall:'#1A1A1A',touch:'#0B0B0C',acc:'#FF9C7A'},
 'Moss':{frame:'#3E5A44',joint:'#B87333',clip:'#E8E1D3',latch:'#FF3D00',wall:'#B98B5A',touch:'#B98B5A',acc:'#F2C14E'},
 'Tigre':{frame:'#FF3D00',joint:'#0B0B0C',clip:'#F2C14E',latch:'#0B0B0C',wall:'#1A1A1A',touch:'#0B0B0C',acc:'#E8E1D3'}};
const KIT=[['bottle','Your bottle','Cradle + 2 silicone straps · down tube',1,60],['pod','Snack pod','Zip pod · top tube',.5,140],['basket','Your basket','Bracket + clamp bar · head tube',6,900],['rack','Rear rack + your box','Beam + legs · seat cluster',10,650]];
const RIDES={school:['bottle','pod','basket'],trail:['bottle','pod'],market:['basket','rack'],all:['bottle','pod','basket','rack'],bare:[]};
let S={style:'cromo',col:{...WAYS['Bone · Hot']},kit:['bottle','pod','basket','rack'],name:'MY NODE KIT',ink:'#0B0B0C'};
try{const h=location.hash.slice(1);if(h.startsWith('b='))S={...S,...JSON.parse(decodeURIComponent(escape(atob(h.slice(2)))))}}catch(e){}

/* ---------- geometry (from nodekit.py) ---------- */
const WR=.34,BB=V(0,0,.27),RA=V(-.415,0,WR),FA=V(.6,0,WR),STA=73.5*Math.PI/180,HA=72*Math.PI/180;
const SC=BB.clone().add(V(-Math.cos(STA),0,Math.sin(STA)).multiplyScalar(.545));
const HTT=V(.38,0,.84),HTB=HTT.clone().add(V(Math.cos(HA),0,-Math.sin(HA)).multiplyScalar(.15)),CSY=.066;
const nrm=v=>v.clone().normalize(),lerp=(a,b,t)=>a.clone().lerp(b,t);
const ttA=nrm(HTT.clone().sub(SC)),dtA=nrm(HTB.clone().sub(BB)),htA=nrm(HTT.clone().sub(HTB));

/* ---------- renderer ---------- */
const stage=$('stage'),cv=$('cv');
const r=new THREE.WebGLRenderer({canvas:cv,antialias:true,alpha:true,preserveDrawingBuffer:true});
r.setPixelRatio(Math.min(devicePixelRatio,2));r.outputColorSpace=THREE.SRGBColorSpace;r.toneMapping=THREE.ACESFilmicToneMapping;r.toneMappingExposure=1;r.shadowMap.enabled=true;r.shadowMap.type=THREE.PCFShadowMap;
const scene=new THREE.Scene();const pmrem=new THREE.PMREMGenerator(r);const ROOM_ENV=pmrem.fromScene(new RoomEnvironment(),.04).texture;
/* STUDIO light (Dec 29): a dim studio with one big softbox on the key side, a strip behind on the rim side, a top card and a small fill card,
   so the gloss tubes carry a long softbox highlight with a lit side and a dark side instead of a uniform room. It turns with the camera
   (placeStudio), so the light holds while the bike spins. Golden hour and Night ride keep the room environment and their own suns. */
const STUDIO_ENV=(()=>{const e=new THREE.Scene(),em=(c,i)=>new THREE.MeshBasicMaterial({color:new THREE.Color(c).multiplyScalar(i),side:THREE.DoubleSide});
 e.add(new THREE.Mesh(new THREE.SphereGeometry(10,32,16),new THREE.MeshBasicMaterial({color:0x36342f,side:THREE.BackSide})));
 const fl=new THREE.Mesh(new THREE.PlaneGeometry(20,20),em(0x2e2c29,1));fl.rotation.x=-Math.PI/2;fl.position.y=-1.6;e.add(fl);
 const card=(w,h,x,y,z,c,i)=>{const m=new THREE.Mesh(new THREE.PlaneGeometry(w,h),em(c,i));m.position.set(x,y,z);m.lookAt(0,0,0);e.add(m)};
 card(6.5,3.2,-5.4,3.4,3.0,0xfff3e6,6.5);  /* key softbox: left of camera, high, long so tubes catch a long highlight */
 card(1.0,6.0,4.6,1.8,-4.8,0xffffff,3.6);  /* rim strip, behind right */
 card(9.0,1.2,-1.0,3.6,8.5,0xfff6ec,7.0);  /* long strip just above and behind the camera: the line of light along every gloss tube */
 card(7.0,1.0,0,7.0,-4.5,0xffffff,4.0);   /* high strip beyond the bike: the edge on top of the tubes */
 card(3.2,2.6,6.0,.8,3.4,0xe8eeff,.45);    /* small fill card, right of camera */
 return pmrem.fromScene(e,.03).texture})();
scene.environment=STUDIO_ENV;
const cam=new THREE.PerspectiveCamera(32,1,.05,40);
const ctl=new OrbitControls(cam,cv);ctl.enableDamping=true;ctl.dampingFactor=.08;ctl.enablePan=false;ctl.minDistance=.6;ctl.maxDistance=6;ctl.maxPolarAngle=Math.PI*.52;ctl.target.set(.08,.5,0);
const sun=new THREE.DirectionalLight(0xffffff,1.6);sun.position.set(2.5,4,2.5);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);Object.assign(sun.shadow.camera,{left:-1.6,right:1.6,top:1.6,bottom:-1.6,near:.5,far:12});scene.add(sun);
scene.add(new THREE.HemisphereLight(0xffffff,0x444036,.45));
const ground=new THREE.Mesh(new THREE.PlaneGeometry(12,12),new THREE.ShadowMaterial({opacity:.22}));ground.rotation.x=-Math.PI/2;ground.receiveShadow=true;scene.add(ground);
/* floor, lit like a product shot: the cast shadow fades out around the bike (no long tail across the copy), a soft contact shadow sits under the bike and each tyre, and a thin rim from behind separates the dark tyres from a dark stage */
ground.material.onBeforeCompile=sh=>{sh.vertexShader='varying vec2 vGP;\n'+sh.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n\tvGP=position.xy;');
 sh.fragmentShader='varying vec2 vGP;\n'+sh.fragmentShader.replace('gl_FragColor = vec4( color, opacity * ( 1.0 - getShadowMask() ) );','float fd=length(vec2((vGP.x-.09)/1.15,vGP.y/.6));\n\tgl_FragColor = vec4( color, opacity * ( 1.0 - getShadowMask() ) * ( 1.0 - smoothstep( .78, 1.2, fd ) ) );')};
const blobTex=(()=>{const c=D.createElement('canvas');c.width=c.height=128;const g=c.getContext('2d'),gr=g.createRadialGradient(64,64,0,64,64,64);gr.addColorStop(0,'rgba(0,0,0,1)');gr.addColorStop(.45,'rgba(0,0,0,.55)');gr.addColorStop(1,'rgba(0,0,0,0)');g.fillStyle=gr;g.fillRect(0,0,128,128);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;return t})();
const blob=(x,z,w,d)=>{const m=new THREE.Mesh(new THREE.PlaneGeometry(w,d),new THREE.MeshBasicMaterial({map:blobTex,transparent:true,depthWrite:false,toneMapped:false,opacity:.3}));m.rotation.x=-Math.PI/2;m.position.set(x,.0015,z);m.renderOrder=1;scene.add(m);return m};
const floorBody=blob(.09,0,2.1,.62),floorTyres=[blob(-.415,0,.3,.085),blob(.6,0,.3,.085)];
const rim=new THREE.DirectionalLight(0xffffff,.9);rim.position.set(-2.2,1.7,-2.8);scene.add(rim);
sun.position.set(.5,5,1.3);
/* STUDIO: key from the left of the camera and above, weak fill from the right, rim from behind, all placed relative to the camera every frame */
const sfill=new THREE.DirectionalLight(0xe8eeff,.3);scene.add(sfill);const sTgt=new THREE.Object3D();sTgt.position.set(.09,.45,0);scene.add(sTgt);const oTgt=sun.target;sun.target=sTgt;sfill.target=sTgt;rim.target=sTgt;
const _sr=new THREE.Vector3(),_su=new THREE.Vector3(0,1,0),_sb=new THREE.Vector3(),_sp=new THREE.Vector3();
const SLP=[[sun,-1.6,2.4,1.4,3.4],[sfill,1.6,.35,.9,4],[rim,1.0,1.05,-1.9,4]];
let studioOn=true;const placeStudio=()=>{if(!studioOn)return;_sb.copy(cam.position).sub(sTgt.position);_sb.y=0;if(_sb.lengthSq()<1e-9)_sb.set(0,0,1);_sb.normalize();_sr.crossVectors(_su,_sb).normalize();
 SLP.forEach(([l,a,b,c,d])=>{_sp.set(0,0,0).addScaledVector(_sr,a).addScaledVector(_su,b).addScaledVector(_sb,c).normalize().multiplyScalar(d);l.position.copy(sTgt.position).add(_sp)});scene.environmentRotation.y=Math.atan2(_sb.x,_sb.z)};
const root=new THREE.Group();root.rotation.x=-Math.PI/2;scene.add(root);  /* Z-up model into Y-up scene */

/* ---------- materials ---------- */
const canvasTex=(w,h,draw)=>{const c=D.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'),w,h);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.wrapS=t.wrapT=THREE.RepeatWrapping;t.anisotropy=8;return t};
const bambooTex=canvasTex(256,1024,(g,w,h)=>{g.fillStyle='#fff';g.fillRect(0,0,w,h);for(let i=0;i<60;i++){g.fillStyle=`rgba(120,90,40,${.04+Math.random()*.06})`;g.fillRect(Math.random()*w,0,1+Math.random()*3,h)}for(let y=180;y<h;y+=300){const gr=g.createLinearGradient(0,y-10,0,y+10);gr.addColorStop(0,'rgba(90,60,20,0)');gr.addColorStop(.5,'rgba(90,60,20,.55)');gr.addColorStop(1,'rgba(90,60,20,0)');g.fillStyle=gr;g.fillRect(0,y-10,w,20)}});
const weaveTex=canvasTex(128,128,(g,w,h)=>{g.fillStyle='#fff';g.fillRect(0,0,w,h);for(let y=0;y<8;y++)for(let x=0;x<8;x++){g.fillStyle=(x+y)%2?'#d6d6d6':'#ffffff';g.fillRect(x*16,y*16,16,16);g.fillStyle='rgba(0,0,0,.08)';g.fillRect(x*16,y*16+((x+y)%2?0:14),16,2)}});weaveTex.repeat.set(3,14);
const hempTex=canvasTex(128,512,(g,w,h)=>{g.fillStyle='#fff';g.fillRect(0,0,w,h);g.strokeStyle='rgba(80,60,30,.35)';g.lineWidth=2;for(let y=-200;y<h+200;y+=6){g.beginPath();g.moveTo(0,y);g.lineTo(w,y+60);g.stroke()}});
const M={};
const mk=(k,o)=>M[k]=new THREE.MeshPhysicalMaterial({roughness:.45,metalness:0,clearcoat:0,...o});
/* finish per part from the page's CMF table (60 deg GU design targets): frame and lugs painted under an 85 GU clear, clip shoe 15 GU, latch tab 30 GU, saddle and grips 10 GU, tyre walls 5 GU */
mk('frame',{roughness:.34,clearcoat:1,clearcoatRoughness:.05});mk('joint',{roughness:.34,metalness:.05,clearcoat:1,clearcoatRoughness:.05});mk('clip',{roughness:.62});mk('latch',{roughness:.42});
mk('steel',{color:0xC9CBCE,roughness:.22,metalness:1});mk('rail',{color:0xBFC2C6,roughness:.5,metalness:1});/* 316 dovetail rail, bead blasted 20 GU */mk('damper',{color:0x1C1C1E,roughness:.75});mk('tyre',{color:0x1A1A1A,roughness:.85,envMapIntensity:.35});mk('wall',{roughness:.88,envMapIntensity:.45});
mk('rim',{color:0x2C2D30,roughness:.3,metalness:.8});mk('spoke',{color:0xB8BABD,roughness:.3,metalness:1});mk('black',{color:0x151516,roughness:.5,metalness:.2});mk('touch',{roughness:.72});
mk('acc',{roughness:.25,clearcoat:.4});mk('lid',{color:0xF4F1EA,roughness:.4});mk('silicone',{color:0xFF3D00,roughness:.6});mk('wire',{color:0x2F3133,roughness:.35,metalness:.7});mk('rack',{color:0x1E1F21,roughness:.35,metalness:.5});mk('pod',{roughness:.45,clearcoat:.2});
mk('hemp',{color:0xC9A86A,roughness:.85,map:hempTex});

/* ---------- builders ---------- */
const Y=V(0,1,0);
const mesh=(geo,mat,g)=>{const m=new THREE.Mesh(geo,mat);m.castShadow=true;m.receiveShadow=true;g.add(m);return m};
const tube=(a,b,d,mat,g,d2,seg=28)=>{const L=a.distanceTo(b),m=mesh(new THREE.CylinderGeometry((d2??d)/2,d/2,L,seg,1),mat,g);m.position.copy(a).add(b).multiplyScalar(.5);m.quaternion.setFromUnitVectors(Y,nrm(b.clone().sub(a)));return m};
const taperTube=(curve,r0,r1,mat,g,seg=48,rad=20)=>{const pts=curve.getSpacedPoints(seg),fr=curve.computeFrenetFrames(seg,false),pos=[],idx=[];
 for(let i=0;i<=seg;i++){const r=r0+(r1-r0)*Math.pow(i/seg,1.4);for(let j=0;j<=rad;j++){const a=j/rad*Math.PI*2,n=fr.normals[i].clone().multiplyScalar(Math.cos(a)).add(fr.binormals[i].clone().multiplyScalar(Math.sin(a)));pos.push(pts[i].x+n.x*r,pts[i].y+n.y*r,pts[i].z+n.z*r)}}
 for(let i=0;i<seg;i++)for(let j=0;j<rad;j++){const a=i*(rad+1)+j,b=a+rad+1;idx.push(a,b,a+1,b,b+1,a+1)}
 const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));geo.setIndex(idx);geo.computeVertexNormals();
 const m=mesh(geo,mat,g);const cap=sphere(pts[seg],r1*1.02,mat,g);return m};
const box=(c,s,mat,g)=>{const m=mesh(new THREE.BoxGeometry(...s),mat,g);m.position.copy(c);return m};
const torus=(c,R,rr,mat,g,axis=V(0,1,0))=>{const m=mesh(new THREE.TorusGeometry(R,rr,10,48),mat,g);m.position.copy(c);m.quaternion.setFromUnitVectors(V(0,0,1),nrm(axis));return m};
const sphere=(c,rad,mat,g)=>{const m=mesh(new THREE.SphereGeometry(rad,24,16),mat,g);m.position.copy(c);return m};
const basis=(p,n,ax)=>{const z=nrm(n),y=nrm(ax.clone().sub(z.clone().multiplyScalar(ax.dot(z)))),x=y.clone().cross(z);const m4=new THREE.Matrix4().makeBasis(x,y,z);m4.setPosition(p);return m4};
const local=(g,m4)=>{g.matrixAutoUpdate=true;g.applyMatrix4(m4);return g};
const dovetailGeo=(()=>{const s=new THREE.Shape([[-.02,0],[.02,0],[.02,.004],[.017,.004],[.013,.01],[-.013,.01],[-.017,.004],[-.02,.004]].map(p=>new THREE.Vector2(...p)));const g=new THREE.ExtrudeGeometry(s,{depth:.06,bevelEnabled:false});g.translate(0,0,-.03);g.rotateX(-Math.PI/2);/* extrude along local Y */g.rotateX(Math.PI);return g})();

let T={},CL={};const groups={};
const clipPoints=t=>{const ht=t.HT,tt=t.TT,dt=t.DT;
 const nH=V(Math.sin(HA),0,Math.cos(HA)),nT=nrm(V(-ttA.z,0,ttA.x)),nD=nrm(V(-dtA.z,0,dtA.x));
 return {head:{p:lerp(HTB,HTT,.55).add(nH.clone().multiplyScalar(ht/2)),n:nH,ax:htA},top:{p:lerp(SC,HTT,.4).add(nT.clone().multiplyScalar(tt/2)),n:nT,ax:ttA},
  down:{p:lerp(BB,HTB,.45).add(nD.clone().multiplyScalar(dt/2)),n:nD,ax:dtA},seat:{p:SC.clone().add(V(-.026-(t.ST-.0286)/2,0,-.03)),n:V(-1,0,0),ax:V(0,0,1)}}};

function buildFrame(){const st=STYLES[S.style],t=st.tube,g=new THREE.Group();
 const fm=M.frame,jm=M.joint;fm.map=null;fm.roughness=.35;fm.metalness=0;fm.clearcoat=.5;
 if(st.joint==='wrap'){fm.map=bambooTex;fm.roughness=.6;fm.clearcoat=.15}
 if(st.joint==='flare'){fm.map=weaveTex;fm.roughness=.3;fm.clearcoat=1;fm.clearcoatRoughness=.05}
 if(st.joint==='gusset'){fm.roughness=.42;fm.metalness=.25;fm.clearcoat=.2}
 fm.needsUpdate=true;
 tube(BB,SC,t.ST,fm,g);tube(SC.clone().add(V(.01,0,-.004)),HTT.clone().add(V(-.012,0,-.012)),t.TT,fm,g);tube(BB,HTB.clone().add(V(-.012,0,.022)),t.DT,fm,g);
 tube(HTB.clone().sub(htA.clone().multiplyScalar(.014)),HTT.clone().add(htA.clone().multiplyScalar(.014)),t.HT,fm,g);
 for(const s of [1,-1]){const ra=RA.clone().add(V(0,s*CSY,0));tube(BB.clone().add(V(0,s*.03,0)),ra,t.CS,fm,g,t.CS*.75);tube(SC.clone().add(V(-.012,s*.018,-.03)),ra,t.SS,fm,g,t.SS*.8);
  box(ra.clone().add(V(.012,0,.004)),[.042,.007,.03],jm,g);tube(ra.clone().add(V(.018,s*.004,.026)),ra.clone().add(V(.018,s*.016,.026)),.012,jm,g);
  /* one-piece tapered blade: straight down the steering axis, then a smooth forward rake into the dropout */
  const fa=FA.clone().add(V(0,s*.05,0)),c0=HTB.clone().sub(htA.clone().multiplyScalar(.03)).add(V(0,s*.044,0)),down=htA.clone().negate();
  const blade=new THREE.CubicBezierCurve3(c0,c0.clone().add(down.clone().multiplyScalar(.2)).add(V(0,s*.006,0)),fa.clone().add(V(-.035,0,.12)),fa);taperTube(blade,t.FK/2,t.FK*.3,fm,g);
  box(fa.clone().add(V(.004,0,.006)),[.03,.006,.026],jm,g)}
 /* fork crown: rounded bridge under the head tube that both blades grow out of */
 {const cc=HTB.clone().sub(htA.clone().multiplyScalar(.03)),cr=mesh(new THREE.CapsuleGeometry(t.FK*.62,.07,8,20),st.joint==='lug'||st.joint==='gusset'?jm:fm,g);cr.position.copy(cc);cr.quaternion.setFromUnitVectors(Y,V(0,1,0));cr.scale.set(1.25,1,1);
  tube(HTB.clone().sub(htA.clone().multiplyScalar(.035)),HTB.clone().add(htA.clone().multiplyScalar(.01)),t.HT*.82,st.joint==='lug'?jm:fm,g)}
 /* the joints: this is where the five styles differ */
 const J=[[SC,[nrm(BB.clone().sub(SC)),ttA,nrm(RA.clone().sub(SC))],t.ST],[HTT,[ttA.clone().negate(),htA.clone().negate()],t.HT],[HTB,[nrm(BB.clone().sub(HTB)),htA],t.HT],[BB,[nrm(SC.clone().sub(BB)),dtA,nrm(RA.clone().sub(BB))],t.DT]];
 if(st.joint==='lug'){for(const [p,dirs,d] of J){for(const dv of dirs){tube(p,p.clone().add(dv.clone().multiplyScalar(.045)),d*1.22,jm,g,d*1.12);const tip=p.clone().add(dv.clone().multiplyScalar(.045));tube(tip,tip.clone().add(dv.clone().multiplyScalar(.03)),d*1.12,jm,g,d*.98,16)}sphere(p,d*.7,jm,g)}}
 if(st.joint==='fillet'){for(const [p,dirs,d] of J){sphere(p,d*.95,fm,g);for(const dv of dirs)tube(p,p.clone().add(dv.clone().multiplyScalar(.05)),d*1.5,fm,g,d*1.02)}}
 if(st.joint==='gusset'){for(const [p,dirs,d] of J){sphere(p,d*.62,fm,g);for(const dv of dirs)torus(p.clone().add(dv.clone().multiplyScalar(.012)),d*.52,.0025,jm,g,dv)}
  const gus=(a,b,c,holes)=>{const sh=new THREE.Shape([new THREE.Vector2(a.x,a.z),new THREE.Vector2(b.x,b.z),new THREE.Vector2(c.x,c.z)]);holes.forEach(([hx,hz,hr])=>{const hp=new THREE.Path();hp.absarc(hx,hz,hr,0,Math.PI*2,true);sh.holes.push(hp)});
   const geo=new THREE.ExtrudeGeometry(sh,{depth:.004,bevelEnabled:false});geo.rotateX(Math.PI/2);geo.translate(0,.002,0);mesh(geo,fm,g)};
  const s1=lerp(SC,BB,.22),s2=lerp(SC,HTT,.2),cen=SC.clone().add(s1).add(s2).multiplyScalar(1/3);gus(SC,s1,s2,[[cen.x,cen.z,.009]]);
  const h1=lerp(HTB,BB,.18),h2=lerp(HTB,HTT,.9),hc=HTB.clone().add(h1).add(h2).multiplyScalar(1/3);gus(HTB,h1,h2,[[hc.x,hc.z,.01],[lerp(hc,h1,.45).x,lerp(hc,h1,.45).z,.006]])}
 if(st.joint==='wrap'){for(const [p,dirs,d] of J){sphere(p,d*.75,M.hemp,g);for(const dv of dirs)tube(p,p.clone().add(dv.clone().multiplyScalar(.075)),d*1.35,M.hemp,g,d*1.08)}}
 if(st.joint==='flare'){for(const [p,dirs,d] of J){sphere(p,d*.8,fm,g);for(const dv of dirs)tube(p,p.clone().add(dv.clone().multiplyScalar(.09)),d*1.7,fm,g,d)}}
 /* cockpit, seat, drivetrain, wheels */
 tube(HTT.clone().add(htA.clone().multiplyScalar(.012)),HTT.clone().add(htA.clone().multiplyScalar(.045)),.03,M.black,g);
 const se=HTT.clone().add(htA.clone().multiplyScalar(.035)).add(V(.09,0,.012));tube(HTT.clone().add(htA.clone().multiplyScalar(.035)),se,.032,M.black,g);
 for(const s of [1,-1]){const e=se.clone().add(V(-.035,s*.24,.015));tube(se,e,.024,M.black,g);tube(e,se.clone().add(V(-.06,s*.36,.02)),.032,M.touch,g)}
 const sp=SC.clone().add(V(-Math.cos(STA),0,Math.sin(STA)).multiplyScalar(.2));tube(SC,sp,.027,M.steel,g);
 const sad=mesh(new THREE.SphereGeometry(1,32,16),M.touch,g);sad.scale.set(.125,.07,.024);sad.position.copy(sp).add(V(.01,0,.018));
 const pa=sad.geometry.attributes.position;for(let i=0;i<pa.count;i++){const x=pa.getX(i);if(x>.15)pa.setY(i,pa.getY(i)*Math.max(.32,1-(x-.15)*.85))}pa.needsUpdate=true;sad.geometry.computeVertexNormals();
 torus(BB.clone().add(V(0,-.05,0)),.095,.004,M.steel,g,V(0,1,0));
 /* rear cog + chain: external tangents between the chainring and the cog */
 {const y=-.05,R1=.095,R2=.04,c1=BB,c2=RA,dx=c2.x-c1.x,dz=c2.z-c1.z,d=Math.hypot(dx,dz),phi=Math.atan2(dz,dx),al=Math.acos((R1-R2)/d),P=[];
  torus(RA.clone().add(V(0,y,0)),R2,.004,M.steel,g,V(0,1,0));const cog=mesh(new THREE.CylinderGeometry(R2,R2,.004,32),M.black,g);cog.position.copy(RA).add(V(0,y,0));
  const arc=(c,R,a0,a1,n)=>{for(let i=0;i<=n;i++){const a=a0+(a1-a0)*i/n;P.push(V(c.x+Math.cos(a)*R,y,c.z+Math.sin(a)*R))}};
  arc(c1,R1+.003,phi+al,phi-al+Math.PI*2,40);arc(c2,R2+.003,phi-al,phi+al,16);
  const ch=new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(P,true),220,.0035,6,true),new THREE.MeshStandardMaterial({color:0x3a3b3e,metalness:.8,roughness:.35}));ch.castShadow=true;g.add(ch)}tube(BB.clone().add(V(0,-.036,0)),BB.clone().add(V(0,.036,0)),.042,st.joint==='lug'?jm:fm,g);
 for(const [s,a] of [[-1,.6],[1,.6+Math.PI]]){const e=BB.clone().add(V(Math.cos(a)*.17,s*.075,Math.sin(a)*.17));tube(BB.clone().add(V(0,s*.07,0)),e,.02,M.black,g);box(e.clone().add(V(0,s*.04,0)),[.1,.07,.022],M.black,g)}
 for(const ax of [RA,FA]){torus(ax,WR-.016,.016,M.tyre,g);torus(ax,WR-.03,.006,M.wall,g);torus(ax,WR-.034,.009,M.rim,g);tube(ax.clone().add(V(0,-.05,0)),ax.clone().add(V(0,.05,0)),.03,M.black,g);
  const sg=new THREE.BufferGeometry(),pts=[];for(let k=0;k<28;k++){const a=k/28*Math.PI*2,s=k%2?1:-1;pts.push(ax.x,s*.03,ax.z,ax.x+Math.cos(a)*(WR-.04),0,ax.z+Math.sin(a)*(WR-.04))}sg.setAttribute('position',new THREE.Float32BufferAttribute(pts,3));g.add(new THREE.LineSegments(sg,new THREE.LineBasicMaterial({color:0xB8BABD})))}
 /* stainless rails */
 CL=clipPoints(t);for(const k in CL){const m=mesh(dovetailGeo,M.rail,g);m.applyMatrix4(basis(CL[k].p,CL[k].n,CL[k].ax))}
 /* name on the top tube, both sides */
 const a=SC.clone().add(V(.01,0,-.004)),b=HTT.clone().add(V(-.012,0,-.012)),L=a.distanceTo(b);
 const nameTex=canvasTex(512,2048,(c,w,h)=>{c.clearRect(0,0,w,h);c.save();c.translate(w*.25,h/2);c.rotate(-Math.PI/2);c.fillStyle=S.ink;c.font='400 150px Anton, Impact, sans-serif';c.textAlign='center';c.textBaseline='middle';c.fillText(S.name,0,0);c.restore();c.save();c.translate(w*.75,h/2);c.rotate(Math.PI/2);c.fillStyle=S.ink;c.font='400 150px Anton, Impact, sans-serif';c.textAlign='center';c.textBaseline='middle';c.fillText(S.name,0,0);c.restore()});
 nameTex.wrapS=nameTex.wrapT=THREE.ClampToEdgeWrapping;
 const dec=new THREE.Mesh(new THREE.CylinderGeometry(t.TT/2+.0006,t.TT/2+.0006,L*.6,40,1,true),new THREE.MeshPhysicalMaterial({map:nameTex,transparent:true,roughness:.4,clearcoat:.5,depthWrite:false}));
 dec.position.copy(lerp(a,b,.62));dec.quaternion.setFromUnitVectors(Y,nrm(b.clone().sub(a)));dec.rotateY(Math.PI/2);g.add(dec);
 return g}

function shoe(g){const parts=new THREE.Group();g.add(parts);
 box(V(0,0,.0115),[.044,.062,.002],M.damper,parts).userData.ex=.03;box(V(0,0,.0205),[.05,.066,.016],M.clip,parts).userData.ex=.06;
 box(V(0,.04,.018),[.03,.016,.008],M.latch,parts).userData.ex=.09;box(V(0,.052,.026),[.026,.01,.014],M.latch,parts).userData.ex=.09;
 const pin=tube(V(.032,-.012,.0205),V(-.032,-.012,.0205),.006,M.steel,parts);pin.userData.ex=.12;return parts}
function buildAcc(k){const g=new THREE.Group(),c=CL[k==='bottle'?'down':k==='pod'?'top':k==='basket'?'head':'seat'],m4=basis(c.p,c.n,c.ax);
 const loc=new THREE.Group();g.add(loc);loc.applyMatrix4(m4);g.userData={n:c.n.clone(),loc,shoe:shoe(loc)};
 if(k==='bottle'){const cz=.068;for(const y of [-.05,.05])torus(V(0,y,cz),.04,.004,M.clip,loc,V(0,1,0));box(V(0,0,.031),[.012,.12,.008],M.clip,loc);tube(V(0,-.1,cz),V(0,.095,cz),.072,M.acc,loc);tube(V(0,.095,cz),V(0,.125,cz),.04,M.black,loc);for(const y of [-.03,.04])torus(V(0,y,cz),.0385,.005,M.silicone,loc,V(0,1,0))}
 if(k==='pod'){const b=mesh(new THREE.CapsuleGeometry(.03,.11,8,16),M.pod,loc);b.position.set(0,0,.062);b.scale.set(1.15,1,1);box(V(0,0,.093),[.05,.13,.006],M.black,loc);box(V(0,.07,.092),[.02,.02,.01],M.latch,loc)}
 if(k==='basket'){const w0=c.p.clone().add(c.n.clone().multiplyScalar(.03)),base=w0.clone().add(V(.13,0,-.03));
  tube(w0,base.clone().add(V(0,.08,-.03)),.014,M.rack,g);tube(w0,base.clone().add(V(0,-.08,-.03)),.014,M.rack,g);tube(base.clone().add(V(0,-.13,-.03)),base.clone().add(V(0,.13,-.03)),.018,M.clip,g);torus(base.clone().add(V(0,.15,-.03)),.014,.005,M.latch,g,V(0,1,0));
  const Wd=.34,Dp=.27,H=.2,o=base.clone().add(V(0,0,-.03)),x0=o.x-.04,x1=x0+Dp,pts=[];
  const seg=(a,b)=>pts.push(a.x,a.y,a.z,b.x,b.y,b.z);
  for(let i=0;i<5;i++){const z=o.z+i*H/4;seg(V(x0,-Wd/2,z),V(x1,-Wd/2,z));seg(V(x1,-Wd/2,z),V(x1,Wd/2,z));seg(V(x1,Wd/2,z),V(x0,Wd/2,z));seg(V(x0,Wd/2,z),V(x0,-Wd/2,z))}
  for(let i=0;i<=8;i++){const y=-Wd/2+i*Wd/8;seg(V(x0,y,o.z),V(x0,y,o.z+H));seg(V(x1,y,o.z),V(x1,y,o.z+H));seg(V(x0,y,o.z),V(x1,y,o.z))}
  for(let i=0;i<=6;i++){const x=x0+i*Dp/6;seg(V(x,-Wd/2,o.z),V(x,-Wd/2,o.z+H));seg(V(x,Wd/2,o.z),V(x,Wd/2,o.z+H));seg(V(x,-Wd/2,o.z),V(x,Wd/2,o.z))}
  /* wire as thin tubes for real shading */
  for(let i=0;i<pts.length;i+=6){tube(V(pts[i],pts[i+1],pts[i+2]),V(pts[i+3],pts[i+4],pts[i+5]),.0035,M.wire,g,undefined,6)}}
 if(k==='rack'){const w0=c.p.clone().add(c.n.clone().multiplyScalar(.03)),tz=RA.z+WR+.075,f=V(w0.x-.04,0,tz),b=V(RA.x-.16,0,tz);
  tube(w0,f,.016,M.rack,g);for(const s of [1,-1]){tube(f.clone().add(V(0,s*.06,0)),b.clone().add(V(0,s*.06,0)),.012,M.rack,g);tube(b.clone().add(V(.12,s*.06,0)),RA.clone().add(V(.018,s*.075,.026)),.011,M.rack,g)}
  for(const t of [0,.33,.66,1]){const p=lerp(f,b,t);tube(p.clone().add(V(0,-.06,0)),p.clone().add(V(0,.06,0)),t%1?.008:.012,M.rack,g)}
  const mid=lerp(f,b,.5).add(V(0,0,.055));const bx=mesh(new THREE.BoxGeometry(.26,.17,.095),M.acc,g);bx.position.copy(mid);box(mid.clone().add(V(0,0,.05)),[.265,.175,.014],M.lid,g);
  for(const dx of [-.07,.07]){const bd=torus(mid.clone().add(V(dx,0,.004)),1,.04,M.silicone,g,V(1,0,0));bd.scale.set(.098,.072,.12);bd.geometry=new THREE.TorusGeometry(1,.05,8,48)}}
 return g}

let frame=null;const kitG={};let pop=0,popT=0;
function rebuild(){if(frame){root.remove(frame);frame.traverse(o=>o.geometry&&o.geometry!==dovetailGeo&&o.geometry.dispose())}
 frame=buildFrame();root.add(frame);for(const k in kitG){root.remove(kitG[k]);delete kitG[k]}
 KIT.forEach(([k])=>{kitG[k]=buildAcc(k);kitG[k].visible=S.kit.includes(k);root.add(kitG[k])});applyCols();applyPop();ui()}
function applyCols(){for(const k of ['frame','joint','clip','latch','wall','touch','acc'])M[k].color.set(S.col[k]);M.pod.color.set(S.col.clip==='#0B0B0C'?'#F2C14E':S.col.clip);
 if(STYLES[S.style].joint==='wrap'){M.frame.color.set(S.col.frame).lerp(new THREE.Color('#D9B779'),.65)}}
function applyPop(){for(const k in kitG){const u=kitG[k].userData;u.loc.children.length;const off=pop*.1;kitG[k].position.copy(u.n).multiplyScalar(off);u.shoe.children.forEach(ch=>{ch.position.z=(ch.userData.base??(ch.userData.base=ch.position.z))+pop*(ch.userData.ex||0)})}}

/* ---------- camera ---------- */
const CAMS={hero:[V(1.7,1.0,2.4),V(.08,.5,0)],side:[V(.09,.58,3.5),V(.09,.52,0)],front:[V(3.2,.9,.4),V(.1,.55,0)],top:[V(.1,3.4,.4),V(.1,.4,0)],clip:[V(.62,.82,.95),V(.22,.58,0)]};
let fly=null;const goCam=k=>{const [p,t]=CAMS[k];fly={p0:cam.position.clone(),t0:ctl.target.clone(),p,t,s:performance.now()};D.querySelectorAll('[data-cam]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.cam===k))};
cam.position.copy(CAMS.hero[0]);ctl.target.copy(CAMS.hero[1]);
D.querySelectorAll('[data-cam]').forEach(b=>b.addEventListener('click',()=>goCam(b.dataset.cam)));
/* clip cam should look at the down-tube clip from the drive side; Blender z-up -> three: (x,z,-y) */

/* ---------- UI ---------- */
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
$('styles').innerHTML=Object.entries(STYLES).map(([k,s])=>`<button class="sty" type="button" data-s="${k}" aria-pressed="false"><img src="../node-lab/img/${s.code}_th.webp" alt="" width="76" height="57" loading="lazy"><span><b>${s.name}</b><span>${s.sub}</span></span><em>PASS ${s.peak}%</em></button>`).join('');
$('styles').addEventListener('click',e=>{const b=e.target.closest('.sty');if(!b)return;S.style=b.dataset.s;rebuild();save()});
$('ways').innerHTML=Object.entries(WAYS).map(([n,c])=>`<button class="way" type="button" data-w="${esc(n)}"><i>${['frame','joint','clip','latch'].map(k=>`<s style="background:${c[k]}"></s>`).join('')}</i><b>${esc(n)}</b></button>`).join('');
$('ways').addEventListener('click',e=>{const b=e.target.closest('.way');if(!b)return;S.col={...WAYS[b.dataset.w]};applyCols();ui();save()});
$('parts').innerHTML=PARTS.map(([k,l])=>`<div class="grp"><p><span>${l}</span><span id="v_${k}"></span></p><div class="sw" data-p="${k}">${PAL[k].map(c=>`<button type="button" data-c="${c}" style="background:${c}" aria-label="${l} ${c}"></button>`).join('')}<label title="Any colour">+<input type="color" data-p="${k}"></label></div></div>`).join('');
$('parts').addEventListener('click',e=>{const b=e.target.closest('button[data-c]');if(!b)return;const p=b.parentNode.dataset.p;S.col[p]=b.dataset.c;applyCols();ui();save()});
$('parts').addEventListener('input',e=>{if(e.target.type!=='color')return;S.col[e.target.dataset.p]=e.target.value;applyCols();ui();save()});
$('rides').innerHTML=[['school','School run'],['trail','Weekend trail'],['market','Market day'],['all','Everything'],['bare','Bare frame']].map(([k,n])=>`<button class="chip" type="button" data-r="${k}">${n}</button>`).join('');
const setRide=k=>{S.kit=[...RIDES[k]];KIT.forEach(([id])=>kitG[id].visible=S.kit.includes(id));ui();save()};
$('rides').addEventListener('click',e=>{const b=e.target.closest('.chip');if(b)setRide(b.dataset.r)});
D.querySelectorAll('[data-ride]').forEach(b=>b.addEventListener('click',()=>{setRide(b.dataset.ride);$('build').scrollIntoView({behavior:RM?'auto':'smooth'});tab(2)}));
$('kit').innerHTML=KIT.map(([k,n,s,kg])=>`<button class="kt" type="button" data-k="${k}" aria-pressed="false"><span class="bx"></span><span><b>${n}</b><span>${s}</span></span><small>${kg} kg max</small></button>`).join('');
$('kit').addEventListener('click',e=>{const b=e.target.closest('.kt');if(!b)return;const k=b.dataset.k;S.kit=S.kit.includes(k)?S.kit.filter(x=>x!==k):[...S.kit,k];kitG[k].visible=S.kit.includes(k);ui();save()});
$('nmc').innerHTML=['#0B0B0C','#F2EEE6','#FF3D00','#F2C14E','#2D7BEF'].map(c=>`<button type="button" data-c="${c}" style="background:${c}"></button>`).join('');
$('nmc').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;S.ink=b.dataset.c;rebuild();save()});
let nmT=0;$('nm').value=S.name;$('nm').addEventListener('input',e=>{S.name=(e.target.value||'').toUpperCase().slice(0,14);clearTimeout(nmT);nmT=setTimeout(()=>{rebuild();save()},250)});
const tab=i=>{D.querySelectorAll('.tabs button').forEach((b,k)=>b.setAttribute('aria-selected',k===i));for(let k=0;k<4;k++)$('p'+k).hidden=k!==i};
D.querySelectorAll('.tabs button').forEach(b=>b.addEventListener('click',()=>tab(+b.dataset.t)));
function frameMass(){const st=STYLES[S.style],t=st.tube,len={TT:.53,DT:.62,ST:.545,HT:.15,CS:.42*2,SS:.5*2,FK:.4*2};let m=0;for(const k in len){const d=t[k],w=Math.min(st.wall,d/2-.001);m+=Math.PI/4*(d*d-(d-2*w)**2)*len[k]*st.rho}
 const node={cromo:125,fillet:257,gusset:211,bamboo:288,carbon:111}[S.style];return m+node*3.2/1000+.35/* dropouts, BB, rails */}
function ui(){D.querySelectorAll('.sty').forEach(b=>b.setAttribute('aria-pressed',b.dataset.s===S.style));
 for(const [k] of PARTS){D.querySelectorAll(`.sw[data-p="${k}"] button`).forEach(b=>b.setAttribute('aria-pressed',b.dataset.c.toLowerCase()===String(S.col[k]).toLowerCase()));const v=$('v_'+k);if(v)v.textContent=S.col[k].toUpperCase()}
 D.querySelectorAll('.kt').forEach(b=>b.setAttribute('aria-pressed',S.kit.includes(b.dataset.k)));
 D.querySelectorAll('.way').forEach(b=>{const w=WAYS[b.dataset.w];b.setAttribute('aria-pressed',Object.keys(w).every(k=>w[k]===S.col[k]))});
 D.querySelectorAll('#rides .chip').forEach(b=>{const r=RIDES[b.dataset.r];b.setAttribute('aria-pressed',r.length===S.kit.length&&r.every(x=>S.kit.includes(x)))});
 D.querySelectorAll('#nmc button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.c===S.ink));
 const st=STYLES[S.style];$('hStyle').textContent=`${st.name} · ${st.code} · PASS ${st.peak}%`;$('hName').textContent=S.name||'NODE KIT';
 $('sW').textContent=frameMass().toFixed(2)+' kg';$('sK').textContent=S.kit.length+' / 4';$('sC').textContent=KIT.filter(k=>S.kit.includes(k[0])).reduce((a,k)=>a+k[3],0)+' kg'}
let saveT=0;const save=()=>{clearTimeout(saveT);saveT=setTimeout(()=>{try{history.replaceState(null,'','#b='+btoa(unescape(encodeURIComponent(JSON.stringify(S)))))}catch(e){}},200)};
const toast=m=>{const t=$('toast');t.textContent=m;t.classList.add('on');clearTimeout(t._t);t._t=setTimeout(()=>t.classList.remove('on'),2200)};
$('aShare').addEventListener('click',async()=>{save();await new Promise(r=>setTimeout(r,250));try{await navigator.clipboard.writeText(location.href);toast('LINK COPIED: YOUR BUILD IS IN IT')}catch(e){toast('COPY THE ADDRESS BAR TO SHARE')}});
$('aSnap').addEventListener('click',e=>{r.render(scene,cam);e.currentTarget.href=cv.toDataURL('image/png');e.currentTarget.download=`node-kit-${(S.name||'bike').toLowerCase().replace(/[^a-z0-9]+/g,'-')}.png`;toast('SNAPSHOT SAVED')});
$('aSheet').addEventListener('click',()=>{const st=STYLES[S.style];const lines=[`NODE KIT BUILD SHEET · ${S.name}`,`Frame: ${st.name} (Node Lab ${st.code}, PASS ${st.peak}%)`,`Frame est.: ${frameMass().toFixed(2)} kg`,...PARTS.map(([k,l])=>`${l}: ${S.col[k]}`),`Kit: ${S.kit.length?S.kit.map(k=>KIT.find(x=>x[0]===k)[1]).join(', '):'none'}`,`Link: ${location.href}`];
 try{navigator.clipboard.writeText(lines.join('\n'));toast('BUILD SHEET COPIED')}catch(e){toast('BUILD SHEET READY')}});
$('tSpin').addEventListener('click',e=>{ctl.autoRotate=!ctl.autoRotate;ctl.autoRotateSpeed=1.2;e.currentTarget.setAttribute('aria-pressed',ctl.autoRotate)});
$('tPop').addEventListener('click',e=>{popT=popT?0:1;e.currentTarget.textContent=popT?'Clip them back':'Pop the clips';if(popT)goCam('clip')});
$('tRand').addEventListener('click',()=>{const pick=a=>a[Math.floor(Math.random()*a.length)];S.style=pick(Object.keys(STYLES));for(const [k] of PARTS)S.col[k]=pick(PAL[k]);S.kit=KIT.map(k=>k[0]).filter(()=>Math.random()>.4);rebuild();save();toast('NEW BUILD: '+STYLES[S.style].name.toUpperCase())});

/* ---------- loop ---------- */
const size=()=>{const w=stage.clientWidth,h=stage.clientHeight;r.setSize(w,h,false);cam.aspect=w/h;const wide=innerWidth>980&&w/h>=1;cam.fov=w/h<1?44:wide?34.5:32;/* desktop: slide the bike right of the title block */if(wide)cam.setViewOffset(w,h,-Math.round(w*.095),0,w,h);else cam.clearViewOffset();cam.updateProjectionMatrix()};new ResizeObserver(size).observe(stage);size();
let vis=true;new IntersectionObserver(es=>{vis=es[0].isIntersecting},{}).observe(stage);
rebuild();$('loading').remove();
/* assembly intro: frame drops onto its wheels, then each clip-on snaps in */
let intro=RM?null:performance.now();const KO=['bottle','pod','basket','rack'];
if(intro){frame.position.z=.45;KO.forEach(k=>kitG[k].visible=false)}
const easeB=t=>{const n=7.5625,d=2.75;if(t<1/d)return n*t*t;if(t<2/d)return n*(t-=1.5/d)*t+.75;if(t<2.5/d)return n*(t-=2.25/d)*t+.9375;return n*(t-=2.625/d)*t+.984375};
const runIntro=()=>{if(!intro)return;const t=(performance.now()-intro)/1000;frame.position.z=.45*(1-easeB(Math.min(1,t/1.1)));
 KO.forEach((k,i)=>{const u=Math.min(1,Math.max(0,(t-1.1-i*.22)/.4)),g=kitG[k];g.visible=u>0&&S.kit.includes(k);const e=1-Math.pow(1-u,3);g.position.copy(g.userData.n).multiplyScalar(.3*(1-e))});
 if(t>2.4){frame.position.z=0;KO.forEach(k=>{kitG[k].visible=S.kit.includes(k);kitG[k].position.set(0,0,0)});intro=null}};W.__nk={S,rebuild};
r.setAnimationLoop(()=>{if(!vis)return;
 if(fly){const k=Math.min(1,(performance.now()-fly.s)/(RM?1:900)),e=1-Math.pow(1-k,3);cam.position.lerpVectors(fly.p0,fly.p,e);ctl.target.lerpVectors(fly.t0,fly.t,e);if(k>=1)fly=null}
 if(Math.abs(pop-popT)>.001){pop+=(popT-pop)*(RM?1:.12);applyPop()}
 runIntro();
 ctl.update();placeStudio();r.render(scene,cam)});

/* ---------- loads section (first-pass beam model + clip hand calcs) ---------- */
fetch('data/frame_check.json').then(r=>r.json()).then(d=>{
 const a=d.results['rider only'].members,b=d.results['rider + full kit'].members,lab={TT:'Top tube',DT:'Down tube',ST:'Seat tube',HT:'Head tube',CS:'Chainstays',SS:'Seatstays',FK:'Fork'};
 const by={};a.forEach((m,i)=>{const k=m.tube;const v=[m.util,b[i].util];if(!by[k]||by[k][1]<v[1])by[k]=v});
 $('mbars').innerHTML=Object.entries(by).sort((x,y)=>y[1][1]-x[1][1]).map(([k,[u0,u1]])=>`<div class="br"><span>${lab[k]}</span><span class="t"><i class="a" style="width:${u0}%"></i><i class="b" style="width:${u1}%"></i></span><b>${u0.toFixed(0)}% → ${u1.toFixed(0)}%</b></div>`).join('');
 $('bSag').textContent=d.results['rider + full kit'].saddle_sag_mm.toFixed(2);$('bWorst').textContent=Math.round(d.results['rider + full kit'].worst.util)+'%';
 $('ctbl').innerHTML=d.clips.map(c=>`<tr><td>${esc(c.clip)}</td><td>${c.force_N} N</td><td>${c.moment_Nm} N·m</td><td><span class="ub"><i style="width:${Math.max(2,c.flank_util)}%"></i></span>${c.flank_MPa} MPa · ${c.flank_util}%</td><td>${c.pin_MPa} MPa · ${c.pin_util}%</td></tr>`).join('')}).catch(()=>{});

D.querySelectorAll('[data-way]').forEach(b=>b.addEventListener('click',()=>{S.col={...WAYS[b.dataset.way]};applyCols();ui();save();$('build').scrollIntoView({behavior:RM?'auto':'smooth'});tab(1);toast('COLOURWAY LOADED: '+b.dataset.way.toUpperCase())}));

/* light scenes */
const fill=scene.children.find(o=>o.isHemisphereLight),lamp=new THREE.PointLight(0xffa040,0,3);lamp.position.set(.75,.95,.05);scene.add(lamp);
const SC2={studio:{s:[0xfff4e8,4.6],h:.14,e:1.0,p:[.5,5,1.3],g:.24,l:0},golden:{s:[0xffc27a,2.4],h:.3,e:1.05,p:[3.5,1.4,1.5],g:.3,l:0},night:{s:[0x8fb0ff,.55],h:.12,e:1.15,p:[-2,3,2],g:.35,l:1.6}};
/* switching presets: STUDIO uses the studio environment and the camera-relative key, fill and rim; Golden hour and Night ride get back the room environment, their sun aimed at the origin and the fixed rim, as before */
const studioLook=on=>{studioOn=on;scene.environment=on?STUDIO_ENV:ROOM_ENV;scene.environmentRotation.y=0;sfill.intensity=on?.26:0;sun.shadow.radius=on?7:2.5;const ms=on?768:2048;if(sun.shadow.mapSize.x!==ms){sun.shadow.mapSize.set(ms,ms);if(sun.shadow.map){sun.shadow.map.dispose();sun.shadow.map=null}}sun.target=on?sTgt:oTgt;rim.target=on?sTgt:oTgt;if(!on)rim.position.set(-2.2,1.7,-2.8);placeStudio()};
studioLook(true);r.toneMappingExposure=SC2.studio.e;fill.intensity=SC2.studio.h;sun.color.set(SC2.studio.s[0]);sun.intensity=SC2.studio.s[1];
/* floor strength per light and theme: on the dark studio stage a 22% black shadow disappears, so it runs darker there and the rim comes up */
let curSc='studio';const darkUI=()=>{const t=D.documentElement.dataset.theme;return t==='dark'||(t!=='light'&&!matchMedia('(prefers-color-scheme: light)').matches)};
const FLOOR={studio:[[.24,.26,.5,.9],[.62,.6,.9,1.5]],golden:[[.3,.32,.55,.7],[.3,.32,.55,.7]],night:[[.35,.5,.8,1.3],[.35,.5,.8,1.3]]};
const floorTone=()=>{const [g,b,t,rm]=FLOOR[curSc][darkUI()?1:0];ground.material.opacity=g;floorBody.material.opacity=b;floorTyres.forEach(m=>m.material.opacity=t);rim.intensity=rm};
floorTone();new MutationObserver(floorTone).observe(D.documentElement,{attributes:true,attributeFilter:['data-theme']});try{matchMedia('(prefers-color-scheme: light)').addEventListener('change',floorTone)}catch(e){}
D.querySelectorAll('[data-sc]').forEach(b=>b.addEventListener('click',()=>{const k=b.dataset.sc,c=SC2[k];sun.color.set(c.s[0]);sun.intensity=c.s[1];fill.intensity=c.h;r.toneMappingExposure=c.e;sun.position.set(...c.p);curSc=k;studioLook(k==='studio');floorTone();lamp.intensity=c.l;
 stage.classList.toggle('golden',k==='golden');stage.classList.toggle('night',k==='night');D.querySelectorAll('[data-sc]').forEach(x=>x.setAttribute('aria-pressed',x===b))}));
