(function(){
var K='__KEY__',N=__N__,done={};try{done=JSON.parse(localStorage.getItem(K)||'{}')}catch(x){}
var vs=[].slice.call(document.querySelectorAll('.view')),pick=document.getElementById('pick'),pg=document.getElementById('pg');
function paint(){var n=0;document.querySelectorAll('.sl a').forEach(function(a){var id=a.dataset.s,ok=!!done[id];a.classList.toggle('ok',ok);if(ok)n++});
document.querySelectorAll('.done').forEach(function(b){var ok=!!done[b.dataset.done];b.classList.toggle('ok',ok);b.textContent=ok?'Đã học ✓':'Đánh dấu đã học'});
if(pg)pg.textContent=N?('Đã học '+n+'/'+N+' chương'):''}
function show(){var id=location.hash.slice(1),v=document.getElementById(id);if(!v||!v.classList.contains('view')){v=vs[0];id=v.id}
vs.forEach(function(x){x.hidden=x!==v});pick.value=id;
document.querySelectorAll('.sl a').forEach(function(a){var on=a.getAttribute('href')==='#'+id;a.classList.toggle('on',on);if(on)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')});
window.scrollTo(0,0);requestAnimationFrame(function(){window.scrollTo(0,0)})}
window.addEventListener('hashchange',show);
pick.addEventListener('change',function(){location.hash=pick.value});
document.addEventListener('click',function(e){var b=e.target.closest('button');if(!b||!b.dataset.done)return;
if(done[b.dataset.done])delete done[b.dataset.done];else done[b.dataset.done]=1;try{localStorage.setItem(K,JSON.stringify(done))}catch(x){}paint()});
var q=document.getElementById('q');if(q){var it=[].slice.call(document.querySelectorAll('#gl>div')),em=document.getElementById('qe');
function norm(s){return s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/đ/g,'d')}
var ix=it.map(function(d){return norm(d.dataset.t)});
q.addEventListener('input',function(){var k=norm(q.value.trim()),n=0;it.forEach(function(d,i){var h=k&&ix[i].indexOf(k)<0;d.hidden=h;if(!h)n++});em.hidden=n>0})}
paint();show();
})();
