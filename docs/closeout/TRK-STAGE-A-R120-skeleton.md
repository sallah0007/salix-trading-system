# R120 skeleton (labelled; two-way trace)
Each row in the closeout table maps defect -> cause -> why previous tests missed it -> old failing test -> repair -> removal control. Items marked NOT BUILT have NO code and are not claimed.
- mixed history (item 2): `claims.association_state` / `_with_associations` -> `order_authority.issue_order` + `_inactive`; callers: strict return, `build_gate`, `quant_intake_adapter`.
- worker prepared record (item 3): `sim_ml_composition._expected_effects` -> `registries`, `manifest_of`; `sim_integrated.SimIntegrated.report`; worker `tools/r104_xproc_worker.py --report`.
- clock after the conditional publication (items 1/4): `RowAcceptor.accept` -> `j.append` -> `DurableAttemptTime.verify()`; child `r115_restart_child` (`R120_CAS_DAMAGE`, `R120_CAS_FAULT`).
- ledger snapshot (item 7): `ConsumerLedger._authorise_dv`, `_entry`, `approved_entry`, `evidence`, `_counts`; NO production caller.
- P4 receipt (item 5): `Feed._recheck_receipts`, `P4_RECEIPT_RULE`.
- local reports (S3): `sim_local_reports` `_ts`, `due_checks`, `classify`, `current_eligibility`, `verified_use`, `swap_findings`, `join_mr10`, `forward_lookup`, `reverse_lookup`, `export_entries`, `import_entries`.
- items 4 (rest), 6, 5 (rest), 7 (connect), 9 (semantic re-trace): NOT BUILT / INSUFFICIENT_EVIDENCE (see the closeout document).
