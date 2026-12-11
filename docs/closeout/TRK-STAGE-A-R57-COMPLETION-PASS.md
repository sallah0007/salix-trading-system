# R57 full unblocked Tracker Step 2 completion pass: WS1 sweep, WS3 re-walk, WS4 reconciliation

Coder findings and Coder-derived evidence only. Nothing here clears a gate, accepts Step 1/Step 2, awards a qualifier, appoints a principal or merges. The isolated Stage A replica scope and the selected-R7 conditional-design status are unchanged (A07 OPEN, P12 UNSATISFIED, 100 qualifiers unawarded, QC34/Stage A HOLD).

```
DERIVATION_CLASS        = INDEPENDENTLY_DERIVED (reproduced by probe scripts and tests in this checkout); mutation results are CODER-DERIVED local checks, not independent validation
EXACT_INPUTS            = base head b8b2c0eae9e4c6697c499ea305cdb3b3c05c7fae; R7 17s4MY6_7gPX4KmTqdDqLq4zkFEPYTYPi s2-s5/s7/s9; A01 packet F4 (R4 G1-G3) / F5 (R5 D1-D3) as in the decision packet
METHOD                  = every public operation of ClaimService and ReplicaLifecycle probed for each applicable R7 invariant (journal record kinds appended per call); refusals must write nothing; fixes are
                          guards derived from named R7 clauses; each guard has a test that fails without it and a mutant the tests kill
REPRODUCIBLE_BY_MANAGER = YES: python3 -m pytest -q -p no:cacheprovider tests/trk_stage_a/test_r57_ws1_lifecycle_sweep.py; python3 tests/trk_stage_a/mutation_sweep_r57_ws1.py
```

## WS1 - invariant x operation sweep (isolated replica, both service entry points)
| R7 invariant | Operations checked | Result |
|---|---|---|
| s2 sole HEAD writer / CAS | every write path goes through `_commit`; race tests from Segments C-E | HOLDS (no change) |
| s2 conflicting reuse of an identity refuses | admit (same build id, other binding or grant), grant role, report id/hash, order id, request/subject | report id and hash were reusable ACROSS packages: FIXED (W4). Exact replay without an operation envelope is inconsistent (see D-G): OPEN CHOICE |
| s3 review pauses admission/acceptance | dispose (final on another package), consume (base and lifecycle service), admission | enforced only for admission (a live attempt blocks it): FIXED for acceptance (W1). Rejecting the attempt ends the pause so a corrective attempt is not deadlocked (not a defect; withdrawn) |
| s3 revocation applies to NONTERMINAL orders; reservations fenced | revoke_order, revoke_grant + settle, reject_attempt, attempt readback | a cleanly CLOSED order could be relabelled REVOKED (W6); a fenced reservation could be rewritten to REJECTED and read ADMITTED (W3): FIXED |
| s3 creation lineage permanent; replacement is a new order + parent link | replace_creation (live, released, consumed, final) | HOLDS (Segment D tests) |
| s4 package bound to order/claim/creation/grant/generation | dispose, record_review | the package's own order/claim/creation references were never verified against the admitted attempt: FIXED (W5) |
| s5 final accept/reuse unique; terminal order audit-only; no report-only revival | dispose, record_review, reject_attempt, admission, release, revoke | HOLDS (Segment D); review of a CLOSED claim could still be recorded (W2): FIXED |
| s5 old-report readback immutable; current disposition via chain | report_readback, current_disposition | HOLDS |
| R5 stale-view rule: derived views may never authorize | `_verify_order` (grant revocation derived from HEAD), `attempt_effective_state` (new, derived) | HOLDS; the consumption/`authorizes` seam is a decision (decision packet) |
| s6 strict Branch A | lease_admit_attempt | fail-closed without a qualified port (unchanged; BLOCKED_EXTERNAL) |

Defects reproduced at the pre-pass head with `/tmp/probe_sweep.py` and `/tmp/probe_replay.py` (each printed the journal record kinds appended), then fixed together:
- **W1** a final disposition on another package and `consume` were allowed while an admitted attempt held an undecided REVIEW_REQUIRED (R7 s3; G3 REVIEW_PENDING row). Now `ORDER_REVIEW_PENDING`, no write.
- **W2** `record_review` was accepted after the claim was released. Now `CLAIM_NOT_BOUND` (R7 s5).
- **W3** `reject_attempt` appended ATTEMPT_REJECTED after release, revoke_order, grant revocation or a final; `attempt()` read ADMITTED for a fenced reservation. Now refused; `attempt_effective_state()` reads FENCED (the journaled `attempt()` row is unchanged).
- **W4** a report id or hash could be reused for a different package. Now `REPORT_ID_REBOUND_TO_DIFFERENT_BYTES` / `REPORT_HASH_REUSED` across packages (exact replay inside the owning package stays idempotent).
- **W5** `dispose`/`record_review` now take the package's own `order_id`, `claim_id`, `creation_request_id` (required keywords) and refuse `ATTEMPT_BINDING_MISMATCH` unless they equal the admitted attempt's (R7 s4). No non-test caller exists, so no production caller changed.
- **W6** `revoke_order` and the settle revoke step relabelled a cleanly CLOSED order (claim RELEASED, none BOUND) as REVOKED. Now `ORDER_TERMINAL_CLOSED`; a fresh claim on the same order makes it nonterminal again.
- **W7** (neighbouring caller of W6) `composer/build_gate.accept_build_start` accepted an order that was ACCEPTED or CLOSED, because `verified_order` passes for them by design and the accidental W6 relabel was the only thing fencing the closed case. New read-only `ClaimService.order_lifecycle_state` (ACCEPTED/REVOKED/CLOSED/OPEN); the gate requires OPEN and fails closed if the authority cannot say. `verified_order` is unchanged (accepted history stays readable).

Controls kept: replay and readback, non-final correction/review/release/revoke, unrelated orders, the pipeline consume path, fresh claim after clean close.

## WS3 - re-walk of the current remaining-work map (62 rows) and the boundaries
Result: no further independent, already-authorised implementation remains. Ledger by disposition (generated in the finish trace): BLOCKED_EXTERNAL rows need a source-owner or provider input (A02/Spec, ADD-4, Composer/Spec D6, Health, Platform, Registry, Research, provider, A07-3); OPEN_SEMANTIC_GAPS_PORTS_ONLY rows (D10, B23, TR-14) need the ML function's s28.D encoding, the MISSED/QUARANTINED taxonomy, a durable terminal store provider, schedule and fence source - their ports are already built with synthetic doubles and nothing is invoked by a governed caller; MANAGER_OR_OWNER_ACT rows are acts; VERIFIED_AT_SCOPE/FIXED_THIS_PASS rows that name a supplied slot are not fully closed. Health candidate (D17-O3) remains a drafting direction with its own unresolved inputs U1-U6. No automatic consumer wiring or activation was added.

## WS4 - consolidated Manager/Owner choices (each also in the packet or the earlier maps)
| Choice | Options | Recommendation (non-binding) | Downstream | Acceptance criteria |
|---|---|---|---|---|
| D-A..D-F final disposition / consumption / `authorizes` / read authentication / audit custody | see the decision packet | (i) for D-A on the text; none for D-B/F (inputs missing) | decision packet s4 | decision packet s4 |
| D-G operation envelope: exact replay of release/consume/issue_order | return the recorded result like reserve/revoke_grant, or keep refusing | none adopted: R7 s2 binds replay to a unique operation id and R2's envelope is not modelled | consume's refusal on replay is currently relied on by the pipeline witness check | tests for replay per operation once the envelope is defined |
| Source/Owner items unchanged | A07, P12, QC34, principals, providers, clock, lease branch, Health inputs U1-U6, Annex byte layouts | - | - | - |

## Evidence kept separate
- **Coder-derived (local)**: full suite 4208 passed, 1 skipped, 70 subtests at the final code head (local, 236 s); focused WS1 tests (26); mutation sweeps r48 22/22, terminal 12/12, rejection-evidence 19/19, WS1 30/30 killed; probe scripts under /tmp (not committed).
- **Hosted**: the PR's GitHub Actions run at the pushed head (recorded in the PR body once complete).
- **Independent**: none for this pass.
- Fail-before: against the previous lifecycle/claims source (with a shim for the new keyword arguments and readback) 12 of the first 16 WS1 tests fail; 7 of those fail partly because the readback did not exist, so the purely behavioural fails are the review-pause, review-after-release, report-identity and package-relation cases. The closed-order relabel and gate cases were reproduced by probe (`['GRANT_REVOKED','ORDER_REVOKED']` after a clean close) rather than by the old-source test run.

## Ten lenses and evidence floor
Software Architecture YES; Distributed Systems YES (CAS, derived views, replay); Data Lineage YES (report/package/attempt/claim/order binding); Quant Research NA (no research claim made); ML Engineering NA (shadow rows re-read only); Market Data NA; Rights/Compliance YES (principals and audit custody remain external); Governance Currentness YES (R7 conditional status, G3/R5 reached only through R7 s3/s9); Adversarial YES (stale-view authorization, relabelling, replay, cross-package identity reuse); Falsification YES (every guard has a failing-before test or probe and a mutant).
