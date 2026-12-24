# R104 labelled skeleton of the real caller chains (CODER_AUTHORED_READING of this checkout; SIM; `qualified` False)

Labels: REAL = executed code in this repository; SIM_PORT = simulated port/fixture; OMITTED = effect or authority not present here. No private governing text; sources cited by ID only. Unchanged R103 links are in `TRK-STAGE-A-R103-skeleton.md`; only R104 additions are listed.

## Chain 1: connected Composer -> recording -> Health -> Gateway -> FW/ML and standalone ML receipts
| Link | Module | Label |
|---|---|---|
| connected create / compose / open | `sim_feed.Feed.new_connected`, `compose_connected`, `sim_open.open_connected` | REAL opt-in SIM; the strict expectation is a REQUIRED independent input (test input here) |
| exact witnessed recovery | `sim_recording` (label CUR, `_witnessed_total_loss`), `Feed.current_recovery`, `_require_recovery` at resume (FW/ML and ML-only) | REAL; witness = SIM_PORT (`HistoricalWitness`/`WitnessSource`), not an appointed source |
| joint approval sources | `sim_sources.JointSources` / `UnappointedSources` (fails closed) / `SimFixtureSources` (label `SIM_FIXTURE_NOT_AN_APPOINTED_SOURCE`) | REAL interface; OMITTED: any appointed APPROVAL / PREREQUISITE source (owner: Sallah with the storage/publisher owners) |
| connected consume | `sim_sources.connect` + `sim_prerequisites.ConnectedMixin` on `SimFwMlConsume` and `SimMlStandalone` | REAL opt-in SIM; locks the joint mode; LEGACY_ABSENT is never eligible when connected |
| durable conditional publication | `sim_durable_store.DurableObjectStore.insert_conditional` + `sim_prerequisites.DurableBoundary` | REAL on a sqlite3 file (SIM_PORT, TEST-STORE PROOF ONLY); OMITTED: a qualified production shared store |
| standalone ML + FW/ML augmented consume across processes | `tools/r104_xproc_worker.py` (spawned processes) | REAL test harness |

## Chain 2: maintenance (accepted / pinned / scheduled / renewal)
| Link | Module | Label |
|---|---|---|
| positive-comparison gate | `reverification.py` `positive=` (opt-in), `reverify_scheduler`, `sim_numeric.PositiveGate` | REAL; the series is SUPPLIED (not an appointed oracle); exemptions are labelled |

## Omitted effects (named, not built)
Appointed joint-approval and prerequisite sources; a qualified shared transactional store and cross-process provenance; durable intent appointments; any H1->H4 close formula; production Core/Gateway/store-protocol/FW/ML changes; Manager-side D4/Parent and independent TR-09. Unpointed rows stay explicit: B24, D3, D7, D12, D17, A07-3, A07-4.
