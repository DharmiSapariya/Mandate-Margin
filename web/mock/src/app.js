import {createMockProvider,actions,actors,compare,END,DAY,reasons,costs} from './provider.js';
import {esc,icon,fmt,money,pct,day,time,badge,button,link,select,search,empty,panel,head,metrics,activity,decisions,recordTable,shortAction} from './ui.js';
const provider=createMockProvider(), root=document.querySelector('#root'), modal=document.querySelector('#modal');
const pages={overview:['Overview','LayoutGrid'],review:['Payment review','ClipboardCheck'],mandates:['Mandates','ScrollText'],explorer:['Transaction explorer','ArrowLeftRight'],comparison:['Policy comparison','GitCompareArrows'],audit:['Audit & explainability','ListTree'],settings:['Settings & health','SlidersHorizontal']};
const state={status:'loading',transactions:[],mandates:[],mode:'ready',period:14,series:'total',mobile:false,page:1,reviewTab:'Evidence',cohort:'all',query:'',statusFilter:'all',actorFilter:'all',mandateFilter:'all',auditFilter:'all'};
let request=0;
const route=()=>{const [path,query='']=location.hash.slice(1).split('?');return {path:pages[path]?path:'overview',params:new URLSearchParams(query)};};
const pending=t=>['HOLD','STEP-UP'].includes(t.action);
const options=(values,all)=>[['all',all],...values.map(v=>[v,shortAction[v]||v])];
const period=()=>select('period',state.period,[[7,'Last 7 days'],[14,'Last 14 days'],[30,'Last 30 days']],'Reporting period');
const periodRows=()=>state.transactions.filter(t=>t.time>=END-state.period*DAY);
const pairs=(values)=>'<dl class="facts">'+values.map(([k,v])=>`<div><dt>${esc(k)}</dt><dd>${v}</dd></div>`).join('')+'</dl>';
const tabs=(key,values,active)=>'<div class="tabs">'+values.map(v=>`<button data-do="${key}:${v}" aria-pressed="${v===active}" class="${v===active?'on':''}">${v}</button>`).join('')+'</div>';
const notice=s=>{document.querySelector('#notice').textContent=s;setTimeout(()=>{if(document.querySelector('#notice').textContent===s)document.querySelector('#notice').textContent='';},2200);};
function health(){return pairs([['Data provider','Local fixtures'],['Bank API','Disconnected'],['Risk model','No model loaded'],['Verifier','Simulated']]);}
function overview(){
 const rows=periodRows(), allow=rows.filter(t=>t.action==='ALLOW').length, queue=rows.filter(pending), unknown=rows.filter(t=>t.gate==='UNAVAILABLE').length;
 const bins=[['Below 1%',t=>t.risk!==null&&t.risk<.01],['1–10%',t=>t.risk!==null&&t.risk>=.01&&t.risk<.1],['10% and above',t=>t.risk!==null&&t.risk>=.1],['Unavailable',t=>t.risk===null]];
 return head('Operations overview','Payment activity and release decisions across the mock workspace.',period()+button('Refresh','refresh','RefreshCw'))+
 metrics([['Payments reviewed',fmt(rows.length),'Simulated payment requests','Layers','rose'],['Release rate',pct(allow,rows.length),fmt(allow)+' allow decisions','ShieldCheck','mint'],['Pending reviews',fmt(queue.length),'Step-up and hold decisions','Clock','sand'],['Authority unavailable',fmt(unknown),'Held for verification','Fingerprint','lilac']])+
 '<div class="charts">'+panel('Transaction activity',day(END-state.period*DAY)+' – '+day(END-DAY)+' 2026 · UTC',activity(rows,state.period,state.series),select('series',state.series,[['total','All activity'],['interventions','Interventions']],'Activity series'))+
 panel('Release decisions','Distribution by recommended action',decisions(rows))+'</div>'+
 panel('Review queue','Latest payments awaiting simulated intervention',recordTable(queue.slice(0,4)),link('Open queue','explorer?action=pending'))+
 '<div class="split">'+panel('Illustrative risk distribution','Fixture inputs grouped by range',bins.map(([label,f])=>{const n=rows.filter(f).length;return `<div class="barrow"><span>${label}</span><div><i style="width:${100*n/Math.max(1,rows.length)}%"></i></div><b>${n}</b></div>`;}).join(''))+panel('System health','Local workspace connections',health(),link('Inspect','settings'))+'</div>';
}
function explorer(){
 const eligible=periodRows().filter(t=>(state.statusFilter==='all'||(state.statusFilter==='pending'?pending(t):t.action===state.statusFilter))&&(state.actorFilter==='all'||t.actor===state.actorFilter)&&[t.id,t.merchant,t.gate].some(v=>v.toLowerCase().includes(state.query.toLowerCase())));
 const count=Math.max(1,Math.ceil(eligible.length/12));state.page=Math.max(1,Math.min(count,state.page));
 return head('Transaction explorer','Search the simulated payment ledger and inspect individual decisions.',period())+
 panel('Payment ledger',fmt(eligible.length)+' matching payments',`<div class="toolbar">${search(state.query,'Search ID, recipient or authority')}${select('statusFilter',state.statusFilter,[['pending','Pending reviews'],...options(actions,'All decisions')],'Decision filter')}${select('actorFilter',state.actorFilter,options(actors,'All actors'),'Actor filter')}</div>`+recordTable(eligible.slice((state.page-1)*12,state.page*12))+
 `<div class="pager"><span>Page ${state.page} of ${count}</span><button class="btn" data-do="prev" ${state.page===1?'disabled':''}>Previous</button><button class="btn" data-do="next" ${state.page===count?'disabled':''}>Next</button></div>`);
}
function review(params){
 const t=params.has('id')?state.transactions.find(r=>r.id===params.get('id')):state.transactions.find(pending)||state.transactions[0];
 if(!t)return head('Payment review','Inspect a simulated payment decision.')+empty('Payment unavailable','Choose a payment in the transaction explorer.')+link('Open explorer','explorer');
 const eligible=t.gate==='VERIFIED',p=t.risk, cs=p===null?null:costs(t.amount,p);
 const explain=reasons(t);
 const intro=`<div class="payment-title"><div class="bigicon">${icon('Landmark',27)}</div><div><h2>${t.merchant}</h2><p>${t.id} · ${day(t.time)} 2026, ${time(t.time)} UTC</p></div><strong>${money(t.amount)}</strong></div>`;
 const facts=state.reviewTab==='Evidence'?pairs([['Authorization path',t.actor==='Human'?'Direct customer session':'Delegated payment'],['Mandate',t.mandate?link(t.mandate,'mandates?id='+t.mandate):'Direct authorization'],['Policy branch',t.available?'History policy':'Base policy · history unavailable'],['Prior settlements',t.available?fmt(t.previous):'Unavailable'],['Last settlement',t.available&&t.previous?t.age+' days earlier':'No available record']]):
 state.reviewTab==='Action costs'?(eligible&&cs?pairs(actions.map((a,i)=>[shortAction[a],money(cs[i])])):empty('Cost selection bypassed',t.gate==='DENIED'?'Hard scope denial determines the decision.':'Critical authority evidence is unavailable.')):auditEvents(t);
 return head('Payment review','Decision evidence for a single simulated request.',link('Explore payments','explorer'))+
 '<section class="panel">'+intro+'</section>'+metrics([['Actor classification',t.actor,'Illustrative attribution','Bot','lilac'],['Mandate authority',t.gate,'Fixture verification state','ShieldCheck','mint'],['Scenario risk input',p===null?'—':(100*p).toFixed(2)+'%','Illustrative, uncalibrated','Activity','sand'],['Release decision',shortAction[t.action],'Simulated recommendation','ArrowLeftRight','rose']])+
 '<div class="split">'+panel('Decision evidence','Bank-visible facts in this scenario',tabs('reviewTab',['Evidence','Action costs','Timeline'],state.reviewTab)+facts)+panel('Ranked reasons','In decision priority order','<ol class="reasons">'+explain.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ol>'+pairs([['Release safety index',eligible&&p!==null?Math.round(100*(1-p))+' / 100':'0 / 100'],['Ledger effect','Simulation only']]))+'</div>';
}
function mandates(params){
 const id=params.get('id'),m=state.mandates.find(x=>x.id===id);
 const rows=state.mandates.filter(m=>(state.mandateFilter==='all'||m.status===state.mandateFilter)&&[m.id,m.owner,m.agent].some(s=>s.toLowerCase().includes(state.query.toLowerCase())));
 const detail=m?panel(m.id,'Simulated grant details',pairs([['Holder',m.agent],['Principal',m.owner],['Signing evidence','Fixture only · no signature verified'],['Permitted beneficiaries',m.beneficiaries.join(', ')],['Per-payment limit',money(m.limit)],['Frequency limit',m.frequency+' per 30 days'],['Expires',m.expiry],['Current fixture status',badge(m.status)]]),link('Close details','mandates')):'';
 return head('Mandate management','Inspect simulated delegation scopes, limits and lifecycle states.')+detail+panel('Mandate directory',fmt(rows.length)+' matching grants',`<div class="toolbar">${search(state.query,'Search mandate, holder or principal')}${select('mandateFilter',state.mandateFilter,options(['Active','Expired','Revoked'],'All statuses'),'Mandate status')}</div>`+(rows.length?`<div class="tablewrap"><table><thead><tr><th>Mandate</th><th>Delegate</th><th>Payment limit</th><th>Expiry</th><th>Status</th></tr></thead><tbody>${rows.map(m=>`<tr><td><a class="id" href="#mandates?id=${m.id}">${m.id}</a></td><td>${m.agent}<small>${m.owner}</small></td><td>${money(m.limit)}</td><td>${m.expiry}</td><td>${badge(m.status)}</td></tr>`).join('')}</tbody></table></div>`:empty('No matching mandates','Change the status or search term.')));
}
function comparison(){
 let rows=periodRows().filter(t=>t.gate==='VERIFIED'&&t.actor!=='Human');
 if(state.cohort==='history')rows=rows.filter(t=>t.available);
 if(state.cohort==='missing')rows=rows.filter(t=>!t.available);
 const [b,h]=compare(rows),diff=rows.filter(t=>t.base!==t.history),n=rows.length,fraud=rows.filter(t=>t.adverse).length;
 const stats=[['Adverse cases interrupted',b.caught,h.caught],['Legitimate interruptions',b.interrupted,h.interrupted],['Residual adverse loss',money(b.loss),money(h.loss)],['Legitimate friction',money(b.friction),money(h.friction)],['Combined scenario cost',money(b.total),money(h.total)]];
 return head('Policy comparison','Offline fixture replay on identical, authorized delegated payments.',period())+
 '<div class="context">'+icon('FlaskConical')+'Offline simulation · Counterfactual costs use fictional outcome labels.</div>'+
 metrics([['Eligible payments',fmt(n),'Paired evaluation cohort','Layers','lilac'],['Changed decisions',fmt(diff.length),'Base versus history','GitCompareArrows','rose'],['Net cost difference',money(b.total-h.total),'Base cost less history cost','Banknote','mint'],['Adverse fixtures',fmt(fraud),'Sealed scenario labels','Fingerprint','sand']])+
 panel('Paired outcomes','Measures apply to the same selected cohort.',`<div class="tablewrap"><table><thead><tr><th>Measure</th><th>Base policy</th><th>History policy</th></tr></thead><tbody>${stats.map(row=>'<tr>'+row.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')}</tbody></table></div>`,select('cohort',state.cohort,[['all','All eligible'],['history','History available'],['missing','History unavailable']],'Evaluation cohort'))+
 panel('Decision changes','Most recent changes in this offline cohort',diff.length?`<div class="tablewrap"><table><thead><tr><th>Payment</th><th>Base policy</th><th>History policy</th><th>Fixture label</th></tr></thead><tbody>${diff.slice(0,8).map(t=>`<tr><td><a class="id" href="#review?id=${t.id}">${t.id}</a></td><td>${badge(t.base)}</td><td>${badge(t.history)}</td><td>${t.adverse?'Adverse':'Legitimate'}</td></tr>`).join('')}</tbody></table></div>`:empty('No decision changes','Both policies selected the same actions in this cohort.'));
}
function auditEvents(t){
 const steps=[['ReceiptText','Request received',t.merchant+' · '+money(t.amount)],['Fingerprint','Actor classified',t.actor+' · simulated attribution'],['ShieldCheck','Authority checked',t.gate],['ListTree','Decision recorded',reasons(t)[0]]];
 return '<ol class="timeline">'+steps.map(([ic,title,body],i)=>`<li>${icon(ic,17)}<div><strong>${title}</strong><small>${esc(body)}</small></div><time>${new Date(t.time+i*3).toISOString().slice(11,23)}</time></li>`).join('')+'</ol>';
}
function audit(){
 const rows=periodRows().filter(t=>(state.auditFilter==='all'||t.gate===state.auditFilter)&&[t.id,t.merchant].some(v=>v.toLowerCase().includes(state.query.toLowerCase())));
 const count=Math.max(1,Math.ceil(rows.length/8));state.page=Math.min(count,Math.max(1,state.page));
 return head('Audit & explainability','Trace the authority check and decision reasons for each fixture.',period())+panel('Decision trail',fmt(rows.length)+' simulated traces',`<div class="toolbar">${search(state.query,'Search payment ID or recipient')}${select('auditFilter',state.auditFilter,options(['VERIFIED','DENIED','UNAVAILABLE'],'All authority states'),'Authority filter')}</div>`+(rows.length?rows.slice((state.page-1)*8,state.page*8).map(t=>`<details class="auditrow"><summary><b class="tile lilac">${icon('ListTree',16)}</b><div><strong>${t.id}</strong><small>${t.merchant} · ${day(t.time)} ${time(t.time)} UTC</small></div>${badge(t.action)}${icon('ChevronDown',14)}</summary>${auditEvents(t)}${link('Inspect payment','review?id='+t.id)}</details>`).join(''):empty('No matching audit events','Change the filter or search term.'))+`<div class="pager"><span>Page ${state.page} of ${count}</span><button class="btn" data-do="prev" ${state.page===1?'disabled':''}>Previous</button><button class="btn" data-do="next" ${state.page===count?'disabled':''}>Next</button></div>`);
}
function settings(){
 return head('Settings & system health','Inspect data sources and exercise the console’s fallback states.')+'<div class="split">'+panel('Workspace configuration','Frontend demonstration environment',pairs([['Workspace','Mandate Margin'],['Environment','Mock workspace'],['Reporting timezone','UTC'],['Fixture period','30 Oct – 28 Nov 2026'],['Money movement','Disabled']]))+panel('Service status','No external services are connected.',health())+'</div>'+
 panel('Data provider controls','Apply a fixture state to all seven screens. Settings stays available for recovery.',`<div class="toolbar">${select('mode',state.mode,[['ready','Ready'],['slow','Slow response'],['empty','Empty dataset'],['error','Request error'],['unavailable','Provider unavailable']],'Mock provider mode')}${button('Apply state','apply','Check','primary')}${button('Restore fixtures','restore','RefreshCw')}</div>`+pairs([['Provider state',esc(state.status)],['Critical authority unavailable','Hold · no simulated release'],['Optional history unavailable','Use base policy']]));
}
function shell(){
 const {path,params}=route();
 const group=keys=>keys.map(k=>`<a class="navitem ${k===path?'active':''}" href="#${k}" ${k===path?'aria-current="page"':''}>${icon(pages[k][1])}<span>${pages[k][0]}</span>${k==='review'&&state.status==='ready'?'<em>'+state.transactions.filter(pending).length+'</em>':''}</a>`).join('');
 const view=path==='settings'?settings():state.status==='loading'?head(pages[path][0],'Loading simulated workspace…')+'<div class="skeleton"></div>':state.status!=='ready'?head(pages[path][0],'Mock workspace')+panel(state.status==='error'?'Unable to load fixtures':'Provider unavailable','Data cannot be displayed in this state.',button('Restore fixtures','restore','RefreshCw')+link('Provider settings','settings')):({overview,review,mandates,explorer,comparison,audit}[path])(params);
 root.innerHTML=`<div class="layout ${state.mobile?'menuopen':''}"><aside id="sidebar"><a class="brand" href="#overview"><img src="assets/mark.svg" alt=""><span>Mandate<span class="lightbrand">Margin</span></span></a><div class="navgroup"><p>WORKSPACE</p>${group(['overview','review','mandates','explorer'])}<p>INTELLIGENCE</p>${group(['comparison','audit'])}<p>SYSTEM</p>${group(['settings'])}</div><div class="sidefoot"><span class="avatar">MM</span><div><strong>Demo workspace</strong><small>Local simulation</small></div></div></aside>${state.mobile?'<button data-do="menu" class="shade" aria-label="Close navigation"></button>':''}<div class="workspace"><div class="topbar"><div class="crumb"><button data-do="menu" class="mobilebutton" aria-label="Toggle navigation" aria-expanded="${state.mobile}">${icon('Menu')}</button>${icon('PanelLeft',16)}<span>Workspace</span>${icon('ChevronRight',13)}<b>${pages[path][0]}</b></div><div class="topright"><button class="iconbtn" data-do="find" aria-label="Search workspace">${icon('Search',18)}</button><span class="mocklabel"><i></i>Mock data</span></div></div><main id="main" tabindex="-1">${view}<footer>${icon('FlaskConical',14)} Simulated workspace · Illustrative fixtures only</footer></main></div></div>`;
 document.title=pages[path][0]+' · Mandate Margin';
}
async function load(mode=state.mode){
 const token=++request;state.mode=mode;state.status='loading';shell();
 try{const data=await provider.load(mode);if(token!==request)return;Object.assign(state,data);}
 catch{if(token!==request)return;state.status='error';state.transactions=[];state.mandates=[];}
 shell();
}
function resetRoute(){
 state.query='';state.page=1;state.mobile=false;state.statusFilter=route().params.get('action')||'all';state.actorFilter='all';state.auditFilter='all';state.mandateFilter='all';state.reviewTab='Evidence';shell();window.scrollTo(0,0);
}
window.addEventListener('hashchange',resetRoute);
root.addEventListener('input',e=>{if(e.target.matches('[data-search]')){state.query=e.target.value;state.page=1;const pos=e.target.selectionStart;shell();const input=root.querySelector('[data-search]');input.focus();input.setSelectionRange(pos,pos);}});
root.addEventListener('change',e=>{const k=e.target.dataset.pick;if(!k||k==='mode')return;state[k]=k==='period'?Number(e.target.value):e.target.value;state.page=1;shell();});
root.addEventListener('click',e=>{
 const b=e.target.closest('[data-do]');if(!b)return;const [act,arg]=b.dataset.do.split(':');
 if(act==='menu')state.mobile=!state.mobile;
 else if(act==='find'){openSearch();return;}
 else if(act==='restore'){load('ready');return;}
 else if(act==='apply'){load(document.querySelector('[data-pick=mode]').value);return;}
 else if(act==='refresh'){load().then(()=>notice('Fixtures refreshed'));return;}
 else if(act==='next')state.page++;
 else if(act==='prev')state.page--;
 else if(act==='reviewTab')state.reviewTab=arg;
 shell();
});
function openSearch(){
 modal.innerHTML=`<div class="modalhead"><h2>Search workspace</h2><button class="iconbtn" data-close aria-label="Close search">${icon('X')}</button></div><input id="global" aria-label="Search pages or payments" placeholder="Search pages, recipients or payment IDs…"><div id="results"></div>`;
 const input=modal.querySelector('input'),results=modal.querySelector('#results');
 const update=()=>{const q=input.value.toLowerCase();const links=Object.entries(pages).filter(([,p])=>p[0].toLowerCase().includes(q)).map(([k,p])=>[p[0],k]);if(q&&state.status==='ready')state.transactions.filter(t=>(t.id+' '+t.merchant).toLowerCase().includes(q)).slice(0,6).forEach(t=>links.push([t.merchant+' · '+t.id,'review?id='+t.id]));results.innerHTML=links.map(([l,k])=>link(l,k)).join('')||empty('No results','Try a page name or payment ID.');};
 update();input.oninput=update;modal.showModal();input.focus();
}
modal.addEventListener('click',e=>{if(e.target===modal||e.target.closest('a,[data-close]'))modal.close();});
window.addEventListener('keydown',e=>{if(e.key==='Escape'&&state.mobile){state.mobile=false;shell();}});
state.statusFilter=route().params.get('action')||'all';load();
