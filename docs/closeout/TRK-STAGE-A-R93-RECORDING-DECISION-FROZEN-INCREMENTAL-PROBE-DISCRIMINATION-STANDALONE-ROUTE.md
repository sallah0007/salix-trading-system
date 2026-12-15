# TRK-STAGE-A R93 — cross-process recording output-key decision, frozen RetrySafeIncremental, probe discrimination, authority/time combinations, separate standalone SIM route, C1 issuer model guard

Scope: draft #413 over R92 `e045ae60`, stacked on #409/#408; #407 and R91 `86bcb77b` preserved; #412 excluded. SIMULATION only; strict opt-in; synthetic inputs; `qualified` stays False (SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED). No merge/close, force push, history rewrite, migration, governing write, grant, qualification, adoption, live trading or gate change. DERIVATION_CLASS = CODER_AUTHORED_EXECUTION (runs) / CODER_AUTHORED_READING (reads); nothing here is INDEPENDENTLY_DERIVED. Preserves the R92 closeout §§0–5.

## 0. Read limits and corrections
- Reconciled first: local = origin = `e045ae60`, tree `5c062b31`; #409 `e463037b`, #408 `118ebaa1`, main `20ef05f7`: all as pinned. No intervening work.
- **No Drive source was opened in R93.** Every source pointer in the commission is MANAGER_CLAIM. Repository code, tests and the R57/R68 records were read directly.
- **WITHDRAWN (my error):** R92 §1 E said no cross-process adapter exists. `stage_a/storage/file_object_store.py` is a flock-serialised Linux cross-process TEST adapter (`put_if_absent`, `put_if_match` with etag, `list_prefix`). R92's two-process claim was wrong and is replaced by the spawn tests below.
- **WITHDRAWN (my expectation):** that completing a prepared record after revoke-then-restore across a restart is held. Across a restart the restored state IS current joint validity; the completion runs once under the later epoch. The in-run ABA between staging and adoption IS held (before any write). Both are tested.

## 1. Classification (reproduced / repaired / model only / still held)
| Item | Result | Dependency |
|---|---|---|
| S2 recording race, two OS processes (spawn, FileObjectStore, barrier before first insert after an empty read; XAUUSD H1 F1 v1 sv time20, A=113 B=993, paused (15,20)) | REPRODUCED on R92: SIX claims, reservations C,C,R,R. REPAIRED: a per-output-key DECISION record binds one recoverable decision before any irreversible claim; fixed system ends 3 claims, C,C, decision C, like the serial conflict and the identical retry | none |
| crossed X,Y / Y,X ON_DEMAND and PAUSE_OVERRIDE at time 15 | REPRODUCED/REPAIRED: one winner either order | none |
| CAS control (same etag) | one winner each direction | none |
| `os._exit` crash cuts 0–8 (A first / B first, then the other writer, then the cut writer's retry) | final state always 3 claims, 1 value, decision C, no live R. Cuts 1–3: another writer takes over and wins, the cut writer's leftover R is released; cuts 4–6 (claims begun): competitor CONTENDED, owner's retry completes; cut 7: competitor CONFLICT, retry settles the decision | none |
| fresh-handle AB vs BA byte/etag comparison, no orphan loser claims, no stranded R | DEMONSTRATED | none |
| STILL HELD (S2) | a K-state owner (claims begun) that never retries leaves competing different-value writers CONTENDED indefinitely | recovery owner / lease / roll-forward decision (Manager); I did not invent one |
| S1 RetrySafeIncremental caller edit | REPRODUCED (q=div, lag; swap `m.data` to mul, push 1/0, restore, 8/2 and 6/3 gave 27,16 not 3,4; nested `q.op` edit gave 3,0,16). REPAIRED: deep-copied re-validated Manifest and deep-copied accepted rows, RLock, rebuild only from frozen rows into a fresh evaluator, installed only on full success; failure leaves `_inner=None` and the next push retries the whole rebuild (typed `SIM_INCREMENTAL_RECOVERY_FAILED_HELD`); removal control reproduces 3,0,16 | the shipped per-call evaluators are a separate path |
| S1 probe independence | REPRODUCED: `probe_for(encode_manifest(Inc().man()))` is zero in both columns at rows 3,5,14,18,25,31,36,44,47; reversing div operands (four patch placements) leaves the original probe CERTIFIED, verifier PASS, identical hashes, DOMAIN_FAILURE. Kept as a refusal receipt. ADDED: successful component paths num=[9,8,6] den=[3,2,3] give binary64 3,4,2; positive transform over 48 rows gives 36 differences per altered path only; agreement restored after the faults are removed | repeated trivial input under five labels is NOT genuine corpus evidence; no certificate promotion |
| 24+8, seven families, 113/993/1106, 11/21/32 | kept | D4/Parent reserved |
| P1 authority (SIM historical semantics accepted by Manager) | `Result.basis` = `HISTORICAL_RECORD_NOT_CURRENT_USE` for an exact replay of a COMMITTED request (zero writes), `FRESH_EFFECT_UNDER_CURRENT_AUTHORITY` for a fresh effect. Tested: revoked, missing desk, forged authority, float time, changed readback, ABA, cut before/after commit; external anchor and prefix rollback controls kept | `effects()` has no production or Feed caller (test-only), rechecked |
| P2 market time | time isolation, cold recovery, both clock orders, learned source timing, pending-vs-settled and the real input trace retained and re-run | clock domain is unappointed |
| P6 standalone SIM route (NEW, `sim_ml_standalone.py`) | a SEPARATE opt-in route: ML-only world built with every FW-side class poisoned BEFORE initialisation, no FW final/desk/predictive issuance fabricated, real `MLConsumerPath.consume` with no upstream forecast relation; ancestry passed PER CALL (never an instance field), classified before the effect, bound into the durable request, rechecked at the effect boundary, re-checked on replay (changed pin/graph held); fresh effect needs current authority under the fence, replay is historical. The augmented guard is untouched and still holds ML_STANDALONE | see §5 barrier |
| C1 model guard | separate `guarded_use` model for None, empty, wrong, revoked and stale-epoch issuer even when explicitly granted; the R92 characterisation (unguarded accepts None/"") kept; four routes, durable ROWS+SEGMENTS before interruption, stale verification keeping coverage, fresh proof at fenced promotion, mixed applicability/scope/clean replay exercised. DESIGN/CONTROLS ONLY, no runtime activation | activation not authorised |

## 2. Retention and rights decision table (no schedule, no default policy)
| Decision | Options | Needed from | Status |
|---|---|---|---|
| retain the output-key decision record | keep with the derived record / retire after C | Manager | HELD, nothing retired here |
| retain claims and reservation X tombstones | keep / compact after settle | Manager | HELD |
| a reusable period grant | reusable until revoked (kept) / single use | Manager/Parent | kept as reusable; no blind release or overwrite |
| K-state recovery | recovery owner / lease / roll-forward | Manager | HELD, no clock source exists |
| rights on recorded derived output | per-source rights decision | rights owner | HELD |
| real durability | fsync / exactly-once raw | storage owner | NOT CLAIMED: the fixture is a test adapter |

## 3. Intentional changes to earlier assertions
- `test_r89_approvals::test_6`: interruption put number 4 to 5 (reserve x2, decision, claim 1, claim 2).
- `test_r89_pre_seal::counts` excludes both the reservation and decision prefixes.
- Cross-store seal (`sim_feed`): the Feed's own decision key is part of the plan's audit record.
- `Result.__init__` (sim_ml_composition) gains `basis`.

## 4. Mutation survivors and removals (named)
- S2 deliberate removals each fail `test_r93_recording_processes.py`: whole gate dropped (reproduces R92's 6 claims), K-move, takeover, `_release_own`, C-settle (4 tests), same-cd shared rule.
- P6 removals each fail: effect-boundary authority recheck, ancestry recheck, replay request compare, source required, record consistency check; the ancestry recheck first SURVIVED and `test_14` (in-place graph edit after the first check) was added to kill it.
- Survivors carried: C1 `fresh`/`union` overlap (R91); oracle vs `closure.derive` overlap (R92).

## 5. Limits, barriers and first unproved link
- **P6 barrier (exact):** the Feed's plan, seals, `read()`, `report()` and predictive issuance are FW+ML-bound (`sim_feed.py` `kinds=("FW","ML")`, `_expected`, `issue`, `check_cfg` closed key set). A standalone FEED needs a Manager decision on what its recorded/issued stages are; the standalone route here is a consume route over an ML-only world, not a Feed. There is no predictive provider for standalone (no FW readback exists), so the strict provider is NOT APPLICABLE and not counted as connected. Prediction 61/True for forecast 60 stays held; AAA/BBB only of the eight combinations (augmented route).
- The FileObjectStore, ledger, anchors, ancestry graph and pins are SIM fixtures; no real fsync, exactly-once-raw, authority or ancestry source is claimed.
- Earliest unproved connection: **an appointed, independent source of the predictive readback, the clock domain and the ancestry completeness witness** (Manager/Parent assurance), and the K-state recovery decision.
- No self-approval: nothing here clears A07/P12/QC34, D4/TR09, Parent, independent QC or Owner sign-off.

## 6. Pins, commands, skips, blocker (stated once)
- Runtime head `e1075465bf50df436bd7cbf7654ab1ef7ace23d1` (R93 code and tests); evidence head `fdbd04f47947926eded9e3ed0d64039b6f81cf31`, tree `8db02fe3495957d424ecd0153d1034655707cd09` (receipts, regenerated map); the later documentation commits (this note, R68 records, register 7.48, `test_r68_records.py`, regenerated map) change no `stage_a/` file. Hosted results and the tested-checkout vs final-tree comparison are reported separately on the actual final head.
- Row receipt `tools/r57_row_receipts_13dec.json` sha256 `faa958709781c7ee55dbf3c6ca1631fd1a125b40086a4e54121b51fc26cbba27`: 2,768 collected, 2,767 passed, 1 skipped, 242 subtests (212 files); candidate receipt `tools/evidence/r93_candidate_receipt.json` sha256 `606fc9ea3dc50130b7b0568e33b960e601b9bf313b3fe7c272e6ce7454b8b943`: 758 collected, 758 passed, 142 covered files. Both verified with the existing `verify` commands; raw evidence under `tools/evidence/` (`r93_candidate.junit.xml`, `r93_candidate.collect.txt`, `r57_row_receipts_13dec.junit.xml`, `r57_row_receipts_13dec.collect.txt`).
- Skip identity: `test_r57_r06_pa_edit.RealBytes.test_real_original_and_case_table` (the R06 real-originals case, held, as in R92).
- Commands: `python -B -m pytest tests/trk_stage_a/test_r9[123]*.py -q -rs`, the affected R80–R93 tests, `tests/trk_stage_a`, `--collect-only`, and the full suite with `--junitxml`, each with `-p no:cacheprovider`; receipts by `tools/r57_row_receipts.py` and `tools/r70_candidate_receipt.py` per their existing command records. Environment: Linux, Python 3.13.18, pytest 9.1.1.
- Test hygiene: the six `test_r93_*` files and `r93_proc.py` hold no constant-condition branch and no sub-test construct (grep clean).
- Self-review (ten lenses, YES unless stated): software architecture, distributed systems (two-process FileObjectStore, crash cuts, CAS), data lineage, quant research (probe discrimination; NO promotion), ML engineering (standalone route), market data (time isolation, retained), rights/compliance (decision table, nothing adopted), governance currentness (records rolled, no gate), adversarial, falsification (removal controls, survivors listed). NA: none.
- **Genuine blocker (once):** the K-state recovery decision (§1 S2, §2). Recommendation: the Manager chooses a recovery owner, a lease or a roll-forward authority; until then an owner that never retries leaves competing different-value writers CONTENDED, which is the safe direction (no overwrite). Owner: Manager.

## 7. R94 corrections (dated 16 December 2026, Sydney; §§0–6 above are preserved unchanged)
- **§3 omitted a change.** The R93 edit to `tests/trk_stage_a/test_r90_matrix.py` (the decision key is shared by design, so the disjointness assertion excludes `sim-recording/decision/`) was not listed in §3; it is an intentional change to an earlier assertion, named here.
- **§6 file count.** The row receipt covers **211** files, not 212 (recounted from the receipt's `files` list; R94 reports 217 after adding the six `test_r94_*` files).
- **§6 receipt date.** The row receipt carries `date` 2026-12-14, but the JUnit it binds was produced on 2026-12-15 (Sydney). The R94 receipt carries the JUnit's own Sydney date (2026-12-15); the R93 receipt keeps its recorded value as history.
