import {actions,actors,END,DAY,costs} from './provider.js';
import {esc,icon,fmt,money,pct,day,time,badge,button,link,select,search,empty,panel,head,metrics,activity,decisions,recordTable,shortAction} from './ui.js';
import {runtimeProvider,authenticate,request} from './runtime.js';
const provider=runtimeProvider, root=document.querySelector('#root'), modal=document.querySelector('#modal');
const pages={overview:['Overview','LayoutGrid'],review:['Payment review','ClipboardCheck'],mandates:['Mandates','ScrollText'],explorer:['Transaction explorer','ArrowLeftRight'],comparison:['Policy comparison','GitCompareArrows'],audit:['Audit & explainability','ListTree'],settings:['Settings & health','SlidersHorizontal']};
const state={status:'loading',transactions:[],mandates:[],mode:'ready',period:14,series:'total',mobile:false,page:1,reviewTab:'Evidence',cohort:'all',query:'',statusFilter:'all',actorFilter:'all',mandateFilter:'all',auditFilter:'all'};
let generation=0;
const route=()=>{const [path,query='']=location.hash.slice(1).split('?');return {path:pages[path]?path:'overview',params:new URLSearchParams(query)};};
const pending=t=>t.status!=='settled'&&['HOLD','STEP-UP'].includes(t.action);
const options=(values,all)=>[['all',all],...values.map(v=>[v,shortAction[v]||v])];
const period=()=>select('period',state.period,[[7,'Last 7 days'],[14,'Last 14 days'],[30,'Last 30 days']],'Reporting period');
const periodRows=()=>state.transactions.filter(t=>t.time>=END-state.period*DAY);
const pairs=(values)=>'<dl class="facts">'+values.map(([k,v])=>`<div><dt>${esc(k)}</dt><dd>${v}</dd></div>`).join('')+'</dl>';
const tabs=(key,values,active)=>'<div class="tabs">'+values.map(v=>`<button data-do="${key}:${v}" aria-pressed="${v===active}" class="${v===active?'on':''}">${v}</button>`).join('')+'</div>';
const notice=s=>{document.querySelector('#notice').textContent=s;setTimeout(()=>{if(document.querySelector('#notice').textContent===s)document.querySelector('#notice').textContent='';},2200);};
function health(){return pairs([['Data provider','SQLite · synthetic funds'],['Bank API',state.status==='ready'?'Connected':'Unavailable'],['Risk model',state.model?'Synthetic-benchmark calibration':'Unavailable'],['Verifier',state.verifier?'Enabled':'Unavailable'],['Policy configuration',state.status!=='ready'?'Unavailable':state.history_enabled?'History Policy':'Base Policy · history disabled']]);}
function overview(){
 const rows=periodRows(), allow=rows.filter(t=>t.action==='ALLOW').length, queue=rows.filter(pending), unknown=rows.filter(t=>t.gate==='UNAVAILABLE').length;
 const bins=[['Below 1%',t=>t.risk!==null&&t.risk<.01],['1–10%',t=>t.risk!==null&&t.risk>=.01&&t.risk<.1],['10% and above',t=>t.risk!==null&&t.risk>=.1],['Unavailable',t=>t.risk===null]];
 return head('Operations overview','Payment activity and release decisions across the local bank.',period()+button('Refresh','refresh','RefreshCw'))+
 metrics([['Payments reviewed',fmt(rows.length),'Recorded payment requests','Layers','rose'],['Allow rate',pct(allow,rows.length),fmt(allow)+' allow decisions','ShieldCheck','mint'],['Pending reviews',fmt(queue.length),'Step-up and hold decisions','Clock','sand'],['Authority unavailable',fmt(unknown),'Held for verification','Fingerprint','lilac']])+
 '<div class="charts">'+panel('Transaction activity',day(END-state.period*DAY)+' – '+day(END-DAY)+' · UTC',activity(rows,state.period,state.series),select('series',state.series,[['total','All activity'],['interventions','Interventions']],'Activity series'))+
 panel('Release decisions','Distribution by recommended action',decisions(rows))+'</div>'+
 panel('Review queue','Latest payments awaiting intervention',recordTable(queue.slice(0,4)),link('Open queue','explorer?action=pending'))+
 '<div class="split">'+panel('Risk distribution','Synthetic-trained estimates',bins.map(([label,f])=>{const n=rows.filter(f).length;return `<div class="barrow"><span>${label}</span><div><i style="width:${100*n/Math.max(1,rows.length)}%"></i></div><b>${n}</b></div>`;}).join(''))+panel('System health','Local bank services',health(),link('Inspect','settings'))+'</div>';
}
function explorer(){
 const eligible=periodRows().filter(t=>(state.statusFilter==='all'||(state.statusFilter==='pending'?pending(t):t.action===state.statusFilter))&&(state.actorFilter==='all'||t.actor===state.actorFilter)&&[t.id,t.merchant,t.gate].some(v=>v.toLowerCase().includes(state.query.toLowerCase())));
 const count=Math.max(1,Math.ceil(eligible.length/12));state.page=Math.max(1,Math.min(count,state.page));
 return head('Transaction explorer','Search the local bank ledger and inspect individual decisions.',period())+
 panel('Payment ledger',fmt(eligible.length)+' matching payments',`<div class="toolbar">${search(state.query,'Search ID, recipient or authority')}${select('statusFilter',state.statusFilter,[['pending','Pending reviews'],...options(actions,'All decisions')],'Decision filter')}${select('actorFilter',state.actorFilter,options(actors,'All actors'),'Actor filter')}</div>`+recordTable(eligible.slice((state.page-1)*12,state.page*12))+
 `<div class="pager"><span>Page ${state.page} of ${count}</span><button class="btn" data-do="prev" ${state.page===1?'disabled':''}>Previous</button><button class="btn" data-do="next" ${state.page===count?'disabled':''}>Next</button></div>`);
}
function review(params){
 const t=params.has('id')?state.transactions.find(r=>r.id===params.get('id')):state.transactions.find(pending)||state.transactions[0];
 if(!t)return head('Payment review','Inspect a delegated payment decision.')+empty('Payment unavailable','Choose a payment in the transaction explorer.')+link('Open explorer','explorer');
 const eligible=t.gate==='VERIFIED',p=t.risk, cs=p===null?null:costs(t.amount,p);
 const explain=t.reasons;
 const intro=`<div class="payment-title"><div class="bigicon">${icon('Landmark',27)}</div><div><h2>${t.merchant}</h2><p>${t.id} · ${day(t.time)}, ${time(t.time)} UTC</p></div><strong>${money(t.amount)}</strong></div>`;
 const facts=state.reviewTab==='Evidence'?pairs([['Authorization path','Authenticated delegate'],['Mandate',t.mandate?link(t.mandate,'mandates?id='+t.mandate):'Direct authorization'],['Policy branch',esc(t.branch)],['Prior settlements (last 21)',t.available?fmt(t.previous):'Unavailable'],['Last settlement',t.available&&t.previous?t.age+' days earlier':'No available record']]):
 state.reviewTab==='Action costs'?(eligible&&cs?pairs(actions.map((a,i)=>[shortAction[a],money(cs[i])])):empty('Cost selection bypassed',t.gate==='DENIED'?'Hard scope denial determines the decision.':t.gate==='VERIFIED'?'Risk model unavailable.':'Critical authority evidence is unavailable.')):auditEvents(t);
 return head('Payment review','Decision evidence for a single delegated payment.',link('Explore payments','explorer'))+
 '<section class="panel">'+intro+'</section>'+metrics([['Actor classification',t.actor,'Diagnostic model','Bot','lilac'],['Mandate authority',t.gate,'Bank authority result','ShieldCheck','mint'],['Fraud probability',p===null?'—':(100*p).toFixed(2)+'%','Synthetic validation calibration','Activity','sand'],['Release decision',shortAction[t.action],'Bank recommendation','ArrowLeftRight','rose']])+
 '<div class="split">'+panel('Decision evidence','Bank-visible facts in this scenario',tabs('reviewTab',['Evidence','Action costs','Timeline'],state.reviewTab)+facts+releaseButton(t))+panel('Ranked reasons','In decision priority order','<ol class="reasons">'+explain.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ol>'+pairs([['Release safety index',eligible&&p!==null?Math.round(100*(1-p))+' / 100':'0 / 100'],['Ledger status',esc(t.status)]]))+'</div>';
}
function mandates(params){
 const id=params.get('id'),m=state.mandates.find(x=>x.id===id);
 const rows=state.mandates.filter(m=>(state.mandateFilter==='all'||m.status===state.mandateFilter)&&[m.id,m.owner,m.agent].some(s=>s.toLowerCase().includes(state.query.toLowerCase())));
 const detail=m?panel(m.id,'Bank-issued grant details',pairs([['Holder',m.agent],['Principal',m.owner],['Signing evidence','Bank-issued Ed25519 grant'],['Permitted beneficiaries',m.beneficiaries.join(', ')],['Per-payment limit',money(m.limit)],['Frequency limit',m.frequency+' per day'],['Expires',m.expiry],['Registry status',badge(m.status)]]),link('Close details','mandates')+(m.status==='Active'?button('Revoke grant','revoke:'+m.id,'ShieldCheck'):'')):'';
 return head('Mandate management','Inspect signed delegation scopes, limits and lifecycle states.')+detail+panel('Mandate directory',fmt(rows.length)+' matching grants',`<div class="toolbar">${search(state.query,'Search mandate, holder or principal')}${select('mandateFilter',state.mandateFilter,options(['Active','Expired','Revoked'],'All statuses'),'Mandate status')}</div>`+(rows.length?`<div class="tablewrap"><table><thead><tr><th>Mandate</th><th>Delegate</th><th>Payment limit</th><th>Expiry</th><th>Status</th></tr></thead><tbody>${rows.map(m=>`<tr><td><a class="id" href="#mandates?id=${m.id}">${m.id}</a></td><td>${m.agent}<small>${m.owner}</small></td><td>${money(m.limit)}</td><td>${m.expiry}</td><td>${badge(m.status)}</td></tr>`).join('')}</tbody></table></div>`:empty('No matching mandates','Change the status or search term.')));
}
function comparison(){
 const report=state.evaluation;
 if(!report)return head('Policy comparison','Offline evaluation')+empty('Evaluation unavailable','Generate the locked evaluation report.');
 const group=state.cohort==='all'?'all':'eligible';
 const setting=state.costSetting||'official',rows=report[group][setting];
 const vals=Object.entries(rows).map(([k,v])=>'<tr><td>'+esc(k)+'</td><td>'+v.n+'</td><td>'+money(v.cost_per_1000)+'</td><td>'+v.adverse_intercepted+' / '+v.adverse_n+'</td><td>'+v.interruptions+'</td><td>'+money(v.loss)+'</td></tr>').join('');
 return head('Policy comparison','Offline synthetic benchmark · paired held-out families')+
 panel('Locked evaluation','Only aggregate results are available to this console.',select('cohort',group,[['all','All sessions'],['eligible','Eligible only']],'Population')+
 select('costSetting',setting,[['official','Official matrix'],['double_friction','Double friction'],['weak_step','Weaker step-up']],'Cost assumptions')+
 '<div class="tablewrap"><table><thead><tr><th>Policy</th><th>Cases</th><th>Cost / 1,000</th><th>Adverse intercepted</th><th>Legitimate interruptions</th><th>Residual adverse loss</th></tr></thead><tbody>'+vals+'</tbody></table></div>')+
 panel('Eligible history margin','Official matrix · INR per 1,000 eligible payments',pairs([['Base less history',money(report.margin.net_per_1000)],['Paired family interval',report.margin.interval95.map(money).join(' to ')],['Changed decisions',report.margin.changed]]));
}
function releaseButton(t){
 if(!['ALLOW','STEP-UP'].includes(t.action)||t.status==='settled')return '';
 return button(t.action==='STEP-UP'?'Confirm exact payment':'Post authorized payment','release:'+t.id,'Check');
}
function auditEvents(t){
 return '<ol class="timeline">'+t.audit.map(e=>'<li>'+icon('ListTree',16)+'<div><strong>'+esc(e.event)+'</strong><small>'+esc(e.detail)+'</small></div><time>'+time(e.at)+'</time></li>').join('')+'</ol>';
}
function audit(){
 const rows=periodRows().filter(t=>(state.auditFilter==='all'||t.gate===state.auditFilter)&&[t.id,t.merchant].some(v=>v.toLowerCase().includes(state.query.toLowerCase())));
 const count=Math.max(1,Math.ceil(rows.length/8));state.page=Math.min(count,Math.max(1,state.page));
 return head('Audit & explainability','Trace the authority check and decision reasons for each payment.',period())+panel('Decision trail',fmt(rows.length)+' recorded traces',`<div class="toolbar">${search(state.query,'Search payment ID or recipient')}${select('auditFilter',state.auditFilter,options(['VERIFIED','DENIED','UNAVAILABLE'],'All authority states'),'Authority filter')}</div>`+(rows.length?rows.slice((state.page-1)*8,state.page*8).map(t=>`<details class="auditrow"><summary><b class="tile lilac">${icon('ListTree',16)}</b><div><strong>${t.id}</strong><small>${t.merchant} · ${day(t.time)} ${time(t.time)} UTC</small></div>${badge(t.action)}${icon('ChevronDown',14)}</summary>${auditEvents(t)}${link('Inspect payment','review?id='+t.id)}</details>`).join(''):empty('No matching audit events','Change the filter or search term.'))+`<div class="pager"><span>Page ${state.page} of ${count}</span><button class="btn" data-do="prev" ${state.page===1?'disabled':''}>Previous</button><button class="btn" data-do="next" ${state.page===count?'disabled':''}>Next</button></div>`);
}
function settings(){
 return head('Settings & system health','Local demonstrator · synthetic funds only.')+
 panel('Service status','Current runtime configuration',health())+
 panel('Access and data sources','Use the owner credential printed by the local setup instructions.',loginForm()+'<p><a class="textlink" href="/mock/">Open isolated mock workspace</a></p>');
}
function loginForm(){return '<form data-login class="toolbar"><input type="password" aria-label="Local owner token" placeholder="Local owner token" required><button class="btn">Connect to bank</button></form>';}
function shell(){
 const {path,params}=route();
 const group=keys=>keys.map(k=>`<a class="navitem ${k===path?'active':''}" href="#${k}" ${k===path?'aria-current="page"':''}>${icon(pages[k][1])}<span>${pages[k][0]}</span>${k==='review'&&state.status==='ready'?'<em>'+state.transactions.filter(pending).length+'</em>':''}</a>`).join('');
 const view=path==='settings'?settings():state.status==='loading'?head(pages[path][0],'Loading bank workspace…')+'<div class="skeleton"></div>':state.status!=='ready'?head(pages[path][0],'Local bank workspace')+panel(state.status==='denied'?'Owner permission required':state.status==='disconnected'?'Bank disconnected':'Bank unavailable','Connect using your local owner token.',loginForm()):({overview,review,mandates,explorer,comparison,audit}[path])(params);
 root.innerHTML=`<div class="layout ${state.mobile?'menuopen':''}"><aside id="sidebar"><a class="brand" href="#overview"><img src="assets/mark.svg" alt=""><span>Mandate<span class="lightbrand">Margin</span></span></a><div class="navgroup"><p>WORKSPACE</p>${group(['overview','review','mandates','explorer'])}<p>INTELLIGENCE</p>${group(['comparison','audit'])}<p>SYSTEM</p>${group(['settings'])}</div><div class="sidefoot"><span class="avatar">MM</span><div><strong>Bank workspace</strong><small>Local runtime</small></div></div></aside>${state.mobile?'<button data-do="menu" class="shade" aria-label="Close navigation"></button>':''}<div class="workspace"><div class="topbar"><div class="crumb"><button data-do="menu" class="mobilebutton" aria-label="Toggle navigation" aria-expanded="${state.mobile}">${icon('Menu')}</button>${icon('PanelLeft',16)}<span>Workspace</span>${icon('ChevronRight',13)}<b>${pages[path][0]}</b></div><div class="topright"><button class="iconbtn" data-do="find" aria-label="Search workspace">${icon('Search',18)}</button><span class="mocklabel"><i></i>Local ledger</span></div></div><main id="main" tabindex="-1">${view}<footer>${icon('FlaskConical',14)} Local bank runtime · Synthetic funds</footer></main></div></div>`;
 document.title=pages[path][0]+' · Mandate Margin';
}
async function load(mode=state.mode){
 const token=++generation;state.mode=mode;state.status='loading';shell();
 try{const data=await provider.load(mode);if(token!==generation)return;Object.assign(state,data);}
 catch(e){if(token!==generation)return;state.status=e.status===403||e.status===401?'denied':e instanceof TypeError?'disconnected':'unavailable';state.transactions=[];state.mandates=[];state.model=false;state.verifier=false;state.evaluation=null;}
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
 if(act==='release'||act==='revoke')return;
 if(act==='menu')state.mobile=!state.mobile;
 else if(act==='find'){openSearch();return;}
 
 
 else if(act==='refresh'){load().then(()=>notice('Workspace refreshed'));return;}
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

root.addEventListener('submit',e=>{if(e.target.matches('[data-login]')){e.preventDefault();authenticate(e.target.querySelector('input').value);load();}});
root.addEventListener('click',async e=>{
 const act=e.target.closest('[data-do]')?.dataset.do||'';
 if(act.startsWith('revoke:')){
   if(!confirm('Revoke this grant in the local bank?'))return;
   try{await request('grants/'+act.slice(7)+'/revoke',{});await load();notice('Grant revoked');}
   catch(err){notice(err.message);}return;
 }
 if(!act.startsWith('release:'))return;
 const t=state.transactions.find(x=>x.id===act.slice(8));if(!t)return;
 if(!confirm('Release '+money(t.amount)+' to '+t.merchant+' from the synthetic account?'))return;
 try{await request('payments/'+t.id+'/release',{digest:t.digest,payee:t.merchant,amount_paise:Math.round(t.amount*100)});await load();notice('Receipt recorded');}
 catch(err){notice(err.message);}
});
