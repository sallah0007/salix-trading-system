# R118 skeleton (labelled; two-way trace)
Each row in the closeout table maps defect -> cause -> why previous tests missed it -> upstream callers / reverse consumers -> old failing test -> repair -> removal control. Items marked NOT BUILT have NO code and are not claimed.
- time source (item 1): `DurableAttemptTime.verify` / `mint` <- `RowAcceptor.accept`, cold compose in `sim_feed` / `sim_ml_feed`; test child `r115_restart_child` (R118_DAMAGE).
- guard identity and association (item 2): `StrictReturn._guard_duty` (`_own`), `order_authority.issue_order` (`_same_association`), `intent_check`, `claims._with_associations` (`_coherent`); callers: strict return, `build_gate`, `quant_intake_adapter`.
- typed records (item 3): `SimFwMlConsume.consume` (`_tsame`), `_validate_prepared`, `read`, `SimMlStandalone` identity compare.
- plan shape (item 5): `SettledParent._check_membership_map` <- `preflight_stored` <- `Feed.resume`, `MlFeed.resume`.
- ledger (item 7): `ConsumerLedger.evidence` (order/conflict, callback identity), `replay` (typed package fields).
- items 4, 5 (rest), 6, 7 (rest), 8: NOT BUILT / INSUFFICIENT_EVIDENCE (see the closeout document).
