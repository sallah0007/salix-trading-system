# R128 skeleton (labelled; two-way trace)
- journal v2 (items 1–5): `sim_tick_journal` `append`, `drain_pending`, `window`, `_snapshot`, `publish`, `recover`; `test_r128_storage`, `test_r128_old_controls`.
- feed intake (item 6): `sim_feed.bind_tick_journal`, `_capture_ticks`; `test_r128_intake`.
- reproof and contract set (items 7–8): `tracker_core._receipt_reproof`, `bind_reproof_clock`; `sim_feed.bind_source_receipts`; `test_r128_reproof_binding`.
- report producer record (item 9, seam only): `sim_local_reports.verified_use(producer=)`; `test_r128_report_producer`.
- exact evidence population (item 10): `tools/r70_candidate_receipt.py` `expected_population`, `verify_candidate`, `build`; `test_r128_evidence_population`.
- news enrolment, #match150, L5/L6, drilldown/BOM, calendar fixtures: NOT BUILT.
