# TRK-STAGE-A R116 — consolidated S0–S3 engineering return (SIM; CODER_AUTHORED_EXECUTION; `qualified` False; Step 2 OPEN)

Authority: CODER FINDING != SALIX DECISION. A merge, a passing test or the §2A delegation clears no gate. Drive untouched (READ-ONLY). No private governing-source text is committed; sources cited by ID only.

## Start (S0)
Start head `8459f76b189d5c9b81b37e7037317a8e5f26c3a7` (tree `7ee3f057075bb228b5ad2c7be7458c38c711f0f2`), equal to origin (draft PR #413). Pins unchanged: `stage_a/tracker/pipeline.py` blob 48327c9c74945f7489ed211a93fd5d82ae36f3d8; `tracker_identity` tree f7a639d7670b177531e48b13bc55ec9ee5769f3b. Protected PRs untouched (main 20ef05f7; #407 bounded; #408 118ebaa1 -> #409 e463037b; #411 a336a0c5; #412 excluded). No merge, close, force push, migration, workflow, gate or governing-file change.

## What R116 changed (cause, prior blind spot, exact old failure, repair, removal control)
| # | defect (brief item) | cause | prior blind spot | exact old failure (on 8459f76b) | repair | new test file | removal control |
|---|---|---|---|---|---|---|---|
| 1 | durable clock was a bare store (item 10/02/12) | the time source kept one record with no independent witness, no floor, a shipped in-memory default | tests damaged nothing: they restarted with the same store | deleting / emptying / resetting `time.json` completed COMPLETE_VERIFIED with times [21,21] (clean [21,22]); a string state raised TypeError; in-process reopen used an in-memory `Time` | `DurableAttemptTime` with a write-once witness, binding, strict typing, chain floor and journal high-water; the shipped default is NO source; strict V6 requires a durable one | test_r116_time_source, test_r116_removals | R116 time cases |
| 2 | three surviving removals not distinguishable (item 8) | lost-ack, epoch guards and declare-compare were all defended twice | each guard's removal still passed | STILL_PASSES for the three | separate-cause tests (lost ack with mints [301,302,303], epoch takeover before / during mint, declare race) | test_r116_removals | R116 removal cases |
| 3 | restart population not validated before effects (item 9) | outcome-bind and sub-id membership were read, never compared with the exact declared population | tests removed whole records, never edited one entry | foreign / duplicated / wrong-pair bind entries and swapped sub ids resumed; a deleted declaration was recreated | `_bind_population`, `_check_membership_map`, `validate_stored` (zero effect), declaration-loss hold | test_r116_population | R116 item 9 cases |
| 4 | delivery expectation compared loosely (item 10) | `getattr(o, f) != v` and encoded tuple `!=` | every expectation came from a clean world of identical types | `step_index=True` for 0 / `available_asof=21.0` for 21 passed | typed recursive `_typed_same` on both sides | test_r116_route_typed | R116 item 10 cases |
| 5 | purpose mutation coverage (item 10) | one field pinned | only PURPOSE_STATEMENT mutated | (not a defect: guard held) | every bound request field + admission copy, with an unguarded negative control | test_r116_purpose | strict-return copy guard |
| 6 | ledger replay / approval / typing (item 12) | shortened entries skipped the delivery comparison; verifier approved only at replay; loose `==`; fingerprint recomputed at export | tests replayed only ledger-produced entries | `e[:6]` / `e[:6]+(None,)` replay INDEPENDENTLY_VERIFIED and re-export changed; ALWAYS verifier accepted unapproved; float cutoff accepted | `_exact`, exact entry shape, mandatory recorded digest, approval at construction and before each verification, fingerprint fixed at construction, export equals live state, claimed vs verified counts | test_r116_ledger | R116 item 12 cases |
| 7 | independent due history optional on the six (item 13) | schedule only checked when supplied | absence itself never held | six-stream build with no schedule passed a deleted bar + calendar entry | `profile`: DEFAULT_THREE_V1 (M15 H1 H4 exactly) and OPT_IN_SIX_V1 (six, due schedule + window mandatory) | test_r116_profiles | R116 item 13 cases |

Dated deliberate edits to earlier tests: `test_r114_delivery` (verifier state moved from mutating closures to module scope; approval passed at construction), `test_r115_ledger` helper (approval at construction), `r112_settlement_fixture`, `r114_restart_child`, `r115_proc`, `r115_restart_child`, `test_r115_attempt_time`, `test_r115_acceptance_race`, `test_r115_declared` (durable source + witness), `test_r114_records` (stale label).

## Disagreements and limits raised (not decisions)
- A file/record time source with a witness is still not an appointed production clock; production acceptance-time source stays UNAPPOINTED.
- KNOWN LIMIT: a wrong delivered / outcome-bind VALUE (right population, wrong hash) is held only AFTER children are re-admitted; child outcomes are unreadable before effects. About 6 of the 18 brief cases remain post-effect holds. Needs effect-free child re-resolution.
- The ledger fingerprint covers code and plain closure values only; an approving authority is still a supplied callable, not an appointed record.
- `profile=None` keeps the legacy unlabelled six (named, not a pass); wiring the profiles through Feed / storage / reopen / report is NOT BUILT.
- Strict equality in the route compares list vs tuple as different; a producer that returns lists for tuples now holds (fail closed).

## NOT BUILT / INSUFFICIENT_EVIDENCE (owners)
- Item 11 (packages 3+5, 04/13: joint approval+Health validity, incident ownership/escalation, publication swap/rollback exclusion, recording/retention table): NOT BUILT. Owner: Manager (definitions). 
- Item 14 (MR09 Tracker join, MR10 Composer join, read-only MR13 interface, drill/filter/CSV, history vs Health): NOT BUILT; the governing MR definitions were not resolvable as a single readable Drive source (search returned only large manifests). INSUFFICIENT_EVIDENCE. 18 recall controls preserved untouched.
- Item 15 TR-10: `gateway/dependency_resolution.py` does not exist in the repository; `resolve_window` is a method in `stage_a/gateway/contracts.py`. Mapping left UNRESOLVED.
- R65 pytest 9.1.1 vs 9.2.0 order control: NOT RUN (single installed pytest).

## Receipts
Execution head (row AND candidate receipts executed at): `07dbc6177185dd0c186e0e40786935fb120fbc92` (tree `41c97958835d91be083181db35d5189fd0b34184`). DERIVATION_CLASS CODER_AUTHORED_EXECUTION; REPRODUCIBLE_BY_MANAGER YES.
- Row receipt `tools/r57_row_receipts_13dec.json` sha256 `8a126b7af334cc30b202e77edb595d1f6d106c24826795c574ee182b6de7e01c`: 359 files, 3894 passed, 1 skipped (R06 real originals), 0 failed. The R115 row triplet is preserved as `tools/evidence/r115_row_receipt_historical.*` (json sha256 `33eaa3411901e8fadc9953fe000e5fa5df5a0d96acb56ab70ae445df771b0200`).
- Candidate receipt `tools/evidence/r116_candidate_receipt.json` sha256 `9193658995ddb8eb98457473352c7fc5a5ceff9bb0d9436c2d2af7221d2a0bfa`: 327 covered files, 1881 tests, 0 failures. The two counts are never added.
- First row run on the earlier head (41b23a87) found 10 FAILED older resume-cut tests (r86/r87/r88/r95/r107/r108). Cause: my new continuity check opened journals through `journal()` (which bumps the epoch, a write during open) and the journal high-water refusal applied to legacy in-process counters that restart by construction. Fix: read-only reader; the refusal applies to durable sources only (legacy counter = named gap). Prior blind spot: my targeted regression covered r112-r116 only. Both runs above are on the fixed head.
- Removal controls: see `tools/evidence/r115_guard_removal.txt` (one raw run on the final files).
