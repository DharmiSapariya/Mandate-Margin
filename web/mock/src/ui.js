import { actions, DAY, END } from './provider.js';
export const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export const icon=(name,size=18)=>`<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><use href="assets/icons.svg#${name}"></use></svg>`;
export const fmt=n=>new Intl.NumberFormat('en-IN',{maximumFractionDigits:0}).format(n);
export const money=n=>'₹'+fmt(n);
export const pct=(a,b)=>b?(100*a/b).toFixed(1)+'%':'—';
export const day=t=>new Date(t).toLocaleDateString('en-GB',{timeZone:'UTC',day:'numeric',month:'short'});
export const time=t=>new Date(t).toLocaleTimeString('en-GB',{timeZone:'UTC',hour:'2-digit',minute:'2-digit'});
export const shortAction={'ALLOW':'Allow','STEP-UP':'Step-up','HOLD':'Hold','BLOCK':'Block'};
export const tone=v=>({'ALLOW':'green','STEP-UP':'amber','HOLD':'purple','BLOCK':'red','VERIFIED':'green','DENIED':'red','UNAVAILABLE':'gray',Active:'green',Expired:'amber',Revoked:'red'}[v]||'gray');
export const badge=v=>`<span class="badge ${tone(v)}"><i></i>${esc(shortAction[v]||v)}</span>`;
export const button=(label,act,ic='',cls='')=>`<button type="button" class="btn ${cls}" data-do="${esc(act)}">${ic?icon(ic,16):''}${esc(label)}</button>`;
export const link=(label,href)=>`<a class="textlink" href="#${esc(href)}">${esc(label)} ${icon('ArrowRight',15)}</a>`;
export const select=(key,value,options,label)=>`<label class="select">${key==='period'?icon('Calendar',16):''}<select data-pick="${key}" aria-label="${label}">${options.map(([k,v])=>`<option value="${esc(k)}" ${String(k)===String(value)?'selected':''}>${esc(v)}</option>`).join('')}</select>${icon('ChevronDown',13)}</label>`;
export const search=(value,label)=>`<label class="search">${icon('Search',16)}<input data-search type="search" aria-label="${label}" value="${esc(value)}" placeholder="${label}"></label>`;
export const empty=(title,detail)=>`<div class="empty">${icon('Inbox',28)}<strong>${esc(title)}</strong><span>${esc(detail)}</span></div>`;
export const panel=(title,sub,content,action='')=>`<section class="panel"><div class="panelhead"><div><h2>${title}</h2>${sub?`<p>${sub}</p>`:''}</div>${action}</div>${content}</section>`;
export const head=(title,subtitle,action='')=>`<header class="pagehead"><div><h1>${title}</h1><p>${subtitle}</p></div><div class="headtools">${action}</div></header>`;
export function metrics(cards){return '<div class="metrics">'+cards.map(([label,value,detail,ic,color])=>`<article class="metric"><div class="metric-top"><span>${label}</span><b class="tile ${color}">${icon(ic,17)}</b></div><strong>${value}</strong><small>${detail}</small></article>`).join('')+'</div>';}
export function activity(rows,days,series){
 const bins=Array.from({length:days},(_,i)=>{const start=END-(days-i)*DAY,dayRows=rows.filter(t=>t.time>=start&&t.time<start+DAY);return {start,count:dayRows.length,other:dayRows.filter(t=>t.action!=='ALLOW').length};});
 const max=Math.max(4,Math.ceil(Math.max(...bins.map(b=>b.count))/4)*4),W=610,H=164,x=i=>32+i*(W-50)/Math.max(days-1,1),y=n=>H-10-n*(H-25)/max;
 const path=key=>bins.map((b,i)=>`${i?'L':'M'} ${x(i).toFixed(1)} ${y(b[key]).toFixed(1)}`).join(' ');
 const graph=`<svg class="plot" viewBox="0 0 610 190" role="img" aria-label="Daily simulated transaction counts for ${days} days"><defs><linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#ff6464" stop-opacity=".20"/><stop offset="100%" stop-color="#ff6464" stop-opacity=".01"/></linearGradient></defs>${[0,1,2,3,4].map(i=>`<line x1="32" x2="592" y1="${y(i*max/4)}" y2="${y(i*max/4)}" stroke="#e5e7ec" stroke-dasharray="3 4"/><text x="23" y="${y(i*max/4)+3}" text-anchor="end">${i*max/4}</text>`).join('')}${series==='total'?`<path d="${path('count')} L 592 ${y(0)} L 32 ${y(0)} Z" fill="url(#area)"/><path d="${path('count')}" fill="none" stroke="#fa5458" stroke-width="3" stroke-linejoin="round"/>`:''}<path d="${path('other')}" fill="none" stroke="#6f75ae" stroke-width="2" stroke-dasharray="5 4"/>${bins.map((b,i)=>`${i%Math.ceil(days/7)===0||i===days-1?`<text x="${x(i)}" y="181" text-anchor="middle">${day(b.start)}</text>`:''}<rect x="${x(i)-6}" y="6" width="12" height="152" fill="transparent"><title>${day(b.start)} · ${b.count} payments · ${b.other} interventions</title></rect>`).join('')}</svg>`;
 return '<div class="plotkey">'+(series==='total'?'<span><i></i>All payments</span>':'')+'<span><i></i>Interventions</span></div>'+graph+`<details class="chartdata"><summary>Daily counts</summary><div class="daily">${bins.map(b=>`<div><span>${day(b.start)}</span><b>${b.count} payments</b><small>${b.other} interventions</small></div>`).join('')}</div></details>`;
}
export function decisions(rows){
 const colors=['#2f9186','#f5b66a','#9c97d5','#ff5c65'];let acc=0;
 const items=actions.map((a,i)=>{const n=rows.filter(t=>t.action===a).length,start=acc;acc+=n/Math.max(rows.length,1)*100;return {a,n,color:colors[i],stop:colors[i]+' '+start+'% '+acc+'%'};});
 return `<div class="distribution"><div class="donut" style="background:${rows.length?'conic-gradient('+items.map(i=>i.stop).join(',')+')':'#ececf0'}"><div><strong>${fmt(rows.length)}</strong><span>decisions</span></div></div><div class="legendrows">${items.map(i=>`<a href="#explorer?action=${i.a}"><i style="background:${i.color}"></i><span>${shortAction[i.a]}</span><b>${pct(i.n,rows.length)}</b></a>`).join('')}</div></div>`;
}
export function recordTable(rows){return rows.length?`<div class="tablewrap"><table><thead><tr><th>Payment / recipient</th><th>Actor class</th><th>Authority</th><th class="num">Amount</th><th>Decision</th><th></th></tr></thead><tbody>${rows.map(t=>`<tr><td><a class="paycell" href="#review?id=${t.id}"><b class="merchant-icon">${icon('Building2',16)}</b><span><strong>${t.merchant}</strong><small>${t.id} · ${day(t.time)} ${time(t.time)}</small></span></a></td><td>${t.actor}</td><td>${badge(t.gate)}</td><td class="num">${money(t.amount)}</td><td>${badge(t.action)}</td><td><a aria-label="Inspect ${t.id}" href="#review?id=${t.id}">${icon('ChevronRight',15)}</a></td></tr>`).join('')}</tbody></table></div>`:empty('No matching payments','Try a different filter or search term.');}
