# TRK-STAGE-A R114 — S0–S3 engineering return (SIM; CODER_AUTHORED_EXECUTION; `qualified` False; Step 2 OPEN)

Authority: CODER FINDING != SALIX DECISION. A merge, a passing test or the §2A delegation clears no gate. Drive untouched (READ-ONLY). No private governing-source text is committed; sources cited by ID only.

## Start (S0)
Start head d3a2d6c5e77131076d2f951864848610ef258e10 (tree f268025c1bb8e7d907ac603ee70c547eb754d4ee), clean, equal to origin. Pins unchanged: `stage_a/tracker/pipeline.py` blob 48327c9c74945f7489ed211a93fd5d82ae36f3d8; `tracker_identity` tree f7a639d7670b177531e48b13bc55ec9ee5769f3b.

## What R114 changed (cause, why tests missed it, old failure, repair, removal control)
| # | defect (brief item) | cause | why R113 tests missed it | repair | new test file | removal control |
|---|---|---|---|---|---|---|
| 1 | `validity()['current']` True while `verify_stored` / gate refuse (S2 action 12) | compared only the recovered package hash | the R113 test cleared the store, never edited the declaration | `_fresh()` runs the same full evidence; `why_not_current` | test_r114_validity | validity: full evidence |
| 2 | `closure_digest` AttributeError on a str closure member (S1) | `.hex()` before validation | tests used only valid closures | validate first, typed `SIM_FEED_FAILED_CLOSURE_MALFORMED_HELD` | test_r114_closure | closure: validated before the digest |
| 3 | resume ran the sibling use / rows / issue / receipt before the settlement hold (item 9) | preflight happened only at `_adopt_finals`, after `r.use` | no test compared images/store/ledger before vs after a held resume | `SettledParent.preflight_stored()` (durable-record existence only) called first in `Feed.resume` and `MlFeed.resume` | test_r114_restart (in-process, real fsync'd `os._exit` cut + fresh interpreter, crash inside settle) | three removals incl. joint |
| 4 | duplicated calendar counted as 12 bars; drained iterator issued () (item 12) | no strict order check; validation consumed the iterator | tests used lists and unique calendars | materialise once; refuse non-strict order under a window | test_r114_package | 3 removals |
| 5 | code fingerprint embedded a nested code address and ignored closure values (item 14) | `repr(co_consts)` and no cells | closure prefix change and fresh process never tried | deterministic `_fp`; independent `verifier_authority` port | test_r114_verifier | 3 removals |
| 6 | two deliveries shared a `delivery_id`; V1 shown as independently verified (item 15) | requested ids not in the identity; V1 args carry no delivery | tests reused one request | ids in identity; delivery-bound port; V1 labelled unbound | test_r114_delivery | 3 removals |
| 7 | partial expected-delivery consumed COMPLETE_VERIFIED (item 11) | `_delivery_problems` compared only supplied keys | tests supplied full or empty expectations | complete typed key set at the strict edge | test_r114_expectation | 2 removals |
| 8 | recall register (v149 07/08, item 16) | ties ignored scope/legacy; half scope widened; unknown evidence read as empty; restore leaked KeyError; empty parents read ENDED; late-ack unscoped | tests never reversed order or restored | scope in tie identity; half scope refused; unknown ≠ ended; typed restore; provenance; scoped late-ack | test_r114_recall | 8 removals |

Dated deliberate edits to earlier tests: `test_r113_v6::test_8` (validity key), `test_r113_ledger::test_6` (V1 label). The R113 records test is rolled to history form (pins from its own preserved receipt; verified against the git objects of 7dce2b06).

## NOT BUILT / OPEN (named, with owner; nothing here is claimed)
- Item 10 durable acceptance time / writer epoch / simultaneous OS-process writers: NOT BUILT. Needs a governed durable acceptance-time source (Owner/Manager decision); never hardcode.
- Item 13 six-native opt-in runtime path (M15 H1 H4 D1 W1 MN1): NOT BUILT; package-level only.
- S1 purpose/origin sealing, publication swap, durable incident/escalation: NOT BUILT.
- Item 12 independent due schedule (holes/extras/boundary/session/corrections): NOT BUILT; FEATURE_LENGTH_ONLY never relabelled.
- Item 14 which independent policy record is authoritative: Manager decision; the port exists.
- Item 16 MR09/MR10/MR13 master and reverse joins, versioned Stream A/B per-recipient history: NOT BUILT.
- Item 17 62-row individual reconciliation (five rows without a test pointer: B24, D3, D12, A07-3, A07-4): NOT DONE.
- Hosted per-node collection/execution evidence: unavailable via existing facilities; quiet totals only.

## Evidence
EXECUTION head `dd64574dbda315ad3bb7e0312fb31cefaf233ed4` (tree `a1f607cc6b8c3d936e506457ae261128c6a13c9e`). Row receipt sha256 `ed90d786cba083bc8145c7654d2ec6b6f780874c74bd5d3cadada7924e2ba2fd` (343 files, 3787 collected, 3786 passed, 1 skipped, 0 failed). Candidate receipt sha256 `c34046667de6ac852f6424c7f77f08175bf67efa455439ffc68a443e269c23db` (303 files, 1773 tests, 0 failures). Guard removal: `tools/evidence/r114_guard_removal.{py,txt}` (25 cases, all ASSERTION_BROKEN, byte restoration verified). DERIVATION_CLASS = CODER_AUTHORED_EXECUTION; METHOD = see the receipts' verify commands; REPRODUCIBLE_BY_MANAGER = YES.

The two R113 records failures seen mid-round (`test_3`, `test_4`) were pins of the R113 candidate receipt against the CURRENT module bytes: the R113 modules legitimately changed in R114. The R113 records test is rolled to its preserved-history form: it now pins the R113 digests as literals, recomputes them from the git objects of the R113 execution commit, and still rejects tampered copies, so the history is not weakened.

## Hosted run on the first R114 push
Run 50223065297 on `a239535c` failed on BOTH jobs with the same single failure (1 failed, 7862 passed, 1 skipped, 605 subtests): `test_r114_verifier::test_3` called a `python3.12` / `python3.13` binary that a hosted runner does not have (FileNotFoundError). Cause: my test assumed both interpreters were installed (true locally). Why local runs missed it: the local machine has both. Repair: only installed interpreters are compared. Both receipts were re-executed on the repaired head.
