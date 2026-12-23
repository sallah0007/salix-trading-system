# R129 skeleton (labelled; two-way trace)
- journal (items 1–5): `sim_tick_journal` `append`, `drain_pending`, `declare_expected`, `publish`, `recover`, `_preflight`; `test_r129_journal`.
- intake on both feeds (item 6): `sim_feed.bind_tick_journal`, `_capture_ticks`, `_tick_recheck`; `sim_ml_feed.MlFeed.run`; `test_r129_intake`, `test_r128_old_controls`.
- source terms and selected version (items 7–8): `sim_feed.bind_source_receipts`, `_selection_identity`; `test_r129_selection`.
- news scope and window inventory (item 9): `news_hub_v2.resolve_context`, `window_inventory`, `resolve_context_from_store`; `context_delivery.bind_event_context`; `event_context_store.visible_identities`; `test_r129_news`.
- line 6 handoff chain, calendar/DST/horizon fixtures, governed enrolment: NOT BUILT.
