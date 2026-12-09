document.body.classList.add('js');
const topbar=document.getElementById('topbar');
const hero=document.querySelector('.hero');
const chips=[...document.querySelectorAll('.chip')];
const secs=[...document.querySelectorAll('.sec')];
const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;

function onScroll(){
  const past=window.scrollY>hero.offsetHeight-90;
  topbar.classList.toggle('on',past);
}
onScroll();window.addEventListener('scroll',onScroll,{passive:true});

// scroll spy
if('IntersectionObserver' in window){
  const spy=new IntersectionObserver(es=>{
    es.forEach(e=>{
      if(!e.isIntersecting)return;
      const id=e.target.id;
      chips.forEach(c=>{
        const on=c.getAttribute('href')==='#'+id;
        c.classList.toggle('active',on);
        if(on){const r=c.getBoundingClientRect(),rr=document.getElementById('rail').getBoundingClientRect();
          if(r.left<rr.left||r.right>rr.right)c.scrollIntoView({inline:'center',block:'nearest',behavior:reduce?'auto':'smooth'});}
      });
    });
  },{rootMargin:'-45% 0px -50% 0px'});
  secs.forEach(s=>spy.observe(s));
}

// search
const wrap=document.getElementById('searchwrap'),q=document.getElementById('q'),empty=document.getElementById('emptyState');
document.getElementById('searchBtn').onclick=()=>{wrap.classList.add('open');setTimeout(()=>q.focus(),120);};
document.getElementById('qclose').onclick=()=>{wrap.classList.remove('open');q.value='';filter('');};
document.addEventListener('keydown',e=>{if(e.key==='Escape'){wrap.classList.remove('open');q.value='';filter('');}});
function filter(t){
  t=t.trim();
  let hits=0;
  secs.forEach(s=>{
    let n=0;
    s.querySelectorAll('.item').forEach(it=>{
      const hit=!t||it.dataset.k.includes(t);
      it.style.display=hit?'':'none';
      if(hit)n++;
    });
    s.style.display=n?'':'none';
    hits+=n;
  });
  document.querySelectorAll('.band').forEach(x=>x.style.display=t?'none':'');
  empty.classList.toggle('on',t&&hits===0);
}
q.addEventListener('input',e=>filter(e.target.value));
