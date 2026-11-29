# Three-minute presentation

Start a fresh local bank using README.md. Connect the browser using its local owner credential, then run python demo.py in a second terminal. The bracketed notes below are actions for the presenter.

**0:00 — The question.** “The owner has two permitted electricity accounts. If an assistant pays the wrong one, the signature can still be valid. What does the bank know before it debits?” [Open Overview. Point out synthetic funds.]

**0:25 — A legitimate delegated payment.** [Run the script. Open the Aster-electric ALLOW record.] “The owner enrolled the delegate and issued an Ed25519 mandate. The bank checked the holder and scope. An authenticated owner release posted this payment. A repeated release returned the same receipt.” [Open Timeline.]

**0:55 — A hard scope violation.** [Filter the explorer to BLOCK. Inspect Cedar-shop.] “The merchant was outside this grant. The bank recorded DENIED and BLOCK. There is no fraud probability and no release control.”

**1:20 — Exact customer approval.** [Filter to STEP-UP. Inspect Meridian-electric.] “This account was permitted. At this amount the benchmark cost rule selected a challenge. The script supplied the exact amount, payee and decision digest using the owner credential. The bank rechecked the grant and posted one debit.” [Show the settled status.]

**1:50 — Verifier outage.** [Filter Audit to UNAVAILABLE.] “The script briefly interrupted verification. The payment stayed on hold. Its row preserves what the bank knew at that moment, even though Settings now shows a healthy verifier.”

**2:15 — Is history worth collecting?** [Open Policy comparison, select eligible payments, then change the cost assumptions.] “Both policies saw the same 264 eligible transfers. History changed 53 recommendations. Its estimated cost saving has an interval that crosses zero. Of 219 legitimate transfers, it interrupted 208. The benchmark exposes the customer burden as well as the fraud loss.”

**2:50 — Scope.** “The bank, signatures, API and debits run locally. The funds and behavioral data are synthetic. Human collection and genuine agent testing are the next validation steps.”
