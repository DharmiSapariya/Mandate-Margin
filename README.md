<div align="center">

# 🏦 Mandate Margin

### *Know Your Agent* — a local bank that checks delegated payments **before** any funds move.

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![SQLite](https://img.shields.io/badge/SQLite-ledger-003B57?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Ed25519](https://img.shields.io/badge/Signatures-Ed25519-b8212f)](https://ed25519.cr.yp.to/)
[![scikit-learn](https://img.shields.io/badge/ML-scikit--learn-F7931E?logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![Hackathon](https://img.shields.io/badge/Perfios%20%C3%97%20IIT%20Bombay-Techfest%202026-0b3d91)](#-hackathon--problem-statement)
[![Tests](https://img.shields.io/badge/backend%20tests-19%20passed-2e9e7e)](evidence/backend-tests.txt)
[![Funds](https://img.shields.io/badge/funds-100%25%20synthetic-orange)](#honest-limitations)

<sub>🏆 Built for the **Perfios × IIT Bombay Techfest — Agentic AI in BFSI Hackathon 2026**<br>Theme 2 · Fraud Detection &amp; Prevention · **Problem 2: Know Your Agent (KYA)**</sub>

<br>

<img src="docs/images/01-overview.png" alt="Mandate Margin operator console" width="860">

<br>

**[🏆 Hackathon](#-hackathon--problem-statement)** · **[🚀 Quick start](#-quick-start)** · **[🧭 How it works](#-how-it-works)** · **[📊 Results](#-results)** · **[🛡️ Threat model](#-threat-model)**

</div>

---

## 📌 The one-minute pitch

> An owner lets an AI assistant pay two electricity accounts. The assistant pays the **wrong one**. The signature is **valid**. The amount is **within the cap**. What does the bank know *before* it debits?

Mandate Margin is a **single-customer local bank** built to answer that. It combines two things that are usually separate:

| Layer | Question it answers | Mechanism |
|---|---|---|
| 🔐 **Authority** | *Is this payment allowed at all?* | Ed25519-signed mandates: holder, payees, categories, per-payment ceiling, 24h count, expiry, revocation |
| 📈 **Risk margin** | *Within what is allowed, is it worth interrupting?* | Calibrated logistic models + a cost table that picks ALLOW / STEP-UP / HOLD / BLOCK |

The rule that holds everything together: **a model can never override authority.** A hard denial fixes `BLOCK` *before* any cost calculation, and the release endpoint re-verifies the grant at commit time.

> ⚠️ All funds, identities and training examples are **synthetic**. This is a research prototype, not a production bank.

---

## 🏆 Hackathon & problem statement

**Event:** Agentic AI in BFSI Hackathon 2026 — presented by **Perfios** at **Techfest, IIT Bombay** (theme: *AI Native Applications for BFSI*).
**Domain chosen:** Theme 2 — **Fraud Detection & Prevention**.
**Problem statement chosen:** **Problem 2 — Know Your Agent (KYA): Real-Time Detection and Trust Scoring for AI Agents in Banking.**

### The problem in brief

AI agents now browse, decide and pay on behalf of customers. Bank fraud controls were built for humans (typing cadence, device, navigation) and classic bots (scripts, credential stuffing). Agents sit in between: they can be legitimate, compromised, hijacked by prompt injection, or built for fraud at scale. For a stream of banking interactions the system must:

1. **Detect** whether a non-human agent is involved
2. **Score** how safe it is to let the action proceed — an explainable **Agent Trust Score**
3. **Recommend** a real-time action: **allow · step-up · hold · block**

### Track we went deep on

| Track in the brief | Our focus |
|---|---|
| **Agent trust scoring** — delegation validity, mandate scope (amount, merchant, frequency), consistency with the principal's history | ✅ **Primary track.** Ed25519-signed mandates, scope gate, history-aware risk model |
| Agent detection — human vs scripted bot vs LLM agent | 🟡 Baseline diagnostic only (review label, never affects permission) |
| Agentic fraud typologies | 🟡 Misdirected / prompt-injected payee within and outside mandate scope; other typologies not attempted |

### Brief → repository mapping

| Requirement in the brief | Where it lives here |
|---|---|
| Scoring API: event log in → decision out | `POST /api/score` → returns `actor`, `release_safety` (0–100, higher is safer), `action`, ranked `reasons`, `latency_ms` |
| Agent class (human / scripted bot / LLM agent) | `actor` field — logistic diagnostic on session-event features |
| Agent Trust Score 0–100 | `release_safety = round(100 × (1 − p))`; `0` with an explicit gate when unassessed |
| Allow / step-up / hold / block | Cost-minimizing policy in [`bank/policy.py`](bank/policy.py), hard authority gate first |
| Signed mandate with scope checks (stretch) | Ed25519 grants: holder, payees, categories, per-payment cap, rolling 24h count, expiry, revocation |
| Default cost matrix | Used unchanged — see [Cost-based action selection](#4--cost-based-action-selection) |
| Explainability / reason codes | Every decision stores ordered reasons; coverage **100 %** |
| Privacy | Synthetic or public data only; no real customer data |
| Reproducibility | Seeded generator, frozen model, hashes, pinned requirements |

### Results summary table (format required by the brief)

| Success metric | Our value | Test set | Baseline |
|---|---|---|---|
| Macro-F1, human / bot / LLM agent | **0.953** (recall 0.96 / 0.96 / 0.94) | Held-out families 26–35 | — |
| Hard mode (human-mimicking agents) | *not attempted* | — | — |
| ROC-AUC, malicious vs legitimate | **0.707** History · 0.649 Base | 264 eligible held-out transfers | Base model |
| PR-AUC | **0.323** History · 0.270 Base | 264 eligible held-out transfers | Base model |
| Expected cost per 1,000 payments | **₹169,659** History · ₹171,086 Base | 264 eligible held-out transfers | ₹1,014,970 allow-all · ₹996,347 new-payee rule · ₹488,438 tuned rules |
| p50 / p95 scoring latency (budget 100 ms) | **1.16 / 1.63 ms** core · 6.37 / 8.14 ms full ASGI request | 500 samples, laptop-class arm64 | 100 ms budget |
| Decisions with reason codes | **100 %** | All stored decisions | target 100 % |
| Unseen agent framework / attack config | *not claimed* — split is family-disjoint, no externally built framework | — | — |
| ≥ 50 real human sessions | *not met* — 1,080 sessions are generated | — | — |

> The numbers above are read from [`evidence/results.json`](evidence/results.json) and [`evidence/latency.json`](evidence/latency.json). Gaps are listed openly in [Honest limitations](#honest-limitations).

### Competition timeline

| Event | Date |
|---|---|
| Round 1 abstract deadline | 30 November |
| Shortlist announcement | 4 December |
| Finals at IIT Bombay | 15–18 December 2026 |

Round 1 materials: [`submission/abstract.pdf`](submission/abstract.pdf) and [`submission/architecture.jpg`](submission/architecture.jpg). Organizer brief: [`archive/Competition brief/`](archive/Competition%20brief/Perfios%20problem%20statement.pdf).

---

## 🎬 Demo video

<div align="center">

[![Watch the demo](docs/images/demo-video-thumbnail.png)](https://github.com/DharmiSapariya/Mandate-Margin/blob/main/docs/DEMO.md)

*3-minute walkthrough — a legitimate payment, a scope violation, an exact customer approval, a verifier outage, and the History-vs-Base cost comparison.*

</div>

The presenter script lives in [`docs/DEMO.md`](docs/DEMO.md). Timeline of the video:

| Time | Scene | What you see |
|---|---|---|
| `0:00` | The question | Overview screen, synthetic funds banner |
| `0:25` | Legitimate payment | `Aster-electric` → **ALLOW**, owner release, idempotent receipt |
| `0:55` | Hard scope violation | `Cedar-shop` → **DENIED / BLOCK**, no probability, no release button |
| `1:20` | Exact approval | `Meridian-electric` → **STEP-UP**, owner confirms amount + payee + digest, one debit |
| `1:50` | Verifier outage | **UNAVAILABLE / HOLD**, risk is `null`, no debit |
| `2:15` | Is history worth it? | Policy comparison: 264 eligible payments, 53 changed decisions |
| `2:50` | Scope | What is real (bank, signatures, ledger) vs synthetic (money, behavior) |

---

## 🧭 How it works

### 1 · System architecture

```mermaid
flowchart LR
    subgraph Actors
        O([👤 Owner])
        D([🤖 Delegate<br/>AI agent / script])
    end

    subgraph Browser["🖥️ Operator console (web/)"]
        UI[7-screen UI]
    end

    subgraph Bank["🏦 FastAPI bank (bank/application.py)"]
        AUTH[Auth<br/>bearer + SHA-256 hash]
        GATE[Authority gate<br/>Ed25519 grant check]
        FEAT[Evidence snapshot<br/>≤ 21 prior receipts]
        MODEL[Risk models<br/>Base / History]
        POL[Cost policy<br/>policy.py]
        COMMIT[Commit<br/>BEGIN IMMEDIATE]
    end

    subgraph State["💾 Local state (.mm-state/)"]
        DB[(SQLite<br/>account · grants · payments · audit)]
        KEY[[Ed25519 key]]
        TOK[[owner.token]]
    end

    subgraph Offline["🧪 Offline only (never in payment path)"]
        EXP[experiment/run.py]
        EVI[(evidence/<br/>model.json · results.json)]
    end

    O --> UI --> AUTH
    D -->|POST /api/score| AUTH
    AUTH --> GATE --> FEAT --> MODEL --> POL --> DB
    GATE -.reads.-> KEY
    FEAT -.reads.-> DB
    O -->|POST /release| COMMIT --> DB
    EXP --> EVI -.frozen coefficients.-> MODEL
```

<details>
<summary>📐 <b>Original one-page architecture drawing</b> (from the submission)</summary>

<img src="docs/images/architecture.jpg" alt="Mandate Margin one-page architecture" width="100%">

Editable master: [`submission/architecture.svg`](submission/architecture.svg)

</details>

### 2 · Decision flow — what happens to one payment

```mermaid
flowchart TD
    A([📨 Delegate submits payment + session events]) --> B{Bearer token valid<br/>and holder enrolled?}
    B -- no --> X1[401 / 403]
    B -- yes --> C{Grant signature valid,<br/>not expired, not revoked?}
    C -- no --> D1[/DENIED → BLOCK<br/>risk = null/]
    C -- yes --> E{Payee, category, ceiling<br/>and 24h count in scope?}
    E -- no --> D1
    E -- yes --> F{Verifier available?}
    F -- no --> D2[/UNAVAILABLE → HOLD<br/>risk = null/]
    F -- yes --> G[Build evidence snapshot<br/>amount, cap ratio, utilization,<br/>prior settlements]
    G --> H{History available?}
    H -- yes --> M1[History model]
    H -- no --> M2[Base model]
    M1 --> P[p = calibrated adverse probability]
    M2 --> P
    P --> Q[Expected cost of each action<br/>pick the minimum]
    Q --> R{Action}
    R --> ALLOW[✅ ALLOW]
    R --> STEP[🔶 STEP-UP]
    R --> HOLD[⏸️ HOLD]
    R --> BLOCK[⛔ BLOCK]
    D1 --> S[(Store decision + audit row)]
    D2 --> S
    ALLOW --> S
    STEP --> S
    HOLD --> S
    BLOCK --> S
```

### 3 · Payment sequence — from request to receipt

```mermaid
sequenceDiagram
    autonumber
    actor Owner
    participant Agent as 🤖 Delegate
    participant Bank as 🏦 FastAPI bank
    participant DB as 💾 SQLite

    Owner->>Bank: POST /api/delegates
    Bank-->>Owner: delegate id + secret (shown once)
    Owner->>Bank: POST /api/grants (payees, categories, cap, limit, ttl)
    Bank->>Bank: sign canonical JSON with Ed25519
    Bank-->>Owner: signed grant

    Agent->>Bank: POST /api/score (events ending in a payment)
    Bank->>DB: verify grant, read last ≤21 settled receipts
    Bank->>Bank: gate → model → cost policy
    Bank->>DB: store decision snapshot + digest
    Bank-->>Agent: decision (ALLOW / STEP-UP / HOLD / BLOCK)

    alt ALLOW or STEP-UP
        Owner->>Bank: POST /api/payments/{id}/release (+ digest, amount, payee for STEP-UP)
        Bank->>DB: BEGIN IMMEDIATE · recheck grant, version, 120 s freshness
        Bank->>DB: debit + receipt + audit row
        Bank-->>Owner: receipt (settled)
        Owner->>Bank: repeat release
        Bank-->>Owner: same receipt (idempotent)
    else HOLD or BLOCK
        Bank-->>Owner: no release path
    end
```

### 4 · Cost-based action selection

For every action the bank takes the probability-weighted cost of the two possible truths (*legitimate* vs *adverse*) and picks the cheapest. Amounts are in INR.

| Actual outcome | ALLOW | STEP-UP | HOLD | BLOCK |
|---|---:|---:|---:|---:|
| Legitimate | ₹0 | ₹20 | ₹150 | ₹500 |
| Adverse | 100 % of amount | 30 % of amount | 10 % of amount | ₹0 |

```
expected_cost(action) = (1 − p) · friction(action)  +  p · residual(action) · amount
decision              = argmin over {ALLOW, STEP-UP, HOLD, BLOCK}
```

> These are organizer-supplied assumptions, not measured staffing or delay costs. A hard authority denial skips this calculation entirely.

### 5 · Data model

```mermaid
erDiagram
    ACCOUNT  ||--o{ PAYMENTS  : "debited by"
    DELEGATES ||--o{ GRANTS   : "holds"
    DELEGATES ||--o{ PAYMENTS : "proposes"
    PAYMENTS ||--o{ AUDIT     : "recorded in"

    ACCOUNT {
        int id PK
        int balance
        int version
    }
    DELEGATES {
        text id PK
        text token_hash UK
        int created
    }
    GRANTS {
        text id PK
        text holder FK
        text body
        text sig
        int revoked
    }
    PAYMENTS {
        text id PK
        text holder FK
        text request_key
        text digest
        text payee
        int amount
        text decision
        text status
        int settled
    }
    AUDIT {
        int seq PK
        int at
        text payment FK
        text event
        text detail
    }
```

### 6 · Offline experiment pipeline

```mermaid
flowchart LR
    S[🎲 Seed 20261129<br/>36 family generators] --> G[Generate 1,080<br/>synthetic sessions]
    G --> SP{Group split<br/>by family}
    SP -->|families 0–19| TR[Train<br/>standardize + logistic]
    SP -->|families 20–25| VA[Validate<br/>sigmoid calibration<br/>+ rule tuning]
    SP -->|families 26–35| TE[Held-out test]
    TR --> VA --> FZ[❄️ Freeze<br/>evidence/model.json]
    FZ --> TE
    TE --> PR[Paired cost comparison<br/>Base vs History]
    PR --> BS[Bootstrap 2,000×<br/>resampling families]
    BS --> RS[(evidence/results.json<br/>reversals.json)]
```

---

## 🖼️ Screens

Seven connected screens, served from the same origin as the API. The screenshots below were captured from the **standalone mock-fixture console** (`frontend/`), which uses deterministic fake data so the layout is reproducible without running the bank. In the connected app (`web/`) the same screens read the real SQLite ledger.

> 🧪 The numbers inside these screenshots come from mock fixtures. The real, reproducible numbers are in [Results](#-results).

<table>
<tr>
<td width="50%"><b>1 · Overview</b><br><img src="docs/images/01-overview.png" alt="Overview"></td>
<td width="50%"><b>2 · Payment review</b><br><img src="docs/images/02-payment-review.png" alt="Payment review"></td>
</tr>
<tr>
<td><b>3 · Mandates</b><br><img src="docs/images/03-mandates.png" alt="Mandates"></td>
<td><b>4 · Transaction explorer</b><br><img src="docs/images/04-transaction-explorer.png" alt="Transaction explorer"></td>
</tr>
<tr>
<td><b>5 · Policy comparison</b><br><img src="docs/images/05-policy-comparison.png" alt="Policy comparison"></td>
<td><b>6 · Audit &amp; explainability</b><br><img src="docs/images/06-audit.png" alt="Audit"></td>
</tr>
<tr>
<td colspan="2"><b>7 · Settings &amp; health</b><br><img src="docs/images/07-settings.png" alt="Settings" width="50%"></td>
</tr>
</table>

---

## 🚀 Quick start

> Tested on **Python 3.12.6** (use 3.12 for the pinned scientific wheels). Node is only needed for the optional UI tests and the standalone mock console.

**1 · Clone and install**

```sh
git clone https://github.com/DharmiSapariya/Mandate-Margin.git
cd Mandate-Margin
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

**2 · Start the bank** (terminal 1)

```sh
python -m uvicorn bank.application:create_app --factory --host 127.0.0.1 --port 8765
```

Open **http://127.0.0.1:8765** and keep **http://127.0.0.1:8765/docs** handy for the interactive API.

**3 · Connect and run the demo** (terminal 2)

```sh
source .venv/bin/activate
cat .mm-state/owner.token     # paste this into "Connect to bank" in the browser
python demo.py                # creates four real decisions over HTTP
```

Refresh **Overview**, open the **Transaction explorer** to inspect each decision, then **Audit** for its receipt.

### Expected demo output

```text
Aster-electric    VERIFIED     ALLOW     0.0689
Cedar-shop        DENIED       BLOCK     None
Meridian-electric VERIFIED     STEP-UP   0.1011
Aster-electric    UNAVAILABLE  HOLD      None
```

| # | Payee | Gate | Action | Why |
|---|---|---|---|---|
| 1 | Aster-electric | VERIFIED | ✅ ALLOW | In scope, low risk (≈ 6.9 %) |
| 2 | Cedar-shop | DENIED | ⛔ BLOCK | Retail merchant outside the grant — no probability computed |
| 3 | Meridian-electric | VERIFIED | 🔶 STEP-UP | In scope, risk ≈ 10.1 % at this amount → owner must confirm exactly |
| 4 | Aster-electric | UNAVAILABLE | ⏸️ HOLD | Verifier offline → risk is `null`, nothing debits |

### Optional: standalone mock console

```sh
cd frontend && npm start        # http://127.0.0.1:4173 — fake data, no bank needed
```

---

## 📊 Results

Every number below is read from [`evidence/results.json`](evidence/results.json) and [`evidence/latency.json`](evidence/latency.json).

### Dataset

| | |
|---|---:|
| Synthetic sessions | **1,080** |
| Seed | `20261129` |
| Family generators | 36 (train 0–19 · calibrate 20–25 · test 26–35) |
| Eligible held-out transfers | **264** (219 legitimate · 45 adverse) |
| Real human sessions | **0** |
| Real LLM sessions | **0** |

### Does recipient history help? (Base vs History, same 264 payments)

| Metric | Base | History |
|---|---:|---:|
| ROC-AUC | 0.649 | **0.707** |
| PR-AUC | 0.270 | **0.323** |
| Brier score | 0.1368 | **0.1330** |
| ECE (10 bins) | **0.0396** | 0.0553 |
| Cost per 1,000 payments | ₹171,086 | **₹169,659** |
| Interruptions (of 264) | 213 | 208 |
| False-block rate | **9.6 %** | 11.4 % |
| Decisions changed by History | — | **53** |

**Net estimated saving from History: ₹1,427 per 1,000 payments, 95 % family-bootstrap interval ≈ −₹25,177 to +₹22,855.**

> 🔎 **Honest reading:** the interval crosses zero. This benchmark **cannot establish** that collecting recipient history reliably saves money — and both policies interrupt most legitimate transfers (208 of 219 with History). The project reports the customer burden alongside the fraud loss on purpose.

### Actor diagnostic (review-only, never affects permission or risk)

| Class | Recall |
|---|---:|
| Human | 0.96 |
| Scripted bot | 0.96 |
| LLM agent | 0.94 |

Macro-F1 **0.953** on generated profiles. The actor label is a *diagnostic for reviewers* — it has no effect on authority or the risk score.

### Speed

| Path | p50 | p95 |
|---|---:|---:|
| Scoring core | 1.16 ms | 1.63 ms |
| Full ASGI request | 6.37 ms | 8.14 ms |

500 samples, 10 warm-up, concurrency 1, arm64 macOS, Python 3.12.6. Timings vary by machine.

---

## 🛡️ Threat model

| Threat | Control | Remaining exposure |
|---|---|---|
| Stolen / compromised delegate | Holder binding, caps, expiry, revocation, **owner-only release** | An authorized credential can still propose an unwanted *in-scope* payment |
| Tampering or substitution | Ed25519 verification, catalog checks, exact payment digest | Host and issuer are trusted; intent inside scope stays private |
| Replay, stale approval, races | Unique holder+key, payload digest, account version, **120 s freshness**, `BEGIN IMMEDIATE` | A fresh request key is a distinct payment |
| Stale / malicious history | Read settled rows from the ledger inside the same snapshot | A compromised host can distort history |
| Model substitution | Model bytes checked against frozen SHA-256; missing model → HOLD | An attacker controlling both files defeats the check |
| Verifier or ledger outage | HOLD with **no probability**; rollback on ledger error | An unreachable DB cannot store an outage decision |
| Customer data access | Owner-only workspace; delegate cannot read or debit | Single owner, no MFA, no TLS termination, no external audit anchor |
| Key rotation | Private key file, key ID | No key-ring rollover yet |

Full detail: [`docs/TECHNICAL.md`](docs/TECHNICAL.md).

---

## 🔌 API at a glance

| Method & path | Caller | Meaning |
|---|---|---|
| `POST /api/delegates` | Owner | Enroll a delegate, return its secret once |
| `POST /api/grants` | Owner | Issue a scoped, signed grant |
| `POST /api/grants/{id}/revoke` | Owner | Revoke — effective at score **and** at commit |
| `POST /api/score` | Delegate | Submit events ending in one payment, receive a decision |
| `POST /api/payments/{id}/release` | Owner | Post an ALLOW or confirm an exact STEP-UP, get a receipt |
| `GET /api/workspace` | Owner | Read ledger, grants, status and aggregate evaluation |

Status codes: `401` unauthenticated · `403` no permission · `404` unknown resource · `409` stale/conflict · `422` invalid input · `503` ledger unavailable. Schema: [`docs/openapi.json`](docs/openapi.json).

---

## 🧪 Reproduce and test

Run from the project root with the virtual environment active.

```sh
python -m experiment.run                    # regenerate dataset, model, report (overwrites evidence/)
python -m pytest -q                         # 19 backend tests
python -m experiment.latency                # latency benchmark
node --test frontend/tests/*.test.mjs       # mock provider tests
npm ci --ignore-scripts && npm run test:ui  # live HTTP + DOM integration (Node 22+)
shasum -a 256 -c evidence/reproduction.txt  # compare model / dataset / report hashes (macOS)
```

Other math-library builds may differ in low-order floating-point digits.

### ⚙️ Configuration

| Variable | Default | Effect |
|---|---|---|
| `MM_HOME` | `.mm-state` | State directory (DB, signing key, owner token) for server **and** demo |
| `MM_VERIFIER` | `on` | `off` forces **HOLD** when critical verification is unavailable |
| `MM_HISTORY` | `on` | `off` falls back to the **Base** model |

Keep the bank on loopback. `.mm-state/` holds a private signing key and owner token — never share or commit it.

---

## 🗂️ Repository map

```text
Mandate-Margin/
├── bank/          FastAPI app, policy engine, signed-authority checks, schema.sql
├── web/           Connected operator console (no build step)  ·  web/mock = labelled mock mode
├── frontend/      Standalone fixture console + provider tests
├── experiment/    Seeded generation, fitting, evaluation, latency benchmark
├── evidence/      Synthetic JSONL, frozen model, metrics, paired changes, hashes, test output
├── tests/         API, ledger, concurrency and DOM integration tests
├── docs/          TECHNICAL · JUDGE · DEMO · AUDIT · openapi.json · images/
├── submission/    abstract.pdf/.tex and architecture.jpg/.svg
├── archive/       Competition brief, earlier versions, research dossiers
└── demo.py        Four-decision HTTP demo
```

📑 Full index: [`FILES.md`](FILES.md) · 🧑‍⚖️ Self-assessment: [`docs/JUDGE.md`](docs/JUDGE.md) · 📄 Abstract: [`submission/abstract.pdf`](submission/abstract.pdf)

---

## Honest limitations

This project reports what it **cannot** show as prominently as what it can.

- 🧍 **Zero human and zero genuine LLM sessions.** The 1,080 sessions are generated; the organizer's 50-human-session requirement is still open.
- 🎭 **Synthetic separability.** The generator links changed intent to an amount shift, so part of the model's accuracy reflects how the data was written.
- 📉 **Inconclusive margin.** History's cost advantage has a confidence interval spanning zero.
- 😣 **High friction.** Most legitimate transfers in the benchmark still get interrupted.
- 🔐 **Prototype security.** Single-owner bearer auth, one signing key, host-trusted audit records, no MFA/TLS.
- ⚖️ **Fairness unmeasured** across people, accessibility tools and input methods.
- 🧪 Tested on arm64 macOS only; other OSes and production load are unverified.

---

## 📜 License & credits

Fonts and icons ship with their own licences (Inter, Bricolage Grotesque, Lucide) in `web/assets/` and `frontend/assets/`.

<div align="center">

Built by **[@DharmiSapariya](https://github.com/DharmiSapariya)** · *Authority first. Margin second. Receipts always.*

</div>
