# R114 skeleton (labelled; two-way trace)
Each row in the closeout table maps defect -> cause -> why tests missed it -> upstream callers / reverse consumers -> old failing test -> repair -> removal control. Items marked NOT BUILT in the closeout have NO code and are not claimed.
- validity: callers `sim_settled_parent.verify_stored`, `gate`, `validity`; consumers: Feed._integrity, strict profile V6.
- preflight: callers `Feed.resume`, `MlFeed.resume`; downstream effects it now precedes: `r.use`, `_resume_pipeline`, ML row build, parent issue, receipts.
- package / verifier / delivery: `sim_daily_package.build`, `ConsumerLedger`; downstream: none in the connected path (package level).
- expectation: `sim_route._delivery_problems` <- `Route.use` legs.
- recall: `RecallRegister` standalone (package level).
