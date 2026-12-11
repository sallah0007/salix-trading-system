# R57 Segment D: one terminal-order rule across every replica entry point

Coder finding only. Isolated-replica, candidate semantics (selected R7 s3 and s5 as conditional design source; no operational authority, no principal, grant, provider or clock appointed). No governance state changed; a merge or test pass adopts nothing.

DERIVATION_CLASS = INDEPENDENTLY_DERIVED (reproduced by running the code at the exact baseline head `07e86e445948cb19c0fbd8c7153db9aec089a44d`, journal record kinds read back). EXACT_INPUTS: that head; `tracker_component/claims.py`, `lifecycle.py`, `order.py`, `projection.py`; selected R7 text `17s4MY6_7gPX4KmTqdDqLq4zkFEPYTYPi` s3 (terminal revocation, lineage reuse-never-recreate, verifier/intake revocation) and s5 (audit-only once ACCEPTED/REUSED/QUARANTINED/REVOKED/CLOSED; report-only REJECT/REVIEW cannot revive a terminal order). METHOD: scripted probe over every operation (below), printing the journal kinds appended; then fixed, re-ran, and ran the new regressions against the unfixed source (15 of 18 fail before, the 3 controls pass). REPRODUCIBLE_BY_MANAGER = YES (`tests/trk_stage_a/test_r57_terminal_order_semantics.py`; the pre-fix source is `07e86e44`).

## 1. The rule (one definition, one place)
`ClaimService._order_final(order_id)`: some attempt of the order holds a FINAL report disposition (ACCEPT_FOR_REGISTRY or REUSE_EXISTING), read from the shared journal projection, so ClaimService, ReplicaLifecycle, a second service object and a cold restart all derive the same answer from the one owning journal. `_order_audit_only` = consumed claim OR final. It is deliberately NOT folded into `_order_terminal`: that function also relaxes the grant-revocation check in `_verify_order`, so widening it would make a final order with a revoked grant verify again, i.e. fresh authority for a final order (reproduced as the danger by mutant 5 of the new sweep, killed).

## 2. Source-to-operation terminality table (reachable findings at baseline 07e86e44; result after the fix)
| Operation / entry point | Baseline (appended records) | After | R7 basis |
|---|---|---|---|
| `revoke_grant` (issuer or builder) then `settle`, order final by ACCEPT or REUSE | **VIOLATION**: GRANT_REVOKED + ORDER_REVOKED + CLAIM_ABANDONED (4 of 4 combinations) | GRANT_REVOKED only; order and claim unchanged; repeat is a no-op | s3 revocation applies to nonterminal orders; accepted history immutable |
| `revoke_order` direct, ReplicaLifecycle and base ClaimService | **VIOLATION**: ORDER_REVOKED appended | refused `ORDER_TERMINAL_AUDIT_ONLY`, no write | s5 one terminal disposition per order |
| `release` of the BOUND claim, both services | **VIOLATION**: CLAIM_RELEASED appended | refused `ORDER_TERMINAL_FINAL_DISPOSITION` | a RELEASED claim reads as an unsuccessful lineage |
| `release` then `replace_creation` (new order, same subject) | **VIOLATION**: LINEAGE_REPLACED + CLAIM_BOUND, i.e. successful lineage recreated | `replace_creation` refuses `OLD_LINEAGE_SUCCEEDED_REUSE_NOT_RECREATE` whatever the claim row says; the release route is also closed | s3 reuse the existing canonical result, never recreate |
| `dispose(REVIEW_REQUIRED)` for a NEW package of the same admitted attempt | **VIOLATION**: REPORT_DISPOSITION appended | refused `ORDER_TERMINAL_FINAL_DISPOSITION` | s5 no report may revive/prolong a terminal order |
| `record_review` of a pending package after another package became final | **VIOLATION**: REVIEW_DECIDED appended | refused | same |
| `dispose` successor of the pending package after the other package became final | refused `ATTEMPT_ALREADY_HAS_FINAL_EFFECT` (already) | unchanged (still the first refusal) | s5 |
| ordinary `admit_attempt` (new attempt) | fixed in the previous pass | refused; exact replay of the original admission stays idempotent, no write | s5 / s4 replay |
| `lease_admit_attempt` (new attempt) | same path as ordinary | refused before the time-aware port is reached (port never called) | s5, s6 |
| `reject_attempt` | fixed in the previous pass | refused | s5 |
| `authorizes` / `claim_order_snapshot` / `verified_order` | True for a BOUND claim of a non-revoked final order (consume path) | UNCHANGED: not widened; with the issuer or builder grant revoked they stay False / ORDER_REVOKED_BY_GRANT | fail closed; consume stays separate |
| `consume` | allowed on a final order | UNCHANGED (separately governed path); after grant revocation it refuses ORDER_REVOKED_BY_GRANT | see seam 1 |
| `reserve` under a final order | refused only by ORDER_SUBJECT_MISMATCH / SUBJECT_ALREADY_CLAIMED | unchanged: with release closed there is no reachable route to a second claim, so no extra guard (it would be dead code) | s5 |
| Races (CAS interleavings on one journal) | final-vs-revoke, final-vs-reject, final-vs-release | each loser re-reads at the new head and refuses; the reverse order (revoke first, then final) refuses ORDER_REVOKED; tested with a competing service appending inside the loser's append | one owning head |
| Cold restart / projection rebuild | n/a | fresh ReplicaLifecycle and ClaimService on the same journal refuse identically; `settle` writes nothing; `verify_projection` equals replay | one journal |
Immutable accepted dispositions, exact `current_disposition` / `report_readback`, valid non-final correction/review/release/revoke, and an unrelated non-final order under the same issuer (revoked and abandoned as before) are retained and tested.
Behaviour change to note: base `revoke_order` now also refuses an order whose claim is CONSUMED (same rule; no existing test relied on revoking consumed history).

## 3. Source-undefined seams (reported, not guessed)
1. **Consume after a grant revocation on a final order.** The final order's claim stays BOUND (dispose does not consume it). If the issuer or builder grant is later revoked, `_verify_order` correctly fails closed, so the claim can no longer be consumed and stays BOUND. R7 s3 says terminal accepted history stays immutable but does not say whether consume may still complete. Not opened (that would be the broadened-`_order_terminal` trap). Decider: Registry/Spec function with the Manager.
2. **Whether a final disposition should itself consume the claim.** Today dispose and consume are separate and `authorizes` stays True for a BOUND, non-revoked final order. Making them one step is a design change the source does not state.
3. **Audit retention of refused late reports.** R7 s5/s6 say late or invalid-generation output remains audit evidence; this replica has no audit-record kind, so a refused late REVIEW_REQUIRED is returned to the caller unrecorded. The earlier R49 test expectation that a new package's REVIEW_REQUIRED stays allowed was superseded for the audit-only order and is annotated in the test.
4. **QUARANTINED and CLOSED order dispositions** are not modelled (no source-defined creating path in this replica); expiry/supersession fencing beyond grant revocation is unchanged.
5. Exact replay of `dispose`/`record_review` after the grant is revoked refuses at order verification before the replay lookup (unchanged; readback methods still serve the history).

## 4. Verification and limits
New: `tests/trk_stage_a/test_r57_terminal_order_semantics.py` (18 tests) and `tests/trk_stage_a/mutation_sweep_r57_terminal.py` (12 mutants, 0 survivors); the R48 sweep repaired for moved code (22 mutants, 0 survivors). Mutation checks are Coder-derived local checks, not independent validation. No provider, real principal, clock or durable store was exercised (in-memory journal only); CAS races use a test journal that runs a competing service inside the append.

Ten lenses: Software Architecture YES; Distributed Systems YES (CAS races, cold restart, two entry points); Data Lineage YES (lineage reuse-not-recreate, history immutability); Quant Research NA; ML Engineering NA; Market Data NA; Rights/Compliance YES (no source text copied); Governance Currentness YES (R7 scope as selected); Adversarial YES (revival and relabelling routes); Falsification YES (fail-before/pass-after, mutants, controls).
