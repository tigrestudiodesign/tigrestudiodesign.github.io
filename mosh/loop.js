/* Mosh loops: play only in view, pause button, still frame under reduced motion */
(()=>{const rm=matchMedia('(prefers-reduced-motion: reduce)');
document.querySelectorAll('video[data-loop]').forEach(v=>{const b=v.parentNode.querySelector('.pp');let want=!rm.matches,seen=false;
const sync=()=>{if(want&&seen)v.play().catch(()=>{});else v.pause();if(b)b.textContent=want?'Pause':'Play'};
if(b)b.addEventListener('click',()=>{want=!want;sync()});rm.addEventListener('change',()=>{want=!rm.matches;sync()});
new IntersectionObserver(e=>{seen=e[0].isIntersecting;sync()},{threshold:.2}).observe(v);sync()})})();
