# TRK-STAGE-A R106 skeleton and affected-row map

Labels: REAL = executed code in this repository; SIM_PORT = simulated port/fixture; OMITTED = effect or authority not present here. No private governing text; sources by ID only.

| Row group | Inputs -> outputs | Real callers | Fixture / absent ports |
|---|---|---|---|
| TR-02,05-07,11 D1 D6 D8 (intake) | request record -> order / provenance association -> strict intake -> build gate -> claim | `order_authority.issue_order`, `claims.attach_provenance`, `quant_intake_adapter`, `build_gate` | REAL; pipeline status return not edited (pinned); OMITTED: appointed requester identity |
| B11-18 D4 D5 D18 TR-08/09/11 (Health & verification) | series, manifest -> required gate -> Health | `reverification.require_positive`, `sim_numeric.RequiredGate` | SIM_PORT resolver; OMITTED: appointed oracle |
| B21 B23 TR-07,10,12-15 (Gateway / FW-ML) | request manifest -> `resolve_window` -> outcome -> receiver -> receipt | `ManifestRegistry.check`, `SimulatedGateway`, `SimStrictRoute.use` | SIM_PORT run/provider/expectation ports; OMITTED: appointed exchange |
| B01-04 D13 D14 B19 (source / recording) | plan step -> admitted observation -> derived value -> recording | `Feed._verify_admitted`, `bind_source_contract` | SIM_PORT contract; OMITTED: real provider, rights, clock, production stores |
| Connected testing & QC | worker -> counts, guard harness | `tools/r104_xproc_worker.py --profile`, `tools/evidence/r106_guard_removal.py` | durable seal store OMITTED |
