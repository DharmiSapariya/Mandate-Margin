import json
grant=dict(version=1,id="g2",family_id="f1",owner="u1",holder="a1",audience="mock-bank",currency="INR",payees=["utility1","utility2"],categories=["utilities"],max_paise=1500000,max_count=3,window_ms=2592000000,valid_from_ms=1000,expires_ms=99999999999)
envelope=dict(kid="issuer1",body=grant,sig="base64url-signature")
event=dict(session_id="s1",seq=1,timestamp_ms=2000,event_type="transaction",device={"class":"desktop"},client={"surface":"tool"},transaction=dict(request_id="r1",amount_paise=1000000,currency="INR",payee="utility2",new_payee=False,merchant_category="utilities",mandate=envelope,holder_proof="base64url-holder-signature"))
response=dict(decision_id="d1",payment_id="p1",agent_class="llm_agent",gate="eligible",support="full",fraud_probability=.05,trust_score=95,action="step_up",reasons=[{"code":"PERMITTED","text":"Verified grant covers this recipient."},{"code":"STALE_PAYEE","text":"No settled payment to this recipient for 300 days."}],expected_cost_inr={"allow":500,"step_up":169,"hold":192.5,"block":475},latency_ms=12.0)
api=[
("POST /mandates · authenticated owner; body is a requested scope, bank assigns trusted IDs",{"holder":"a1","payees":["utility1","utility2"],"categories":["utilities"],"max_paise":1500000,"max_count":3,"window_ms":2592000000,"expires_ms":99999999999},{"mandate":envelope}),
("POST /mandates/g2/revoke · owner; independent example after transaction",{"reason":"owner_withdrew"},{"id":"g2","revoked_ms":9000}),
("POST /sessions/s1/events · authenticated session; idempotent exact duplicate", [event],{"session_id":"s1","last_seq":1,"accepted":1}),
("POST /score · same ordered-list contract; reuse identical stored event without double counting",[event],response),
("POST /step-up · bank service",{"decision_id":"d1"},{"challenge_id":"c1","digest":"sha256:example","owner":"u1","payee":"utility2","amount_paise":1000000,"currency":"INR","expires_ms":62000}),
("POST /confirm · freshly authenticated owner, matching session plus CSRF token",{"challenge_id":"c1","digest":"sha256:example","approve":True},{"challenge_id":"c1","state":"approved","payment_id":"p1"}),
("POST /internal/commit · bank role only, no caller-provided approval flag",{"decision_id":"d1","request_id":"r1"},{"payment_id":"p1","request_id":"r1","status":"settled","amount_paise":1000000,"receipt_id":"p1"}),
("GET /decisions/d1 · owner or assigned reviewer; no request body",None,response),
("422 malformed list / 403 role / 409 digest conflict · error shape",None,{"error":"REQUEST_ID_CONFLICT","request_id":"r1","detail":"Identifier already belongs to another payment digest."})]
