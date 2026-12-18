# R115 skeleton (labelled; two-way trace)
Each row in the closeout table maps defect -> cause -> prior blind spot -> upstream callers / reverse consumers -> old failing test -> repair -> removal control. Items marked NOT BUILT in the closeout have NO code and are not claimed.
- attempt time: callers `row_acceptance.RowAcceptor.accept` (per CAS attempt), `sim_assembly.ATTEMPT_TIME`, cold compose in `sim_feed` / `sim_ml_feed`; consumers: `RowPublication._derive` (shared by publish and `authoritative_inputs`), so the independent oracle (`r115_independent_chain`) reads the raw journal record instead.
- declared request: `SettledParent.declare/_check_declared/preflight_stored`; callers `Feed.run`, `MlFeed.run`, `Feed.resume`, `MlFeed.resume`.
- authority: `order_authority.issue_order` <- `claims._with_associations`.
- ledger / schedule: `sim_daily_package.ConsumerLedger`, `build(due_schedule=)`; package level only.
- verifier / rows: `tests/trk_stage_a/r115_interp.py`; `tools/r115_row_reconcile.py` (read-only over the closure map CSV).
