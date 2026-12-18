# TRK-STAGE-A R90 — non-test FW→ML composition over the Feed Gateway, accepted-basis-bound relation, independent forecast-time records, persisted/cold-rebuildable composition evidence, report/recovery repairs, real two-process CLI publication, remaining matrix

Scope: draft #413 over `0ef3faeb` (R89), stacked on #409/#408; #407 Step 1 scope; #412 excluded; Step 2 OPEN. SIMULATION only; strict opt-in; synthetic inputs. DERIVATION_CLASS = CODER_AUTHORED_EXECUTION (runs) / CODER_AUTHORED_READING (reads). CODER FINDING != SALIX DECISION; NO_STEP_AUTO_AUTHORIZES_THE_NEXT. No merge, close, force, new PR, deployment, real feed, orders, migration, grant, Drive write, archive/R06 search. No policy adoption, qualification or gate change; Batch 1 isolated, Batch 2, D-B/C, SPENT held; A07/P12/QC34 open; D4/TR09, Parent, independent QC, qualification and Owner decisions reserved. Labels: SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED. No Tracker readiness claim.

## 0. Read limits
- Reconciled first: local = origin = `0ef3faeb`; #413 open draft; R89 return and R68 §4.1 (R89 snapshot, kept whole as 4.1-R89) preserved.
- **No Drive source was opened in R90.** Every source pointer in the brief (Matrix V5 §5.5A, Registry §14 ADD-1, Connected V0.38 §23, FW Core, ML V1.16 §21A, Build Plan §§28–29, Parent V1.2, Annex, Composer V9 §27) is MANAGER_CLAIM. Repository documents were read (CODER_AUTHORED_READING) only for B19/TR-15/D3/D16/DG-12 pointers (§5). No private text is committed. Every number is a synthetic SIM parameter; unknown obligations/schedules/retention/backfill/rights/class adoption/real timeframe choice stay HELD and are not invented.

## 1. Baselines reproduced BEFORE each repair (R89 code)
- A (handshake): omitting `consumer_h1` on the strict SIM adapter still gave blockers `()`, qualified False, one dataset link and one generation issue — the Manager's shared Gateway example is a handshake, not an end-to-end path.
- B (triples): of the 8 accepted(A/B)×issued(A/B)×readback(A/B) combinations only AAA and BBB should pass; **ABB and BAA were false passes writing both effects** (the independent readback matched the issued pair while the accepted construction differed).
- C (joint time): Conn(ml_as_of=t, fw_as_of=t), eligible_from=t, resolve as_of=t passed at 60/61/1000 with fence 60 — the three caller echoes were treated as evidence.
- E (report/recovery): cold report 993→1106 / 21→32 with empty values; chained CLI second output 1106; a lagging `issued` flag read COMPLETE_VERIFIED; the four open_mixed variants (i–iv) were not typed; equal-sum observation substitution was undetected.
- F: a FOREIGN operation's audit or issuance record merged into another operation's stores read COMPLETE_VERIFIED.

## 2. Repairs (each with removal/mutation controls; `tests/trk_stage_a/test_r90_*.py`)
- **A/B** `sim_ml_composition.py` (non-test, opt-in; imports no test; AST-checked): one real ML consumer + one Gateway; identities from `Feed._fw_ids()`; Gateway-issued Binding objects; pinned H1 from the final store (`SIM_ML_CONSUME_PINNED_H1_MISSING_HELD`; a different supplied H1 is held); `Feed._expected` (one model, one issuer) supplies the desk refs; independent readback and accepted basis are REQUIRED ports; the relation re-reads the accepted basis at effect time (loss/substitution/mutation after construction and during the callback are held); real `MLConsumerPath.consume`; default `FW_ML` Feed has no H1 carriers and is held; qualified stays False. Legacy relation is labelled `accepted_basis_bound=False`.
- **C** `SimForecastDecisions` (put-if-absent, first writer wins): forecast time before the Gateway source fence is held and never licensed by a record; a forecast time different from the fence needs an exact decision record (request, binding digest, fence, time) else `SIM_AUG_FORECAST_TIME_NOT_INDEPENDENTLY_PINNED_HELD`. **Withdrawn positives (disclosed):** my R89 "consistent later window" positive and the R88 positive at forecast 31 were too permissive and are now held.
- **D** composition evidence persisted in the issuer role (desk record, association/H1 digests, forecast time, generation id, dataset binding id, issuance id, exact effect counts); cold world with ONE new Gateway rehydrates the Gateway-issued bindings through the public replay path (writes nothing to the outcomes role), recomputes expected values from stored finals/pins/issuance, and replays with zero writes; a new effect needs current authority; historical read/replay do not; cuts before/after desk and consume resume to exactly one effect and one evidence record.
- **E** report distinct quantities (stored derived value, per-step values/inputs, projected output); cold equals live; four mixed variants INCONSISTENT with no write; stage-order, step provenance against stored Core observations, exact seal key sets; lagging flag INCOMPLETE `progress:issued` repaired by exactly one progress write, no remint; lost authority holds a remaining effect with no write; real two-OS-process CLI tests (winner/loser both orders, hard crash after claim, kill before claim, foreign destination, byte-identical source).
- **F** `Feed.read` types a FOREIGN audit/issuance record (`SIM_FEED_CROSS_STORE_FOREIGN_*`); two-operation namespaces, ambiguity hold, successive cold generations, corrupted/removed claims, rights expiry before wall time.

## 3. Decision table additions (SIM; synthetic)
| situation | result |
|---|---|
| accepted basis ≠ issued pair (any A/B triple except AAA/BBB) | held, zero effects |
| forecast < source fence | held, never licensed |
| forecast ≠ fence, no exact decision record | held |
| cold world, valid evidence, current basis | replay, zero writes |
| cold world, new effect, authority lost | held, nothing written |
| foreign audit/issuance record | INCONSISTENT |
| partial claim left by a crash | holds every later process, nothing clobbered |

## 4. Mutation survivors (named, not hidden)
- Re-resolve identity comparison in the accepted-basis callback (`issued != … or now.issuance_id != ev.issuance_id`): redundant — issuances are immutable put-if-absent and a withdrawn issuance already fails the first resolve.
- `recording_audit:<id>` missing-name check in `Feed.read`: redundant with the seal comparison (identities and audit expectations are only written with the recorded flag).

## 5. Limits and first broken connection
- **First broken connection:** no module relates the learned accepted feature in the LP rig/Core to the Feed's ML entry/feature. The accepted basis in these tests is an independently supplied port from a different journal; it is NOT derived from an accepted learned construction, and no learned lineage is invented for base7. `upstream_basis.expected_upstream_from_retained` is the intended anchor and is not wired into this composition.
- R56 dataset/generation registries are in-memory with no durable store: a cold process cannot re-observe the link/issue effects; the durable proof is the evidence record recomputed from stored finals, pins and the issuance.
- `compose` is the writer open and re-acquires journal epochs in rows/core; the pure `read` does not.
- Two operations cannot share one world (ambiguity hold by design); derived records are content-addressed and shared across identical content by design; no shared global approval-claim registry exists in the SIM.
- O_EXCL publication atomicity is assumed for a local filesystem only; no network filesystem proof.
- J6/finalize-time values in the composition are synthetic derivations.
- Pointers (repository docs, not Drive): B19 tests (`test_r38_evidence_resolver`, `test_r56_evidence_truth_exact_types`) and TR-15 `test_foundations` were run and passed in R89 and are unchanged; D3 has no normative field table — the provisional representation checks that exist are in `test_r84_typed_assurance`/`test_r90_ml_composition`, with no normative bytes invented; D16 wiring and the B02 resolve_and_bind caller are unblocked only by DG-12 (SUPPLIED_PARTIAL, `TRK-STAGE-A-R63-DECISION-PACKET.md`); owner of all three decisions: Manager/Owner. Corpus `run_binding` closure fingerprint remains a fingerprint of the supplied closure only; it does not prove completeness of the closure.
- C1: design/test only (existing R78–R85 C1 controls unchanged); not adopted, not qualified.
