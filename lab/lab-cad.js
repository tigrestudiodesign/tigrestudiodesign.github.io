/* Lab · CAD tools: the TM-01 midsole mold, the CD-01 cutting dies and the tool room. Viewer: ../system/product-stage.js */
import {load, Stage, Sheet} from '../system/product-stage.js';
const D = document, $ = s => D.querySelector(s), RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
const press = (box, b) => box.querySelectorAll('[aria-pressed]').forEach(x => x.setAttribute('aria-pressed', x === b));
const when = (el, fn) => { if (!el) return; const o = new IntersectionObserver(e => { if (e.some(x => x.isIntersecting)) { o.disconnect(); fn().catch(x => { const h = el.querySelector('.hint'); if (h) h.textContent = '3D needs WebGL'; console.warn(x) }) } }, {rootMargin: '400px'}); o.observe(el) };
const ease = q => q < .5 ? 2 * q * q : 1 - Math.pow(-2 * q + 2, 2) / 2, clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const paint = (id, k) => { const e = $(id), i = e.querySelector('input'); return v => { i.value = v; e.querySelector('output').textContent = k(v) } };

/* one tool: el ids start with p. S: {data, opts, home, card(null|part), pose(t) -> joints, say(t) -> [title, text], tri} */
function tool(p, S) {
  when($('#' + p + 'v'), async () => {
    const el = $('#' + p + 'v'), m = await load(S.data), card = $('#' + p + 'card');
    const show = q => { const c = S.card(q, s); card.innerHTML = '<span class="mono"></span><b></b><p></p>'; card.children[0].textContent = c[0]; card.children[1].textContent = c[1]; card.children[2].textContent = c[2] };
    const s = new Stage(el, m, {...S.opts, view: S.home[0], look: S.home[1], span: S.home[2], onPick: q => { s.highlight(q ? [q.id] : null); show(q) }});
    window['__' + p] = s; el.querySelector('.hint').textContent = 'Drag to turn · tap a part'; show(null);
    const op = $('#' + p + 'open'), ex = $('#' + p + 'ex'), sl = $('#' + p + 'sl'), set = {op: paint('#' + p + 'openl', v => v + ' %'), ex: paint('#' + p + 'exl', v => v + ' %'), sl: paint('#' + p + 'sll', v => +v ? v + ' %' : 'Off')}; let run = 0;
    const open = v => { s.setPose(S.pose(v / 100)); set.op(Math.round(v)); const t = S.say(v / 100); $('#' + p + 'h').textContent = t[0]; $('#' + p + 't').textContent = t[1]; el.querySelector('.hud span').textContent = t[2] };
    const cam = (v, ms) => { const h = S.away, k = v; s.wide = S.opts.wide + (h[2] - S.opts.wide) * v; s.setView(s.c.position.clone().sub(s.ctl.target).normalize().toArray(), S.home[1].map((a, i) => a + (h[0][i] - a) * k), S.home[2] + (h[1] - S.home[2]) * k, ms) };
    const explode = v => { s.explode(v / 100); set.ex(Math.round(v)); if (v > 2) { $('#' + p + 'h').textContent = 'Pulled apart'; $('#' + p + 't').textContent = S.apart; el.querySelector('.hud span').textContent = 'EXPLODED · ' + s.parts.length + ' PARTS' } else if (s._l) open(+op.value); if (!v || v === 100 || Math.abs(v - (s._l ?? 0)) > 12) { s._l = v; cam(v / 100, 700) } };
    op.oninput = () => { run++; if (+ex.value) explode(0); open(+op.value) }; ex.oninput = () => { run++; if (+op.value) open(0); explode(+ex.value) };
    sl.oninput = () => { s.section(+sl.value ? 1 - sl.value / 100 : 1); set.sl(+sl.value) };
    $('#' + p + 'mode').onclick = e => { const b = e.target.closest('button'); if (b) { s.setMode(b.dataset.m); press($('#' + p + 'mode'), b) } };
    const play = () => { const me = ++run; explode(0); const a = +op.value, to = a > 50 ? 0 : 100, t0 = performance.now(), ms = S.ms; if (S.up) { const u = to ? S.up : S.home; s.wide = u[3] || S.opts.wide; s.setView(u[0], u[1], u[2], 2400) } if (RM) return open(to); const f = t => { if (me !== run) return; const k = clamp((t - t0) / ms, 0, 1); open(a + (to - a) * ease(k)); if (k < 1) requestAnimationFrame(f) }; requestAnimationFrame(f) };
    $('#' + p + 'play').onclick = play; open(0);
    if (!RM) { const o = new IntersectionObserver(e => { if (e.some(x => x.isIntersecting)) { o.disconnect(); setTimeout(() => { if (!run) play() }, 700) } }, {threshold: .55}); o.observe(el) }
  });
}

/* ---------- TM-01, the midsole mold ---------- */
const TM = {
  name: {base: ['Machined steel', 'Bottom cavity plate', 'Carries the four slides and the cooling water. The slides ride on its flat top.'], bottom_clamp: ['Machined steel', 'Bottom clamp plate', 'Bolts the lower half to the press.'], insert: ['Machined steel', 'Outsole insert', 'Forms the bottom of the sole and holds the five rubber pods and the plate. Change it and you change the outsole.'], top: ['Machined steel', 'Top plate', 'Lifts with the press and takes the core and the angle pins with it.'], core: ['Machined steel', 'Footbed core', 'Forms the dished top of the midsole, where the foot sits.'], top_clamp: ['Machined steel', 'Top clamp plate', 'Bolts the upper half to the press.'], sprue: ['Bought, hardened', 'Sprue bushing', 'Foam comes in here. The ring around it centres the mold on the machine.'], midsole: ['Foam', 'Midsole', 'The part. 272 mm long, with a wave that a two-plate mold could never let go of.'], plate_insert: ['Plastic', 'Plate insert', 'A 1.2 mm plate laid in before the shot, so the foam closes around it.'], name_plate: ['Engraved', 'Name plate', 'Which mold this is, how many cavities, how many slides.'], angle_pins: ['Hardened steel', 'Angle pin', 'Leans 18°. As the top goes up, the pin pushes its slide out. No motor needed.'], guide_pins: ['Bought, hardened', 'Guide pin', 'Lines up the two halves before anything else touches.'], bushings: ['Bronze', 'Guide bushing', 'The guide pin runs in here.'], posts: ['Machined steel', 'Taper lock post', 'The last few millimetres of alignment, on a taper.'], ball_plungers: ['Bought', 'Spring ball', 'Clicks into the slide so it stays open until the pin comes back.'], fittings: ['Brass, bought', 'Hose fitting', 'Water in, water out. It takes the heat away between shots.'], air_fitting: ['Brass, bought', 'Air fitting', 'Feeds the two air poppets.'], poppets: ['Bought', 'Air poppet', 'A puff of air breaks the seal so the sole can be lifted by hand.'], water_plugs: ['Brass, bought', 'Water plug', 'Closes the end of a drilled water line.'], eye_bolts: ['Bought', 'Eye bolt', 'For the hoist. This mold is about 230 kg.']},
  card(q, s) {
    if (!q) return ['110 parts', 'Tap any part', 'You’ll see what it is, how it’s made and why it’s there.'];
    const m = q.mesh; let t = TM.name[m];
    if (m.startsWith('slide_')) t = ['Machined steel', q.title, 'Forms one side of the wave and pulls straight out of it, away from the shoe.'];
    if (m.startsWith('wedge_') && m !== 'wedge_screws') t = ['Machined steel', q.title, 'Sits behind a slide when the mold is shut, so the foam can’t push it open.'];
    if (/^(gib|key)_/.test(m) && m !== 'gib_screws') t = ['Bronze', q.title, 'Keeps a slide flat and straight while it moves.'];
    if (m.startsWith('pod_')) t = ['Rubber', q.title, 'Moulded first in its own tool, then laid into this one by hand.'];
    if (m.endsWith('screws')) t = ['Steel, bought', q.title, 'Standard cap screw, sunk into the plate.'];
    return t || ['Part', q.title, ''];
  },
  pose(t) { const o = 160 * clamp(t / .72, 0, 1), k = clamp((t - .76) / .24, 0, 1); return {open: o, medial: Math.min(14.6, o * Math.tan(18 * Math.PI / 180)), pop: 6 * clamp((t - .72) / .06, 0, 1), lift: 78 * k} },
  say(t) { return t < .015 ? ['Closed', 'Everything is locked. Foam goes in at the top and fills the space between the slides, the core and the insert.', 'CLOSED · READY FOR THE SHOT'] : t < .21 ? ['The slides back off', 'The top lifts. Its angle pins push all four slides outward, 14.6 mm each, before anything pulls on the sole.', 'OPENING · SLIDES MOVING'] : t < .72 ? ['The pins let go', 'After 45 mm the pins are out of the slides. Spring balls hold them open, and the core leaves the footbed.', 'OPENING · SLIDES CLEAR'] : t < .78 ? ['Air breaks the seal', 'Two small poppets lift the sole 6 mm.', 'OPEN · AIR ON'] : ['The sole comes out', 'Straight up. The nearest steel is 3.5 mm away.', 'SOLE OUT'] }
};
const bz = /^(gib_(side|end)|key_|bushings)/, roleTM = m => m.startsWith('slide_') ? 'hot' : m === 'midsole' ? 'foam' : m.startsWith('pod_') ? 'rubber' : m === 'plate_insert' ? 'blue' : bz.test(m) || /fitting|water_plugs/.test(m) ? 'brass' : /^(top_clamp|bottom_clamp|eye_bolts)$/.test(m) ? 'dark' : /^(top|base)$/.test(m) ? 'plate' : /^(insert|core)$|^wedge_(?!screws)/.test(m) ? 'steel' : 'pin';
tool('tm', {data: 'tm-01/data/', home: [[.62, -.92, .62], [0, 0, 60], 560], away: [[0, 0, 215], 1030, .8], up: [[.66, -.95, .4], [0, 0, 100], 640], ms: 6200, card: TM.card, pose: TM.pose, say: TM.say, apart: 'Every part along the way the press moves. Screws first, then plates, then the core, the sole and the slides.',
  opts: {finish: {a: {hot: '#FF5A1F', foam: '#F4EFE5', rubber: '#3A3D42', blue: '#2F63E0', brass: '#C8924A', dark: '#565B63', plate: '#8E949D', steel: '#C3C8CF', pin: '#D8DBE0'}}, role: roleTM, metal: {has: m => ['plate', 'steel', 'pin', 'brass'].includes(roleTM(m))}, shell: new Set('top top_clamp base bottom_clamp slide_lateral slide_medial slide_toe slide_heel'.split(' ')), shadow: {size: [900, 640], at: [0, 0, -78]}, cut: [-300, 600], wide: 1.25, label: 'The TM-01 midsole mold in 3D. Use the arrow keys to turn it.'}});
when($('#tmsheet'), async () => { const E = k => $(`#tmsheet [data-v=${k}]`); new Sheet($('#tmsheet'), await load('tm-01/data/'), {ink: () => '#DDE7FF', paper: () => '#0B2C8C', views: [
  {el: E('front'), dir: [0, -1, 0], up: [0, 0, 1], box: [-330, -135, 340, 165], dims: [{a: [-270, -70], b: [270, -70], off: 40, t: '540'}, {a: [270, -70], b: [270, 137], off: 40, t: '207'}]},
  {el: E('side'), dir: [1, 0, 0], up: [0, 0, 1], box: [-240, -135, 280, 165], dims: [{a: [-175, -70], b: [175, -70], off: 40, t: '350'}]},
  {el: E('top'), dir: [0, 0, 1], up: [0, 1, 0], box: [-340, -260, 340, 260], dims: [{a: [-222, -145], b: [222, -145], off: 74, t: '444 between pins'}]},
  {el: E('iso'), dir: [.62, -.92, .62], up: [0, 0, 1], box: [-370, -240, 370, 270]}]}) });

/* ---------- CD-01, the cutting dies ---------- */
const DIE = ['vamp', 'quarter', 'mudguard', 'heel', 'tongue'], FAR = Math.hypot(700, 73, 9);
const CD = {
  part: {strip: ['Steel strip, bent + welded', 'The blade. 19 mm tall, 2 mm thick, ground on the outside only, so the leather edge stays square.'], braces: ['Steel, laser cut', 'Keeps the bent strip from spreading when the press comes down.'], guard: ['Clip-on cap', 'Covers the blunt top edge so you can pick the die up. It comes off before the press stroke.'], plate: ['Engraved', 'Every part has a number. The die, the template and the tray slot share it.'], leather: ['Leather, 1.3 mm', 'The part, cut at full size with its small notches for lining up the next piece.'], template: ['Clear acrylic, laser cut', 'Lay the cut part on it. If you see blue around the edge, the die is worn or bent.'], tab: ['Acrylic', 'Shows which die lives here.'], punches: ['Steel tube', 'Cuts a 4 mm hole in the same stroke.']},
  other: {board: ['Nylon', 'Soft enough that the blade ends its stroke in it without going blunt.'], hide: ['Leather', 'The five parts are nested on it to waste as little as possible.'], tray: ['HDPE', 'Holds the dies edge down, so nobody meets the blade by accident.'], thickness_gauge: ['Steel', 'Finds the leather’s thickness. That number sets every allowance.'], lap_gauge: ['Acrylic', 'Marks how far one part goes under the next.'], punch_handle: ['Bought', 'For notches cut by hand.'], punch_shank: ['Bought', 'For notches cut by hand.'], pen: ['Bought', 'Silver lines that wipe off leather.'], pen_cap: ['Bought', 'So the pen doesn’t dry out.']},
  card(q) { if (!q) return ['52 parts', 'Tap any part', 'You’ll see what it is and why the cutting room needs it.']; const [d, k] = q.mesh.split(/_(.*)/), a = DIE.includes(d) && CD.part[k], o = CD.other[q.mesh]; return a ? [a[0], q.title, a[1]] : o ? [o[0], q.title, o[1]] : ['Part', q.title, ''] },
  pose(t) { const P = {}; DIE.forEach((d, i) => { const a = ease(clamp((t - i * .05) / .2, 0, 1)), b = clamp((t - .48 - i * .055) / .28, 0, 1), e = ease(b); P['l_' + d] = 95 * a; P['f_' + d] = FAR * e; P['u_' + d] = Math.sin(Math.PI * e) * 46 }); return P },
  say(t) { return t < .01 ? ['Dies down', 'Five dies sit on the hide, edge down. One press stroke cuts each part.', 'ON THE HIDE'] : t < .46 ? ['Lift the dies', 'Each one leaves a part behind, with its notches and holes already in it.', 'CUT'] : t < .98 ? ['Check every part', 'The parts go to their clear templates. Same outline, same number.', 'TO THE TEMPLATES'] : ['They match', 'Five parts for one PANTERA boot, ready for stitching.', 'CHECKED'] }
};
const roleCD = m => /_guard$|_plate$|_tab$|punch_handle/.test(m) ? 'hot' : /_strip$|punches|shank|thickness/.test(m) ? 'steel' : /_braces$|^tray$/.test(m) ? 'dark' : /_template$|lap_gauge/.test(m) ? 'blue' : m === 'board' ? 'board' : m === 'hide' ? 'hide' : /^(vamp|quarter)_leather/.test(m) ? 'white' : m === 'tongue_leather' ? 'ink' : /_leather/.test(m) ? 'tan' : m === 'pen' ? 'steel' : 'dark';
tool('cd', {data: 'cd-01/data/', home: [[-.18, -.8, .74], [0, 10, 0], 470], up: [[-.12, -.74, .82], [345, 25, 0], 560, 2.55], away: [[340, 30, 60], 620, 2.15], ms: 7600, card: CD.card, pose: CD.pose, say: CD.say, apart: 'Blade, braces, number plate and cap for every die, with the part it cuts underneath and the template that checks it.',
  opts: {finish: {a: {hot: '#FF5A1F', steel: '#B9BEC5', dark: '#565B63', blue: '#7DB4E6', board: '#E6E2D8', hide: '#A8703C', white: '#F4EFE5', ink: '#3A3D42', tan: '#D09A60'}}, role: roleCD, metal: {has: m => roleCD(m) === 'steel'}, shell: new Set(['hide', 'board', 'tray']), shadow: {size: [1700, 760], at: [350, 20, -31]}, cut: [-345, 1390], wide: 1.62, label: 'The CD-01 cutting dies in 3D. Use the arrow keys to turn them.'}});
when($('#cdsheet'), async () => { const E = k => $(`#cdsheet [data-v=${k}]`); new Sheet($('#cdsheet'), await load('cd-01/data/'), {flat: /hide|leather|template|gauge/, ink: () => '#DDE7FF', paper: () => '#0B2C8C', views: [
  {el: E('top'), dir: [0, 0, 1], up: [0, 1, 0], box: [-380, -300, 1080, 330], dims: [{a: [-335, -223], b: [335, -223], off: 26, t: '670 board'}, {a: [365, -223], b: [1035, -223], off: 26, t: '670 tray'}]},
  {el: E('vamp'), dir: [0, 0, 1], up: [0, 1, 0], box: [-125, -112, 178, 185], dims: [{a: [-81.8, -67.9], b: [133.7, -67.9], off: 34, t: '216'}, {a: [133.7, -67.9], b: [133.7, 154.4], off: 26, t: '222'}]},
  {el: E('iso'), dir: [-.18, -.8, .74], up: [0, 0, 1], box: [-370, -230, 370, 240]},
  {el: E('tools'), dir: [0, 0, 1], up: [0, 1, 0], box: [372, -262, 690, -122], dims: [{a: [390, -206], b: [510, -206], off: 26, t: '120'}, {a: [545, -203], b: [675, -203], off: 26, t: '130'}]}]}) });

/* ---------- tool room: one film per tool, moved by the slider ---------- */
(() => {
  const box = $('#room'); if (!box) return; const v = box.querySelector('video'), r = $('#roomr'), o = r.nextElementSibling, h = $('#roomp'), L = [...box.querySelectorAll('[data-t]')]; let tm, want = null, playing = 0;
  const seek = () => { if (want === null || v.seeking || !v.duration) return; const t = want; want = null; v.currentTime = Math.min(v.duration - .02, t * (v.duration - .02)) };
  v.addEventListener('seeked', seek); v.addEventListener('loadedmetadata', seek);
  const set = x => { r.value = x; o.textContent = Math.round(x) + ' %' };
  r.oninput = () => { playing = 0; v.pause(); o.textContent = r.value + ' %'; want = r.value / 100; seek() };
  const follow = () => { if (!playing) return; if (v.duration) set(100 * v.currentTime / (v.duration - .02) > 99 ? 100 : 100 * v.currentTime / v.duration); if (v.ended) { playing = 0; return } requestAnimationFrame(follow) };
  const play = () => { if (RM) { want = 1; seek(); set(100); return } want = null; v.currentTime = 0; playing = 1; v.play().then(follow).catch(() => { playing = 0; want = 1; seek(); set(100) }) };
  const pick = (b, go) => { L.forEach(x => x.setAttribute('aria-pressed', x === b)); v.poster = b.dataset.t + '.jpg'; v.src = b.dataset.t + '.mp4'; v.setAttribute('aria-label', b.dataset.a); h.textContent = b.dataset.p; set(100); if (go) { v.load(); clearTimeout(tm); tm = setTimeout(play, 350) } };
  L.forEach(b => b.onclick = () => pick(b, 1)); $('#roomplay').onclick = play; pick(L[0], 0);
  if (!RM) { const io = new IntersectionObserver(e => { if (e.some(x => x.isIntersecting)) { io.disconnect(); play() } }, {threshold: .5}); io.observe(v) }
})();
