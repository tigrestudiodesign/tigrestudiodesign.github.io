/* Dev-note: a small, dismissible panel on project pages that tells a footwear or
   soft-goods development hiring manager what to look at, and links back to /hire/.
   Usage: <script src="/hire/devnote.js" data-lane="fw|sg" data-look="a|b|c" defer></script> */
(function () {
  var s = document.currentScript; if (!s) return;
  var lane = s.getAttribute('data-lane') === 'sg' ? 'sg' : 'fw';
  var look = (s.getAttribute('data-look') || '').split('|').filter(Boolean);
  try { if (sessionStorage.getItem('tigre-devnote-closed')) return; } catch (e) {}
  var label = lane === 'sg' ? 'For soft-goods roles' : 'For footwear development roles';
  var css = '.tdn{position:fixed;left:16px;bottom:16px;z-index:9999;max-width:min(380px,calc(100vw - 32px));background:#0B0B0C;color:#F2EEE6;border:1px solid #FF5A1F;font:14px/1.45 "Helvetica Neue",Helvetica,Arial,sans-serif;box-shadow:0 18px 40px -18px rgba(0,0,0,.6)}' +
    '.tdn-h{display:flex;align-items:center;gap:10px;padding:10px 12px;border-bottom:1px solid #2A2B2E}' +
    '.tdn-h b{font:700 10px/1.3 ui-monospace,Menlo,monospace;letter-spacing:.12em;text-transform:uppercase;color:#FF5A1F;flex:1}' +
    '.tdn-x,.tdn-t{background:none;border:0;color:#F2EEE6;cursor:pointer;font:700 12px ui-monospace,Menlo,monospace;padding:4px 6px}' +
    '.tdn-b{padding:12px 14px 14px}.tdn ul{margin:0 0 12px;padding-left:18px}.tdn li{margin:3px 0}' +
    '.tdn a{display:inline-block;margin:0 8px 6px 0;font:700 10px/1 ui-monospace,Menlo,monospace;letter-spacing:.1em;text-transform:uppercase;color:#0B0B0C;background:#FF5A1F;padding:9px 10px;text-decoration:none}' +
    '.tdn a.o{background:none;color:#F2EEE6;border:1px solid #F2EEE6}' +
    '.tdn.min .tdn-b{display:none}@media print{.tdn{display:none}}' +
    /* stays off the first screen, so it never sits on the headline or hero; on phones the closed bar is short */
    '.tdn{transition:opacity .3s,transform .3s}.tdn.off{opacity:0;transform:translateY(12px);pointer-events:none}' +
    '.tdn .s{display:none}@media(max-width:600px){.tdn.min{max-width:calc(100vw - 104px)}.tdn.min .l{display:none}.tdn.min .s{display:inline}}' +
    '@media(prefers-reduced-motion:reduce){.tdn{transition:none}}';
  var st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
  var d = document.createElement('aside'); d.className = 'tdn'; d.setAttribute('aria-label', label);
  var cv = lane === 'sg' ? '/downloads/Henry-Ortega-Resume-Soft-Goods.pdf' : '/downloads/Henry-Ortega-Resume-Footwear-Development.pdf';
  d.innerHTML = '<div class="tdn-h"><b><span class="l">' + label + ' · what to look at</span><span class="s">' + (lane === 'sg' ? 'Soft-goods roles' : 'Footwear roles') + '</span></b><button class="tdn-t" type="button" aria-label="Show or hide what to look at">+</button><button class="tdn-x" type="button" aria-label="Close">×</button></div>' +
    '<div class="tdn-b"><ul>' + look.map(function (l) { return '<li>' + l + '</li>'; }).join('') + '</ul>' +
    '<a href="/hire/#' + lane + '">Henry\u2019s overview</a><a class="o" href="/nike/">Nike work</a><a class="o" href="' + cv + '" download>Résumé</a></div>';
  function add() { document.body.appendChild(d); d.classList.add('min'); d.classList.add('off'); vis(); }
  function vis() { var on = (window.scrollY || 0) > Math.min(600, innerHeight * .8); if (!on && !d.classList.contains('min')) on = true; d.classList.toggle('off', !on); }
  window.addEventListener('scroll', vis, { passive: true });
  if (document.body) add(); else document.addEventListener('DOMContentLoaded', add);
  d.querySelector('.tdn-t').onclick = function () { d.classList.toggle('min'); this.textContent = d.classList.contains('min') ? '+' : '\u2013'; };
  d.querySelector('.tdn-h b').style.cursor='pointer'; d.querySelector('.tdn-h b').onclick = function () { d.querySelector('.tdn-t').click(); };
  d.querySelector('.tdn-x').onclick = function () { d.remove(); try { sessionStorage.setItem('tigre-devnote-closed', '1'); } catch (e) {} };
})();
