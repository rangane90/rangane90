'use strict';
const projects = [{"id":"inventory","repo":"inventory-shortage-risk","image":"inventory","area":"Operations","name":"Inventory Availability & Shortage Risk","data":"Fictional data · Materials planning","summary":"A drive skid needs 12 couplings; only 10 are available. Follow the shortfall through the bill of materials, work order, and purchase order.","points":[["Time-phased allocation","Applies stock and eligible purchase orders to demand in need-date order."],["Late is not covered","The January 22 receipt clears two units after the January 8 need date."],["Power BI Desktop","A companion two-page native project was opened and refreshed on Windows. The browser demo is separate."]],"tags":["Power BI","DAX","Python","Inventory"]},{"id":"project-controls","repo":"industrial-project-controls","image":"controls","area":"Project controls","name":"Industrial Project Schedule & Cost Controls","data":"Fictional data · Industrial installation","summary":"A two-week material delay pushes commissioning three workdays late. Compare what it costs to protect the original date.","points":[["Critical-path schedule","Uses a working-day calendar, dependency links, constraints, and float."],["Earned value","Separates schedule variance in euros from forecast slip in days."],["Recovery options","In this simulation, €1,800 of resequencing recovers the same three workdays as a €4,500 expedite."]],"tags":["Python","CPM","Earned value","Planning"]},{"id":"backlog","repo":"order-backlog-pipeline","image":"backlog","area":"Data engineering","name":"Order Backlog Data Pipeline","data":"Fictional data · Supply chain backlogs","summary":"Reconcile weekly order snapshots and show a planner which changes deserve attention, including PO-017 moving from January 8 to January 22.","points":[["Snapshot reconciliation","Compares stable order-line keys across the two reporting periods."],["Explicit transitions","Separates delayed, accelerated, filled, cancelled, and temporarily unobserved lines."],["Data quality","Quarantines invalid records and surfaces exceptions rather than guessing their status."]],"tags":["DuckDB","SQL","Python","Data quality"]},{"id":"forecasting","repo":"demand-forecasting-monitoring","image":"forecast","area":"Data science","name":"Demand Forecasting & Monitoring","data":"Public data · German electricity grid","summary":"Backtest a next-24-hour grid-load forecast against the same hour one week earlier and decide if it merits a shadow trial.","points":[["Held-out comparison","37.8% lower mean absolute error across 8,736 paired hours in the 2025 holdout."],["Baseline matters","The candidate still lost on 81 of 364 days. Retain the seasonal fallback."],["Monitoring replay","Separates injected input-feed gaps from an injected model error; this is not live dispatch validation."]],"tags":["Python","scikit-learn","Time series","SMARD"]},{"id":"workforce","repo":"warehouse-workforce-planning","image":"workforce","area":"Operations","name":"Warehouse Workforce Planning","data":"Fictional data · Warehouse capacity","summary":"Test whether staffing levels and overtime can absorb peak or absence scenarios, and see what work carries forward.","points":[["Shift capacity","Models scheduled coverage and capacity by shift."],["Scenario comparison","Separates added labor cost from the backlog remaining after overtime."],["Operational trade-offs","Compares a flexible staffing change with a larger peak demand scenario."]],"tags":["Python","Simulation","Staffing","Capacity"]},{"id":"lean","repo":"lean-six-sigma-pick-to-pack","image":"lean","area":"Operations","name":"Lean Six Sigma: Pick-to-Pack","data":"Fictional data · Process improvement","summary":"Use DMAIC to understand late pick-to-pack handoffs, then evaluate what a targeted pilot could change.","points":[["Measure","Defines the handoff and checks the baseline by shift."],["Analyze","Prioritizes a delay reason instead of treating all late lines alike."],["Improve and control","Separates a simulated pilot from the fictional baseline and defines how to monitor the process."]],"tags":["Lean Six Sigma","DMAIC","Python","Process improvement"]}];
const root=document.documentElement;
const theme=document.getElementById('theme');
const preference=matchMedia('(prefers-color-scheme: dark)');
function isDark(){return root.dataset.theme?root.dataset.theme==='dark':preference.matches;}
function syncTheme(){theme.setAttribute('aria-pressed',String(isDark()));const glyph=theme.querySelector('path');glyph.setAttribute('d',isDark()?'M12 2v3m0 14v3M2 12h3m14 0h3M5 5l2 2m10 10 2 2M19 5l-2 2M7 17l-2 2M16 12a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z':'M20.4 15.3A8.8 8.8 0 0 1 8.8 3.6a8.8 8.8 0 1 0 11.6 11.7Z');}
theme.addEventListener('click',()=>{root.dataset.theme=isDark()?'light':'dark';try{localStorage.setItem('ar-portfolio-theme',root.dataset.theme);}catch{}syncTheme();});
preference.addEventListener('change',syncTheme);syncTheme();theme.hidden=false;
const tabs=[...document.querySelectorAll('[role=tab]')];
function select(index,focus){tabs.forEach((tab,i)=>{const active=i===index;tab.setAttribute('aria-selected',String(active));tab.tabIndex=active?0:-1;document.getElementById(tab.getAttribute('aria-controls')).hidden=!active;});
document.getElementById('explain').textContent=tabs[index].dataset.explain;if(focus)tabs[index].focus();}
tabs.forEach((tab,i)=>{tab.addEventListener('click',()=>select(i,false));tab.addEventListener('keydown',e=>{const n=tabs.length;const next={ArrowDown:(i+1)%n,ArrowRight:(i+1)%n,ArrowUp:(i+n-1)%n,ArrowLeft:(i+n-1)%n,Home:0,End:n-1}[e.key];if(next===undefined)return;e.preventDefault();select(next,true);});});
select(0,false);
document.querySelector('.tablist').hidden=false;
const drawer=document.getElementById('detail'), close=document.getElementById('close');
const projectById=new Map(projects.map(p=>[p.id,p]));
const share=document.getElementById('share-case'), shareStatus=document.getElementById('share-status');
const search=document.getElementById('query'), filters=[...document.querySelectorAll('[data-area]')], cards=[...document.querySelectorAll('.card')];
const sectionLinks=[...document.querySelectorAll('header .nav a,header .menu-panel a')];
const sections=[...document.querySelectorAll('main>section[id]')].filter(s=>sectionLinks.some(a=>a.hash==='#'+s.id));
let area='All', invoker, currentCase='';
const stateKey='ar-portfolio-catalog-v1';
function updateCatalog(save=true){
 const tokens=search.value.toLowerCase().trim().split(/\s+/).filter(Boolean);let count=0;
 cards.forEach(card=>{
  const p=projectById.get(card.dataset.project);
  const content=[p.name,p.summary,p.area,p.data,...p.tags,...p.points.flat()].join(' ').toLowerCase();
  const found=(area==='All'||p.area===area)&&tokens.every(token=>content.includes(token));
  card.hidden=!found;if(found)count++;
 });
 filters.forEach(x=>x.setAttribute('aria-pressed',String(x.dataset.area===area)));
 document.getElementById('results').textContent=count+' '+(count===1?'project':'projects');
 document.getElementById('empty').hidden=count!==0;
 if(save){try{sessionStorage.setItem(stateKey,JSON.stringify({query:search.value,area}));}catch{}}
}
try{
 const saved=JSON.parse(sessionStorage.getItem(stateKey)||'null');
 if(saved&&typeof saved.query==='string'){
  search.value=saved.query;
  if(filters.some(b=>b.dataset.area===saved.area))area=saved.area;
 }
}catch{}
search.disabled=false;search.closest('label').hidden=false;
search.addEventListener('input',()=>updateCatalog());
search.addEventListener('search',()=>updateCatalog());
filters.forEach(button=>{button.disabled=false;button.addEventListener('click',()=>{area=button.dataset.area;updateCatalog();});});
document.querySelector('.filters').hidden=false;
document.getElementById('clear-filters').addEventListener('click',()=>{search.value='';area='All';updateCatalog();search.focus();});
updateCatalog(false);

function activeSection(id){
 for(const a of sectionLinks){
  if(a.hash==='#'+id)a.setAttribute('aria-current','location');
  else a.removeAttribute('aria-current');
 }
}
const bar=document.querySelector('header.bar');
function markSection(){
 const y=window.scrollY, view=document.documentElement.clientHeight;
 const line=bar.getBoundingClientRect().bottom+Math.min(96,view*.14);
 let id='';
 if(y>=60)for(const section of sections){
  if(section.getBoundingClientRect().top<=line)id=section.id;
 }
 if(y>=60&&Math.ceil(y+view)>=document.documentElement.scrollHeight-2)id='about';
 activeSection(id);
}
let tick=0;
function queueMark(){if(!tick)tick=requestAnimationFrame(()=>{tick=0;markSection();});}
window.addEventListener('scroll',queueMark,{passive:true});
window.addEventListener('resize',queueMark,{passive:true});
window.addEventListener('hashchange',queueMark);
window.addEventListener('load',queueMark);
const plainClick=e=>!e.defaultPrevented&&e.button===0&&!e.metaKey&&!e.ctrlKey&&!e.shiftKey&&!e.altKey;
const menu=document.querySelector('.jump');
const summary=menu.querySelector('summary');
function sectionFocus(section){const h=section.querySelector('h2,h3')||section;h.tabIndex=-1;h.focus({preventScroll:true});}
sectionLinks.forEach(link=>link.addEventListener('click',e=>{
 if(!plainClick(e))return;
 const section=document.getElementById(link.hash.slice(1));if(!section)return;
 e.preventDefault();
 const keyboard=e.detail===0;
 if(menu.open)menu.open=false;
 if(location.hash!==link.hash)history.pushState(null,'',link.hash);
 activeSection(section.id==='contact'?'about':section.id);
 section.scrollIntoView({behavior:'instant'});
 if(keyboard)sectionFocus(section);
}));
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&menu.open){menu.open=false;summary.focus();}});
queueMark();

function addItem(text){const e=document.createElement('li');e.textContent=text;return e;}
function caseURL(id){
 const url=new URL(location.pathname,location.origin);
 url.searchParams.set('case',id);url.hash='work';return url;
}
function showCase(p,target){
 invoker=target;currentCase=p.id;
 document.getElementById('detail-context').textContent=p.data;
 document.getElementById('detail-title').textContent=p.name;
 const pic=document.getElementById('detail-image');pic.src='portfolio-assets/'+p.image+'.webp';pic.alt=p.name+' project output';
 document.getElementById('detail-summary').textContent=p.summary;
 document.getElementById('detail-points').replaceChildren(...p.points.map(([k,v])=>{const li=addItem('');const strong=document.createElement('strong');strong.textContent=k+': ';li.append(strong,v);return li;}));
 document.getElementById('detail-tags').replaceChildren(...p.tags.map(addItem));
 document.getElementById('detail-demo').href=p.id+'/';
 document.getElementById('detail-repo').href='https://github.com/rangane90/'+p.repo;
 shareStatus.textContent='';share.textContent='Copy case link';
 if(!drawer.open)drawer.showModal();
 drawer.scrollTop=0;close.focus({preventScroll:true});
}
function syncCase(){
 const id=new URL(location.href).searchParams.get('case');
 const p=projectById.get(id);
 if(p){
  if(!drawer.open||currentCase!==id)showCase(p,cards.find(c=>c.dataset.project===id&&!c.hidden));
 }else if(drawer.open){drawer.close();}
}
function requestClose(){
 if(history.state?.portfolioDrawer){history.back();return;}
 const url=new URL(location.href);url.searchParams.delete('case');history.replaceState(null,'',url);
 drawer.close();
}
if(typeof drawer.showModal==='function'){
 const caseTriggers=[...document.querySelectorAll('[data-project]')];
 caseTriggers.forEach(node=>{
  const id=node.dataset.project;
  if(node.matches('a')){
   node.href=caseURL(id).href;
   node.querySelector('.sr').textContent='View case study: ';
  }else node.hidden=false;
  node.addEventListener('click',e=>{
   if(!plainClick(e))return;
   e.preventDefault();
   const url=new URL(location.href);url.searchParams.set('case',id);url.hash='work';
   history.pushState({portfolioDrawer:true},'',url);
   showCase(projectById.get(id),node);
  });
 });
 close.addEventListener('click',requestClose);
 drawer.addEventListener('cancel',e=>{e.preventDefault();requestClose();});
 drawer.addEventListener('click',e=>{if(e.target===drawer)requestClose();});
 drawer.addEventListener('close',()=>{
  currentCase='';
  if(invoker?.getClientRects().length)invoker.focus({preventScroll:true});
  else sectionFocus(document.getElementById('work'));
 });
 window.addEventListener('popstate',()=>{syncCase();queueMark();});
 window.addEventListener('pageshow',syncCase);
 if(navigator.clipboard?.writeText){
  share.hidden=false;
  share.addEventListener('click',async()=>{
   try{await navigator.clipboard.writeText(caseURL(currentCase).href);share.textContent='Link copied';shareStatus.textContent='Case link copied.';}
   catch{shareStatus.textContent='Could not copy. You can copy this case link from your address bar.';}
  });
 }
 syncCase();
}
