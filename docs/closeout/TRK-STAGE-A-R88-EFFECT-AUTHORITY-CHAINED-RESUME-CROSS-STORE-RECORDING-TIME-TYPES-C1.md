# TRK-STAGE-A R88 — effect-instant authority, chained CLI resume, cross-store seals, explicit SIM inputs and recording-time binding, prediction types and causal timing, calc corpus24, C1 obligation model

Scope: draft #413 over `316c65aa` (R87), stacked on #409/#408; #407 Step 1 scope; #412 excluded. SIMULATION only; strict opt-in; synthetic inputs. DERIVATION_CLASS = CODER_AUTHORED_EXECUTION (runs) / CODER_AUTHORED_READING (reads). CODER FINDING != SALIX DECISION; NO_STEP_AUTO_AUTHORIZES_THE_NEXT. No merge, closure, force, new PR, deployment, real feed, orders, migration, grant, Drive write, archive/R06 search, live trading, gate or policy change. Labels: SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED. Registry Batch 1 isolated; Batch 2 / D-B / C / SPENT held; A07/P12/QC34 open. No Tracker readiness claim.

## 0. Read limits
- Reconciled first: local = origin = `316c65aa`, #413 open draft; R68 §4.1 (R87 snapshot) and register §7.42 preserved; R87 return preserved.
- **No Drive source was opened in R88.** Every source range in the brief is MANAGER_CLAIM, not read by me; no private text is committed. All numbers are synthetic SIM parameters.
- Correction of my R87 record: register §7.42 and its heading carried the date "16 December 2026"; the correct date is 15 December 2026 (fixed).

## 1. Baselines reproduced BEFORE any fix (R87 code)
- Item 4: program revoked at the `recorded` cut: the original run issued (issuer 0→1) and ended COMPLETE_VERIFIED; denied rights at `recorded`: original issued, resume held `SIM_RIGHTS_DENIED`, `read` reported CORRUPT; denied rights at `issued`: `read` CORRUPT (cause: read re-derived the pinned view against CURRENT rights).
- Item 5: CLI `resume DIR OUT` wrote only `images.json`; `reopen OUT` and a second resume raised FileNotFoundError (no `expected.json`, no witness).
- Item 6: stores mixed from two runs passed `read` and `resume`.
- Item 10: model/generation ids None/123/True persisted (my R87 helper `_s` shadowed the exact-string predicate in `sim_fw_ml.py`).
- Item 9: `Feed.new((STEPS[0],('P2',990.,3.,av,21)))` for av 10, 11, 19, 20 saved 993 at wall 10, COMPLETE_VERIFIED.

## 2. Item 4 — authority at the effect instant
`DurableAuthority.effect_state()` reads evidence plus program/ceiling/rights status in one lock hold. `Feed._gate` runs before each effect (pipeline, use, record, issue) and `Feed._effect` re-checks the evidence inside the coordinator hold (`SIM_EFFECT_AUTHORITY_MOVED_DURING_EFFECT_HELD`). `read` no longer consults current rights for the HISTORICAL verdict; it reports `current_use` (typed problems) separately. All 17 cuts plus final × {program revoked, rights denied, ceiling revoked} with effect spies: no effect after the denial. Survivor: the post-effect "ABA recheck" mutation survives because the same-thread mutation guard and `hold()` already block mutation during an effect (redundant, disclosed).

## 3. Item 5 — chained CLI resume
`resume` writes `images.json`, `witness.json` (fresh witness chained to the source images), then `expected.json` last (atomic replace) and prints witness hash and generation; a partial generation is `SIM_FEED_GENERATION_INCOMPLETE_HELD`; an anchor mismatch is `CAND_OPEN_TRUSTED_ANCHOR_DIFFERS_HELD`; an existing non-empty OUT is `SIM_FEED_OUT_EXISTS_HELD`. All 17 cuts plus final across three processes with independent anchors. Limit: a single host/directory; no concurrent CLI writers.

## 4. Item 6 — cross-store seals
The plan records, add-only, a seal per stage (finals, operation legs, derived record, audit claims, issuer record). `_bind_check` recomputes the values arithmetically from the plan steps and compares every seal; new status INCONSISTENT (distinct from INCOMPLETE and CORRUPT); `resume` holds `SIM_FEED_STORES_INCONSISTENT_HELD` before any effect. Equal-valued different-provenance pairs (113/993 → 1106, 11/21 → 32) are retained and separated. Identity strings are canonical JSON so delimiters cannot collide. Survivors (disclosed as redundant): issuance-expectation off and resume-precheck off (covered by seals and later checks). Limit: one operation per world; multi-operation stores are refused, not supported.

## 5. Items 8/9 — explicit inputs and recording-time binding
`Feed.new(steps, config)`: the pinned configuration (operation id, return id, P4 supply or None for H1-only, save times, rights-through, approval time and ids) is validated (`SIM_FEED_CONFIG_MALFORMED_HELD`), written into the plan, and read back on cold open; defaults equal the former hardwired values. `save_from_route(..., inputs_available=)`: neither the claimed original time nor the wall time may precede the latest availability of the inputs (`SIM_RECORDING_ORIGINAL_BEFORE_INPUTS_AVAILABLE_HELD`, `…SAVE_BEFORE_…`). Outcomes: av 10 default OK; av 11/19/20 at (10,10) refused; av 19 original 19 wall 22 (rights through 24) saved; wall 25 refused (`SIM_RECORDING_RIGHTS_MISSING`); av 20 held `SIM_RECORDING_PAUSED_HELD` without a PAUSE_OVERRIDE. Survivors: wall-time check off (a wall earlier than the original is already rejected by config validation, so redundant); the return-id read at `report()` (line used only after a run).

### Recording / retention decision table (SIM, synthetic; calculate alone cannot authorise persistence)
| Condition | Result |
|---|---|
| CALCULATE approval missing | `SIM_RECORDING_CALCULATE_NOT_APPROVED` |
| CALCULATE only (no PERSIST_DERIVED) | `SIM_RECORDING_PERSIST_NOT_APPROVED`; nothing saved |
| original or wall time before input availability | held (typed, no backdating) |
| rights absent at original or at wall | `SIM_RECORDING_RIGHTS_MISSING` |
| original in a paused interval | held without a PAUSE_OVERRIDE approval |
| policy expired at wall | held |
| unknown schedule, retention period or authority | HOLD (no default invented) |
Not completed (dependency named in the return): the backfill-approval variant for original < availability, the pause-override/ON_DEMAND claim-once matrix across paths and interruptions, and the incomplete-parent / half-open / late-correction / frozen-versus-authorised-view / duplicate matrix scenarios need source-owner decisions on schedules and retention that I did not read.

## 6. Item 10 — prediction type and causal timing; item 11 — corpus
`PredictiveResult` identity fields are exact-typed again. `SimAugmentedAdapter.resolve` types the ML forecast time and holds FW event, availability and predictive time after it. Survivor: the availability bound (FW availability ≤ event time in this world; redundant). Corpus24: four supplied calculation cases, 12 variants (4 defects × A/B/both) each pass corpus20, fail corpus24 with the case named. Not done: persisting FW→ML desk/association/issuer evidence in the Feed itself; standalone transitive/unknown FW ancestry matrix.

## 7. Item 7 — C1 (design/test only)
`test_r88_c1_obligation.py`: a model over the REAL core: durable obligation before exposure, current authority, binding to key and kinds, scope applicability, fresh recomputed proof at use, explicit expiring coverage-only exemption that never excuses a failing L2. Seven removal/mutation controls fail as expected. No trigger, adoption, exemption granted or Health change.

## 8. Limits
SIM, synthetic, opt-in; authority is descriptor-limited; no independent rights provider; items 8/9 partly open and item 10 partly open as stated; no real policy, no Tracker readiness claim; all holds preserved.
