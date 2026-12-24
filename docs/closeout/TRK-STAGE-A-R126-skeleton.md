# R126 skeleton (labelled; two-way trace)
- decision clock (P1-1): `sim_feed.bind_source_receipts(decision_clock=)`, `_decision_now`, `_receipt_match`, `_recheck_receipts`; `sim_strict_profile.enter/reopen`; `test_r126_decision_clock`.
- replay conflicts (P1-3): `sim_consumer_evidence.raw_coherent`, `chain_ok`, `_raw_put`, `observe_standalone`; `test_r126_replay_conflicts`.
- destination (P1-4): `sim_local_reports.verified_use`; `test_r126_reports`.
- D1/W1/MN1 (decision 8): `test_r126_wires` (tests only).
- tick journal (P1-2, ticks): `sim_tick_journal.TickJournal`; `test_r126_tick_journal`.
- news (P1-5): existing `news_hub_v2`; `test_r126_news_scenario` (tests only).
- item 1 remainder, item 2 V6/restart/epoch cuts, urgent news proposal, L6 subset: NOT BUILT.
