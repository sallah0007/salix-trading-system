# R57 Segment E: connected decision packet (terminal-trace seams 1, 2, 5). DECISION INPUT ONLY

Current fail-closed boundaries, `consume` and `authorizes` are UNCHANGED by this PR. D4, source adjudication and acceptance remain the Manager's. No merge of dispose and consume, no widened authority, no read authentication assumed.
DERIVATION_CLASS = INDEPENDENTLY_DERIVED for the callers (grep and code read at head `ffb4de08` plus this segment) and for the R7 clauses cited (R7 `17s4MY6_7gPX4KmTqdDqLq4zkFEPYTYPi`, s2, s3, s5 re-read); INSUFFICIENT_EVIDENCE for R7's references to "R4 G3 / R5" clean-close consumption rules (those candidate texts were not opened this session).

## 1. Existing operational meaning (actual callers)
| Operation | Real callers (non-test) | Meaning today |
|---|---|---|
| `ClaimService.consume(claim_id, identity_ref)` | ONLY `stage_a/tracker/pipeline.py` acceptance (line ~336): consumes a BOUND claim with identity_ref = the feature key, then requires the consumed-record witness to match before building the acceptance body | the one-shot AUTHORITY EXERCISE for a real acceptance; checks `_verify_order` (so a revoked-grant order cannot be consumed) |
| `ReplicaLifecycle.dispose / record_review` (final = ACCEPT_FOR_REGISTRY/REUSE_EXISTING) | NONE outside tests: the replica journal ledger of staged reports is not wired into the pipeline | an isolated candidate ledger of immutable report dispositions; final makes the ORDER audit-only; does not touch the claim |
| `authorizes(subject, request)` | `stage_a/tracker/authority_bridge.py` resolver (NOT installed; the baseline seam stays hard-False; installing is a Manager/Owner governance act) | True only for a BOUND claim of an order that verifies now |
| `claim_order_snapshot` | `construction_binding.relation_status` (candidate readback; the qualified resolver always returns False) | read-only |
| `verified_order` | `composer/build_gate.accept_build_start`, pipeline | the one order authority for construction |
| `current_disposition`, `report_readback` | none outside tests | unauthenticated reads over the projection |
So today there are TWO independent "terminal" witnesses: CLAIM_CONSUMED (pipeline) and a FINAL report disposition (replica ledger). `_order_audit_only` = either. They are never produced by one operation in this repository.

## 2. Source clauses (selected R7 text, cited by section; paraphrased)
- s2: the commit service writes the HEAD; staged reports and prospective identifiers allocate nothing and are invisible until the accepted chain admits the exact report; exact replay "authenticates current read access" and returns the recorded result without a new effect; unknown outcome resolves by chain readback; late/failed output is audit evidence.
- s3: terminal rules apply to NONTERMINAL orders; accepted terminal history stays immutable; a clean close/revocation/quarantine/expiry "releases, abandons, consumes or fences" per R4 G3 / R5 (not opened).
- s5: final accept/reuse effect is unique per admitted package/attempt; audit-only handling once the ORDER disposition is terminal; no report-only flag revives a terminal order.
- s7: the first slice commits the registry effect and the report on ACCEPT_FOR_REGISTRY (or the exact existing reference on REUSE_EXISTING), and stops before delivery.
No section read says that a final disposition consumes the claim, or that consume may still complete after the issuer/builder grant is revoked, or what read access replay requires in a system with no principal model.

## 3. Seam 1 - final disposition versus claim consumption
Unresolved choice: is the claim consumption part of the final effect, or a separate later step?
| Option | What it means | Risks | Distinguishing tests |
|---|---|---|---|
| A1 (status quo) keep separate | pipeline consumes; replica ledger is a staged-report ledger | two witnesses can disagree (final with BOUND claim; consumed with no final) | a final order whose claim stays BOUND; a consumed order with no final |
| A2 final implies consume | `dispose` also writes CLAIM_CONSUMED | the HEAD allows ONE append per CAS: needs a combined record kind (new journal kind: not authorised) or two appends with a crash window between them; `identity_ref` (feature key) is unknown to dispose | crash between the two appends; two-service race; identity_ref present |
| A3 consume requires prior final | pipeline calls the replica ledger first | changes the pipeline order and wires an isolated candidate into it | consume refused without a final; final-then-consume happy path |
Recommendation (Coder, non-binding): A1 until a source states the relation; record that the two witnesses are intentionally independent.

## 4. Seam 2 - consume after grant revocation on a final order
Today: final + issuer/builder grant revoked -> `_verify_order` raises ORDER_REVOKED_BY_GRANT, so the claim can never be consumed and stays BOUND; release is refused for a final order; the subject stays claimed. Net effect: a stuck BOUND claim (liveness limit, not an authority hole).
| Option | Meaning | Risks | Tests |
|---|---|---|---|
| B1 (status quo) fail closed | stuck BOUND until a source rule | permanent block of the subject; needs a governed clearing act | revoked+final consume refuses; authorizes False; no new write |
| B2 allow consume for a final order whose grant was revoked after the final | a dedicated consume check that recognises the prior final | revoked authority exercised after revocation; must NOT be done by widening `_order_terminal` (that also makes `verified_order` and `authorizes` succeed for the revoked order) | consume succeeds only with a final; `verified_order` and `authorizes` still fail closed; a non-final revoked order still cannot consume |
| B3 settle abandons that claim | accepted order shown as abandoned | contradicts immutable accepted history (s3/s5) | not recommended |
Recommendation (Coder, non-binding): B1 now; if the Manager wants liveness, B2 behind a dedicated check, never via `_order_terminal`.

## 5. Seam 5 - exact replay and read access
Today: `current_disposition`/`report_readback` are unauthenticated projection reads. An exact replay of `dispose`/`record_review` after the order's issuer or builder grant (or the origin grant) is revoked refuses at the grant/order check BEFORE the replay lookup, so a retrying caller cannot learn the recorded result through the write path though the readback still serves it.
| Option | Meaning | Risks | Tests |
|---|---|---|---|
| C1 (status quo) | reads open; replay refuses after revocation | inconsistent idempotency across revocation; no authentication anywhere | replay after each revocation refuses; readback still returns |
| C2 replay returns the recorded result even after revocation | idempotent per R7 s2 "returns the recorded operation result" | R7 requires the read to be authenticated against CURRENT access; the replica has no principal/credential model; adding one is NOT authorised and would be an assumption | replay-after-revocation returns the original and writes nothing |
| C3 gate the readback methods | reads need a supplied authenticator | invents the authentication contract | unauthenticated read refused |
Recommendation (Coder, non-binding): C1 until the authentication contract is a source; C2 is the intended idempotency but is not implementable honestly without it.

## 6. What the Manager would decide
(1) A1/A2/A3; (2) B1/B2; (3) C1/C2/C3 and the source for current-read authentication. Each needs a source clause (R4 G3/R5 text for consumption; the authentication contract for reads). No code follows until then.
