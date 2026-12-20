/* Tigre System kit v2: one mark, one part code and one project index on every page */
(function(){
var ROOT='https://tigrestudio.co/';
var P=[['FW-01','OHM-01 Puffer High-Top','ohm/','Footwear · CMF'],['FW-02','PANTERA Basketball Boot','pantera/','Footwear · Pattern engineering'],['FW-13','JV Pattern Study','jv-pattern-study/','Footwear · Pattern + grading'],['AP-02','PINTA 01 · Colombian look','pinta-01/','Apparel · Pattern + 3D'],['AP-01','JV-JK02 Harrington','jk-harrington/','Apparel · Pattern + 3D'],['FW-03','Nike Tuned Air','#p11','Footwear · Tech packs'],['CD-01','City Shells','city-shells/','Computational · Structure'],['CM-01','Material Library','#material-library','CMF · Materials'],['CM-02','HESTIA × Knit Nodes','#hestia-knit-nodes','CMF · Robotics'],['RB-01','Robot Perforation','robot-perforation/','Robotics · Brand'],['ID-01','BASECAMP Radio','#basecamp','Product · Documentation'],['CD-02','Found Forms','found-forms/','Computational · CMF'],['CD-03','Attractor Systems','attractor-systems/','Computational · Fabrication']];
var T='<svg class="tsk-m" viewBox="0 0 24 28" aria-hidden="true"><path d="M0 0H20.75A3.25 3.25 0 0 1 24 3.25V7H15.75V28H8.25V7H0Z"/></svg>';
function run(){
 var me=document.documentElement.getAttribute('data-ts-code');var i=-1;
 for(var k=0;k<P.length;k++)if(P[k][0]===me)i=k;
 var b=document.querySelector('[data-ts-brand]');
 if(b&&!b.querySelector('.tsk-m')){b.insertAdjacentHTML('afterbegin',T);if(me)b.insertAdjacentHTML('beforeend','<span class="tsk-code">'+me+'</span>');}
 var R=document.documentElement;
 if(R.hasAttribute('data-ts-toggle')&&!document.querySelector('.tsk-tog')){var t=null;try{t=localStorage.getItem('tigre-theme')}catch(e){}if(t)R.dataset.theme=t;
  var bt=document.createElement('button');bt.type='button';bt.className='tsk-tog';bt.setAttribute('aria-label','Toggle light and dark mode');bt.textContent='Paper / Ink';
  bt.onclick=function(){var n=R.dataset.theme==='light'?'dark':'light';R.dataset.theme=n;try{localStorage.setItem('tigre-theme',n)}catch(e){}};
  var nv=b&&b.parentNode;if(nv)nv.appendChild(bt);}
 if(i<0||document.querySelector('.tsk'))return;
 var pv=P[(i-1+P.length)%P.length],nx=P[(i+1)%P.length],cur=P[i];
 var h='<section class="tsk" aria-label="Tigre Studio project index"><div class="tsk-w">'+
 '<p class="tsk-k">'+T.replace('tsk-m','tsk-m" style="font-size:16px')+'<span>Tigre Studio · Part '+(i+1)+' of '+P.length+'</span><b>'+cur[0]+'</b><span>'+cur[3]+'</span></p>'+
 '<h2 class="tsk-h">Built, <i>not generated.</i></h2>'+
 '<nav class="tsk-n" aria-label="More projects"><a href="'+ROOT+pv[2]+'"><small><b>← '+pv[0]+'</b>Previous part</small><strong>'+pv[1]+'</strong></a><a class="nx" href="'+ROOT+nx[2]+'"><small><b>'+nx[0]+' →</b>Next part</small><strong>'+nx[1]+'</strong></a></nav>'+
 '<div class="tsk-r"><a class="cta" href="'+ROOT+'contact/">Hire me · Contact</a><a href="'+ROOT+'#selected">All work</a><a href="'+ROOT+'downloads/Henry-Ortega-Resume.pdf">Résumé (PDF)</a><a href="https://www.linkedin.com/in/henryortega/" target="_blank" rel="noopener">LinkedIn</a><span>Henry Ortega · Footwear designer &amp; developer</span></div>'+
 '</div></section>';
 var f=document.querySelector('body > footer, footer.foot, footer');
 if(f)f.insertAdjacentHTML('beforebegin',h);else document.body.insertAdjacentHTML('beforeend',h);
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',run);else run();
})();
