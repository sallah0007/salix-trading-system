# R123 skeleton (labelled; two-way trace)
Each row in the closeout table maps defect -> cause -> old failure -> repair -> removal control. Items marked NOT BUILT have NO code and are not claimed.
- legacy scope (S1): `coordination/attempt_time.legacy_split_proof_scope`, `LegacyScope`, `DurableAttemptTime.legacy_scope`, `RowAcceptor.accept` strict hold.
- atomic retry and continuity (S1): `AtomicAttemptTime.begin(burned)`, `verify()`, `RowAcceptor.accept` burn.
- recipient evidence (L8): `sim_consumer_evidence` (`RecipientEvidence`, `RecipientReader`, `freeze`, `observe`, `observe_standalone`, verifiers, `recipient_authority`, `cold_replay`), hooks in `sim_assembly.RouteWorld.recipient`, `sim_ml_feed.MlFeed`.
- reports (L11/L12): `sim_local_reports` `REQUEST_KEYS`, `_request_problems`, `verified_use(identity=)`, `join_mr10`.
- handoffs (L10): `test_r123_handoffs`.
- hygiene (L13): `.gitignore`, `r122_proc.open_store`.
- L5 remainder, L6 remainder, L7, MR09 and 24 strings, L13 reconcile: NOT BUILT.
