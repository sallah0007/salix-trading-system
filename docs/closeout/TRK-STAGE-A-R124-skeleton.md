# R124 skeleton (labelled; two-way trace)
Each closeout row maps defect -> old failure -> repair -> test. Items marked NOT BUILT have NO code and are not claimed.
- intent (S1-1): `composer/request_record` Stream B guards.
- recipient (S1-2/3): `sim_consumer_evidence` (`freeze(entry_identity)`, `issue`, `commit`, `leg_committed_port`), `sim_route` `leg_committed`, `sim_assembly`, `sim_ml_feed`.
- obligations (S1-4): `sim_daily_package` `manifest`, `build_by_side`, `account_by_id`.
- paths (S2): `test_r124_paths`.
- reports (S3): `sim_local_reports` `verified_use`, `report`, `_setting_ok`.
- L5 remainder, L6, L7, MR09, 62-row reconcile: NOT BUILT.
