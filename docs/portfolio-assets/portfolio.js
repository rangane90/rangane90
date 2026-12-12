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
const drawer=document.getElementById('detail'), close=document.getElementById('close');
const projectById=new Map(projects.map(p=>[p.id,p]));
let invoker;
function addItem(text){const e=document.createElement('li');e.textContent=text;return e;}
function openDetails(p,target){
 invoker=target;
 document.getElementById('detail-context').textContent=p.data;
 document.getElementById('detail-title').textContent=p.name;
 const pic=document.getElementById('detail-image');pic.src='portfolio-assets/'+p.image+'.webp';pic.alt=p.name+' project output';
 document.getElementById('detail-summary').textContent=p.summary;
 document.getElementById('detail-points').replaceChildren(...p.points.map(([k,v])=>{const li=addItem('');const strong=document.createElement('strong');strong.textContent=k+': ';li.append(strong,v);return li;}));
 document.getElementById('detail-tags').replaceChildren(...p.tags.map(addItem));
 document.getElementById('detail-demo').href=p.id+'/';
 document.getElementById('detail-repo').href='https://github.com/rangane90/'+p.repo;
 drawer.showModal();drawer.scrollTop=0;close.focus({preventScroll:true});
}
document.querySelectorAll('[data-project]').forEach(node=>node.addEventListener('click',()=>openDetails(projectById.get(node.dataset.project),node)));
close.addEventListener('click',()=>drawer.close());
drawer.addEventListener('click',e=>{if(e.target===drawer)drawer.close();});
drawer.addEventListener('close',()=>invoker?.focus({preventScroll:true}));
const search=document.getElementById('query'), filters=[...document.querySelectorAll('[data-area]')], cards=[...document.querySelectorAll('.card')];
let area='All';
function update(){
 const tokens=search.value.toLowerCase().trim().split(/\s+/).filter(Boolean);let count=0;
 cards.forEach(card=>{const p=projectById.get(card.dataset.project);const content=[p.name,p.summary,p.area,p.data,...p.tags,...p.points.flat()].join(' ').toLowerCase();const found=(area==='All'||p.area===area)&&tokens.every(token=>content.includes(token));card.hidden=!found;if(found)count++;});
 document.getElementById('results').textContent=count+' '+(count===1?'project':'projects');
 document.getElementById('empty').hidden=count!==0;
}
search.disabled=false;search.addEventListener('input',update);search.addEventListener('search',update);
filters.forEach(button=>{button.disabled=false;button.addEventListener('click',()=>{area=button.dataset.area;filters.forEach(x=>x.setAttribute('aria-pressed',String(x===button)));update();});});
const menu=document.querySelector('.jump');
menu.addEventListener('click',e=>{if(e.target.closest('a'))menu.open=false;});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&menu.open){menu.open=false;menu.querySelector('summary').focus();}});
const links=[...document.querySelectorAll('.nav a')];
if('IntersectionObserver' in window){const obs=new IntersectionObserver(entries=>{for(const entry of entries){if(entry.isIntersecting)links.forEach(l=>{if(l.hash==='#'+entry.target.id)l.setAttribute('aria-current','location');else l.removeAttribute('aria-current');});}},{rootMargin:'-18% 0px -65% 0px'});links.forEach(l=>obs.observe(document.querySelector(l.hash)));}

window.addEventListener('scroll',()=>{if(window.scrollY<90)links.forEach(l=>l.removeAttribute('aria-current'));},{passive:true});
