# R132 skeleton (labelled; two-way trace)
- versioned timing registry (item 1): `sim_timing_rules` (Registry.append/preview/rollback/resolve/wall_to_utc/provenance, `verify_facts_timing`, `diff_entries`), `sim_feed.bind_source_facts(timing=)`; `test_r132_timing`.
- due-schedule lookback suffix (item 2): `sim_daily_package.build` (`_due`, feature-level checks); `test_r132_due`.
- clone successor rule (item 5): `sim_tick_journal._publish`, `recover`, `_parent`, `_put_parent`, `_set_parent`; `test_r132_clone`.
- typed news source set (item 6): `news_hub_v2.resolve_source_set`, `in_source_set`, `resolve_context_from_store`, `check_dimensions`; `context_delivery_wiring.store_resolver`; `test_r132_news`.
- degenerate empty basis (item 4 part): `sim_feed.bind_tick_journal`; `test_r132_basis`.
- race reader (item 7): `tests/trk_stage_a/test_r130_fence.done`; `test_r132_reader`.
- NOT BUILT: items 3, 4 (routing/inventory/proof), 5 epochs and shared authority, 6 recheck and relationship.
