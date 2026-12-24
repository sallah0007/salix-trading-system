# TRK-STAGE-A R124 — consolidated S0–S3 engineering return (SIM; CODER_AUTHORED_EXECUTION; `qualified` False; Step 2 OPEN)

Authority: CODER FINDING != SALIX DECISION. A merge, a passing test or the §2A delegation clears no gate. Drive untouched (READ-ONLY). No private governing-source text is committed. No merge, force push, workflow change, live action, production appointment, grant, migration or archive search. Registry Batch 1 isolated; Batch 2, D-B/C/SPENT held; A07/P12/QC34 open.

## Start (S0)
Origin draft PR #413 head `7d5bff39a64c33af8f2d6dbf9e06b202cda3cf12` was re-read (prefix `7d5bff39`; tree `95e6804ae971be0ff24d01975fe5ed740075f44e`); `stage_a/tracker/pipeline.py` blob `48327c9c74945f7489ed211a93fd5d82ae36f3d8` and `tracker_identity` tree `f7a639d7670b177531e48b13bc55ec9ee5769f3b` unchanged. Preview 1904ea20, the 1304-blob match and the 3.12/3.13 runs are MANAGER_CLAIM (INSUFFICIENT_EVIDENCE here).

## Dated amendments (R124; earlier text is kept unchanged)
- Stream B exploration is Forward Walk only: an ML requester or a non-FW target is refused (`STREAM_B_REQUESTER_NOT_FORWARD_WALK`, `STREAM_B_TARGET_NOT_FORWARD_WALK`). Source-derived R10/R56 pins keep an OWNER/MANAGER requester with an FW origin valid (recorded disagreement with the brief's wording).
- Recipient evidence: the frozen request carries the owning result identity (feature, version, instrument, timeframe); `issue()` happens before dispatch; observations are raw; stages are derived only from the route's own committed leg (`leg_committed` port, also on the saved-DONE replay) with a predecessor hash chain.
- Package: effective-manifest obligations (`manifest=`), per-side isolated `build_by_side`, a request can never shrink obligations, per-id `account_by_id`. The legacy call without a manifest is unchanged (it still lets ML run with nine; documented).
- Reports: `verified_use` needs the typed full destination (Status, Sample value, Route, Dispatch cadence, Selection revision) and an identity/proof carrying route and cadence; one receipt on several checks is `NOT_CURRENT:RECEIPT_REUSED_ACROSS_CHECKS`; ML Stream B and boolean demand times are held.
- R68 order is ASCENDING (§4.1-R124 follows §4.1-R123, precedes §4.1-R97); register `### 7.79` precedes `### 7.78`; README pointer `R123 = 7.78` → `R124 = 7.79`.

## What R124 changed (old failure on 7d5bff39, repair, tests)
| # | defect | old failure | repair | tests |
|---|---|---|---|---|
| 1 | wrong request origin | ML-requested Stream B request CONSUMED | requester/target guard in `request_record` | `test_r124_intent_authority` (8) |
| 2 | consumer evidence MN1_LAST / alias never-sent | MN1 request credited 2 FW / 3 ML by an H1 delivery with the same price; alias observed credited | frozen identity compare, issue-before-dispatch | `test_r124_consumer_binding` (9) |
| 3 | receiver swap / receipt port False | ML kept three stages after a refused route | stages derived from the committed leg | `test_r124_consumer_binding`, `test_r124_replay_commit` (2) |
| 4 | FW nine / ML ten obligations | ML built with nine; request shrank obligations | manifest, per-side build, per-id account | `test_r124_obligations` (9) |
| 5 | paths and opt-in six (L8-L10) | not exercised end to end | both profiles through the real route to cold replay; Tracker↔Composer cold reopen | `test_r124_paths` (6) |
| 6 | report destination identity (S3) | Route/cadence/revision change, or deleting Status and Sample value, still verified; one receipt = current proof for five checks; ML B and boolean demand scheduled | typed full destination, receipt reuse, setting validation | `test_r124_reports` (9); 6 of 8 original tests fail on the old runtime |
| 7 | removal survivors and crashes (L13) | approval recheck, calculation/order/return, `_teq`, UnknownCommit, SIM prefix | assertion tests | `test_r124_approval_order`, `test_r124_assoc_typed`, `test_r124_prefix`, `test_r122_atomic_store` |

## Removal control (L13)
Full harness run, 239 cases on the committed tree, raw: `tools/evidence/r115_guard_removal.txt`: 227 ASSERTION_BROKEN, 8 REDUNDANT_NO_CREDIT, 2 STILL_PASSES (R119 item 10 joint six; R118 item 2 `_teq`), 2 TARGET_NOT_FOUND (R123 S3 Sample value / Status, re-anchored after the run). The five R123 TARGET_NOT_FOUND cases were re-anchored; four now fail by assertion; the joint-six case STILL_PASSES because each of the six is defence in depth: it earns NO credit and is not claimed as protected. `_teq`, R116 item 12 and R119 item 8 survivors were closed by new tests and the re-anchored cases rerun separately (`tools/evidence/r124_guard_removal_reanchored.txt`, all ASSERTION_BROKEN, including the R122 L4 and L3 cases that crashed before). 16 R124 cases: `tools/evidence/r124_guard_removal_subset.txt`. The raw full run was NOT repeated after those test additions: it is one continuous run on a tree that preceded them (stated, not hidden).

## NOT BUILT (no code, no credit)
FW→Tracker use (no SIM source); L5 atomic V6 published0 paired/solo with two cold restarts, joint 04/13, epochs 2/3/4 matrices, durable incidents; L6 P4 finals/request index; L7 56 histories and 80/48/40/8 matrices; MR09 four-path view; the 62-row L13 reconcile with the nine code links and the unknown-key F01–06/F08–11 rejection; receipt circularity not removed; real 4152x55 / 6228x67 samples are MANAGER_CLAIM. Owners: Manager for source/gates; Coder for the code items above. D12 prime and TR-10 stay open.
