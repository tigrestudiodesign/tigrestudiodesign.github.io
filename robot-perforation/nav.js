/* ROBOT PERFORATION · shared nav behaviour: scroll-spy, self-scrolling section row, progress, side index */
(function(){
  var nav=document.querySelector('.rpn');if(!nav)return;
  var chips=[].slice.call(nav.querySelectorAll('.rpn-chips a'));
  var row=nav.querySelector('.rpn-chips');
  var here=nav.querySelector('.rpn-here');
  var bar=nav.querySelector('.rpn-bar');
  var prev=nav.querySelector('.rpn-arr.pv'),next=nav.querySelector('.rpn-arr.nx');
  var dLinks=[].slice.call(document.querySelectorAll('.rpn-grp.cur li a'));
  var secs=chips.map(function(a){return document.getElementById(a.getAttribute('href').slice(1))});
  var cur=-1;
  function setActive(i){
    if(i===cur)return;cur=i;
    chips.forEach(function(a,k){a.classList.toggle('on',k===i);if(k===i)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current')});
    dLinks.forEach(function(a,k){a.classList.toggle('on',k===i)});
    if(here)here.innerHTML=i<0?'<b>00</b> / '+pad(chips.length):'<b>'+pad(i+1)+'</b> / '+pad(chips.length);
    if(prev)prev.disabled=i<=0;if(next)next.disabled=i>=chips.length-1;
    if(i>=0&&row){var a=chips[i];var target=a.offsetLeft-(row.clientWidth-a.offsetWidth)/2;row.scrollTo({left:Math.max(0,target),behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'})}
  }
  function pad(n){return(n<10?'0':'')+n}
  var ticking=false;
  function onScroll(){
    if(ticking)return;ticking=true;
    requestAnimationFrame(function(){
      ticking=false;
      var line=nav.offsetHeight+window.innerHeight*0.25,idx=-1;
      for(var k=0;k<secs.length;k++){if(secs[k]&&secs[k].getBoundingClientRect().top<=line)idx=k}
      setActive(idx);
      var h=document.documentElement,max=h.scrollHeight-window.innerHeight;
      if(bar)bar.style.transform='scaleX('+(max>0?Math.min(1,window.scrollY/max):0)+')';
    });
  }
  window.addEventListener('scroll',onScroll,{passive:true});window.addEventListener('resize',onScroll);onScroll();
  function go(i){var s=secs[i];if(s)s.scrollIntoView({behavior:'smooth',block:'start'})}
  if(prev)prev.addEventListener('click',function(){go(Math.max(0,cur-1))});
  if(next)next.addEventListener('click',function(){go(Math.min(chips.length-1,cur+1))});
  /* side index drawer */
  var btn=nav.querySelector('.rpn-idx'),drawer=document.getElementById('rpn-drawer'),scrim=document.querySelector('.rpn-scrim'),x=drawer&&drawer.querySelector('.rpn-x');
  function open(){document.body.classList.add('rpn-open','rpn-lock');drawer.removeAttribute('inert');btn.setAttribute('aria-expanded','true');var on=drawer.querySelector('li a.on')||x;setTimeout(function(){on.focus({preventScroll:true});if(on.scrollIntoView)on.scrollIntoView({block:'center'})},60)}
  function close(f){document.body.classList.remove('rpn-open','rpn-lock');drawer.setAttribute('inert','');btn.setAttribute('aria-expanded','false');if(f!==false)btn.focus({preventScroll:true})}
  if(btn&&drawer){
    drawer.setAttribute('inert','');
    btn.addEventListener('click',function(){document.body.classList.contains('rpn-open')?close():open()});
    if(x)x.addEventListener('click',function(){close()});
    if(scrim)scrim.addEventListener('click',function(){close()});
    document.addEventListener('keydown',function(e){if(e.key==='Escape'&&document.body.classList.contains('rpn-open'))close()});
    drawer.addEventListener('click',function(e){var a=e.target.closest('a');if(a&&a.getAttribute('href').charAt(0)==='#')close(false)});
  }
})();
