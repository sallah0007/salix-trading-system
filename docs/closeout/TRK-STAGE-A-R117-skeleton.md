# R117 skeleton (labelled; two-way trace)
Each row in the closeout table maps defect -> cause -> prior blind spot -> upstream callers / reverse consumers -> old failing test -> repair -> removal control. Items marked NOT BUILT have NO code and are not claimed.
- strict return (item 4): `StrictReturn.run` / `_run` / `_guard_duty` (`_OWN`, `_lock_of`) <- `Pipeline.run_strict` callers (FW, ML intake); consumers: `use_order_pin_policy(STRICT)`, `OA.order_id_for`, claim store (`CLAIM:` key). Reverse: every strict return.
- time witness (item 6): `DurableAttemptTime.mint` / `_continuity` <- `RowAcceptor.accept`, cold compose in `sim_feed` / `sim_ml_feed`; test children `r115_restart_child` (cut / resume / crashmint), `r115_proc.child`.
- cold final (item 7): `SettledParent.preflight_stored` -> `_cold_final_check` <- `Feed.resume`, `MlFeed.resume` (before any admission); reads `Gateway.final_store.identity_of/outcome_for`; compares with the `ResponseIssuer` record (`sub_ids`, `outcome_bind`, `delivered`).
- ledger (items 8-9): `ConsumerLedger._exact`, `_dv_identity`, `_authorise_dv`, `_audit`, `export_bound`, `replay`; package level only; callers are tests (no production consumer appointed).
- items 10-13 (Health, recording, six-profile wiring, MR09/10/13), TR-10: NOT BUILT / INSUFFICIENT_EVIDENCE (see the closeout document).
