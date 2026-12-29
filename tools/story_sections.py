"""HOW IT GOT HERE sections: real earlier versions recovered from the git history, with what changed and why. Run once at the repo root."""
from PIL import Image
H='/home/claude/tv/h/'
S={
'irbis':dict(ar='16/9',imgs=[('ir_h0','v1'),('ir_h1','v2'),('ir_h2','v3')],
 a='<section class="sec" aria-labelledby="hpipe">',o='<section class="cstep hst" id="versions" aria-labelledby="hver"><div class="wrap">\n <div class="cstep-h"><span class="num mono">07</span><h2 id="hver">HOW IT GOT HERE</h2></div>\n <p class="lede">The shoe above is the third one. I kept the first two because they explain the last.</p>',
 st=[('Version one','You couldn’t see the texture','I had spent the time on seven relief textures, and they came out white on white. The sole was a flat slab under all that work.','First IRBIS render: a pale trainer whose rosettes are barely visible, on a plain flat sole'),
     ('Version two','A second colour','I dyed the rosettes graphite in the same step that embosses them. Now the pattern reads from across the room. The sole was still a slab.','Second IRBIS render: graphite rosettes and an orange eyestay, still on a plain sole'),
     ('Version three','A sole that belongs','A stitched cupsole with carved waves, and an outsole drawn from the snow leopard’s own print.','Third IRBIS render: stitched midsole with waves and a black lugged outsole')],
 x=[('The mold that couldn’t pull','My first mold opened sideways. A third of the texture, 34%, was trapped in it. I added a top core that pulls up, and that fell to 13%. It still isn’t zero.'),('A number I read wrong','A part sheet said 142, and I took it for a length. It was an area, in square centimetres. Now every area says “area” and is in square millimetres. If I can misread my own drawing, a factory can too.')],e='</div></section>\n'),
'tg-3':dict(ar='16/10',imgs=[('tg0','v1'),('tg1','v2'),('tg2','v3')],
 a='<section id="cmf" class="band">',o='<section id="versions" class="band hst"><div class="wrap">\n <div class="sh"><p class="num">03b / Versions</p><div><h2 class="rv">HOW IT GOT HERE</h2><p class="lead rv">Three grippers. The first one was a picture of a gripper. <b>It took two more to get to something you could build.</b></p></div></div>',
 st=[('Version one','It only looked like fingers','I put the views side by side and the mechanism felt fake. The fingers couldn’t move the way I had drawn them, and they changed from one picture to the next.','First TG-3 render: rounded finger shapes with no visible linkage'),
     ('Version two','Then it could move','Each finger became a real four-bar: two 32 mm links, pins 9 mm apart, pads that stay flat. One model feeds every image and the live 3D view.','Second TG-3 render: three fingers on parallel links gripping a metal cylinder'),
     ('Version three','Then it could be built','I rebuilt it as 91 separate parts, with hollow shells, screws, pins and clips. That’s where you find out what doesn’t fit.','Third TG-3 render: the gripper from its CAD parts, with bolted covers and a wrist collar')],
 x=[('A wrist that looked weak','The collar between the arm and the hand was a thin neck. I made it 48 by 40 mm, so it fills the top of the body. Same job, but now you’d trust it.'),('What I still don’t know','Nothing has been built or tested. The fits are targets, and the first real part will probably change some of them.')],e='</div></section>\n\n'),
'brosrob':dict(ar='4/5',n=4,imgs=[('br0','v1'),('br1','v2'),('br2','v3'),('br3','v4')],
 a='</main>',o='<section id="versions" class="band hst" aria-labelledby="h-vs"><div class="wrap">\n  <div class="sh"><p class="num">09 / Versions</p><div><h2 id="h-vs" class="rv">How it got here</h2><p class="lead rv">Four passes on one robot. <b>The first problem was simple: it was about cloth, and you couldn’t see any.</b></p></div></div>',
 st=[('Pass one','Soft on paper only','The spec said knit and foam. The render said plastic. The outline on the chest was broken too.','First BrosRob render: a robot on a wheeled base with flat, plastic-looking surfaces'),
     ('Pass two','Real cloth','I rendered everything again with woven textures at real scale, fixed the outline and turned the waist into a ribbed cuff.','Second BrosRob render: the same robot with textile covers and a ribbed waist'),
     ('Pass three','It stood up','I took the same wardrobe off the wheels and put it on legs. The clothes worked. The hands and feet looked like blocks.','Third BrosRob render: the robot on legs with simple block hands and feet'),
     ('Pass four','Hands, feet and knit joints','Hands that bend, feet with a tread, and a knit sleeve over every joint. It got its own chapter.','Fourth BrosRob render: the legged robot with articulated hands, treaded feet and knit gaiters')],
 x=[],e='</div></section>\n'),
'city-shells':dict(ar='4/3',imgs=[('cs0','v1'),('cs1','v2'),('cs4','v3')],
 a='<section id="files" style="border-bottom:none">',o='<section id="versions" class="hst"><div class="wrap">\n  <p class="k">05b · Versions</p><h2 data-r style="margin-top:12px">HOW IT GOT <em>HERE</em></h2><p class="lead">The lamp changed less than the way I showed it. That took three tries.</p>',
 st=[('Version one','You couldn’t see the city','I showed the lamps from the side. All the work is underneath, so the street pattern was gone, and half of the picture was empty.','First lamp render: three shell lamps seen from the side, their rib pattern hidden'),
     ('Version two','Look up','I moved the camera under the lamps and let the light come through the shade. Now each one shows its own city.','Second lamp render: three shell lamps seen from below with glowing orange ribs'),
     ('Version three','Give it a table','It still had no size. Over a cup and a bowl of fruit, you know how big it is right away.','Third lamp render: the Milan lamp hanging over a wooden table with a cup and a bowl of oranges')],
 x=[('Ribs with a blunt end','Up close, the street ribs ended abruptly at the rim of the shade. Now they stop 12 mm before it and taper to a point, and the edge is rolled.'),('What I still don’t know','No lamp has been printed. The wall thickness, the clamp and the weight on the cord are targets until one hangs from a ceiling.')],e='</div></section>\n\n'),
}
for p,d in S.items():
    f=p+'/index.html'; t=open(f,encoding='utf-8').read(); assert 'id="versions"' not in t and t.count(d['a'])==1,(p,t.count(d['a']))
    li=''
    for (src,v),(st,h,x,alt) in zip(d['imgs'],d['st']):
        im=Image.open(H+src+'.webp').convert('RGB'); im.thumbnail((1200,1200),Image.LANCZOS); im.save(f'{p}/img/story_{v}.webp','WEBP',quality=84,method=6)
        li+=f'\n  <li><img src="img/story_{v}.webp" width="{im.width}" height="{im.height}" loading="lazy" alt="{alt}"><span class="st">{st}</span><h3>{h}</h3><p>{x}</p></li>'
    x=''.join(f'<div><h3>{h}</h3><p>{q}</p></div>' for h,q in d['x'])
    s=d['o']+f'\n <ol class="hst-r" style="--n:{d.get("n",3)};--ar:{d["ar"]}">{li}\n </ol>'+(f'\n <div class="hst-x">{x}</div>' if x else '')+'\n'+d['e']
    t=t.replace(d['a'],s+d['a'],1); i=t.index('</head>'); t=t[:i]+'<link rel="stylesheet" href="../system/story.css?v=1">'+t[i:]
    open(f,'w',encoding='utf-8').write(t); print(p,'ok')
