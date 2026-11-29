from concurrent.futures import ThreadPoolExecutor
import json
import pytest
from fastapi.testclient import TestClient
from bank.application import create_app, clock
from bank.policy import decide
from demo import setup,events,bearer,run


@pytest.fixture
def bank(tmp_path):
    app=create_app(tmp_path);client=TestClient(app);b=app.state.bank
    auth,g=setup(client,b.owner)
    return client,b,auth,g


def score(bank,amount=1000,**kw):
    c,b,h,g=bank
    return c.post('/api/score',json=events(g,amount,**kw),headers=h).raise_for_status().json()


def test_actual_journey(bank):
    c,b,_,_=bank
    run(c,b.owner,lambda on:setattr(b,'available',not on))
    with b.tx() as db:assert db.execute('SELECT count(*) FROM payments WHERE settled IS NOT NULL').fetchone()[0]==2


def test_access_and_validation(bank):
    c,b,h,g=bank
    assert c.get('/api/workspace').status_code==401
    assert c.get('/api/workspace',headers=h).status_code==403
    assert c.post('/api/grants/'+g+'/revoke',headers=h).status_code==403
    assert c.post('/api/score',headers=bearer(b.owner),json=events(g,1000)).status_code==403
    for mod in ['negative','unordered','mixed','extra']:
        ev=events(g,1000)
        if mod=='negative':ev[-1]['transaction']['amount_paise']=-1
        if mod=='unordered':ev[-1]['timestamp_ms']=1
        if mod=='mixed':ev[0]['session_id']='other'
        if mod=='extra':ev[-1]['transaction']['adverse']=1
        assert c.post('/api/score',headers=h,json=ev).status_code==422


@pytest.mark.parametrize('fault',['tamper','revoked','expired','merchant','payee','amount','holder'])
def test_hard_failure(bank,fault):
    c,b,h,g=bank;ev=events(g,1000)
    if fault=='tamper':
        with b.tx() as db:db.execute("UPDATE grants SET body=body||' '")
    if fault=='revoked':c.post('/api/grants/'+g+'/revoke',headers=bearer(b.owner)).raise_for_status()
    if fault=='expired':
        from unittest.mock import patch
        with patch('bank.application.clock',return_value=clock()+7200000):
            r=c.post('/api/score',headers=h,json=ev).json();assert r['gate']=='DENIED' and r['risk'] is None
        return
    if fault=='merchant':ev[-1]['transaction']['merchant_category']='retail'
    if fault=='payee':ev=events(g,1000,'Cedar-shop')
    if fault=='amount':ev=events(g,2000001)
    if fault=='holder':h,_=setup(c,b.owner)
    r=c.post('/api/score',headers=h,json=ev).json()
    assert (r['action'],r['gate'],r['risk'])==('BLOCK','DENIED',None)
    assert c.post('/api/payments/'+r['id']+'/release',headers=bearer(b.owner)).status_code==409


def test_missing_evidence(bank):
    c,b,h,g=bank;b.available=False
    r=score(bank);assert (r['gate'],r['action'],r['risk'])==('UNAVAILABLE','HOLD',None)
    b.available=True;b.history=False
    r=score(bank);assert r['risk'] is not None
    record=c.get('/api/workspace',headers=bearer(b.owner)).json()['transactions'][0]
    assert record['branch']=='base' and record['base']==record['history']
    b.model=None;r=score(bank);assert r['risk'] is None and r['action']=='HOLD'


def test_idempotency_and_race(bank):
    c,b,h,g=bank;ev=events(g,1000)
    r=c.post('/api/score',headers=h,json=ev).json();path='/api/payments/'+r['id']+'/release'
    assert c.post('/api/score',headers=h,json=ev).json()['id']==r['id']
    ev[-1]['transaction']['amount_paise']+=5
    assert c.post('/api/score',headers=h,json=ev).status_code==409
    assert c.post(path,headers=h).status_code==403
    with ThreadPoolExecutor(4) as pool:assert [x.status_code for x in pool.map(lambda _:c.post(path,headers=bearer(b.owner)),range(8))]==[200]*8
    with b.tx() as db:assert db.execute('SELECT balance FROM account').fetchone()[0]==100000000-1000


def test_two_distinct_contenders_and_velocity(bank):
    c,b,_,_=bank;h,g=setup(c,b.owner,1)
    def new():return c.post('/api/score',headers=h,json=events(g,1000)).json()
    ids=[new()['id'],new()['id']]
    with ThreadPoolExecutor(2) as pool:
        codes=list(pool.map(lambda i:c.post('/api/payments/'+i+'/release',headers=bearer(b.owner)).status_code,ids))
    assert sorted(codes)==[200,409];assert new()['action']=='BLOCK'


@pytest.mark.parametrize('change',['revocation','expiry','outage','funds'])
def test_commit_rechecks(bank,change):
    c,b,h,g=bank;r=score(bank)
    if change=='outage':b.available=False
    if change=='revocation':c.post('/api/grants/'+g+'/revoke',headers=bearer(b.owner))
    if change=='expiry':
        with b.tx() as db:db.execute('UPDATE payments SET created=0')
    if change=='funds':
        with b.tx() as db:db.execute('UPDATE account SET balance=0')
    assert c.post('/api/payments/'+r['id']+'/release',headers=bearer(b.owner)).status_code==409


def test_step_up_exact_binding(bank):
    c,b,h,g=bank
    for amount in [30000,60000,100000,180000]:
        r=score(bank,amount)
        if r['action']=='STEP-UP':break
    assert r['action']=='STEP-UP'
    path='/api/payments/'+r['id']+'/release';auth=bearer(b.owner)
    assert c.post(path,headers=auth).status_code==409
    assert c.post(path,headers=auth,json={'amount_paise':amount,'payee':'Cedar-shop','digest':r['digest']}).status_code==409


def test_cost_actions():
    assert [decide(p,1000000) for p in [.001,.05,.2,.4]]==['ALLOW','STEP-UP','HOLD','BLOCK']


def test_splits_and_reproducibility():
    from experiment.run import generate
    rows=generate();assert rows==generate()
    sets=[{r['principal'] for r in rows if r['split']==s} for s in ['train','validation','test']]
    assert not (sets[0]&sets[1] or sets[0]&sets[2] or sets[1]&sets[2])
    assert all(r['requested']<2 for r in rows if r['split']!='test')
    assert {r['z'] for r in rows if r['requested']>=2}=={0,1}
    assert all(r['z']==int(r['requested']!=r['intended']) for r in rows)
