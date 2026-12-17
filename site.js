(function(){
var still=matchMedia('(prefers-reduced-motion: reduce)').matches;

/* headings type themselves in, a caret riding the last letter; the text under them follows */
function split(h){h.setAttribute('aria-label',h.textContent);(function walk(n){[].slice.call(n.childNodes).forEach(function(c){
 if(c.nodeType===3){var f=document.createDocumentFragment();c.textContent.split(/(\s+)/).forEach(function(w){if(!w)return;if(/^\s+$/.test(w)){f.appendChild(document.createTextNode(w));return}
  var ws=document.createElement('span');ws.className='tw';ws.setAttribute('aria-hidden','true');w.split('').forEach(function(ch){var s=document.createElement('span');s.className='tc';s.textContent=ch;ws.appendChild(s)});f.appendChild(ws)});c.parentNode.replaceChild(f,c)}
 else if(c.nodeType===1)walk(c)})})(h)}
var hs=[].slice.call(document.querySelectorAll('[data-type]'));hs.forEach(split);
function count(el){var to=+el.dataset.count,t0=null;if(still){el.textContent=to;return}
 function step(t){if(!t0)t0=t;var p=Math.min(1,(t-t0)/1100);el.textContent=Math.round(to*(1-Math.pow(1-p,3)));if(p<1)requestAnimationFrame(step)}requestAnimationFrame(step)}
function after(h){var sec=h.closest('section')||document;[].forEach.call(sec.querySelectorAll('[data-after]'),function(e,i){setTimeout(function(){e.classList.add('in');[].forEach.call(e.querySelectorAll('[data-count]'),count)},i*140)})}
function run(h){if(h._r)return;h._r=1;var cs=[].slice.call(h.querySelectorAll('.tc'));
 if(still){cs.forEach(function(c){c.classList.add('v')});h.classList.add('done');after(h);return}
 var cu=document.createElement('i');cu.className='tcu';cu.setAttribute('aria-hidden','true');var i=0,sp=cs.length>60?3:2;
 (function tick(){var n=Math.min(cs.length,i+sp);for(;i<n;i++)cs[i].classList.add('v');var last=cs[i-1];if(last&&last.parentNode)last.parentNode.insertBefore(cu,last.nextSibling);
  if(i<cs.length)setTimeout(tick,32);else{h.classList.add('done');after(h);setTimeout(function(){cu.remove()},900)}})()}

var rise=[].slice.call(document.querySelectorAll('[data-rise],[data-after-solo]'));
if(!('IntersectionObserver' in window)){hs.forEach(run);rise.forEach(function(e){e.classList.add('in')})}
else{
 var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){run(e.target);io.unobserve(e.target)}})},{threshold:0,rootMargin:'0px 0px -14% 0px'});hs.forEach(function(h){io.observe(h)});
 var io2=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){var sib=[].slice.call(e.target.parentNode.children).filter(function(x){return x.hasAttribute('data-rise')});var k=Math.max(0,sib.indexOf(e.target));setTimeout(function(){e.target.classList.add('in')},(k%4)*90);io2.unobserve(e.target)}})},{threshold:.08});rise.forEach(function(e){io2.observe(e)});
 /* films only play while on screen */
 var io3=new IntersectionObserver(function(es){es.forEach(function(e){var v=e.target;if(e.isIntersecting){var p=v.play();if(p&&p.catch)p.catch(function(){})}else v.pause()})},{threshold:.05});[].forEach.call(document.querySelectorAll('section.film video'),function(v){io3.observe(v)});
}

/* nav turns solid once the hero is behind us */
var nav=document.getElementById('nav');function onS(){nav.classList.toggle('solid',scrollY>40||document.body.classList.contains('sub'))}addEventListener('scroll',onS,{passive:true});onS();

/* menus */
var burger=document.querySelector('.burger');if(burger)burger.addEventListener('click',function(){nav.classList.toggle('open')});
[].forEach.call(document.querySelectorAll('.drop'),function(d){var b=d.querySelector('button');b.addEventListener('click',function(ev){ev.stopPropagation();var o=d.classList.toggle('open');b.setAttribute('aria-expanded',o)})});
document.addEventListener('click',function(ev){[].forEach.call(document.querySelectorAll('.drop.open'),function(d){if(!d.contains(ev.target))d.classList.remove('open')});if(ev.target.closest&&ev.target.closest('#links a'))nav.classList.remove('open')});

/* founder film: one click starts it with sound and hands over to the native controls */
var fv=document.getElementById('fvid');if(fv){var pb=fv.parentNode.querySelector('.play');
 function go(){pb.classList.add('gone');fv.setAttribute('controls','');var p=fv.play();if(p&&p.catch)p.catch(function(){})}
 pb.addEventListener('click',go);fv.addEventListener('click',function(){if(!fv.hasAttribute('controls'))go()})}

/* studio tabs */
var tabs=[].slice.call(document.querySelectorAll('#studio .tabs button')),panes=[].slice.call(document.querySelectorAll('#studio .pane')),auto=!still,ti=0;
function show(p){tabs.forEach(function(t){t.classList.toggle('on',t.dataset.p===p)});panes.forEach(function(x){x.classList.toggle('on',x.dataset.p===p)})}
tabs.forEach(function(t){t.addEventListener('click',function(){auto=false;show(t.dataset.p)})});
/* Aineko: the prompt types itself, then each step lands and the studio follows it */
var log=document.getElementById('ailog');
if(log&&tabs.length){
 var pr=document.getElementById('aiprompt'),steps=[].slice.call(log.querySelectorAll('.ai-step')),txt=pr.getAttribute('data-text'),tm=[];
 function later(f,ms){tm.push(setTimeout(f,ms))}
 function reset(){tm.forEach(clearTimeout);tm=[];pr.textContent='';pr.classList.add('typing');steps.forEach(function(s){s.classList.remove('in','done','now')})}
 function play(){reset();auto=true;show('model');var i=0;
  (function type(){pr.textContent=txt.slice(0,i);if(i<txt.length){i+=2;later(type,22)}else{pr.classList.remove('typing');steps.forEach(function(s,k){later(function(){steps.forEach(function(q){if(q.classList.contains('now')){q.classList.remove('now');q.classList.add('done')}});s.classList.add('in','now');if(auto)show(s.dataset.tab);if(k===steps.length-1){later(function(){s.classList.remove('now');s.classList.add('done')},1600);later(play,9000)}},700+k*2100)})}})()}
 steps.forEach(function(s){s.addEventListener('click',function(){auto=false;show(s.dataset.tab)})});
 if(still){pr.textContent=txt;steps.forEach(function(s){s.classList.add('in','done')})}
 else if('IntersectionObserver' in window){var seen=false;new IntersectionObserver(function(es){if(es[0].isIntersecting&&!seen){seen=true;play()}},{threshold:.25}).observe(log)}
 else play();
}
})();
