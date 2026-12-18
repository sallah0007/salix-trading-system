# TRK-STAGE-A R107 skeleton and affected-row map

Labels: REAL = executed code in this repository; SIM_PORT = simulated port/fixture; OMITTED = effect or authority not present here. No private governing text; sources by ID only.

| Row group | Inputs -> outputs | Real callers | Fixture / absent ports |
|---|---|---|---|
| TR-02,05-07,11 D1 D6 D8 (intake / authorship) | request record -> owned snapshot -> order / provenance association -> strict intake -> claim | `order_authority.issue_order`, `intent_matches`, `claims.attach_provenance`, `object_store_journal.append_status` | REAL; OMITTED: appointed requester identity; single-writer epoch fencing only |
| status return (Composer/Tracker strict callers) | package -> `StrictReturn.run` -> outcome checks | `strict_return.StrictReturn` around `pipeline.run` | REAL; `pipeline.py` untouched (pinned); duty hook only |
| B01-04 D13 D14 B19 (source / recording) | plan step -> admitted observation -> derived value -> recording | `Feed._verify_admitted`, `A.parse_payload`, `bind_source_facts`, `bind_source_contract` | SIM_PORT contract and facts; OMITTED: real provider, rights, clock, production stores |
| B21 B23 TR-07,10,12-15 (FW/ML delivery) | row -> expected final row -> receipt | `sim_row_check.require`, `sim_ml_standalone._consume`, `sim_ml_composition._consume_effect` | SIM_PORT expectation; OMITTED: appointed oracle |
| daily package | six native streams -> eligible snapshots -> features | `sim_daily_package.build` | synthetic calendars; OMITTED: real source |
| strict profile | feed -> required ports -> versioned profile | `sim_strict_profile.enter/reopen` | registry (10/11) not yet included |
