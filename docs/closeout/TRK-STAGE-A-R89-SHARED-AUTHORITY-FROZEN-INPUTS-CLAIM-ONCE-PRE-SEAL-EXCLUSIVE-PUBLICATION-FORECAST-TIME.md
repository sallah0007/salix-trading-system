# TRK-STAGE-A R89 — shared durable authority, frozen inputs and feed matrix, claim-once approvals, pre-seal validation, exclusive CLI publication, C1 exemption model, bound forecast time, corpus run binding

Scope: draft #413 over `5239a695` (R88), stacked on #409/#408; #407 Step 1 scope; #412 excluded. SIMULATION only; strict opt-in; synthetic inputs. DERIVATION_CLASS = CODER_AUTHORED_EXECUTION (runs) / CODER_AUTHORED_READING (reads). CODER FINDING != SALIX DECISION; NO_STEP_AUTO_AUTHORIZES_THE_NEXT. No merge, close, force, new PR, deployment, real feed, orders, migration, grant, Drive write, archive/R06 search. No policy adoption, qualification or gate change; Batch 1 isolated, Batch 2, D-B/C, SPENT held; A07/P12/QC34 open.

## 0. Read limits
- Reconciled first: local = origin = `5239a695`, #413 open draft; R88 return and R68 §4.1 (R88 snapshot, kept whole as 4.1-R88) preserved.
- **No Drive source was opened in R89.** All source ranges in the brief are MANAGER_CLAIM. No private text is committed. Every number is a synthetic SIM parameter; unknown obligation/authority/schedule/retention HOLDS the affected new work; no test assumption is a governed default.
- No Tracker readiness claim. Labels: SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED.

## 1. Baselines reproduced BEFORE each repair (R88 code)
- Item 4: a second authority handle's revocation/rights/ceiling change was not seen by the running feed (shared in-memory state); a stale `mutate_ceiling(current=True)` cleared another handle's revocation (epoch 2 revoked, epoch 3 cleared it); nested values were shared with the caller.
- Item 5: mutable step lists changed runs at `legML_done`; zero/one/three steps raised IndexError or issued before INCONSISTENT; a later quarantined bar made the Core fall back to an older bar and the run issued before INCONSISTENT.
- Item 7: PAUSE_OVERRIDE approval ids were never claimed (reusable after reopen).
- Item 8: after an interrupt before sealing `recorded`, open_mixed variants (missing audit / equal-value audit / equal-value derived / both) all completed COMPLETE_VERIFIED; two CLI resumes both succeeded with a last-writer clobber (reproduced with a hook seam).
- Item 10: `Conn(ml_as_of=61)` and `1000` with the FW window at 60 resolved with NO blocker (forecast time came only from the caller-supplied ML H1).
- Item 11: different supplied populations (clean pair and 12 mutated pairs) over corpus24 share one `corpus_identity`.

## 2. Repairs (all with removal/mutation controls; see `tests/trk_stage_a/test_r89_*.py`)
| Item | Change | Controls (each fails when the protection is removed) |
|---|---|---|
| 4 shared authority | process-wide coordinator per store object; handles refresh to the durable head before every read/effect; patch-based `_append` applies only intended fields to the latest state; ABA (revoke+restore) held; deep-copy at ingress/egress; effect blocks other handle's write | refresh off, patch-stale, ingress copy, moved-hold off, shared hold off |
| 5 frozen inputs | steps detached to tuples, exact shape/IDs/types/finite/order validated up front; config is a read-only mapping; `required`/`extras` config; selected-member check; direct `save_from_route` derives true availability from the pinned derivation | steps not detached, len check off, selected check off, required not applied, cfg unfrozen, true-av off |
| 6 matrix | H4 required / H1-only / missing H4 / duplicates (same vs conflicting) / late correction / half-open fence / cold open | in `test_r89_feed_matrix.py` |
| 7 claim-once | PAUSE_OVERRIDE claimed once bound to purpose and subject; ids pairwise distinct; peek-all then claim-all | override claim off, ids-distinct off, peek-all off |
| 8 pre-seal | derived/audit content validated against intent before sealing; typed holds for foreign/different bytes; exact retry completes missing roles once; CLI publication via `O_EXCL` `.claim` | six pre-seal mutations, O_EXCL off, exists-check off |
| 9 C1 model | affirmative current authority, exact uncovered kinds, bounds `[starts, expires)`, only COVERAGE_INCOMPLETE excused, stale epoch held; design/test only | subset, live, starts, epoch, reasons |
| 10 forecast time | `PredictiveResult.forecast_time` bound at issuance and persisted; the adapter requires ML pin = issued = FW pin else `SIM_AUG_FORECAST_TIME_CONFLICT_HELD`; unbound `SIM_AUG_PREDICTIVE_FORECAST_TIME_NOT_BOUND_HELD`; source availability fence stays a separate check; 32/33 at 60 retained | conflict off, fw pin ignored, issued ignored, ml pin ignored, unbound ok |
| 11 corpus | `golden_corpus_evidence` adds `impl_fingerprints` and `run_binding`; `corpus_identity` and the governed certificate are unchanged | fingerprint ignored, corpus ignored |

### Recording / retention decision table (SIM, synthetic; unchanged rules from R88 plus R89 claims)
| Condition | Result |
|---|---|
| CALCULATE only | `SIM_RECORDING_PERSIST_NOT_APPROVED`; nothing saved |
| PERSIST_DERIVED only (no CALCULATE) | held |
| original in paused interval | held without a PAUSE_OVERRIDE; the override is claimed once (bound to purpose/subject); reuse at another purpose or after reopen held |
| same approval id used for two roles | `SIM_RECORDING_APPROVAL_ID_USED_FOR_TWO_ROLES_HELD` |
| original or wall time before input availability | held; no backdating; later backfill is a separately approved later write with its actual save/knowledge time (no retrospective eligibility) |
| unknown schedule/retention/authority | HOLD |

## 3. Item 10 exact blocker (external dependency named)
The REAL `MLConsumerPath.consume` is built by the R56 fixture on its OWN Gateway/Core/authority/generation registry/writer; `check_binding_request(... gateway=self._g ...)` and `issuer.bound_to(gateway)` refuse a Binding issued by another Gateway, and the consumed entry must be a real accepted feature with published rows, an accepted manifest and a dataset manifest. The Feed's FW/ML legs are synthetic windows on the Feed's own Gateway. A single-Gateway consume therefore needs a consumer-world factory that accepts an EXTERNAL Gateway/Core (owner of the R56 consume fixture and ML path). Completed in isolation: forecast-time binding with three-record agreement, persistence of the bound time with the issuance record, the default-Feed typed edge (no ML H1: nothing bound, held), existing standalone/direct/transitive ancestry tests (R87 test_6), positive 32/33 at 60, replay and restart over the persisted issuer store. NOT completed: persisting the desk/association/consumer identities as Feed roles and a restart over one assembled Gateway.

## 4. Item 11 other pointers
B19 tests (`test_r38_evidence_resolver`, `test_r56_evidence_truth_exact_types`) and TR-15 `test_foundations` were run and pass (48 passed); the CSV `tests` pointers were NOT edited (no map inflation). D3 field-table test gap: no field-table test exists; the normative bytes are a source decision, so none was invented. D16 is not listed under DG-12 rows (`('B02',)`); recorded here as a cross-reference for the Manager (D16 settlement delay is the same measured value as DG-12.1); the register rows were not changed.

## 5. Survivors and limits
- Redundant survivor: the claim-contradiction check in `save_from_route` (the bound already uses true availability).
- Shared-authority coordination covers handles over the SAME store object in one process; independent stores/processes rely on put-if-absent epoch races. The ABA hold is conservative. The CLI race test uses in-process threads with a test seam, not concurrent OS processes. `.claim` stays in published generation dirs. One operation per world and exactly two steps remain. The fingerprint does not cover closure state. The tampered-prior-witness negative was not newly tested (R87/R88 chain tests remain). Three-fresh-process all-cut coverage was not re-run for the new cuts (in-process cut tests plus the R88 CLI chain test).
- No policy adopted; all holds preserved; Manager reserves D4/TR09, Parent assurance and source decisions; separate QC and Owner sign-off remain.
