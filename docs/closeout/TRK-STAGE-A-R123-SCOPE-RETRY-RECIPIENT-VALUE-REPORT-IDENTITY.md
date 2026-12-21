# TRK-STAGE-A R123 — consolidated S0–S3 engineering return (SIM; CODER_AUTHORED_EXECUTION; `qualified` False; Step 2 OPEN)

Authority: CODER FINDING != SALIX DECISION. A merge, a passing test or the §2A delegation clears no gate. Drive untouched (READ-ONLY). No private governing-source text is committed; sources cited by ID and range only. No merge, force push, workflow change, live action, production appointment, data migration, gate change, source adoption or historical rewrite.

## Start (S0)
Origin draft PR #413 head `6ec21ec88760795c81db8f218541729587ef7828` (tree `62c3b3dc7b6ebc01d3fd5b3eb3544fd816ca6ac7`); `stage_a/tracker/pipeline.py` blob `48327c9c74945f7489ed211a93fd5d82ae36f3d8` and `tracker_identity` tree `f7a639d7670b177531e48b13bc55ec9ee5769f3b` re-read and unchanged. Hosted run 50885386958 on that head was in progress at the start. Preview `1f0d68fd`, main `20ef05f7`, #408 `118ebaa1`, #409 `e463037b` were Manager-stated and not independently re-derived (INSUFFICIENT_EVIDENCE).

## Dated amendments (R123; earlier text is kept unchanged)
- The R122 process-wide `_LEGACY_DEPTH` is REPLACED by a context-bound `LegacyScope` object captured by the split time source at construction. The strict acceptor reads only the captured scope; nothing ambient is consulted. Historical split fixtures stay explicitly scoped.
- `AtomicAttemptTime.begin(burned)`: an abandoned candidate is burned for the call; the retry has a strictly later time, hash and key. `verify()` additionally requires the state's `last` to equal the witnessed high water and `generation` to equal the number of MINTED witnesses.
- The R122 recipient store process registry (`_REG`) is REMOVED. `sim_consumer_evidence` uses a durable recipient-owned SQLite store (`RecipientEvidence`, writer) and a read-only `RecipientReader`; the request is frozen BEFORE the delivery; a value is credited only when the owning result carries it.
- `sim_local_reports`: the authorised request carries the whole value identity; `verified_use` binds the delivered Sample value, Status, check, revision and cutoff; strict MR10 binds order, requester and request id.
- R68 section order is ASCENDING: §4.1-R123 follows §4.1-R122 and precedes §4.1-R97; register `### 7.78` precedes `### 7.77`; README pointer `R122 = 7.77` → `R123 = 7.78`.

## What R123 changed (cause, old failure on 6ec21ec8, repair, removal control)
| # | defect | cause | old failure | repair | tests | removal control |
|---|---|---|---|---|---|---|
| 1 | global legacy depth (S1) | one process counter shared by threads, tasks and exceptions | a strict call was accepted while another thread held the scope | `LegacyScope` ContextVar object captured by the source | `test_r123_legacy_scope` (5) | the R122 L3 case, re-anchored to the new guard text |
| 2 | atomic retry (S1) | a failed attempt reused its time | byte-identical rewrite after a confirmed failed CAS | `begin(burned)` + `seen.add(t)` before the commit | `test_r123_atomic_retry` (3) | R123 S1 burned-time and burn-before-commit cases |
| 3 | continuity (S1) | marker `last` and generation were not tied to the witnesses | reset generation or `last` alone 30→31 passed `verify` | `verify()` high-water and generation checks | `test_r123_atomic_continuity` (5) | R123 S1 high-water and generation cases |
| 4 | recipient value and request (L8, S2) | process registry; value not proven from the owning result; request not frozen first | TB74 reproduction: 102→109 (shifts 0,7,0 of H1 last) credited FW 2 and ML 3 | durable recipient store, frozen request, owning-result value proof, actual paired and solo feed hooks | `test_r123_consumer_value` (9), `test_r123_consumer_feeds` (4) | R123 S2 value and side cases |
| 5 | ledger callback (item 11) | the R116 item 12 removal survived | removing the snapshot guard changed nothing | permanent no-callback test and replay | `test_r123_ledger_callback` (2) | retargeted case (removal: test_1 asserts `1 != 0`; the replay test passes in removal because another guard exists, disclosed) |
| 6 | report identity and use (L11/L12, S3) | request carried only parents and formula; proof bound only some keys; MR10 scope lacked requester/request id | Instrument EURUSD with exact broker gold accepted; Sample 109 / Quarantined passed; check 2000 / OLD revision passed | whole identity, delivered Sample/Status, check/revision/cutoff, MR10 requester/request id | `test_r123_local_reports` (5) | R123 S3 cases (6) |
| 7 | six directions (L10) | not re-validated since R120 | n/a | field-by-field matrix on the delivery binding, order/return evidence, and receipt use | `test_r123_handoffs` (4) | covered by the S2/S3 cases |
| 8 | repository hygiene (L13) | a generated 20480-byte SQLite scratch `accept` was tracked at the root | n/a | removed, `.gitignore` `/accept`, workers refuse relative db paths | `test_r123_hygiene` (2) | none (hygiene) |

## NOT BUILT / INSUFFICIENT_EVIDENCE (stated once)
- L5 remainder (`published0` paired/solo on atomic SQLite V6, disputed 22 quarantine, joint 04/13, `R104_PAUSE_AT` through actual feeds, epochs 2/3/4, stale writers, publisher replay, exclusion, withdrawal, durable incidents, Health separation): NOT BUILT.
- L6 remainder (physical finals, request index, `sub_ids`/`outcome_bind`, recording integrity, NTH 2/3, Connected v0.38, CLI `expected.json`, unbound V6, changed context, principal gap): NOT BUILT. The P4 distinction is kept permanent.
- L7 (02a/b, R112 01–12, 56 sequential and three-process histories, 80/48/40 matrices, 8 typed re-encodings): NOT BUILT.
- S3: MR09 A/B demand identities, gold missed drilldown, reverse MR10/13 and the 24 strings: NOT BUILT. The real 4152x55 and 6228x67 BOM exports were not available to the Coder: INSUFFICIENT_EVIDENCE.
- L10: `OPT_IN_SIX_V1` already exists from R116 (default unchanged, no M20, no aggregation); nothing new built. FW and ML return PAYLOAD fields stay UNBOUND; an actual FW use is NOT produced by the SIM path and FW `used` stays withheld.
- L13 remainder: the 62-row semantic reconcile, unknown F01–06/F08–11 fail-closed, the missing B24 D3 D12 A07-3/4 tests, the nine code gaps, the D12 prime TR10 pointers and removal of the circular receipt bootstrap are NOT BUILT. The generated root `accept` provenance command is INSUFFICIENT_EVIDENCE (it matches the DurableObjectStore schema).
- The recipient store and approver are SIM doubles; there is no production approver and none was appointed.
- 04/13, MR09 (local only) and TR-10 remain open.

## Disagreements and judgment calls (raised early, with evidence)
- First-return semantics kept: on an `after_commit` fault the first call returns the landed record and the reopen holds (TB74/R122 behaviour); an extra post-commit verify broke `test_r122_row_acceptance::test_2`.
- A delivery credits one projection (`ONE_ENTRY_CARRIES_ONE_PROJECTION`); a multi-id entry is refused rather than guessed.

## Evidence floor
Every count below is CODER_AUTHORED_EXECUTION of the run named in the R68 §4.1-R123 tuple; not independently derived; REPRODUCIBLE_BY_MANAGER = YES with the commands in that tuple. Seven lenses: MATHEMATICAL, DATA_SCIENCE, SOFTWARE_ARCHITECTURE, ADVERSARIAL, TRADING_MICROSTRUCTURE (NA beyond bar-completion binding in the report identity), GOVERNANCE, FALSIFICATION = YES.

## Receipts (EXECUTION head `bbd39b54bef135980a33f7106583e0f0a4615e37`)
Row receipt: 397 test files, 4065 passed, 1 skipped, 0 failed, sha256 `5adee27eb1b9a2dc2835be7ac1a4be4a1bfdcdb0a4c403b28d59e3e95a511f27`. Candidate receipt: 377 files, 2112 passed, 0 failures, sha256 `9d7455d8afa113d9404d5ece2d9904f3938a09395c906383c3ef03fd07f27663`. Both verify (`[]` and `{"limits": [], "problems": []}`). The circular receipt bootstrap is NOT removed (the receipts come from runs against a transient bootstrap receipt; the on-disk pair is not proof of executed final bytes). Guard-removal full repeat: 223 cases (191 ASSERTION_BROKEN, 12 BASELINE_FAILS, 7 REDUNDANT_NO_CREDIT, 3 STILL_PASSES, 2 CRASH_NOT_AN_ASSERTION, 8 TARGET_NOT_FOUND) kept raw in `tools/evidence/r115_guard_removal.txt`; 15 cases re-anchored and all fail their guard (`tools/evidence/r123_guard_removal_reanchored.txt`); 5 TARGET_NOT_FOUND, the 3 STILL_PASSES and the 2 CRASH cases are NOT repaired. The 12 BASELINE_FAILS were a real regression from this round (a preserved test's fake durable source had no captured scope), found by the repeat and fixed.
