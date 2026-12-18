# TRK-STAGE-A R112 — early skeleton and caller map (Coder finding, decides nothing)

Labels: REAL = the actual SIM class/function on the traced run; SIM_PORT = an explicit injected SIM port (supplied by the test fixture only); OMITTED = not built or not reached. SIMULATION only; `qualified` False.

| Package / rows | Defect reproduced on R111 f38ea1f7 | Caller / effect | Label |
|---|---|---|---|
| 10-13 same-Gateway settlement | clean run failed `SIM_FEED_FINAL_IDENTITY_NOT_UNIQUE_HELD` once a, b were genuinely settled; the gate was a free-standing port, not the feed's own Gateway | `SettledParent` (admit before principal resolve, settle after it), `Composition.deliver/deliver_ml(parent_settlement=)`, `sim_assembly.consume` | REAL (Gateway, ResponseIssuer, resolve_window) + SIM_PORT (registry, policy authority, children) |
| 90-93 durable recovery | cold reopen of ANY V4/V5 plan was refused (`SIM_FEED_CONFIG_MALFORMED_HELD`: derived keys); reopened Gateways held no in-memory outcomes | `Feed.check_cfg`, `Feed._adopt_finals`, `MlFeed._adopt_final` | REAL |
| declared principals | per-operation principal selection (no global count) | profile V6, `Feed.bind_operation_principals`, `_select_principal` | REAL |
| 04/13 MR09/MR13 recall timing (Trading Bot 74 defect 1) | NOT_DUE flipped to USED / UNEXPECTED_POST_STOP_DELIVERY when future evidence was supplied | `RecallRegister.account` | SIM (synthetic) |
| recall conflict (defect 2) | same decision and effective instants flipped the reason with insertion order | `RecallRegister.append/recall_for` (supersession) | SIM (synthetic) |
| 28 ledger | export could be edited with the verifier removed; verifier code could be swapped | `export_bound` seal and `verifier_fp`, `replay` | SIM (synthetic) |
| 02a/02b mapping authority, 12, 14, 30-33, MR09-13 beyond timing, durable incident/escalation, real second-process and concurrent takeover, registry/policy ports in the strict factory | not reached | — | OMITTED |
