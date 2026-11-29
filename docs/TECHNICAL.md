# Architecture, evidence and operating limits

## Trust boundaries

The browser displays decisions, and an authenticated owner can confirm or post a synthetic payment. The delegate can submit only a candidate payment. FastAPI owns the Ed25519 key, enforces authorization, computes an evidence snapshot and controls the SQLite transaction. Only web/ is statically served. The owner-only workspace includes decision records and aggregate offline metrics. Private task assignments and row-level benchmark labels stay in experiment files outside the static directory.

One database represents one customer. The principal is implicit in that database. Amounts crossing the API are positive integer INR paise. The grant binds a random delegate identifier to allowed recipients and categories, a per-payment ceiling, a rolling 24-hour settled-payment count, issue time, expiration, issuer and key ID. A SHA-256 hash of the bearer secret authenticates the delegate. The signature covers canonical, sorted, compact JSON. Server catalog data determines the merchant category. The client new-payee flag is accepted for schema compatibility; settlement history supplies the model feature.

## API contract

Use the generated schema in docs/openapi.json or the local /docs viewer. demo.py provides executable request bodies.

| Method and path | Caller | Meaning |
|---|---|---|
| POST /api/delegates | Owner | Enroll delegate, return its secret once |
| POST /api/grants | Owner | Issue scoped, signed grant for enrolled holder |
| POST /api/grants/{ident}/revoke | Owner | Change registry state, effective at score and at commit |
| POST /api/score | Delegate | Submit a single ordered event array ending in one payment and receive a decision |
| POST /api/payments/{ident}/release | Owner | Post fresh ALLOW or confirm exact STEP-UP and obtain receipt |
| GET /api/workspace | Owner | Read synthetic ledger, grants, status and aggregate evaluation |

Bearer credentials go in the Authorization header. 401 indicates missing authentication, 403 insufficient permission, 404 an unknown management resource, 409 a stale or conflicting action, 422 invalid input and 503 an unavailable ledger. An assessed payment outside scope returns a decision with DENIED and BLOCK. Verifier outage returns a decision with UNAVAILABLE and HOLD. A database failure may prevent persistence of any decision. Its error response authorizes no debit.

A payment ID identifies a decision. A request key belongs to one delegate. Retries with the same key and immutable payment return its decision. A changed payload with the same key is rejected. The stored digest binds the holder and canonical payment. STEP-UP requires the owner bearer and matching digest, payee and amount. BEGIN IMMEDIATE serializes check and commit. A changed account version or a decision older than 120 seconds requires a new assessment with a fresh key. Any settlement invalidates prior pending snapshots. A settled replay returns the same receipt. A decision record describes the original snapshot. A later commit rejection leaves that historical recommendation visible.

## Features and policy

The diagnostic actor model uses log event count, log mean inter-event gap, tool-event fraction and keystroke fraction. The actor label never enters the authority or risk models. The two risk models use log payment amount in INR, amount-to-cap ratio, rolling holder utilization, retail category flag and absence of prior settlement. History adds log prior count, log elapsed days since the latest settlement and log amount relative to the prior median. Runtime reads at most the last 21 settled receipts for that recipient. Training uses generated history summaries with the same count ceiling. The synthetic amount distribution and absence of longitudinal replay limit transportability.

Train-only standardization precedes logistic fitting. Each binary model then gets a sigmoid fitted on separate validation logits. Coefficients are loaded from JSON after checking the digest in the local evaluation manifest. The release safety index equals round(100 × (1 − p)) on assessed eligible requests. Zero represents a gated or unassessed release only in conjunction with its explicit gate and action. The index measures transaction release safety. It is never a reputation score for a person or an agent.

| Actual outcome | ALLOW | STEP-UP | HOLD | BLOCK |
|---|---:|---:|---:|---:|
| Legitimate | ₹0 | ₹20 | ₹150 | ₹500 |
| Adverse | 100% amount | 30% amount | 10% amount | ₹0 |

For each action take the probability-weighted cost of its two outcomes and choose the minimum. The legitimate HOLD charge includes review and delay; BLOCK includes lost legitimate business. These bundled organizer assumptions do not measure actual staffing or delay costs. Sensitivity runs double legitimate friction or raise residual step-up loss to 50%. A hard gate takes precedence over every cost calculation.

## Experimental design

Seed 20261129 initializes 36 family-specific generators. Family and principal boundaries coincide. Families 0–19 train, 20–25 calibrate and tune the comparison rule, and 26–35 form the test set. Labels compare the transfer recipient against the private assignment. Test families include beneficial and adverse same-group switches. The synthetic generator links changed intent to an amount shift. Thus separability partly reflects how the generator was written. A synthetic actor label describes a generated behavior profile. No person or external LLM supplied any trace.

Every method is priced on identical rows. Allow-all is an unconstrained economic reference. Other methods enforce the same amount gate in offline replay. Runtime checks more grant conditions. Discrimination on all rows is a counterfactual offline diagnostic; only eligible rows can receive a live fraud probability. Reported precision/recall and confusion matrices use p ≥ 0.5, while the policy action uses amount-specific costs. ECE uses ten equal-width probability bins, weighted by bin frequency. PR-AUC uses trapezoidal integration and AP is reported separately. The uncertainty interval resamples ten held-out families with replacement 2,000 times. The test configuration is held apart in code, but the developers could run the benchmark repeatedly. Prospective external validation remains open.

See evidence/results.json and reversals.json for counts, amounts and effects. The last artifact is offline only. Synthetic prevalence, sparse recipient coverage, overlap between legitimate and adverse intentions, and high interruption rates limit conclusions. Production use would require independent transaction outcomes, genuine sessions, drift monitoring and cost validation. Reason strings describe gate checks and evidence in decision order. They do not prove causality or reconstruct customer intent.

## Threat model and residual risks

| Threat | Implemented control | Remaining exposure |
|---|---|---|
| Compromised or stolen delegate | Holder binding, grant limits, expiry and revocation, owner-only release | An authorized credential can propose an unwanted in-scope payment. Bearer theft is indistinguishable from its holder. |
| Tampering or substitution | Ed25519 verification, catalog checks, exact payment digest and approval | The host and issuer are trusted. Intent inside permitted scope remains private. |
| Replay, stale approval and concurrent commits | Unique holder/key, payload digest, version, two-minute freshness, single write transaction | New request keys represent distinct payments. Manual reassessment is required after a conflict. |
| Stale or malicious history | Read previously settled rows from the bank ledger in the same snapshot | A compromised host or deliberate in-scope settlements can distort history. |
| Model substitution | Compare model bytes to the frozen digest at startup, missing model holds | An attacker controlling both artifacts defeats this integrity check. |
| Verifier or ledger outage | HOLD without probability for unavailable verifier, rollback on ledger error | An inaccessible database cannot store an outage decision. |
| Access to customer information | Owner-only workspace; delegate cannot inspect workspace or debit; no typed content stored | One local owner, no tenant isolation, no MFA, no TLS termination or external audit anchor. |
| Issuer compromise or rotation | Private local file with restricted permissions and a key identifier | No key-ring rollover. Rotate offline, revoke existing grants, preserve historical verification keys externally, restart and reissue grants. |

A local maintainer controls files and database permissions. Append-only behavior is enforced by the service, not by hardware. Failed HTTP calls log status and route. Successful score and settlement events are stored with payment IDs. Production deployment would require managed keys, real owner authentication, retention and deletion policies, multi-user access control and independent security review.
