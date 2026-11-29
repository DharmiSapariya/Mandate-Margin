// The only source of console records. All identifiers, outcomes and risk inputs
// are fictional. A future HTTP adapter can implement these asynchronous methods.
export const END = Date.UTC(2026,10,29);
export const DAY = 86400000;
export const actions=['ALLOW','STEP-UP','HOLD','BLOCK'];
export const actors=['Human','Scripted bot','LLM agent'];
export const merchants=['Aster Electric','Meridian Telecom','Northline Utilities','Atlas Broadband','Cedar Mobility','Saffron Retail','Harbor Logistics','Lumen Services'];
export const costs=(a,p)=>[p*a,(1-p)*20+p*.3*a,(1-p)*150+p*.1*a,(1-p)*500];
export function decide(gate,amount,p){
  if(gate==='DENIED') return 'BLOCK';
  if(gate!=='VERIFIED'||p==null) return 'HOLD';
  const values=costs(amount,p);
  return actions[values.indexOf(Math.min(...values))];
}
const charge=(t,action)=>t.adverse?[1,.3,.1,0][actions.indexOf(action)]*t.amount:[0,20,150,500][actions.indexOf(action)];
export function compare(rows){
  return ['base','history'].map(policy=>{
    let loss=0, friction=0, caught=0, interrupted=0;
    for(const row of rows){
      const act=row[policy]; const value=charge(row,act);
      if(row.adverse){loss+=value;if(act!=='ALLOW')caught++;}
      else{friction+=value;if(act!=='ALLOW')interrupted++;}
    }
    return {policy,loss,friction,total:loss+friction,caught,interrupted};
  });
}
function random(seed){return ()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};}
export function fixtures(){
 const r=random(38191), tx=[];
 for(let d=0;d<30;d++){
  const n=Math.round(17+11*Math.sin(d*.93)+d*.45+r()*14);
  for(let j=0;j<n;j++){
   const i=tx.length,merchant=merchants[Math.floor(r()*merchants.length)],actor=actors[Math.floor(r()*3)];
   const gateRoll=r(), gate=gateRoll<.04?'DENIED':gateRoll<.062?'UNAVAILABLE':'VERIFIED';
   const amount=Math.round((500+r()*12000)/10)*10, previous=Math.floor(r()*32),age=Math.floor(r()*185),available=r()>.08;
   const baseRisk=r()<.82?.0001+r()*.0007:.02+r()*.25;
   const risk=!available?baseRisk:previous<5&&age>85?.12+r()*.25:previous>15&&baseRisk>.01?baseRisk*.25:baseRisk;
   const id='MM-'+String(20700+i),time=END-(30-d)*DAY+Math.floor((j+r())/n*DAY);
   const base=decide(gate,amount,baseRisk),history=decide(gate,amount,risk);
   const adverse=r()<(risk>.1?.55:.018);
   tx.push({id,time,merchant,actor,gate,amount,previous,age,available,baseRisk,risk:gate==='UNAVAILABLE'?null:risk,base,history,action:history,adverse,mandate:actor==='Human'?null:'MD-'+(810+i%18),latency:Math.round(8+r()*25)});
  }
 }
 return tx.reverse();
}
export function reasons(t){
 if(t.gate==='DENIED')return ['Requested beneficiary falls outside the simulated authorization scope.','A hard authority failure blocks this payment.'];
 if(t.gate==='UNAVAILABLE')return ['The mock verifier did not return an authority result.','Funds remain on hold until authority can be checked.'];
 return [t.actor==='Human'?'Direct payment authority passed the fixture check.':'Signed mandate passed the fixture checks.',
 t.available?(t.previous?'Recipient has '+t.previous+' earlier simulated settlements.':'No earlier simulated settlements for this recipient.'):'Optional recipient history unavailable. Base policy selected.',
 'The illustrative cost matrix recommends '+t.action.toLowerCase()+'.'];
}
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
export function createMockProvider(){
 const all=fixtures();
 return {async load(mode='ready'){
  await wait(mode==='slow'?1800:240);
  if(mode==='error')throw Error('The mock provider could not load the workspace.');
  if(mode==='unavailable')return {status:'unavailable',transactions:[],mandates:[]};
  if(mode==='empty')return {status:'ready',transactions:[],mandates:[]};
  return {status:'ready',transactions:all,mandates:Array.from({length:18},(_,i)=>({id:'MD-'+(810+i),owner:'Principal '+(401+i),agent:['Billing assistant','Treasury scheduler','Expense assistant'][i%3],status:i===6?'Revoked':i%8===0?'Expired':'Active',beneficiaries:merchants.filter((_,j)=>(i+j)%3!==0),limit:10000+i*2500,frequency:3+i%3,expiry:i%8===0?'2026-11-15':'2027-02-28'}))};
 }};
}
