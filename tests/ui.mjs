// Starts its own bank in a temporary directory; all money and credentials are local fixtures.
import {Window} from 'happy-dom';
import assert from 'node:assert/strict';
import {mkdtemp,readFile,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {spawn} from 'node:child_process';
import {setTimeout as wait} from 'node:timers/promises';
import {once} from 'node:events';
import {createServer} from 'node:net';
const socket=createServer(); socket.listen(0,'127.0.0.1'); await once(socket,'listening');
const port=socket.address().port;await new Promise(resolve=>socket.close(resolve));
const base='http://127.0.0.1:'+port,home=await mkdtemp(join(tmpdir(),'mm-ui-'));
const server=spawn(process.env.PYTHON||'python3',['-m','uvicorn','bank.application:create_app','--factory','--port',String(port)],{env:{...process.env,MM_HOME:home},stdio:'ignore'});
const termination=once(server,'exit');
const rawFetch=globalThis.fetch;
const win=new Window({url:base,settings:{disableCSSFileLoading:true,disableJavaScriptFileLoading:true}});
async function until(f){for(let i=0;i<180;i++){if(await f())return;await wait(25);}throw Error('UI condition timed out');}
try{
 await until(async()=>{try{return (await rawFetch(base)).ok;}catch{return false;}});
 const owner=(await readFile(join(home,'owner.token'),'utf8')).trim();
 async function api(path,token,body){
   const response=await rawFetch(base+'/api/'+path,{method:body?'POST':'GET',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},...(body?{body:JSON.stringify(body)}:{})});
   assert.ok(response.ok,path+' returned '+response.status);return response.json();
 }
 globalThis.window=win;globalThis.document=win.document;globalThis.location=win.location;globalThis.confirm=()=>true;
 win.document.body.innerHTML='<div id="root"></div><dialog id="modal"></dialog><div id="notice"></div>';
 let fault='';
 globalThis.fetch=(path,opts)=>fault==='disconnect'?Promise.reject(new TypeError('offline')):fault==='error'?Promise.resolve(Response.json({detail:'unavailable'},{status:503})):rawFetch(new URL(path,base),opts);
 const q=s=>document.querySelector(s), main=()=>q('main').textContent;
 function fire(el,type){el.dispatchEvent(new win.Event(type,{bubbles:true,cancelable:true}));}
 function login(token){q('[data-login] input').value=token;fire(q('[data-login]'),'submit');}
 function route(hash){location.hash=hash;win.dispatchEvent(new win.Event('hashchange'));}
 function pick(key,v){const e=q('[data-pick="'+key+'"]');e.value=v;fire(e,'change');}
 await import('../web/src/app.js');
 await until(()=>main().includes('Owner permission required'));
 login(owner);await until(()=>main().includes('Operations overview'));assert.ok(main().includes('No matching payments'));
 const delegate=await api('delegates',owner,{});
 const grant=(await api('grants',owner,{holder:delegate.id,payees:['Aster-electric'],categories:['utility'],cap_paise:2000000,daily_limit:50})).grant;
 for(let i=0;i<15;i++)await api('score',delegate.token,[{type:'transaction',timestamp_ms:1,session_id:'ui',transaction:{grant_id:grant.id,request_key:'ui-'+i,payee:i===1?'Cedar-shop':'Aster-electric',merchant_category:i===1?'retail':'utility',new_payee:true,amount_paise:1000}}]);
 q('[data-do=refresh]').click();await until(()=>main().includes('15 allow decisions')||main().includes('14 allow decisions'));
 pick('period','7');pick('series','interventions');assert.ok(q('svg.plot').getAttribute('aria-label').includes('7 days'));
 route('explorer');assert.ok(main().includes('Page 1 of 2'));q('[data-do=next]').click();assert.ok(main().includes('Page 2 of 2'));q('[data-do=prev]').click();
 pick('statusFilter','BLOCK');assert.equal(q('tbody').children.length,1);pick('statusFilter','all');
 const input=q('[data-search]');input.value='no-match';fire(input,'input');assert.ok(main().includes('No matching payments'));
 route('review');q('[data-do="reviewTab:Action costs"]').click();assert.ok(main().includes('₹'));q('[data-do="reviewTab:Timeline"]').click();assert.ok(q('.timeline'));
 q('[data-do^="release:"]').click();await until(()=>main().includes('settled'));
 route('mandates?id='+grant.id);assert.ok(main().includes('per day'));q('[data-do^="revoke:"]').click();await until(()=>main().includes('Revoked')&&!q('[data-do^="revoke:"]'));pick('mandateFilter','Expired');assert.ok(main().includes('No matching mandates'));
 route('comparison');pick('cohort','eligible');pick('costSetting','weak_step');assert.ok(main().includes('264'));
 route('audit');pick('auditFilter','DENIED');assert.equal(document.querySelectorAll('.auditrow').length,1);
 route('settings');assert.ok(main().includes('Connected'));q('[data-do=find]').click();assert.ok(q('#global'));q('#global').value='Audit';q('#global').oninput();assert.ok(q('#results').textContent.includes('Audit'));q('[data-close]').click();
 route('overview');q('[data-do=menu]').click();assert.ok(q('.menuopen'));q('.shade').click();
 fault='disconnect';q('[data-do=refresh]').click();await until(()=>main().includes('Bank disconnected'));
 fault='error';login(owner);await until(()=>main().includes('Bank unavailable'));
 fault='';login('invalid');await until(()=>main().includes('Owner permission required'));
 console.log('PASS: seven routed screens, real HTTP, empty and failure states, auth, charts, pagination, search, filters, tabs, grant detail, audit, modal, menu and one authorized ledger release (DOM integration).');
}finally{server.kill();await termination;await win.happyDOM.abort();await rm(home,{recursive:true,force:true});}
