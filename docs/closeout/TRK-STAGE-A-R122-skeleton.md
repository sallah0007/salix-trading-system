# R122 skeleton (labelled; two-way trace)
Each row in the closeout table maps defect -> cause -> old failure -> repair -> removal control. Items marked NOT BUILT have NO code and are not claimed.
- transaction contract and stores (L3a): `stage_a/storage/txn_contract.py`, `InMemoryObjectStore.txn`, `SimulationStore.txn`, `DurableObjectStore.txn` (SIM_TXN_V1).
- atomic append and acceptance (L3b/L4/L5): `ObjectStoreJournal.append_atomic(…, TxnProof)`, `AtomicAttemptTime`, `RowAcceptor.accept`.
- P4 (L6): `Feed._p4_declaration`.
- ledger (L9) and consumer path (L8): `ConsumerLedger` (current credit, stage-bound entries), `sim_consumer_evidence` (recipient store, verifiers, approval, `sync`, `cold_replay`).
- reports (L11/L12): `sim_local_reports` `_request_problems`, `verified_use(identity=)`, `_Firsts`, `due_checks`, `join_mr10`, `import_rows`.
- L5 remainder, L6 remainder, L7, L10, L13, solo ML ledger wiring: NOT BUILT.
