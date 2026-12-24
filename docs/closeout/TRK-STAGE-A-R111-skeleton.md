# TRK-STAGE-A R111 — early skeleton and caller map (written before the repairs; Coder finding, decides nothing)

Labels: REAL = the actual SIM class/function on the traced run; SIM_PORT = an explicit injected SIM port; OMITTED = not built or not reached. SIMULATION only; `qualified` False.

| Package / rows | Defect reproduced on R110 bcf29e93 (Manager) | Caller / effect | Label |
|---|---|---|---|
| 04/13 actual final effects | late MULTI_MATCH at solo `consumed` (receipt store empty) or pair `recorded` (issuer empty) still rebuilt ML 1106 and wrote one receipt/issue; `fail.append(FID)` at `recorded` still issued one | `Feed._effect` (record/issue), `MlFeed._receive` (consumer receipt), resume paths | REAL |
| 04/13 V4 integrity | popping/substituting `pre_effect`, or replacing `failed_closure`, still delivered ML 1106 | `Feed.bind_failed_subjects`, route `pre_effect` port | REAL + SIM_PORT (closure, failed-subject source) |
| 10/11 response before use | a, b unresolved: `ResponseIssuer.issue` refuses `RESPONSE_ISSUE_OUTCOME_NOT_RESOLVED`, yet both consumers consumed c and received | route leg loop, `Feed._pre_effect` | REAL (route) + SIM_PORT (response gate); the issuer behind the gate in tests is the Agg fixture world, NOT the feed's own Gateway |
| 28 daily/ledger | swapped MN1 101,102 with the same mean replayed USED; `export_bound` carried no verifier identity; replay without verifier accepted | `sim_daily_package.build`, `ConsumerLedger` | SIM (synthetic) |
| 29 recall | later evidence with no dispatch read as ENDED | `RecallRegister.account` | SIM (synthetic) |
| 34 guard review | closure/typed-prior/daily-coverage guards survived real removal | tests | — |
| 02a/02b mapping authority, 11a/b a,b,c settled construction, 12, 14, MR09-13, 30-33 settings/overlap | not reached in R111 | — | OMITTED |
