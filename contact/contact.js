/* TIGRE STUDIO · contact form
   Drop <div data-tcontact></div> anywhere (optional data-topic="..." to preselect).
   Sends to the tigre-contact Worker, which emails hello@tigrestudio.co.
   No email or phone is printed on the page. */
(function () {
  var API = "https://tigre-contact.henry-ortega.workers.dev";
  var TOPICS = ["Footwear design / development", "CMF & materials", "Computational design (Rhino / Grasshopper)", "Technical documentation / manuals", "Interactive 3D product page", "Workshop / training", "Full-time role", "Something else"];
  var BUDGETS = ["Not sure yet", "Under $1k", "$1k – $5k", "$5k – $15k", "$15k +"];

  var css = ""
  + ".tct{--p:#F2EEE6;--i:#0B0B0C;--h:#FF5A1F;--m:rgba(11,11,12,.68);--l:rgba(11,11,12,.18);--f:#fff;color:var(--i);font:15px/1.5 Inter,system-ui,sans-serif;max-width:720px;text-align:left}"
  + ".tct.on-dark{--i:#F2EEE6;--m:rgba(242,238,230,.62);--l:rgba(242,238,230,.24);--f:rgba(255,255,255,.05)}"
  + ".tct form{display:grid;grid-template-columns:1fr 1fr;gap:14px 16px}"
  + ".tct .full{grid-column:1/-1}"
  + ".tct label{display:block;font:700 10.5px/1.2 'JetBrains Mono',ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--m)}"
  + ".tct label b{color:var(--h);font-weight:700}"
  + ".tct input,.tct select,.tct textarea{font:15px/1.4 Inter,system-ui,sans-serif;color:var(--i);background:var(--f);border:1px solid var(--l);border-radius:2px;padding:12px 13px;width:100%;display:block;margin-top:7px;box-sizing:border-box;letter-spacing:0;text-transform:none;transition:border-color .15s,box-shadow .15s;-webkit-appearance:none;appearance:none}"
  + ".tct select{background-image:linear-gradient(45deg,transparent 50%,currentColor 50%),linear-gradient(135deg,currentColor 50%,transparent 50%);background-position:calc(100% - 18px) 52%,calc(100% - 13px) 52%;background-size:5px 5px;background-repeat:no-repeat;padding-right:34px}"
  + ".tct select option{color:#0B0B0C}"
  + ".tct textarea{min-height:140px;resize:vertical}"
  + ".tct input:focus,.tct select:focus,.tct textarea:focus{outline:none;border-color:var(--h);box-shadow:0 0 0 3px rgba(255,90,31,.22)}"
  + ".tct .hp{position:absolute!important;left:-9999px!important;width:1px;height:1px;overflow:hidden}"
  + ".tct .row{display:flex;flex-wrap:wrap;align-items:center;gap:14px;grid-column:1/-1;margin-top:4px}"
  + ".tct button{font:700 12px/1 'JetBrains Mono',ui-monospace,monospace;letter-spacing:.16em;text-transform:uppercase;background:var(--h);color:#0B0B0C;border:0;border-radius:2px;padding:16px 22px;cursor:pointer;transition:transform .15s,filter .15s}"
  + ".tct button:hover{transform:translateY(-1px);filter:brightness(1.05)}"
  + ".tct button[disabled]{opacity:.6;cursor:wait;transform:none}"
  + ".tct .note{font:500 11px/1.4 'JetBrains Mono',ui-monospace,monospace;letter-spacing:.06em;color:var(--m)}"
  + ".tct .msg{grid-column:1/-1;font:600 13px/1.4 Inter,system-ui,sans-serif;color:var(--h);min-height:1em}"
  + ".tct .done{border:1px solid var(--l);padding:28px;border-left:4px solid var(--h)}"
  + ".tct .done h3{font:400 clamp(28px,4vw,44px)/1 Anton,Impact,sans-serif;letter-spacing:.01em;text-transform:uppercase;margin:0 0 10px;color:var(--i)}"
  + ".tct .done p{margin:0;color:var(--m)}"
  + "@media (max-width:640px){.tct form{grid-template-columns:1fr}}";

  function el(t, a, h) { var e = document.createElement(t); for (var k in a) e.setAttribute(k, a[k]); if (h != null) e.innerHTML = h; return e; }
  function opts(list, sel) { return list.map(function (o) { return '<option' + (o === sel ? ' selected' : '') + '>' + o + '</option>'; }).join(''); }

  function build(host) {
    if (host.dataset.ready) return; host.dataset.ready = 1;
    var topic = host.getAttribute('data-topic') || '';
    host.classList.add('tct');
    host.innerHTML = ''
      + '<form novalidate>'
      + '<label>Name <b>*</b><input name="name" autocomplete="name" required maxlength="120"></label>'
      + '<label>Email <b>*</b><input name="email" type="email" autocomplete="email" required maxlength="200"></label>'
      + '<label>Company / studio<input name="company" autocomplete="organization" maxlength="160"></label>'
      + '<label>What is it about<select name="topic">' + opts(TOPICS, topic) + '</select></label>'
      + '<label class="full">Budget range<select name="budget">' + opts(BUDGETS) + '</select></label>'
      + '<label class="full">Message <b>*</b><textarea name="message" required maxlength="5000" placeholder="What are you making, and when do you need it?"></textarea></label>'
      + '<label class="hp" aria-hidden="true">Website<input name="website" tabindex="-1" autocomplete="off"></label>'
      + '<div class="msg" role="status" aria-live="polite"></div>'
      + '<div class="row"><button type="submit">SEND MESSAGE →</button><span class="note">REPLY WITHIN 1–2 BUSINESS DAYS · PACIFIC TIME</span></div>'
      + '</form>';
    var f = host.querySelector('form'), msg = host.querySelector('.msg'), btn = host.querySelector('button'), t0 = Date.now();
    f.addEventListener('submit', function (e) {
      e.preventDefault();
      var d = {}; new FormData(f).forEach(function (v, k) { d[k] = v; });
      if (!d.name.trim() || !d.message.trim() || !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(d.email.trim())) { msg.textContent = 'Please add your name, a valid email and a short message.'; return; }
      d.t = t0; d.page = location.href;
      btn.disabled = true; btn.textContent = 'SENDING…'; msg.textContent = '';
      fetch(API, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(d) })
        .then(function (r) { return r.json().then(function (j) { return { ok: r.ok && j.ok, j: j }; }); })
        .then(function (res) {
          if (!res.ok) throw new Error((res.j && res.j.error) || 'error');
          host.innerHTML = '<div class="done"><h3>MESSAGE SENT</h3><p>Thanks, ' + d.name.replace(/[<>&]/g, '') + '. I read every message myself and will reply to ' + d.email.replace(/[<>&]/g, '') + ' within one or two business days.</p></div>';
        })
        .catch(function () {
          btn.disabled = false; btn.textContent = 'SEND MESSAGE →';
          msg.innerHTML = 'That didn’t go through. Please try again in a minute, or message me on <a href="https://www.linkedin.com/in/henryortega" target="_blank" rel="noopener" style="color:inherit">LinkedIn</a>.';
        });
    });
  }

  function lum(c) { var m = c.match(/[\d.]+/g); if (!m || m.length < 3) return null; if (m.length > 3 && +m[3] < 0.5) return null; if (/^color\(/.test(c)) m = m.map(function (v, i) { return i < 3 ? v * 255 : v; }); return (0.2126 * m[0] + 0.7152 * m[1] + 0.0722 * m[2]) / 255; }
  function tone() {
    [].forEach.call(document.querySelectorAll('.tct'), function (h) {
      var e = h, L = null;
      while (e && e.nodeType === 1 && L === null) { L = lum(getComputedStyle(e).backgroundColor); e = e.parentElement; }
      if (L === null) L = lum(getComputedStyle(document.body).backgroundColor) || 1;
      h.classList.toggle('on-dark', L < 0.45);
    });
  }
  function init() {
    if (!document.getElementById('tct-css')) { var s = el('style', { id: 'tct-css' }); s.textContent = css; document.head.appendChild(s); }
    [].forEach.call(document.querySelectorAll('[data-tcontact]'), build);
    tone();
  }
  window.TigreContact = { init: init };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
  // pages that render sections with JS after load
  new MutationObserver(function () { if (document.querySelector('[data-tcontact]:not([data-ready])')) init(); }).observe(document.documentElement, { childList: true, subtree: true });
  // re-check light/dark when the site's Paper / Ink switch or system theme changes
  new MutationObserver(function () { setTimeout(tone, 60); setTimeout(tone, 400); }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme', 'class'] });
  document.addEventListener('click', function () { setTimeout(tone, 120); setTimeout(tone, 500); });
  if (window.matchMedia) matchMedia('(prefers-color-scheme: dark)').addEventListener('change', function () { setTimeout(tone, 60); });
})();
