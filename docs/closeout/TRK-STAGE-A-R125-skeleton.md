# R125 skeleton (labelled; two-way trace)
Each closeout row maps defect -> old failure -> repair -> test. Items marked NOT BUILT have NO code and are not claimed.
- evidence chain (S1-4): `sim_consumer_evidence` `chain_ok`, `commit`, `_write`; `test_r125_evidence_chain`.
- source resolution / settlement (S1-1/2): `sim_feed` `_quarantine_bar`, `_recheck_blocked`; `sim_ml_feed` `standalone_must_prove_use`; `test_r125_source_resolution`, `test_r125_settlement_effects`.
- swapped stores (S1-3): `sim_ml_standalone.read`, `observe_standalone`; `test_r125_swapped_stores`.
- wire binding (S1-5): `RecipientEvidence(wires=)`, receipt ref, delivery verifier; `test_r125_wire_binding`.
- requester (S2): `order_authority.stream_b_requester_problems`; `test_r125_requester_authority`.
- manifest (S2-6): `sim_daily_package.build_by_side`, `freeze`; `test_r125_manifest`.
- reports (S3): `sim_local_reports.verified_use`, `report`; `test_r125_reports`.
- L5/L6/L7 remainders, L13 62-row reconcile, D1/W1 wire mapping, MR09 four-path view: NOT BUILT.
