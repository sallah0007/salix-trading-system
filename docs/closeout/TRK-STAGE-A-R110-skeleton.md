# TRK-STAGE-A R110 — early skeleton and caller map (written before the repairs; Coder finding, decides nothing)

Labels: REAL = the actual SIM class/function on the traced run; SIM_PORT = an explicit injected SIM port; OMITTED = not built or not reached. SIMULATION only; `qualified` False.

| Package / rows | Defect reproduced on R109 6dcac6c0 | Caller / effect | Label |
|---|---|---|---|
| 04/13 timing | a failed subject appended at finalFW_before_receipt / legFW_done (pair) or finalML_before_receipt / legML_done / consumed (solo) still delivered ML and issued both finals; failed-subject map was the fixture-only `{entry.feature_id: ()}` | `sim_route.use` leg loop, `sim_feed._failed_gate`, `HealthImpactSupplier` | REAL (route + supplier), SIM_PORT (the shared failed-subject source, supplied closure) |
| 11a/b | recovery with `bind_outcomes` False accepted all 18 changes issued under True; swapped / reused / same-reason omission children issued; digest was `repr()` | `ResponseIssuer._issue`, `_persist`, `_recover` | REAL |
| 22 ledger | `ConsumerLedger.replay(p2, export, strict=True)` accepted a changed package; `binding['cutoff']=-1` altered the stored export | `sim_daily_package.ConsumerLedger` | SIM (synthetic) |
| 22 schedule | `snapshot_gate` accepted a foreign H1 prior under D1, a blank id, and `prior=()` raised IndexError | `sim_native_schedule.snapshot_gate` | SIM (synthetic) |
| 22 recall | decision at 210 changed an as-of-180 accounting (181 ENDED, 182 unexpected); `recall_for(...)['reason']='edited'` mutated history | `sim_native_schedule.RecallRegister` | SIM (synthetic) |
| 02a/02b, 10/11 connected edges, 12, MR09-13, 14, recovery without the legacy fixture | not reached in R110 | — | OMITTED |
