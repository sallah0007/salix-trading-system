# R105 labelled skeleton of the real caller chains (CODER_AUTHORED_READING of this checkout; SIM; `qualified` False)

Labels: REAL = executed code in this repository; SIM_PORT = simulated port/fixture; OMITTED = effect or authority not present here. No private governing text; sources cited by ID only. Unchanged R104 links are in `TRK-STAGE-A-R104-skeleton.md`; only R105 additions are listed.

## Chain 1: connected flow, one spawned process (`tools/r104_xproc_worker.py publish-conn`)
| Link | Module | Label |
|---|---|---|
| connected create over the SHARED durable issuer role | `Feed.new_connected(..., issuer_store=)` -> `Feed.new` | REAL (R105 adds the parameter) |
| independent witness | `HistoricalWitness.capture` / `WitnessSource.pin` | SIM_PORT (in-memory per process, not an appointed source) |
| connected reopen | `Feed.compose_connected(..., issuer_store=)` | REAL |
| joint sources | `sim_sources.SimFixtureSources` (label `SIM_FIXTURE_NOT_AN_APPOINTED_SOURCE`) + `sim_sources.connect` over `DurableBoundary` | SIM_PORT fixture; OMITTED: any appointed source |
| guard, prepare, commit | `Composite.run` -> `SimFwMlConsume` -> `DurableObjectStore.insert_conditional` (BEGIN IMMEDIATE, condition inside the transaction) | REAL on a sqlite file (TEST-STORE proof only) |
| seal | `Composite.seal` | REAL; evidence store is process-local (OMITTED: durable seal store) |
| raw input | deterministic `RouteWorld` | SIM_PORT |
| Gateway, production FW/ML | | OMITTED |

## Chain 2: one decision for current use
`current_eligible` / `Composite.current_use` / `sim_integrated.report` read Health, ALL joint rows (`joint_state`, one snapshot) and the authority twice; any difference is `HELD:TORN_DECISION`. REAL.

## Chain 3: maintenance with a REQUIRED positive gate
`reverification.require_positive(store, gate)` -> `_effective` on `_record_prototype` and `reverify_accepted` (so pinned, manifest, scheduled, triggered, renewal) -> `sim_numeric.RequiredGate` (admitted subject, manifest digest, version, raw-series digest; adjudicated exemptions) -> `check_required`. REAL; inputs are labelled SIM inputs.

## Omitted effects (named, not built)
Appointed joint-approval and prerequisite sources; a qualified shared store; durable (restart-surviving) binding of the required gate; any H1->H4 close formula; production Core/Gateway/store-protocol/FW/ML changes; D4/Parent and independent TR-09 (Manager). Unpointed rows stay explicit: B24, D3, D7, D12, D17, A07-3, A07-4.
