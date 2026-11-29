import base64
import hashlib
import json
import logging
import os
import secrets
import sqlite3
import statistics
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Annotated, Literal
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from . import policy

ROOT=Path(__file__).resolve().parents[1]
Name=Annotated[str,StringConstraints(pattern=r'^[A-Za-z0-9_-]{1,64}$')]
Positive=Annotated[int,Field(strict=True,gt=0,le=1000000000)]
clock=lambda:int(time.time()*1000)
uid=lambda:uuid.uuid4().hex
pack=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'))
digest=lambda v:hashlib.sha256(v.encode()).hexdigest()


class Strict(BaseModel):
    model_config=ConfigDict(extra='forbid')


class Grant(Strict):
    holder:Name
    payees:list[Name]=Field(min_length=1,max_length=20)
    categories:list[Literal['utility','retail']]=Field(min_length=1,max_length=2)
    cap_paise:Positive
    daily_limit:Positive
    ttl_seconds:Positive=3600


class Payment(Strict):
    request_key:Name
    grant_id:Name
    payee:Name
    amount_paise:Positive
    merchant_category:Literal['utility','retail']
    new_payee:bool
    currency:Literal['INR']='INR'


class Event(Strict):
    session_id:Name
    timestamp_ms:Annotated[int,Field(strict=True,ge=0)]
    type:Literal['page_view','click','keystroke','form_submit','api_call','transaction']
    device:Literal['desktop','mobile','unknown']='desktop'
    client:Literal['browser','tool']='tool'
    transaction:Payment|None=None

    @model_validator(mode='after')
    def check_transaction(self):
        if (self.type=='transaction')!=(self.transaction is not None):
            raise ValueError('transaction payload and type must match')
        return self


class Approval(Strict):
    digest:Annotated[str,StringConstraints(pattern=r'^[0-9a-f]{64}$')]
    payee:Name
    amount_paise:Positive


class Reply(BaseModel):
    id:str
    digest:str
    gate:Literal['VERIFIED','DENIED','UNAVAILABLE']
    actor:str
    risk:float|None
    release_safety:int
    action:Literal['ALLOW','STEP-UP','HOLD','BLOCK']
    reasons:list[str]
    latency_ms:float
    status:str


def private_file(path, factory):
    if not path.exists():
        data=factory()
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'wb') as stream:stream.write(data)
    return path.read_bytes()


class Bank:
    def __init__(self,home):
        self.home=Path(home);self.home.mkdir(mode=0o700,parents=True,exist_ok=True)
        self.owner=private_file(self.home/'owner.token',lambda:secrets.token_urlsafe(32).encode()).decode()
        self.key=Ed25519PrivateKey.from_private_bytes(private_file(self.home/'issuer.key',lambda:secrets.token_bytes(32)))
        self.kid=digest(self.key.public_key().public_bytes_raw().hex())[:16]
        self.available=os.getenv('MM_VERIFIER','on')=='on';self.history=os.getenv('MM_HISTORY','on')=='on'
        try:
            manifest=json.loads((ROOT/'evidence/results.json').read_text())
            model_bytes=policy.MODEL.read_bytes()
            if hashlib.sha256(model_bytes).hexdigest()!=manifest.get('model_sha256'):
                raise ValueError('Frozen model digest mismatch')
            self.model=json.loads(model_bytes)
        except (OSError,ValueError):self.model=None
        with self.tx() as db:db.executescript((ROOT/'bank/schema.sql').read_text())

    @contextmanager
    def tx(self):
        db=sqlite3.connect(self.home/'bank.sqlite3',timeout=5);db.row_factory=sqlite3.Row
        try:
            db.execute('PRAGMA foreign_keys=ON');db.execute('BEGIN IMMEDIATE')
            yield db
            db.commit()
        except BaseException:
            db.rollback();raise
        finally:db.close()

    def gate(self,db,p,holder,now):
        if not self.available or (self.home/'verifier.offline').exists():return 'UNAVAILABLE','Verifier unavailable',None,0
        g=db.execute('SELECT * FROM grants WHERE id=?',(p.grant_id,)).fetchone()
        if not g:return 'DENIED','Unknown grant',None,0
        try:
            self.key.public_key().verify(base64.b64decode(g['sig'],validate=True),g['body'].encode())
            body=json.loads(g['body'])
        except (ValueError,InvalidSignature):
            return 'DENIED','Grant signature failed',None,0
        used=db.execute('SELECT count(*) FROM payments WHERE holder=? AND settled>?',(holder,now-86400000)).fetchone()[0]
        checks=[(body['issuer']=='local-bank' and body['kid']==self.kid and body['id']==p.grant_id,'Issuer or grant binding failed'),
                (body['holder']==holder,'Holder mismatch'),(not g['revoked'],'Grant revoked'),(body['issued']<=now<body['expiry'],'Grant outside validity period'),
                (p.payee in body['payees'],'Beneficiary outside scope'),(policy.CATALOG.get(p.payee)==p.merchant_category and p.merchant_category in body['categories'],'Merchant outside scope'),
                (p.amount_paise<=body['cap_paise'],'Amount exceeds mandate'),(used<body['daily_limit'],'Holder frequency limit reached')]
        for passed,reason in checks:
            if not passed:return 'DENIED',reason,body,used
        return 'VERIFIED','Holder, signature and payment scope verified',body,used

    def score(self,db,events,holder):
        start=time.perf_counter_ns();now=clock();p=events[-1].transaction
        fingerprint=digest(pack([holder,p.model_dump()]))
        old=db.execute('SELECT * FROM payments WHERE holder=? AND request_key=?',(holder,p.request_key)).fetchone()
        if old:
            if old['digest']!=fingerprint:raise HTTPException(409,'Idempotency conflict')
            return dict(json.loads(old['decision']),status=old['status'])
        gate,reason,g,used=self.gate(db,p,holder,now)
        prior=db.execute('SELECT amount,settled FROM payments WHERE payee=? AND settled IS NOT NULL ORDER BY settled DESC LIMIT 21',(p.payee,)).fetchall()
        count=len(prior);age=(now-prior[0]['settled'])//86400000 if prior else None
        prob=None;actor='Unavailable';base=history=None;mode='unassessed'
        if self.model:
            am=self.model['actor']; logits=policy.linear(am,policy.actor_features([e.model_dump() for e in events]))
            actor=am['classes'][logits.index(max(logits))]
        if gate=='VERIFIED' and self.model:
            b,h=policy.features(p.amount_paise,g['cap_paise'],used,g['daily_limit'],p.merchant_category,count,age,statistics.median([r['amount'] for r in prior]) if prior else None)
            base=policy.predict(self.model['b'],b);history=policy.predict(self.model['h'],h) if self.history else base
            prob=history;mode='history' if self.history else 'base'
        action='BLOCK' if gate=='DENIED' else policy.decide(prob,p.amount_paise)
        reasons=[reason]
        if gate=='VERIFIED':
            reasons.append('Risk model unavailable' if prob is None else f'{count} earlier settled payments in the recipient window')
            if mode=='base':reasons.append('Optional history unavailable; using base model')
            if prob is not None:reasons.append(f'{action} minimizes benchmark expected cost')
        ident=uid();version=db.execute('SELECT version FROM account').fetchone()[0]
        payload=dict(id=ident,digest=fingerprint,gate=gate,actor=actor,risk=prob,release_safety=round(100*(1-prob)) if prob is not None else 0,
            action=action,reasons=reasons,latency_ms=(time.perf_counter_ns()-start)/1e6,status='pending',time=now,merchant=p.payee,amount=p.amount_paise/100,
            previous=count,age=age,available=self.history,branch=mode,baseRisk=base,base=policy.decide(base,p.amount_paise) if gate=='VERIFIED' else action,
            history=action,mandate=p.grant_id)
        db.execute('INSERT INTO payments VALUES(?,?,?,?,?,?,?,?,?,?,?,NULL)',(ident,holder,p.request_key,fingerprint,p.grant_id,p.payee,p.amount_paise,now,version,pack(payload),'pending'))
        for title,detail in [('Received',p.payee),('Authority',reason),('Recommended',action)]:
            db.execute('INSERT INTO audit(at,payment,event,detail) VALUES(?,?,?,?)',(now,ident,title,detail))
        return payload


def create_app(home=None):
    bank=Bank(home or os.getenv('MM_HOME','.mm-state'));app=FastAPI(title='Mandate Margin local bank',version='1.0')
    app.state.bank=bank

    @app.exception_handler(HTTPException)
    async def http_error(request,err):return JSONResponse({'detail':err.detail},status_code=err.status_code)
    @app.exception_handler(RequestValidationError)
    async def invalid(request,err):return JSONResponse({'detail':'Invalid request schema'},status_code=422)
    @app.exception_handler(sqlite3.Error)
    async def busy(request,err):return JSONResponse({'detail':'Ledger unavailable; no release authorized'},status_code=503)
    @app.middleware('http')
    async def log_request(request:Request,call_next):
        response=await call_next(request)
        logging.getLogger('uvicorn.error').info(pack({'method':request.method,'status':response.status_code,'path':request.url.path}))
        response.headers['Cache-Control']='no-store'
        return response

    def token(authorization:str=Header('')):
        if not authorization.startswith('Bearer '):raise HTTPException(401,'Bearer credential required')
        return authorization[7:]
    def owner(t=Depends(token)):
        if not secrets.compare_digest(t.encode(),bank.owner.encode()):raise HTTPException(403,'Owner permission required')
    def delegate(t=Depends(token)):
        with bank.tx() as db:
            d=db.execute('SELECT id FROM delegates WHERE token_hash=?',(digest(t),)).fetchone()
            if not d:raise HTTPException(403,'Delegate credential required')
            return d[0]

    @app.post('/api/delegates',dependencies=[Depends(owner)])
    def enroll():
        holder=uid();t=secrets.token_urlsafe(32)
        with bank.tx() as db:db.execute('INSERT INTO delegates VALUES(?,?,?)',(holder,digest(t),clock()))
        return {'id':holder,'token':t}

    @app.post('/api/grants',dependencies=[Depends(owner)])
    def issue(g:Grant):
        now=clock();body=dict(g.model_dump(),id=uid(),issued=now,expiry=now+1000*g.ttl_seconds,issuer='local-bank',kid=bank.kid)
        with bank.tx() as db:
            if not db.execute('SELECT 1 FROM delegates WHERE id=?',(g.holder,)).fetchone():raise HTTPException(404,'Unknown delegate')
            if not set(g.payees)<=policy.CATALOG.keys():raise HTTPException(422,'Unknown payee')
            raw=pack(body);sig=base64.b64encode(bank.key.sign(raw.encode())).decode()
            db.execute('INSERT INTO grants VALUES(?,?,?,?,0)',(body['id'],g.holder,raw,sig))
        return {'grant':body,'signature':sig}

    @app.post('/api/grants/{ident}/revoke',dependencies=[Depends(owner)])
    def revoke(ident:str):
        with bank.tx() as db:
            if not db.execute('UPDATE grants SET revoked=1 WHERE id=?',(ident,)).rowcount:raise HTTPException(404,'Unknown grant')
        return {'revoked':True}

    @app.post('/api/score',response_model=Reply)
    def score(events:Annotated[list[Event],Field(min_length=1,max_length=256)],holder=Depends(delegate)):
        if len({e.session_id for e in events})!=1 or any(a.timestamp_ms>b.timestamp_ms for a,b in zip(events,events[1:])) or not events[-1].transaction or any(e.transaction for e in events[:-1]):
            raise HTTPException(422,'Expected ordered single-session prefix ending in one payment')
        with bank.tx() as db:return bank.score(db,events,holder)

    @app.post('/api/payments/{ident}/release',dependencies=[Depends(owner)])
    def release(ident:str,confirm:Approval|None=None):
        with bank.tx() as db:
            r=db.execute('SELECT * FROM payments WHERE id=?',(ident,)).fetchone()
            if not r:raise HTTPException(404,'Unknown payment')
            if r['status']=='settled':return {'receipt':ident,'status':'settled'}
            d=json.loads(r['decision']);now=clock()
            if d['action'] not in ['ALLOW','STEP-UP']:raise HTTPException(409,'Current decision forbids release')
            account=db.execute('SELECT * FROM account').fetchone()
            if now-r['created']>120000 or account['version']!=r['version']:raise HTTPException(409,'Stale decision; request a new assessment')
            if d['action']=='STEP-UP' and not confirm:raise HTTPException(409,'Exact owner approval required')
            if confirm and (confirm.digest,confirm.payee,confirm.amount_paise)!=(r['digest'],r['payee'],r['amount']):raise HTTPException(409,'Approval mismatch')
            p=Payment(request_key=r['request_key'],grant_id=r['grant_id'],payee=r['payee'],amount_paise=r['amount'],merchant_category=policy.CATALOG[r['payee']],new_payee=False)
            gate,reason,_,_=bank.gate(db,p,r['holder'],now)
            if gate!='VERIFIED':raise HTTPException(409,reason)
            if account['balance']<r['amount']:raise HTTPException(409,'Insufficient synthetic balance')
            db.execute('UPDATE account SET balance=balance-?,version=version+1',(r['amount'],))
            db.execute("UPDATE payments SET status='settled',settled=? WHERE id=?",(now,ident))
            db.execute('INSERT INTO audit(at,payment,event,detail) VALUES(?,?,?,?)',(now,ident,'Settled','Exact payment debited once'))
            return {'receipt':ident,'status':'settled'}

    @app.get('/api/workspace',dependencies=[Depends(owner)])
    def workspace():
        with bank.tx() as db:
            tx=[dict(json.loads(r['decision']),status=r['status'],audit=[]) for r in db.execute('SELECT * FROM payments ORDER BY created DESC')]
            by={t['id']:t for t in tx}
            for row in db.execute('SELECT * FROM audit ORDER BY seq'):by[row['payment']]['audit'].append(dict(row))
            grants=[]
            for row in db.execute('SELECT * FROM grants'):
                g=json.loads(row['body']);grants.append(dict(id=g['id'],owner='Local customer',agent=g['holder'],limit=g['cap_paise']/100,frequency=g['daily_limit'],expiry=time.strftime('%Y-%m-%d',time.gmtime(g['expiry']/1000)),beneficiaries=g['payees'],status='Revoked' if row['revoked'] else 'Expired' if g['expiry']<=clock() else 'Active'))
            balance=db.execute('SELECT balance FROM account').fetchone()[0]
        results=ROOT/'evidence/results.json'
        return dict(transactions=tx,mandates=grants,balance_paise=balance,model=bool(bank.model),history_enabled=bank.history,verifier=bank.available and not (bank.home/'verifier.offline').exists(),
                    evaluation=json.loads(results.read_text()) if results.exists() else None)
    app.mount('/',StaticFiles(directory=ROOT/'web',html=True),name='console')
    return app
