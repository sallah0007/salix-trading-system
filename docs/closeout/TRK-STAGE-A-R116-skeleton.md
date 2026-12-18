# R116 skeleton (labelled; two-way trace)
Each row in the closeout table maps defect -> cause -> prior blind spot -> upstream callers / reverse consumers -> old failing test -> repair -> removal control. Items marked NOT BUILT have NO code and are not claimed.
- durable clock (item 10): callers `RowAcceptor.accept` (per CAS attempt; journal high-water refusal for durable sources), `RowAcceptor.check_time_continuity` (read-only, at cold compose in `sim_feed` / `sim_ml_feed`), `sim_assembly.attempt_time`; consumers: every acceptance record (`RowPublication`); keeper: `sim_attempt_time.DurableAttemptTime` + `FileWitness`.
- population (item 9): `ResponseIssuer.validate_stored` / `_bind_population` <- `SettledParent.preflight_stored(plan_recorded=True)` <- `Feed.resume`, `MlFeed.resume`; reverse consumers: every V6 resume cut.
- delivery expectation (item 10): `SimStrictRoute._delivery_problems` <- `SimStrictRoute.use` (both legs).
- purpose / bound fields (item 10): `StrictReturn._guard_duty` <- `StrictReturn.run`.
- ledger (item 12): `ConsumerLedger.evidence/export_bound/replay/_authorise_dv/_counts`; package level only; callers are tests (no production consumer appointed).
- profiles (item 13): `sim_daily_package.build(profile=)`; not yet wired through Feed / storage / reopen / report (NOT BUILT).
- items 11 and 14, TR-10: NOT BUILT / INSUFFICIENT_EVIDENCE (see the closeout document).
