# TRK-STAGE-A R119 — consolidated S0–S3 engineering return (SIM; CODER_AUTHORED_EXECUTION; `qualified` False; Step 2 OPEN)

Authority: CODER FINDING != SALIX DECISION. A merge, a passing test or the §2A delegation clears no gate. Drive untouched (READ-ONLY). No private governing-source text is committed; sources cited by ID and range only. Nothing was merged, force-pushed or rewritten; no workflow, dependency pin, migration or live action.

## Start (S0)
Start head `0d7d13fd6fda4fc5a2b11749fbdde29e68332c2e` (tree `a4402d5ef5a238350a6e234d0574fe4d2c05b3f3`), equal to origin (draft PR #413); status clean; `stage_a/tracker/pipeline.py` blob `48327c9c74945f7489ed211a93fd5d82ae36f3d8` and `tracker_identity` tree `f7a639d7670b177531e48b13bc55ec9ee5769f3b` unchanged. #407 scope, #408 and #409 preserved; #411 separate; #412 excluded. The brief's reporting inputs were counted from the brief itself: 67 distinct destination headers, 24 distinct Composer comparison strings, 21 common fields (CODER_AUTHORED_READING).

## Dated amendment to the R118 closeout (R119; the R118 text is kept unchanged)
- R118 line 49 said "one raw run". It was a stitched run of four retries; the R118 removal text is not a single raw run.
- R118 line 27 said four no-credit guards. It was six; each is re-checked individually and jointly (the joint removal still passes, see item 10).
- R118 line 21: the transient ledger allowance still escaped; see item 7.
- The R118 no-regression statement for `issue_order` is withdrawn: the actual claim path accepted 32 conflicting retries (item 2).
- R68 R117 tuple direction: the R68 sections are ASCENDING; §4.1-R119 follows §4.1-R118 and precedes §4.1-R97.

## What R119 changed (cause, why previous tests missed it, exact old failure, repair, removal control)
| # | defect (brief item) | cause | why previous tests missed it | exact old failure (on 0d7d13fd) | repair | new test file | removal control |
|---|---|---|---|---|---|---|---|
| 1 | 32 conflicting retries reached claim consumption (item 2) | `issue_order` fall-through attached a second association without reading the history; the R118 oracle itself required an append | the oracle encoded the defect; no test read the association history at one head | 5 of 6 new tests fail on the old code | `association_state` (NEW / EXACT / CONFLICT) at the append head; CONFLICT -> `REVIEW_REQUIRED` before any mutation; EXACT idempotent | `test_r119_assoc_history` | pair, head guard, legacy fields, unrelated sharing: ASSERTION_BROKEN; pre-read alone REDUNDANT_NO_CREDIT |
| 2 | clock proof not repeated at the commit (item 1) | `verify()` ran at open/mint/accept start, not between mint and `j.append` | damage after the bound mint returned 22 | published0 x fw/ml x remove_created / fence_plus1 committed | `DurableAttemptTime.verify()` immediately before `j.append` | `test_r119_clock_commit` | ASSERTION_BROKEN |
| 3 | ledger transient permission (item 7) | approval re-read per call only; a mid-callback insert/undo was invisible | R118 pinned order, not the approved set | 2 of 4 new tests fail | independent approved snapshot taken before the callback and compared after | `test_r119_ledger_snapshot` | two cases ASSERTION_BROKEN |
| 4 | P4 receipt mismatches accepted (item 5) | `_recheck_receipts` looped only the declared steps | P4 is in the facts table, not the receipts table | version/digest/replacement mismatch not held | P4 observation recheck with cardinality and facts checks | `test_r119_p4_receipt` | ASSERTION_BROKEN |
| 5 | local reporting path absent (item 8) | NOT BUILT in R118 | n/a | n/a | new `stage_a/candidate_s3a/sim_local_reports.py` (MR09, MR10, MR13) | `test_r119_local_reports` | nine cases ASSERTION_BROKEN |
| 6 | worker-level typed identity (item 3) | n/a | n/a | NOT a reproduced defect: passes on 76d12096 and with the identity check disabled | regression control only | `test_r119_worker_identity` | REDUNDANT_NO_CREDIT / STILL_PASSES, labelled |
| 7 | R65 order test on pytest 9.2.0 (item 10) | interleaved outcome depended on pytest's own ordering quirk | pinned on 9.1.1 only | 143 pass interleaved on 9.2.0 | accept exactly the two legal outcomes plus a version-independent control | `test_r65_order_independence` | passes on 9.1.1 and 9.2.0 |

## Item status (claimed / independently testable / partial / NOT BUILT)
- Item 1 PARTIAL. Clock proof at acceptance and at the commit built. Residual: the gap between the last `verify()` and the append. Rendezvous accounting NOT BUILT here (R118 accounting stands).
- Item 2 PARTIAL. 32 conflicting retries now REVIEW before mutation; matrices exercised in part. NOT BUILT as such: the 80 / extra 48 / 40 / 48-label matrices, expiry and unanchored cases, one-journal-head comparison across build_gate, quant_intake_adapter, StrictReturn and the claim, reverse corrected reuse.
- Item 3 PARTIAL. Worker regression control only; after_commit NTH=2/3 variants NOT BUILT.
- Item 4 NOT BUILT (04/13 joint validity, takeover epochs, `R104_PAUSE_AT`, publisher replay, serialisation).
- Item 5 PARTIAL. P4 receipt checks built. NOT BUILT: physical finals/request index, `sub_ids` / `outcome_bind`, Connected v0.38, CLI `expected.json`, exact FW/ML bindings. A P4 absent from the receipts table remains the unchanged legacy path (Manager decision).
- Item 6 NOT BUILT (OPT_IN_SIX_V1).
- Item 7 PARTIAL. The snapshot is opt-in (an approval without `approved_receipts` is the legacy path); making it mandatory is a Manager decision. No production caller of `ConsumerLedger` exists in `stage_a`, so no real-caller join is possible; both-direction checks NOT BUILT.
- Item 8 BUILT for MR09, MR10, MR13 (local only). MR11 / MR12 deferred as instructed. Assumptions flagged: the 55-column variable-history split, the 15-minute UTC grid alignment, the status precedence.
- Item 9 PARTIAL. The 62-row reconcile is regenerated mechanically; D12 carries no code or test pointer and "D12 prime" is undefined in the map (INSUFFICIENT_EVIDENCE); TR-10 `gateway/dependency_resolution.py` is still absent, `resolve_window` lives in `stage_a/gateway/contracts.py` (no pointer fabricated). Missing tests B24 D3 D12 A07-3/4 and missing code B24 D5 D7 D9 D12 D17 D18 A07-3/4 are NOT built. Health event model NOT BUILT.
- Item 10 PARTIAL. See removal controls.

## Removal controls (item 10)
Raw outcomes, survivors and retries are kept in `tools/evidence/r115_guard_removal.txt`. The six no-credit guards removed jointly still PASS (a raw survivor, kept unlabelled): they are covered by guards outside the set. No credit is claimed for them.

## Disagreements and limits raised (not decisions)
- Make `approved_receipts` mandatory? Must P4 always be receipted? Is the 55-column split right? Owner: Manager.
- Item 3 is a regression control, not a reproduced defect; the brief's claim of a worker-level defect is not reproduced.
- The row/candidate receipt runs were bootstrapped: the first execution ran against the stale R118 receipt and failed 1 (row) and 4 (candidate) receipt-consistency tests; a transient bootstrap receipt was built from a 37-test run, and the receipts below come from the second execution against it. The tests check consistency of the on-disk pair, so the final on-disk pair was not itself the pair that was executed.

## Receipts
See the R68 section 4.1-R119 for hashes and heads (EXECUTION, EVIDENCE and FINAL are kept apart; FINAL is reported only in the Coder's return).

## Dated amendment (21 December 2026, R120; the text above is kept unchanged)
- The R119 association-history oracle (view length 1) encoded a defect; R120 asserts 0 (`test_r119_assoc_history` test_3).
- The opt-in ledger snapshot and the legacy "P4 absent completes" path are superseded by the Manager decisions of R120 line 3: see register `### 7.75` and `docs/closeout/TRK-STAGE-A-R120-MIXED-HISTORY-WORKER-SNAPSHOT-CAS-WINDOW-LEDGER-P4-LOCAL-REPORTS.md`.
- The 55-column split stated here was wrong (Manager); R120 uses 14 + 41.
