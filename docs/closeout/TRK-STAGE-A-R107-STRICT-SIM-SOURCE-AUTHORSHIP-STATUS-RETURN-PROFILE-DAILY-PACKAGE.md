# TRK-STAGE-A R107 — Tracker Step 2 SIM: one source reader, winner/observer authorship, guarded status return, owned snapshot, final-row and source-facts checks, strict connected profile, six-stream daily package

Coder finding, decides nothing (CODER FINDING != SALIX DECISION; NO_STEP_AUTO_AUTHORIZES_THE_NEXT). SIMULATION / candidate material only; `qualified` stays False; labels SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; no readiness claim. A merge, a passing test or the delegation clears no gate. No private governing text is committed; sources are cited by ID only. Base: R106 head `2cf15923fcd1776c8b4e34bd337813506334233c` (tree `5ce9554a0fc9a5976a766d4e198e8193c4a005bc`). `stage_a/tracker/pipeline.py` blob `48327c9c74945f7489ed211a93fd5d82ae36f3d8` and `tracker_identity` tree `f7a639d7670b177531e48b13bc55ec9ee5769f3b` are untouched. Per-test baseline vs after: `tools/evidence/r107_repro_before_after.txt` (MISSING_API/IMPORT is kept apart from ASSERTION_FAIL).

## Items (status is the Coder's finding, not a closure)

| # | Item | Status | Repair / evidence |
|---|---|---|---|
| 01 | symmetric intent matching (origin removed / added, FW and ML) | DONE (strict path) | `order_authority.intent_matches` (same key set, canonical bytes) used by `intent_check` and `issue_order`; `test_r107_intake` Symmetry (4) |
| 02a | duty callback mutating the live package | DONE for the duty hook only | `StrictReturn` wraps `pipeline._duty_source` (deep copies, digest check, replaced-callback and changed-package holds, restore in `finally`); refuses the RETURN, not a transaction; `test_r107_status_return` DutyCallback (3) |
| 02b | mid-issue mutation splitting constraints from intent | DONE | owned validated snapshot (deepcopy + canonical bytes) taken first in `issue_order`; `ORDER_AUTHORITY_INPUT_NOT_SNAPSHOTTABLE`; Snapshot (2) |
| 02/03 | winner vs observer; invented winner | DONE (SIM topology) | `append_status` bound to the call returns WON / OBSERVED; per-thread authorship; strict never invents a winner (missing / raising port = INDETERMINATE); Barrier before `put_if_match` gives one winner and one observer; spawned-process epoch takeover. LIMIT: single-writer epoch fencing; two simultaneous cross-process writers are unsupported |
| 04/13 | unified protected decision instant, escalation ownership, shared seal/withdrawal | NOT STARTED (OPEN) | owner: Manager decision on the escalation-ownership question; the R103-R105 joint snapshot is preserved unchanged |
| 05/06 | one SIM_PAYLOAD_V0 reader; tag opaque; changed P2 at every cut | DONE | `A.PAYLOAD_RE` / `parse_payload`; admitted observation verified fresh, on resume and for adopted prefixes; correct body with an opposite tag completes; 1106 and 1107.25 preserved; at `published1` the typed hold is `SIM_FEED_SELECTED_MEMBER_DIFFERS_FROM_THE_PLANNED_STEP_HELD` (rows already published from the original data), still before any receiver. Verification is inlined (trace-neutral, see below) |
| 07/08/09 | bound source facts | PARTIAL | nine facts bound per bar (whole feed and one bar, fresh and reopen, FW and ML); NOT built: event/server/units/vintage fields, duplicate / cross-source / late / correction semantics, retention decision table, correction tracing (OPEN) |
| 10/11 | strict ManifestRegistry, response counts, swapped child ids, STALE_WATERMARK, CROSS_INSTRUMENT_DENIED | NOT STARTED (OPEN) | not part of the strict profile yet |
| 12 | final ML row against an independent expectation | DONE (standalone and augmented) | `sim_row_check` + inline check after `consume`; `SIM_MLSA_/SIM_ML_FINAL_ROW_DIFFERS_FROM_EXPECTED_HELD:<field>`; FW reverse check is the R106 receiver expectation with exact codes |
| 14/15 | exact codes, guard removal, traces | PARTIAL | receiver tests 3 and 5 assert exact codes; guard removal 15 of 16 ASSERTION_BROKEN with restoration verified (`tools/evidence/r107_guard_removal.txt`); spawned interrupts only for takeover/restart; the full altered-Composer 99/99 suites were not re-enumerated |
| — | daily six-stream native package | DONE (synthetic) | `sim_daily_package` M15/H1/H4/D1/W1/MN1, strict availability, typed holds, per-feature gap holds only the feature; no real source |
| D1 | versioned strict connected SIM profile | PARTIAL | `SIM_STRICT_CONNECTED_V1` requires connected, strict recovery, source contract, source facts and expected delivery; the registry (10/11) is not in it |

## Findings the Coder reports against its own work

- **Guard removal `adopted prefix verified` STILL_PASSES**: no reachable input differs on an adopted prefix without first breaking integrity; the guard is not proven by a failing test. Not claimed as proven.
- The `published1` code differs from the other cuts (above); a test asserts each exact code.
- **Trace-neutral constraint**: the committed R99-R103 call traces pin call edges; the R107 verification is therefore inline (a compiled regex is data) and a second field reading is kept on purpose so the committed `<genexpr>` edge is unchanged. `test_r107_source` test_9 pins that the inline reader and the published payload format cannot become a second interpretation. Regenerating those traces would be a historical rewrite and was not done.
- **Full-suite finding, repaired**: the first full run at the earlier receipt head failed `test_r57_service_instance_concurrency` (public `commit_authorship` bypassed the instance lock). Repaired with the instance serialiser (a per-thread read under the re-entrant lock); both receipts were then re-executed at the repaired head (the earlier receipts were discarded, not edited). Execution head is named in the R68 4.1-R107 tuple.
- The Manager brief said two local commits; the S0 chain was three commits (`31f3656a`, `477e48f9`, `00bff76c`) on `2cf15923`.

## Named limits and open items (not hidden)

- All R107 checks are STRICT-path and opt-in; defaults and historical profiles are unchanged and isolated.
- `StrictReturn` refuses the return only; an atomic pre-claim check inside `pipeline.py` is a separate isolated proposal (pinned blob, overlaps #411) and is NOT applied. No commission on #411.
- OPEN: 10/11, 04/13, the 07/08/09 remainder, the registry part of the profile, durable seal across processes, C1 (design and controls only).
- Unpointed rows B24, D3, D7, D12, D17, A07-3, A07-4 stay explicit. D4 / Parent and independent TR-09 stay Manager work. A07 open, P12 unsatisfied, QC34 hold, Registry Batch 1 isolated, Batch 2 / D-B / C / SPENT held.
- Ten lenses: Software Architecture YES; Distributed Systems PARTIAL (single-writer); Data Lineage PARTIAL; Quant Research PARTIAL; ML Engineering PARTIAL; Market Data PARTIAL (synthetic); Rights/Compliance NA; Governance Currentness PARTIAL; Adversarial YES; Falsification YES.
