# TRK-STAGE-A R99 — consolidated Tracker engineering segment (S0→S3, 16 December 2026): C1 use3 and applicability, numeric defined-finite, independent stored-value derivation, one fenced effect instant, strict entry evidence, verified journal chains and typed cold reads, regenerated traces, marker-less decision gate on new effects

Scope: draft #413 `manager-r60-warm-ownership-d0c8cb9e`, normal forward commits over R98 `8df4d829` (tree `b04e91de`), stacked on #409 `e463037b` / #408 `118ebaa1`; #407 `d4e845e2` separate; main `20ef05f7`. SIMULATION only; strict opt-in; synthetic inputs; `qualified` stays False; every simulated port is named; no Tracker readiness claim. Labels stay SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED. CODER FINDING != SALIX DECISION; NO_STEP_AUTO_AUTHORIZES_THE_NEXT = TRUE. Nothing here clears, closes or advances any gate, hold, acceptance or stage; a merge or a passing test is not such an event. Option B stays settled (simulation only): no provenance appointment, no cross-process conditional publication, no Gateway API change, no migration, no governing write, no PR edit.

## 0. Read limits and S0
- Reconciled first: local = origin = `8df4d829` / tree `b04e91de`, clean; #409 `e463037b`, #408 `118ebaa1`, #407 `d4e845e2`, main `20ef05f7`. The #409 and #413 descriptions were NOT edited.
- **No Drive source was opened in R99** (read limit, as in R96–R98). Statements about Manager records in the brief are MANAGER_CLAIM except repository files read directly. Each defect the brief names was reproduced on clean R98 before any edit where it was reproducible (`tools/evidence/r99_repro_before.txt`, scripts `r99_repro_items8_9.py`, `r99_repro_items10_12_13.py`, `r99_repro_item15_new_effect.py`; DERIVATION_CLASS CODER_AUTHORED_EXECUTION, REPRODUCIBLE_BY_MANAGER = YES by `PYTHONPATH=. python -B <script>` on commit `8df4d829`). Item 11 was reasoned from the code and is covered by tests and a removal control, not by a pre-edit reproduction (stated limit).
- The Manager's measured figures for the old traces (748 lines, `871ec9d6…`) were not re-measured against the old file; the R98 file in the repository has 743 lines (`wc -l`) and is left unchanged as history.

## 1. Items
| Item | Result | Evidence |
|---|---|---|
| 8 C1 model (B20 B14 B16 D18; model only) | R98 `use3` accepted an exemption whose grant was valid only at `>=` (reproduced: `EXEMPT_COVERAGE_ONLY` for an inconsistent grant); a lost anchor at `before_promote` raised a bare `LookupError`; a SEGMENTS-only obligation was not bindable (`OBLIGATION_NOT_BOUND_TO_KEY_AND_KINDS`). New `Reg4`/`use4`: half-open grant validity, typed `FINAL_READ_UNAVAILABLE_HELD` / `STATE_UNREADABLE_HELD`, explicit applicability (`OBLIGATION_UNKNOWN_KIND_HELD`, `OBLIGATION_APPLICABILITY_UNKNOWN_HELD`; no blanket ROWS; Core mandatory kinds cannot be bypassed). The 30 mutations, regrant, replacement, half-open expiry, replay, stale-L2 and the 4 interruption cuts are carried. | `test_r99_c1_model.py` (14 tests); R98 behaviour asserted as found on the unchanged `Reg3/use3` |
| 9 numeric (B13) | A VERIFIED result needed no defined finite value and no complete path set (reproduced: `[None]`, `[None,-1.]` and `paths=()` all VERIFIED). Now NO_ORACLE unless the four DISTINCT paths are complete and the successful prefix holds ≥1 defined finite value; `[0.]` stays valid, `[-1.]` stays held, an injected one-ULP error still mismatches. No general positive certification is claimed (`GOVERNED_GENERAL_POSITIVE_ORACLE` stays False). | `sim_numeric.py`; `test_r99_composite.py` |
| 10 composite pre-seal (B21) | One altered stored byte and a deleted stored value ran with effects (1,1) and read COMPLETE_VERIFIED warm and cold; a malformed artifact raised `UnboundLocalError` on the Manager's variant. New `sim_stored_values.derive` independently derives the accepted set from the accepted-materialization records (manifest hash, byte length, feature identity, Core scope keys, expected bytes recomputed byte for byte, no unexpected/unaccepted keys) and the composite compares it BEFORE the first augmented write (hold `SIM_COMPOSITE_STORED_VALUES_NOT_VERIFIED_HELD`, effects (0,0)) and again at seal, read, retry and cold. Nothing is blessed at first seal. The 72 cuts and the one audit-writer limit are carried. | `sim_stored_values.py`, `sim_composite.py`; ten defect types in `test_r99_composite.py` |
| 11 effect instant (B14 B23) | One effect guard on both the composition and the standalone path: joint authority, then the fenced ancestry source token, the final read, the token again; a moved fence (drop, replace, ABA, version change) holds `FENCE_MOVED` before the write. `AuthoritativeSource` is versioned; an unfenced source cannot enter the strict integrated route. After_write loss preserves history. | `test_r99_effect_instant.py` (10 tests: both orders, nested, a `Nasty` source sweeping every read position, deterministic thread interleaving, distinct workers, prepared crash and replay, removal controls) |
| 12 strict entry evidence (B21) | `current_use` ignored the run's own eligibility checks (reproduced: a corrupted pin digest read eligible) and an old partial `Connected` run sealed COMPLETE. `current_use` now applies world, stored-value, ancestry and authority checks; sealing requires the strict `integrated` evidence (pin origin CARRIED, pin equal to the bound pin, graph equal, every link `[m,g,vm,vg,True]`) else `NOT_SEALABLE`. Schema `sim-composite/2`. | `test_r99_composite.py` (Controls, Eligibility) |
| 13 journal chains and cold reads (B14 B21) | A forged journal tail read COMPLETE warm and cold; `verify_cold`/`carry` raised bare `AttributeError` on malformed boundaries. New `sim_journal_verify` follows the real `read_from` rules (genesis, links, branches, keys beyond the head, head at seq 0, foreign namespace, successor prefix and epoch); `carry` and `verify_cold` never raise and return typed INCOMPLETE/INCONSISTENT for 20 malformed boundaries; the external anchor is verified. | `test_r99_composite.py` (17 forge cases, 20 cold boundaries) |
| 14 traces and R68 wording | Connected and standalone strict traces regenerated (`tools/r99_connected_trace.py` → `tools/evidence/r99_connected_trace.tsv` 807 lines, `r99_standalone_trace.tsv` 376 lines); the connected trace now contains `numeric_leg → sim_numeric.check`; edges and result types are asserted exactly, the order is asserted on the real run (a first-seen trace cannot show order), the committed files are compared byte for byte to a fresh run. R68 §4.1 clarification: see section 5. | `test_r99_trace.py` (6 tests) |
| 15 new-effect gap (B03 B14) | See section 2. | `test_r99_new_effect.py` (7 tests) |

## 2. Item 15 — the R98 §3 new-effect gap
**Dated correction (16 December 2026).** The R97/R98 attribution of the two R97 faults to the test harness alone is withdrawn: calling `go(... ancestry=(g,p))` directly with `g.edges` cleared at `before_adopt` committed on R97 (the harness was not the only cause). The fix is R98's strict re-read at the effect plus R99's single fenced guard.

**Gap, reproduced.** R98 exercised the historical witness only on READ and `Feed.resume`. A genuine NEW effect over the marker-less R94 history (`Feed.compose(IMG, historical=, witness_source=)`; `SimRecorder.save_derived`, which `save_from_route` ends in) with the same value under a DIFFERENT approval pair attached new reservation and claim keys under EVERY witness state (none, unbound, valid, revoked, re-pinned, stale), and the history then read INCONSISTENT (`SIM_FEED_CROSS_STORE_FOREIGN_AUDIT_RECORD:3`). A same-value replay returned ok under every state including revoked and stale, because the read path verified the witness and the write path never did.

**Repair (narrow).** `SimRecorder._historical_gate`, before any reservation, claim or decision write: a marker-less decision at the output key must be VERIFIED by the independent witness at THIS use (the same `read_decision` verification); an exact replay under a verified pin or an explicit re-pin returns the original and writes nothing; a different operation is held (`SIM_RECORDING_HISTORICAL_DECISION_NEW_OPERATION_HELD`); an unverified decision is held (`..._NOT_VERIFIED_HELD:<reason>`). Current-format decisions are untouched. A different value under the same approval ids stays `SIM_RECORDING_APPROVAL_ID_REUSED`. 24 state × kind cases (6 witness states × replay/op/value/value+op): zero durable change in every one; recovery needs no rewrite (a later valid pin replays exactly; a revoke after that makes the read INCOMPLETE again).

**Found while probing.** `Feed.resume` over the marker-less image reaches the writer whenever the decision does not verify (it treats it as unsettled): on R98 that call was an exact replay that returned ok under a REVOKED witness; it is now a typed hold with zero change (a visible behaviour change, named in the PR wording). With a valid pin or an explicit re-pin resume completes as before.

**No invented permission.** The repair adds no retention duration, deletion, rewrite or migration, appoints no provenance and does not make a re-pin real provenance (`SIMULATION_REPIN_AFTER_REVOKE` stays the label).

## 3. Edits to existing tests (documented)
- `test_r98_composite.Numeric.test_1`: expects the pre-effect hold `SIM_COMPOSITE_STORED_VALUES_NOT_VERIFIED_HELD` with effects (0,0) (previously the numeric hold fired at seal after the effect (1,1)); it also asserts the seal-time hold after `k.entry.run()`. R98 `Faults.test_10` is unchanged (`_check` is still called with four arguments when no source is supplied). No other R93–R98 test was edited; R93–R98 regression: 313 passed (`/tmp` run on the gate, then re-run in the full suite).

## 4. Limits
- SIM only; the stored-value reference series is the fixture series (`default_source`), a stand-in; no real source is appointed.
- The numeric check is a bounded SIM comparison against an independent reference; no governed general positive oracle exists (B13/B11/B12 decision below).
- The fenced source and the effect guard are in-process; a real cross-process conditional publication is not claimed (storage/publisher owners).
- A re-pin at use is still not real provenance.
- `verify_cold` verifies an anchor supplied from outside the candidate image; where that anchor comes from in production is not built.
- Item 11 has no pre-edit reproduction; Item 10's malformed-artifact failure differs between my variant (`Refusal`) and the Manager's (`UnboundLocalError`); the Manager's exact variant was not supplied as a file.
- Surplus passed subtests are reported by the suite total and not attributed to a file.

## 5. Residual blockers (stated once; none decided here)
| ID | Source | Option | Owner | Consequence |
|---|---|---|---|---|
| B13 B11 B12 | R99 brief S1/S2; `sim_numeric` | A (recommended): keep bounded SIM numeric certification only, no general positive numeric claim. B: govern a general positive oracle. | Sallah; Manager; D4/Parent | A keeps three rows at SIM scope; B needs a governed oracle definition first |
| B03 D7 D13 | historical witness | real provenance appointment | Sallah / storage owner | until then a re-pin stays SIMULATION |
| B23 D10–D12 | effect instant | cross-process conditional publication | storage/publisher owners | the guard is in-process only |
| D4 TR-09 A07-4 | independent assurance | independent TR-09 and Parent assurance | Manager | nothing independent exists |

## 6. Self-review (source → caller → effect → negative test → limitation)
| Source | Caller | Effect | Negative test | Limitation |
|---|---|---|---|---|
| `sim_numeric.check` | `Composite.numeric_leg` | NO_ORACLE/VERIFIED | `[None]`, `paths=()`, dup, 3 paths, mixed | bounded SIM |
| `sim_stored_values.derive` | `_preflight`, `_facts` (seal/read/retry/cold) | hold before the first write | ten defect types | fixture series |
| `sim_journal_verify` | `_split`, `verify_cold`, `carry` | typed INCONSISTENT | 17 forgeries, 20 cold cases | anchor origin |
| `_effect_guard` | `consume` fresh and retry sites | FENCE_MOVED hold | `Nasty` sweep, removal control | in-process |
| `_historical_gate` | `save_derived` | held, zero change | 24 cases, removal control | witness is SIM |
| `_strict_entry_evidence` | `seal`, `_check` | NOT_SEALABLE | partial `Connected` run | SIM |
Every test that guards a repair has a removal control that fails when the repair is removed (C1 mutations, entry evidence, chain verification, effect guard, historical gate).

## 7. Ten lenses
Software Architecture YES; Distributed Systems YES (in-process fence only); Data Lineage YES; Quant Research YES (bounded numeric); ML Engineering YES (consume guard); Market Data NA (no market data semantics changed); Rights/Compliance YES (no invented permission); Governance Currentness YES; Adversarial YES; Falsification YES (every protection has a removal control). Seven repository lenses: MATHEMATICAL YES, DATA_SCIENCE YES, SOFTWARE_ARCHITECTURE YES, ADVERSARIAL YES, TRADING_MICROSTRUCTURE NA (no execution semantics), GOVERNANCE YES, FALSIFICATION YES.

## 8. Held / unchanged
Registry Batch 1 isolated; Batch 2, D-B, C and SPENT held; A07 open; P12 unsatisfied, 100 unawarded; QC34/Stage A hold; Step 2/4; D4, TR-09, Parent independent assurance and final QC remain the Manager's. Sallah has the final say.
