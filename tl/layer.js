/* TIGRE LAYER v1 — shared motion, navigation & accessibility layer for every Tigre Studio page.
   Additive only: it never restyles a page's own system. Everything respects prefers-reduced-motion. */
(function () {
  if (window.__tigreLayer) return; window.__tigreLayer = 1;
  var d = document, de = d.documentElement, W = window;
  var RM = W.matchMedia && W.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var path = location.pathname.replace(/index\.html$/, '');
  var BASE = (function () { var s = d.currentScript && d.currentScript.src; return s ? s.replace(/tl\/layer\.js.*$/, '') : '/'; })();

  /* ---------- accent from the page's own tokens ---------- */
  var cs = getComputedStyle(de), acc = '';
  ['--hot', '--accent', '--acc', '--orange', '--tigre', '--or'].some(function (v) { acc = cs.getPropertyValue(v).trim(); return acc; });
  if (!acc) acc = '#FF3D00';
  de.style.setProperty('--tl-acc', acc); de.style.setProperty('--tl-acc-src', acc);

  /* ---------- depth layer (tl/depth.js) + page morphs, registered early so pagereveal is caught ---------- */
  (function () {
    var sc = d.createElement('script'); sc.src = BASE + 'tl/depth.js?v=3'; sc.defer = true; d.head.appendChild(sc);
  /* ---------- 1 · page morphs ---------- */
  var bar = d.querySelector('body > header, header.bar, header');
  if (bar) { var bp = getComputedStyle(bar).position; if ((bp === 'sticky' || bp === 'fixed') && bar.getBoundingClientRect().top <= 1) bar.style.viewTransitionName = 'td-bar'; }
  var lastImg = null;
  d.addEventListener('pointerdown', function (e) {
    var a = e.target.closest && e.target.closest('a[href]'); lastImg = null;
    if (!a || a.target === '_blank') return;
    try { var u = new URL(a.href, location.href); if (u.origin !== location.origin || u.pathname === location.pathname) return; } catch (x) { return; }
    var im = a.querySelector('img'); if (im && im.getBoundingClientRect().width > 120) lastImg = im;
  }, true);
  W.addEventListener('pageswap', function (e) {
    if (RM || !e.viewTransition || !lastImg) return;
    lastImg.style.viewTransitionName = 'td-hero';
    e.viewTransition.finished.then(function () { if (lastImg) lastImg.style.viewTransitionName = ''; });
  });
  function heroImg() {
    var best = null;
    d.querySelectorAll('main img, header img, section img').forEach(function (im) {
      if (best) return; var b = im.getBoundingClientRect();
      if (b.top < innerHeight * 0.8 && b.bottom > 0 && b.width > innerWidth * 0.3 && b.height > 160) best = im;
    });
    return best;
  }
  W.addEventListener('pagereveal', function (e) {
    if (RM || !e.viewTransition) return;
    var h = heroImg(); if (!h) return;
    h.style.viewTransitionName = 'td-hero';
    e.viewTransition.finished.then(function () { h.style.viewTransitionName = ''; });
  });

  })();

  /* ---------- the project story: order of the portfolio ---------- */
  /* same order as the homepage; the sixth field is the hiring view (/hire/#…) this work belongs to */
  var P = [
    ['/irbis/', 'IRBIS TR-01', 'A trainer from pattern to mold', 'tl/thumbs/p/irbis.webp', 'Footwear', 'fw'],
    ['/paramo/', 'PÁRAMO', 'What if a city drank like a plant?', 'tl/thumbs/p/paramo.webp', 'Speculative · Houdini', 'md'],
    ['/tres-vueltas/', 'TRES VUELTAS', 'Three pieces, one weave', 'tl/thumbs/p/tres-vueltas.webp', 'Furniture · Simulation', 'md'],
    ['/hilo/', 'HILO FB-01', 'A football boot from one thread', 'tl/thumbs/p/hilo.webp', 'Footwear · Computational', 'fw'],
    ['/pantera/', 'PANTERA', 'A basketball boot, pattern first', 'tl/thumbs/p/pantera.webp', 'Footwear · Pattern', 'fw'],
    ['/jv-pattern-study/', 'JV PATTERN STUDY', 'Three uppers, last to cut parts', 'tl/thumbs/p/jv.webp', 'Footwear · Pattern', 'fw'],
    ['/trama/', 'TRAMA', 'No foam. Just weave.', 'tl/thumbs/p/trama.webp', 'Product · Textile', 'md'],
    ['/tg-01/', 'TG-01 UPPER', 'A home robot dressed like a shoe', 'tl/thumbs/p/tg-01.webp', 'Robotics · Soft goods', 'sg'],
    ['/tg-3/', 'TG-3 GRIPPER', 'Hands for a humanoid', 'tl/thumbs/p/tg-3.webp', 'Robotics · Product', 'sg'],
    ['/rt-03/', 'RT-03 HOME CONTROL', 'Turn it down', 'tl/thumbs/p/rt-03.webp', 'Product', 'md'],
    ['/rt-02/', 'RT-02 ROBOT ARM', 'Teach it by hand', 'tl/thumbs/p/rt-02.webp', 'Product · Robotics', 'md'],
    ['/rt-01/', 'RT-01 TERMINAL', 'A speaker with a face', 'tl/thumbs/p/rt-01.webp', 'Product', 'md'],
    ['/enchufa/', 'ENCHUFA', 'Plug in a shape', 'tl/thumbs/p/enchufa.webp', 'Product · Game', 'md'],
    ['/attractor-systems/', 'ATTRACTOR S-01', 'Distance as a design input', 'tl/thumbs/p/attractor.webp', 'Product · Computational', 'cd'],
    ['/soft-systems/evo/', 'SOFT SYSTEMS EVO', 'An armrest shaped by its load', 'tl/thumbs/p/soft-evo.webp', 'Automotive · Computational', 'cd'],
    ['/soft-systems/', 'SOFT SYSTEMS', 'Nine printable materials, one system', 'tl/thumbs/p/soft-systems.webp', 'Soft goods · 3D printing', 'sg'],
    ['/brosrob/', 'BROSROB V1', 'Three wardrobes for a home robot', 'tl/thumbs/p/brosrob.webp', 'Soft goods · CMF', 'sg'],
    ['/lattice-textiles/', 'LATTICE TEXTILES', 'Eight materials, three colourways', 'tl/thumbs/p/lattice.webp', 'CMF', 'md'],
    ['/texture-lab/', 'TEXTURE LAB', 'Eight recipes, render and flat file', 'tl/thumbs/p/texture-lab.webp', 'CMF · Computational', 'cd'],
    ['/cabina-01/', 'CABINA 01', 'One cabin, eight computed materials', 'tl/thumbs/p/cabina.webp', 'CMF · Automotive', 'md'],
    ['/node-lab/', 'NODE LAB', 'Every bike frame has a hidden pressure point', 'tl/thumbs/p/node-lab.webp', 'Computational', 'cd'],
    ['/pinta-01/', 'LA PINTA', 'A Colombian look, pattern to 3D', 'tl/thumbs/p/pinta.webp', 'Apparel · Pattern', 'sg'],
    ['/jk-harrington/', 'JK-02 HARRINGTON', 'A men’s jacket, body to 3D', 'tl/thumbs/p/jk.webp', 'Apparel · Pattern', 'sg'],
    ['/ohm/', 'OHM-01', 'Zero Resistance · puffer high-top', 'tl/thumbs/p/ohm.webp', 'Footwear · CMF', 'fw'],
    ['/city-shells/', 'CITY SHELLS', '12 cities, one roof', 'tl/thumbs/p/city-shells.webp', 'Computational', 'cd'],
    ['/vuelta/', 'VUELTA', 'A lounge chair from two coils of cord', 'tl/thumbs/p/vuelta.webp', 'Furniture · Textile', 'md'],
    ['/node-kit/', 'NODE KIT', 'Clip-on modular bike parts', 'tl/thumbs/p/node-kit.webp', 'Product', 'md'],
    ['/textile-park/', 'TEXTILE SPACE BALL PARK', 'Play structures from one frame', 'tl/thumbs/p/textile-park.webp', 'Computational', 'cd'],
    ['/found-forms/', 'FOUND FORMS', 'The solver finds the shape', 'tl/thumbs/p/found-forms.webp', 'Computational', 'cd'],
    ['/twisted-lamp/', 'TWISTED RIBBED LAMP', '96 ribs, one twist', 'tl/thumbs/p/twisted-lamp.webp', 'Product', 'cd'],
    ['/maccrystal/', 'MACCRYSTAL', 'Crystallon V3 lattices, ported to Mac', 'tl/thumbs/p/maccrystal.webp', 'Computational tooling', 'cd'],
    ['/wired/', 'WIRED', 'A Grasshopper you can hold', 'tl/thumbs/p/wired.webp', 'Game · Teaching', 'md'],
    ['/brick/', 'BRICK BY BRICK', 'Grasshopper, one LEGO brick at a time', 'tl/thumbs/p/brick.webp', 'Teaching', 'cd'],
    ['/lab/', 'PATTERN + TOOLING LAB', 'How a shoe gets built, part by part', 'pantera/img/og-card.jpg', 'Tooling', 'fw'],
    ['/brosrob/v2/', 'BROSROB V2', 'Stands up', 'brosrob/img/og.jpg', 'Soft goods · CMF', 'sg'],
    ['/robot-perforation/', 'ROBOT PERFORATION', 'A perforated mark for every unit', 'robot-perforation/img/rp__og.jpg?v=6', 'Brand · CMF', 'md'],
    ['/robot-perforation/soft/', 'HOME SOFT', 'Soft-contact CMF for the same robot', 'robot-perforation/img/rp__soft_og.jpg?v=12', 'CMF', 'sg'],
    ['/robot-perforation/system/', 'UNIT SYSTEM', 'A design system for a robot fleet', 'robot-perforation/img/rp__ds_og.jpg?v=5', 'Design system', 'md'],
    ['/synth/', 'SY-5000', '5,000 sounds on your phone', 'tl/thumbs/synth.jpg', 'Interaction', 'md'],
    ['/system/', 'TIGRE SYSTEM V3', 'The design system behind all of it', 'tl/thumbs/system.jpg', 'Design system', 'md'],
    ['/cad-to-ai/', 'CAD TO AI IMAGERY', '7 Rhino renders through Midjourney', 'tl/thumbs/cad-to-ai.jpg', 'AI exploration', 'md'],
    ['/class-to-ai/', 'CLASS FILES TO AI', '35 Cademy builds through Midjourney', 'tl/thumbs/class-to-ai.jpg', 'AI exploration', 'md'],
    ['/mosh/', 'I MELTED MY OWN BRAND', 'Brand self-study: 24 tests, four kept', 'tl/thumbs/mosh.webp', 'Brand · Identity', 'md'],
    ['/irbis-kontext/', 'IRBIS × KONTEXT', 'One render, eight material stories', 'tl/thumbs/irbis-kontext.jpg', 'AI exploration · CMF', 'md'],
    ['/play/', 'BUILT FOR PLAY', 'I think through making', 'tl/thumbs/play.jpg', 'About', 'md'],
    ['/talus/', 'TALUS HP-01', 'Women’s wet-rock trail runner', 'tl/thumbs/p/talus.webp', 'Footwear', 'fw'],
    ['/talus/techpack/', 'TALUS · TECH PACK', 'Factory-ready package for HP-01', 'talus/techpack/img/og.jpg', 'Footwear', 'fw'],
    ['/talus/hp02/', 'TALUS HP-02', 'Second concept, same lab', 'talus/hp02/img/og.jpg', 'Footwear', 'fw'],
    ['/talus/hp03/', 'TALUS HP-03', 'Final concept', 'talus/hp03/img/og.jpg', 'Footwear', 'fw']
  ];
  var idx = -1; P.forEach(function (p, i) { if ((path === p[0] || path.slice(-p[0].length) === p[0]) && (idx < 0 || p[0].length > P[idx][0].length)) idx = i; });
  var LITE = d.currentScript && d.currentScript.hasAttribute('data-lite');/* rail, index and prefetch only: the page keeps its own motion */

  /* ---------- styles ---------- */
  var css = [
    ':root{--tl-ease:cubic-bezier(.2,.7,.1,1)}',
    '.tl-rail{--tl-acc:color-mix(in oklab,var(--tl-acc-src) 72%,#fff)}',
    '@view-transition{navigation:auto}',
    '::view-transition-old(root){animation:tl-vt-out .5s cubic-bezier(.7,0,.3,1) both}',
    '::view-transition-new(root){animation:tl-vt-in .62s cubic-bezier(.7,0,.2,1) both}',
    '@keyframes tl-vt-out{to{transform:scale(.94) translateY(-2%);opacity:.35;filter:blur(2px)}}',
    '@keyframes tl-vt-in{from{clip-path:inset(100% 0 0 0 round 28px 28px 0 0);transform:translateY(8%)}to{clip-path:inset(0 0 0 0 round 0);transform:none}}',
    '::view-transition-group(td-bar){animation-duration:.5s;z-index:3}',
    '::view-transition-group(td-hero){animation-duration:.7s;animation-timing-function:cubic-bezier(.7,0,.2,1);z-index:2}',
    '::view-transition-old(td-hero),::view-transition-new(td-hero){height:100%;object-fit:cover;overflow:clip}',
    '.tl-skip{position:fixed;left:12px;top:-60px;z-index:2147483000;background:#0a0a0a;color:#fff;font:600 13px/1 ui-monospace,Menlo,monospace;letter-spacing:.08em;padding:12px 16px;border:2px solid var(--tl-acc);border-radius:4px;text-decoration:none;transition:top .2s}',
    '.tl-skip:not(:focus){clip-path:inset(50%);width:1px;height:1px;overflow:hidden;white-space:nowrap;padding:0;border:0}','.tl-skip:focus{top:12px}',
    ':focus-visible{outline:2px solid var(--tl-acc);outline-offset:3px}',
    '.tl-prog{position:fixed;left:0;top:0;height:2px;width:100%;transform-origin:0 50%;transform:scaleX(0);background:var(--tl-acc);z-index:2147482000;pointer-events:none}',
    '.tl-hov{box-shadow:inset 0 -2px 0 var(--tl-acc)!important;transition:box-shadow .2s}',
    '.tl-rv{opacity:0;transform:translate3d(0,22px,0);transition:opacity .8s var(--tl-ease),transform .9s var(--tl-ease);transition-delay:var(--tl-d,0s)}',
    '.tl-rv.tl-in{opacity:1;transform:none}',
    '.tl-wipe{clip-path:inset(0 0 100% 0);transition:clip-path 1.1s var(--tl-ease);transition-delay:var(--tl-d,0s)}',
    '.tl-wipe.tl-in{clip-path:inset(0 0 0 0)}',
    '.tl-h1{animation:tl-rise 1.1s var(--tl-ease) both .1s}',
    '@keyframes tl-rise{from{clip-path:inset(0 0 100% 0);transform:translateY(.25em)}to{clip-path:inset(-10% -5% -10% -5%);transform:none}}',
    '.tl-tick{position:relative}',
    '.tl-tick::before{content:"";position:absolute;left:0;top:-.55em;height:2px;width:0;background:var(--tl-acc);transition:width .9s var(--tl-ease) .15s}',
    '.tl-tick.tl-in::before{width:42px}',
    '.tl-mood{position:relative;z-index:1;height:clamp(260px,52vh,560px);overflow:hidden;background:#0B0B0C;color:#F2EEE6;isolation:isolate}',
    '.tl-mood .tl-mm{position:absolute;inset:-8% 0;width:100%;height:116%;object-fit:cover;will-change:transform;transform:translate3d(0,0,0) scale(1.08)}',
    '.tl-mood::after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(11,11,12,.78) 0%,rgba(11,11,12,.25) 45%,rgba(11,11,12,0) 70%),linear-gradient(180deg,rgba(11,11,12,.35),rgba(11,11,12,0) 30%,rgba(11,11,12,0) 70%,rgba(11,11,12,.55));z-index:1;pointer-events:none}',
    '.tl-mood .tl-mg{position:absolute;inset:0;z-index:1;pointer-events:none;background-image:linear-gradient(rgba(255,255,255,.05) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.05) 1px,transparent 1px);background-size:28px 28px;-webkit-mask:linear-gradient(90deg,#000,transparent 60%);mask:linear-gradient(90deg,#000,transparent 60%)}',
    '.tl-mood .tl-mt{position:absolute;left:clamp(16px,5vw,72px);bottom:clamp(18px,4vw,44px);z-index:2;max-width:min(560px,80vw)}',
    '.tl-mood .tl-mt p{margin:0;font:800 clamp(28px,4.6vw,64px)/.92 var(--disp,var(--font-head,Inter,system-ui,sans-serif));text-transform:uppercase;letter-spacing:-.005em;color:#F2EEE6;clip-path:inset(0 0 100% 0);transform:translateY(18px);transition:clip-path 1s cubic-bezier(.2,.7,.2,1),transform 1s cubic-bezier(.2,.7,.2,1)}',
    '.tl-mood.tl-in .tl-mt p{clip-path:inset(0 0 -10% 0);transform:none}',
    '.tl-mood .tl-mk{display:block;margin-bottom:12px;font:700 10px/1 "JetBrains Mono",ui-monospace,monospace;letter-spacing:.16em;text-transform:uppercase;color:var(--tl-acc-l,#FF5A26)}',
    '.tl-mood .tl-mc{position:absolute;right:16px;bottom:12px;z-index:2;font:500 10px/1 "JetBrains Mono",ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:#F2EEE6;opacity:.55}',
    '.tl-mood .tl-mx{position:absolute;right:16px;top:14px;z-index:2;font:500 10px/1 "JetBrains Mono",ui-monospace,monospace;letter-spacing:.14em;color:#F2EEE6;opacity:.55}',
    '@media(prefers-reduced-motion:reduce){.tl-mood .tl-mm{transform:none!important}.tl-mood .tl-mt p{clip-path:none;transform:none;transition:none}}',
    '.tl-film{position:relative;z-index:2;background:#0B0B0C;color:#F2EEE6;padding:clamp(22px,4vw,56px) clamp(16px,5vw,72px)}',
    '.tl-film .tl-fw{max-width:1280px;margin:0 auto}',
    '.tl-film .tl-k{align-items:center;font:700 11px/1.2 "JetBrains Mono",ui-monospace,monospace;letter-spacing:.16em;text-transform:uppercase;color:#A8A39A;display:flex;justify-content:space-between;gap:12px;margin-bottom:12px}',
    '.tl-film .tl-k b{color:var(--tl-acc-l,#FF5A26);font-weight:700}',
    '.tl-film figure{margin:0;position:relative;border:1px solid #2A2A2C;border-radius:6px;overflow:hidden;background:#000}',
    '.tl-film video{display:block;width:100%;height:auto;aspect-ratio:16/9}',
    '.tl-film button{margin-left:12px;font:700 11px/1 "JetBrains Mono",ui-monospace,monospace;letter-spacing:.12em;background:rgba(11,11,12,.8);color:#F2EEE6;border:1px solid rgba(242,238,230,.6);padding:8px 10px;border-radius:3px;cursor:pointer}',
    '.tl-film button:hover{background:var(--tl-acc-src);color:#0B0B0C;border-color:transparent}',
    '.tl-hire{position:relative;z-index:5;background:#FF5A1F;color:#0B0B0C;font-family:Inter,ui-sans-serif,system-ui,sans-serif;padding:clamp(28px,4vw,52px) clamp(20px,5vw,72px);flex:0 0 100%;grid-column:1/-1;width:100%;box-sizing:border-box}',
    '.tl-hire *{box-sizing:border-box}.tl-hw{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:24px 48px;align-items:end}',
    '.tl-hk{margin:0;font:700 12px/1.3 "JetBrains Mono",ui-monospace,monospace;letter-spacing:.1em;color:#0B0B0C}.tl-ht{margin:10px 0 10px;font:900 clamp(30px,4vw,58px)/.95 Inter,ui-sans-serif,system-ui,sans-serif;letter-spacing:-.03em;color:#0B0B0C;text-wrap:balance}.tl-hs{margin:0;font-size:17px;line-height:1.45;font-weight:500;max-width:46ch;color:#0B0B0C}',
    '.tl-hb{display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px}.tl-hire .tl-hb a{display:flex;align-items:center;justify-content:center;text-align:center;min-height:48px;padding:10px 12px;border:2px solid #0B0B0C;font:700 12.5px/1.2 "JetBrains Mono",ui-monospace,monospace;letter-spacing:.04em;color:#0B0B0C;text-decoration:none;transition:background .2s,color .2s}.tl-hire .tl-hb a.p{grid-column:1/-1;background:#0B0B0C;color:#F2EEE6;min-height:56px;font-size:14px}.tl-hire .tl-hb a:hover{background:#0B0B0C;color:#F2EEE6}.tl-hire .tl-hb a.p:hover{background:#F2EEE6;color:#0B0B0C}.tl-hire a:focus-visible{outline:3px solid #0B0B0C;outline-offset:3px}',
    '@media(max-width:860px){.tl-hw{grid-template-columns:1fr}}@media(max-width:480px){.tl-hb{grid-template-columns:1fr 1fr}.tl-hb a:last-child{grid-column:1/-1}}@media print{.tl-hire{display:none!important}}',
    /* story rail */
    '.tl-rail{position:relative;z-index:5;background:#0B0B0C;color:#F2EEE6;font-family:Inter,ui-sans-serif,system-ui,sans-serif;padding:56px clamp(20px,5vw,72px) 40px;margin-top:0;border-top:1px solid #2A2A2C;overflow:hidden}',
    '.tl-rail *{box-sizing:border-box}',
    'body>.tl-rail{flex:0 0 100%;width:100%;grid-column:1/-1;align-self:stretch}',
    '.tl-rail .tl-k{font:500 11px/1.2 "JetBrains Mono",ui-monospace,Menlo,monospace;letter-spacing:.14em;text-transform:uppercase;color:#A8A39A}',
    '.tl-rail .tl-k b{color:var(--tl-acc);font-weight:700;display:inline;font-size:inherit}',
    '.tl-rail .tl-row{display:grid;grid-template-columns:1fr 1.5fr;align-items:start!important;gap:clamp(16px,3vw,40px);margin-top:18px;align-items:stretch}',
    '@media(max-width:760px){.tl-rail .tl-row{grid-template-columns:1fr}}',
    '.tl-rail a{color:inherit;text-decoration:none}',
    '.tl-card{position:relative;display:flex;flex-direction:column;border:1px solid #2A2A2C;border-radius:6px;overflow:hidden;background:#121214;transition:border-color .3s,transform .5s var(--tl-ease)}',
    '.tl-card:hover,.tl-card:focus-visible{border-color:var(--tl-acc);transform:translateY(-3px)}',
    '.tl-card .tl-im{display:block;aspect-ratio:16/8;overflow:hidden;background:#1a1a1c;border-bottom:1px solid #2A2A2C}',
    '.tl-card img{display:block;width:100%;height:100%;object-fit:cover;transition:transform 1.2s var(--tl-ease),filter .5s;filter:saturate(.9)}',
    '.tl-card:hover img{transform:scale(1.05);filter:saturate(1.05)}',
    '.tl-card .tl-tx{display:flex;flex-direction:column;padding:18px 20px 20px}',
    '.tl-card .tl-t{font:400 clamp(28px,3.6vw,52px)/.95 Anton,Impact,Inter,sans-serif;letter-spacing:.01em;text-transform:uppercase;margin:10px 0 6px}',
    '.tl-card .tl-s{font-size:15px;line-height:1.4;color:#D8D3CA;max-width:42ch}',
    '.tl-card .tl-go{display:inline-flex;align-items:center;gap:10px;margin-top:14px;font:700 12px/1 "JetBrains Mono",ui-monospace,monospace;letter-spacing:.14em;color:var(--tl-acc)}',
    '.tl-card .tl-go i{display:inline-block;width:28px;height:2px;background:currentColor;transition:width .4s var(--tl-ease)}',
    '.tl-card:hover .tl-go i{width:48px}',
    '.tl-card.tl-prev .tl-t{font-size:clamp(24px,2.4vw,34px)}',
    '.tl-card.tl-prev .tl-im{aspect-ratio:16/10}',
    '.tl-foot{display:flex;flex-wrap:wrap;gap:10px 24px;justify-content:space-between;align-items:center;margin-top:28px;padding-top:18px;border-top:1px solid #2A2A2C}',
    '.tl-foot a{font:600 12px/1 "JetBrains Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:#F2EEE6;padding:8px 0;border-bottom:1px solid transparent;transition:border-color .25s,color .25s}',
    '.tl-foot a:hover{color:var(--tl-acc);border-color:var(--tl-acc)}',
    '.tl-foot-ix{color:var(--tl-acc)!important}html:not(.tl-has-ix) .tl-foot-ix{display:none}',
    '.tl-dots{display:flex;gap:4px;flex-wrap:wrap;margin-top:6px}',
    '.tl-dots a{display:block;width:14px;height:4px;padding:10px 0;box-sizing:content-box!important;background:#2A2A2C;background-clip:content-box;border-radius:1px;transition:background .25s,width .3s var(--tl-ease)}',
    '.tl-dots a:hover{background-color:#6b675f}',
    '.tl-dots a[aria-current]{background-color:var(--tl-acc);width:28px}',
    '@media (prefers-reduced-motion:reduce){.tl-rv,.tl-wipe,.tl-h1{opacity:1!important;transform:none!important;clip-path:none!important;animation:none!important;transition:none!important}::view-transition-old(root),::view-transition-new(root),::view-transition-group(*){animation:none!important}.tl-prog{display:none}}',
    /* project index (⌘K) */
    '.tl-ix-b{position:fixed;right:max(16px,env(safe-area-inset-right));bottom:max(16px,env(safe-area-inset-bottom));z-index:60;display:inline-flex;align-items:center;gap:10px;min-height:44px;padding:0 14px 0 12px;border:1px solid #3A3A3C;border-radius:999px;background:rgba(11,11,12,.88);color:#F2EEE6;font:700 11px/1 "JetBrains Mono",ui-monospace,Menlo,monospace;letter-spacing:.14em;cursor:pointer;backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);box-shadow:0 8px 24px rgba(0,0,0,.25);opacity:0;transform:translateY(12px);pointer-events:none;transition:opacity .3s,transform .4s var(--tl-ease),border-color .2s}',
    '.tl-ix-b.tl-l{right:auto;left:max(16px,env(safe-area-inset-left))}',
    '.tl-ix-b.on{opacity:1;transform:none;pointer-events:auto}.tl-ix-b:hover,.tl-ix-b:focus-visible{border-color:var(--tl-acc-src)}',
    '.tl-ix-b i{display:grid;grid-template-columns:repeat(3,4px);gap:2px}.tl-ix-b i u{display:block;width:4px;height:4px;background:#F2EEE6}.tl-ix-b i u:nth-child(5){background:var(--tl-acc-src)}',
    '.tl-ix-b kbd{font:inherit;color:#8F8A80;border:1px solid #3A3A3C;border-radius:4px;padding:3px 5px;letter-spacing:.04em}',
    '@media (hover:none){.tl-ix-b kbd{display:none}}',
    /* compact: after a moment the pill shrinks to its 44 px grid icon so it never sits over tables or text; it opens again on a new section, hover or focus */
    '.tl-ix-b.tl-mini{width:44px;padding:0;gap:0;justify-content:center}.tl-ix-b.tl-mini .tl-ix-t,.tl-ix-b.tl-mini .tl-ix-sec,.tl-ix-b.tl-mini kbd{display:none}',
    '.tl-ix-sec{max-width:min(34vw,280px);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:#A8A39A;font-weight:600;padding-left:10px;border-left:1px solid #3A3A3C}',
    '@media(max-width:600px){.tl-ix-sec{max-width:46vw}.tl-ix-b.tl-l .tl-ix-sec{display:none}}',
    '.tl-ix{position:fixed;inset:0;z-index:2147483000;display:none;align-items:flex-start;justify-content:center;padding:min(10vh,80px) 16px 16px;background:rgba(5,5,6,.62);backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px)}',
    '.tl-ix.on{display:flex}',
    '.tl-ix *{box-sizing:border-box}',
    '.tl-ix-p{width:min(760px,100%);max-height:min(78vh,760px);display:flex;flex-direction:column;background:#0B0B0C;color:#F2EEE6;border:1px solid #2A2A2C;border-radius:10px;overflow:hidden;font-family:Inter,ui-sans-serif,system-ui,sans-serif;box-shadow:0 30px 80px rgba(0,0,0,.5);background-image:linear-gradient(rgba(242,238,230,.035) 1px,transparent 1px),linear-gradient(90deg,rgba(242,238,230,.035) 1px,transparent 1px);background-size:24px 24px;animation:tlIx .28s var(--tl-ease)}',
    '@keyframes tlIx{from{opacity:0;transform:translateY(-8px) scale(.985)}}',
    '.tl-ix-h{display:flex;align-items:center;gap:12px;padding:14px 16px;border-bottom:1px solid #2A2A2C}',
    '.tl-ix-h b{font:700 10px/1 "JetBrains Mono",ui-monospace,monospace;letter-spacing:.16em;color:var(--tl-acc-src);white-space:nowrap}',
    '.tl-ix-h input::-webkit-search-cancel-button{display:none}',
    '.tl-ix-h input{flex:1;min-width:0;background:transparent;border:0;outline:0;color:#F2EEE6;font:500 18px/1.2 Inter,ui-sans-serif,system-ui,sans-serif;padding:6px 0}',
    '.tl-ix-h input::placeholder{color:#6b675f}',
    '.tl-ix-h button{all:unset;cursor:pointer;font:700 10px/1 "JetBrains Mono",ui-monospace,monospace;letter-spacing:.12em;color:#A8A39A;border:1px solid #3A3A3C;border-radius:4px;padding:7px 8px}',
    '.tl-ix-h button:focus-visible{outline:2px solid var(--tl-acc-src);outline-offset:2px}',
    '.tl-ix-l{list-style:none;margin:0;padding:8px;overflow-y:auto;overscroll-behavior:contain}',
    '.tl-ix-l li{margin:0}',
    '.tl-ix-l a{display:grid;grid-template-columns:28px 64px minmax(0,1fr) auto;align-items:center;gap:12px;padding:8px 10px;border-radius:6px;color:inherit;text-decoration:none;border:1px solid transparent}',
    '.tl-ix-l a[aria-selected=true]{background:#17171A;border-color:#3A3A3C}',
    '.tl-ix-l a[aria-current] .tl-ix-n{color:var(--tl-acc-src)}',
    '.tl-ix-n{font:700 11px/1 "JetBrains Mono",ui-monospace,monospace;color:#6b675f}',
    '.tl-ix-l img{display:block;width:64px;height:40px;object-fit:cover;border-radius:3px;background:#1a1a1c}',
    '.tl-ix-t{display:block;font:700 15px/1.15 Inter,ui-sans-serif,system-ui,sans-serif;letter-spacing:.01em;text-transform:uppercase;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}',
    '.tl-ix-s{display:block;font-size:13px;line-height:1.3;color:#A8A39A;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:3px}',
    '.tl-ix-c{font:600 9.5px/1 "JetBrains Mono",ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:#8F8A80;border:1px solid #2A2A2C;border-radius:3px;padding:5px 6px;white-space:nowrap}',
    '.tl-ix-l .tl-ix-q a{grid-template-columns:28px minmax(0,1fr) auto}',
    '.tl-ix-g{font:700 9.5px/1 "JetBrains Mono",ui-monospace,monospace;letter-spacing:.16em;color:#6b675f;padding:12px 10px 6px}',
    '.tl-ix-e{padding:28px 10px;color:#A8A39A;font-size:14px}',
    '.tl-ix-f{display:flex;gap:16px;flex-wrap:wrap;padding:10px 16px;border-top:1px solid #2A2A2C;font:600 9.5px/1 "JetBrains Mono",ui-monospace,monospace;letter-spacing:.12em;color:#6b675f}',
    '.tl-ix-f kbd{font:inherit;color:#A8A39A;border:1px solid #3A3A3C;border-radius:3px;padding:2px 4px;margin-right:4px}',
    '@media(max-width:600px){.tl-ix{padding:12px}.tl-ix-p{max-height:86vh}.tl-ix-l a{grid-template-columns:52px minmax(0,1fr)}.tl-ix-l img{width:52px;height:36px}.tl-ix-n,.tl-ix-c{display:none}.tl-ix-l .tl-ix-q a{grid-template-columns:minmax(0,1fr) auto}.tl-ix-f{display:none}}',
    '@media (prefers-reduced-motion:reduce){.tl-ix-p{animation:none}.tl-ix-b{transition:none}}',
    '@media print{.tl-ix,.tl-ix-b{display:none!important}}',
    '@media print{.tl-rail,.tl-prog,.tl-skip{display:none!important}}'
  ].join('\n');
  var st = d.createElement('style'); st.id = 'tigre-layer'; st.textContent = css; d.head.appendChild(st);

  function ready(fn) { if (d.readyState !== 'loading') fn(); else d.addEventListener('DOMContentLoaded', fn); }

  ready(function () {
    var body = d.body; if (!body) return;

    /* ---------- landmark + skip link ---------- */
    var main = d.querySelector('main,[role=main]');
    if (!main) {
      var h1 = d.querySelector('h1');
      var c = h1;
      while (c && c.parentElement && c.parentElement !== body) c = c.parentElement;
      if (c && c !== body && !/^(HEADER|NAV|FOOTER)$/.test(c.tagName)) { c.setAttribute('role', 'main'); main = c; }
    }
    if (main && !main.id) main.id = 'main';
    if (main && !d.querySelector('a[href="#' + main.id + '"]')) {
      var sk = d.createElement('a'); sk.className = 'tl-skip'; sk.href = '#' + main.id; sk.textContent = 'SKIP TO CONTENT';
      if (!main.hasAttribute('tabindex')) main.setAttribute('tabindex', '-1');
      body.insertBefore(sk, body.firstChild);
      sk.addEventListener('click', function (e) { e.preventDefault(); main.focus({ preventScroll: true }); main.scrollIntoView({ block: 'start' }); });/* never through the hash: /full/ routes on it */
    }


    /* ---------- a11y patches: unlabeled inputs, keyboard-unreachable scroll regions ---------- */
    setTimeout(function () {
      d.querySelectorAll('input:not([type=hidden]),select,textarea').forEach(function (el) {
        if (el.getAttribute('aria-label') || el.getAttribute('aria-labelledby') || (el.labels && el.labels.length) || el.title) return;
        var t = el.placeholder || (el.closest('label,div,li') && (el.closest('label,div,li').textContent || '').trim().slice(0, 40)) || el.name || el.id || 'Control';
        el.setAttribute('aria-label', t);
      });
      d.querySelectorAll('span[aria-label],b[aria-label],i[aria-label],em[aria-label],strong[aria-label],p[data-split][aria-label]').forEach(function (el) { if (el.getAttribute('role') || el.querySelector('a,button,input,select,textarea')) return; if ([].every.call(el.children, function (c) { return c.getAttribute('aria-hidden') === 'true' || !c.textContent.trim() || el.tagName === 'P'; })) el.setAttribute('role', 'img'); });
      d.querySelectorAll('body *').forEach(function (el) {
        if (el.hasAttribute('tabindex') || el.closest('.tl-rail')) return;
        var c = getComputedStyle(el); if (!/auto|scroll/.test(c.overflowX + c.overflowY)) return;
        if (el.scrollHeight <= el.clientHeight + 2 && el.scrollWidth <= el.clientWidth + 2) return;
        if (el.querySelector('a[href],button,input,select,textarea,[tabindex]')) return;
        el.setAttribute('tabindex', '0'); if (!el.getAttribute('role')) el.setAttribute('role', 'region');
        if (!el.getAttribute('aria-label')) { var h = el.querySelector('h2,h3,h4,figcaption,caption'); el.setAttribute('aria-label', h ? h.textContent.trim().slice(0, 60) : 'Scrollable content'); }
      });
    }, 1500);

    /* ---------- scroll progress ---------- */
    var pr = d.createElement('div'); pr.className = 'tl-prog'; pr.setAttribute('aria-hidden', 'true'); body.appendChild(pr);
    var tick = false;
    function prog() { tick = false; var h = de.scrollHeight - innerHeight; pr.style.transform = 'scaleX(' + (h > 0 ? Math.min(1, scrollY / h) : 0) + ')'; }
    addEventListener('scroll', function () { if (!tick) { tick = true; requestAnimationFrame(prog); } }, { passive: true });
    prog();

    /* ---------- story rail (next / previous project) ---------- */
    if (idx >= 0 && !d.querySelector('.tl-rail') && !/\/synth\//.test(path) && !d.querySelector('[data-tl-norail]')) {
      var MAIN = 31, nx = P[idx === MAIN - 1 ? 0 : (idx + 1) % P.length], pv = P[idx === 0 ? MAIN - 1 : idx - 1];/* the 31 main projects loop; extras follow after them */
      var rail = d.createElement('nav'); rail.className = 'tl-rail'; rail.setAttribute('aria-label', 'More projects');
      var dots = P.map(function (p, i) { return '<a href="' + BASE + p[0].slice(1) + '" title="' + p[1] + '"' + (i === idx ? ' aria-current="page"' : '') + '><span style="position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)">' + p[1] + '</span></a>'; }).join('');
      function card(p, cls, label) {
        return '<a class="tl-card ' + cls + '" href="' + BASE + p[0].slice(1) + '"><span class="tl-im"><img src="' + BASE + p[3] + '" alt="" loading="lazy" decoding="async"></span><span class="tl-tx">' +
          '<span class="tl-k">' + label + ' · ' + p[4] + '</span><span class="tl-t">' + p[1] + '</span><span class="tl-s">' + p[2] + '</span>' +
          '<span class="tl-go">' + (cls === 'tl-prev' ? 'BACK' : 'KEEP GOING') + ' <i></i></span></span></a>';
      }
      rail.innerHTML = '<div class="tl-k"><b>' + String(idx + 1).padStart(2, '0') + '</b> / ' + String(P.length).padStart(2, '0') + ' · TIGRE STUDIO · HENRY ORTEGA</div>' +
        '<div class="tl-dots">' + dots + '</div>' +
        '<div class="tl-row">' + card(pv, 'tl-prev', 'PREVIOUS') + card(nx, 'tl-next', 'NEXT PROJECT') + '</div>' +
        '<div class="tl-foot"><a href="' + BASE + '">← ALL WORK</a><a href="#" class="tl-foot-ix">INDEX · ALL ' + String(P.length).padStart(2, '0') + ' PROJECTS</a><a href="' + BASE + 'hire/">HIRE HENRY</a><a href="' + BASE + 'system/">TIGRE SYSTEM</a><a href="https://wa.me/19712170821?text=Hi%20Henry%2C%20I%27d%20like%20to%20talk%20about%20a%20project%20with%20Tigre%20Studio." target="_blank" rel="noopener">WHATSAPP</a><a href="' + BASE + 'contact/">CONTACT →</a></div>';
      /* hiring strip: the same offer at the end of every project, matched to the work just seen */
      var H = { fw: ['FOOTWEAR', 'Footwear-Development', 'Footwear'], sg: ['SOFT GOODS', 'Soft-Goods', 'Soft-Goods'], md: ['PRODUCT, CMF + GRAPHICS', 'Multidisciplinary-Design', 'Product-CMF'], cd: ['COMPUTATIONAL DESIGN', 'Computational-Design', 'Computational'] }[P[idx][5]];
      var hs = d.createElement('section'); hs.className = 'tl-hire'; hs.setAttribute('aria-label', 'Hire Henry Ortega');
      hs.innerHTML = '<div class="tl-hw"><div><p class="tl-hk">HIRING FOR ' + H[0] + '?</p><p class="tl-ht">HENRY ORTEGA MADE THIS.</p><p class="tl-hs">16.5 years at Nike, from concept to the factory floor. Available now, in Portland or relocating.</p></div>' +
        '<div class="tl-hb"><a class="p" href="' + BASE + 'hire/#' + P[idx][5] + '">SEE HIS WORK IN 60 SECONDS →</a><a href="mailto:ortegatohenry@gmail.com?subject=' + encodeURIComponent('Role for Henry Ortega · saw ' + P[idx][1]) + '">EMAIL HENRY</a><a href="' + BASE + 'downloads/Henry-Ortega-Resume-' + H[1] + '.pdf" download>RÉSUMÉ ↓</a><a href="' + BASE + 'downloads/Henry-Ortega-Portfolio-' + H[2] + '.pdf" download>PORTFOLIO PDF ↓</a></div></div>';
      if (!/\/robot-perforation\//.test(path)) body.appendChild(hs); body.appendChild(rail);
      if ('IntersectionObserver' in W) { var onEnd = {}; var eo = new IntersectionObserver(function (es) { es.forEach(function (e) { onEnd[e.target.className] = e.isIntersecting; }); var n = d.querySelector('.tdn'); if (n) n.style.visibility = Object.keys(onEnd).some(function (k) { return onEnd[k]; }) ? 'hidden' : ''; }); [hs, rail].forEach(function (e) { if (e.isConnected) eo.observe(e); }); }/* the floating role note steps aside for the strip */
      d.querySelectorAll('.tsk').forEach(function (e) { e.style.display = 'none'; });/* the older kit pager says the same thing */
    }


    /* ---------- project index: ⌘K / Ctrl+K / "/" or the INDEX pill (opt out: data-tl-noindex) ---------- */
    if (!d.querySelector('[data-tl-noindex]') && !/\/(synth|robot-perforation|full)\/|\/deck\//.test(path) && path.replace(BASE.replace(/^https?:\/\/[^/]+/, ''), '') !== '') (function () {
      var X = [['full/#p11', 'TUNED AIR', 'Tech packs for a new Air platform', 'img/ta__key1.webp', 'Footwear · Docs'],
        ['full/#hestia', 'HESTIA', 'A knitted skin for a home robot', 'img/hs__hero.webp', 'Soft goods · CMF'],
        ['full/#knit-nodes', 'KNIT NODES', 'Robot joints wrapped in knit', 'img/kn__01_hero.webp', 'Computational textiles'],
        ['full/#arepa-ai', 'AREPA.AI', 'A raytraced brand campaign', 'img/ar__still_hero.webp', 'Brand · Render'],
        ['full/#parametric-keypad', 'PARAMETRIC KEYPAD', 'A macro pad with a grown Voronoi shell', 'img/kp__render.webp', 'Product · Electronics']];
      var TOOLS = {"trama/":"cad as code with claude substance 3d stager blender javascript concept, textile design, weave, industrial design, cmf, bike, saddle, renders","talus/hp03/":"python blender three.js concept, last, running geometry, upper, lattice midsole, optimisation, tech pack","ohm/":"blender python with claude vizcom concept, cmf, every design round","pantera/":"rhino python with claude pattern engineering","tg-3/":"blender python openusd gripper design, wrist interface, cmf, renders","brosrob/":"rhino 9 rhino python rhino model, cmf, rhino python material pipeline, interactive site","enchufa/":"cad as code with claude blender javascript concept, product design, packaging, campaign, storyboard, cost model, playable web game","wired/":"claude design javascript rhino 9 grasshopper concept, product design, packaging, card system, app ux, playable web game","brick/":"javascript svg canvas rhino 9 grasshopper writing, illustration, interaction design, front-end","node-lab/":"rhino 9 grasshopper karamba3d three.js grasshopper definition, karamba analysis, data visualisation, interactive site","twisted-lamp/":"rhino 9 grasshopper three.js grasshopper definition, product design, locked client tool, user guide, interactive site","city-shells/":"rhino 9 grasshopper karamba3d galapagos grasshopper definition, karamba analysis, design","maccrystal/":"rhino 9 grasshopper crystallon v3 c# cmake tetgen","node-kit/":"rhino 9 grasshopper karamba3d three.js concept, sketch to vector to 3d, clip interface design, configurator site","found-forms/":"rhino 9 grasshopper kangaroo 2 anemone vizcom every grasshopper definition, the cmf and the vizcom direction","attractor-systems/":"rhino 9 grasshopper vizcom grasshopper fields, fabrication specs, vizcom direction, live interactive field","cad-to-ai/":"rhino 9 grasshopper blender keyshot midjourney v9 renders, prompts, curation and the honest what-held / what-drifted notes","textile-park/":"rhino 9 grasshopper karamba3d kangaroo2 galapagos grasshopper definition, karamba and kangaroo analysis, interactive site","robot-perforation/":"rhino 9 c# vizcom python rhino model, mark system, brand","full/#p11":"cad and documentation pipeline manuals and tech packs, end to end","full/#hestia":"rhino 9 grasshopper cmf, soft goods, 3d","full/#arepa-ai":"rhino 9 blender cycles brand, art direction, 3d","full/#sy-5000":"web audio arduino blender product design, interface, hardware concept, 3d","full/#parametric-keypad":"rhino 9 grasshopper product design, grasshopper","talus/":"python blender three.js concept, last, running geometry, upper, lattice midsole, optimisation, tech pack","full/#knit-nodes":"grasshopper python knit textiles cmf","full/#world-logos-3d":"rhino 9 grasshopper blender"};
      function tk(path) { return TOOLS[path.replace(/^\//, '')] || ''; }
      var Q = [['Home · Tigre Field', BASE], ['Full portfolio', BASE + 'full/'], ['Hire Henry', BASE + 'hire/'], ['Tigre System', BASE + 'system/']];
      var ov = d.createElement('div'); ov.className = 'tl-ix'; ov.setAttribute('role', 'dialog'); ov.setAttribute('aria-modal', 'true'); ov.setAttribute('aria-label', 'Project index');
      ov.innerHTML = '<div class="tl-ix-p"><div class="tl-ix-h"><b>INDEX · ' + String(P.length + X.length).padStart(2, '0') + '</b><input type="search" placeholder="Jump to a project, tool or discipline…" aria-label="Search projects" autocomplete="off" spellcheck="false"><button type="button" aria-label="Close">ESC</button></div><ul class="tl-ix-l" role="listbox" aria-label="Projects"></ul><div class="tl-ix-f"><span><kbd>↑</kbd><kbd>↓</kbd>MOVE</span><span><kbd>↵</kbd>OPEN</span><span><kbd>ESC</kbd>CLOSE</span><span><kbd>⌘K</kbd>TOGGLE</span></div></div>';
      var inp = ov.querySelector('input'), ul = ov.querySelector('ul'), sel = 0, last = null;
      /* sections of this page: h2s (ids added when missing), so the index also jumps within long case studies */
      var S = [];
      d.querySelectorAll('main h2, [role=main] h2, body > section h2, article h2').forEach(function (h) {
        if (S.length > 40 || h.closest('.tl-rail,.tl-ix,nav,footer,[aria-hidden=true]')) return;
        var t = (h.textContent || '').replace(/\s+/g, ' ').trim(); if (!t || t.length > 90 || h.getBoundingClientRect().height === 0) return;
        if (S.some(function (x) { return x[0] === t; })) return;
        var el = h.closest('section[id]') || h;
        if (!el.id) el.id = 'tl-s-' + t.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 40);
        S.push([t, el]);
      });
      function esc(t) { return String(t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
      function draw() {
        var q = inp.value.trim().toLowerCase(), h = '', n = 0;
        var hits = P.map(function (p, i) { return [p, i]; }).filter(function (x) { return !q || (x[0][1] + ' ' + x[0][2] + ' ' + x[0][4] + ' ' + tk(x[0][0])).toLowerCase().indexOf(q) >= 0; });
        var ss = S.filter(function (x) { return !q || x[0].toLowerCase().indexOf(q) >= 0; });
        if (ss.length) h += '<li class="tl-ix-g" role="presentation">ON THIS PAGE · ' + ss.length + ' SECTIONS</li>' + ss.map(function (x) { return '<li class="tl-ix-q"><a role="option" href="#' + x[1].id + '" data-sec="1"><span class="tl-ix-n">§</span><span class="tl-ix-t">' + esc(x[0]) + '</span><span class="tl-ix-c">JUMP</span></a></li>'; }).join('');
        if (hits.length) h += '<li class="tl-ix-g" role="presentation">' + (q ? hits.length + ' MATCH' + (hits.length > 1 ? 'ES' : '') : 'ALL PROJECTS · IN STORY ORDER') + '</li>';
        hits.forEach(function (x) { var p = x[0], i = x[1];
          h += '<li><a role="option" href="' + BASE + p[0].slice(1) + '"' + (i === idx ? ' aria-current="page"' : '') + '><span class="tl-ix-n">' + String(i + 1).padStart(2, '0') + '</span><img src="' + BASE + p[3] + '" alt="" loading="lazy" decoding="async"><span><span class="tl-ix-t">' + esc(p[1]) + '</span><span class="tl-ix-s">' + esc(p[2]) + '</span></span><span class="tl-ix-c">' + esc(p[4]) + '</span></a></li>'; n++; });
        var xs = X.filter(function (p) { return !q || (p[1] + ' ' + p[2] + ' ' + p[4] + ' ' + tk(p[0])).toLowerCase().indexOf(q) >= 0; });
        if (xs.length) h += '<li class="tl-ix-g" role="presentation">MORE IN THE FULL PORTFOLIO</li>' + xs.map(function (p) { return '<li><a role="option" href="' + BASE + p[0] + '"><span class="tl-ix-n">+</span><img src="' + BASE + p[3] + '" alt="" loading="lazy" decoding="async"><span><span class="tl-ix-t">' + esc(p[1]) + '</span><span class="tl-ix-s">' + esc(p[2]) + '</span></span><span class="tl-ix-c">' + esc(p[4]) + '</span></a></li>'; }).join('');
        var qs = Q.filter(function (x) { return !q || x[0].toLowerCase().indexOf(q) >= 0; });
        if (qs.length) h += '<li class="tl-ix-g" role="presentation">GO TO</li>' + qs.map(function (x) { return '<li class="tl-ix-q"><a role="option" href="' + x[1] + '"><span class="tl-ix-n">→</span><span class="tl-ix-t">' + x[0] + '</span><span class="tl-ix-c">PAGE</span></a></li>'; }).join('');
        if (!hits.length && !qs.length && !xs.length && !ss.length) h = '<li class="tl-ix-e">Nothing called “' + esc(inp.value) + '”. Try “footwear”, “Karamba”, “Blender” or “CMF”.</li>';
        ul.innerHTML = h; sel = 0; mark();
      }
      function opts() { return ul.querySelectorAll('a[role=option]'); }
      function mark() { var o = opts(); o.forEach(function (a, i) { a.setAttribute('aria-selected', i === sel ? 'true' : 'false'); }); if (o[sel]) { o[sel].scrollIntoView({ block: 'nearest' }); inp.setAttribute('aria-activedescendant', ''); } }
      function open() { if (ov.classList.contains('on')) return; last = d.activeElement; inp.value = ''; draw(); var c = ul.querySelector('a[aria-current]'); if (c) { sel = [].indexOf.call(opts(), c); mark(); } ov.classList.add('on'); de.style.overflow = 'hidden'; setTimeout(function () { inp.focus(); }, 20); }
      function close() { if (!ov.classList.contains('on')) return; ov.classList.remove('on'); de.style.overflow = ''; if (last && last.focus) last.focus(); }
      inp.addEventListener('input', draw);
      ov.addEventListener('keydown', function (e) {
        var o = opts();
        if (e.key === 'ArrowDown') { e.preventDefault(); sel = Math.min(o.length - 1, sel + 1); mark(); }
        else if (e.key === 'ArrowUp') { e.preventDefault(); sel = Math.max(0, sel - 1); mark(); }
        else if (e.key === 'Enter' && o[sel] && d.activeElement === inp) { e.preventDefault(); go(o[sel]); }
        else if (e.key === 'Escape') { e.preventDefault(); close(); }
        else if (e.key === 'Tab') { var f = [inp, ov.querySelector('button')].concat([].slice.call(o)); var k = f.indexOf(d.activeElement); if (e.shiftKey && k <= 0) { e.preventDefault(); f[f.length - 1].focus(); } else if (!e.shiftKey && k === f.length - 1) { e.preventDefault(); inp.focus(); } }
      });
      ov.addEventListener('mousemove', function (e) { var a = e.target.closest && e.target.closest('a[role=option]'); if (a) { var k = [].indexOf.call(opts(), a); if (k !== sel) { sel = k; mark(); } } });
      function go(a) { if (a.dataset.sec) { close(); var t = d.getElementById(a.getAttribute('href').slice(1)); if (t) { t.scrollIntoView({ behavior: RM ? 'auto' : 'smooth', block: 'start' }); history.replaceState(null, '', a.getAttribute('href')); } } else location.href = a.href; }
      ov.addEventListener('click', function (e) { var a = e.target.closest && e.target.closest('a[data-sec]'); if (a) { e.preventDefault(); go(a); return; } if (e.target === ov || (e.target.closest && e.target.closest('.tl-ix-h button'))) close(); });
      body.appendChild(ov);
      var btn = d.createElement('button'); btn.type = 'button'; btn.className = 'tl-ix-b'; btn.setAttribute('aria-label', 'Open the project index'); btn.setAttribute('aria-haspopup', 'dialog');
      btn.innerHTML = '<i aria-hidden="true"><u></u><u></u><u></u><u></u><u></u><u></u><u></u><u></u><u></u></i><span class="tl-ix-t">INDEX</span><span class="tl-ix-sec" hidden></span><kbd>' + (/Mac|iP/.test(navigator.platform) ? '⌘K' : 'CTRL K') + '</kbd>';
      btn.addEventListener('click', open); body.appendChild(btn); de.classList.add('tl-has-ix');
      d.querySelectorAll('.tl-foot-ix').forEach(function (a) { a.addEventListener('click', function (e) { e.preventDefault(); open(); }); });
      var railEl = d.querySelector('.tl-rail'), railIn = false;
      if (railEl && 'IntersectionObserver' in W) new IntersectionObserver(function (es) { railIn = es[0].isIntersecting; vis(); }).observe(railEl);
      var lab = btn.querySelector('.tl-ix-sec'), curS = '';
      var miniT = 0, wasOn = false, hold = false;
      function peek() { btn.classList.remove('tl-mini'); clearTimeout(miniT); miniT = setTimeout(function () { if (!hold) btn.classList.add('tl-mini'); }, 1800); }
      btn.addEventListener('pointerenter', function () { hold = true; btn.classList.remove('tl-mini'); });
      btn.addEventListener('pointerleave', function () { hold = false; peek(); });
      btn.addEventListener('focus', function () { hold = true; btn.classList.remove('tl-mini'); });
      btn.addEventListener('blur', function () { hold = false; peek(); });
      /* move to the left corner when the page has its own fixed widget bottom-right (mini viewers, toolbars) */
      var lastDodge = 0;
      function dodge() {
        var hit = false, pe = btn.style.pointerEvents; btn.style.pointerEvents = 'none'; var vis0 = btn.style.visibility; btn.style.visibility = 'hidden';
        [[28, 28], [90, 26], [160, 26]].forEach(function (o) { if (hit) return; (d.elementsFromPoint(innerWidth - o[0], innerHeight - o[1]) || []).some(function (e) {
          if (e === de || e === body || e.closest('.tl-ix,.tl-rail')) return false; var c = e;
          while (c && c !== body) { var st = getComputedStyle(c); if (st.position === 'fixed' || st.position === 'sticky') { var r = c.getBoundingClientRect(); if (r.width < innerWidth * .9 && st.opacity !== '0' && st.visibility !== 'hidden') { hit = true; return true; } break; } c = c.parentElement; }
          return false; }); });
        btn.style.pointerEvents = pe; btn.style.visibility = vis0; btn.classList.toggle('tl-l', hit);
      }
      function vis() {
        btn.classList.toggle('on', W.scrollY > Math.min(600, innerHeight * .8) && !railIn);
        var isOn = btn.classList.contains('on'); if (isOn && !wasOn) peek(); wasOn = isOn;
        var nw = Date.now(); if (nw - lastDodge > 400) { lastDodge = nw; dodge(); }
        if (!S.length || !lab) return; var c = '', k = 0;
        for (var i = 0; i < S.length; i++) { if (S[i][1].getBoundingClientRect().top < innerHeight * .35) { c = S[i][0]; k = i + 1; } }
        if (c !== curS) { curS = c; lab.textContent = c ? String(k).padStart(2, '0') + ' / ' + String(S.length).padStart(2, '0') + ' · ' + c : ''; lab.hidden = !c; if (c && wasOn) peek(); }
      }
      W.addEventListener('scroll', vis, { passive: true }); vis();
      d.addEventListener('keydown', function (e) {
        var t = e.target, typing = t && (/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) || t.isContentEditable);
        if ((e.metaKey || e.ctrlKey) && !e.altKey && !e.shiftKey && (e.key === 'k' || e.key === 'K')) { e.preventDefault(); ov.classList.contains('on') ? close() : open(); }
        else if (e.key === '/' && !typing && !e.metaKey && !e.ctrlKey && !ov.classList.contains('on')) { e.preventDefault(); open(); }
      });
    })();


    /* ---------- instant navigation: prefetch same-site pages on hover / touch (Speculation Rules where supported) ---------- */
    (function () {
      var c = navigator.connection; if (c && (c.saveData || /2g/.test(c.effectiveType || ''))) return;
      if (HTMLScriptElement.supports && HTMLScriptElement.supports('speculationrules')) {
        var sr = d.createElement('script'); sr.type = 'speculationrules';
        sr.textContent = JSON.stringify({ prefetch: [{ source: 'document', where: { and: [{ href_matches: '/*' }, { not: { href_matches: ['/*.pdf', '/*.zip', '/*.mp4', '/downloads/*'] } }] }, eagerness: 'moderate' }] });
        d.head.appendChild(sr); return;
      }
      var done = {};
      function pf(e) { var a = e.target.closest && e.target.closest('a[href]'); if (!a || a.target === '_blank' || a.origin !== location.origin || a.pathname === location.pathname || /\.(pdf|zip|mp4)$/i.test(a.pathname) || done[a.pathname]) return;
        done[a.pathname] = 1; var l = d.createElement('link'); l.rel = 'prefetch'; l.href = a.pathname; d.head.appendChild(l); }
      d.addEventListener('pointerover', pf, { passive: true }); d.addEventListener('touchstart', pf, { passive: true });
    })();


    /* ---------- project film (opt-in: <meta name="tl-film" content="src|poster|caption">) ---------- */
    var fm = d.querySelector('meta[name="tl-film"]');
    if (fm && !d.querySelector('.tl-film')) {
      var fp = fm.content.split('|'), h1f = d.querySelector('h1'), hero = h1f;
      var host = d.querySelector('main,[role=main]') || body;
      while (hero && hero.parentElement && hero.parentElement !== host && hero.parentElement !== body) hero = hero.parentElement;
      if (fp[3] && d.querySelector(fp[3])) hero = d.querySelector(fp[3]);
      if (hero && hero !== host) {
        var sec = d.createElement('section'); sec.className = 'tl-film'; sec.setAttribute('aria-label', 'Project film');
        sec.innerHTML = '<div class="tl-fw"><div class="tl-k"><span><b>FILM</b> \u00b7 ' + (fp[2] || '') + '</span><span>LOOP \u00b7 NO SOUND <button type="button" aria-pressed="false">PAUSE</button></span></div><figure><video muted loop playsinline preload="metadata" poster="' + fp[1] + '" src="' + fp[0] + '" aria-label="' + (fp[2] || 'Project film') + '"></video></figure></div>';
        hero.parentNode.insertBefore(sec, hero.nextSibling);
        var v = sec.querySelector('video'), bt = sec.querySelector('button');
        function lab(p) { bt.textContent = p ? 'PLAY' : 'PAUSE'; bt.setAttribute('aria-pressed', p ? 'true' : 'false'); }
        bt.onclick = function () { v.__u = 1; if (v.paused) { v.play(); lab(false); } else { v.pause(); lab(true); } };
        if (RM || !('IntersectionObserver' in W)) lab(true);
        else new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting && !v.__u) { v.play().catch(function () {}); lab(false); } else if (!e.isIntersecting) v.pause(); }); }, { threshold: 0.3 }).observe(v);
      }
    }


    /* ---------- hover feedback where a control has none ---------- */
    if (W.matchMedia && W.matchMedia('(hover:hover)').matches) {
      var sig = function (el) { var c = getComputedStyle(el); return [c.transform, c.boxShadow, c.backgroundColor, c.color, c.borderColor, c.textDecorationLine, c.opacity, c.filter].join('|'); };
      d.addEventListener('pointerover', function (e) {
        var el = e.target.closest && e.target.closest('a[href],button,[role=button]');
        if (!el || el.closest('.tl-rail,.tl-film,header,nav') || el.__tlh === 0) return;
        if (el.__tlh === 1) { el.classList.add('tl-hov'); return; }
        var before = el.__tls || '';
        setTimeout(function () { if (!el.matches(':hover')) return; var now = sig(el); var kids = el.querySelector('*') ? sig(el.querySelector('*')) : '';
          if (before && now === before && kids === el.__tlk) { el.__tlh = 1; el.classList.add('tl-hov'); } else el.__tlh = 0; }, 260);
      }, true);
      d.addEventListener('pointerout', function (e) { var el = e.target.closest && e.target.closest('.tl-hov'); if (el && !el.contains(e.relatedTarget)) el.classList.remove('tl-hov'); }, true);
      // record resting styles lazily, before the first hover lands
      d.addEventListener('pointermove', function (e) { var el = e.target.closest && e.target.closest('a[href],button,[role=button]'); if (el && el.__tls === undefined) { el.__tls = ''; } }, { passive: true, capture: true });
      var rest = function () { d.querySelectorAll('main a[href],main button,[role=main] a[href],[role=main] button').forEach(function (el, i) { if (i < 400 && el.__tls === undefined) { el.__tls = sig(el); el.__tlk = el.querySelector('*') ? sig(el.querySelector('*')) : ''; } }); };
      setTimeout(rest, 1200);
    }

    if (LITE || RM || !('IntersectionObserver' in W)) return;

    /* ---------- hero title rise ---------- */
    var h1e = d.querySelector('h1');
    if (h1e && !h1e.closest('[class*=tl-]')) {
      var r = h1e.getBoundingClientRect(), a = getComputedStyle(h1e);
      if (r.top < innerHeight && r.height > 0 && a.animationName === 'none' && a.position === 'static' && !/matrix|translate/.test(a.transform)) h1e.classList.add('tl-h1');
    }

    /* ---------- reveals ---------- */
    function skip(el) {
      if (el.closest('header,nav,footer,.tl-rail,[data-tl-off],dialog,[aria-hidden=true]')) return true;
      var s = getComputedStyle(el);
      if (s.position === 'absolute' || s.position === 'fixed' || s.position === 'sticky') return true;
      if (s.animationName !== 'none' || (s.transform && s.transform !== 'none') || s.opacity === '0' || s.display === 'none' || s.visibility === 'hidden') return true;
      if (el.closest('[style*="transform"]')) return true;
      return false;
    }
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('tl-in'); io.unobserve(e.target); } });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
    var vh = innerHeight, n = 0, pend = [];
    // safety sweep: anything already scrolled past (fast scroll, anchor jump) shows at once
    var sw = 0;
    function sweep() {
      sw = 0; var lim = innerHeight * 0.96;
      pend = pend.filter(function (el) { if (el.classList.contains('tl-in')) return false; var b = el.getBoundingClientRect(); if (b.height && b.top < lim) { el.classList.add('tl-in'); try { io.unobserve(el); } catch (x) {} return false; } return true; });
    }
    d.addEventListener('scroll', function () { if (!sw) sw = setTimeout(sweep, 140); }, { passive: true, capture: true });
    addEventListener('hashchange', function () { setTimeout(sweep, 60); });
    setTimeout(function () { if (location.hash) sweep(); }, 400);
    function arm(el, cls, delay) {
      if (n > 260 || skip(el)) return;
      var b = el.getBoundingClientRect(); if (b.top < vh * 0.92 || b.height === 0) return; // already visible: leave alone
      el.classList.add(cls); if (delay) el.style.setProperty('--tl-d', delay + 's'); io.observe(el); pend.push(el); n++;
    }
    d.querySelectorAll('h2').forEach(function (el) { arm(el, 'tl-rv'); });
    d.querySelectorAll('h3,blockquote,table,figcaption').forEach(function (el) { arm(el, 'tl-rv'); });
    d.querySelectorAll('figure,picture,img,video').forEach(function (el) {
      if (el.tagName === 'IMG' && el.closest('figure,picture')) return;
      if (el.closest('a') && el.closest('a').closest('[class*=grid],[class*=cards]')) { arm(el.closest('a'), 'tl-rv'); return; }
      arm(el, 'tl-wipe');
    });
    // cards & list rows: stagger children of grids
    d.querySelectorAll('[class*=grid],[class*=cards],[class*=tiles],ul,ol').forEach(function (g) {
      if (g.closest('header,nav,footer,.tl-rail')) return;
      var kids = [].slice.call(g.children).filter(function (k) { return !/^(SCRIPT|STYLE|TEMPLATE)$/.test(k.tagName); });
      if (kids.length < 3 || kids.length > 24) return;
      kids.forEach(function (k, i) { if (!k.classList.contains('tl-rv') && !k.classList.contains('tl-wipe')) arm(k, 'tl-rv', Math.min(i, 8) * 0.06); });
    });
    // h2 ticks start when the heading reveals; visible ones draw now
    d.querySelectorAll('.tl-tick').forEach(function (el) { if (!el.classList.contains('tl-rv')) { var o = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('tl-in'); o.disconnect(); } }); }); o.observe(el); } });

    /* ---------- technical drawings draw themselves on ---------- */
    var sio = new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        if (!e.isIntersecting) return; sio.unobserve(e.target);
        var ps = e.target.__tlp; ps.forEach(function (p, i) {
          p.style.transition = 'stroke-dashoffset ' + (1.1 + Math.min(1.2, p.__L / 900)).toFixed(2) + 's cubic-bezier(.45,.05,.2,1) ' + Math.min(i * 0.012, 0.9).toFixed(3) + 's';
          p.style.strokeDashoffset = '0';
          setTimeout(function () { p.style.strokeDasharray = p.__da || ''; p.style.strokeDashoffset = ''; p.style.transition = ''; }, 3200);
        });
      });
    }, { threshold: 0.25 });
    var svgs = 0;
    d.querySelectorAll('svg').forEach(function (sv) {
      if (svgs > 40 || skip(sv) || sv.closest('a,button,header,nav,.tl-rail,[data-tl-off]')) return;
      var b = sv.getBoundingClientRect(); if (b.width < 160 || b.height < 90 || b.top < vh * 0.9) return;
      if (sv.querySelector('animate,animateTransform,animateMotion')) return;
      var ps = [].slice.call(sv.querySelectorAll('path,line,polyline,circle,ellipse,rect,polygon')).filter(function (p) {
        var c = getComputedStyle(p); return c.stroke && c.stroke !== 'none' && (c.fill === 'none' || c.fillOpacity === '0' || /rgba\(.*,\s*0\)$/.test(c.fill)) && p.getTotalLength;
      });
      if (ps.length < 3 || ps.length > 900) return;
      ps.forEach(function (p) { var L = 0; try { L = p.getTotalLength(); } catch (e) {} if (!L) return; p.__L = L; p.__da = p.style.strokeDasharray; var dash = getComputedStyle(p).strokeDasharray; if (dash && dash !== 'none') return; p.style.strokeDasharray = L + ' ' + L; p.style.strokeDashoffset = String(L); });
      sv.__tlp = ps.filter(function (p) { return p.style.strokeDashoffset; }); if (!sv.__tlp.length) return;
      sio.observe(sv); pend.push({ classList: { contains: function () { return !sv.__tlp[0].style.strokeDashoffset || sv.__tlp[0].style.strokeDashoffset === '0'; }, add: function () { sv.__tlp.forEach(function (p) { p.style.strokeDashoffset = '0'; }); } }, getBoundingClientRect: function () { return sv.getBoundingClientRect(); } });
      svgs++;
    });

    /* ---------- count-up stats ---------- */
    var NUM = /^([~≈+\-–]?)(\d{1,3}(?:[, ]\d{3})*|\d+)(\.\d+)?(\s?(?:%|\+|mm|cm|m|g|kg|K|k|M|×|x|°|h|s|yrs?|pt)?)$/;
    var cio = new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        if (!e.isIntersecting) return; cio.unobserve(e.target);
        var el = e.target, m = el.__tl, t0 = performance.now(), dur = 1100 + Math.min(900, m.v * 0.4);
        (function f(t) {
          var k = Math.min(1, (t - t0) / dur); k = 1 - Math.pow(1 - k, 4);
          var v = m.v * k, s = m.dec ? v.toFixed(m.dec) : Math.round(v).toString();
          if (m.comma) s = s.replace(/\B(?=(\d{3})+(?!\d))/g, ',');
          el.textContent = m.pre + s + m.suf;
          if (k < 1) requestAnimationFrame(f); else el.textContent = m.orig;
        })(t0);
      });
    }, { threshold: 0.6 });
    var cnt = 0;
    d.querySelectorAll('body *').forEach(function (el) {
      if (cnt > 60 || el.children.length || !el.textContent) return;
      var txt = el.textContent.trim(); if (txt.length > 9) return;
      var mm = txt.match(NUM); if (!mm) return;
      if (el.closest('nav,header,button,a,label,select,option,svg,script,style,code,pre,time,.tl-rail,[data-tl-off],[contenteditable]')) return;
      var fs = parseFloat(getComputedStyle(el).fontSize); if (fs < 26) return;
      var v = parseFloat((mm[2] + (mm[3] || '')).replace(/[, ]/g, '')); if (!(v >= 2) || v > 100000) return;
      if (/^(19|20)\d\d$/.test(mm[2]) && !mm[3] && !mm[4]) return; // years
      el.__tl = { v: v, dec: mm[3] ? mm[3].length - 1 : 0, pre: mm[1] || '', suf: mm[4] || '', comma: /,/.test(mm[2]), orig: el.textContent };
      el.style.fontVariantNumeric = 'tabular-nums';
      cio.observe(el); cnt++;
    });

    /* ---------- gentle parallax on big hero media ---------- */
    var par = [].slice.call(d.querySelectorAll('img,video,canvas')).filter(function (m) {
      var b = m.getBoundingClientRect(); if (b.top > innerHeight || b.height < innerHeight * 0.45 || b.width < innerWidth * 0.3) return false;
      var s = getComputedStyle(m), ps = m.parentElement && getComputedStyle(m.parentElement);
      return s.transform === 'none' && s.position !== 'fixed' && !m.closest('[class*=tl-]') && m.tagName !== 'CANVAS' && ps && /hidden|clip/.test(ps.overflow + ps.overflowY);
    }).slice(0, 2);
    if (par.length) {
      var pt = false;
      addEventListener('scroll', function () { if (pt) return; pt = true; requestAnimationFrame(function () { pt = false; var y = Math.min(scrollY, innerHeight); par.forEach(function (m) { m.style.transform = 'translate3d(0,' + (y * 0.05).toFixed(1) + 'px,0)'; }); }); }, { passive: true });
    }
  });

  /* ---------- mood plates (Midjourney stills / loops) ---------- */
  ready(function () {
    var mm = d.querySelector('meta[name="tl-mood"]');
    if (!mm || d.querySelector('.tl-mood')) return;
    var q = mm.content.split('|'), src = q[0], line = q[1] || '', kick = q[2] || 'Mood plate', at = q[3] && d.querySelector(q[3]), poster = q[4] || '';
    var band = d.createElement('section');
    band.className = 'tl-mood'; band.setAttribute('aria-label', line || 'Mood plate');
    var isV = /\.mp4(\?|$)/.test(src);
    var media = isV ? '<video class="tl-mm" muted loop playsinline preload="metadata"' + (poster ? ' poster="' + poster + '"' : '') + ' src="' + src + '" aria-hidden="true"></video>' : '<img class="tl-mm" src="' + src + '" alt="" loading="lazy" decoding="async">';
    band.innerHTML = media + '<i class="tl-mg" aria-hidden="true"></i><div class="tl-mt"><span class="tl-mk">' + kick + '</span>' + (line ? '<p>' + line + '</p>' : '') + '</div><span class="tl-mx" aria-hidden="true">X 0.00 · Y 0.00</span><span class="tl-mc" aria-hidden="true">Mood plate · Midjourney V9' + (isV ? ' · loop' : '') + '</span>';
    var foot = d.querySelector('body > footer, footer.foot, footer');
    if (at) at.parentNode.insertBefore(band, at);
    else if (foot) foot.parentNode.insertBefore(band, foot);
    else (d.querySelector('main') || d.body).appendChild(band);
    function bleed() { band.style.marginLeft = ''; band.style.width = ''; var r = band.getBoundingClientRect(), cw = d.documentElement.clientWidth; if (r.width < cw - 2) { band.style.width = cw + 'px'; band.style.marginLeft = (-r.left) + 'px'; band.style.maxWidth = 'none'; } }
    bleed(); addEventListener('resize', bleed);
    var m = band.querySelector('.tl-mm'), xy = band.querySelector('.tl-mx');
    var rm = matchMedia('(prefers-reduced-motion: reduce)').matches;
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (es) { es.forEach(function (e) {
        if (e.isIntersecting) { band.classList.add('tl-in'); if (isV && !rm) { var pr = m.play(); pr && pr.catch && pr.catch(function () {}); } }
        else if (isV) m.pause();
      }); }, { threshold: 0.25 }).observe(band);
    } else band.classList.add('tl-in');
    if (rm) return;
    var tk = false;
    function upd() { tk = false; var r = band.getBoundingClientRect(), h = innerHeight; if (r.bottom < 0 || r.top > h) return; var t = 1 - (r.top + r.height) / (h + r.height); t = Math.max(0, Math.min(1, t)); m.style.transform = 'translate3d(0,' + ((t - 0.5) * -10).toFixed(2) + '%,0) scale(' + (1.12 - t * 0.08).toFixed(3) + ')'; }
    addEventListener('scroll', function () { if (!tk) { tk = true; requestAnimationFrame(upd); } }, { passive: true }); upd();
    band.addEventListener('pointermove', function (e) { var r = band.getBoundingClientRect(); xy.textContent = 'X ' + ((e.clientX - r.left) / r.width).toFixed(2) + ' · Y ' + ((e.clientY - r.top) / r.height).toFixed(2); });
  });

  /* ---------- fit headings: never split a word ---------- */
  ready(function () {
    var probe = d.createElement('span');
    probe.style.cssText = 'position:absolute;visibility:hidden;white-space:nowrap;left:-9999px;top:0';
    d.body.appendChild(probe);
    /* hyphenated words (FOUR-BAR, HP-03, 2-PAGE) must not break at the hyphen inside big headings */
    d.querySelectorAll('h1,h2,h3').forEach(function (h) {
      if (h.closest('.tl-rail,.tl-ix,svg')) return;
      var w = d.createTreeWalker(h, NodeFilter.SHOW_TEXT), n, list = [];
      while ((n = w.nextNode())) if (/\S-\S/.test(n.data)) list.push(n);
      list.forEach(function (t) {
        var f = d.createDocumentFragment();
        t.data.split(/(\S*\S-\S\S*)/).forEach(function (part, i) {
          if (!part) return;
          if (i % 2) { var sp = d.createElement('span'); sp.style.whiteSpace = 'nowrap'; sp.textContent = part; f.appendChild(sp); } else f.appendChild(d.createTextNode(part));
        });
        t.parentNode.replaceChild(f, t);
      });
    });
    function fit() {
      d.querySelectorAll('h1,h2,.big,.lead').forEach(function (e) {
        if (e.closest('.tl-rail,.tl-mood,svg')) return;
        e.style.fontSize = '';
        var cs = getComputedStyle(e), fs = parseFloat(cs.fontSize);
        if (fs < 30 || !e.clientWidth) return;
        var words = (e.innerText || '').replace(/­/g, '').split(/[\s ]+/).filter(Boolean);
        if (!words.length) return;
        probe.style.font = cs.font; probe.style.letterSpacing = cs.letterSpacing; probe.style.textTransform = cs.textTransform; probe.style.fontWeight = cs.fontWeight; probe.style.fontFamily = cs.fontFamily; probe.style.fontSize = cs.fontSize;
        var mx = 0; words.forEach(function (w) { probe.textContent = w; mx = Math.max(mx, probe.getBoundingClientRect().width); });
        var avail = e.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
        if (mx > avail + 1) { e.style.fontSize = Math.floor(fs * avail / mx * 0.97) + 'px'; e.style.overflowWrap = 'normal'; e.style.wordBreak = 'normal'; }
      });
    }
    fit();
    if (d.fonts && d.fonts.ready) d.fonts.ready.then(fit);
    var rt; addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(fit, 120); });
    setTimeout(fit, 1500);
  });
})();
