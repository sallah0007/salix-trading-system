# R57 Registry contract package (CANDIDATE REVISION 7, specification only): one conditional effect, bound evidence, characterized legacy limits

```
STATUS      = CANDIDATE PROPOSAL, revision 7. Not adopted. Not a SALIX decision (CODER FINDING != SALIX DECISION; NO_STEP_AUTO_AUTHORIZES_THE_NEXT = TRUE).
SUPERSEDES  = revisions 1-6 (rev 5 = c33faecabe471b85f653e33aa220409d195a40a9, Manager verdict AMEND; rev 6 = a4d00cbb02d18d0f24b3c7a4cc2b8a1cbd3cbf5c, whose code corrections C-1 and C-2 the Manager kept). They stay in git history and are not operative.
COMMISSION  = "official Registry rules first" (settled, not re-asked). Trading SALIX Tracker Step 2 only. SALIX AI and Stage B separate.
EXECUTION   = Revision 7 changes this document and adds ONE test file (tests/trk_stage_a/test_r57_recovery_replay_controls.py, characterization of existing code, section 13) and the generated E03 audit table that counts it.
              It changes NO runtime file: the two fail-closed corrections of section 3.3 (stage_a/tracker/pipeline.py) were made at revision 6 and are unchanged.
              Proposal text is not tested; no test pass is claimed for it. Tests pin code behaviour only and qualify nothing.
BOUNDARY    = No runtime coupling, no Batch 1 or 2, no new authority relaxation, no principal/grant/key/signer/clock/audit store, no Registry deployment, no promotion, no merge, no governing Drive write, no gate change.
SOURCE RULE = governing sources are cited by ID and range and paraphrased; none is copied into git.
```

## 0. Manager adjudication of revision 4 and where each point is handled

Kept from revision 4 (Manager: real progress): single conditional official NEW; identity-only preimage storage; frozen bytes; SPENT as a distinct state; typed REUSE.

| Manager point | Disposition in revision 5 |
|---|---|
| R-REP: retain the two-step path only as an isolated adversarial characterization of legacy synthetic limits; no new authority relaxations; one conditional effect in the design; unbound capabilities HELD | accepted. Rev 4's replica `recover`, the `dispose`-after-consume relaxation, the contention-key refusal in D1 and the `ATTEMPT_REJECTED` fence extension are **withdrawn** (all were replica mechanisms). Section 6 is now a read-only classification of legacy records; the contention fence lives only inside the official effect (2, 7) |
| 1 baseline caller: tests, real caller, no weakening, retry vs reserve, section 5.3 purity, no early identity issuance | tests added and executed (3); section 5.3 rewritten (5.3); early-issuance rule (3.2) |
| 2 Y-12 proof inputs, delivery binding, basis for no-vector variants, operation binding, V-04, freeze crash/rebind/delayed | 4 (envelope), 5.1-5.4 (operation binding, freeze matrix), vectors V-04, F-series |
| 3 X-03 and W-07, fence ordering, REUSE vs NEW, vector count | 6 (no permanent fence without proven ordering), 7 (race table), 8 (REUSE effect), 12 (count) |
| carried adjudications (C3 cycle, M1-M6, C1, E1) | unchanged from the revision 4 table; M2 and M5 wording retained in sections 6.1 and 9.4 |
| rev 6 Manager review (keep C-1 and C-2; releasing an unspent BOUND loser through the existing path is acceptable; no release, relabel or rebinding of a CONSUMED loser; no inference that RELEASED means CLOSED): (a) S2_DELIVERY_V1 mode 2, (b) visibility in `result_digest`, (c) eight variants, (d) shared NEW/REUSE predicates, (e) stale contradictions, (f) 6.2 witness versus attempt, (g) consistency and counts | (a) 9.2 (mode tails, origin attestation, `s2_delivery_digest`), (b) 9.2 (`VISIBILITY_V1` inside the result preimage), (c) 9.3 and 9.5 (per-variant bytes, derived fields moved to the companion, five symbolic examples), (d) 2.1 (one predicate list P1-P9; NEW-specific N1-N3; REUSE-specific R1-R3; 5.1 gains `reservation_generation`), (e) 1 row G, 3.2(c), 11, 15, 16, (f) 6.2, (g) 12 and 13 (counts recomputed by script) |
| rev 5 Manager review: (1) manifest-only false success in `_accept`, (2) inactive-claim re-entry, (3) fold accurate scope | (1) and (2) fixed fail-closed in code with regression tests (3.3, 13); (3) sections 6, 7, 8, 9.2, 9.5, 10, 12 below. Order lifecycle labels are **not** changed in isolation |

Errors withdrawn: revision 4's X-03 said that after A.D3 lands "A is no longer spent-pending", so B's D1 would pass. That was wrong: A is still CONSUMED with no final until D4, so the revision 4 predicate refused B; and after D4 the same predicate would have wrongly admitted B. Also, my revision 4 return said "about 60" vectors; the document contained exactly 40 numbered vectors (V 8, W 12, X 6, Y 14). Both are corrected here (12).

## 1. Source adjudication (compact; DERIVATION_CLASS = CODER_AUTHORED_READING unless marked, REPRODUCIBLE_BY_MANAGER = YES by opening the place)

| # | Source / range | Status | Settles | Does NOT settle |
|---|---|---|---|---|
| A | Registry/Tracker core `13xguXv2mAI66sfFezFTcKbIechejaarwfk6YlASCkBU` (etag `MjAyNi0wOS0yMlQwMjoxNzoyNC45MDFa`), registration-path items 2, 3, 6, 7, 8, 9 | FROZEN (implementation authorization NO) | query before creation across current AND historical states; exact identity returns terminal canonical identity and governed state, naming REJECTED_INVALID, RETIRED and DISCARDED as examples; never "not found" when lineage exists; entry is sole lifecycle authority; no resurrection | grammar, wire type, readback operation, which states are terminal |
| B | same document, state list | FROZEN | twelve named states; DISCARDED is named in item 3 but absent from this list | terminal or reusable sets |
| C | A01 `live_core.txt` l.337, 609-621, 797-833 | FROZEN as carried | section 28 report has exactly the listed fields incl. a separate `CURRENTNESS / HEALTH / ELIGIBILITY_INITIAL_STATE`; verdict and decision vocabularies | reference type |
| D | Typed Annex V1.2 `13PE_pli3ZlFjjPdhHtWtLyyH2XdAv8XGA4FN0KGcIlA` (Owner-frozen adjunct; IMPLEMENTATION AUTHORITY = NO) | FROZEN adjunct | primitives only: ID128 = 16 raw bytes; VERSION_ID = UINT32 length + UTF-8, max 128, no minimum stated; REF encodes absent version as zero length; big-endian | entry layout (b1), entry REF_TYPE (D3), any text carrier |
| E | R7 `17s4MY6_7gPX4KmTqdDqLq4zkFEPYTYPi` (33,636 bytes, sha256 prefix `464724759119a752a623a3d5`), s1-6 | SELECTED conditional design for the isolated replica; s9 is classification, not permission to code | s2: exact report/effect, authenticated originating evidence (operation id, type, subject, namespace, payload digest, signer, grant/config generations), no rebinding of a failed stage identity, mutable dependencies HEAD-ordered or atomically fenced "otherwise dependent effects refuse", unknown outcome by authoritative readback, prospective values non-authoritative, exact replay authenticates current read; s3 terminal accepted history immutable, close/revocation/expiry "releases, abandons, consumes or fences as R4 G3/R5 specify"; s6 trusted clock, strict Branch A has no Branch B fallback | approved identity policy, principals, signer or clock domain |
| F | A01 `F4.md` l.30-41 (G3), `F5.md` l.12 (R5) | proposed addenda; source-owner disposition and proof still required | G3: ACCEPTED or REUSED consumes the claim with the exact canonical result reference (for reuse, the already-existing result); F5: consumption derived from accepted state | reference form; atomic multi-journal commit |
| G | exact-head code at the revision 7 head. Git blob ids (SHA-1, `git rev-parse HEAD:<path>`): `stage_a/tracker/pipeline.py` `bc22ef4dda8b24c5e975cc85f964a4c20a0178eb` (**CHANGED since revision 4, `5679cf990817`, by C-1 and C-2; the line ranges below for this file are the revision 4 blob's and are retained as the pre-correction reading**), `quant_intake_adapter.py` `c6f5b046dbfb`, `tracker_component/report.py` `c9f3bacb98bd`, `claims.py` `eb5dbface729`, `lifecycle.py` `e625a0403968`, `projection.py` `c2c822d96279`, `tracker_identity/store.py` `bc572d5acb59`, `search.py` `a12005c773bb`, `intake.py` `8edc3281ff0f`, `stage_a/ops/separated_handlers.py` `b13054221f49` (every one of these except `pipeline.py` equals its revision 4 blob, checked by `git rev-parse db8b6b4:<path>`): `pipeline.py:120-138, 265-276, 298-313`; `quant_intake_adapter.py:462-472, 495-525`; `report.py:18-29, 89-105`; `claims.py:131-139, 158-192, 194-211, 296-333`; `lifecycle.py:74-99, 146-172, 238-262`; `projection.py:45-64`; `tracker_identity/store.py:83-99, 523-529, 739-835`; `search.py:285`; `intake.py:200-225`; probe_for `b68144c3...`, certify `426f4336...`, materializer `4e93e1eb...` | CODE FACT, candidate/unqualified | sections 2-9 | the replica is not the Registry |

M1 wording: R7 s3 selects, by reference, the **responsibility and effect direction** (a deterministic release/abandon/consume/fence consequence exists, specified in G3/R5). The G3/F5 text is a proposed addendum awaiting source-owner disposition; R7 s9 confers no permission to code.

## 2. The design target: one conditional effect (official); everything else HELD or characterization

R7 s2 requires each mutable dependency of an effect to be HEAD-ordered or atomically fenced, otherwise the dependent effect refuses. A double read plus an unrelated CAS fences nothing. The replica has independent heads (component journal C, per-namespace journal N, object store O) with no cross-head atomic primitive, so the replica **cannot** implement the official effect. The design therefore has exactly two official effects and no official two-step:

**`COMMIT_NEW` (identity issuance) - HELD on I-ATOM-1.** One authoritative conditional effect at one linearization point.
- Inputs: `operation_binding_digest` and `evidence_digest` (5), originating evidence authenticating them (I-AUTH-1), expected bases (component head, namespace head, entry head where applicable, `SCOPE_HEADS` vector).
- Conditions: **all shared predicates P1-P9 of 2.1, then the NEW-specific N1-N3**, evaluated together at the linearization point.
- Effects, one durable unit: `CLAIM_CONSUMED` (kind NEW, carrying `evidence_digest`) + `CANONICAL_ACCEPTED` (frozen hashes) + final disposition, or none. There is no consumed-without-accepted state officially.
- Outcome unknown: authoritative readback by `operation_id`; never blind replay.

### 2.1 One shared predicate list for `COMMIT_NEW` and `COMMIT_REUSE` (requirements for a future single atomic effect; none is implemented)
Each predicate is evaluated at the linearization point against **current** state, never against an earlier read. An effect that cannot evaluate any one of them atomically with its writes refuses (`HELD_I_ATOM_1`). "Grant", "configuration" and "reservation" generations are the three generation fields of `OPERATION_BINDING_V1` (5.1); each must equal the current value at the effect.
| # | Predicate | Refusal |
|---|---|---|
| P1 | originating evidence verifies over `operation_binding_digest` and `evidence_digest` (I-AUTH-1) | `ORIGIN_UNAUTHENTICATED` |
| P2 | `grant_generation` equals the current grant generation | `GRANT_STALE` |
| P3 | `config_generation` equals the current configuration generation | `CONFIG_STALE` |
| P4 | `reservation_generation` equals the current reservation generation of the claim | `RESERVATION_STALE` |
| P5 | order anchored, not revoked, not expired by the trusted-clock deadline predicate (I-CLK-1, strict Branch A, no Branch B fallback) | `ORDER_NOT_LIVE` |
| P6 | a claim exists and is BOUND and the attempt is ADMITTED (a consumption needs a claim) | `CLAIM_NOT_BOUND` / `ATTEMPT_NOT_ADMITTED` |
| P7 | no review is pending for the order or claim | `REVIEW_PENDING` |
| P8 | the frozen evidence pointer `attempt-evidence/<build_id>` equals `evidence_digest` (frozen evidence is the only input) and `operation_id` has no committed result (else the committed result is read back and returned) | `FREEZE_UNAVAILABLE` / `ATTEMPT_EVIDENCE_CONFLICT` / idempotent readback |
| P9 | every required head equals its expected basis: component journal, namespace journal, the entry's own head where the effect names one, and every journal of `SCOPE_HEADS` | `PREDECESSOR_CHANGED` |
**NEW-specific (N1-N3):** N1 no entry and no prior NEW commit exists for the contention key (`feature_id`, `feature_version`) or for this `binding_hash`; N2 the id is unique Registry-wide (I-REG-1, I-POL-1); N3 the S2 result the operation froze is the one whose lookup vector is the vector P9 just compared (`lookup_binding_digest` of 5.2).
**REUSE-specific (R1-R3):** stated in 8.
Revision 6 numbered NEW conditions (1)-(7) and REUSE conditions (1)-(5),(7); NEW omitted the configuration generation and REUSE omitted the reservation generation. The list above is the one source for both; nothing else states them.

**`COMMIT_REUSE` (existing identity, no issuance) - HELD on I-ATOM-1 and on an adopted `reusable_states` set (default empty, E1).** Distinct from NEW (8): it evaluates P1-P9, then R1-R3, consumes the claim with a typed reuse proof and writes a REUSE final; it appends nothing to N and issues no identity.

Everything below the line is **not** a design target: the legacy two-step (D1 consume, later D3 accept) is kept only as an isolated adversarial characterization of what the replica does today (6). No relaxation of any replica check (expiry, grant, BOUND-claim requirement) is proposed.

## 3. Legacy baseline step: characterized; two liveness/false-success paths corrected in code (3.3), the rest unrepaired

### 3.1 What the executed characterization pins (CODER_AUTHORED_EXECUTION; real `pipeline.run`; see 13). Rows F-R5-2 and F-R5-4 describe revision 5 behaviour and are CORRECTED in code by 3.3; they stay here so the history is readable
`TrackerPipeline._register_baseline` (optional, only when a `BaselineBinding` is supplied) calls `identity_lookup(ERA_1_ONLY)`, which **issues a store claim** (a mutation), and then `safe_intake_built_identity`. In the shipped store `_governed_construction_authority` is always False, so registration is refused `CLAIM_NOT_CONSTRUCTION_AUTHORIZED`, `_reject` releases only the **component** claim, and:
| Finding | Observation | Class |
|---|---|---|
| F-R5-1 | The baseline structural claim stays ACTIVE; no pipeline step ever releases it (a spy on `release_claim` records zero calls) | intentional hold preserved |
| F-R5-2 (**CORRECTED in code, 3.3 C-2**) | Same request replayed: the replay is allowed to SUBMIT (it runs certification, materialization, verification again) because `claims.reserve` is idempotent per request id and returns the existing **RELEASED** component claim without a new `CLAIM_BOUND`; baseline answers `PENDING_CLAIM_EXISTS:<same claim id>` | limitation: expensive work under a claim that could not consume |
| F-R5-3 | Different request, same subject: a new component claim is bound and released; baseline answers `PENDING_CLAIM_EXISTS:<REQ-1 claim id>`; no baseline claim is created for the new request; the foreign claim is not released | no foreign release |
| F-R5-4 (**CORRECTED in code, 3.3 C-2**) | After the claim expires (or the exact claim is released by a TEST CONTROL), another lookup is permitted and issues a new ACTIVE claim, but for the same request the old EXPIRED/RELEASED claim shadows it at registration (`CLAIM_NOT_ACTIVE:EXPIRED` or `:RELEASED`), so the new ACTIVE claim is stranded until its own expiry and blocks other requests meanwhile | liveness limitation, fail-closed |
| F-R5-5 | In every case: no identity, no creation record, no namespace record, no `CLAIM_CONSUMED`, no final disposition | no acceptance |
| F-R5-6 | The baseline step is mutation-capable: the baseline claim count changes 0 -> 1 although registration is refused | not pure staging |
Limits: simulation rig and stub duty evidence; ERA_1_ONLY; claim expiry through the documented test-only `_wall_now` replacement; release through the store's own `release_claim` as a test control, never a pipeline action. These tests do not show that any specification works.

### 3.2 Specification consequences (proposal)
(a) `_register_baseline` or any claim-issuing lookup is **not** the official S2 stage and cannot be used as pure preparation. Official S2 is a read-only readback operation (9) that issues no claim.
(b) **No independent early identity issuance, including if construction authority later exists.** Today the path from `_register_baseline` through `commit_registration` is the only baseline identity writer and would append an identity to the baseline store **before** `_accept` (the existing test that installs a resolver shows it is reachable under instrumentation). A baseline identity written before the official effect is an independently issued identity that survives a failed or fenced accept. Rule: no identity, claim consumption or creation record may be written by any step that precedes `COMMIT_NEW`; a baseline write, if it is ever authorized, must be a **member of the same single conditional effect** or it stays HELD. Until then the shipped hold (`_governed_construction_authority` False) must not be weakened and no automatic release added.
(c) F-R5-2 and F-R5-4 were **corrected in code** at revision 6 (3.3 C-2) and are covered by executed tests (13). F-R5-1 (the baseline structural claim stays ACTIVE), F-R5-3 (no foreign release) and F-R5-6 (the baseline lookup is mutation-capable) remain **characterized and unrepaired**; they are properties of the optional baseline step, which is excluded from phase P (5.3).

### 3.3 Two fail-closed corrections now in the candidate pipeline (code; not a Registry batch)
Found by the Manager and independently reproduced at the real `TrackerPipeline.run`; reproduced again by me before the change (before-witnesses in 13).
**C-1: `_accept` returned an existing record on manifest equality alone.** Two operations with one manifest and one feature key but different subjects (`price_basis` BID vs ASK) both reported accepted with the same authority reference; the second's claim stayed BOUND or, when paused after the spend, was consumed and then handed the first operation's record. Correction: the existing record is returned only through `_require_exact_replay`, which requires: the claim row exists and is CONSUMED; its request id (and order id and subject key when the caller carries them) matches; its consumption witness names this claim and this feature key; the recorded `claim_witness` equals that witness; the recorded attempt id and feature key match; and the recorded graph, program, verification, certification, materialization and report hashes equal the newly derived ones. A different manifest remains `VERSION_CONFLICT`. Another operation's acceptance, a missing or corrupt witness, a changed attempt, or a pre-released claim is `ACCEPTED_BY_OTHER_OPERATION`; the same operation with a changed report, time or evidence is `REPLAY_EVIDENCE_MISMATCH` (held: a rebuilt report is never attached to an old authority). An unspent BOUND loser is released exactly as `VERSION_CONFLICT` already did; a spent (CONSUMED) loser is never released, rebound or relabelled, and no cross-head atomicity is claimed.
**C-2: inactive-claim re-entry.** `claims.reserve` is idempotent per request id and returned a RELEASED row, so the pipeline ran all its work, issued a second baseline structural claim and failed on its own older claim, blocking another request. Correction: right after `reserve_authority`, a claim that is neither BOUND nor CONSUMED is refused (`CLAIM_NOT_ACTIVE`, failure `CLAIM_NOT_BOUND:<state>`) before certification, materialization, baseline lookup or acceptance. BOUND proceeds unchanged; CONSUMED proceeds to C-1's decision (exact replay or crash recovery). Nothing is released, rebound or relabelled, the direct-store hold and ABA protection are untouched, and no resolver is activated.
**Limits (named):** (a) the separated acceptor handler (`stage_a/ops/separated_handlers.py`) calls `_accept` with a job payload that carries no order id or subject key, so for that caller the operation identity is request id + attempt id + the claim's own witness + the recorded hashes (its report hash is the frozen one from the caller's stored input); (b) a CONSUMED claim with **no** N record (spent, then crashed before the append) is still completed by a later run with the same request, order and subject: the consumption witness does not record the attempt or report, so this path is unchanged, characterized and **not** claimed to be exact replay; (c) the legacy N record has no `binding_hash` and no subject key (6.2).

## 4. Wire and type profile (closed; layered on Annex primitives)

Authority bytes are raw and positional (big-endian, UINT32 length prefixes). JSON and hex are carriers or display only and are never hashed as a substitute. `canonical_json` (sorted keys, exact `str/int/bool/None/list/dict`, no bytes, no floats) encodes journal bodies; byte fields appear there as lowercase hex and are parsed strictly back to raw bytes before hashing.

| Type | Definition and bounds |
|---|---|
| `UINT8/16/32/64` | big-endian; JSON exact `int`, not `bool` |
| `ID128` / `HASH256` | 16 / 32 raw bytes; carrier 32 / 64 lowercase hex |
| `VERSION_ID` | UINT32 length + UTF-8; Annex max 128, no minimum. Entry-version profile (proposal C6): 1..128 bytes, ASCII `[A-Za-z0-9][A-Za-z0-9._-]*`, no `..`; empty refused (zero length means "no version" in the Annex REF) |
| `TOKEN64` | ASCII `[A-Za-z0-9][A-Za-z0-9._-]*`, 1..64, no `..`, whole-token match |
| `OPAQUE128` | printable ASCII except space, `\|`, controls; 1..128 |
| `STATE_NAME`, `REASON_CODE` | ASCII `[A-Z][A-Z0-9_]*`, 1..64, carried exactly |
| `BASIS` | `{journal_id: TOKEN64, epoch: UINT64, seq: UINT64, head_hash: HASH256}`; comparable only for equal `journal_id` and `epoch`, then by `seq`; **equal (journal_id, epoch, seq) with a different head_hash anywhere in a response, or between S2 reads, is `BASIS_FORK` (fail closed)**; a different epoch is `NOT_COMPARABLE`, stale for `min_basis` |
| `BASIS_VECTOR` | 1..8 `BASIS`, distinct `journal_id`, sorted by `journal_id` bytes; hash bytes: UINT32 count, then per entry BYTE_STRING journal_id, UINT64 epoch, UINT64 seq, 32 raw hash |
| `BASIS_SLOT` | UINT8 `present` (0 or 1), then a `BASIS_VECTOR` iff 1. Variants that carry no vector (UNAUTHORIZED, UNAVAILABLE) encode `present = 0` and **nothing else**; for every other variant `present = 0` is malformed. A slot with `present = 0` can never satisfy `min_basis`, freshness or absence |
| `SCOPE` | `{instrument: TOKEN64, timeframe: TOKEN64, era_id: TOKEN64}` |
| `SCOPE_HEADS` | separate from `BASIS_VECTOR`: 1..64 `{scope: SCOPE, journal_id: TOKEN64}`, one per required scope, sorted by scope; the set of `journal_id` equals the set in the answer's `BASIS_VECTOR`; more than 8 distinct journals => `INCOMPLETE(TOO_MANY_JOURNALS)` (bound is a held parameter) |
| `POLICY_REF` | `{id: TOKEN64, version: VERSION_ID, hash: HASH256}` |
| `PROOF` | shape only `{type: TOKEN64, signer_ref: OPAQUE128, statement: bytes<=4096}`; shape validity is never authority (I-PROOF-1) |
| lists | candidates<=32, chain<=32, reasons<=16, differing dimensions<=16 |

## 5. Identity, operation binding and frozen evidence

### 5.0 Identity (retained)
`ENTRY_PREIMAGE_V1` (identity-only, positional): `BYTE_STRING("SALIX_R57_ENTRY_PREIMAGE_V1")`, `UINT16 1`, `ID128 feature_id`, `VERSION_ID feature_version`, `BYTE_STRING instrument, timeframe, subject_key`, `HASH256 manifest_hash, graph_hash, program_hash`; `binding_hash = SHA-256(bytes)`; stored at `entry-preimage/<binding_hash>` (equal bytes for every operation on the same subject and manifest, so `put_if_absent` is always consistent). Excluded: any record or report hash, `materialization_hash`, certification/verification hashes, time, claim/attempt/operation fields. Carrier `REGISTRY_ENTRY|<id hex32>|<version>|<binding hex64>` (display only). The Annex REF mapping is unassigned (needs D3 and b1). Reference classes: `REGISTRY_ENTRY` (official), `REPLICA_FEATURE_KEY` (synthetic only), `PROSPECTIVE_PLACEHOLDER` (`"PROPOSED:"+key`, staged report only), `SUPPLIED_OPAQUE` (never). `AuthorityRef` is a separate post-commit object, never an entry reference. FEATURE_ID is a Builder-proposed ID128 inside the hashed manifest: prospective and non-authoritative; the effect issues it; **conditional (C1)** on the approved identity policy (I-POL-1) and Registry-wide uniqueness (I-REG-1).

### 5.1 Stable evidence versus unique operation identity
Three layers, never conflated:
1. **Stable content evidence**: the identity preimage, the stable S2 result (4/9: `result_digest`), manifest and materialization artifacts. Identical inputs produce identical bytes and may share one content-addressed object. It is shared and therefore **never** evidence of a particular operation.
2. **Operation binding** (unique per operation), `OPERATION_BINDING_V1` positional: domain `SALIX_R57_OPERATION_BINDING_V1`; `BYTE_STRING operation_type` (closed: `ACCEPT_NEW`, `REUSE_EXISTING`, `REJECT_INTAKE`); `BYTE_STRING operation_id`; `BYTE_STRING request_id`; `BYTE_STRING order_id`; `BYTE_STRING build_id`; `BYTE_STRING claim_id` (zero length iff no claim exists yet); `UINT64 grant_generation`; `UINT64 config_generation`; `UINT64 reservation_generation`; `BYTE_STRING subject_key`; `BYTE_STRING namespace`; `HASH256 package_hash`. `operation_binding_digest = SHA-256(bytes)`. Two operations never share it unless every field is equal (the same operation).
3. **Authenticated binding** (R7 s2): originating evidence signed over `operation_binding_digest` (and `evidence_digest` for effects) by the originating signer. Shape only; held on I-AUTH-1. Without it the layers 1 and 2 are unauthenticated records and confer nothing.

### 5.2 Frozen operation evidence
Facts (code reading): `SAFE_INTAKE_TS` is `clock.now_iso()` inside the hashed report body (`quant_intake_adapter.py:501,520`, `report.py:89-96`), so the same package rebuilt one second later verifies with a different hash (Manager derivation); `rec` depends on evaluator behaviour; `probe_for` and `certify` blob ids are code identities, not execution pins. Completion must therefore use **frozen bytes or hold**.
`OPERATION_EVIDENCE_V1` positional: domain `SALIX_R57_OPERATION_EVIDENCE_V1`; `HASH256 operation_binding_digest`; `HASH256 entry_binding_hash`; `HASH256 package_hash, report_hash, certification_hash, verification_hash, materialization_hash`; `HASH256 s2_result_digest`; `HASH256 s2_delivery_digest` (formula and scope: 9.2 vi, envelope bytes only, proofs excluded); `HASH256 lookup_binding_digest` (policy ref, era, `SCOPE_HEADS`, lookup `BASIS_VECTOR`); `HASH256 pins_digest`. `evidence_digest = SHA-256(bytes)`; it contains the operation binding, so **two different operations can never share an `operation-evidence` key**.
Objects (immutable, non-authoritative, no acceptance implied): `operation-evidence/<evidence_digest>`; `report-bytes/<report_hash>` (exact canonical bytes with their `SAFE_INTAKE_TS`); `verified-materialization/<materialization_hash>`; `certification-record/<hash>`; `verification-record/<hash>`; and the pointer `attempt-evidence/<build_id>` (first writer wins; a different digest is `ATTEMPT_EVIDENCE_CONFLICT`). `pins_digest`: blob ids of `probe_for`, `certify`, the materializer, `report.py`, the evaluator; interpreter; certify seed 7; dependency lock digest. `PINS_PARTIAL`: diagnostic only, never used to re-derive (I-ENV-1).
D3's CAS-attempt time (`pipeline.py:352`) stays distinct from `SAFE_INTAKE_TS`; the D3 body carries exactly the frozen hashes.

### 5.3 Phases (replaces the revision 4 order; separates preparation from the commit)
- **Phase P - read and preparation (no authority-bearing mutation):** admission; certification; materialization (writes only content-addressed O objects); S2 readback (9; issues no claim); report build with `SAFE_INTAKE_TS` taken once. `_register_baseline` is **not** a phase P step (3.2). Nothing in phase P allocates, reserves, consumes or issues anything.
- **Phase F - freeze:** write the operation evidence objects, then the `attempt-evidence/<build_id>` pointer.
- **Phase C - the single conditional effect** (`COMMIT_NEW` or `COMMIT_REUSE`).
- **Phase R - reporting:** the report/disposition is derived from the committed result and adds no authority.
The claim reservation is authority-bearing and sits before phase C as an existing step (unchanged); where a reservation or lookup is issued by a separate call it is named, ordered and recorded, never hidden inside a preparation step.

### 5.4 Freeze matrix (crash, changed basis, rebind, delay; one outcome)
| Case | Rule |
|---|---|
| crash after some objects, before the pointer | nothing is bound; orphan objects are inert and never referenced. A retry under the same `operation_id` may freeze afresh; if two workers race, the first pointer write wins and the other must use the winner's evidence or abort |
| crash after the pointer, before the effect | restart reads the pointer and frozen objects and proceeds with exactly those bytes; if any object is missing or corrupt: `FREEZE_UNAVAILABLE`, hold, nothing spent, no recompute; the BOUND claim may be released by its owner (D-H) and a new operation started |
| basis moved after freeze, before the effect | condition (5) refuses `PREDECESSOR_CHANGED`; nothing consumed. The frozen evidence is stale and cannot be re-frozen under the same operation id (`ATTEMPT_EVIDENCE_CONFLICT`); a new S2 requires a **new** operation id and attempt (R7 s2: no rebinding of a failed stage identity), reusing the existing `reject_attempt` on a BOUND claim |
| attempted rebind (a second digest for the same pointer or operation id) | refused, state unchanged |
| delayed original worker versus retry (same operation id) | the effect keys on `operation_id`: exactly one commits; the other reads the committed result by operation id and returns the same outcome; a differing `evidence_digest` is `OP_ID_CONFLICT` |
| retry with a different operation id, same subject | an independent contender (7), never a replay |
| released control, linked replacement (existing `replace_creation`) | permitted only after release; the new operation has a new binding |

## 6. Legacy synthetic records: read-only classification (no replica repair)

### 6.1 What the legacy replica does (code reading; independent cold-replica refusals supplied by the Manager)
After `CLAIM_CONSUMED` without a D3: `reserve` for the same subject gives `SUBJECT_ALREADY_CLAIMED` (`claims.py:307`; `projection.py:45-58` pops `subject_claim` only on RELEASED/ABANDONED); `replace_creation` gives `OLD_LINEAGE_SUCCEEDED_REUSE_NOT_RECREATE`; `release` gives `CLAIM_NOT_BOUND`; `reserve` with the original request after expiry gives `ORDER_EXPIRED` (`_verify_order` runs first); `dispose` requires an ADMITTED attempt and a BOUND claim; `reject_attempt` requires a BOUND claim. A new order alone cannot fix a spent lineage. A released control permits linked replacement. **These are limits to characterize, not repair targets.** Necessary change recorded for a later authorized batch: `_order_state_at` labels a consumed order `ACCEPTED` (`claims.py:158-192`); under M2 a bare D1 is **SPENT**, not accepted history.

### 6.2 What can be proven today, and at which scope (revision 7: a different immutable claim witness is distinguished from only a different presented attempt)
Three scopes must not be conflated:
| Scope | Mechanism | What it can show |
|---|---|---|
| **service** (one component journal C) | `projection.subject_claim`, `reserve`, `consume` | equal subject keys exclude each other; **different subjects with one feature key do not** (no cross-subject check exists) |
| **pipeline** (per-namespace journal N) | `_accept` after C-1 | N holds, per feature version, `manifest_hash`, `graph_hash`, `program_hash`, `attempt_id`, `feature_key`, `claim_witness`, hashes of the report, verification, certification and materialization. **N has no `binding_hash` and no subject key.** |
| **proposed binding** | `binding_hash` in the official record (b1, I-REG-1, I-ATOM-1) | equality of subject and manifest-derived hashes; **not available in any existing record** |
Therefore, from existing records only:
| Observation | Meaning | Class |
|---|---|---|
| N holds the version with a **different `manifest_hash`** | an actual `VERSION_CONFLICT`: this operation's D3 can never succeed (immutable N content) | `SPENT_CONFLICT_PERMANENT` |
| N holds the version with the **same `manifest_hash`** and this operation's own claim witness (`claim_witness` equals its consumed record) and attempt | this operation's own acceptance | `D3_PRESENT_NO_FINAL` / `FINAL` |
| N holds the version with the **same `manifest_hash`** and a **different immutable claim witness** (the recorded `claim_witness` is not this operation's own consumption record `claims#seq:hash`) | **manifest-only false replay**: another claim's consumption accepted this key; this operation's D3 is refused by C-1 for as long as both records exist (both immutable). Permanence is proven from N plus this operation's own consumed record in C, **not** from a subject comparison | `SPENT_OTHER_ACCEPTED` (permanent **for this claim only**; the subject relation between the two operations is **not** known) |
| N holds the version with the **same `manifest_hash`** and **this operation's own claim witness**, but the attempt or report **presented now** differs from the recorded one | **only this presentation is refused** (`ACCEPTED_BY_OTHER_OPERATION` for a changed attempt, `REPLAY_EVIDENCE_MISMATCH` for a changed report or evidence). The immutable record is unchanged and the original recorded attempt is still replayable. A refusal of a changed attempt under the same consumed claim does **not** prove that the original recorded attempt cannot be replayed, and it is **not** a permanent class of the operation | `ATTEMPT_MISMATCH_SAME_CLAIM` (a refused presentation, not a state of the lineage) |
| N has no record and N is readable | undetermined: a delayed N append can still win | `SPENT_UNRESOLVED` |
| N unreadable, record missing a witness, objects missing, ordering unproven | hold | `SPENT_UNKNOWN` |
Each class is limited to the **exact persisted evidence and the operation scope it proves**: `SPENT_CONFLICT_PERMANENT` proves a manifest conflict at one namespace version; `SPENT_OTHER_ACCEPTED` proves that one different claim witness holds that version; neither names a subject, a `binding_hash` or an operation binding, because no legacy record carries one and **none is invented for a legacy record**. Nothing here infers a permanent conflict from a `binding_hash` comparison: the legacy N record cannot carry one, so any rule that mentions it applies only to the official record (b1). A pre-C-1 record with a witness proves the same facts; a legacy record without `claim_witness` is `SPENT_UNKNOWN`.
There is no `PREDECESSOR_MOVED` permanent class: a replica worker can pass its S2b re-read, pause before its N append, an external scope can move, a fence record can be written in C, and the delayed append on the unchanged N head still succeeds (the replica D3 does not check C or external scopes). A local re-read is not commit exclusion. A fence record in C (if any legacy writer produced one) is advisory and never defeats accepted history (`ACCEPTED_AFTER_ADVISORY_FENCE`, flagged for review, not revoked).

### 6.3 Successor safety, no relabel, no resurrection
A lineage in any `SPENT_*` class keeps its subject claimed; `replace_creation` stays refused; no new order revives it; it is never relabelled released or accepted; the creation id is not reused. The only way forward is a governed spent-without-effect closure act that does not exist (I-RES-1). The historical read of these classes confers no authority and starts no work.

## 7. Contention, duplicates and race orders

Definitions. **True duplicate**: equal `binding_hash`. **Conflicting subject**: equal contention key (`feature_id`, `feature_version`; replica: namespace + version) with a different `binding_hash`. **Same-operation replay**: same `operation_id` and `evidence_digest`. **Independent pre-commit contenders**: different operation ids. Manifest equality proves nothing: at a fixed feature and program, changing only `price_basis` (BID/ASK) yields two content subjects; two claims can bind, and in the legacy replica both could consume the one key at service scope (Manager derivation; no end-to-end acceptance claimed).

**Official**: contention is excluded by condition (6) of `COMMIT_NEW` at the same linearization point as the spend; there is no pre-commit spent state, so no loser is ever CONSUMED. The loser's effect is refused, nothing is consumed, its claim stays BOUND and it may release (D-H) or re-read.
**Legacy characterization (no cross-subject contention fence exists in the service):** the table separates what the service, the pipeline and the proposed binding do. Rev 5's X-03 rows are corrected: since C-1, a second operation on the same feature key and manifest is **refused at the pipeline**, not handed the winner's record.
| A's state when B attempts the same feature key | Service (C) | Pipeline (N, with C-1) | Proposed binding / official |
|---|---|---|---|
| A BOUND (not spent) | different subjects: both may bind and consume | first N append wins; the other gets `ACCEPTED_BY_OTHER_OPERATION` (same manifest) or `VERSION_CONFLICT` (different manifest) | one effect commits; the other refused, nothing consumed |
| A `SPENT_UNRESOLVED` | B may spend too | one append wins; the loser is a spent claim in `SPENT_OTHER_ACCEPTED` or `SPENT_CONFLICT_PERMANENT`; **never released or relabelled** | refused (no such state) |
| A `D3_PRESENT_NO_FINAL` (D3 landed, before D4) | C still shows A consumed, unfinalized; nothing blocks B | B refused as above | refused (entry exists) |
| A `FINAL` | B's D1 does not consult it | B refused as above | refused |
| scope vector moves after S2b | not checked | not checked; accepted history wins; flagged | refused (condition 5) |
| same operation replay | idempotent per request id only | exact replay only (C-1); a changed report is held | idempotent by `operation_id` |
Same subject, two requests: the first BOUND claim excludes the second at `reserve` (`SUBJECT_ALREADY_CLAIMED`) and stays excluded while CONSUMED; release (`RELEASED`) reopens the subject. Rev 3's release-of-a-duplicate rule holds only while BOUND; a spent loser cannot release.

## 8. REUSE: a different conditional effect from NEW

`COMMIT_REUSE` (official, held on I-ATOM-1 and on an adopted `reusable_states` set; default empty so every FOUND exact is REVIEW_REQUIRED except the retained REJECTED_INVALID exception). It carries **exactly the shared predicates P1-P9 of 2.1** (originating evidence, grant, configuration and reservation generations, trusted-clock order liveness, BOUND claim and ADMITTED attempt, no pending review, frozen pointer and uncommitted operation id, every required head including the entry's own head), evaluated at one linearization point with the basis re-read **now**, not the earlier S2, plus:
- **R1** the entry resolves to `entry_ref` with `binding_hash` equal to this operation's subject; **R2** its **current** governed state is in the adopted `reusable_states` at the linearization point; **R3** the original D3 `existing_accepted` (AuthorityRef) is verified present, immutable, names the same `binding_hash` and a **different** claim.
- Effect, one unit: `CLAIM_CONSUMED{kind REUSE, reuse_digest, evidence_digest}` + final `REUSE_EXISTING{result_ref REUSED_EXISTING}`. It appends **nothing** to N, issues no identity and is never a second acceptance; a REUSE effect that contains an N append is malformed.
- `reuse_digest = SHA-256(domain || entry_ref || existing_accepted || s2_result_digest || s2_delivery_digest || operation_binding_digest)`.
**No claim, no consumption.** Where no claim exists (stage E, before reserve, or a released claim) the operation is **evidence-only**: it may produce the S2 evidence object and a rejection or review report, and nothing else. It consumes nothing, appends nothing, returns no reuse authority and is never an `COMMIT_REUSE`.
Consumption kind is fixed at its first durable record and states derive from the stored kind, never from trying rules in turn (**precedence invariant PI**):
| State | Evidence | Derived |
|---|---|---|
| REUSE final, claim BOUND (legacy ordering only; official is atomic) | final `REUSE_EXISTING` valid, `reuse_digest` present | `CONSUMED_BY_FINAL(materialized=false)`; no D3 is sought for this claim |
| REUSE settled | consumed record kind REUSE, `reuse_digest` equals the final's, `evidence_digest` equals the frozen pointer | consumed REUSE; the D3 witnessed is the original, which names the original claim |
| NEW final with claim BOUND | no D3 can name its own future D1 | `NEW_FINAL_REQUIRES_SPENT_CLAIM` (writer refuses; legacy finals read `ACCEPTED_UNREFERENCED`) |
| NEW settled | consumed kind NEW + D3 naming this consumed record | accepted |
| kind or digest disagreement between final and consumed record | | `CONSUMED_KIND_CONFLICT` (fail closed) |
| consumed record without kind or `evidence_digest` | | `LEGACY_CONSUMED` (never official) |
Replay (same operation id) returns the same result; a second operation on a consumed claim is `CLAIM_ALREADY_CONSUMED`; a REUSE whose proof D3 names this claim is refused (the proof must be another claim's D3); cold restart and legacy cutover derive state from these records only, so the precedence does not change across them. Where no claim exists (before reserve) there is nothing to consume and the operation produces an evidence object only (9.5).

## 9. S2 readback

### 9.1 Request (closed; unknown or duplicate field => `READ_REQUEST_MALFORMED`)
`request_id` OPAQUE128; **`challenge` BYTE_STRING 16..64 bytes, fresh, supplied by the requester**; `selector` = exactly one of `by_ref{entry_ref}`, `by_identity{feature_id, feature_version, optional scope}`, `by_content_identity{content_digest, content_bytes<=65536, content_schema POLICY_REF}` (the reader recomputes the key; a supplied composite is refused); `scope_requirement{lookup_era_scope in {ERA_1_ONLY, ALL_ERAS}, required_scopes<=64, search_policy POLICY_REF}`; `basis_mode` CURRENT or AT `BASIS_VECTOR`; optional `min_basis`; `reader_context` (authenticated reader identity and authorization generation).

### 9.2 Stable result, visibility, delivery and replay (revision 7; fixes Y-12 and the visibility gap)
Primitives used below: `BYTE_STRING` = UINT32 length + bytes; `LIST<T>` = UINT32 count then items; every list is sorted as stated and duplicates, unknown tags, wrong counts and trailing bytes are malformed. Everything is held on I-PROOF-1 / I-AUTH-1 for authority; this section specifies bytes and checks only and **invents no signer, provider or key**.
**(i) Content request.** `content_request_digest = H("SALIX_R57_S2_CONTENT_REQUEST" || canonical bytes of {selector, scope_requirement, basis_mode, min_basis})`: excludes `request_id`, `challenge`, `reader_context`.
**(ii) Visibility (new).** The responder derives a visibility class from the reader's authorization **at decision time**; the request carries no visibility field and a requester can never supply one. `VISIBILITY_V1` positional: `BYTE_STRING "SALIX_R57_S2_VISIBILITY_V1"`; `UINT16 1`; `UINT8 visibility_class` (0 `NONE_DETERMINED`, 1 `FULL_REGISTRY`, 2 `RESTRICTED_SCOPES`); `POLICY_REF visibility_policy`; `LIST<SCOPE> visible_scopes` (count 0 unless class 2; 1..64 sorted for class 2). `visibility_digest = SHA-256(VISIBILITY_V1 bytes)`. Class 0 is used by `UNAUTHORIZED` and `UNAVAILABLE` only and is malformed for every other variant; classes 1 and 2 are malformed for those two.
**(iii) Stable result.** `result_digest = H("SALIX_R57_S2_RESULT" || content_request_digest || visibility_digest || variant tag || variant body || BASIS_SLOT)`. The visibility digest is now **inside the hashed preimage**, so two deliveries with different visibility classes **do** have different `result_digest` by construction, and equal `result_digest` implies (collision resistance aside) equal `content_request_digest`, `visibility_digest`, variant, body and basis slot. The result is shared by identical inputs, cacheable, **never authority and never evidence of freshness**. `reader_context_digest` (the reader's own identity and authorization generation) is **not** in the result: it stays per-reader in the envelope, so decision-time read authorization is preserved and two readers with the same visibility class share a `result_digest` but not an envelope.
**(iv) Delivery envelope.** `S2_DELIVERY_V1` (positional; one layout, two modes):
| Field (in order) | Mode 1 `CURRENT_DELIVERY` | Mode 2 `REPLAY_DELIVERY` |
|---|---|---|
| `BYTE_STRING "SALIX_R57_S2_DELIVERY_V1"`, `UINT16 1` | required | required |
| `HASH256 result_digest` | required (the current result) | required (the **original** result's digest) |
| `BYTE_STRING request_id`, `BYTE_STRING challenge` (echoed, 16..64 bytes) | required: this read's | required: the **replay's own** request id and fresh challenge |
| `HASH256 reader_context_digest` | required | required: the **current** reader's authorization, authenticated now |
| `VISIBILITY_V1` bytes | required; hashes to the digest inside `result_digest` | required; the **original** result's visibility (the same digest); the current reader's authorization to see it is established by `reader_context_digest` and the responder's check, never by this field |
| `UINT8 delivery_mode` (1 or 2; any other value malformed) | 1 | 2 |
| `UINT8 read_class` (closed: 1 authoritative-current, 2 synthetic replica, 3 historical) | required | required (a replay is class 3) |
| `BASIS_SLOT` (the delivered basis) | required, equal to the result's slot | required, the original result's slot |
| `HASH256 original_operation_binding_digest` | **forbidden** | required |
| `BYTE_STRING original_request_id` | **forbidden** | required |
| `HASH256 original_result_digest` | **forbidden** | required; equals `result_digest` above |
| `HASH256 original_s2_delivery_digest` | **forbidden** | required (the digest defined in (vi)) |
A mode 2 envelope therefore names the original operation's binding digest **explicitly**; a mode 1 envelope with any `original_*` field, or a mode 2 envelope missing one, is malformed.
**(v) Proofs, carried and verified separately.** The wire object `S2_DELIVERY_PACKAGE` is positional: `BYTE_STRING envelope_bytes`; `PROOF delivery_proof`; `UINT8 has_origin` (**must equal 1 iff `delivery_mode` = 2**); `PROOF origin_proof` iff `has_origin` = 1.
- `delivery_proof` is shape-only over exactly `envelope_bytes`: it authenticates **this** delivery (responder, this request id, this challenge, this reader's current authorization). Verification belongs to I-PROOF-1 (held). It never authenticates the original operation.
- `origin_proof` (mode 2 only) is shape-only over `ORIGIN_ATTEST_V1` = `BYTE_STRING "SALIX_R57_S2_ORIGIN_ATTEST_V1"` || `HASH256 original_operation_binding_digest` || `HASH256 original_s2_delivery_digest`. It is the originating authority's statement issued at the original freeze (phase F), stored byte-for-byte in `s2-evidence/<operation_binding_digest>` next to the original delivery, and re-presented unchanged on replay. Verification belongs to I-AUTH-1 (held). It is **a different statement from `delivery_proof`**, verified separately, and neither substitutes for the other: a valid `delivery_proof` without a valid `origin_proof` is `UNPROVEN_ORIGIN` (historical hearsay, never a decision input); a valid `origin_proof` without a valid `delivery_proof` is a stale or unauthorized copy.
**(vi) `s2_delivery_digest`.** `s2_delivery_digest = SHA-256(BYTE_STRING "SALIX_R57_S2_DELIVERY_DIGEST" || envelope_bytes)` of the **original mode 1** delivery, over the exact envelope bytes only. **Proof bytes are excluded** (a re-signed or non-deterministic signature must not change what the operation froze; the proofs are stored immutably in the evidence object and verified at freeze time, a stated limit). This digest is the one frozen in `OPERATION_EVIDENCE_V1` (5.2) and named by `original_s2_delivery_digest`. A replay envelope has its own digest by the same formula; it is **not** frozen into the original operation (which is immutable) and is not stored as evidence of it.
**(vii) Decision rules for a CURRENT decision (all required before any identification, absence or eligibility decision):** (a) `read_class` = authoritative-current (a synthetic-replica or historical delivery never decides); (b) the request was a CURRENT query (`basis_mode = CURRENT`); (c) the envelope's `BASIS_SLOT` equals the result's own byte for byte, and `result_digest` recomputes from `content_request_digest`, the delivered `visibility_digest`, the variant and the slot; (d) `delivery_proof` verifies, `delivery_mode = 1` is **present and explicit**, `has_origin = 0`; (e) the echoed `request_id` and `challenge` equal the consumer's own fresh values, `reader_context_digest` matches the consumer's authorized context and the delivered visibility class is sufficient for the query, and the basis satisfies `min_basis`. **Freshness is never inferred from the absence of `replay_info`**; an absent or unknown mode, challenge or context is malformed.
**(viii) Rules for a historical replay (never a CURRENT decision, never freshness):** (a) mode 2, `has_origin = 1`; (b) `delivery_proof` verifies for the **replay's own** request id, challenge and current reader authorization (R7 s2: current read authorization is required now); (c) `origin_proof` verifies over `ORIGIN_ATTEST_V1`; (d) `original_operation_binding_digest` equals the digest the consumer recomputes from the operation binding it holds, `original_s2_delivery_digest` equals the `s2_delivery_digest` frozen in that operation's evidence (read from `s2-evidence/<operation_binding_digest>`; 9.5), and `original_result_digest` equals the original delivery's `result_digest`; (e) the result recomputes from its variant and visibility exactly as in (vii c). **Freezing and historical replay therefore reference the same original delivery by one digest; the replay's current authorization and challenge are authenticated by its own `delivery_proof` and are never part of what the original operation froze.**
**Operation uniqueness.** Two request ids, challenges or readers with the same query and visibility class have the same `result_digest` and **different** envelope bytes. **A result digest shared by two deliveries is not a unique operation proof**: uniqueness comes only from `operation_binding_digest` and the delivery digest frozen into that operation's evidence (9.5). Any field that affects meaning (`read_class`, `delivery_mode`, basis, request, challenge, reader, visibility, every `original_*` field) is inside the bytes `delivery_proof` covers; changing any of them changes the proof input.

### 9.3 Closed variants (exactly one; positional bytes, required and forbidden fields, bounds)
Body bytes follow the tag in the `result_digest` preimage (9.2 iii); `BASIS_SLOT` follows the body (never duplicated inside it). `ENTRY_REF` = `BYTE_STRING` 1..512, opaque here (the Annex REF mapping is unassigned, b1/D3 held); `STATE_NAME`, `REASON_CODE` = `BYTE_STRING` of the 4 profile; `SCOPE` = three `BYTE_STRING` (instrument, timeframe, era_id); `SCOPE_HEADS` = `LIST<{SCOPE, BYTE_STRING journal_id}>` 1..64 sorted by scope bytes, one entry per scope; `BASIS_VECTOR` as in 4. A field not listed for a variant is **forbidden** (malformed if present).
| Tag | Variant | Body fields, in order | Slot | Visibility class | Deterministic rules and bounds |
|---|---|---|---|---|---|
| 1 | `FOUND` | `ENTRY_REF entry_ref`; `STATE_NAME governed_state`; `LIST<{ENTRY_REF, STATE_NAME}> chain_evidence`; `SCOPE_HEADS scope_heads` | present=1 | 1 or 2 | chain 0..32, **order significant** (queried entry first, survivor last; empty = the entry is its own survivor); a cycle is `CONFLICT(CHAIN_CYCLE)`, never FOUND. **Forbidden:** `state_class`, `terminal_by_source` (they are consumer-derived, 9.4), candidates, reasons, retryable, required_basis, any `lookup_*` field |
| 2 | `NEAR_MATCH` | `LIST<{ENTRY_REF, STATE_NAME, LIST<REASON_CODE> differing_dimensions}> candidates` | present=1 | 1 or 2 | 1..32 candidates sorted by `ENTRY_REF` bytes, unique; each dimension list 1..16 sorted unique. **Forbidden:** a singular `entry_ref` |
| 3 | `ABSENT_COMPLETE` | `UINT8 lookup_era_scope`; `LIST<SCOPE> searched_scopes`; `SCOPE_HEADS scope_heads`; `UINT8 lookup_complete` | present=1 | 1 or 2 | `lookup_era_scope` = 2 (`ALL_ERAS`) only (an ERA_1_ONLY lookup is `INCOMPLETE`); `searched_scopes` equals the request's `required_scopes` **exactly** (1..64 sorted) and the scope set of `scope_heads`; `lookup_complete` = 1 only. **Forbidden:** any entry reference, candidates, chain, governed state. **Absence is official only with a validated proof**; a shape-valid result is `UNPROVEN` |
| 4 | `INCOMPLETE` | `LIST<REASON_CODE> reasons` | present=1 | 1 or 2 | 1..16 sorted unique (for example `TOO_MANY_JOURNALS`, `ALL_ERAS_COVERAGE_INCOMPLETE`, `CHAIN_ORPHAN`) |
| 5 | `CONFLICT` | `REASON_CODE reason`; `LIST<{ENTRY_REF, STATE_NAME}> candidates` | present=1 | 1 or 2 | candidates 1..32 sorted unique; `reason` `TWO_SURVIVORS` needs at least 2 (a consumer check); `CHAIN_CYCLE` lists the cycle members |
| 6 | `STALE` | `BASIS_VECTOR required_basis` | present=1 (**the slot carries `actual_basis`**) | 1 or 2 | `required_basis` 1..8; malformed if `actual_basis` satisfies `required_basis` under the comparison of 4 (equal journal and epoch, `seq` not lower, equal heads); an `actual_basis` that is `NOT_COMPARABLE` is a legitimate stale. `actual_basis` is **not** repeated in the body |
| 7 | `UNAUTHORIZED` | none | present=0 | 0 only | nothing may follow the (empty) body except the slot byte; can never satisfy `min_basis`, freshness or absence |
| 8 | `UNAVAILABLE` | `UINT8 retryable` | present=0 | 0 only | `retryable` is 0 or 1 only; never satisfies freshness or absence |
An unknown tag, a second variant, a missing, extra or forbidden field, an out-of-order or duplicated list item, an over-bound list, a wrong digest, a visibility class not allowed for the tag, or a `BASIS_FORK` is malformed. ERA_1-only or structural absence is `INCOMPLETE`; the replica's `ALL_ERAS` lookup always appends `ALL_ERAS_COVERAGE_INCOMPLETE` (`search.py:87-91`).

### 9.4 Terminal evidence and eligibility
`state_class` (`LISTED_REGISTRY_CORE`, `LISTED_REPLICA_ONLY`, `UNLISTED`; for example DISCARDED: exact string, no lifecycle state voted) and `terminal_by_source` (`TERMINAL_BY_SOURCE` only for the three names item 3 gives as examples, which do not exhaust the terminal states; every other state is `TERMINAL_UNDETERMINED`) are **not fields of the FOUND response and are not in `result_digest`**. They are derived by the consumer from `governed_state` through a closed mapping named by a `derivation_policy` `POLICY_REF`, and recorded in the companion's `derived` block (9.5). The mapping adds no authority and votes on no lifecycle. Chain cycle => `CONFLICT(CHAIN_CYCLE)`; orphan survivor => `INCOMPLETE(CHAIN_ORPHAN)`; two survivors => `CONFLICT`; longer than 32 => `INCOMPLETE`; QUARANTINED => FOUND, not eligible. Identification (FOUND, exact, terminal) is separate from eligibility (E1: none by default) and from consumption (8).

### 9.5 Binding S2 evidence and the companion to the operation, on every path
`s2-evidence/<operation_binding_digest>` (immutable, non-authoritative) holds: `operation_binding_digest`, `result_digest`, the original **`S2_DELIVERY_PACKAGE`** (envelope bytes, `delivery_proof`, and the originating statement `origin_proof` over `ORIGIN_ATTEST_V1`, 9.2 v), the `s2_delivery_digest` (envelope bytes only, 9.2 vi), and the companion. The operation evidence (`OPERATION_EVIDENCE_V1`, 5.2) additionally freezes `s2_delivery_digest` next to `s2_result_digest`, so the delivery the decision was taken on is bound to the operation, not only the shared result.
**Companion, closed by variant (`S2_COMPANION_V1`).** Positional header for every variant: `BYTE_STRING "SALIX_R57_S2_COMPANION_V1"`; `UINT16 1`; `HASH256 operation_binding_digest`; `HASH256 result_digest`; `HASH256 s2_delivery_digest`; `UINT8 variant_tag` (equal to the S2 variant); `UINT8 read_class`; `HASH256 visibility_digest`. Then the delivered **body bytes verbatim** (9.3), then the `BASIS_SLOT`, then, **for `FOUND` only**, the `derived` block: `UINT8 state_class` (1 `LISTED_REGISTRY_CORE`, 2 `LISTED_REPLICA_ONLY`, 3 `UNLISTED`); `UINT8 terminal_by_source` (1 `TERMINAL_BY_SOURCE`, 2 `TERMINAL_UNDETERMINED`); `POLICY_REF derivation_policy`. Every other variant has **no** `derived` block (a `derived` block on a non-FOUND companion is malformed). `report_companion_digest = SHA-256(companion bytes)`. A consumer recomputes `result_digest` from the verbatim body, the `visibility_digest` and the slot, and checks it equals the header's; `ABSENT_COMPLETE`'s companion has **no entry reference**; `UNAUTHORIZED` / `UNAVAILABLE` companions carry the empty body or `retryable` and a slot with `present = 0`. The revision 5 `EXISTING_IDENTITY_EVIDENCE_V1` shape applies to FOUND only. No section 28 key is added.
**Symbolic field examples** (names, not bytes; `H(x)` is a digest of x; the five required by the Manager's review):
1. *Current FOUND*: delivery `{mode 1, read_class 1, result_digest = H(CRD‖VIS₁‖1‖body‖slot), request_id R7, challenge C7, reader_context_digest RC, visibility = FULL_REGISTRY, slot = present 1 [(journal J1, epoch E, seq 41, head h41)]}`; body `{entry_ref = ENTRY(F1,v1,B1), governed_state = ACTIVE_NAME, chain_evidence = [], scope_heads = [(SC1,J1)]}`; companion `{header(OBD, result_digest, SDD, tag 1, read_class 1, VIS₁), body verbatim, slot, derived{state_class 1, terminal_by_source 2, derivation_policy PR1}}`.
2. *Current ABSENT_COMPLETE*: body `{lookup_era_scope 2, searched_scopes = [SC1, SC2], scope_heads = [(SC1,J1), (SC2,J2)], lookup_complete 1}`; slot present 1 with two entries (J1, J2); companion `{header(... tag 3 ...), body verbatim, slot}` with **no entry reference and no derived block**.
3. *STALE*: body `{required_basis = [(J1, E, seq 50, h50)]}`; slot present 1 carrying `actual_basis = [(J1, E, seq 41, h41)]` (not repeated in the body); companion `{header(... tag 6 ...), body verbatim, slot}`.
4. *UNAUTHORIZED*: body empty; slot `present 0`; visibility class 0; `result_digest = H(CRD‖VIS₀‖7‖‖present0)`; companion `{header(... tag 7 ...), empty body, slot present 0}`; never satisfies `min_basis` or absence.
5. *Historical replay*: package `{envelope{mode 2, read_class 3, result_digest = the ORIGINAL RD₁, request_id R9 (replay's own), challenge C9 (fresh), reader_context_digest RC' (current reader), VISIBILITY_V1 (original, hashing to VIS₁), slot (original), original_operation_binding_digest OBD, original_request_id R7, original_result_digest RD₁, original_s2_delivery_digest SDD}, delivery_proof (over the envelope, authenticates R9/C9/RC' now), has_origin 1, origin_proof (over ORIGIN_ATTEST_V1 = OBD‖SDD, stored since freeze)}`. The consumer verifies the two proofs separately, recomputes OBD from its held binding, and reads `s2-evidence/OBD` to check SDD equals the digest frozen in the operation evidence; result: historical evidence only.
| Path | Durable anchor | Retrieval |
|---|---|---|
| final exists (accepted or reuse) | `REPORT_DISPOSITION` additive keys `operation_binding_digest` and `report_companion_digest` | by the final |
| before reserve (stage E) | none in any journal: only the content-addressed object | **by digest only**: the key is `operation_binding_digest`, so a retriever must hold the whole binding (type, ids, generations, subject, namespace, package hash) and recompute it. **Lookup by `operation_id` alone is HELD**: it needs an index (I-IDX-1) that does not exist, and a caller must not guess the generations |
| released (claim released) | the existing `CLAIM_RELEASED` record names `claim_id`, a field of the binding; the object is correlated through it | by digest, as above; the released record only corroborates |
Absence of the object, of a final, or of an index entry is **not** absence of the operation. A durable journal anchor for the two no-final paths needs a new record kind or index: held (I-IDX-1). R7 s2's exact originating-operation binding holds only when the originating evidence (I-AUTH-1) signs `operation_binding_digest`; this document specifies bytes, not a signer. The section 28 report keeps **exactly 23 entries** (`report.py:27, 100-101`); the companion rides on the disposition body, never as a 24th key. Any section 28 change is a source act and is not made here.

## 10. Stage semantics, replay, cutover, identifiers

Stage E (before reserve): no claim, nothing to release, **evidence-only** (8). Stage R (claim BOUND, then refused): `_reject` releases the component claim; a **different** request may then be rebound (F-R5-3); a **same-request replay is now refused** at the caller (`CLAIM_NOT_ACTIVE`, 3.3 C-2) before any work, so it neither submits nor issues a baseline claim. Stage C: the single effect. **Replay:** `get_recorded_result(operation_id, content_request_digest)` is distinct from a current read; it requires current read authorization now (R7 s2); it is delivered as `REPLAY_DELIVERY` (mode 2) naming the original `operation_binding_digest`, request id, result digest and the frozen `s2_delivery_digest`, with the originating `origin_proof` carried and verified **separately** from the replay's own `delivery_proof` (9.2 v, viii); it binds operation id and digest (`OP_ID_CONFLICT`); it is historical evidence only and never satisfies a CURRENT decision or freshness. Companion and delivery linkage for a replay is read from the frozen evidence object, never recomputed. Cutover: finals carry `result_contract = "R57-RC1"`; ACCEPTED/REUSED carry `result_ref`; a final is legacy only before a platform-recorded cutover position (I-CUT-1), otherwise `LEGACY_OR_UNDECLARED` and fail closed; marker without ref is `RESULT_REF_MISSING_IN_CONTRACT_FINAL`; no downgrade from `REGISTRY_ENTRY` to `REPLICA_FEATURE_KEY`.
Identifiers: the current check `^[A-Za-z0-9][A-Za-z0-9_.\-]{0,63}$` with `.match` accepts a 64-character token plus a trailing line feed (kept in the key) and accepts `..`, which storage refuses for instrument, timeframe and feature_id (CODER-run read-only, revision 2). Strict profile: whole-token ASCII, 64 for tokens, 128 bytes for version, `..` refused; no stored identity is stripped or normalized; non-conforming existing names are `LEGACY_NONCONFORMING_IDENTIFIER`.

## 11. Disposition of every material conflict

| Conflict | Disposition |
|---|---|
| R7 s2 fencing vs two-head replica | official = one conditional effect (held I-ATOM-1); two-step = isolated legacy characterization; no new relaxation |
| rev 4 replica `recover`, `dispose`-after-consume, contention in D1, fence via `ATTEMPT_REJECTED` | **withdrawn** (replica mechanisms; new relaxations) |
| rev 4 X-03 "A no longer spent-pending after D3" | withdrawn (wrong); race table in 7 |
| permanent fence by `PREDECESSOR_MOVED` | withdrawn: not provable without commit exclusion; only immutable N conflict is permanent |
| D1 labelled ACCEPTED by `_order_state_at` | necessary future change recorded (SPENT); not made here |
| baseline step as staging | mutation-capable; excluded from phase P; no early identity issuance; characterized by tests |
| same-request replay under a RELEASED claim; stranded baseline claim | **corrected in code** (3.3 C-2, executed controls in 13); F-R5-1, F-R5-3 and F-R5-6 remain characterized and unrepaired |
| Y-12 proof inputs | stable `result_digest` separated from authenticated `S2_DELIVERY_V1`; revision 7 puts `visibility_digest` **into** the result preimage so the equality claim matches the hashed bytes (9.2) |
| variants without a vector | `BASIS_SLOT present=0`, never satisfies freshness or absence |
| V-04 and the "unreachable" shared-key claim | `evidence_digest` contains `operation_binding_digest`; shared objects are only stable content |
| evidence binding with no final | operation-keyed object; durable anchor held (I-IDX-1) |
| freeze crash, changed basis, rebind, delayed original | freeze matrix 5.4 |
| REUSE versus NEW | separate effects, kind-derived state (8) |
| manifest-only false replay in `_accept` | fixed in code (3.3 C-1); proposal text separates service / pipeline / proposed binding (6.2, 7); no `binding_hash` is inferred from legacy N |
| inactive-claim re-entry | fixed in code (3.3 C-2); characterization updated deliberately |
| REUSE common authority; no-claim | `COMMIT_REUSE` carries P1-P9 (2.1) plus R1-R3 and needs a claim; no claim = evidence-only (8) |
| NEW omitted the configuration generation, REUSE the reservation generation | one shared list P1-P9 (2.1); `OPERATION_BINDING_V1` gains `reservation_generation` (5.1) |
| replay delivery carried only `original_request_id` and `original_result_digest` although the rules required the binding digest | mode 2 tail has four explicit `original_*` fields; originating statement `origin_proof` verified separately from `delivery_proof` (9.2) |
| derived `state_class` / `terminal_by_source` shown as FOUND fields | consumer-derived in the companion's `derived` block under a `derivation_policy`; not in the response or `result_digest` (9.3, 9.4, 9.5) |
| "reasons or candidates" and "retryable?" in the companion | per-variant exact bytes (9.3, 9.5) |
| a changed attempt under the same consumed claim read as a permanent class | `ATTEMPT_MISMATCH_SAME_CLAIM` is a refused presentation; `SPENT_OTHER_ACCEPTED` needs a different immutable claim witness (6.2) |
| decision rules for S2; unique operation proof | authoritative-current class, CURRENT query, result/envelope basis equality; delivery digest frozen; result digest alone is not a unique proof (9.2, 9.5) |
| no-final lookup without I-IDX-1 | by digest only; by operation id HELD |
| companion where no entry exists | variant-specific `S2_COMPANION_V1` (9.5) |
| 23-entry report | companion on the disposition; no section 28 change |
| 64 scopes vs 8 basis entries | `SCOPE_HEADS` <=64 vs `BASIS_VECTOR` <=8 |
| identical-head fork | `BASIS_FORK` |

## 12. Adversarial vectors (PROPOSED outcomes for proposal text; none executed. The F-R5 rows of 3.1 are executed controls and are listed separately in 13)

Counts are computed from this table by script and reported in the return (see 13).

Evidence and operation binding:
| ID | Input | Expected |
|---|---|---|
| V-01 | same package rebuilt one second later | different `report_hash`; completion uses the frozen bytes only |
| V-02 | resubmission with a changed `SAFE_INTAKE_TS` or evaluator output after the effect | `FROZEN_EVIDENCE_MISMATCH`; no recompute |
| V-03 | frozen objects deleted or corrupted after the pointer, before the effect | `FREEZE_UNAVAILABLE`; nothing spent |
| V-04 | two operations, same subject and manifest, **identical query, variant body, basis slot and visibility digest** | same `entry-preimage` key and same stable `result_digest`; different `operation_binding_digest`, `evidence_digest`, `s2_delivery_digest` and `s2-evidence` keys. If the query, body, basis or visibility digest differs, the preimage differs and `result_digest` differs (9.2 iii) |
| V-05 | second `attempt-evidence/<build_id>` with a different digest | `ATTEMPT_EVIDENCE_CONFLICT` |
| V-06 | S2 readback issued through a claim-issuing lookup | refused as phase P step |
| V-07 | D3 or commit body whose hashes differ from the frozen evidence | refused |
| V-08 | D3 CAS time used as report time, or the reverse | refused |
| V-09 | operation binding missing type, any of the three generations (grant, configuration, reservation), subject or namespace | malformed |
| V-10 | evidence key derived without `operation_binding_digest` | refused (would allow cross-operation sharing) |
| V-11 | operation evidence missing `s2_delivery_digest`, or companion/delivery not matching the frozen digest | refused; the same result with a different delivery is not the same operation proof |
| V-12 | same query, body and basis, **different visibility class** (FULL_REGISTRY vs RESTRICTED_SCOPES) | different `visibility_digest` and therefore different `result_digest` |
| V-13 | mode 1 envelope containing any `original_*` field, or mode 2 missing one | malformed |
| V-14 | mode 2 package with `has_origin = 0`, or mode 1 with `has_origin = 1` | malformed |
| V-15 | operation binding built with a different `reservation_generation` | different `operation_binding_digest`; P4 refuses a stale value |

Legacy spent states (characterization of the replica; no repair):
| ID | Input | Expected |
|---|---|---|
| W-01 | consume without D3, then reserve same subject | `SUBJECT_ALREADY_CLAIMED` |
| W-02 | same, `replace_creation` | `OLD_LINEAGE_SUCCEEDED_REUSE_NOT_RECREATE` |
| W-03 | same, `release` | `CLAIM_NOT_BOUND` |
| W-04 | same request after expiry via `reserve` | `ORDER_EXPIRED` |
| W-05 | released control, linked replacement | permitted |
| W-06 | consumed, no D3, N readable and empty | `SPENT_UNRESOLVED`; no repair path here |
| W-07 | worker passes S2b, pauses before the N append, an external scope moves, C records a fence, the delayed append on the unchanged N head | may still win; `ACCEPTED_AFTER_ADVISORY_FENCE`; no permanent-fence claim |
| W-08a | N holds the version with a **different `manifest_hash`** | actual `VERSION_CONFLICT`: `SPENT_CONFLICT_PERMANENT` (proven from N) |
| W-08b | N holds the version with the **same `manifest_hash`** and a different immutable claim witness | manifest-only false replay: `ACCEPTED_BY_OTHER_OPERATION`, `SPENT_OTHER_ACCEPTED` for this claim only; **no** subject or `binding_hash` conclusion; spent loser not released |
| W-08d | N holds the version with the same manifest and **this operation's own** claim witness; a changed attempt or report is presented | that presentation is refused (`ACCEPTED_BY_OTHER_OPERATION` / `REPLAY_EVIDENCE_MISMATCH`); the recorded attempt remains replayable; no permanent class (`ATTEMPT_MISMATCH_SAME_CLAIM`) |
| W-08c | legacy N record without `claim_witness` | `SPENT_UNKNOWN`; no inference |
| W-09 | N unreadable or objects missing | `SPENT_UNKNOWN`; hold |
| W-10 | order state of a consumed, un-accepted claim | must read `SPENT` (necessary future change; today `ACCEPTED`) |

Contention:
| ID | Input | Expected |
|---|---|---|
| X-01 | same feature/program, `price_basis` BID vs ASK | two subjects, one contention key; official: second refused at the effect |
| X-02 | A.commit and B.commit concurrently (official) | exactly one commits; the other refused, nothing consumed, its claim BOUND |
| X-03a | A `SPENT_UNRESOLVED`, then B.D1 (legacy, different subject, same feature key) | B may spend; the first N append wins; the loser is refused by the pipeline guard (same manifest) or `VERSION_CONFLICT` (different) and stays CONSUMED |
| X-03b | A `D3_PRESENT_NO_FINAL`, then B.D1 (legacy) | service does not consult it; pipeline refuses B as above |
| X-03c | A `FINAL`, then B.D1 (legacy) | same |
| X-03d | A paused after its spend at the first N append, B completes, A resumes on its original head | A refused `ACCEPTED_BY_OTHER_OPERATION`; one N record; both claims CONSUMED; cold replay of A still refused (executed control 13) |
| X-04 | equal `binding_hash`, different operation | duplicate; official NEW refused |
| X-05 | same operation id and `evidence_digest` replayed | idempotent, one outcome |
| X-06 | scope vector moves after S2 | official refuses `PREDECESSOR_CHANGED`; replica does not check it |
| X-07 | `COMMIT_NEW` with a stale configuration generation (all else valid) | `CONFIG_STALE`; nothing consumed, claim BOUND |
| X-08 | `COMMIT_REUSE` with a stale reservation generation (all else valid) | `RESERVATION_STALE`; nothing consumed |

Reuse, reports, readback:
| ID | Input | Expected |
|---|---|---|
| Y-01 | REUSE, before and after settlement | same derived state by kind; no D3 sought for this claim |
| Y-02 | final and consumed record disagree on kind or `reuse_digest` | `CONSUMED_KIND_CONFLICT` |
| Y-03 | REUSE whose proof D3 names this claim | refused |
| Y-04 | NEW final with a BOUND claim | `NEW_FINAL_REQUIRES_SPENT_CLAIM` |
| Y-05 | legacy ACCEPTED_UNREFERENCED, cold restart and cutover | fail closed |
| Y-06 | report with an extra entry | refused (exactly 23) |
| Y-07 | companion digest not matching the stored companion | refused |
| Y-08 | 64 required scopes mapped to more than 8 journals | `INCOMPLETE(TOO_MANY_JOURNALS)` |
| Y-09 | same (journal, epoch, seq), different head hash | `BASIS_FORK` |
| Y-10 | `scope_heads` journals differ from the basis vector's | malformed |
| Y-11 | envelope with absent `delivery_mode`, consumer requires CURRENT | malformed, never inferred current |
| Y-12 | same query, two request ids or readers, **identical body, basis slot and visibility digest** | equal `result_digest`, different envelope bytes and proof input (the visibility digest is in the preimage; `reader_context_digest` is not) |
| Y-13 | `read_class` or `delivery_mode` or basis or challenge changed, all else equal | different proof input; old envelope fails the fresh challenge |
| Y-14 | UNAUTHORIZED/UNAVAILABLE with a basis slot `present=1`, or other variants with `present=0` (STALE's slot is `present=1` and carries `actual_basis`) | malformed |
| Y-15 | REUSE when the entry's state is not in `reusable_states` at the effect | refused, nothing consumed, claim BOUND |
| Y-16 | REUSE with no claim (stage E or released) | evidence-only: no consumption, no `COMMIT_REUSE`, no reuse authority |
| Y-17 | REUSE failing any one of P1-P9 (originating evidence, grant, configuration or reservation generation, order liveness, claim/attempt state, review, frozen pointer, a required head) | refused with that predicate's code, as `COMMIT_NEW` would be; nothing consumed |
| Y-18 | ABSENT_COMPLETE companion carrying an `entry_ref` | malformed (variant-specific companion) |
| Y-19 | envelope basis slot differs from the result's, or `read_class` is not authoritative-current, or the query was not CURRENT | refused as a decision input |
| Y-20 | REPLAY_DELIVERY used to satisfy a CURRENT decision, or lacking any `original_*` field | refused (malformed or not a decision input) |
| Y-21 | no-final lookup by `operation_id` alone | held (I-IDX-1); by digest only |
| Y-22 | any variant carrying a field forbidden for it (for example FOUND with `state_class`, ABSENT_COMPLETE with an `entry_ref`, STALE with a body `actual_basis`) | malformed |
| Y-23 | companion `derived` block on a non-FOUND variant, or absent on FOUND | malformed |
| Y-24 | STALE whose `actual_basis` satisfies `required_basis` | malformed |
| Y-25 | visibility class 0 on a variant other than UNAUTHORIZED/UNAVAILABLE, or class 1 or 2 on those two | malformed |
| Y-26 | ABSENT_COMPLETE whose `searched_scopes` differ from the request's `required_scopes` or from the scope set of `scope_heads` | malformed; never absence |
| Y-27 | replay whose `original_s2_delivery_digest` differs from the digest frozen in the operation evidence | refused |
| Y-28 | replay with a valid `delivery_proof` and a missing or invalid `origin_proof` | `UNPROVEN_ORIGIN`; not a decision input |
| Y-29 | replay with a valid `origin_proof` and an invalid `delivery_proof`, or a replayed old envelope against a fresh challenge | refused (stale or unauthorized copy) |

Freeze and delivery:
| ID | Input | Expected |
|---|---|---|
| F-01 | crash after objects, before pointer | orphans inert; fresh freeze permitted, first pointer wins |
| F-02 | crash after pointer, before effect | restart uses frozen bytes or `FREEZE_UNAVAILABLE` |
| F-03 | basis moved after freeze | `PREDECESSOR_CHANGED`; new operation id required |
| F-04 | second digest for the same pointer | refused |
| F-05 | delayed original versus retry, same operation id | one outcome by readback; differing digest `OP_ID_CONFLICT` |
| F-06 | a no-final path (before reserve or released) | operation-keyed object only; durable anchor held (I-IDX-1) |
Unreachable by construction (identified, not behaviour-tested): a D3 naming its own future D1 (hash order); a D4 before its D3; releasing a CONSUMED claim (`CLAIM_NOT_BOUND`); explicit revocation of a consumed order (`ORDER_TERMINAL_AUDIT_ONLY`); an official `SPENT_*` state (the official effect is atomic); two different operations sharing one `operation-evidence` key **only because `evidence_digest` contains `operation_binding_digest` (V-10 is the control)**.

## 13. Executed controls (CODER_AUTHORED_EXECUTION; code behaviour only; qualifies nothing)

Vector count (computed by script from section 12, lettered variants counted separately): V 15, W 13, X 11, Y 29, F 6, total **74** (rev 6: 59; rev 5: 49; rev 4: 40). The rows added at revision 7 (V-12..V-15, W-08d, X-07, X-08, Y-22..Y-29) are PROPOSED outcomes for proposal text and **none was executed**. The executed controls below are separate from these proposed vectors.

**Files:** `tests/trk_stage_a/test_r57_exact_replay_guard.py` (revision 6, 13 tests) and `tests/trk_stage_a/test_r57_baseline_retry_characterization.py` (revision 6, 13 tests; three rev 5 tests CHANGED DELIBERATELY and marked CORRECTED, two added) and `tests/trk_stage_a/test_r57_recovery_replay_controls.py` (**revision 7, new, 12 tests**, characterization of existing code, below). Runtime change: `stage_a/tracker/pipeline.py` only (3.3), at revision 6; **revision 7 changes no runtime file**. One generated table, `docs/closeout/TRK-STAGE-A-R54-E03-AUDIT.md`, was regenerated mechanically by its own tool because it counts negative-control assertions in cited test files and the new test files add counts to the `errors.py` and `clocks.py` rows (no content decision); it was regenerated again at revision 7 if the new file changed those counts (the return lists the changed paths).
**Before witnesses (original rev 5 code, same tests):** 9 of the 13 guard tests fail (the paused-A and paused-B interleavings, both orderings, cold replay, changed attempt, changed report/time, pre-released claim, the guard-direct test); 4 of the characterization tests fail. Manager scenario reproduced by me at `Rig()` with A and B (`price_basis` BID vs ASK): both `accepted_ok` True with the same authority reference, one namespace record, B's claim BOUND. F-R5-4 reproduced: after A's exact structural release and B reserved first, A's replay issued a second ACTIVE structural claim and failed on its older RELEASED claim (`CLAIM_NOT_ACTIVE:RELEASED`), B hit `PENDING_CLAIM_EXISTS` and was released (baseline claims `[REQ-1 RELEASED, REQ-1 ACTIVE]`).
**After witnesses:** the 26 tests pass. A then B (and B then A), warm and cold: the loser raises `ACCEPTED_BY_OTHER_OPERATION`, one N record carries the winner's attempt, the unspent loser is RELEASED. Paused-after-spend interleavings (A paused at its first N append while B completes, and the reverse): one N record, both claims CONSUMED (two `CLAIM_CONSUMED`, no `CLAIM_RELEASED`), the paused operation refused, and a cold replay of the loser still refused with no new record. Exact replay warm and cold: the same authority reference and zero extra records. Changed attempt, changed report or time (different `FixedClock`): refused (`ACCEPTED_BY_OTHER_OPERATION`, `REPLAY_EVIDENCE_MISMATCH`). Pre-released claim: `CLAIM_NOT_ACTIVE`, no record. Revoked loser order: refused at reserve; revoking a consumed order is audit-only and the replay still returns the winner. Different manifest: `VERSION_CONFLICT`. Guard-direct: corrupt witness, missing witness, wrong attempt, wrong feature key, missing claim, other order, other request, other subject, differing report hash, and each of verification, certification, materialization, graph and program hashes each refuse; the exact replay passes. B-first scenario after the fix: A's replay is `CLAIM_NOT_ACTIVE` with no structural claim (baseline claims `[REQ-1 RELEASED]`), B stays BOUND, then reaches `CLAIM_NOT_CONSTRUCTION_AUTHORIZED` (`[REQ-1 RELEASED, REQ-2 ACTIVE]`), with no identity, creation record, namespace record or consumption. `certify` and `_register_baseline` are patched to raise and are not called on A's replay.
**Negative controls (applied to runtime code one at a time, file restored from a copy; none committed):** removing the attempt/feature-key check fails 2; the recorded-witness comparison fails 1; the recorded-result comparison fails 2; removing the guard call (rev 5 behaviour) fails 7; removing the run-level inactive-claim check fails 5 across both files. **Removing the claim-state check alone fails nothing**: it is redundant, because a RELEASED or BOUND claim has no consumption witness and is refused by the next check (defence in depth, said plainly). Rev 5's own mutations (auto-release, foreign release, construction grant, baseline skipped) were run at rev 5 and are not re-run. One tooling error is disclosed: a `git checkout` used to undo a mutation also discarded the then-uncommitted fix once; I re-applied it from the same script and thereafter restored from a copy.
**Revision 7 execution-evidence controls** (`tests/trk_stage_a/test_r57_recovery_replay_controls.py`, 12 tests, CODER_AUTHORED_EXECUTION, real `TrackerPipeline.run` and the real `separated_handlers.accept`). **Existing coverage at the revision 6 head, cited and not duplicated:** same-request crash after consumption before N: `test_pipeline.py::test_crash_after_consume_before_accept_then_restart_completes_once`; unknown commit (ack lost, write dropped): `test_pipeline.py` unknown-commit tests; landed or not landed attempt position: `test_r52_pipeline_attempt_time.py`, `test_r52_attempt_time.py`; exact replay warm: `test_pipeline.py::test_rerun_is_idempotent`; separated acceptor crash-after-effect, duplicate accept job, tampered inputs: `test_r40_separated_handlers.py`. **Missing before, added:**
- *Spent before N* (`CLAIM_CONSUMED` written, the namespace append crashes): a same-request restart completes once and an exact replay, warm and cold, adds nothing and returns the same authority reference. **LIMIT pinned, not endorsed (3.3b):** with a changed attempt the restart completes the spent claim (one N record carrying the new attempt, one `CLAIM_CONSUMED`) and the original attempt is then refused `ACCEPTED_BY_OTHER_OPERATION` on a cold replay; with a different `FixedClock` the restart records the **new** report hash and the original-clock replay then gets `REPLAY_EVIDENCE_MISMATCH`. A rival subject that completes first leaves the spent claim refused, never released.
- *UnknownCommit then replay*: a landed unknown commit followed by warm and cold replay returns the same authority with no extra records; an unlanded one is retried and a rival cannot take the record.
- *Actual separated acceptor* (`SH.accept` over a `FileObjectStore`, cold by construction): an exact replay adds no record; a changed attempt, a changed request, a changed report hash and a changed certification hash are each refused or held (`ACCEPTED_BY_OTHER_OPERATION` or `REPLAY_EVIDENCE_MISMATCH`). **LIMIT pinned (3.3a):** the handler payload carries no order id or subject key, so the guard cannot assert them (a guard-direct test passes without them and refuses a wrong one when supplied); missing order or subject on that path is **not** detectable by the guard.
Before and after journal counts are asserted in the tests themselves (component and namespace journal record kinds counted before and after each replay). Negative controls (each applied to the runtime file, restored from a copy, none committed): removing the guard call fails 8 of the 12; removing the attempt check fails 2; removing the recorded-result comparison fails 3; making the guard demand `pkg.order_id` and `adm.subject_key` (which breaks the handler) fails 5; removing the guard's claim request-id check fails **0** (redundant: the claim id is derived from the request id; said plainly). **No new false success was found beyond the two acknowledged limits.** Fail-closed repair recommendation, **not implemented**: on the official path record an attempt id and a report digest in `CLAIM_CONSUMED` and compare them on recovery; the single conditional effect (2) does this by construction because `evidence_digest` is bound at the spend.
**Downstream callers checked by reading:** `composition.py` (consumes `out.accepted.kind`; a refusal now raises, as `VERSION_CONFLICT` already did); `separated_handlers.accept` calls `_accept` directly with a job payload lacking order id and subject key (named limit, 3.3a); `separated_row_handlers` does not call `_accept`. The whole local suite after C-1 and C-2: 4586 passed, 3 failed (the three rev 5 characterization tests that pinned the old limitations), 1 skipped, 126 subtests; those three were then changed deliberately. Hosted whole-suite results for the final head are in the return message, not here, so this file does not point at its own commit.
**Limits:** simulation rig, FixedClock, supplied ABSENT, in-memory/file stores; interleaving is deterministic (patched append), not a physical race; the cold replica is `Rig(store=raw_store)`; the unspent-loser release reuses the existing `VERSION_CONFLICT` policy and is not new authority; no claim of cross-head atomicity; no qualification; the Manager's extracted-method and `Rig()` runs were reproduced, not independently derived.

## 14. Decisions and inputs

Manager-adjudicable from sources: M1-M6 as in section 0.
New policy choices: C1 (conditional), C2 profile, C3 reference form, C5 Registry-wide uniqueness, C6 empty version refused, E1 default empty reusable set (and the REJECTED_INVALID exception), E4 cutover position, E5 `UNPROVEN` replica results only for synthetic controls. R-REP is settled by the Manager (two-step = characterization only).
Genuine inputs that drafting cannot manufacture (all held, none appointed): **I-ATOM-1** (required for official `COMMIT_NEW` and `COMMIT_REUSE`), I-AUTH-1, I-REG-1, I-PROOF-1, I-AUD-1, I-CLK-1 (strict Branch A), I-POL-1, I-RES-1, I-CUT-1, I-ENV-1, **I-IDX-1** (journal anchor for no-final paths), b1/D3 (entry layout, REF code).

## 15. Implementation outline (NOT started)

Dependency order for a future separately authorized batch: types and encoders (4, 9.2, 9.3); operation-binding and evidence objects (5); `COMMIT_*` interface stubs that always refuse (held on I-ATOM-1) and the predicate list P1-P9 as a pure checker (2.1); S2 closed schemas, delivery envelope modes and companion (9); companion binding on the disposition; the necessary label change (`SPENT`, 6.1). The revision 5 liveness items F-R5-2 and F-R5-4 are **no longer outstanding**: they were corrected in code at revision 6 (3.3 C-2). No replica two-step work. Official bindings stay held until section 14 inputs are evidenced. The full next segment, specified and not started, is in `TRK-STAGE-A-R57-TRACKER-CLOSURE-MAP.md`, section 8.

## 16. Source and probe limits

Opened this revision (7): this document in full, the cited code at the exact head (`_accept`, `_reject`, `claims.reserve/consume`, `consumed_record`, `separated_handlers`), R7 and the Annex (revision 4 reads carried), the Manager's review. Not re-opened: Registry core beyond revision 2, SHARED_v17, F2/F3. Manager-derived inputs not re-run by me: the two-timestamp report experiment and the cold-replica refusals. The BID/ASK two-subject observation **was reproduced by me** at `Rig()` before the revision 6 correction (13) and is pinned by the guard tests; the extracted-method baseline run was likewise reproduced there. Not established: the approved identity policy text, the full execution environment of certify and the evaluator. INDEPENDENTLY_DERIVED is claimed for nothing.

## 17. Preserved gates

Step 1 `d4e845e24ccf8d8c7f648bb31a5f612b9c7ea19d`, PR408 and base `118ebaa17c8c4cc427ffac356580d2ebc0997784` untouched. D-H, D19/D22 (effectiveness pending, no vote), D15, strict Branch A clock (no Branch B fallback), Health U1-U6, A07 OPEN, P12 UNSATISFIED, 100 qualifiers unawarded, QC34/Stage A HOLD, D4/K3/first-case/per-row acceptance unchanged. R06 stays coder-reported. No merge, force push, governing Drive write, grant, principal or key change, source promotion, award or activation.
