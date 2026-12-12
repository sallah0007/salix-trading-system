# R57 Registry contract package (CANDIDATE REVISION 5, specification only): one conditional effect, bound evidence, characterized legacy limits

```
STATUS      = CANDIDATE PROPOSAL, revision 5. Not adopted. Not a SALIX decision (CODER FINDING != SALIX DECISION; NO_STEP_AUTO_AUTHORIZES_THE_NEXT = TRUE).
SUPERSEDES  = revisions 1-4 (rev 4 = db8b6b4ce6d33714b59832ce7a0ee62ff9b762ba, Manager verdict AMEND). They stay in git history and are not operative.
COMMISSION  = "official Registry rules first" (settled, not re-asked). Trading SALIX Tracker Step 2 only. SALIX AI and Stage B separate.
EXECUTION   = This revision changes this document and adds ONE tests-only characterization file (tests/trk_stage_a/test_r57_baseline_retry_characterization.py). No runtime file is edited.
              Proposal text is not tested; no test pass is claimed for it. The characterization tests pin legacy behaviour only and qualify nothing.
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
| G | exact-head code (rev 4 blobs unchanged): `pipeline.py:120-138, 265-276, 298-313`; `quant_intake_adapter.py:462-472, 495-525`; `report.py:18-29, 89-105`; `claims.py:131-139, 158-192, 194-211, 296-333`; `lifecycle.py:74-99, 146-172, 238-262`; `projection.py:45-64`; `tracker_identity/store.py:83-99, 523-529, 739-835`; `search.py:285`; `intake.py:200-225`; probe_for `b68144c3...`, certify `426f4336...`, materializer `4e93e1eb...` | CODE FACT, candidate/unqualified | sections 2-9 | the replica is not the Registry |

M1 wording: R7 s3 selects, by reference, the **responsibility and effect direction** (a deterministic release/abandon/consume/fence consequence exists, specified in G3/R5). The G3/F5 text is a proposed addendum awaiting source-owner disposition; R7 s9 confers no permission to code.

## 2. The design target: one conditional effect (official); everything else HELD or characterization

R7 s2 requires each mutable dependency of an effect to be HEAD-ordered or atomically fenced, otherwise the dependent effect refuses. A double read plus an unrelated CAS fences nothing. The replica has independent heads (component journal C, per-namespace journal N, object store O) with no cross-head atomic primitive, so the replica **cannot** implement the official effect. The design therefore has exactly two official effects and no official two-step:

**`COMMIT_NEW` (identity issuance) - HELD on I-ATOM-1.** One authoritative conditional effect at one linearization point.
- Inputs: `operation_binding_digest` and `evidence_digest` (5), originating evidence authenticating them (I-AUTH-1), expected bases (component head, namespace head, `SCOPE_HEADS` vector).
- Conditions, all at the linearization point: (1) originating evidence valid and grant generation current; (2) order anchored, unrevoked, unexpired by the trusted-clock predicate (I-CLK-1, strict Branch A, no fallback); (3) claim BOUND, attempt ADMITTED, reservation generation current; (4) no review pending; (5) every required scope head equals the frozen lookup vector, and the id is unique Registry-wide (I-REG-1); (6) **entry-level uniqueness: no entry and no prior NEW commit exists for the contention key (`feature_id`, `feature_version`) or for this `binding_hash`**; (7) `evidence_digest` equals the attempt's frozen pointer and the operation id has no committed result.
- Effects, one durable unit: `CLAIM_CONSUMED` (kind NEW, carrying `evidence_digest`) + `CANONICAL_ACCEPTED` (frozen hashes) + final disposition, or none. There is no consumed-without-accepted state officially.
- Outcome unknown: authoritative readback by `operation_id`; never blind replay.

**`COMMIT_REUSE` (existing identity, no issuance) - HELD on I-ATOM-1 and on an adopted `reusable_states` set (default empty, E1).** Distinct from NEW (8): it consumes the claim with a typed reuse proof and writes a REUSE final; it appends nothing to N and issues no identity.

Everything below the line is **not** a design target: the legacy two-step (D1 consume, later D3 accept) is kept only as an isolated adversarial characterization of what the replica does today (6). No relaxation of any replica check (expiry, grant, BOUND-claim requirement) is proposed.

## 3. Legacy baseline step: characterized, not repaired

### 3.1 What the executed characterization pins (CODER_AUTHORED_EXECUTION; real `pipeline.run`; see 13)
`TrackerPipeline._register_baseline` (optional, only when a `BaselineBinding` is supplied) calls `identity_lookup(ERA_1_ONLY)`, which **issues a store claim** (a mutation), and then `safe_intake_built_identity`. In the shipped store `_governed_construction_authority` is always False, so registration is refused `CLAIM_NOT_CONSTRUCTION_AUTHORIZED`, `_reject` releases only the **component** claim, and:
| Finding | Observation | Class |
|---|---|---|
| F-R5-1 | The baseline structural claim stays ACTIVE; no pipeline step ever releases it (a spy on `release_claim` records zero calls) | intentional hold preserved |
| F-R5-2 | Same request replayed: the replay is allowed to SUBMIT (it runs certification, materialization, verification again) because `claims.reserve` is idempotent per request id and returns the existing **RELEASED** component claim without a new `CLAIM_BOUND`; baseline answers `PENDING_CLAIM_EXISTS:<same claim id>` | limitation: expensive work under a claim that could not consume |
| F-R5-3 | Different request, same subject: a new component claim is bound and released; baseline answers `PENDING_CLAIM_EXISTS:<REQ-1 claim id>`; no baseline claim is created for the new request; the foreign claim is not released | no foreign release |
| F-R5-4 | After the claim expires (or the exact claim is released by a TEST CONTROL), another lookup is permitted and issues a new ACTIVE claim, but for the same request the old EXPIRED/RELEASED claim shadows it at registration (`CLAIM_NOT_ACTIVE:EXPIRED` or `:RELEASED`), so the new ACTIVE claim is stranded until its own expiry and blocks other requests meanwhile | liveness limitation, fail-closed |
| F-R5-5 | In every case: no identity, no creation record, no namespace record, no `CLAIM_CONSUMED`, no final disposition | no acceptance |
| F-R5-6 | The baseline step is mutation-capable: the baseline claim count changes 0 -> 1 although registration is refused | not pure staging |
Limits: simulation rig and stub duty evidence; ERA_1_ONLY; claim expiry through the documented test-only `_wall_now` replacement; release through the store's own `release_claim` as a test control, never a pipeline action. These tests do not show that any specification works.

### 3.2 Specification consequences (proposal)
(a) `_register_baseline` or any claim-issuing lookup is **not** the official S2 stage and cannot be used as pure preparation. Official S2 is a read-only readback operation (9) that issues no claim.
(b) **No independent early identity issuance, including if construction authority later exists.** Today the path from `_register_baseline` through `commit_registration` is the only baseline identity writer and would append an identity to the baseline store **before** `_accept` (the existing test that installs a resolver shows it is reachable under instrumentation). A baseline identity written before the official effect is an independently issued identity that survives a failed or fenced accept. Rule: no identity, claim consumption or creation record may be written by any step that precedes `COMMIT_NEW`; a baseline write, if it is ever authorized, must be a **member of the same single conditional effect** or it stays HELD. Until then the shipped hold (`_governed_construction_authority` False) must not be weakened and no automatic release added.
(c) The F-R5-2 and F-R5-4 liveness limits are recorded for a later separately authorized batch; they are not repaired here.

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
2. **Operation binding** (unique per operation), `OPERATION_BINDING_V1` positional: domain `SALIX_R57_OPERATION_BINDING_V1`; `BYTE_STRING operation_type` (closed: `ACCEPT_NEW`, `REUSE_EXISTING`, `REJECT_INTAKE`); `BYTE_STRING operation_id`; `BYTE_STRING request_id`; `BYTE_STRING order_id`; `BYTE_STRING build_id`; `BYTE_STRING claim_id` (zero length iff no claim exists yet); `UINT64 grant_generation`; `UINT64 config_generation`; `BYTE_STRING subject_key`; `BYTE_STRING namespace`; `HASH256 package_hash`. `operation_binding_digest = SHA-256(bytes)`. Two operations never share it unless every field is equal (the same operation).
3. **Authenticated binding** (R7 s2): originating evidence signed over `operation_binding_digest` (and `evidence_digest` for effects) by the originating signer. Shape only; held on I-AUTH-1. Without it the layers 1 and 2 are unauthenticated records and confer nothing.

### 5.2 Frozen operation evidence
Facts (code reading): `SAFE_INTAKE_TS` is `clock.now_iso()` inside the hashed report body (`quant_intake_adapter.py:501,520`, `report.py:89-96`), so the same package rebuilt one second later verifies with a different hash (Manager derivation); `rec` depends on evaluator behaviour; `probe_for` and `certify` blob ids are code identities, not execution pins. Completion must therefore use **frozen bytes or hold**.
`OPERATION_EVIDENCE_V1` positional: domain `SALIX_R57_OPERATION_EVIDENCE_V1`; `HASH256 operation_binding_digest`; `HASH256 entry_binding_hash`; `HASH256 package_hash, report_hash, certification_hash, verification_hash, materialization_hash`; `HASH256 s2_result_digest`; `HASH256 lookup_binding_digest` (policy ref, era, `SCOPE_HEADS`, lookup `BASIS_VECTOR`); `HASH256 pins_digest`. `evidence_digest = SHA-256(bytes)`; it contains the operation binding, so **two different operations can never share an `operation-evidence` key**.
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

### 6.2 Derived classes (read-only function of C, N and O; writes nothing, grants nothing)
| Class | Evidence | Meaning |
|---|---|---|
| `SPENT_UNRESOLVED` | claim CONSUMED, no D3 visible at the N head read, no conflicting N record | undetermined: **a delayed N append can still win**; hold; no successor |
| `D3_PRESENT_NO_FINAL` | a verified D3 names this consumed record, no D4 | accepted history exists (N is authority); still occupies the key |
| `FINAL` | D4 verified | |
| `SPENT_CONFLICT_PERMANENT` | N holds an immutable record at the same namespace/version with a different `binding_hash` | this operation's D3 can never succeed (provable from N alone; any later D3 would re-read and refuse) |
| `SPENT_UNKNOWN` | N unreadable, objects missing, or ordering not proven | hold; no successor |
There is no `PREDECESSOR_MOVED` permanent class. A replica worker can pass its S2b re-read, pause before its N append, an external scope can move, a fence record can be written in C, and the delayed append on the **unchanged** N head still succeeds (the replica D3 does not check C or external scopes). A local re-read is not commit exclusion, so **no permanent fence is claimed without proven ordering**; the only permanent class is the one decided by immutable N content. A fence record in C (if any legacy writer produced one) is advisory evidence for review and never defeats accepted history: a D3 that lands afterward is `ACCEPTED_AFTER_ADVISORY_FENCE` and flagged for review, not revoked (M2: accepted history is immutable). Legacy records lacking `evidence_digest` or `consumption_kind` stay `SPENT_UNKNOWN` / `LEGACY_CONSUMED`.

### 6.3 Successor safety, no relabel, no resurrection
A lineage in any `SPENT_*` class keeps its subject claimed; `replace_creation` stays refused; no new order revives it; it is never relabelled released or accepted; the creation id is not reused. The only way forward is a governed spent-without-effect closure act that does not exist (I-RES-1). The historical read of these classes confers no authority and starts no work.

## 7. Contention, duplicates and race orders

Definitions. **True duplicate**: equal `binding_hash`. **Conflicting subject**: equal contention key (`feature_id`, `feature_version`; replica: namespace + version) with a different `binding_hash`. **Same-operation replay**: same `operation_id` and `evidence_digest`. **Independent pre-commit contenders**: different operation ids. Manifest equality proves nothing: at a fixed feature and program, changing only `price_basis` (BID/ASK) yields two content subjects; two claims can bind, and in the legacy replica both could consume the one key at service scope (Manager derivation; no end-to-end acceptance claimed).

**Official**: contention is excluded by condition (6) of `COMMIT_NEW` at the same linearization point as the spend; there is no pre-commit spent state, so no loser is ever CONSUMED. The loser's effect is refused, nothing is consumed, its claim stays BOUND and it may release (D-H) or re-read.
**Legacy characterization (no contention fence exists in the replica):** `claims.consume` has no cross-subject check, so the sequence below is the pinned limit. The rev 4 predicate is withdrawn.
| A's state when B attempts D1 | Legacy result (characterization) | Official result |
|---|---|---|
| A BOUND (not spent) | B spends too; both may reach D3 | B refused at the effect (A committed first or B first; one wins) |
| A `SPENT_UNRESOLVED` (no D3) | B spends; one D3 wins, the other refuses `VERSION_CONFLICT`; the loser is `SPENT_CONFLICT_PERMANENT` | n/a (no such state) |
| A `D3_PRESENT_NO_FINAL` (D3 landed, before D4) | same; C still shows A consumed and unfinalized, but nothing in the replica blocks B | refused (entry exists) |
| A `FINAL` | same; B's S2 would show FOUND, but D1 does not consult it | refused |
| A `SPENT_CONFLICT_PERMANENT` / `SPENT_UNKNOWN` | unknown holds; no successor | n/a |
| scope vector moves after S2b | replica D3 does not check it; accepted history wins; flagged for review | refused (5) |
| same-operation replay | idempotent only through the existing per-request `reserve` path | idempotent by `operation_id` |
Same subject, two requests: the first BOUND claim excludes the second at `reserve` (`SUBJECT_ALREADY_CLAIMED`) and stays excluded while CONSUMED; release (`RELEASED`) reopens the subject. Rev 3's release-of-a-duplicate rule holds only while BOUND; a spent loser cannot release.

## 8. REUSE: a different conditional effect from NEW

`COMMIT_REUSE` (official, held; default `reusable_states` empty so every FOUND exact is REVIEW_REQUIRED except the retained REJECTED_INVALID exception):
- Preconditions at the linearization point: claim BOUND (if the path has a claim); the existing entry resolves to `entry_ref` with `binding_hash` equal to this operation's subject; **its current governed state is in the adopted `reusable_states`** (re-evaluated now, not from the earlier S2); the original D3 `existing_accepted` (AuthorityRef) is verified present, immutable, names the same `binding_hash`, and names a **different** claim; `operation_id` has no committed result.
- Effect: one unit `CLAIM_CONSUMED{kind REUSE, reuse_digest, evidence_digest}` + final `REUSE_EXISTING{result_ref REUSED_EXISTING}`. It appends **nothing** to N, issues no identity, and is never a second acceptance. A REUSE effect that contains an N append is malformed.
- `reuse_digest = SHA-256(domain || entry_ref || existing_accepted || s2_result_digest || operation_binding_digest)`.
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

### 9.2 Stable result versus delivery (fixes Y-12)
- `content_request_digest = H("SALIX_R57_S2_CONTENT_REQUEST" || canonical bytes of {selector, scope_requirement, basis_mode, min_basis})`: excludes `request_id`, `challenge`, `reader_context`. Equal for identical queries by any requester.
- `result_digest = H("SALIX_R57_S2_RESULT" || content_request_digest || variant tag || variant body || BASIS_SLOT)`. **Stable result**: shared by identical inputs, cacheable, **never authority and never evidence of freshness**.
- `S2_DELIVERY_V1` (positional, authenticated envelope, unique per delivery): domain; `HASH256 result_digest`; `BYTE_STRING request_id`; `BYTE_STRING challenge` (echoed); `HASH256 reader_context_digest`; `UINT8 delivery_mode` (1 `CURRENT_DELIVERY`, 2 `REPLAY_DELIVERY`; any other value malformed); `UINT8 read_class` (closed enumeration: authoritative current, synthetic replica, historical); `BASIS_SLOT` (the delivered basis); for mode 2 also `BYTE_STRING original_request_id` and `HASH256 original_result_digest`. `delivery_proof` is shape-only over exactly these bytes (I-PROOF-1).
- Consumer rules: a response is CURRENT only if the envelope verifies, `delivery_mode = 1` is **present and explicit**, the echoed `request_id` and `challenge` equal the consumer's own fresh values, `reader_context_digest` matches the consumer's authorized context, and the basis satisfies `min_basis`. **Freshness is never inferred from the absence of `replay_info`**; an absent or unknown mode, challenge or context is malformed. Any field that affects meaning (`read_class`, `delivery_mode`, basis, request, challenge, reader) is inside the signed bytes; changing any of them changes the proof input. Two request ids, challenges or readers with the same query have the same `result_digest` and **different** envelope bytes.

### 9.3 Closed variants (exactly one; exact field sets)
| Variant | Fields (besides the stable header) |
|---|---|
| `FOUND` | `entry_ref`, `governed_state`, `chain_evidence` (<=32), `scope_heads`, basis slot present |
| `NEAR_MATCH` | `candidates` (<=32 `{entry_ref, governed_state, differing_dimensions<=16}`), basis slot present |
| `ABSENT_COMPLETE` | `lookup_era_scope=ALL_ERAS`, `searched_scopes == required_scopes`, `scope_heads`, `lookup_complete=true`, basis slot present |
| `INCOMPLETE` | `reasons<=16`, basis slot present |
| `CONFLICT` | `candidates<=32`, `reason`, basis slot present |
| `STALE` | `required_basis`, `actual_basis` (the slot carries `actual_basis`) |
| `UNAUTHORIZED` | none; basis slot `present = 0` |
| `UNAVAILABLE` | `retryable`; basis slot `present = 0` |
An unknown tag, a second variant, a missing or extra field, an over-bound list, a wrong digest or a `BASIS_FORK` is malformed. Absence is official only with a **validated** proof; shape-valid is `UNPROVEN`. ERA_1-only or structural absence is `INCOMPLETE`; the replica's `ALL_ERAS` lookup always appends `ALL_ERAS_COVERAGE_INCOMPLETE` (`search.py:87-91`).

### 9.4 Terminal evidence and eligibility
`state_class`: `LISTED_REGISTRY_CORE`, `LISTED_REPLICA_ONLY`, `UNLISTED` (for example DISCARDED: exact string, no lifecycle state voted). `terminal_by_source` is true only for the three names item 3 gives as examples; they do not exhaust the terminal states; every other state is `TERMINAL_UNDETERMINED`. Chain cycle => `CONFLICT(CHAIN_CYCLE)`; orphan survivor => `INCOMPLETE(CHAIN_ORPHAN)`; two survivors => `CONFLICT`; longer than 32 => `INCOMPLETE`; QUARANTINED => FOUND, not eligible. Identification (FOUND, exact, terminal) is separate from eligibility (E1: none by default) and from consumption (8).

### 9.5 Binding S2 evidence and the companion to the operation, on every path
`s2-evidence/<operation_binding_digest>` (immutable, non-authoritative) holds: `operation_binding_digest`, `result_digest`, the delivery envelope bytes and proof, and the companion `EXISTING_IDENTITY_EVIDENCE_V1 {entry_ref, governed_state, state_class, terminal_by_source, scope_heads, basis slot, read_class, result_digest}`. Because it is keyed by the unique operation binding, two operations with identical S2 results hold **different** evidence objects over one shared stable `result_digest`.
| Path | Durable anchor | Note |
|---|---|---|
| final exists (accepted or reuse) | `REPORT_DISPOSITION` additive keys `operation_binding_digest` and `report_companion_digest` | the 23-entry report is untouched |
| before reserve (stage E) | none in any journal: only the content-addressed object, found by exact `operation_id` | `_reject` writes no disposition (code reading); absence of the object is not absence of the operation |
| released (stage R, claim released) | the existing `CLAIM_RELEASED` record names `claim_id`, which is a field of the binding; the object is correlated through it | no final disposition exists on this path either |
A durable journal anchor for the two no-final paths needs a new record kind or index: held (input I-IDX-1). R7 s2's exact originating-operation binding is satisfied only when the originating evidence (I-AUTH-1) signs the `operation_binding_digest`; this document specifies the bytes, not the signer.
The section 28 report keeps **exactly 23 entries** (`report.py:27, 100-101`); the companion rides on the disposition body, never as a 24th key. Any section 28 change is a source act and is not made here.

## 10. Stage semantics, replay, cutover, identifiers

Stage E (before reserve): no claim, nothing to release. Stage R (claim BOUND, then refused): `_reject` releases the component claim; a different request may be rebound (F-R5-3); a same-request replay is allowed to submit but is not rebound (F-R5-2). Stage C: the single effect. Replay: `get_recorded_result(operation_id, content_request_digest)` is distinct from a current read; it requires current read authorization now (R7 s2), is `HISTORICAL_REPLAY` (`REPLAY_DELIVERY`), binds operation id and digest (`OP_ID_CONFLICT`), and never satisfies freshness. Cutover: finals carry `result_contract = "R57-RC1"`; ACCEPTED/REUSED carry `result_ref`; a final is legacy only before a platform-recorded cutover position (I-CUT-1), otherwise `LEGACY_OR_UNDECLARED` and fail closed; marker without ref is `RESULT_REF_MISSING_IN_CONTRACT_FINAL`; no downgrade from `REGISTRY_ENTRY` to `REPLICA_FEATURE_KEY`.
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
| same-request replay under a RELEASED claim; stranded baseline claim | characterized (F-R5-2, F-R5-4); not repaired |
| Y-12 proof inputs | stable `result_digest` separated from authenticated `S2_DELIVERY_V1` |
| variants without a vector | `BASIS_SLOT present=0`, never satisfies freshness or absence |
| V-04 and the "unreachable" shared-key claim | `evidence_digest` contains `operation_binding_digest`; shared objects are only stable content |
| evidence binding with no final | operation-keyed object; durable anchor held (I-IDX-1) |
| freeze crash, changed basis, rebind, delayed original | freeze matrix 5.4 |
| REUSE versus NEW | separate effects, kind-derived state (8) |
| 23-entry report | companion on the disposition; no section 28 change |
| 64 scopes vs 8 basis entries | `SCOPE_HEADS` <=64 vs `BASIS_VECTOR` <=8 |
| identical-head fork | `BASIS_FORK` |

## 12. Adversarial vectors (PROPOSED outcomes for proposal text; none executed. The F-R5 rows of 3.1 are executed controls and are listed separately in 13)

Counts are computed from this table and reported in the return: V 10, W 10, X 8, Y 15, F 6, total 49.

Evidence and operation binding:
| ID | Input | Expected |
|---|---|---|
| V-01 | same package rebuilt one second later | different `report_hash`; completion uses the frozen bytes only |
| V-02 | resubmission with a changed `SAFE_INTAKE_TS` or evaluator output after the effect | `FROZEN_EVIDENCE_MISMATCH`; no recompute |
| V-03 | frozen objects deleted or corrupted after the pointer, before the effect | `FREEZE_UNAVAILABLE`; nothing spent |
| V-04 | two operations, same subject and manifest | same `entry-preimage` key, same stable S2 `result_digest`; different `operation_binding_digest`, `evidence_digest` and `s2-evidence` keys |
| V-05 | second `attempt-evidence/<build_id>` with a different digest | `ATTEMPT_EVIDENCE_CONFLICT` |
| V-06 | S2 readback issued through a claim-issuing lookup | refused as phase P step |
| V-07 | D3 or commit body whose hashes differ from the frozen evidence | refused |
| V-08 | D3 CAS time used as report time, or the reverse | refused |
| V-09 | operation binding missing type, generations, subject or namespace | malformed |
| V-10 | evidence key derived without `operation_binding_digest` | refused (would allow cross-operation sharing) |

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
| W-08 | N holds an immutable different-binding record at the same version | `SPENT_CONFLICT_PERMANENT` |
| W-09 | N unreadable or objects missing | `SPENT_UNKNOWN`; hold |
| W-10 | order state of a consumed, un-accepted claim | must read `SPENT` (necessary future change; today `ACCEPTED`) |

Contention:
| ID | Input | Expected |
|---|---|---|
| X-01 | same feature/program, `price_basis` BID vs ASK | two subjects, one contention key; official: second refused at the effect |
| X-02 | A.commit and B.commit concurrently (official) | exactly one commits; the other refused, nothing consumed, its claim BOUND |
| X-03a | A `SPENT_UNRESOLVED`, then B.D1 (legacy) | B spends; one D3 wins; loser `SPENT_CONFLICT_PERMANENT` |
| X-03b | A `D3_PRESENT_NO_FINAL`, then B.D1 (legacy) | same; replica does not consult it |
| X-03c | A `FINAL`, then B.D1 (legacy) | same |
| X-04 | equal `binding_hash`, different operation | duplicate; official NEW refused |
| X-05 | same operation id and `evidence_digest` replayed | idempotent, one outcome |
| X-06 | scope vector moves after S2 | official refuses `PREDECESSOR_CHANGED`; replica does not check it |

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
| Y-12 | same query, two request ids or readers | equal `result_digest`, different envelope and proof input |
| Y-13 | `read_class` or `delivery_mode` or basis or challenge changed, all else equal | different proof input; old envelope fails the fresh challenge |
| Y-14 | UNAUTHORIZED/UNAVAILABLE with a basis slot `present=1`, or other variants with `present=0` | malformed |
| Y-15 | REUSE when the entry's state is not in `reusable_states` at the effect | refused, nothing consumed, claim BOUND |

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

## 13. Executed controls (CODER_AUTHORED_EXECUTION; characterization only; qualifies nothing)

File `tests/trk_stage_a/test_r57_baseline_retry_characterization.py` (11 tests, real `pipeline.run`, real stores, SIMULATION rig). Negative controls: four mutations of runtime code were applied one at a time, the file was run, the mutation was reverted by `git checkout`, and the working tree was confirmed to hold only the new test: (M1) `_reject` auto-releases baseline claims -> 8 failed; (M2) store `release_claim` accepts foreign ids -> 2 failed; (M3) `_governed_construction_authority` returns True -> 10 failed; (M4) `_register_baseline` skips the lookup -> 9 failed. Every mutation is caught; none is committed. Limits: not the Manager's extracted-method rig; the Manager's stub report/event output is not reproduced; expiry by test-only clock replacement; exact release is a test control.

## 14. Decisions and inputs

Manager-adjudicable from sources: M1-M6 as in section 0.
New policy choices: C1 (conditional), C2 profile, C3 reference form, C5 Registry-wide uniqueness, C6 empty version refused, E1 default empty reusable set (and the REJECTED_INVALID exception), E4 cutover position, E5 `UNPROVEN` replica results only for synthetic controls. R-REP is settled by the Manager (two-step = characterization only).
Genuine inputs that drafting cannot manufacture (all held, none appointed): **I-ATOM-1** (required for official `COMMIT_NEW` and `COMMIT_REUSE`), I-AUTH-1, I-REG-1, I-PROOF-1, I-AUD-1, I-CLK-1 (strict Branch A), I-POL-1, I-RES-1, I-CUT-1, I-ENV-1, **I-IDX-1** (journal anchor for no-final paths), b1/D3 (entry layout, REF code).

## 15. Implementation outline (NOT started)

Dependency order for a future separately authorized batch: types and encoders; operation-binding and evidence objects; `COMMIT_*` interface stubs (held); S2 closed schemas and delivery envelope; companion binding on the disposition; the necessary label change (`SPENT`); liveness items F-R5-2 and F-R5-4. No replica two-step work. Official bindings stay held until section 14 inputs are evidenced.

## 16. Source and probe limits

Opened this revision: the cited code at the exact head, R7 and the Annex (revision 4 reads carried), the Manager's review. Not re-opened: Registry core beyond revision 2, SHARED_v17, F2/F3. Manager-derived inputs not re-run by me: the two-timestamp report experiment, the cold-replica refusals, the BID/ASK two-subject observation, the extracted-method baseline run. Not established: the approved identity policy text, the full execution environment of certify and the evaluator. INDEPENDENTLY_DERIVED is claimed for nothing.

## 17. Preserved gates

Step 1 `d4e845e24ccf8d8c7f648bb31a5f612b9c7ea19d`, PR408 and base `118ebaa17c8c4cc427ffac356580d2ebc0997784` untouched. D-H, D19/D22 (effectiveness pending, no vote), D15, strict Branch A clock (no Branch B fallback), Health U1-U6, A07 OPEN, P12 UNSATISFIED, 100 qualifiers unawarded, QC34/Stage A HOLD, D4/K3/first-case/per-row acceptance unchanged. R06 stays coder-reported. No merge, force push, governing Drive write, grant, principal or key change, source promotion, award or activation.
