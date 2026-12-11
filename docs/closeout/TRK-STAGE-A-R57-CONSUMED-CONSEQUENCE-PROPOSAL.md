# R57 D-B/D-C: ONE implementation-ready proposal - canonical result reference and the same-generation consumed consequence (PROPOSAL ONLY, NOT IMPLEMENTED; SHAPE SUPERSEDED by TRK-STAGE-A-R57-D-B-C-SOURCE-TO-DESIGN-PACKAGE.md)

Manager decision recorded 2026-12-11 23:05+ (review of 7945c02c): D-A interpretation (i) for the candidate design (acceptance/reuse carries the consumed-claim consequence with the exact canonical result reference); D-E implemented; D-B/D-C = this proposal; D-G/D-F held. This is scoped design adjudication, not adoption of R4/R5, not source promotion, not a grant. NOTHING below is coded: no new journal kind, no invented reference grammar, no hidden second authority, no dispose/consume coupling.

```
DERIVATION_CLASS        = INDEPENDENTLY_DERIVED (code read + grep at the pass head; G3/R5 text from the A01 packet, see the decision packet)
EXACT_INPUTS            = stage_a/tracker/pipeline.py (consume ~l.336, "PROPOSED:"+fk.key() at l.274), quant_intake_adapter.py l.483-508, tracker_component/{claims,lifecycle,projection,report}.py, R4 G3 ACCEPTED/REUSED row, R5 last paragraph, R7 s2/s3/s5/s7
METHOD                  = trace every existing carrier of a canonical result reference and every place CLAIM_CONSUMED is produced or read
REPRODUCIBLE_BY_MANAGER = YES
```

## 1. Existing carriers (what a "canonical result reference" can be mapped to today)
| Carrier | Where | What it is | Qualified grammar? |
|---|---|---|---|
| `identity_ref` of CLAIM_CONSUMED | `ClaimService.consume`; pipeline passes `fk.key()` | an opaque string already inside the EXISTING journal kind; witness compared by the pipeline (`identity_ref == fk.key()`) | no: the feature key text, not a registry grammar |
| `REGISTRY_ENTRY_REF` | `build_safe_intake_report(registry_ref=...)`; pipeline sets `"PROPOSED:" + fk.key()` for NEW, `None` on failure/reuse | report field of the staged §28 report (R7 s2: prospective, allocates nothing) | NO: a placeholder prefix, explicitly proposed |
| `FEATURE_ID` / `FEATURE_VERSION` / `RESULTING_FEATURE` | `tracker_component/report.py` field list; accepted body `feature_key`, `feature_version` | the registry identity the Registry function allocates | grammar owned by Registry (B09/B11 BLOCKED_EXTERNAL) |
| REUSE_EXISTING existing reference | G3: "the already-existing result for reuse" | needs a registry readback of the existing entry; no port exists | no |

So today only an OPAQUE SUPPLIED reference exists (a string the caller provides); a QUALIFIED canonical reference needs the Registry function's grammar and an authenticated registry readback for REUSE_EXISTING. These must stay distinct: a supplied opaque reference proves nothing about the registry.

## 2. Proposed shape (smallest, no new journal kind)
1. **Carrier.** `ReplicaLifecycle.dispose` gains `result_ref` (opaque non-empty bounded str), REQUIRED for FINAL verdicts, recorded additively in the existing REPORT_DISPOSITION body (no new kind). Exact replay compares it (conflicting reuse refuses like report bytes).
2. **Consumed consequence = existing CLAIM_CONSUMED.** The consequence is one CLAIM_CONSUMED whose existing `identity_ref` equals the final disposition's `result_ref`. No second reference field.
3. **Same-generation derivation (R5 last paragraph), not atomic multi-append.** The HEAD takes one append per CAS. Status is derived from the accepted generation: `_order_state_at` already reports ACCEPTED from the final disposition at the same basis and `authorizes`/`verified_open_order`/gate/binding readback now read it (D-E, this pass), so the window between the final record and the CLAIM_CONSUMED record cannot authorize from a stale view. The CLAIM_CONSUMED record is then materialised by a settle-like idempotent reconcile (`settle_consumption`): for every final disposition whose claim is still BOUND, append CLAIM_CONSUMED once, re-reading at the pinned basis on each CAS retry (precedent: `settle`, R49/R50 race tests).
4. **Pipeline relation (open).** The pipeline's own `consume(claim, fk.key())` and its witness check stay as they are. If `result_ref` must equal `fk.key()` the two paths agree; if not, the pipeline witness test and the ledger's consequence would name different references for one claim. That equality is the smallest concrete source choice (below).

## 3. Smallest remaining choices (deciders)
- **S-1 reference identity**: is the canonical result reference the feature key (as the pipeline already witnesses), or the Registry's REGISTRY_ENTRY_REF? Decider: Registry function / Manager. Until then `result_ref` stays an opaque supplied value and rows stay unqualified.
- **S-2 REUSE_EXISTING carrier**: which readback proves the existing entry exists (needs a registry readback port; none exists). Decider: Registry function.
- **S-3 atomicity evidence** the Manager would accept: derived-status (same generation) as implemented for reads, plus materialised CLAIM_CONSUMED via idempotent reconcile; the alternative (one combined record) needs a new kind, which is NOT authorised.

## 4. Acceptance criteria (when authorised)
Fail-before/pass-after tests for: final then BOUND claim reads ACCEPTED and not authorized before the reconcile runs; crash between the two records, cold restart derives the same status and the reconcile completes once; two-service race of reconcile versus pipeline `consume` yields exactly one CLAIM_CONSUMED; REUSE_EXISTING carries the existing reference and no second effect; conflicting `result_ref` on replay refuses; grant revocation after accept leaves history unchanged and no stuck BOUND claim remains; a revoked non-accepted order still cannot be consumed; controls for review-pending, healthy pipeline path, unrelated orders. Mutants for each guard.

## 5. Not decided here
Principal/credential model for replay authentication, authoritative audit kind, operation envelope (D-G/D-F): HELD. Today's inconsistent replay (reserve/revoke_grant replay; release/consume/issue_order refuse) is NOT claimed to satisfy R7 s2.
