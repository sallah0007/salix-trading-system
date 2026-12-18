# TRK-STAGE-A R91 — accepted learned construction in the opt-in SIM, fenced decision-to-write adoption, exactly-once durable effects, strict evidence reads, CLI record verification, C1 union, arithmetic controls

Scope: draft #413 over `4cba8256` (R90), stacked on #409/#408; #407 Step 1 scope; #412 excluded; Step 2 OPEN. SIMULATION only; strict opt-in; synthetic inputs; `qualified` stays False; no default policy or production change. DERIVATION_CLASS = CODER_AUTHORED_EXECUTION (runs) / CODER_AUTHORED_READING (reads). CODER FINDING != SALIX DECISION. Labels: SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED. No Tracker readiness claim.

## 0. Read limits
- Reconciled first: local = origin = `4cba8256`; #413 open draft; R90 return and R68 §4.1 (R90 snapshot, kept whole as 4.1-R90) preserved.
- **No Drive source was opened in R91.** Every source pointer in the brief (Matrix V5 §5.5A, Registry §14 ADD-1, Connected V0.38 §23, FW Core, ML V1.16 §21A, Build Plan §§28–29, Parent V1.2, Annex, Composer V9 §27) is MANAGER_CLAIM. Repository documents and code were read directly.
- The Manager accepts R90's withdrawal of the time positives for the SIM contract: no universal time ordering is adopted from fixtures; the strict time-order guard below is an ADDITIONAL SIM check, not a clock policy.
- No invented governance, mapping, field or clock policy. No real predictive, clock, registry, approval or witness source.

## 1. Baselines reproduced on R90 BEFORE each repair
- **A** the Manager's probe needs monkeypatching and a `FeatureJournalSet` handle; that handle ACQUIRES an epoch and changes `SIMULATION/head/...` even during a read (confirmed). A foreign construction was held `EXPECTED_BASIS_UNAVAILABLE`.
- **B** with `accepted_upstream=lambda: state[0]` both effects (1,1) were written when the readback changed the pair, revoked the program, or revoked-and-restored it; likewise `HOOKS['before_consume']` revoke / revoke-restore; removing the issuance during readback raised NO_ISSUANCE AFTER both writes; a pre-existing revocation held but wrote the desk record.
- **C** cumulative registries [1,1] after Stop at `after_consume`, then [2,2] after the retry; changing only `row_id` made a second pair.
- **D** foreign-model readback, raising readback, `ELIGIBILITY_AS_OF_T=999` and `feature_view={}` all REPLAYED; `-z` key rename, body `row_id` change, alien `model_id`, `effects` True/1.0, `qualified=0` read VERIFIED; an array raised AttributeError.
- **E** `expected.json` generation edited to 44 gave next generation 45; `report.recorded`, `source_witness_hash` of nines and `source_images_sha256` {} still reopened COMPLETE_VERIFIED and resumed.

## 2. Repairs (each with removal/mutation controls; `tests/trk_stage_a/test_r91_*.py`)
- **A** `sim_learned.py` (non-test, opt-in): `LearnedSpec`, `AnchorLedger` (the original pipeline outcome digest, kept INDEPENDENTLY and carried separately across a restart), `read_construction` over `upstream_basis.expected_upstream_from_retained` with a DIRECT `ObjectStoreJournal` handle and no `acquire_epoch` (a proof read changes no byte), `causality_problems` (explicit time-order and cycle guard). Neutral base7 gets NO learned construction and is labelled caller-supplied. Config `learned` and `issued` are opt-in; defaults unchanged.
- **B** `sim_ml_composition.py` rewritten: an immutable decision snapshot (accepted key/construction, authority epoch/rights/program/ceiling, Gateway finals/H1, view, causal event, eligibility, issuance) is taken first; the REAL consume runs on disposable registries; ONE adoption section (coordinator `hold()`) calls every callback FIRST and rechecks the decision AFTER, then writes desk, prepared, commit. Refusal writes nothing (exact before/after snapshots).
- **C** the durable effect store: a prepared record (real link and issue snapshots) then a commit marker, under an identity derived from the ACTUAL row content, dataset, generation, event and operation; `row_id` is a frozen request label, not identity. Exact retry replays, a prepared-only interruption completes with ONE write, a conflicting row is a typed hold.
- **D** `read()` is pure and never a retry; closed field sets, exact types, recomputed identity/desk/decision/effects, authority epoch/digest present in the durable authority log; incomplete PREFIX (completed once) is separated from loss AFTER commitment (held); foreign/renamed keys hold.
- **E** `verify_expected` in the CLI: closed field set per kind, generation DERIVED from the hash-bound witness id (explicit base offset 0, the id must name its own prior link), stored prior link compared with the witness, `source_images_sha256` shape-only and DISPLAY-ONLY, stored report fields compared with the reopened world, typed holds on a swapped/foreign witness and a non-object record, separate `historical_status` and `invocation_status`. Approval reuse across two operations (shared SIM claim domain, two restarts, same-ID retries) and revoke/restore through a second handle are tested.
- **Replaced test file:** `test_r90_persistence.py` (the R90 two-key persistence tests, 8 of 10 incompatible with the prepared/commit design) is removed; its protections are re-expressed in `test_r91_effects.py` (strict records, prefix versus loss, renamed keys) and `test_r91_adoption.py`. The receipt and map lists were updated accordingly; this is a disclosed REMOVAL, not a silent one. `test_r86_feed.py` has one expectation updated (a tampered image is now a typed JSON hold on stdout instead of a traceback).
- **F** `test_r88_c1_obligation`: union of recorded kinds and Core required coverage before success (design/test only). The R88 model passed recorded (ROWS,SEGMENTS) with covers (ROWS,); that cell is now refused; a valid ROWS-only is preserved; all 2x4 cells follow a set rule computed independently of `use`.
- **G** eight supplied synthetic arithmetic controls in a separate list next to the frozen 24 (seven mutants x three placements = 21 runs, each with a removal control); `sim_incremental.RetrySafeIncremental` (opt-in wrapper) and the characterisation of `IncrementalEvaluator.push`.

## 3. Decision table (SIM; synthetic)
| situation | result |
|---|---|
| issued/accepted/readback not all equal (six of eight) | held, zero writes, live and cold |
| AAA and BBB | 3 records, effects (1,1); cold reopen replays 0 writes |
| readback or accepted basis changed, revoked, revoke-restored, issuance removed during a callback | held, nothing written |
| interruption after prepared / before commit | one real effect set; retry writes only the commit |
| row-b (same history, other label) | typed hold, no second pair |
| key renamed / body field changed / alien field / True,1.0 / array | INCONSISTENT, a retry holds typed, no write |
| expected.json generation, prior link, report field edits | typed hold on reopen and resume, nothing written |
| two-operation approval reuse | REUSED, claims unchanged |

## 4. Mutation survivors and redundancies (named, not hidden)
- E: reading the next generation from `expected.json` instead of the derived one survives: `verify_expected` already rejects any record whose generation differs from the derived value (redundant, kept as defence in depth).
- F: with the new `union` term the old `fresh` removal control no longer lets its case through; the test now removes both (second guard for the same case).
- G: three of the first-attempt mutants were already killed by the frozen 24 (reciprocal truncation form, subnormal multiply truncation, broad sign-keeping); the controls use the narrower mutants that only the supplied cases catch.
- Anchor handling: replacing the anchor lookup with an equivalent function is not a distinct mutant; the missing/empty/wrong ledger cases are the protection.

## 5. Limits and first broken connection
- The readback supplier remains test-supplied; "independent" means independent origin by object identity only. No real clock, registry or witness exists.
- R56 dataset/generation registries are in-memory: a crash between the real consume and the prepared put loses the staged objects (nothing durable or visible) and a retry re-stages; there is no transaction across the issuer role and the production registries. A thread that mutates the issuer/Gateway stores without the coordinator between the final recheck and the first put is not fenced.
- The SIM accepts any learned (model, generation) pair the spec names; FW ancestry classes (direct, transitive, unknown, undeclared) are NOT modelled and are not claimed.
- `IncrementalEvaluator` reuse after a refusal poisons the instance (reproduced); both shipped callers build a fresh instance per call, so this is a LATENT property, not a production defect. No change was made to production code.
- A directory with no supplied trusted anchor certifies only itself; `source_images_sha256` cannot be re-verified (source generation bytes are not retained).
- Closure-state fingerprint limit: a corpus digest shows which cases ran, not that an implementation is right outside the corpus.
- **First broken connection:** the learned construction is now bound to the Feed's accepted run inside the SIM, but no source exists for the real readback/clock supplier, and the FW ancestry classes above are not connected.
- Pointers (repository documents, not Drive): D16 wiring and the B02 resolve_and_bind caller are unblocked only by DG-12 (SUPPLIED_PARTIAL, `TRK-STAGE-A-R63-DECISION-PACKET.md`); B19/TR-15 tests are unchanged; D3 has no normative field table, provisional checks only; C1 remains design/test only (not adopted, not qualified). D4/TR09, Parent, independent QC, production appointments and Owner sign-off stay reserved; Registry Batch 2/D-B/C/SPENT held; A07/P12/QC34 open; SALIX AI separate.
