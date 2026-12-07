/* Tigre tech-pack icons: <i data-tp-icon="gear"></i> becomes a 24-grid line icon (accent strokes marked .h). */
(()=>{const I={
 gear:"<circle cx='12' cy='12' r='3'/><path d='M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1 7 17M17 7l2.1-2.1'/><circle class='h' cx='12' cy='12' r='6.5'/>",
 ruler:"<path d='M3 17 17 3l4 4L7 21z'/><path class='h' d='M7 13l2 2M10 10l2 2M13 7l2 2'/>",
 cube:"<path d='M12 2 21 7v10l-9 5-9-5V7z'/><path class='h' d='M12 12 21 7M12 12v10M12 12 3 7'/>",
 layers:"<path d='M12 3 21 8l-9 5-9-5z'/><path class='h' d='M3 13l9 5 9-5'/><path d='M3 17.5l9 5 9-5'/>",
 hand:"<path d='M7 21v-7l-3-4 2-1 3 3V4a1.5 1.5 0 0 1 3 0v7'/><path d='M12 10V3a1.5 1.5 0 0 1 3 0v7M15 10V5a1.5 1.5 0 0 1 3 0v9c0 4-2 7-6 7H9'/><path class='h' d='M7 21h6'/>",
 joint:"<circle cx='6' cy='18' r='3'/><circle class='h' cx='18' cy='6' r='3'/><path d='M8 16 16 8'/>",
 link:"<circle cx='5' cy='12' r='2.5'/><circle cx='19' cy='12' r='2.5'/><path class='h' d='M7.5 12h9'/>",
 flange:"<circle cx='12' cy='12' r='9'/><circle class='h' cx='12' cy='12' r='4'/><circle cx='12' cy='5.5' r='1'/><circle cx='12' cy='18.5' r='1'/><circle cx='5.5' cy='12' r='1'/><circle cx='18.5' cy='12' r='1'/>",
 script:"<path d='M8 7 3 12l5 5M16 7l5 5-5 5'/><path class='h' d='M14 4l-4 16'/>",
 clay:"<path d='M5 19c0-6 3-11 7-11s7 5 7 11z'/><path class='h' d='M9 8c0-3 1.5-5 3-5s3 2 3 5'/>",
 swatch:"<rect x='3' y='3' width='8' height='18' rx='1'/><path class='h' d='M11 8l6-3 4 14-10 2'/>",
 render:"<rect x='3' y='5' width='18' height='14' rx='2'/><circle class='h' cx='9' cy='11' r='2.5'/><path d='m21 17-5-5-6 7'/>",
 web:"<circle cx='12' cy='12' r='9'/><path class='h' d='M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18'/>",
 check:"<circle cx='12' cy='12' r='9'/><path class='h' d='m8 12 3 3 5-6'/>",
 robot:"<rect x='6' y='7' width='12' height='10' rx='2'/><path d='M12 3v4M9 17v4M15 17v4'/><circle class='h' cx='10' cy='12' r='1.2'/><circle class='h' cx='14' cy='12' r='1.2'/>",
 data:"<ellipse cx='12' cy='5' rx='8' ry='3'/><path d='M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5'/><path class='h' d='M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3'/>"};
 const go=()=>document.querySelectorAll('[data-tp-icon]').forEach(e=>{const k=e.dataset.tpIcon;if(!I[k]||e.dataset.done)return;e.dataset.done=1;e.outerHTML=`<svg class="tp-i" viewBox="0 0 24 24" aria-hidden="true">${I[k]}</svg>`});
 window.TigreTP={icons:I,render:go};if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',go);else go()})();
