# R130 skeleton (labelled; two-way trace)
- requirement record and rebind (items 1-3): `sim_feed.bind_tick_journal`, `_tick_entry`, `_check_source_contract`; `sim_tick_journal._mint_id`, `anchor`; `test_r130_requirement`.
- cross-process effect fence (item 4, proposal): `sim_tick_journal.fence`, `_appending`; `sim_chain._Section` / `SimChain.add_fence` (every coordinator hold); `sim_feed._tick_fence`, `_tick_verify_effect`, `_effect`; `sim_route.live_ticks`; `sim_ml_feed`; `sim_ml_standalone` (put under `chain.hold`, `tick_check`); `test_r130_fence` (real child processes).
- provenance and foreign rows (item 5): `sim_tick_journal.verify_offer`, `foreign_rows`; `test_r130_provenance`.
- news source set and contributors (item 6): `news_hub_v2.contributor`, `in_source_set`, `window_inventory(source_set=)`, `resolve_context_from_store`; `context_delivery.bind_event_context(scope_required=)`; `test_r130_news`.
- adapter window inventory: NOT BUILT, pinned held: `test_r130_adapter`.
- line 5/6 P1 dependency fixtures and handoff chain, partitioned alternative, contributor merging, governed enrolment, batch verify: NOT BUILT.
