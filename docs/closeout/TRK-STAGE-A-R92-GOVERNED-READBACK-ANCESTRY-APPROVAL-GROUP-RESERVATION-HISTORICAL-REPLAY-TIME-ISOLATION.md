# TRK-STAGE-A R92 — governed readback fields and a strict synthetic provider, pinned FW ancestry, durable approval group reservation and preflight, commit-authority membership and historical replay, per-thread SIM time, ten-case persistence map

Scope: draft #413 over `86bcb77b` (R91), stacked on #409/#408; #407 Step 1 scope; #412 excluded; Step 2 OPEN. SIMULATION only; strict opt-in; synthetic inputs; `qualified` stays False (SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED); no default policy, production wiring, schedule, retention, backfill, H4, group 23 field or gate change. DERIVATION_CLASS = CODER_AUTHORED_EXECUTION (runs) / CODER_AUTHORED_READING (reads). No Manager conclusion is used as evidence.

## 0. Read limits
- Reconciled first: local = origin = `86bcb77b`; #413 open draft; R91 return and R68 §4.1 (R91 snapshot kept whole as 4.1-R91) preserved.
- **No Drive source was opened in R92.** Every source pointer in the brief (Build Plan §5.5A and TR-07/09/10/11/14 §§28–29, Matrix V5, Registry §8 ADD-1 §14, Connected V0.38, FW Core, ML V1.16 §21A, Parent V1.2, Annex, Composer V9 §27) is MANAGER_CLAIM. Repository code and tests were read directly.
- The Manager's later Manager-run reproductions inside this commission (commit authority tampering, float decision time, missing desk, revoked replay, R86 test_6 mechanism) were each RE-RUN or re-derived here before any repair; none is used as evidence.

## 1. Classification (reproduced / disproved / repaired / model only / still held)
| Item | Result | Dependency |
|---|---|---|
| A readback fields (prediction 61/True, train window 61–62, EURUSD, class UNKNOWN, alien field) | REPRODUCED on R91 in both worlds, REPAIRED (strict `<`, exact types, closed field set, extension prefix `X_` digested) | none for the SIM; a real governed field list/clock domain is unappointed |
| A strict provider (hash-chained observations, carried anchor, resolved at use, restart) | REPAIRED as a SYNTHETIC provider, MODEL ONLY as a source | real predictive/clock/custody roles unappointed |
| A R56 relation reads only five fields (event 100: 99/100/101/123 all pass) | REPRODUCED, characterised; the SIM check, not R56, refuses | R56 owner |
| A eight combinations with the actual learned construction and separately carried anchors (live and new process) | DEMONSTRATED: only AAA and BBB pass | R91's `feed(False)`+lambda table kept as a separate control |
| B pinned ancestry graph, three agreeing derivations, wired into the real consume | REPAIRED (augmented path); MODEL ONLY as an ancestry source | no completeness witness is named by any source |
| B standalone consume through `MLConsumerPath` | STILL HELD: the composition accepts only ML_FW_AUGMENTED generations (pre-existing gate); standalone proven by the classifier and the Feed leg only | ML owner |
| C commit authority `[-1,'']`, `[999,0..]`, `[old,'f'..]` read VERIFIED | REPRODUCED, REPAIRED (exact durable-log membership and order) | none |
| C float decision time (60.0) with recomputed commit hash VERIFIED | REPRODUCED, REPAIRED (typed comparison) | none |
| C missing desk: INCONSISTENT but `effects()` (1,1) | REPRODUCED, REPAIRED (`effects()` counts only a VERIFIED history; the raw `read()["effects"]` is a labelled claim) | none |
| C revoked program: cold read VERIFIED but replay of the COMPLETED request threw | REPRODUCED, REPAIRED by chosen semantics (below) | Manager decision on the semantics |
| C `row_id` / `readback_digest` label edits read VERIFIED, retry refused | REPRODUCED; LABELLED self-consistent-only in `read()["evidence"]`, not claimed independent | external witness of the callback |
| C CLI bootstrap: independent prior witness vs self-consistent old prefix | DEMONSTRATED: the prefix opens alone, is refused against the independent witness | the witness must be held outside the directory |
| D preflight (R91 calculated 113.0 then refused) | REPRODUCED, REPAIRED (peek of calculate grant, persist and override ids and the two-role rule BEFORE evaluation; live recheck kept at the effect); standalone `calculate` refuses an id claimed for another use | ASSUMPTION (not adopted policy): a CALCULATE approval is a grant that a standalone calculate does not consume |
| E raw (X,Y)/(Y,X), (DA,OV)/(DB,OV), derived 113/993 with shared override | REPRODUCED on R91, REPAIRED (durable indivisible group reservation) | none |
| E two OS processes | NOT POSSIBLE: the only adapter is in-memory; the crash cases inject the store error at the exact write (same durable state) | a file/DB adapter |
| F C1 four routes with the union, freshness both ways, None/'' issuer | RE-RUN; None/'' issuer REPRODUCED as accepted in the MODEL when explicitly granted and recorded (characterised, not closed) | runtime activation (not authorised) |
| G R86 write_interval test_6 | CONFIRMED MECHANISM (shared clock reset between two writers; both assemblies), REPAIRED in the fixtures (per-thread governed time); historical attribution of the one loaded-run failure UNKNOWN | none |
| G ten deleted R90 persistence cases | all ten mapped and re-covered (`test_r92_persistence_map.py` docstring) | none |
| G arithmetic corpus | 24 + eight controls unchanged; seven families vs eight controls explained; table pinned; retry after rejected push; literals 113/993/1106, 11/21/32, same output distinct provenance | D4/Parent reserved |

## 2. Chosen semantics (stated, for Manager decision)
- **Pure history** (`read`) never needs current authority and reports which parts are recomputed and which are SELF_CONSISTENT_ONLY or NOT_CHECKED.
- **Exact replay of a COMMITTED request** is historical: zero writes, `replayed=True`, no current-authority requirement (this restores the R90 expectation; R91 threw `SIM_EFFECT_PROGRAM_REVOKED_HELD`).
- **Every fresh effect** (a new request, or completing a prepared-but-uncommitted record) needs CURRENT authority; there is no relaxation (tested under revocation).
- **E reservation**: exclusive ids are reserved in one sorted order with an owner token under `sim-recording/reserve/`; a loser releases only what it holds; CONTENDED (retryable, a live reservation) is distinct from REUSED (a committed claim). A crashed claimant's reservation has no lease (no clock source): only its own exact retry releases it.

## 3. Intentional changes to earlier assertions (each documented)
- `test_r86_write_interval::test_6`: the single `evaluations == baseline` equality is split into settled-phase evaluations equal to the baseline and at most one pending attempt per writer (3 is a legal interleaving; the shared-clock reset made it 4).
- `test_r89_approvals::test_6` (put numbering now counts the two reservation puts), `::test_8` (a loser meeting the winner's LIVE reservation is CONTENDED, after the claim it is REUSED), `test_r89_pre_seal::counts` (claims proper, reservation prefix separate).
- Cross-store seal (`sim_feed`): the plan's own reservation keys are part of its audit record.

## 4. Mutation survivors and redundancies (named, not hidden)
- E: removing the SORTED reservation order survives every deterministic schedule tried: safety rests on the owner token and release; the order only removes a symmetric livelock, and a competitor can take over a released reservation before the other observes the contention, so the livelock is not deterministically reproducible here.
- B: the oracle and `closure.derive` overlap (either alone still withholds undeclared FW ancestry); only removing both restores the wrong STANDALONE.
- C1 `fresh` and `union` terms overlap on some states (as disclosed in R91).
- R91 survivors kept: reading the generation from expected.json; the wrapper-replay mutant caught only by the lag-node test; the SIM accepts any learned (model, generation) pair a spec names (the ancestry graph is the R92 check).

## 5. Limits and first broken connection
- Not extended beyond R91: the full coordinator interruption matrix (stage / adoption / last-check authority movement, issuer replacement, ABA) is preserved and re-run, not re-derived; the new C tests add the commit/prepared ordering, typed fields, evidence labels and replay semantics.
- The provider ledger, the anchor, the ancestry pin and the reservation store are SIM fixtures; two equal strings or a different Python object establish no authority, and none is inferred from them.
- Earliest remaining unproved connection: **an appointed, independent source of the predictive readback, the clock domain and the ancestry completeness witness** (owner: Manager/Parent assurance); until then every positive here is SYNTHETIC.
