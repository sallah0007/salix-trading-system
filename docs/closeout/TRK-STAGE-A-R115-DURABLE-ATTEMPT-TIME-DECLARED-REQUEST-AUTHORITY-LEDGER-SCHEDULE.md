# TRK-STAGE-A R115 — consolidated S0–S3 engineering return (SIM; CODER_AUTHORED_EXECUTION; `qualified` False; Step 2 OPEN)

Authority: CODER FINDING != SALIX DECISION. A merge, a passing test or the §2A delegation clears no gate. Drive untouched (READ-ONLY). No private governing-source text is committed; sources cited by ID only.

## Start (S0)
Start head `eaea5211ed1c07f62f76ae6b82d74271c74f9be8`, equal to origin (draft PR #413). Pins unchanged: `stage_a/tracker/pipeline.py` blob 48327c9c74945f7489ed211a93fd5d82ae36f3d8; `tracker_identity` tree f7a639d7670b177531e48b13bc55ec9ee5769f3b. Protected PRs untouched (main 20ef05f7; #407 d4e845e2; #408 118ebaa1 -> #409 e463037b; #411 a336a0c5; #412 excluded).

## What R115 changed (cause, prior blind spot, exact old failure, repair, removal control)
| # | defect (brief item) | cause | prior blind spot | exact old failure | repair | new test file | removal control |
|---|---|---|---|---|---|---|---|
| 1 | acceptance time was one hard-coded `Time(20)` for every attempt (item 10/1) | no per-CAS-attempt time source | the expectation was read through the same shared `_derive` the publisher uses, so a wrong derivation agreed with itself | cold compose with a second attempt reused 20; expected and delivered agreed on a wrong time | `sim_attempt_time.DurableAttemptTime` (atomic fetch-and-increment, strict fence, never reset), `row_acceptance` mints per attempt; expectation now from the raw `ROW_ACCEPTED` journal record and `stage_a.schema.independent.transition_hash` | test_r115_attempt_time, test_r115_acceptance_race, test_r115_restart | fence, never-reset, malformed, file lock, cold compose FW/ML, oracle hash, oracle exactly-one |
| 2 | registry horizon/interval changed before effects; corrupt stored payload (item 2) | the declared request was never recorded | tests changed the registry only after the parents were issued | changed horizon/interval at published1 COMPLETED_VERIFIED after issuing parents under the new registry; at legFW_done parentML was issued before the refusal | write-once declared record of every leg (`declare`, `_check_declared`), `preflight_stored` retrieves every durable parent with zero writes | test_r115_declared | declared check, retrieve_committed, plus one documented defence-in-depth guard |
| 3 | order authority could change under an existing order (item 3) | `issue_order` keyed on the order only | no test changed issuer / source binding / validity | the second request attached under the changed authority and was idempotent | `ORDER_AUTHORITY_DIFFERS` review, provenance carries the exact authority, claims list only exact-authority entries | test_r115_authority | authority comparison, provenance filter |
| 4 | ConsumerLedger upgrade, dispatch, grants, delivery binding (item 4) | a V1-only export could be replayed with any delivery verifier; ids and grants were free strings | replay never changed the verifier | V1-only export replayed with an always-True verifier: basis `INDEPENDENTLY_VERIFIED:V1` for acknowledged/received/used, seal unchanged | delivery verifier id/version required and sealed, approval port, canonical ids and grants, delivery binding digest recorded and recomputed | test_r115_ledger | 10 cases |
| 5 | coverage window trusted the stream calendar (item 5) | window checked against the stream's own closes | no test deleted or shifted a close in a calendar | six histories (delete/shift x D1/W1/MN1) issued with one digest | `due_schedule` independent of the stream; basis recorded; window content in the package identity | test_r115_schedule | schedule compared, window in identity |
| 6 | verifier interpreter test silently dropped failing interpreters; 62-row reconcile (item 6) | test collected only successes | exit 9 beside a good alias was invisible | `test_r114_verifier::test_3` passed with a failing interpreter | `r115_interp.judge`; `tools/r115_row_reconcile.py` | test_r115_verifier, test_r115_rows | every exit judged, stability, cross-version, broken pointer |

Dated deliberate edits to earlier tests: `test_r114_delivery` (helper passes a delivery verifier id and version), `test_r114_verifier::test_3` (uses `r115_interp`). Rollover: the R114 records test is rolled to preserved-history form.

## Disagreements and limits raised (not decisions)
- A record-based time source is not an appointed production clock; production acceptance-time source stays UNAPPOINTED.
- Three guards are STILL_PASSES by design (defence in depth, reported honestly): lost-ack reread in `find_attempt`, stale writer refused before the append (the journal fences itself), the write-once comparison on declare (the earlier check already catches it).
- "Mutating list D1 -> D2" could not be reproduced as a defect; test_9 proves no movement.
- "Default three" intervals and opt-in native six through storage/reopen/report are undefined in the readable repo (checklist v160 is Drive; READ-ONLY, not opened).
- R114's cross-interpreter check can only compare installed interpreters; a hosted runner with one Python is covered by the pure judge tests.

## 62-row individual reconciliation (item 6)
Derived by `tools/r115_row_reconcile.py` (CODER_AUTHORED_EXECUTION) over `docs/closeout/TRK-STAGE-A-R57-TRACKER-CLOSURE-MAP.csv` and `git ls-files`: CODE_AND_TESTS 52, CODE_WITH_TEXT_SCAN_TESTS 1 (D3), NO_CODE_NO_TEST 4 (B24, D12, A07-3, A07-4), NO_CODE_TESTS_ONLY 5 (D5, D7, D9, D17, D18), BROKEN_POINTER 0. Only unresolved symbol file: TR-10 `gateway/dependency_resolution.py` (logic lives in `gateway/contracts.py` `resolve_window`). Per-row table (generated):

| row | disposition | code | tests | scanned tests (text scan) | holds | unresolved symbol files | finish-trace | candidate subparts |
|---|---|---|---|---|---|---|---|---|
| B01 | CODE_AND_TESTS | 12 | 47 | 0 | S | - | BLOCKED_EXTERNAL | CANDIDATE_ONLY |
| B02 | CODE_AND_TESTS | 2 | 15 | 0 | S | - | VERIFIED_AT_SCOPE | YES |
| B03 | CODE_AND_TESTS | 4 | 35 | 0 | S | - | VERIFIED_AT_SCOPE | YES |
| B04 | CODE_AND_TESTS | 3 | 25 | 0 | S | - | FIXED_THIS_PASS | YES |
| B05 | CODE_AND_TESTS | 2 | 2 | 0 | - | - | MANAGER_OR_OWNER_ACT | CANDIDATE_ONLY |
| B06 | CODE_AND_TESTS | 2 | 19 | 0 | S | - | BLOCKED_EXTERNAL | CANDIDATE_ONLY |
| B07 | CODE_AND_TESTS | 1 | 6 | 0 | S | - | VERIFIED_AT_SCOPE | YES |
| B08 | CODE_AND_TESTS | 1 | 2 | 0 | S | - | FIXED_THIS_PASS | YES |
| B09 | CODE_AND_TESTS | 2 | 2 | 0 | S | - | BLOCKED_EXTERNAL | CANDIDATE_ONLY |
| B10 | CODE_AND_TESTS | 1 | 3 | 0 | S | - | VERIFIED_AT_SCOPE | YES |
| B11 | CODE_AND_TESTS | 4 | 46 | 0 | S | - | BLOCKED_EXTERNAL | CANDIDATE_ONLY |
| B12 | CODE_AND_TESTS | 3 | 42 | 0 | S | - | BLOCKED_EXTERNAL | CANDIDATE_ONLY |
| B13 | CODE_AND_TESTS | 7 | 57 | 0 | S | - | VERIFIED_AT_SCOPE | YES |
| B14 | CODE_AND_TESTS | 20 | 124 | 0 | SO | - | VERIFIED_AT_SCOPE | YES |
| B15 | CODE_AND_TESTS | 2 | 48 | 0 | S | - | BLOCKED_EXTERNAL | CANDIDATE_ONLY |
| B16 | CODE_AND_TESTS | 2 | 63 | 0 | S | - | SOURCE_DEFERRED_DECISION_REQUIRED | CANDIDATE_ONLY |
| B17 | CODE_AND_TESTS | 1 | 4 | 0 | M | - | MANAGER_OR_OWNER_ACT | CANDIDATE_ONLY |
| B18 | CODE_AND_TESTS | 3 | 37 | 0 | O | - | BLOCKED_EXTERNAL | CANDIDATE_ONLY |
| B19 | CODE_AND_TESTS | 2 | 5 | 0 | O | - | BLOCKED_EXTERNAL | CANDIDATE_ONLY |
| B20 | CODE_AND_TESTS | 2 | 8 | 0 | O | - | BLOCKED_EXTERNAL | CANDIDATE_ONLY |
| B21 | CODE_AND_TESTS | 12 | 65 | 0 | SO | - | VERIFIED_AT_SCOPE | YES |
| B22 | CODE_AND_TESTS | 1 | 2 | 0 | W | - | MANAGER_OR_OWNER_ACT | CANDIDATE_ONLY |
| B23 | CODE_AND_TESTS | 4 | 48 | 0 | SOW | - | OPEN_SEMANTIC_GAPS_PORTS_ONLY | PORTS_ONLY |
| B24 | NO_CODE_NO_TEST | 0 | 0 | 0 | M | - | MANAGER_OR_OWNER_ACT | NONE |
| D1 | CODE_AND_TESTS | 1 | 24 | 0 | MW | - | MANAGER_OR_OWNER_ACT | CANDIDATE_ONLY |
| D2 | CODE_AND_TESTS | 1 | 18 | 0 | W | - | MANAGER_OR_OWNER_ACT | CANDIDATE_ONLY |
| D3 | CODE_WITH_TEXT_SCAN_TESTS | 1 | 0 | 7 | S | - | BLOCKED_EXTERNAL | CANDIDATE_ONLY |
| D4 | CODE_AND_TESTS | 3 | 3 | 0 | M | - | MANAGER_OR_OWNER_ACT | CANDIDATE_ONLY |
| D5 | NO_CODE_TESTS_ONLY | 0 | 24 | 0 | O | - | BLOCKED_EXTERNAL | CANDIDATE_ONLY |
| D6 | CODE_AND_TESTS | 2 | 8 | 0 | S | - | BLOCKED_EXTERNAL | CANDIDATE_ONLY |
| D7 | NO_CODE_TESTS_ONLY | 0 | 5 | 0 | M | - | MANAGER_OR_OWNER_ACT | NONE |
| D8 | CODE_AND_TESTS | 2 | 6 | 0 | S | - | FIXED_THIS_PASS | YES |
| D9 | NO_CODE_TESTS_ONLY | 0 | 2 | 0 | - | - | MANAGER_OR_OWNER_ACT | CANDIDATE_ONLY |
| D10 | CODE_AND_TESTS | 3 | 28 | 0 | SO | - | OPEN_SEMANTIC_GAPS_PORTS_ONLY | PORTS_ONLY |
| D11 | CODE_AND_TESTS | 1 | 26 | 0 | S | - | VERIFIED_AT_SCOPE | YES |
| D12 | NO_CODE_NO_TEST | 0 | 0 | 0 | - | - | VERIFIED_AT_SCOPE | UNPOINTED |
| D12' | CODE_AND_TESTS | 1 | 3 | 0 | SO | - | VERIFIED_AT_SCOPE | YES |
| D13 | CODE_AND_TESTS | 1 | 10 | 0 | S | - | BLOCKED_EXTERNAL | CANDIDATE_ONLY |
| D14 | CODE_AND_TESTS | 2 | 11 | 0 | - | - | VERIFIED_AT_SCOPE | YES |
| D15 | CODE_AND_TESTS | 1 | 12 | 0 | M | - | VERIFIED_AT_SCOPE | YES |
| D16 | CODE_AND_TESTS | 1 | 13 | 0 | OMW | - | FIXED_THIS_PASS | YES |
| D17 | NO_CODE_TESTS_ONLY | 0 | 5 | 0 | M | - | MANAGER_OR_OWNER_ACT | NONE |
| D18 | NO_CODE_TESTS_ONLY | 0 | 31 | 0 | S | - | BLOCKED_EXTERNAL | NONE |
| A07-1 | CODE_AND_TESTS | 1 | 1 | 0 | M | - | MANAGER_OR_OWNER_ACT | CANDIDATE_ONLY |
| A07-2 | CODE_AND_TESTS | 3 | 1 | 0 | M | - | MANAGER_OR_OWNER_ACT | CANDIDATE_ONLY |
| A07-3 | NO_CODE_NO_TEST | 0 | 0 | 0 | O | - | BLOCKED_EXTERNAL | NONE |
| A07-4 | NO_CODE_NO_TEST | 0 | 0 | 0 | M | - | MANAGER_OR_OWNER_ACT | NONE |
| TR-01 | CODE_AND_TESTS | 13 | 3 | 0 | S | - | BLOCKED_EXTERNAL | CANDIDATE_ONLY |
| TR-02 | CODE_AND_TESTS | 1 | 6 | 0 | MW | - | MANAGER_OR_OWNER_ACT | CANDIDATE_ONLY |
| TR-03 | CODE_AND_TESTS | 1 | 7 | 0 | S | - | BLOCKED_EXTERNAL | CANDIDATE_ONLY |
| TR-04 | CODE_AND_TESTS | 4 | 7 | 0 | S | - | BLOCKED_EXTERNAL | CANDIDATE_ONLY |
| TR-05 | CODE_AND_TESTS | 4 | 7 | 0 | M | - | MANAGER_OR_OWNER_ACT | CANDIDATE_ONLY |
| TR-06 | CODE_AND_TESTS | 2 | 4 | 0 | S | - | FIXED_THIS_PASS | YES |
| TR-07 | CODE_AND_TESTS | 2 | 34 | 0 | W | - | VERIFIED_AT_SCOPE | YES |
| TR-08 | CODE_AND_TESTS | 11 | 33 | 0 | S | - | BLOCKED_EXTERNAL | CANDIDATE_ONLY |
| TR-09 | CODE_AND_TESTS | 5 | 11 | 0 | M | - | MANAGER_OR_OWNER_ACT | CANDIDATE_ONLY |
| TR-10 | CODE_AND_TESTS | 2 | 9 | 0 | - | gateway/dependency_resolution.py=>NO_TRACKED_FILE | VERIFIED_AT_SCOPE | YES |
| TR-11 | CODE_AND_TESTS | 18 | 41 | 0 | O | - | BLOCKED_EXTERNAL | CANDIDATE_ONLY |
| TR-12 | CODE_AND_TESTS | 1 | 10 | 0 | S | - | VERIFIED_AT_SCOPE | YES |
| TR-13 | CODE_AND_TESTS | 10 | 37 | 0 | S | - | VERIFIED_AT_SCOPE | YES |
| TR-14 | CODE_AND_TESTS | 5 | 34 | 0 | SW | - | OPEN_SEMANTIC_GAPS_PORTS_ONLY | PORTS_ONLY |
| TR-15 | CODE_AND_TESTS | 1 | 31 | 0 | - | - | VERIFIED_AT_SCOPE | YES |


## NOT BUILT / OPEN (named, with owner; nothing here is claimed)
- Item 5 remainder: opt-in native six intervals through storage/reopen/report preserving the default three (no M20, no aggregation); publication swap/withdrawal; Health 04/13 incidents and escalation; 12/14/30-33; MR09-13 Stream A/B; Tracker and Composer to Master first; scope missed/filter/export by instrument/timeframe/recipient; history/gaps separate from Health; FW/ML reports later. Owner: Manager for source decisions; Coder builds on commission-free delegation once the open decisions are named.
- Item 10 production: appointed acceptance-time source (Owner/Manager).
- Hosted per-node evidence: quiet totals only.

## Evidence
EXECUTION head `a20a62cba5144e4dfe581598c770317a5821daa9` (tree `7dc005f366ace598f5ba38cc45961bd823dbd778`). Row receipt sha256 `33eaa3411901e8fadc9953fe000e5fa5df5a0d96acb56ab70ae445df771b0200` (352 files, 3844 collected, 3843 passed, 1 skipped, 0 failed). Candidate receipt sha256 `e90f2b8eafd8fec54e784db346daedd87cbd275645d37b3dc6d2d03cdc046e1e` (318 files, 1830 tests, 0 failures). Guard removal: `tools/evidence/r115_guard_removal.{py,txt}` (56 cases: 53 ASSERTION_BROKEN, 3 STILL_PASSES documented, 0 crashes, byte restoration verified). DERIVATION_CLASS = CODER_AUTHORED_EXECUTION; METHOD = the receipts' verify commands; REPRODUCIBLE_BY_MANAGER = YES.
