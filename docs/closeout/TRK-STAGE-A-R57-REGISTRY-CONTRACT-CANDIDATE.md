# R57 Registry contract package (CANDIDATE REVISION 4, specification only): one finite transition and evidence contract

```
STATUS      = CANDIDATE PROPOSAL, revision 4. Not adopted. Not a SALIX decision (CODER FINDING != SALIX DECISION; NO_STEP_AUTO_AUTHORIZES_THE_NEXT = TRUE).
SUPERSEDES  = revisions 1-3 (rev 3 = 2858ac2acf261ff4ab75376aa5d4074b145649f1, Manager verdict AMEND). They stay in git history and are not operative.
COMMISSION  = "official Registry rules first" (settled, not re-asked). Trading SALIX Tracker Step 2 only. SALIX AI and Stage B separate.
EXECUTION   = Specification and read-only derivation only. No Registry test, runtime edit, sweep or suite was run. Every expected outcome is PROPOSED. No test pass is claimed for proposal text.
BOUNDARY    = No runtime coupling, no Batch 1 or 2, no principal/grant/key/signer/clock/audit store, no Registry deployment, no promotion, no merge, no governing Drive write, no gate change.
SOURCE RULE = governing sources are cited by ID and range and paraphrased; none is copied into git.
```

## 0. Manager adjudication of revision 3 and where each point is handled

| Manager point | Disposition in revision 4 |
|---|---|
| C3 cycle removed | accepted; unchanged (2, 4) |
| M1 supported at responsibility/effect direction only; F4/F5 disposition separate | accepted; section 1 states exactly that |
| M2 D1 alone cannot evidence accepted history; spending irrevocable authority there is a proposal | accepted and **strengthened**: the replica labels a consumed order `ACCEPTED` (`claims.py:158-192`, `_order_state_at` via `_order_audit_only`); under the contract that label is a defect, replaced by `SPENT` until a verified D3 exists (6.1). The D1/D3 split is demoted to a **replica-only synthetic path**; the official form is one atomic conditional effect (2) |
| M3 two journal classes | accepted |
| M4 entry code unassigned | accepted |
| M5 DISCARDED exact lineage, no state vote, examples do not exhaust terminal states | accepted; 9.4 reworded: only the three names in A item 3 are marked `terminal_by_source`; every other state is `TERMINAL_UNDETERMINED`, not "non-terminal" |
| M6 `rec` out of stable identity only with a separately committed operation result | accepted; the separately committed result is the frozen operation evidence plus D3 (5) |
| C1 conditional; E1 no affirmative reuse by default; REJECTED_INVALID exception | retained unchanged (4, 10) |
| item 1 evidence, pins, report time, S2a order, fencing | 2, 5, 6 |
| item 2 spent without D3, successor safety | 6.3-6.6 |
| item 3 contention at subject vs key, races | 7 |
| item 4 reuse proof, 23-entry report, scope/basis sizes, digests | 8, 9, 10 |

## 1. Source adjudication (compact; evidence floor: DERIVATION_CLASS = CODER_AUTHORED_READING, REPRODUCIBLE_BY_MANAGER = YES by opening the place)

| # | Source / range | Status | Settles | Does NOT settle |
|---|---|---|---|---|
| A | Registry/Tracker core `13xguXv2mAI66sfFezFTcKbIechejaarwfk6YlASCkBU` (etag `MjAyNi0wOS0yMlQwMjoxNzoyNC45MDFa`), registration-path items 2, 3, 6, 7, 8, 9 (about text offsets 26200-28700) | FROZEN (Manager freeze 2026-09-16; implementation authorization NO) | query before creation across current AND historical states; exact identity returns its terminal canonical identity and governed state, naming REJECTED_INVALID, RETIRED and DISCARDED as examples (near offset 26525); never "not found" when lineage exists; entry is sole lifecycle authority; no resurrection | grammar, wire type, readback operation, which states are terminal |
| B | same document, state list (about offsets 30392-30573) | FROZEN | the twelve named states; DISCARDED is named in item 3 but not in this list | terminal or reusable sets |
| C | A01 `live_core.txt` l.337, 609-621, 797-833 | FROZEN as carried | section 28 report has exactly the listed fields incl. a separate `CURRENTNESS / HEALTH / ELIGIBILITY_INITIAL_STATE`; verdict and decision vocabularies; package never becomes the entry | reference type |
| D | Typed Annex V1.2 `13PE_pli3ZlFjjPdhHtWtLyyH2XdAv8XGA4FN0KGcIlA` (Owner-frozen Matrix-pinned adjunct; IMPLEMENTATION AUTHORITY = NO) | FROZEN adjunct | primitives only: ID128 = 16 raw bytes (hex display only); VERSION_ID = UINT32 length + UTF-8, **maximum 128, no minimum stated**; REF encodes an absent version as zero length; big-endian integers; manifest `FEATURE_ID` ID128 is inside `MANIFEST_HASH` | Registry-entry layout (b1), numeric REF_TYPE for an entry (D3 code tables), any text carrier |
| E | R7 `17s4MY6_7gPX4KmTqdDqLq4zkFEPYTYPi` (33,636 bytes, sha256 prefix `464724759119a752a623a3d5`, sections 2, 3, 6, 9 read) | s1-6 SELECTED conditional design for the isolated replica; s7-9 fences remain; s9 is classification and "not permission to code" | s2: exact report/effect, no rebinding of a failed stage identity, the service authenticates originating evidence (operation id, type, subject, namespace, payload digest, signer, grant/config generations), rereads the predecessor, checks mutable dependencies which must be HEAD-ordered or atomically fenced "otherwise dependent effects refuse"; unknown outcome resolves by authoritative readback; prospective values non-authoritative, staging allocates/reserves nothing; exact replay authenticates current read; s3: terminal accepted history immutable; clean close/revocation/quarantine/expiry "releases, abandons, consumes or fences as R4 G3/R5 specify"; s6: trusted clock/lease, strict Branch A has no Branch B fallback | the approved identity policy text, any principal, signer or clock domain |
| F | A01 `F4.md` l.30-41 (R4 G3), `F5.md` l.12 (R5) | proposed addenda; source-owner disposition and proof still required | G3: ACCEPTED or REUSED marks the claim CONSUMED with the exact canonical result reference, including an already-existing result for reuse; F5: consumption is derived from the same accepted generation, views never authorize from a stale view | the reference form; atomic multi-journal commit |
| G | exact-head code: `pipeline.py:197-208, 273-276, 316-363`; `quant_intake_adapter.py:462-472, 495-525`; `report.py:18-29, 89-105`; `claims.py:131-139, 158-192, 194-211, 277-284, 299-333`; `lifecycle.py:61, 74-99, 146-172, 240-290`; `projection.py:45-64`; blobs `stateful_materializer.py 4e93e1eb...`, `stateful_verifier.py (probe_for) b68144c3...`, `quant_certification.py (certify) 426f4336...` | CODE FACT, candidate/unqualified | sections 2-9 | the replica is not the Registry |

M1 wording (final): R7 s3 selects, by reference, the **responsibility and effect direction**: a deterministic release/abandon/consume/fence consequence exists and is specified in G3/R5. The G3/F5 **text** is a proposed addendum awaiting source-owner disposition; R7 s9 cannot elevate it and confers no permission to code. This package uses G3/F5 only as the specified direction.

## 2. The finite boundary: official commit versus replica path

R7 s2 requires every mutable dependency of an effect to be HEAD-ordered or atomically fenced, otherwise the dependent effect refuses. The effect "accept and issue identity" depends on mutable state in several places: order/grant currentness, review, trusted deadline, claim state, the Registry scope vector and id uniqueness, the namespace head, and the frozen operation evidence. The replica has independent heads (component journal C, per-namespace journal N, object store O) and no cross-head atomic primitive. Therefore:

**Official form (the only one that can be claimed official): one authoritative conditional effect `COMMIT_ACCEPTANCE`, held on input I-ATOM-1.**
- Inputs: `operation_id` (unique), `evidence_digest` (5.1), authenticated `originating_evidence` over that digest (I-AUTH-1), expected bases (component head, namespace head, Registry scope-head vector).
- Conditions, all evaluated at one linearization point: (1) originating evidence valid and grant generation current; (2) order anchored, unexpired by the trusted-clock predicate (I-CLK-1, strict Branch A, no fallback), unrevoked; (3) claim BOUND and attempt ADMITTED at the current reservation generation; (4) no review pending; (5) scope vector equals the lookup vector for every required scope and the id is unique Registry-wide (I-REG-1); (6) no version/manifest conflict; (7) `evidence_digest` equals the attempt's frozen pointer.
- Effects, one durable unit: `CLAIM_CONSUMED` (with `evidence_digest`) and `CANONICAL_ACCEPTED` (carrying exactly the frozen report hash and evidence hashes).
- Unknown outcome: readback by `operation_id` (committed or not, with links); never blind replay.
- Under this form there is no consumed-without-accepted state, so no spent-without-effect machinery is needed officially.
- The final disposition (D4) is a **derived record** of an already committed result: it checks links, adds no authority and exposes nothing the commit did not.

**Replica synthetic path (two-step: D1 consume, then D3 accept).** It exists only because C and N cannot be committed together. It is labelled synthetic: R7 s2's refusal condition is acknowledged (D3's dependencies on scope vector, deadline and Registry uniqueness are not fenced), so a replica D3 is never presented as official issuance. Any relaxation inside it (for example completing D3/D4 after the order's grant was revoked or its deadline passed) is a **replica-only synthetic rule** with the reason stated in 6.2, not an official rule and not evidence for one. No grant relaxation is proposed for the official form.

## 3. Wire and type profile (closed; proposal layered on Annex primitives)

Encoding rule: authority bytes are raw and positional (big-endian, UINT32 length prefixes); JSON/hex is carrier or display only and is never hashed as a substitute. `canonical_json` (sorted keys, exact `str/int/bool/None/list/dict`, no bytes, no floats) encodes journal bodies; byte fields appear there as lowercase hex and are parsed strictly back to raw bytes before any hash.

| Type | Definition and bounds |
|---|---|
| `UINT16/32/64` | big-endian; JSON exact `int`, not `bool`, in range |
| `ID128` | 16 raw bytes; carrier 32 lowercase hex |
| `HASH256` | 32 raw bytes; carrier 64 lowercase hex |
| `VERSION_ID` | UINT32 length + UTF-8; Annex: max 128, no minimum stated. Entry-version profile (proposal C6): 1..128 bytes, ASCII `[A-Za-z0-9][A-Za-z0-9._-]*`, no `..`; empty refused because the Annex REF encodes "no version" as zero length |
| `TOKEN64` | ASCII `[A-Za-z0-9][A-Za-z0-9._-]*`, 1..64, no `..`, whole-token match |
| `OPAQUE128` | ASCII printable except space, `\|`, controls; 1..128 |
| `STATE_NAME`, `REASON_CODE` | ASCII `[A-Z][A-Z0-9_]*`, 1..64, carried exactly, never remapped |
| `BASIS` | `{journal_id: TOKEN64, epoch: UINT64, seq: UINT64, head_hash: HASH256}`; seq may be 0 at an epoch fence (R7 s2: sequence resets per epoch). Comparable only for equal `journal_id` and `epoch`, then by `seq`; **equal (journal_id, epoch, seq) with different head_hash anywhere in one response or between S2a and S2b is `BASIS_FORK` (fail closed, never "equal")**; a different epoch is `NOT_COMPARABLE` and counts as stale for `min_basis` |
| `BASIS_VECTOR` | 1..8 `BASIS`, distinct `journal_id`, sorted by `journal_id` bytes. Hash bytes: UINT32 count, then per entry BYTE_STRING journal_id, UINT64 epoch, UINT64 seq, 32 raw hash |
| `SCOPE` | `{instrument: TOKEN64, timeframe: TOKEN64, era_id: TOKEN64}` |
| `SCOPE_HEADS` | **separate from `BASIS_VECTOR`**: 1..64 entries `{scope: SCOPE, journal_id: TOKEN64}`, one per required scope, sorted by scope; several scopes may map to one journal. Constraints: the set of `journal_id` in `SCOPE_HEADS` equals the set in the answer's `BASIS_VECTOR`; more than 8 distinct journals => `INCOMPLETE(TOO_MANY_JOURNALS)` (the bound is a held parameter, not raised here); scopes mapped to one journal share that journal's single `BASIS` |
| `POLICY_REF` | `{id: TOKEN64, version: VERSION_ID, hash: HASH256}` |
| `PROOF`, `READER_ASSERTION` | shape only: `{type: TOKEN64, signer_ref: OPAQUE128, statement: bytes<=4096}`; shape validity is never authority |
| lists | candidates<=32, chain<=32, reasons<=16, differing dimensions<=16; over-bound refused before use |

## 4. S1 identity (retained; compact)

Reference classes: `REGISTRY_ENTRY` (official), `REPLICA_FEATURE_KEY` (synthetic only), `PROSPECTIVE_PLACEHOLDER` (`"PROPOSED:"+key`, staged report only), `SUPPLIED_OPAQUE` (never). Equality only within a class. A package is never an entry.

`ENTRY_PREIMAGE_V1` (identity-only; byte-exact positional): `BYTE_STRING("SALIX_R57_ENTRY_PREIMAGE_V1")`, `UINT16 1`, `ID128 feature_id`, `VERSION_ID feature_version`, `BYTE_STRING instrument`, `BYTE_STRING timeframe`, `BYTE_STRING subject_key`, `HASH256 manifest_hash`, `HASH256 graph_hash`, `HASH256 program_hash`. `binding_hash = SHA-256(bytes)`. Excluded: any record hash, report hash, `materialization_hash`, certification/verification hashes, time, claim/attempt/operation fields. Carrier: `REGISTRY_ENTRY|<id hex32>|<version>|<binding hex64>`, strict four-field parse. Annex REF mapping unassigned (needs D3 and b1); `binding_hash` is a Tracker-defined binding hash, not an Annex TARGET_HASH. `AuthorityRef(namespace, seq, hash)` stays a distinct object and is never an entry reference.

FEATURE_ID: a Builder-proposed ID128 in the hashed manifest is prospective, non-authoritative package content (R7 s2: nothing reserves it, nothing is visible until the accepted chain admits it); the Tracker's accepted commit issues it. **Conditional (C1)** on the approved identity policy, which is not among the retrieved sources (I-POL-1). Official issuance additionally depends on Registry-wide id uniqueness (I-REG-1); namespace-only conflict checks cannot enforce it. Proposed, not a proven allocation mechanism.

## 5. Evidence contract (what is frozen before any spend, and how)

### 5.1 Frozen operation evidence
Facts: the staged report's `SAFE_INTAKE_TS` is `clock.now_iso()` (`quant_intake_adapter.py:520`) inside a body whose `FINAL_REPORT_HASH` covers it (`report.py:89-96`), and `SAFE_INTAKE_REPORT_ID` derives from the attempt id (`:501`). The same package rebuilt one second later therefore verifies with a different hash (Manager derivation). `rec` depends on evaluator behaviour, and `probe_for` and `certify` are code blobs, not full execution pins. A restart that recomputes cannot reproduce the report, so completion must **use frozen bytes or hold**.

`OPERATION_EVIDENCE_V1` (positional bytes): domain `SALIX_R57_OPERATION_EVIDENCE_V1`; `HASH256 entry_binding_hash`; `BYTE_STRING order_id, request_id, claim_id, build_id`; `UINT64 reservation_generation`; `BYTE_STRING package_id`; `HASH256 package_hash`; `HASH256 report_hash`; `HASH256 certification_hash`; `HASH256 verification_hash`; `HASH256 materialization_hash`; `HASH256 lookup_binding_digest` (policy ref, era, `SCOPE_HEADS`, lookup `BASIS_VECTOR`); `HASH256 pins_digest`. `evidence_digest = SHA-256(bytes)`.

Content-addressed companion objects (immutable, no acceptance implied, never visible to readers): `report-bytes/<report_hash>` (the exact canonical report bytes including its `SAFE_INTAKE_TS`), `verified-materialization/<materialization_hash>` (exact `rec` bytes), `certification-record/<hash>`, `verification-record/<hash>`.

Pins (`pins_digest`): git blob ids of `probe_for` (b68144c3...), `certify` (426f4336...), the materializer (4e93e1eb...), `report.py` and the evaluator; interpreter version; `certify`'s fixed seed 7; dependency lock digest. Status `PINS_PARTIAL`: blob ids and a seed are code identities, not a full execution environment (platform floating-point and library behaviour are not pinned; input I-ENV-1). Pins are recorded for diagnosis and **never used to re-derive** the evidence.

### 5.2 Key layout (resolves the shared-key problem)
- `entry-preimage/<binding_hash>`: identity-only `ENTRY_PREIMAGE_V1` bytes. Identical for every operation on the same subject and manifest, so `put_if_absent` of equal bytes is always consistent.
- `operation-evidence/<evidence_digest>`: operation-specific bytes; a different claim, attempt or pins give a different key; nothing differing ever shares a key.
- `attempt-evidence/<build_id>` (`put_if_absent`): the single `evidence_digest` for an admitted attempt; first writer wins; a different digest is `ATTEMPT_EVIDENCE_CONFLICT`.

### 5.3 Order (S2a before the freeze)
1. admission, certification, materialization, verification (existing);
2. S2a: lookup at CURRENT with the required scope vector (the report's identity decision and `RESULTING_FEATURE` depend on it, so it precedes the report);
3. `_register_baseline` and the report build, with `SAFE_INTAKE_TS` taken once;
4. **E0 freeze**: write the companion objects, `operation-evidence/<digest>` and `attempt-evidence/<build_id>`;
5. spend (official: `COMMIT_ACCEPTANCE`; replica: D1);
6. completion from the frozen bytes only.

D3's time key is the existing per-CAS-attempt fresh time (`pipeline.py:352`) and stays distinct from `SAFE_INTAKE_TS`. D3's body carries exactly the frozen `report_hash`, `certification_hash`, `verification_hash` and `materialization_hash`. A resubmission whose package, report or evidence hashes differ from the frozen pointer is refused (`FROZEN_EVIDENCE_MISMATCH`); missing or unreadable frozen objects after a spend is `SPENT_UNKNOWN` (hold), never a recompute. **Rev 3 vector R-02 (completion after an evaluator change) is withdrawn.**

## 6. Replica transition contract (synthetic) with durable evidence

### 6.1 Operation states (derived, pure function of C, N and O records)
| State | Durable evidence | Meaning |
|---|---|---|
| `STAGED` | frozen evidence present, claim BOUND | nothing spent |
| `SPENT_PENDING` | claim CONSUMED with `evidence_digest`; no D3 naming it; frozen objects verify; attempt ADMITTED | completion by recovery may still land (delayed D3 possible) |
| `SPENT_FENCED` | as above plus a recorded fence (6.4) | permanently cannot accept; D3 would refuse |
| `SPENT_UNKNOWN` | frozen objects missing/corrupt or N unreadable | undetermined; hold, no successor, no recompute |
| `ACCEPTED` | D3 verified: names the consumed record, carries the frozen hashes | identity issued (synthetic) |
| `FINAL` | D4 verified | |

Defect found: `order_lifecycle_state` returns `ACCEPTED` as soon as a claim is CONSUMED (`claims.py:158-165`). Required change: `SPENT` for `SPENT_*`, `ACCEPTED` only for a verified D3. D1 alone is not accepted history.

### 6.2 Completion after the spend (replica-only, labelled)
After D1 the replica's `_verify_order` already skips the grant check for a consumed order and `revoke_order` refuses it, but the live expiry check and `dispose`'s BOUND-claim requirement would block completion (code facts, `claims.py:131-139, 194-211`; `lifecycle.py` dispose). The replica completion path therefore needs two synthetic changes, both explicitly **not official rules**: (a) `recover(request_id)` completes D2/D3/D4 without calling `reserve` or the live expiry check, because authority was verified at D1 (`verified_at_head_seq`) and the evidence is frozen; (b) `dispose` FINAL accepts a CONSUMED claim whose `identity_ref` and `evidence_digest` equal the final's. Reason: otherwise a spent claim could never complete in a two-head replica. The official form removes the need (2).

### 6.3 Why a new order cannot repair SPENT (code facts)
After consume without D3 (independent cold-replica tests supplied by the Manager): `reserve` for the same subject gives `SUBJECT_ALREADY_CLAIMED` (`claims.py:307`; `projection.py:45-58` pops `subject_claim` only on RELEASED/ABANDONED); `replace_creation` gives `OLD_LINEAGE_SUCCEEDED_REUSE_NOT_RECREATE` (`lifecycle.py:90-91`); `release` gives `CLAIM_NOT_BOUND`; retrying `reserve` with the original request after expiry gives `ORDER_EXPIRED` because `_verify_order` runs first (`claims.py:299`). A released control permits a linked replacement. So a spent lineage blocks its subject until resolved.

### 6.4 Durable fence evidence (no new journal kind)
`reject_attempt` currently refuses a consumed claim (`CLAIM_NOT_BOUND`, `lifecycle.py:162`). Proposed extension using the existing `ATTEMPT_REJECTED` kind: for an ADMITTED attempt whose claim is CONSUMED, with no D3 at a verified namespace head and no final, record `ATTEMPT_REJECTED{build_id, reason: "SPENT_FENCED:<CODE>"}`. It changes no claim state and releases nothing. `CODE` is a closed set of **monotone** conditions only: `PREDECESSOR_MOVED` (a required scope head advanced past the frozen vector; heads never go back), `VERSION_CONFLICT_OTHER` (N already holds the version with a different binding hash), `EVIDENCE_REFUSED` (frozen evidence verified invalid). A non-monotone cause (for example a transient outage) cannot fence. Because C and N have no atomic link, a D3 could land concurrently with the fence record; precedence: **a verified D3 wins** (accepted history is immutable) and the fence record then reads audit-only; for monotone codes a later D3 would itself refuse, so no delayed D3 contradicts a fence.
- Retryable, fenced and unknown are derived from records: `SPENT_PENDING` (retryable), `SPENT_FENCED` (fence record present and its condition re-verifies), `SPENT_UNKNOWN` (cannot verify). The historical read confers no authority: reading or marking these states writes no claim effect and authorizes no work.

### 6.5 Recovery before normal admission; delayed D3
Precedence for any request carrying an existing `request_id` or subject: (1) `effective_claim` (8) is evaluated first; (2) if `SPENT_PENDING`, only `recover(request_id)` is accepted for that request: normal admission/reserve is refused and a different package is `FROZEN_EVIDENCE_MISMATCH`; (3) only if no claim exists for the subject does normal admission run. A delayed D3 (a recovery that lands late) is accepted only through `recover` with the frozen bytes, and is refused if a fence record's condition re-verifies.

### 6.6 Successor safety, no relabel, no resurrection
A `SPENT_FENCED` or `SPENT_UNKNOWN` lineage keeps its subject claimed; `replace_creation` stays refused; no new order revives it. The only way forward is a governed spent-without-effect closure act that does not exist yet (input I-RES-1: who may close it, on what evidence, and how the parent link to a successor is recorded). It may not relabel the old lineage as released or accepted and may not reuse the old creation id. Held.

## 7. Contention, duplicates and race orders

Definitions. **True duplicate**: same `binding_hash` (the identity-only bytes include `subject_key`, so equal `binding_hash` means equal subject and equal manifest-derived hashes). **Conflicting subject**: same contention key (`feature_id`, `feature_version`; replica: namespace + version) but different `binding_hash`. **Same operation replay**: same claim and same `evidence_digest`. **Independent pre-D3 contenders**: different claims. Manifest equality alone proves nothing: at a fixed feature and program, changing only the supplied `price_basis` (BID/ASK) yields two content subjects, both claims can bind, and both could consume the one replica key at service scope (Manager derivation; no end-to-end acceptance claimed). Rev 3's 4.6 compared `manifest_hash`; it now compares `binding_hash`.

Replica contention primitive (one conditional effect at the C head): `CLAIM_CONSUMED` carries `contention_key`; D1 refuses `CONTENTION_KEY_SPENT` when any other claim with the same `contention_key` is CONSUMED, not `SPENT_FENCED`, and has no final. This serializes spends per key at one head, so a second spend is refused with nothing consumed and the loser stays BOUND (it can release per D-H, or retry after the winner resolves). Race orders:

| Order | Outcome |
|---|---|
| A.D1, B.D1 | B refused `CONTENTION_KEY_SPENT`; B BOUND |
| B.D1 first | symmetric |
| A.D3 lands, then B reads S2a | B sees `FOUND`: duplicate (same binding) or conflicting subject (different binding): `REVIEW_REQUIRED`; no spend |
| A.D3 lands between B's S2a and B's D1 | B's D1 passes the C-head check (A is no longer spent-pending) and B spends; B's D3 refuses `VERSION_CONFLICT`; B becomes `SPENT_FENCED:VERSION_CONFLICT_OTHER`. **Named replica residual: a second spend is possible only in this window.** Closing it needs the official primitive (2): conditions (5)/(6) evaluated at the same linearization point as the spend |
| scope vector moves after S2b | not fenced in the replica; official requires condition (5) of `COMMIT_ACCEPTANCE`; replica D3 is synthetic |
| same operation replay | idempotent: same claim and digest return the existing record |

After a competing D1 spends, a loser that is itself already CONSUMED cannot release (`CLAIM_NOT_BOUND`); the contention check prevents a loser from reaching that state except through the named window. Rev 3's I-07 (release of a duplicate) is valid only while BOUND and is restated that way.

## 8. `effective_claim`, reuse proof and precedence

### 8.1 Read protocol (retained)
Vector of named heads: C, plus each namespace journal read. Read the C head H1, derive facts from the prefix, read the N prefix named by a verified link, re-read C; if changed repeat (bounded) else refuse. Each component is a prefix-consistent read; ordering across journals is claimed only through immutable hash links. No global snapshot is inferred.

### 8.2 Consumption kind (removes the rule-2-overtakes-rule-3 defect)
Every consumption carries a `consumption_kind` fixed at its first durable record:
- `NEW`: a verified D3 names this claim's consumed record. Proof: `result_ref.proof = {kind: ACCEPTED_BY_THIS_OPERATION, accepted: AuthorityRef}`.
- `REUSE`: no D3 of this operation exists or is expected. Proof: `result_ref.proof = {kind: REUSED_EXISTING, entry_ref, existing_accepted: AuthorityRef (the ORIGINAL D3, which names the original claim, not this one), s2_response_digest, basis_vector, proof_status}` and `reuse_digest = SHA-256(domain || entry_ref || existing_accepted || s2_response_digest)`. The consumed record written by `settle_consumption` carries `consumption_kind = REUSE` and the same `reuse_digest`.

**Precedence invariant PI:** the state of a consumption is derived by its stored kind, never by trying rules in turn. `NEW` requires a D3 naming this consumed record; `REUSE` requires an original D3 for the same `entry_ref` that does **not** name this claim; a kind or digest disagreement between the final and the consumed record is `CONSUMED_KIND_CONFLICT` (fail closed). Before settlement (claim BOUND, valid final) the kind comes from the final; after settlement from the consumed record; they must agree. Cold restart derives both from the same records. A consumed record without `consumption_kind` or `evidence_digest` is `LEGACY_CONSUMED` (never official).

### 8.3 Precedence on one pinned vector (first match wins)
1. RELEASED. 2. CONSUMED with `consumption_kind`: apply PI. 3. BOUND with a valid final: a `REUSE` final yields `CONSUMED_BY_FINAL(materialized=false)`; a **NEW** final while the claim is BOUND is unreachable by contract (below). 4. BOUND.

Component-only NEW cannot prove a D3 naming its own future D1: the D3's witness is the consumed record's seq and hash, which cannot exist before the D1 that produces it. Resolution: the writer refuses `ACCEPT_FOR_REGISTRY` with a BOUND claim (`NEW_FINAL_REQUIRES_SPENT_CLAIM`); existing finals of that shape are legacy `ACCEPTED_UNREFERENCED`. Only `REUSE_EXISTING` may be written against a BOUND claim.

### 8.4 Where a claim exists on REUSE
At stage E (before reserve) no claim exists, so there is nothing to consume. A `REUSE_EXISTING` final with a BOUND claim (component path) consumes with the existing entry reference as above (the G3 direction, selected by reference; implementation permission separate).

## 9. S2 readback

### 9.1 Operation and request (closed; unknown or duplicate field => `READ_REQUEST_MALFORMED`)
`request_id` OPAQUE128; `selector` = exactly one of `by_ref{entry_ref}`, `by_identity{feature_id, feature_version, optional scope}`, `by_content_identity{content_digest HASH256, content_bytes<=65536, content_schema POLICY_REF}` (the reader recomputes the key; a supplied composite is refused); `scope_requirement{lookup_era_scope in {ERA_1_ONLY, ALL_ERAS}, required_scopes (SCOPE list<=64), search_policy POLICY_REF}`; `basis_mode` = `CURRENT` or `AT BASIS_VECTOR`; optional `min_basis BASIS_VECTOR`; `reader_assertion`.

### 9.2 Digests and exclusions
`request_digest = H("SALIX_R57_S2_REQUEST" || canonical bytes of {selector, scope_requirement, basis_mode, min_basis})`; excluded: `request_id`, `reader_assertion`. `selector_digest` and `scope_digest` are the digests of those members alone. `response_digest = H("SALIX_R57_S2_RESPONSE" || request_digest || variant tag || variant body)`; excluded from it: `proof`, `read_class`, `replay_info`. A proof signs `(request_digest, response_digest, basis_vector digest)`. Replay and current read are different: a replayed response carries `replay_info = {original_request_id, original_basis_vector, original_response_digest}` outside the response digest; a consumer requiring `CURRENT` refuses any response with `replay_info` or `basis_mode != CURRENT`.

### 9.3 Closed variants (exactly one; exact field sets)
| Variant | Fields (besides `request_digest`, `selector_digest`, `scope_digest`, `proof`, `read_class`) |
|---|---|
| `FOUND` | `entry_ref`, `governed_state`, `chain_evidence` (<=32 of `{entry_ref, governed_state}`), `basis_vector`, `scope_heads` |
| `NEAR_MATCH` | `candidates` (<=32 of `{entry_ref, governed_state, differing_dimensions<=16}`), `basis_vector` |
| `ABSENT_COMPLETE` | `lookup_era_scope=ALL_ERAS`, `searched_scopes == required_scopes`, `scope_heads`, `basis_vector`, `lookup_complete=true` |
| `INCOMPLETE` | `reasons<=16`, `basis_vector` |
| `CONFLICT` | `candidates<=32`, `reason` |
| `STALE` | `required_basis`, `actual_basis` |
| `UNAUTHORIZED` | none |
| `UNAVAILABLE` | `retryable` |

An unknown tag, a second variant, a missing or extra field, an over-bound list, a wrong digest, or a `BASIS_FORK` is refused as malformed. Absence is official only when `proof` is **validated** (I-PROOF-1); shape-valid proof is `UNPROVEN`. ERA_1-only or structural absence is `INCOMPLETE` (`lookup_adapter.py`; the replica's `ALL_ERAS` always appends `ALL_ERAS_COVERAGE_INCOMPLETE`, `search.py:87-91`).

### 9.4 Terminal evidence, eligibility and consumption (separate)
`state_class`: `LISTED_REGISTRY_CORE`, `LISTED_REPLICA_ONLY`, `UNLISTED` (for example DISCARDED, named in item 3 but absent from list B; kept as an exact string, no lifecycle state voted). `terminal_by_source = true` only for the three names item 3 gives as examples; **they do not exhaust the terminal states**: every other state is `TERMINAL_UNDETERMINED` (neither live nor terminal is asserted). Chains: cycle => `CONFLICT(CHAIN_CYCLE)`; unresolved survivor => `INCOMPLETE(CHAIN_ORPHAN)`; two survivors => `CONFLICT`; longer than 32 => `INCOMPLETE`; QUARANTINED => `FOUND`, not eligible; lineage anywhere is never absence.

### 9.5 Commit-time scope and uniqueness fencing
A double read and an unrelated CAS do not fence scope or uniqueness. The lookup vector (`SCOPE_HEADS` + `BASIS_VECTOR`) is bound into `lookup_binding_digest` inside the frozen evidence. Official: condition (5) of `COMMIT_ACCEPTANCE` checks it at the linearization point. Replica: S2b re-reads and compares; a mismatch gives `PREDECESSOR_CHANGED`; the window between S2b and D3 is an acknowledged unfenced residual of the synthetic path.

## 10. Stage semantics, eligibility and the report companion

Identification versus eligibility (E1, retained): the Tracker adds no reuse entitlement. `INTAKE_VERDICT = REUSE_EXISTING` only when the entry's state is in a Manager-adopted `reusable_states` set, which is empty by default; therefore every `FOUND` exact yields `REVIEW_REQUIRED`, **except** REJECTED_INVALID which stays `REJECT_FAIL_CLOSED` / `REJECTED_INVALID` (retained explicit exception). No duplicate is created and nothing is resurrected. Stage E (before reserve): no claim, no release; stage R (`_register_baseline`, claim BOUND): `_reject` releases the claim, retry allowed; stage A: only commit-time checks. The section 28 report keeps its **exactly 23 entries** (`report.py:27, 100-101` rejects any other field set, so an extra `EXISTING_IDENTITY_EVIDENCE` entry is refused). Therefore:
- The evidence is a **bound companion** `EXISTING_IDENTITY_EVIDENCE_V1` `{entry_ref, governed_state, state_class, terminal_by_source, scope_heads, basis_vector, read_class, s2_response_digest}`, stored as `companion/<digest>` and bound to the report through an additive key `report_companion_digest` on the `REPORT_DISPOSITION` body (the report bytes and `FINAL_REPORT_HASH` are untouched). The report's own `CURRENTNESS_HEALTH_ELIGIBILITY_INITIAL_STATE` stays as the replica emits it.
- Any change to the section 28 field set itself would be a versioned source proposal needing a source act; none is made here.

## 11. Replay, cutover, identifiers (retained)

Replay: `get_recorded_result(op_id, request_digest)` is distinct from an authenticated current read; exact replay requires current read authorization now (R7 s2), is refused `REPLAY_READ_UNAUTHORIZED` after access loss, binds op id and digest (`OP_ID_CONFLICT`), is labelled `HISTORICAL_REPLAY`, and never satisfies freshness. Superseded-report replay stays held (D-F/G). Cutover: finals carry `result_contract = "R57-RC1"`; ACCEPTED/REUSED carry `result_ref`; a final is legacy only before a platform-recorded cutover position (I-CUT-1), otherwise `LEGACY_OR_UNDECLARED` and fail closed; marker present without ref is `RESULT_REF_MISSING_IN_CONTRACT_FINAL`; class/text/read_class/basis must agree (`RESULT_REF_INCONSISTENT`); no downgrade from `REGISTRY_ENTRY` to `REPLICA_FEATURE_KEY`.

Identifiers: the current check `^[A-Za-z0-9][A-Za-z0-9_.\-]{0,63}$` with `.match` accepts a 64-character token plus a trailing line feed and keeps it, and accepts `..`, which storage refuses for instrument, timeframe and feature_id (CODER-run, read-only, revision 2). Strict profile: whole-token, ASCII, 64 characters for token fields, 128 bytes for version, `..` refused; no stored identity is stripped or normalized; non-conforming existing names are reported `LEGACY_NONCONFORMING_IDENTIFIER`.

## 12. Disposition of every material conflict

| Conflict | Disposition |
|---|---|
| R7 s2 fencing vs two-head replica | official = single `COMMIT_ACCEPTANCE` (held I-ATOM-1); replica two-step is synthetic, relaxations replica-only and labelled |
| D1 labelled ACCEPTED by `_order_state_at` | defect; `SPENT` until a verified D3 |
| report time and evaluator output under spent authority | frozen evidence; same bytes or hold; rev 3 R-02 withdrawn |
| shared D0 key | split identity-only / operation-specific / per-attempt pointer |
| S2a ordering | S2a precedes report and freeze |
| pins are code identities | recorded as `PINS_PARTIAL`, diagnostic only, never used to re-derive |
| SPENT unfixable by a new order | durable fence evidence via existing `ATTEMPT_REJECTED`; closure act held (I-RES-1) |
| subject vs key contention | contention key at the C head; named residual window; official closes it |
| manifest equality as duplicate test | replaced by `binding_hash` |
| reuse proof vs rule-2 overtake | `consumption_kind` + PI |
| component-only NEW | refused by contract; legacy reads `ACCEPTED_UNREFERENCED` |
| 23-entry report | bound companion via disposition; no section 28 change |
| 64 scopes vs 8 basis entries | `SCOPE_HEADS` (<=64) distinct from `BASIS_VECTOR` (<=8); `TOO_MANY_JOURNALS` |
| identical-head fork | `BASIS_FORK` fail closed |
| current vs replay | `replay_info` outside the response digest; CURRENT consumers refuse it |

## 13. Decisions and inputs

Manager-adjudicable from sources: M1 (responsibility/effect direction only), M2, M3, M4, M5, M6 as stated in section 0.
New policy choices (Owner/Manager): C1 (conditional), C2 profile, C3 reference form, C4 replica mode synthetic-only, C5 Registry-wide uniqueness, C6 empty version refused, E1 default empty reusable set, E2 REUSE with a BOUND claim consumes with the existing reference, E4 cutover position, E5 `UNPROVEN` replica results only for synthetic controls, and **R-REP**: whether to keep a synthetic two-step replica path at all (alternative: hold all acceptance work until I-ATOM-1).
Genuine inputs that drafting cannot manufacture: **I-ATOM-1 (required for any official acceptance)**, I-AUTH-1 (originating-evidence verification), I-REG-1 (Registry-wide uniqueness and scope-head attestation), I-PROOF-1 (proof validator), I-AUD-1, I-CLK-1 (trusted clock/deadline predicate, strict Branch A), I-POL-1 (approved identity policy), I-RES-1 (spent-without-effect closure), I-CUT-1, I-ENV-1 (full execution pins), b1/D3 (entry layout and REF code). None is adopted or appointed here; official bindings stay held.

## 14. Adversarial vectors (PROPOSED outcomes; none executed)

Evidence and ordering:
| ID | Input | Expected |
|---|---|---|
| V-01 | same package rebuilt one second later | different `report_hash`; completion uses the frozen bytes, never the rebuilt report |
| V-02 | resubmission with a changed `SAFE_INTAKE_TS` or evaluator output after the spend | `FROZEN_EVIDENCE_MISMATCH`; state unchanged; no recompute |
| V-03 | frozen objects deleted or corrupted after the spend | `SPENT_UNKNOWN`; hold; no successor |
| V-04 | two operations, same subject and manifest | same `entry-preimage` key with equal bytes; different `operation-evidence` keys |
| V-05 | second `attempt-evidence/<build_id>` with a different digest | `ATTEMPT_EVIDENCE_CONFLICT` |
| V-06 | S2a performed after the report is built | refused (order check) |
| V-07 | D3 body whose hashes differ from the frozen evidence | refused |
| V-08 | D3 CAS-attempt time used as report time, or the reverse | refused; times are distinct |

Spent states and recovery:
| ID | Input | Expected |
|---|---|---|
| W-01 | consume without D3, then reserve same subject | `SUBJECT_ALREADY_CLAIMED` |
| W-02 | same, `replace_creation` | `OLD_LINEAGE_SUCCEEDED_REUSE_NOT_RECREATE` |
| W-03 | same, `release` | `CLAIM_NOT_BOUND` |
| W-04 | same request after expiry, via `reserve` | `ORDER_EXPIRED`; `recover` still permitted (replica-only) |
| W-05 | released control, linked replacement | permitted |
| W-06 | `SPENT_PENDING` recovery completes D3 with frozen bytes | `ACCEPTED`; one D3 |
| W-07 | fence recorded (`PREDECESSOR_MOVED`), then a delayed D3 | D3 refuses; state `SPENT_FENCED` |
| W-08 | D3 lands concurrently with a fence record | verified D3 wins; fence reads audit-only |
| W-09 | non-monotone cause offered as a fence code | refused |
| W-10 | historical read of `SPENT_*` states | no claim effect, no authority |
| W-11 | order state of a consumed, un-accepted claim | `SPENT`, not `ACCEPTED` |
| W-12 | successor attempt on a `SPENT_FENCED` lineage without I-RES-1 | refused |

Contention:
| ID | Input | Expected |
|---|---|---|
| X-01 | same feature/program, `price_basis` BID vs ASK | two subjects; one contention key; second D1 refused `CONTENTION_KEY_SPENT` |
| X-02 | A.D1 then B.D1; B.D1 then A.D1 | one winner each way; loser BOUND and releasable |
| X-03 | A.D3 between B's S2a and B's D1 | B spends, `SPENT_FENCED:VERSION_CONFLICT_OTHER`; named residual |
| X-04 | equal `binding_hash`, different claim | duplicate of accepted; no second spend or acceptance |
| X-05 | same claim and `evidence_digest` replay | idempotent |
| X-06 | scope vector moves after S2b | replica residual; official condition (5) refuses |

Reuse, reports, readback:
| ID | Input | Expected |
|---|---|---|
| Y-01 | REUSE claim, before and after `settle_consumption` | same derived state; PI uses kind REUSE; no search for a D3 naming this claim |
| Y-02 | final and consumed record disagree on kind or `reuse_digest` | `CONSUMED_KIND_CONFLICT` |
| Y-03 | REUSE consumed whose original D3 names this claim | refused (the proof must be the original, another claim's D3) |
| Y-04 | NEW final with a BOUND claim | `NEW_FINAL_REQUIRES_SPENT_CLAIM` |
| Y-05 | legacy ACCEPTED_UNREFERENCED, cold restart and cutover | fail closed; never auto-consumed |
| Y-06 | report with an extra entry | refused (exactly 23) |
| Y-07 | companion digest not matching the stored companion | refused |
| Y-08 | 64 required scopes mapped to more than 8 journals | `INCOMPLETE(TOO_MANY_JOURNALS)` |
| Y-09 | same (journal, epoch, seq), different head hash | `BASIS_FORK` |
| Y-10 | `scope_heads` journal set differs from the basis vector's | malformed |
| Y-11 | response carrying `replay_info`, consumer requires CURRENT | refused |
| Y-12 | `proof` or `replay_info` altered | `response_digest` unchanged by design; proof validation fails or `UNPROVEN` |
| Y-13 | `ABSENT_COMPLETE` with shape-valid but unvalidated proof | `UNPROVEN`, not official |
| Y-14 | strict-profile controls (64, 64+LF, 65, `..`, 128-byte version, 129, multibyte over 128 bytes) | per section 11 |

Unreachable by construction (identified, not tested as behaviour): a D3 naming its own future D1 (hash order); a D4 before its D3 (`AuthorityRef` absent); releasing or abandoning a CONSUMED claim (`CLAIM_NOT_BOUND`); explicit revocation of a consumed order (`ORDER_TERMINAL_AUDIT_ONLY`); two different operations sharing one `operation-evidence` key; an official `SPENT_*` state (official commit is atomic).

## 15. Implementation outline (NOT started; no Batch 1 or 2)

Dependency order for a future, separately authorized batch: types and encoders; evidence objects and key layout; `COMMIT_ACCEPTANCE` interface stub (held); replica two-step with contention key, `recover`, fence via `reject_attempt`, `consumption_kind`, `dispose` changes; `effective_claim` vector; S2 closed schemas and client; report companion binding. Affected paths as in revision 3 plus `tracker_component/{claims,lifecycle,projection}.py`, `stage_a/tracker/{pipeline,quant_intake_adapter}.py`, `tracker_identity/intake.py`. Official bindings stay held until the inputs of section 13 are evidenced.

## 16. Source and probe limits

Re-read this revision: R7 s2, s3, s6, s9 (size and hash prefix verified), F4 l.30-41, F5 l.12, the code at the cited lines, and the blob ids of the three code identities. Carried forward and not re-opened: Annex ranges beyond revision 2, the Registry core duplicate, SHARED_v17, F2/F3. Manager-derived facts used as inputs, not re-run by me: the two-timestamp report hash experiment, the cold-replica refusals in 6.3, and the BID/ASK two-subject observation. Not established: the approved identity policy text, the full execution environment of `certify` and the evaluator, and whether any official component of this contract can be provided. INDEPENDENTLY_DERIVED is claimed for nothing.

## 17. Preserved gates

Step 1 `d4e845e24ccf8d8c7f648bb31a5f612b9c7ea19d`, PR408 and base `118ebaa17c8c4cc427ffac356580d2ebc0997784` untouched. D-H, D19/D22 (effectiveness pending, no vote), D15, strict Branch A clock (no Branch B fallback), Health U1-U6, A07 OPEN, P12 UNSATISFIED, 100 qualifiers unawarded, QC34/Stage A HOLD, D4/K3/first-case/per-row acceptance unchanged separate Manager acts. R06 stays coder-reported. No merge, force push, governing Drive write, grant, principal or key change, source promotion, award or activation.
