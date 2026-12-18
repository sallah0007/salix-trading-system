# TRK-STAGE-A R81 — connected SIM value chain, pin/echo repairs, FW/ML matrix, C1 design controls

Scope: draft #413 over `e233ffb8`. SIMULATION only. DERIVATION_CLASS = CODER_AUTHORED_EXECUTION (runs) / CODER_AUTHORED_READING (reads). CODER FINDING != SALIX DECISION. No gate, production, policy, Drive or merge action. No private source text is committed; sources are cited by ID only.

## 0. Read limits (S0)
- Reconciled: HEAD = origin = `e233ffb8`, worktree clean, main `20ef05f7`; read R80 doc, register 7.35, R68 §4.1, R57 map and trace.
- **No Drive source in the brief's list was opened in R81.** Everything taken from them is Manager-stated via the brief (INSUFFICIENT_EVIDENCE for any claim about their text). Manager document positions are Docs startIndex values, not lines.

## 1. Executable SIM chain (new, Tracker-composition-owned: `stage_a/tracker/sim_value_chain.py`)
(Module split: derivation in `stage_a/tracker/sim_value_chain.py`; joint-bound evaluation and the SIM joint source in `stage_a/candidate_s3a/sim_chain.py`, so no default module imports the candidate package: a first attempt that imported it from the tracker module FAILED `test_candidate_default_isolation` and was corrected.)
Core `admit_observation` (sole writer, unchanged) -> `observations_for` -> `ObservationSnapshotAdapter.resolve` -> sealed snapshot -> exact selected payload (re-hashed; matched by `(available_asof, vintage)`) -> supplied decoder + supplied rights port -> typed inputs -> `run_candidate_program_bound_joint` (joint answer from the deterministic `SimJointAuthority`) -> `CommittedRowChain` -> accepted/published row -> FW and ML through the ordinary gateway.
- Proof of dependency: x=110,y=3 -> 113.0 and x=990,y=3 -> 993.0 at the same program/step, in FW `Binding.entry` and ML `MLRow.bindings[0].entry`, with literal expected bits (`test_r81_value_chain` 1-2); distinct data with equal outputs (2); irrelevant future/late data change nothing (3); provenance cites exact admitted bytes (4).
- Supplied vs derived: SUPPLIED = decoder, rights port, watermarks, joint authority, program/ceiling. DERIVED = payload bytes, inputs, value, row input hashes.
- Controls executed with exact codes: joint refusal evaluates nothing (5), rights absent/denied/revoked/not-yet-effective/malformed and decoder hold (6), replay/conflict/incomplete/wrong instrument/half-open/late (7), verifier re-derivation blocks acceptance (8).
- Mutation controls (break, fail, restore): rights state ignored (1 fail), retroactive rights (1 fail); half-open fence, payload re-hash and exact-candidate removal were **NOT caught by the integrated tests** and are now caught by `test_r81_value_chain_controls` (1, 2, 2 failures).
- Joint approval (`test_r81_joint_aba`): ABA gives a new version and sequence; revocation refused with `CAND_BOUND_ARTIFACT_REVOKED` and restore evaluates; empty source -> `CAND_JOINT_PROOF_MISSING_HELD`; no evaluator call after refusal. LIMIT: the SIM joint answer is self-asserted by the evaluating process; no second registry, no separate-read fallback.

## 2. Repairs
- F03/F04 (`test_r81_request_pin`): `accept_build_start` and `quant_intake_adapter` compare pinned order fields (schema version, candidate identity, delivery contract, outcome access, family reference) by canonical bytes, contradiction-only; omissions and legacy orders unchanged; no key is created in an output lacking it. Mutations: 3 removals fail 1/4/2 tests.
- F05 (`test_r81_typed_program_echo`): `_program` requires exact type and equality of the echoed `ref_type/target_id/target_version/target_hash`, reads each attribute once, and rechecks in the use phase. Golden corpus identity is separate candidate evidence (`golden_corpus_evidence`); the governed gate and certificate bytes are unchanged; no assurance awarded. Mutation: exact-type check removed fails 3.

## 3. FW/ML matrix (`test_r81_fw_ml_matrix`)
`Composition.deliver(snapshot=)` vs `Composition.deliver_ml` (no snapshot parameter, asserted) are distinct from `MLConsumerPath.consume(snapshot=)` (covered by R53 harnesses, not re-implemented). Exact snapshot delivers the same row to both; early/other-instrument snapshot gives `NON_DELIVERY`; **missing snapshot delivers (optional-check gap)**; replay unchanged; unpublished window denied to both. Ancestry via `closure.derive` and `receiver.check_generation`: indirect/transitive FW ancestry fails standalone with exact reasons, administrative-only edge permitted, declared augmented is not clean standalone, unresolved/cyclic/incomplete is a hold. **Observed gap:** a late-admitted bar with earlier availability re-selects the past (test_3b); the Core stores no admission time.
Strict-settlement shortcut OFF (R80 synthetic 54/60/2/1/62). Strict harness repaired (final-store recovery after re-wire); exact outcomes asserted; blank store gives `IntegrityFailure` (a harness defect, not a runtime defect).
Not done: combined one-row-three-consumers world; recording-approval vs formula-approval schedule/retention/backfill exercises (no adopted policy; held); mutant 83 and the 33 §27 classifications are preserved from R80 and were not re-run as new cases.

## 4. C1 (design/tests only; no runtime change)
`test_r81_c1_reference_model`: pure model of C1-B vs actual behaviour on the four strict routes; divergence set pinned exactly (historical: cut-before after restart; twins: that and the stale writer's late requirement). Mutation of the model fails 4. `binding_defect` does not exist in the Core: the owner/validator test is HELD.
`test_r81_saved_journal_reopen`: disposable images at three commit boundaries reopen WITHOUT readmission; observations, derived value 113.0, stored row and both durable decisions equal; originals digest-identical. A consistent earlier prefix reopens cleanly and is indistinguishable without an independent witness; a missing journal record gives typed `IntegrityFailure`; a corrupted record surfaces as an UNTYPED `json.JSONDecodeError` (reported). Not done: a full second Composition/Gateway built over an image (INSUFFICIENT_EVIDENCE for end-to-end delivery from an image).

## 5. Reported gaps / first broken edge
No production caller of `admit_observation` or the adapter; rights evidence has no Core field; missing H4 parent does not hold an H1 snapshot; payload candidate not additionally pinned by the sealed resolution's cid; verifier re-derivation shares the program runtime; `deliver_ml` has no snapshot input; joint answer self-asserted; corrupted-record error untyped; late-admission re-selection. Owners: Manager (adoptions: rights, joint source, cadence/retention, binding validator); Coder (typed error, optional-snapshot check proposals).

## 6. Ten lenses
Software Architecture YES; Distributed Systems YES (reopen, ABA); Data Lineage YES; Quant Research NA (no strategy claim); ML Engineering YES; Market Data YES; Rights/Compliance YES (supplied port only); Governance Currentness YES; Adversarial YES; Falsification YES.
