# R119 skeleton (labelled; two-way trace)
Each row in the closeout table maps defect -> cause -> why previous tests missed it -> old failing test -> repair -> removal control. Items marked NOT BUILT have NO code and are not claimed.
- association history (item 2): `claims.association_state` / `association_exact` / `attach_provenance(guard=True)` <- `order_authority.issue_order`; callers: strict return, `build_gate`, `quant_intake_adapter`.
- clock at the commit (item 1): `RowAcceptor.accept` -> `DurableAttemptTime.verify()` before `j.append`; test child `r115_restart_child` (`R119_DAMAGE_AFTER_MINT`).
- ledger snapshot (item 7): `ConsumerLedger.evidence` `_authorise_dv` before and after the callback.
- P4 receipt (item 5): `Feed._recheck_receipts` P4 branch.
- local reports (item 8): `sim_local_reports` `check_columns`, `validate_composer_row`, `due_checks`, `classify`, `join_mr10`, `forward_lookup`, `reverse_lookup`.
- items 4, 6, 5 (rest), 7 (rest), 9 (rest): NOT BUILT / INSUFFICIENT_EVIDENCE (see the closeout document).
