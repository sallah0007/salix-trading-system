# R131 skeleton (labelled; two-way trace)
- coverage by authenticated stream and required hull (item 1): `sim_tick_journal.window(source=)`, `expected_hull`, `foreign_rows`; `sim_feed._tick_coverage`, `_tick_verify_effect`; `test_r131_coverage`.
- requirement intent, exact plan keys, scoped empty proof (item 2): `sim_feed.bind_tick_journal`, `TICKINT`, `_tick_entry`, `sim_tick_journal.any_rows`; `test_r131_requirement` (and the amended `test_r130_requirement` test 6).
- storage identity lock, manifest identity, publisher lock (item 3): `sim_tick_journal._ident`, `_lockfile`, `_one_id`, `_snapshot` (journal_id), `publish`/`_dirlock`/`_publish`, `recover`; `test_r131_identity`.
- news dataset contributor (item 4): `news_hub_v2.contributor`, `in_source_set`, `resolve_context_from_store`; `test_r131_news`.
- NOT BUILT: items 5 and 6 (calendar/DST/horizon, 2742 H1, 42 H1/H4 pairs, 13 long bars, windows 6/7/12, clock edge fixtures; registered requester/issuer handoff chain), quiet-context recheck after event 19, adapter window inventory, partitions, batch verify, governed enrolment.
