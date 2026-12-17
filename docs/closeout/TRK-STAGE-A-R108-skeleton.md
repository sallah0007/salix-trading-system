# TRK-STAGE-A R108 skeleton and affected-row map

Labels: REAL = executed code in this repository; SIM_PORT = simulated port/fixture; OMITTED = effect or authority not present here. No private governing text; sources by ID only. Upstream/downstream per row group; everything not listed is unchanged from R107.

| Row group | Upstream -> output -> downstream | Real callers | Fixture / absent ports |
|---|---|---|---|
| P2 F01/02/07 B01-03 D7 D13 D14 D17 TR-03/10/12 (source) | plan step -> stored observation -> adopted-prefix / admission verification -> derive | `Feed._verify_admitted` (fresh, resume, adopted), `bind_source_facts`, `bind_source_receipts`, `TrackerCore.resolve_contract` | SIM_PORT receipts / contracts / facts; OMITTED: appointed source, provider, rights, clock |
| P5/P6 profile | plan.config.profile -> `_check_source_contract` at run/resume | `sim_strict_profile.enter/reopen` (V1, V2) | durable plan record REAL; registry (10/11) OMITTED |
| P1 B05 B17 B19 B22 D1 D2 TR-02 (strict caller) | order/claim -> `StrictReturn` -> `pipeline.run` -> `Composition.accept_and_publish` -> publication | `StrictComposition.accept_and_publish` | REAL; pipeline.py pinned/unedited; supplied outcome refused |
| P3 F03 B04 B06-10 (daily) | six native streams -> eligible snapshot -> features -> consumer ledger | `sim_daily_package.build`, `ConsumerLedger` | synthetic calendars; no real source; 15/16 schedules OMITTED |
| P4 F04/06 B11-13 | P4 auxiliary admission | unchanged | unchanged |
| P5 F05/10/11 B14-16 B18 D5 D18 TR-08/11, P6 F08/09 B21 B23 D10-D12 D15 D16 TR-07/13/14/15, P7 F12 D4 TR-09 A07-4 | Health / Gateway / receivers / verification | unchanged in R108 (04/13, 10/11 OPEN) | per-consumer `HealthWatch` with a constant failed-subjects source (finding in the closeout) |
