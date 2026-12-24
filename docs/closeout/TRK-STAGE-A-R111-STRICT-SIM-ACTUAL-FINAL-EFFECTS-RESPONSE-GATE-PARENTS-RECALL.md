# TRK-STAGE-A R111 — actual final effects gated, owned closure (V4 integrity), response gate (profile V5), ordered parents in value identity, verifier binding, contradictory recall evidence

Coder finding, decides nothing (CODER FINDING != SALIX DECISION; NO_STEP_AUTO_AUTHORIZES_THE_NEXT). SIMULATION / candidate material only; `qualified` stays False; labels SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; no readiness claim. A merge, a passing test or the delegation clears no gate. `pipeline.py` blob `48327c9c74945f7489ed211a93fd5d82ae36f3d8` and `tracker_identity` tree `f7a639d7670b177531e48b13bc55ec9ee5769f3b` unchanged. Base: R110 `bcf29e9325ec7406ac7b9bfc1223995b47040922`.

Self-challenge of R110: the R110 claim that solo `consumed` has no later effect was WRONG (the consumer receipt is a later effect); R110 `test_3` skipped that case. Withdrawn; the case is now covered (dated edit).

| # | Item | Status | Repair / evidence |
|---|---|---|---|
| 15 | actual final effects | DONE (strict V3+ edge) | `Feed._effect` (record, issue) and `MlFeed._receive` re-decide scoped receipts, integrity and the failed-subject source at their own instant, with zero new writes when held; also on resume and inside callbacks; trace-neutral without a strict profile; tests `test_r111_connected` 1-4 (7 of 10 fail on R110) |
| 16 | V4 integrity | DONE | the closure is owned (frozen at bind; getter returns a copy; setter refused); the bound `pre_effect` port and the closure digest are checked at startup, run, every effect and use; the plan records the closure digest and a reopen with another closure is refused; tests 5-8 |
| 10/11 | response gate | PARTIAL | profile `SIM_STRICT_CONNECTED_V5` = V4 + ONE supplied response gate called by the real route before every leg, receipt, consumed record and actual effect; exact True only; removal/rebind held; tests `test_r111_gate` incl. a REAL `ResponseIssuer` as the gate source (Agg fixture world). NOT built: the feed's OWN Gateway resolving a,b,c with real settlement (the Manager construction items 22-25), strict factory at all live edges, durable per-parent issue and readback across replacement at the final receipt (OPEN). The behavioural modules now run standalone under an EXPLICIT legacy-scope label (not real settlement) |
| 28 | daily / ledger | DONE (synthetic) | ordered parents (close, value bits, availability, raw ref) are part of `value_id`; a different history with the same mean is a different value and package ref; `export_bound` carries `verifier` and `values`; replay holds a dropped, added or substituted verifier id; verifier requires an id |
| 29 | recall | DONE (synthetic) | later acknowledgement/receipt/use without dispatch is `CONTRADICTORY_EVIDENCE_WITHOUT_DISPATCH` (not ENDED, no inferred dispatch or revival); 16 patterns x 2 sides x 180/181 |
| 34 | guard review | DONE | live tests for daily coverage, closure-lacks-entry, typed prior extra key and non-dict priors; real guard removals ASSERTION_BROKEN |
| 02a/02b, 11a/b settled a,b,c, 12, 14, 30-33 settings/overlap/six-month, MR09-13 | | OPEN (not built in R111) | owners: Manager decides sequencing |

Guard removal: `tools/evidence/r111_guard_removal.{py,txt}`. Baseline: `tools/evidence/r111_before_after.txt`. Skeleton: `TRK-STAGE-A-R111-skeleton.md`.
