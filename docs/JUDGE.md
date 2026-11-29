# Technical judge review

Internal assessment for the prototype. Scores use a ten-point scale and reflect the evidence shipped in this release.

| Criterion | Score | Basis and remaining weakness |
|---|---:|---|
| Problem understanding | 9 | Distinguishes in-scope misdirection from invalid authority and unobservable intent. |
| Novelty | 7 | Paired cost attribution within verified scope is useful. Mandate signing and recipient-history scoring have precedents; no priority claim is justified. |
| Technical correctness | 8 | Tests cover authority checks and commit-time invariants. The training history summaries are generated directly. Only the runtime derives them from committed receipts. |
| Architecture | 9 | One bank controls checks, evidence snapshots and debits. Offline outcomes stay outside web assets. |
| Security | 7 | Exact approval, cryptographic grants, idempotency and contention checks work. Single-owner bearer authentication, one signing key and host-trusted audit records limit deployment. |
| ML methodology | 7 | Group splits, calibration, fixed cost sensitivity and paired intervals are reproducible. Generated actor profiles and restricted merchant variation limit interpretation. |
| Experimental validity | 5 | Zero human sessions and zero genuine LLM sessions. Only ten test families, no external test steward, inconclusive cost margin and high legitimate friction. |
| Responsible design | 8 | Null risk on outage, separate actor diagnostic, no real customer data. Fairness across people, accessibility tools and input methods remains unmeasured. |
| Feasibility | 9 | Runs on a laptop without cloud services or a GPU. Known local-state and dependency requirements are documented. |
| Demonstration quality | 8 | Four runnable decisions with real local receipts and seven connected screens. Delegate enrollment is scripted and the bank is single-customer. |
| Documentation and presentation | 9 | Runnable commands, schema, editable submission assets, test reports, uncertainty and limitations accompany the archive. |

## Questions at the judging table

1. **What goes beyond fraud scoring?** Scope checking determines authority independently. The bank enforces the recommendation, rechecks before debit and retains a receipt.
2. **What does knowing the agent add?** A diagnostic label for review and a holder identity for authorization. The learned actor label has no effect on risk or permission.
3. **Can the bank detect a compromised authorized agent?** It can detect scope violations and price observable anomalies. A compromised holder acting within a familiar pattern can pass both checks.
4. **Can it recover private intent?** Identical bank-visible evidence yields the same decision for opposing private assignments. Owner confirmation supplies new evidence.
5. **Verifier unavailable?** HOLD, UNAVAILABLE, no fraud probability and no debit.
6. **Can the model override authority?** A hard denial fixes BLOCK before cost selection. The release endpoint also verifies the grant.
7. **Can retries or races debit twice?** Duplicate release reuses the receipt. A unique holder/request key, transactional version checks and serialized commits protect a given authorization. A fresh key creates a new proposal subject to the same controls.
8. **Does recipient history improve outcomes?** The estimate favors History by ₹1,427 per 1,000 eligible payments. The 95% family interval spans roughly −₹25,177 to +₹22,855. This benchmark cannot establish a reliable saving.
9. **How is leakage controlled?** Families and principals stay within one split. Fitting precedes test prediction; sigmoid calibration and rule tuning use validation only. Private task labels are excluded from the API. An independently sealed future benchmark would strengthen this design.
10. **Can another team reproduce it?** The ZIP contains pinned requirements, SQLite schema, deterministic generation, fixtures, test commands and a local HTTP demo. The package was tested on arm64 macOS. Other operating systems and production load remain unverified.

## Competition gaps

The synthetic corpus clears the numerical 1,000-session threshold. The organizer also requires at least 50 actual human sessions. Real user sessions, an actual LLM controller, a separately evaluated human-mimic hard mode and a full five-task human banking journey remain outstanding. The current bank exposes delegated transfer operations and a fixed payee catalog. Group fairness, long-running concurrent load and calibration on independent real transactions have not been validated. The proposed research dossier in archive/ predates implementation; its projected datasets and design ambitions are historical.
