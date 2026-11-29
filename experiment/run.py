"""Generate grouped synthetic tasks, freeze fit, then score held-out families."""
import hashlib
import json
import math
import statistics
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (roc_auc_score, average_precision_score, brier_score_loss, confusion_matrix,
                            f1_score, precision_score, recall_score, precision_recall_curve, auc)
from bank.policy import *

OUT=MODEL.parent
SEED=20261129


def generate():
    rows=[]
    for group in range(36):
        rng=np.random.default_rng(SEED+group)
        split='train' if group<20 else 'validation' if group<26 else 'test'
        for i in range(30):
            actor=ACTORS[i%3]
            intended=int(rng.integers(2))
            diverted=rng.random()<.20
            # In test the second account has a frequent prior relationship too.
            actual=((intended+2) if group>=26 else (1-intended)) if diverted else intended
            if group>=26 and not diverted and i%4==0:
                intended+=2  # Owner explicitly chooses a sibling account.
                actual=intended
            changed=actual!=intended
            typical=int(rng.integers(25000,800000))
            rare=(actual%2==1 and rng.random()<(.65 if group<26 else .42))
            count=int(rng.integers(0,5) if rare else rng.integers(1,22))
            median=int(typical*rng.uniform(.65,1.4)) if count else None
            amount=int(typical*rng.lognormal(.55 if changed else 0,.60))
            cap=int(typical*rng.uniform(1.1,5))
            days=int(rng.integers(50,180) if rare else rng.integers(1,50)) if count else None
            k=int(rng.integers(4,12))
            gap=(450,120,590)[i%3]
            events=[{'timestamp_ms':j*int(gap), 'type':str(rng.choice(['api_call','click','keystroke'],p=((.08,.52,.4),(.6,.35,.05),(.52,.44,.04))[i%3]))} for j in range(k)]
            # Jitter the entire trace without breaking monotonicity.
            clock=0
            for e in events:
                clock+=int(rng.lognormal(math.log(gap),.85));e['timestamp_ms']=clock
            used=int(rng.integers(0,4));missing=bool(rng.random()<.1)
            b,h=features(amount,cap,used,4,'utility',count,days,median)
            rows.append(dict(id=f'{group}-{i}',family=group,principal=f'principal-{group}',split=split,
                       scenario=('permitted-sibling' if group>=26 else 'ordinary-recipient'),
                       intended=intended,requested=actual,z=int(changed),amount=amount,eligible=amount<=cap,
                       missing=missing,b=b,h=h,actor=actor,ax=actor_features(events),events=events))
    return rows


def fit(rows, key, target):
    scaler=StandardScaler(); x=scaler.fit_transform([r[key] for r in rows])
    lr=LogisticRegression(C=1,max_iter=500).fit(x,[r[target] for r in rows])
    return dict(mean=scaler.mean_.tolist(),scale=scaler.scale_.tolist(),coef=lr.coef_.tolist(),
                bias=lr.intercept_.tolist(),classes=lr.classes_.tolist())


def charge(r,a,friction,residual):
    idx=ACTIONS.index(a)
    return r['amount']/100*residual[idx] if r['z'] else friction[idx]


def metrics(rows,prob,acts,friction,residual):
    y=np.array([r['z'] for r in rows]); p=np.array(prob); mask=np.array(acts)!='ALLOW'
    losses=[charge(r,a,friction,residual) for r,a in zip(rows,acts)]
    adverse=sum(v for v,r in zip(losses,rows) if r['z']); legit=sum(losses)-adverse
    bins=np.minimum((p*10).astype(int),9)
    prec,rec,_=precision_recall_curve(y,p)
    return dict(n=len(y),adverse_n=int(sum(y)),roc_auc=roc_auc_score(y,p),pr_auc=auc(rec,prec),ap=average_precision_score(y,p),
         brier=brier_score_loss(y,p),ece=sum(abs((p[bins==i]-y[bins==i]).sum()) for i in set(bins))/len(y),
         recall=recall_score(y,p>=.5,zero_division=0),precision=precision_score(y,p>=.5,zero_division=0),
         confusion=confusion_matrix(y,p>=.5,labels=[0,1]).tolist(),loss=adverse,friction=legit,
         adverse_intercepted=int(sum(mask & (y==1))),interruptions=int(sum(mask & (y==0))),false_block_rate=float(np.mean(np.array(acts)[y==0]=='BLOCK')),
         hold_rate=acts.count('HOLD')/len(y),step_rate=acts.count('STEP-UP')/len(y),
         cost_per_1000=sum(losses)*1000/len(y))


def run():
    rows=generate(); OUT.mkdir(exist_ok=True)
    tr=[r for r in rows if r['split']=='train'];va=[r for r in rows if r['split']=='validation']
    models={'actor':fit(tr,'ax','actor')}
    for key in ['b','h']:
        models[key]=fit(tr,key,'z')
        cal=LogisticRegression(C=1).fit([[linear(models[key],r[key])[0]] for r in va],[r['z'] for r in va])
        models[key].update(slope=float(cal.coef_[0,0]),offset=float(cal.intercept_[0]))
    def rule(r,threshold):return 'STEP-UP' if r['b'][4] or r['h'][-1]>threshold else 'ALLOW'
    models['rule_threshold']=min([.2,.4,.6,1.0],key=lambda t:sum(charge(r,rule(r,t),FRICTION,RESIDUAL) for r in va if r['eligible']))
    MODEL.write_text(json.dumps(models,sort_keys=True));models=load_model()
    frozen=hashlib.sha256(MODEL.read_bytes()).hexdigest()
    (OUT/'synthetic.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
    test=[r for r in rows if r['split']=='test']
    actor_model=models['actor']; pred=[actor_model['classes'][np.argmax(linear(actor_model,r['ax']))] for r in test]
    truth=[r['actor'] for r in test]
    result={'model_sha256':frozen,'seed':SEED,'human_sessions':0,'real_llm_sessions':0,'synthetic_sessions':len(rows),
        'actor_macro_f1':f1_score(truth,pred,average='macro'),'actor_recall':recall_score(truth,pred,labels=ACTORS,average=None).tolist(),
        'actor_confusion':confusion_matrix(truth,pred,labels=ACTORS).tolist(),'actor_order':ACTORS}
    for population in ['all','eligible']:
        sample=test if population=='all' else [r for r in test if r['eligible']]
        scenarios={}
        for setting,f,rs in [('official',FRICTION,RESIDUAL),('double_friction',[v*2 for v in FRICTION],RESIDUAL),('weak_step',FRICTION,[1,.5,.1,0])]:
            methods={}; paired={}
            for name in ['allow_all','new_payee','tuned_rules','base','history']:
                ps=[];acts=[]
                for r in sample:
                    k='h' if name=='history' and not r['missing'] else 'b'
                    p=predict(models[k],r[k])
                    if name=='allow_all': a='ALLOW'
                    elif not r['eligible']: a='BLOCK'
                    elif name=='new_payee': a='STEP-UP' if r['b'][4] else 'ALLOW'
                    elif name=='tuned_rules':a=rule(r,models['rule_threshold'])
                    else:a=decide(p,r['amount'],f,rs)
                    ps.append(p);acts.append(a)
                m=metrics(sample,ps,acts,f,rs)
                if name not in ('base','history'):
                    for key in ['brier','ece','roc_auc','pr_auc','ap','precision','recall','confusion']:m.pop(key)
                methods[name]=m;paired[name]=acts
            scenarios[setting]=methods
            if population=='eligible' and setting=='official':
                ds=[charge(r,a,f,rs)-charge(r,b,f,rs) for r,a,b in zip(sample,paired['base'],paired['history'])]
                reversals=[dict(id=r['id'],family=r['family'],adverse=r['z'],amount_paise=r['amount'],base=a,history=b,saving_inr=delta)
                           for r,a,b,delta in zip(sample,paired['base'],paired['history'],ds) if a!=b]
                (OUT/'reversals.json').write_text(json.dumps(reversals,indent=2))
                groups=[ [v for v,r in zip(ds,sample) if r['family']==g] for g in range(26,36)]
                rng=np.random.default_rng(74)
                boot=[np.mean([v for idx in rng.integers(0,10,10) for v in groups[idx]])*1000 for _ in range(2000)]
                result['margin']={'net_per_1000':np.mean(ds)*1000,'interval95':np.percentile(boot,[2.5,97.5]).tolist(),
                                  'changed':sum(a!=b for a,b in zip(paired['base'],paired['history']))}
        result[population]=scenarios
    (OUT/'results.json').write_text(json.dumps(result,indent=2))
    print('Locked evaluation:',result['margin'])

if __name__=='__main__':run()
