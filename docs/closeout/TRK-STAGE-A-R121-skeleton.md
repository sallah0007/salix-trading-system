# R121 skeleton (labelled; two-way trace)
Each row in the closeout table maps defect -> cause -> old failure -> repair -> removal control. Items marked NOT BUILT have NO code and are not claimed.
- arithmetic re-proof, verified use, MR10 records, revision-keyed report, B demands, CSV: `sim_local_reports` `validate_composer_row`, `_reprove`, `verified_use`, `join_mr10`, `due_checks`, `ckey`, `report`, `drill_down`, `export_rows`, `import_rows`.
- transactional append (L3): `InMemoryObjectStore.txn` -> `ObjectStoreJournal.append_atomic`; NOT wired into `RowAcceptor.accept` / `DurableAttemptTime`.
- L4, L5, L8 (semantic), L7 (real samples): NOT BUILT / INSUFFICIENT_EVIDENCE (see the closeout document).
