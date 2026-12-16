# R103 labelled skeleton of the real caller chains (CODER_AUTHORED_READING of this checkout; SIM; `qualified` False)

Labels: REAL = executed code in this repository; SIM_PORT = simulated port/fixture; OMITTED = effect or authority not present here. No private governing text; sources cited by ID only.

## Chain 1: opt-in Composer foundation to FW/ML consume (standalone and composed)
| Link | Module | Label |
|---|---|---|
| raw input -> assembly -> recording | `candidate_s3a/sim_feed.Feed`, `sim_recording` | REAL (SIM_PORT store: `InMemoryObjectStore`) |
| recording -> Core Health | `core/tracker_core` via `HealthWatch` | REAL; Health authority = SIM_PORT |
| Core -> strict Gateway | `gateway` strict settlement | REAL |
| Gateway -> FW/ML receipt | `sim_ml_composition.SimFwMlConsume`, `sim_ml_standalone.SimMlStandalone` | REAL opt-in SIM; effect = one conditional insertion on `store.put_if_absent` |
| insertion condition | `sim_prerequisites.install` -> `_NATIVE_PUT` under `Boundary.lock` (R103) | REAL, in-process only |
| joint approval (R103, explicit `joint_strict`) | `sim_prerequisites.joint_freeze/joint_problems` | REAL; expectation supplied OUTSIDE the boundary (test input here; OMITTED: an authoritative provider) |

## Chain 2: materialization -> verification -> acceptance
| Link | Module | Label |
|---|---|---|
| materialize | `tracker/materialization/stateful_materializer` | REAL |
| shape + snapshot (R103) | `verification/stateful_verifier.record_shape_problems`, `pipeline.run` | REAL |
| verify | `verify_materialization` | REAL (verifier-authored; same author; not an appointed L2) |
| accept | `pipeline._accept` (claim consume, journal append) | REAL on SIM store; OMITTED: durable cross-process exclusion and provenance appointments (owners retain) |
| pinned / scheduled | `reverification.reverify_pinned`, `reverify_scheduler._one` | REAL; per-item typed refusal (R103) |

## Omitted effects (named, not built)
C1 activation; production Core/Gateway/store-protocol/FW/ML changes; any H1->H4 close formula; durable intent, cross-process exclusion and provenance appointments; a Manager-side D4/Parent and independent TR-09.
