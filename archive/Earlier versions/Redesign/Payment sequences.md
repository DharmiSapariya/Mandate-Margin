# Normal delegated payment
```mermaid
sequenceDiagram
 participant A as Authorized agent
 participant B as Mock bank
 participant V as Authority verifier
 participant S as Scorer
 participant L as Bank ledger
 A->>B: Ordered activity and payment request
 B->>V: Authenticated holder, signed scope, canonical transfer
 V->>L: Read current revocation and limits
 V-->>B: Eligible
 B->>S: Prefix and pre-payment bank evidence
 S-->>B: Actor, safety, allow, reasons, latency
 B->>L: Atomic recheck, consume and debit once
 L-->>A: Payment receipt via bank
```

# Compromised agent, in-scope redirection
```mermaid
sequenceDiagram
 participant A as Fixture-controlled agent
 participant B as Mock bank
 participant S as Scorer
 participant C as Trusted customer screen
 participant E as Offline evaluator
 A->>B: Request permitted second beneficiary
 B->>B: Verify exact grant and holder
 B->>S: Same payment plus pre-payment history
 S-->>B: Example step-up; unusual recipient frequency
 B->>C: Confirm exact beneficiary and amount
 C-->>B: Customer declines in fixture
 B->>B: Close request without debit
 E->>E: Reveal private labels and price both policies
```

# Uncertain evidence
```mermaid
sequenceDiagram
 participant A as Caller
 participant B as Mock bank
 participant V as Verifier
 participant S as Scorer
 participant R as Reviewer
 A->>B: Submit payment
 B->>V: Check trusted authority
 alt Critical authority unavailable
 V-->>B: Unknown
 B-->>R: Hold with reason, no debit
 else Authority valid, optional history missing
 V-->>B: Eligible
 B->>S: Base evidence only
 S-->>B: Base risk and cost-minimizing action
 B->>B: Enforce action with commit-time checks
 end
```
