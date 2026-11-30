/* Novo Tours — общий JS: меню, избранное, шаринг, вкладки, каталог, заявка. Без зависимостей. */
(function(){
"use strict";
var $=function(s,r){return(r||document).querySelector(s)},$$=function(s,r){return[].slice.call((r||document).querySelectorAll(s))};
var WORKER_URL="https://novotours-bb57.nowotours.workers.dev",YM_ID="114045220";
function goal(n){try{if(window.ym)ym(YM_ID,"reachGoal",n)}catch(e){}}
function toast(m){var t=$("#nvToast");if(!t){t=document.createElement("div");t.id="nvToast";t.className="nv-toast";t.setAttribute("role","status");document.body.appendChild(t)}
 t.textContent=m;t.classList.add("show");clearTimeout(t._t);t._t=setTimeout(function(){t.classList.remove("show")},2800)}
/* хранилище: безопасно, если localStorage недоступен */
var store={get:function(k,d){try{var v=localStorage.getItem(k);return v?JSON.parse(v):d}catch(e){return d}},set:function(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}};
/* меню */
var bg=$(".nv-burger"),nav=$(".nv-nav");
if(bg&&nav){bg.addEventListener("click",function(){var o=nav.classList.toggle("open");bg.setAttribute("aria-expanded",o)});
 nav.addEventListener("click",function(e){if(e.target.closest("a"))nav.classList.remove("open")})}
/* появление при прокрутке */
if("IntersectionObserver"in window){var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add("in");io.unobserve(e.target)}})},{rootMargin:"0px 0px -8% 0px"});
 $$(".nv-reveal").forEach(function(el){io.observe(el)})}else $$(".nv-reveal").forEach(function(el){el.classList.add("in")});
/* избранное */
function favs(){return store.get("nt_favs",[])}
function paintFavs(){var f=favs();$$("[data-fav]").forEach(function(b){var on=f.indexOf(b.dataset.fav)>-1;b.setAttribute("aria-pressed",on);b.setAttribute("aria-label",on?"Убрать из избранного":"В избранное")})}
document.addEventListener("click",function(e){var b=e.target.closest("[data-fav]");if(!b)return;e.preventDefault();e.stopPropagation();
 var f=favs(),k=b.dataset.fav,i=f.indexOf(k);if(i>-1)f.splice(i,1);else{f.push(k);goal("fav_add")}store.set("nt_favs",f);paintFavs();
 toast(i>-1?"Убрано из избранного":"Добавлено в избранное");document.dispatchEvent(new Event("nv-favs"))});
paintFavs();
/* шаринг */
document.addEventListener("click",function(e){var b=e.target.closest("[data-share]");if(!b)return;
 var d={title:document.title,text:b.dataset.share||document.title,url:location.href.split("#")[0]};
 if(navigator.share){navigator.share(d).catch(function(){})}
 else if(navigator.clipboard){navigator.clipboard.writeText(d.url).then(function(){toast("Ссылка скопирована")},function(){toast(d.url)})}else toast(d.url);goal("share")});
/* вкладки */
$$("[data-tabs]").forEach(function(g){var bs=$$("button",g),ps=$$(".nv-panel",document.getElementById(g.dataset.tabs));
 bs.forEach(function(b,i){b.addEventListener("click",function(){bs.forEach(function(x,j){x.classList.toggle("on",i===j);x.setAttribute("aria-selected",i===j)});ps.forEach(function(p,j){p.classList.toggle("on",i===j)})})})});
/* подсветка пункта оглавления */
var toc=$$(".nv-toc a");if(toc.length&&"IntersectionObserver"in window){var map={};toc.forEach(function(a){map[a.getAttribute("href").slice(1)]=a});
 var io2=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){toc.forEach(function(a){a.classList.remove("on")});var a=map[e.target.id];if(a)a.classList.add("on")}})},{rootMargin:"-30% 0px -60% 0px"});
 Object.keys(map).forEach(function(id){var s=document.getElementById(id);if(s)io2.observe(s)})}
/* ===== заявка ===== */
function openBooking(o){o=o||{};
 var d=document.getElementById("nvbk");if(!d)return;
 var f=d.querySelector("form");f.style.display="";d.querySelector(".ok").style.display="none";d.querySelector(".ok h3").textContent="Спасибо!";
 ["tour","from","dates","pax","dur","budget"].forEach(function(k){var el=f.elements[k];if(el&&o[k]!=null&&o[k]!=="")el.value=o[k]});
 d.showModal();goal("book_click")}
window.NV={openBooking:openBooking,toast:toast};
document.addEventListener("click",function(e){var b=e.target.closest("[data-nv-book]");if(!b)return;e.preventDefault();
 var fp=document.getElementById("fp");openBooking({tour:b.dataset.nvBook,dates:b.dataset.dates,pax:fp?fp.value:""});});
/* виджет «Подобрать тур»: страна и параметры передаются в заявку */
$$(".nv-pick").forEach(function(f){
 var qs=new URLSearchParams(location.search),c=qs.get("country");if(c&&f.elements.country){[].forEach.call(f.elements.country.options,function(o){if(o.dataset.slug===c||o.value===c)f.elements.country.value=o.value})}
 f.addEventListener("submit",function(e){e.preventDefault();var g=function(n){return f.elements[n]?f.elements[n].value:""};
  openBooking({tour:g("country"),from:g("from"),dates:g("date"),pax:g("pax"),dur:g("dur"),budget:g("budget")});goal("pick_submit")})});
/* отправка заявки: тайм-аут 12 с, дубль-защита пишется только после УСПЕШНОЙ отправки */
function nvPost(url,text,ms){return new Promise(function(res,rej){var ac=window.AbortController?new AbortController():null,done=false,tm=setTimeout(function(){if(done)return;done=true;if(ac)ac.abort();rej(new Error("timeout"))},ms||12000);
 fetch(url,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({text:text}),signal:ac?ac.signal:undefined}).then(function(r){if(done)return;done=true;clearTimeout(tm);if(!r.ok)rej(new Error("http "+r.status));else res()},function(err){if(done)return;done=true;clearTimeout(tm);rej(err)})})}
var nvf=document.querySelector("#nvbk form");
if(nvf){var u=new URLSearchParams(location.search),src=[u.get("utm_source"),u.get("utm_campaign")].filter(Boolean).join("/")||document.referrer||"прямой заход";
 nvf.addEventListener("submit",function(e){e.preventDefault();var F=nvf.elements;if(F.hp.value)return;if(nvf.dataset.busy)return;
  var btn=nvf.querySelector('[type=submit]'),btn0=btn?btn.textContent:"";
  var tour=F.tour.value,ph=F.phone.value.replace(/[^\d+]/g,""),key=tour+ph,last=store.get("nt_last",null);
  var msg="Новая заявка Novo Tours\nТур/страна: "+(tour||"—")+"\nВылет: "+F.from.value+"\nДаты: "+(F.dates.value||"—")+"\nТуристов: "+F.pax.value+"\nПродолжительность: "+(F.dur.value||"—")+"\nБюджет: "+(F.budget.value||"—")+"\nИмя: "+F.name.value+"\nТелефон: "+F.phone.value+"\nКомментарий: "+(F.comment.value||"—")+"\nСтраница: "+location.pathname+"\nИсточник: "+src;
  var d=document.getElementById("nvbk");function done(t,okLead){nvf.style.display="none";d.querySelector(".ok h3").textContent=okLead===false?"Не удалось отправить":"Спасибо!";if(t)d.querySelector(".okt").textContent=t;d.querySelector(".ok").style.display="block";if(okLead!=="dup")goal(okLead===false?"lead_fallback":"lead")}
  function unlock(){nvf.dataset.busy="";if(btn){btn.disabled=false;btn.textContent=btn0}}
  if(last&&last.k===key&&Date.now()-last.t<6e5){done("Эту заявку мы уже получили. Свяжемся с вами в ближайшее время.","dup");return}
  nvf.dataset.busy="1";if(btn){btn.disabled=true;btn.textContent="Отправляем…"}
  nvPost(WORKER_URL,msg,12000).then(function(){store.set("nt_last",{k:key,t:Date.now()});unlock();done()},function(){unlock();try{if(navigator.clipboard)navigator.clipboard.writeText(msg).catch(function(){})}catch(x){}done("",false);d.querySelector(".okt").innerHTML='Заявка не отправилась автоматически. Текст скопирован — напишите ИИ-менеджеру <a href="https://t.me/Novotoursaibot" target="_blank" rel="noopener">@Novotoursaibot</a> или на <a href="mailto:Nowotours@gmail.com?subject='+encodeURIComponent("Заявка Novo Tours")+'&body='+encodeURIComponent(msg)+'">Nowotours@gmail.com</a>.'})})}
/* ===== горящие туры: скрытие улетевших, фильтры, сортировка (карточки уже есть в HTML) ===== */
var tgrid=$("#grid");
if(tgrid){
 var tn=new Date(),today=tn.getFullYear()+"-"+("0"+(tn.getMonth()+1)).slice(-2)+"-"+("0"+tn.getDate()).slice(-2);
 $$(".card[data-k]",tgrid).forEach(function(c){if(c.dataset.k<=today)c.parentNode.removeChild(c)});
 if(!$("#fc")){var em0=$("#empty");if(em0)em0.style.display=$$(".card",tgrid).length?"none":"block"}else{
 var tcards=$$(".card[data-k]",tgrid),fc=$("#fc"),ft=$("#ft"),fm=$("#fm"),fb=$("#fb"),fs=$("#fs"),chips=$("#chips"),empty=$("#empty"),tcs=[];
 tcards.forEach(function(c){if(tcs.indexOf(c.dataset.c)<0)tcs.push(c.dataset.c)});
 while(fc.options.length>1)fc.remove(1);
 tcs.forEach(function(c){var o=document.createElement("option");o.textContent=c;o.value=c;fc.appendChild(o)});
 [["","Все"],["abroad","Зарубежные туры"],["custom","Индивидуальные"]].forEach(function(a){var b=document.createElement("button");b.type="button";b.textContent=a[1];b.dataset.v=a[0];b.addEventListener("click",function(){ft.value=a[0];renderTours()});chips.appendChild(b)});
 var renderTours=function(){var c=fc.value,m=+fm.value,bd=+fb.value,ty=ft.value,n=0;
  var list=tcards.filter(function(x){var d=x.dataset,p=+d.p,ms=d.m?d.m.split(",").map(Number):[];
   var ok=(!c||d.c===c)&&(!ty||d.t===ty)&&(!m||!ms.length||ms.indexOf(m)>-1)&&(!bd||!p||p<=bd);x.hidden=!ok;if(ok)n++;return ok});
  list.sort(fs.value==="price"?function(a,b){return(+a.dataset.p||9e9)-(+b.dataset.p||9e9)}:function(a,b){return a.dataset.k<b.dataset.k?-1:1});
  list.forEach(function(x){tgrid.appendChild(x)});
  empty.style.display=n?"none":"block";
  $$("button",chips).forEach(function(b){b.className=b.dataset.v===ty?"on":""})};
 [fc,ft,fm,fs].forEach(function(el){el.addEventListener("change",renderTours)});fb.addEventListener("input",renderTours);
 $("#go").addEventListener("click",function(){renderTours();goal("search");$("#tours").scrollIntoView()});
 renderTours()}}
/* ===== баннер cookie: выбор хранится в localStorage (nv_cookie = yes/no), «Принять» запускает Метрику ===== */
var nck=document.getElementById("nvck");
if(nck){var nst=null;try{nst=localStorage.getItem("nv_cookie")}catch(x){}
 if(!nst)nck.hidden=false;
 nck.addEventListener("click",function(e){var b=e.target.closest("[data-ck]");if(!b)return;var v=b.getAttribute("data-ck");try{localStorage.setItem("nv_cookie",v)}catch(x){}nck.hidden=true;if(v==="yes"&&window.nvMetrika)nvMetrika()});
 document.addEventListener("click",function(e){var o=e.target.closest("[data-ck-open]");if(o){e.preventDefault();nck.hidden=false}})}
/* ===== каталог стран ===== */
var cat=$("#catGrid");
if(cat){var cards=$$(".nv-card",cat),st={q:"",cont:"",type:"",sort:"name",fav:false},F=function(i){return document.getElementById(i)};
 var apply=function(){var q=st.q.trim().toLowerCase(),f=favs(),n=0;
  cards.forEach(function(c){var ok=(!q||c.dataset.text.indexOf(q)>-1)&&(!st.cont||c.dataset.cont===st.cont)&&(!st.type||c.dataset.types.split(",").indexOf(st.type)>-1)&&(!st.fav||f.indexOf("c:"+c.dataset.slug)>-1);c.hidden=!ok;if(ok)n++});
  var s=st.sort,arr=cards.slice().sort(function(a,b){return s==="budget"?(+a.dataset.bud)-(+b.dataset.bud):s==="budget-desc"?(+b.dataset.bud)-(+a.dataset.bud):a.dataset.name.localeCompare(b.dataset.name,"ru")});
  arr.forEach(function(c){cat.appendChild(c)});F("catEmpty").style.display=n?"none":"block";F("catCount").textContent=n};
 F("catQ").addEventListener("input",function(){st.q=this.value;apply()});
 ["catCont","catType","catSort"].forEach(function(id){F(id).addEventListener("change",function(){st[id==="catCont"?"cont":id==="catType"?"type":"sort"]=this.value;apply()})});
 F("catFav").addEventListener("click",function(){st.fav=!st.fav;this.classList.toggle("on",st.fav);apply()});
 document.addEventListener("nv-favs",function(){if(st.fav)apply()});
 var h=location.hash.match(/^#cont=(.+)$/);if(h){F("catCont").value=decodeURIComponent(h[1]);st.cont=F("catCont").value}
 apply()}
/* ===== страница избранного ===== */
var fl=$("#favList");
if(fl){var render=function(){var f=favs();fetch("/static/data/index.json").then(function(r){return r.json()}).then(function(db){
  var out="",cs=db.countries.filter(function(c){return f.indexOf("c:"+c.slug)>-1}),ss=[];
  db.countries.forEach(function(c){c.sights.forEach(function(s){if(f.indexOf("s:"+c.slug+":"+s)>-1)ss.push([c,s])})});
  if(cs.length){out+="<h2 class='nv-h2'>Страны</h2><div class='nv-tiles'>"+cs.map(function(c){return"<div class='nv-tile'><h3>"+c.name+"</h3><p>"+c.tagline+"</p><a href='/countries/"+c.slug+"/'>Открыть страницу →</a></div>"}).join("")+"</div>"}
  if(ss.length){out+="<h2 class='nv-h2' style='margin-top:32px'>Места</h2><div class='nv-tiles'>"+ss.map(function(x){return"<div class='nv-tile'><h3>"+x[1]+"</h3><p>"+x[0].name+"</p><a href='/countries/"+x[0].slug+"/#sights'>К месту →</a></div>"}).join("")+"</div>"}
  fl.innerHTML=out||"<div class='nv-box'><p>Пока пусто. Нажмите сердечко на карточке страны или места — и они появятся здесь. Избранное хранится только в вашем браузере.</p><a class='nv-btn' href='/countries/'>Открыть каталог стран</a></div>"})
  .catch(function(){fl.textContent="Не удалось загрузить данные."})};
 render();document.addEventListener("nv-favs",render)}
})();
