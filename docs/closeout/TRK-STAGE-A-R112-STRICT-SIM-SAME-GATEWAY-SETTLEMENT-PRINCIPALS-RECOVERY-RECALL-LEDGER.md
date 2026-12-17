# TRK-STAGE-A R112 — same-Gateway settlement of a, b before c (SettledParent), declared operation principals (profile V6), cold-reopen recovery, recall timing and conflict, sealed ledger export

Coder finding, decides nothing (CODER FINDING != SALIX DECISION; NO_STEP_AUTO_AUTHORIZES_THE_NEXT). SIMULATION / candidate material only; `qualified` stays False; labels SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; no readiness claim. A merge, a passing test or the delegation clears no gate. `pipeline.py` blob `48327c9c74945f7489ed211a93fd5d82ae36f3d8` and `tracker_identity` tree `f7a639d7670b177531e48b13bc55ec9ee5769f3b` unchanged. Base: R111 `f38ea1f7`. The registry, policy authority and child entries are SUPPLIED SIM values installed only by the test fixture.

Self-challenge (R110/R111 defect, withdrawn as correct): a cold reopen of any V4/V5 plan was refused because the derived keys `closure_digest` and `principals_digest` failed `check_cfg`. Reproduced at f38ea1f7; fixed (derived keys optional) and covered by `test_r112_recovery`.

| # | Item | Status | Repair / evidence |
|---|---|---|---|
| 10-13 | a, b settled in the feed's OWN Gateway before c | DONE at SIM scope (paired and solo) | `sim_settled_parent.SettledParent`: admit before the principal resolve, settle after it (re-read children, issue the parent with `ResponseIssuer` only if no principal final was stored, recover with a FRESH issuer, require GOVERNED_EXACT, read back against the actual outcome); the response gate calls it; opt-in hooks in `Composition.deliver/deliver_ml`; tests `test_r112_settlement` (11) |
| principals | per-operation principal selection | DONE | profile `SIM_STRICT_CONNECTED_V6` = V5 + declared principals + the settled-parent port; the stored finals of a kind must be EXACTLY principal + children; removal/rebind/differing principals held; digest in the plan |
| 90-93 | durable recovery | DONE at SIM scope | cold reopen over the same durable parent completes and re-issues nothing for a settled side; a removed parent holds; `_adopt_finals` / `_adopt_final`; a stored final without an issued parent is held, never silently re-issued; `test_r112_recovery` |
| MR09/MR13 (defect 1) | recall timing | DONE (synthetic) | future cycles are NOT_DUE (or NOT_DUE_PLANNED_STOP), supplied future evidence never read; `test_r112_recall` |
| recall conflict (defect 2) | same-instant disagreement | DONE (synthetic) | explicit `UNRESOLVED_CONFLICTING_RECALL_DECISIONS` in both insertion orders unless a valid supersession is proven; the other recipient's history is preserved |
| 28 | ledger | PARTIAL | `export_bound` seal + verifier code fingerprint; LIMIT: closure values are not fingerprinted and the verifier's identity still needs an independent authority record (OPEN) |
| 02a/02b, 12, 14, 30-33, MR09-13 beyond timing, 04/13 durable incident, real second OS process, concurrent takeover, registry/policy ports in the strict factory proper, crash between final write and parent issue (held fail-closed, no owned rule), `pipeline.py` atomic pre-claim | | OPEN (not built) | owners: Manager decides sequencing; seven missing source pointers (B24 D3 D7 D12 D17 A07-3 A07-4) stay Manager/source-owner dependencies |

Guard removal: `tools/evidence/r112_guard_removal.{py,txt}`. Baseline: `tools/evidence/r112_before_after.txt`. Skeleton: `TRK-STAGE-A-R112-skeleton.md`.
