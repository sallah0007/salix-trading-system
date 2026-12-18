# TRK-STAGE-A R109 — early skeleton and caller map (written before the repairs; Coder finding, decides nothing)

Labels: REAL = the actual SIM class/function on the traced run; SIM_PORT = an explicit injected SIM port; OMITTED = not built or not reached. SIMULATION only; `qualified` False.

| Package / rows | Defect reproduced on R108 e4ce2897 | Caller / effect | Label |
|---|---|---|---|
| P2 07/08/09/13 | a second matching contract registered after admission leaves the same envelope MULTI_MATCH, yet both feeds COMPLETE_VERIFIED (R108 V2 matched only at admission) | `sim_feed._verify_admitted` (admission), `Core.resolve_contract` | REAL (resolution), SIM_PORT (receipts) |
| P3+P5 04/13 | a failed subject injected into one consumer's supplier blocks only that consumer; the pair feed COMPLETE_VERIFIED, both finals; local `lambda: ()` defaults at `sim_ml_standalone.py:121,152` and `sim_ml_composition.py:268,468` | `HealthImpactSupplier.decide`, `HealthWatch` | REAL (supplier), SIM_PORT (failed-subject source), OMITTED (escalation owner, durable escalation/ack to Master Health) |
| P4/P6 11a/b | a replacement outcome with the same delivered hash but a changed fence/window/step/scope/consumer is recovered | `ResponseIssuer._recover` | REAL |
| P2/P3/P4/P6 20 | extra monthly variable accepted without binding; empty dispatch overwrote dispatch with used intact; duplicate used ids; mutation of the caller's package changed issued | `sim_daily_package.ConsumerLedger` | SIM (synthetic) |
| 15/16/23 | no six-stream 15-minute snapshot gate and no recall register exist | new `sim_native_schedule` | SIM (synthetic) |
| 02a/02b, 10/11 connected, MR09-13 | not reached in R109 | — | OMITTED |
