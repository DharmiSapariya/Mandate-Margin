"""Exercise the real HTTP service. Use only the disposable local bank."""
import argparse
from pathlib import Path
import os
import uuid
import httpx


def bearer(t):return {'Authorization':'Bearer '+t}


def setup(client,owner,limit=50):
    h=bearer(owner)
    delegate=client.post('/api/delegates',headers=h).raise_for_status().json()
    grant=client.post('/api/grants',headers=h,json=dict(holder=delegate['id'],payees=['Aster-electric','Meridian-electric'],
        categories=['utility'],cap_paise=2000000,daily_limit=limit,ttl_seconds=3600)).raise_for_status().json()
    return bearer(delegate['token']),grant['grant']['id']


def events(grant,amount,recipient='Aster-electric',request_key=None):
    shared=dict(session_id='local-session',device='desktop',client='tool')
    return [dict(shared,type='api_call',timestamp_ms=10),dict(shared,type='transaction',timestamp_ms=45,
           transaction=dict(request_key=request_key or uuid.uuid4().hex,grant_id=grant,payee=recipient,amount_paise=amount,
                            merchant_category='retail' if recipient=='Cedar-shop' else 'utility',new_payee=True))]


def run(client,owner,simulate_outage=None):
    auth,g=setup(client,owner)
    def score(req):
        r=client.post('/api/score',headers=auth,json=req).raise_for_status().json()
        print(req[-1]['transaction']['payee'],r['gate'],r['action'],r['risk'])
        return r
    payment=score(events(g,1000))
    assert payment['action']=='ALLOW'
    path='/api/payments/'+payment['id']+'/release'
    receipt=client.post(path,headers=bearer(owner)).raise_for_status().json()
    assert client.post(path,headers=bearer(owner)).json()==receipt
    assert score(events(g,1000,'Cedar-shop'))['action']=='BLOCK'
    # Select a predeclared amount grid. Display the first actual step-up and keep all decisions.
    for amount in [30000,60000,100000,180000,250000]:
        challenge=score(events(g,amount,'Meridian-electric'))
        if challenge['action']=='STEP-UP':
            payload=dict(digest=challenge['digest'],amount_paise=amount,payee='Meridian-electric')
            assert client.post('/api/payments/'+challenge['id']+'/release',headers=bearer(owner),json=payload).raise_for_status().json()['status']=='settled'
            break
    else:raise RuntimeError('No step-up on demo grid; inspect model and ledger state')
    if simulate_outage:
        simulate_outage(True)
        try:
            down=score(events(g,9000));assert down['gate']=='UNAVAILABLE' and down['risk'] is None and down['action']=='HOLD'
        finally:simulate_outage(False)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--url',default='http://127.0.0.1:8765');args=parser.parse_args()
    if args.url!='http://127.0.0.1:8765':raise SystemExit('Use the documented local demo address')
    home=Path(os.getenv('MM_HOME','.mm-state'))
    def outage(on):
        flag=home/'verifier.offline'
        if on:flag.touch(exist_ok=False)
        else:flag.unlink()
    with httpx.Client(base_url=args.url,trust_env=False) as client:run(client,(home/'owner.token').read_text(),outage)
