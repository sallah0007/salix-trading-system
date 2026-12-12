# R57 Registry contract package (CANDIDATE, specification only): S1 identity/ownership, S2 existing-entry readback, acceptance-to-claim-consumption

```
STATUS                  = CANDIDATE PROPOSAL. Not adopted. Not a SALIX decision (CODER FINDING != SALIX DECISION; NO_STEP_AUTO_AUTHORIZES_THE_NEXT = TRUE).
COMMISSION              = Owner direction "official Registry rules first" (relayed by the Manager, Sat 2026-12-12 13:10 Sydney): prepare the missing official-rule proposal and its source adjudication together.
SCOPE                   = Trading SALIX Tracker Step 2 only. SALIX AI and Stage B separate. No runtime edit, no D-B/C coupling, no new journal kind, no grant/principal/key, no Registry deployment.
EXECUTED                = nothing in this document was executed as a Registry test. Source reading only (Drive read-only, local extracted A01 packet, repository grep). Every "expected outcome" below is PROPOSED.
GOVERNING-SOURCE RULE   = sources are cited by ID and range and paraphrased; no governing text is copied into git.
```

## 0. How to read this

1. Section 1 lists what each source actually settles (SOURCE-DERIVED) and what it leaves open. Where a source settles a point, this package cites it and does not vote again.
2. Sections 2-4 are the proposal. Every rule is tagged `[SRC]` (stated by an operative/selected source), `[SRC-INF]` (a direct consequence of a source rule, stated here so it is explicit) or `[PROPOSED]` (a genuinely new choice, with the alternative named).
3. Section 7 is the finite acceptance table (proposed outcomes). Section 8 is the one implementation batch plan. Section 9 is the consolidated decision list.

## 1. Source adjudication (what exists, with ID/range/status)

Evidence (material claims): DERIVATION_CLASS = CODER_AUTHORED_READING for every row (the Manager has not independently re-read these passages); EXACT_INPUTS = the sources named in each row; REPRODUCIBLE_BY_MANAGER = YES by reading the cited place. R7 rows are CARRIED FORWARD from the D-B/C source-to-design package (opened in an earlier pass, not re-opened in this one).

| # | Source (ID, range) | Status | What it settles | What it leaves open |
|---|---|---|---|---|
| A | Registry/Tracker core `13xguXv2mAI66sfFezFTcKbIechejaarwfk6YlASCkBU` (title "BASELINE FROZEN SOURCE - TRACKER CORE - Integrated Architecture + Feature Registry - 2026-09-16"; Google Doc; fileSize 26203; created=modified 2026-09-21T09:58:35Z; etag `MjAyNi0wOS0yMlQwMjoxNzoyNC45MDFa`; the 56080-character text read this pass; duplicate `1eZThdektQNUc5uCNOM96K_rquZYOBoPMonjI3kX4CHo` carries the Manager freeze decision 2026-09-16, not re-read this pass) - section "Builder->Tracker registration path", items 2, 3, 6, 7, 8, 9 | FROZEN (Manager freeze 2026-09-16, implementation authorization NO) | (i) the registry is queried BEFORE creation across current AND historical states (item 2); (ii) if an exact governed identity exists, Tracker returns the terminal canonical identity AND its governed state, creates no duplicate, and never reports "not found" when governed lineage exists (item 3); (iii) the existing feature-registry entry is the SOLE authority for lifecycle state, no second status record (item 6); (iv) pure-duplicate resolution via CANONICAL_SURVIVOR_ID, transitive, acyclic, terminating; no resurrection under a new name; merge direction explicit (item 7); (v) five additional registry-entry fields ORIGIN (immutable), CREATION_REQUEST_ID, CANONICAL_SURVIVOR_ID, TEST_EVIDENCE_REFS[], DISPOSITION_HISTORY (append-only) | any identifier grammar, wire type, allocation rule, entry-reference form or readback operation |
| B | Registry core, section 10 "Quarantine / Reconstructability" (same document) | FROZEN | the governed lifecycle state list (PROPOSED, REGISTERED, VALIDATION, ACTIVE, ACTIVE_ON_DEMAND, EXPERIMENTAL_UNCLASSIFIED, QUARANTINED, DORMANT, SUPPRESSED, DEPRECATED, RETIRED, REJECTED_INVALID); retirement stops compute not knowledge | which states are "terminal" for reuse purposes (this package uses only the stated names) |
| C | A01 packet (`1cOo3r0AxF3ImXUs2bP3kZEEBY86dNeYM`, extracted copy at the working tree's /tmp/a01, not committed) `Trading_Sources/live_core.txt` l.337 (EXACT_MATCH block lists canonical FEATURE_ID, FEATURE_VERSION, lifecycle/currentness/eligibility/health, canonical-survivor chain, retained aliases, terminal-vs-live state); l.609-621 (identity/variant control: exact same feature+version => reuse the existing id and version, no new X; near-equivalence is a review trigger only; version = materially changed governed content); l.499 (a correction never authorizes silent version reuse); l.797-799 (safe intake creates a registry entry derived from and referencing the package; the package is never the entry); l.806-833 (section 28 report fields incl. RESULTING_FEATURE_ID / FEATURE_VERSION / REGISTRY_ENTRY_REF "where applicable"; IDENTITY_DECISION and INTAKE_VERDICT vocabularies) | FROZEN Composer/Tracker text as carried in the packet | what an exact existing match returns, that a package is not an entry, the report field NAMES | no type, grammar, derivation or equality for REGISTRY_ENTRY_REF |
| D | Typed Annex V1.2 section I (primitives) and section XII (DeliveredFeatureEntry), as cited in the repository (`docs/closeout/TRK-STAGE-A-R55-D13-RECONCILIATION.md` rows 1-5 and `stage_a/schema/encoding.py`; the Annex itself, Drive "13PE_pli3...", was NOT re-opened this pass) | FROZEN (owner-frozen Matrix pin per FINISH-TRACE) | FEATURE_ID in authority-bearing hashed structs is `ID128` (16 raw bytes); FEATURE_VERSION is `VERSION_ID` (UINT32 length + UTF-8, max 128 bytes; the repository additionally refuses a zero-length value); a typed reference is the `REF` struct (u16 REF_TYPE code, BYTE_STRING id, BYTE_STRING version, optional 32-byte hash); equality of hashed values is byte equality | numeric REF_TYPE code for a registry entry (D3 code tables, held); no registry-entry layout (Annex lists QUANT objects only, b1) |
| E | R7 `17s4MY6_7gPX4KmTqdDqLq4zkFEPYTYPi` s1-6 (SELECTED conditional design) and s7 (CANDIDATE outside the verified selection) - carried forward from the D-B/C package sections 1-2 | SELECTED (s1-6) | staging allocates or reserves no FEATURE_ID / FEATURE_VERSION / REGISTRY_ENTRY_REF and prospective values are non-authoritative; an existing canonical reference stays an existing reference (s2); accepted history is immutable under later revocation/expiry (s3); REUSE_EXISTING carries the exact existing-result reference and no second registry effect (s7, candidate wording) | no grammar, no readback operation, no authentication rule |
| F | A01 `Trading_Sources/F2..F5.md`, `SHARED_v17.md` | CANDIDATE history unless an operative source selects a row | R4 G3: accepted/reused marks the claim consumed with the exact canonical result reference; R5: consumption is a deterministic effect derived from the same accepted generation | the reference type |
| G | Repository (replica) | CODE FACT | `FeatureKey.key()` = `instrument/timeframe/feature_id/feature_version` with a token alphabet `[A-Za-z0-9][A-Za-z0-9_.-]{0,63}` (`stage_a/identifiers.py`); `tracker_identity.models.FeatureIdentity` holds string feature_id/feature_version, lifecycle_state, canonical_survivor, aliases, lineage_ref and `LookupOutcome` {EXACT_CANONICAL_IDENTITY, NEAR_MATCH, ABSENT, ABSENT_IN_ERA_1, ABSENT_EXACT_STRUCTURAL_IN_ERA_1, INCOMPLETE_LOOKUP, ERROR_UNRESOLVED}; `pipeline._accept` consumes with `identity_ref = fk.key()`; the report placeholder is `"PROPOSED:" + fk.key()`; `build_output_check.FORBIDDEN_FIELDS` forbids REGISTRY_ENTRY_REF/ID inside a BUILD_OUTPUT_PACKAGE | the replica is a stand-in, not the Registry |

**Finding (adjudication).** The operative sources settle the BEHAVIOUR (exact existing identity is returned with its governed state; the entry is the sole lifecycle authority; no duplicate; no resurrection; a package is never an entry; staging allocates nothing). They settle the wire TYPE of FEATURE_ID and FEATURE_VERSION only indirectly, through the Annex field types used in the hashed objects. They do NOT define the registry-entry reference, its derivation, an allocation scheme, a readback operation or an authentication rule. Those are the proposals below.

## 2. S1 - identity and ownership (proposal)

### 2.1 Four references that must stay distinct
| Class (proposed label) | Meaning | Producer | Acceptable as a consumption result reference? |
|---|---|---|---|
| `REGISTRY_ENTRY` | the official reference to an existing Registry entry | Registry function only | YES (the only official class) |
| `REPLICA_FEATURE_KEY` | `FeatureKey.key()` of the isolated replica | the replica pipeline (code-derived) | ONLY in an explicitly labelled replica mode (section 2.6); never presented as a registry entry |
| `PROSPECTIVE_PLACEHOLDER` | `"PROPOSED:" + key` in a safe-intake report before acceptance | the report builder | NEVER (R7 s2: non-authoritative) |
| `SUPPLIED_OPAQUE` | a caller-supplied bounded string | any caller | NEVER as an accepted-result reference; permitted only as test input to the refusal paths |

A BUILD_OUTPUT_PACKAGE (or its id/hash) is none of these: the package is never the entry `[SRC: C l.797-799]`. Equality is defined only within a class; a cross-class comparison is a mismatch, never an inferred match `[PROPOSED]`.

### 2.2 FEATURE_ID `[SRC-INF]` for the wire type, `[PROPOSED]` for the text form and allocation
- Wire/hash type: `ID128`, 16 raw bytes, exactly as in the Annex hashed structs (D). Any other length or type is refused `BAD_FEATURE_ID`.
- Canonical text form for logs, journal string fields and tests: 32 lowercase hexadecimal characters, no separators, no prefix, no uppercase accepted on input. `[PROPOSED]` Alternative: base32. Reason for hex: one unambiguous reversible form, no padding, no case folding to define.
- Relationship to the replica token (`mom4`, `x1`): the replica token is a REPLICA LABEL, not a FEATURE_ID. It is never parsed into an ID128 and never compared with one. A replica run may carry an optional deterministic test-only ID128 derived as `sha256("R57-REPLICA-FEATURE-ID|" + key())[:16]`, labelled class `REPLICA_FEATURE_KEY` and never accepted by an official (`REGISTRY_ENTRY`) path `[PROPOSED]`.
- Allocation authority: the Registry function allocates, once, inside the single atomic registry effect that registers the entry. Composer, Builder, safe-intake staging and the Gateway allocate and reserve nothing `[SRC: E s2, C l.797]`. The scheme (random 128-bit value from a Registry-held source versus a Registry counter encoded into 128 bits) is the Registry function's to select; the contract only requires: unique, never reused, opaque to every reader. `[PROPOSED]`
- Uniqueness and non-reuse: a FEATURE_ID, once allocated, is never reassigned, including after RETIRED, REJECTED_INVALID or any terminal state (A item 3 and item 7: terminal identity is returned, and a lineage must not be resurrected under a new name without new material evidence) `[SRC-INF]`.
- Namespace/versioning of the identifier space: a single flat Registry-wide ID128 space. Instrument/timeframe scope is NOT part of the identifier (it belongs to the entry content and the replica journal namespace) `[PROPOSED]`. Alternative: scope-prefixed ids (rejected: the Annex hashed structs carry a bare ID128 plus separate instrument/timeframe ids).

### 2.3 FEATURE_VERSION
- Wire/hash type: `VERSION_ID` per the Annex (D), 1..128 UTF-8 bytes (the repository's refusal of an empty value is kept; the Manager may record whether empty is ever legal, R55-D13).
- Character profile for Registry-allocated or supplied versions `[PROPOSED]`: ASCII only, `[A-Za-z0-9][A-Za-z0-9._-]{0,127}`; compared byte-exact; case-sensitive; no Unicode normalization, no trimming, no case folding. A non-ASCII, empty, over-long or whitespace-bearing value is refused `BAD_FEATURE_VERSION`. Alternative: allow any UTF-8 NFC value up to 128 bytes (rejected: introduces a normalization rule no source supplies). The replica's existing token (64 chars) is a strict subset.
- Non-reuse: a version is never reused for different content (C l.499, l.609-619) `[SRC]`. A "version" is allocated by the Registry together with the entry; its meaning (materially changed governed content under the five dimensions) is already source-defined and is not restated.

### 2.4 REGISTRY_ENTRY_REF
- Form: the Annex `REF` struct `(REF_TYPE, id, version, hash)` `[SRC-INF]`, with the REF_TYPE symbol `REGISTRY_ENTRY` `[PROPOSED: a new symbol; its numeric code belongs to D3 and stays held]`.
- Components `[PROPOSED]`: `id` = the FEATURE_ID (ID128, 16 bytes); `version` = the FEATURE_VERSION bytes; `hash` = REQUIRED 32 bytes: the SHA-256 record hash of the CANONICAL_ACCEPTED record that registered the entry (the "accepted generation"). Rationale: one entry exists per (FEATURE_ID, FEATURE_VERSION); the exact-match block in A/C is keyed by those two values, so no second identifier space is needed; the hash binds the reference to the single accepted generation that created it and makes equality checkable against the accepted record (the replica already exposes the same triple as `AuthorityRef(namespace, seq, record_hash)`). Alternative: an independent entry id (rejected: a second id space no source requests).
- For a REUSE_EXISTING result the reference is the EXISTING entry's reference, read through S2; nothing is allocated.
- Canonical text form for the journal field `identity_ref` and for `result_ref` `[PROPOSED]` (no separators can occur inside a hex field):
  `REGISTRY_ENTRY|<feature_id:32 hex>|<version:hex of the UTF-8 bytes>|<hash:64 hex>`
  `REPLICA_FEATURE_KEY|<FeatureKey.key() verbatim>`
  Any other prefix, a missing/extra field, uppercase hex or a wrong length is refused `RESULT_REF_MALFORMED`.
- Equality: byte-equality of the whole canonical text after validation; never across classes.

### 2.5 Who owns what
| Item | Owner | Note |
|---|---|---|
| allocation of FEATURE_ID/FEATURE_VERSION/entry | Registry function | inside the one registry effect; no other function allocates |
| the reference text/type definitions and validators | Tracker (this repository), as a contract helper | pure validators, no I/O |
| lifecycle state of the entry | the Registry entry (A item 6) | no second status record |
| result_ref carried by the final disposition | Tracker (replica journal) | derived data, not a second authority (section 4) |

### 2.6 Replica mode (so the OFFICIAL-first direction does not block testing)
`[PROPOSED]` The isolated replica is the executable reference of this contract, not a Registry. A replica run records `result_ref_class = REPLICA_FEATURE_KEY` and `read_class = REPLICA_READ` in every final it writes. A consumer asked for an OFFICIAL (`REGISTRY_ENTRY`) acceptance refuses these classes `RESULT_REF_CLASS_NOT_ACCEPTED`. This is how the Owner's "official rules first, then build against them" is honoured: the code is written against the official types and classes; the replica class exists only to make the replica testable and can never satisfy an official check. Whether replica mode is permitted at all in a given deployment is decision C4 (section 9).

## 3. S2 - existing-entry readback (proposal)

### 3.1 Responsibility split
| Concern | Defined by | Status |
|---|---|---|
| FORMAT: request/response schema, outcome vocabulary, basis, error handling | this package | PROPOSED |
| BEHAVIOUR: exact identity returns terminal identity and governed state, never false "not found" | Registry core A items 2-3 | SOURCE-DERIVED |
| READER AUTHENTICATION: who may read, grant, currentness proof | D-AUTH | HELD: exact required input in 3.6 |
| PROOF/PROVENANCE ENCODING: signed or hash-chained statement | D-ENV | HELD: exact required input in 3.6 |
| AUDIT of refused/failed reads | D-AUD | HELD |
| IMPLEMENTATION and QUALIFICATION | Registry function implements; Platform provides transport; qualification is a Manager act | none exists |

### 3.2 Operation `read_entry` (read-only; writes no Registry effect)
Request `[PROPOSED]` (all fields typed, closed set, unknown field refused `READ_REQUEST_MALFORMED`):
- `request_id` (opaque string, bounded, for correlation only);
- `selector` = exactly ONE of: `by_ref` (a REGISTRY_ENTRY_REF), `by_identity` (FEATURE_ID + FEATURE_VERSION), `by_content_identity` (the existing ADD-3 identity subject: the replica's `identity_lookup` subject fields);
- `scope` = searched scopes/eras (so the read can state what was searched; mirrors the replica's `searched_scopes` and era id);
- `basis` = `CURRENT`, or `AT {epoch, seq, head_hash}`; and an optional `min_basis {epoch, seq}` the answer must not be older than;
- `reader_assertion` = an opaque slot (D-AUTH); the contract never inspects it, it is forwarded.

Response `[PROPOSED]` = a tagged union, exactly one variant (a response carrying two variants, or none, is refused by the client as malformed):
| Variant | Fields | Meaning |
|---|---|---|
| `FOUND` | `entry_ref`, `feature_id`, `feature_version`, `governed_state` (one of the state names in B), `is_terminal`, `canonical_survivor_chain[]` (transitive, acyclic), `origin`, `creation_request_id`, `basis {epoch, seq, head_hash}`, `proof` (opaque slot, D-ENV), `read_class` | the exact existing entry, INCLUDING terminal REJECTED_INVALID / RETIRED / discarded lineage |
| `NEAR_MATCH` | `candidates[]` (ref, state, differing dimensions), `basis`, `proof` | review trigger only; never an automatic reuse or merge (C l.609-619) |
| `ABSENT_COMPLETE` | `searched_scopes`, `search_policy_ref`, `lookup_complete = true`, `basis`, `proof` | no governed lineage exists across current AND historical states in every searched scope |
| `INCOMPLETE` | `reasons[]`, `basis` | the lookup could not cover the required scope/era; NOT an absence |
| `CONFLICT` | `candidates[]` | more than one distinct entry matches an exact selector, or an exact selector resolves to different records at one basis |
| `STALE` | `required_basis`, `actual_basis` | the answer is older than `min_basis` |
| `UNAUTHORIZED` | none | the reader assertion failed |
| `UNAVAILABLE` | `retryable` | the Registry cannot answer now |

Mapping onto the existing replica vocabulary (no new meaning): `FOUND` = `EXACT_CANONICAL_IDENTITY`; `NEAR_MATCH` = `NEAR_MATCH`; `ABSENT_COMPLETE` = the `ABSENT*` outcomes only when the lookup was complete; `INCOMPLETE` = `INCOMPLETE_LOOKUP`; `CONFLICT`/`UNAVAILABLE`/`STALE` = `ERROR_UNRESOLVED` with the variant as the reason.

### 3.3 Semantics `[SRC-INF]` unless tagged
1. Registry lineage present => `FOUND` with its governed state, never `ABSENT_COMPLETE` (A item 3). A terminal entry is `FOUND`, with `is_terminal = true`.
2. `ABSENT_COMPLETE` requires `lookup_complete = true`. Anything less is `INCOMPLETE`, which fails closed for every consumer (zero rows is not a completed search).
3. A read never creates, changes or reserves anything. In particular `REUSE_EXISTING` is a read plus a report; it appends no Registry effect and allocates no id (E s7). The replica evidence is an unchanged identity store and an unchanged namespace journal.
4. The answer states the basis it was read at. A consumer needing "at least as new as X" passes `min_basis`; an older answer is `STALE` `[PROPOSED]`.
5. A `FOUND` entry's lifecycle state is the Registry's current state at `basis`; it is never inferred from the claim, the order or the replica journal (A item 6).

### 3.4 Client-side handling (what the Tracker does with each variant) `[PROPOSED]`
| Variant | Tracker behaviour |
|---|---|
| FOUND exact, state not terminal-rejecting | identity decision `REUSE_EXISTING_CANONICAL_FEATURE`; result_ref = `entry_ref`; no registry write |
| FOUND exact, terminal (REJECTED_INVALID / RETIRED / discarded) | no new candidate; report returns the terminal identity and state; the order is NOT accepted as new; resurrection under a new name refused (A item 7) |
| NEAR_MATCH | `REVIEW_REQUIRED`; no consume |
| ABSENT_COMPLETE | creation may proceed through safe intake (`NEW_CANONICAL_FEATURE`) |
| INCOMPLETE / CONFLICT / STALE / UNAVAILABLE / UNAUTHORIZED | fail closed: no acceptance, no consume; the claim stays BOUND and the existing failed-intake release/retry path applies (section 4.8); refusal codes in section 7 |

### 3.5 Replica reference reader
The Tracker delivers one reference implementation of `read_entry` over the existing `tracker_identity` store (`read_class = REPLICA_READ`, `proof` = absent/UNPROVEN) so the contract and the client can be tested. It qualifies nothing and is never an official read.

### 3.6 Exact inputs required before an official readback can exist (hold conditions)
| Interface | Exact input required | Responsible function | Implementation hold |
|---|---|---|---|
| reader authentication (D-AUTH) | the reader principal identity scheme; the grant artifact that authorizes a read; the currentness proof for that grant at the read basis; the trust anchor | grant/security function | no official `UNAUTHORIZED`/`FOUND` path may be enabled; replica reader only |
| proof encoding (D-ENV) | the signed/hash-chained statement layout over (request digest, response digest, basis); signer and key reference; digest rule | source owner / grant-security function | `proof` stays an opaque slot; responses are `UNPROVEN` |
| audit (D-AUD) | the audit record kind, home journal/store, retention and custody for refused reads and conflicts | Tracker intake/audit function | the optional replica sink remains a test port; no governed audit claim |
| entry layout (b1) | the registry-entry object layout and `hash` coverage (if the Registry wants the ref hash to cover entry content rather than the accepted record hash) | Spec / Registry function | the proposal in 2.4 uses the accepted-record hash, which needs no b1 decision |

## 4. Acceptance to claim consumption (complete behaviour against the contract)

### 4.1 What is already working (unchanged) versus what changes
| Item | Today (probes pinned in `test_r57_consume_reference_characterization.py`) | Under this contract |
|---|---|---|
| final disposition makes the order ACCEPTED and `authorizes` false | works (D-E one-basis reads) | unchanged |
| claim state after a final | still BOUND; no CLAIM_CONSUMED | derived `effective_claim` reads CONSUMED_BY_FINAL; the journaled consequence is materialised by an idempotent reconcile (4.4) |
| final carries a result reference | no | additive optional key `result_ref` on the existing REPORT_DISPOSITION body (no new journal kind) |
| `consume` after a final | accepts any reference, first writer wins | refuses a reference that differs from the final's `result_ref` (`RESULT_REF_CONFLICT`) |
| claim stranded BOUND after final + grant revocation/expiry | yes (replica, fail-closed) | the derived consequence does not re-verify live grant/expiry (4.7) |
| standalone failed-intake `release` | works (D-H) | unchanged |
| dispose retry of a superseded report | returns the current disposition | recorded difference, held with D-F/G |

### 4.2 `result_ref` on the final disposition `[PROPOSED]`
Optional additive key on REPORT_DISPOSITION for FINAL verdicts ACCEPTED/REUSED: `result_ref = {class, text, basis, read_class}` where `text` is the canonical text of 2.4, `basis` is the S2 basis at which the entry/identity decision was made (or the accepted generation `{namespace, seq, record_hash}` for a newly registered entry), `read_class` is `REGISTRY_READ` or `REPLICA_READ`. REVIEW_REQUIRED and non-final verdicts carry none. A final without the key is a LEGACY final (4.6). Validation at write: class in {REGISTRY_ENTRY, REPLICA_FEATURE_KEY}, text well-formed for its class, `RESULT_REF_MALFORMED` / `RESULT_REF_CLASS_NOT_ACCEPTED` otherwise. No schema version bump is needed because absence is meaningful and readers ignore unknown optional keys; the replica projection already stores the body verbatim.

### 4.3 Same accepted-generation derivation
- New feature: `result_ref.text` for `REGISTRY_ENTRY` is derived from the CANONICAL_ACCEPTED record of THE order's accepted generation: FEATURE_ID/FEATURE_VERSION allocated in that same commit, `hash` = that record's `record_hash`. The reference therefore cannot differ between the consume witness, the final and the accepted-materialization record (the pipeline's existing witness check generalises from `fk.key()` equality to `result_ref.text` equality).
- REUSE_EXISTING: `result_ref.text` = the `entry_ref` returned by S2 at the recorded `basis`; there is no accepted record of this order; no registry effect.
- Replica mode: `REPLICA_FEATURE_KEY|<fk.key()>`, derived exactly as the pipeline derives `fk.key()` today.

### 4.4 Idempotent materialization (`effective_claim` and `settle_consumption`)
1. `effective_claim(claim_id)` is ONE pinned-basis read returning `{claim_id, journaled_state, effective_state, result_ref, result_ref_class, derived_from_seq}`. `effective_state` is `CONSUMED_BY_FINAL` when the claim is BOUND and its order holds a FINAL ACCEPTED/REUSED disposition at that basis and `result_ref` is present; `ACCEPTED_UNREFERENCED` when the final has no reference; otherwise the journaled state. It is a pure function of existing records.
2. `settle_consumption(claim_id)` appends the existing CLAIM_CONSUMED kind with `identity_ref = result_ref.text` and `verified_at_head_seq`; it is idempotent (CAS; the loser re-reads and no-ops if the existing consumed record equals the final's reference).
3. Concurrent `consume(claim, ref)` and `settle_consumption`: equal references => one record, no-op for the loser. A different reference => `RESULT_REF_CONFLICT`, nothing written.
4. A consumed record that already exists with a reference different from a later final's `result_ref` blocks that final (fail closed, audit evidence only).

### 4.5 Refusals (new codes are PROPOSED)
`RESULT_REF_MALFORMED`, `RESULT_REF_CLASS_NOT_ACCEPTED`, `RESULT_REF_CONFLICT`, `RESULT_REF_UNRECORDED` (consume/settle on a legacy final), `REGISTRY_READ_STALE`, `REGISTRY_READ_UNAVAILABLE`, `REGISTRY_READ_UNAUTHORIZED`, `REGISTRY_LOOKUP_INCOMPLETE`, `REGISTRY_ENTRY_CONFLICT`, `READ_REQUEST_MALFORMED`. Existing codes are unchanged.

### 4.6 Legacy finals with no `result_ref`
Deterministic rule `[PROPOSED]`: the claim reads `ACCEPTED_UNREFERENCED`; authorization stays refused; the claim is never auto-consumed; `consume`/`settle_consumption` refuse `RESULT_REF_UNRECORDED`; no code derives a reference. Closing such a claim needs a Manager/Registry-supplied reference recorded by a later governed operation (out of scope here). No migration rewrite of existing journal records.

### 4.7 Exact replay versus authenticated current read; crash; expiry/revocation
- Replay (same operation id and digest) returns the stored result. It is NOT an authenticated read and must never be presented as one. A current read is the S2/`effective_claim` read through an authenticated reader (D-AUTH, held). Uniform replay semantics stay held under D-F/G (D-ENV).
- Crash after the final and before the consequence: a cold restart reads the same `effective_claim` from the journal alone; `settle_consumption` completes the consequence once.
- Later grant revocation or order expiry does not rewrite accepted history (E s3): `settle_consumption` does not re-run the live grant/expiry verification of the order (it relies on the verification recorded at the final, adds no authority), so the stranded-BOUND replica defect is removed without re-opening history. Revocation/expiry still stop FRESH work.
- Terminal consequence versus fresh-work permission: `CONSUMED_BY_FINAL` records the end of one claim's lineage with its result. It grants nothing: `authorizes` stays false for the accepted order, no new construction, no new claim, and a new attempt needs a new governed order (R7 s5 audit-only after ACCEPTED/REUSED).

### 4.8 Failed-intake release/retry (preserved)
A standalone claim RELEASED is distinct from an order CLOSED (D-H). A failed intake (reject, refused acceptance, VERSION_CONFLICT/ILLEGAL_TRANSITION, any S2 fail-closed variant) releases the claim as today and a legitimate retry stays allowed. `release` after a FINAL remains refused (`ORDER_TERMINAL_FINAL_DISPOSITION`).

### 4.9 Pipeline witness alignment
`pipeline._accept` replaces the witness test `identity_ref == fk.key()` with `identity_ref == result_ref.text` for the order's accepted generation, in the same CAS loop, so the witness, the final's `result_ref`, the consumed record and the accepted record agree by construction. The `PROPOSED:<fk>` report placeholder stays in the pre-acceptance report only and is never a `result_ref`. The pipeline reads claim state through `effective_claim`.

## 5. The related decision set, closed together (and only their necessary interfaces)
| Item | Position in this package |
|---|---|
| S1 | proposed in section 2 (choices C1-C3) |
| S2 | proposed in section 3 (choice C4 replica mode; formats proposed, authentication/proof held) |
| D-ENV | NOT adopted. Only the opaque `proof` slot and the replay-versus-read distinction are specified. Exact input: section 3.6 |
| D-AUTH | NOT adopted. Only the opaque `reader_assertion` slot. Exact input: section 3.6 |
| D-AUD | NOT adopted. Failed reads write nothing governed; the replica sink stays a test port. Exact input: section 3.6 |
| D-F/G replay uniformity | stays held (depends on D-ENV) |
| D-H | unchanged (standalone RELEASED is not an order CLOSED; failed-intake retry stays) |

Held items never become implied: this package selects no principal, grant, key, signer, trust anchor, audit store or deployment.

## 6. Source-derived versus proposed (consolidated matrix)
| Rule | Class |
|---|---|
| exact existing identity returns terminal identity + governed state; never false "not found"; no duplicate; registry queried across current and historical before creation | SOURCE (A items 2-3) |
| entry is the sole lifecycle authority | SOURCE (A item 6) |
| no resurrection; explicit merge direction; survivor chain transitive/acyclic | SOURCE (A item 7) |
| package is never the entry; staging allocates nothing; prospective values non-authoritative | SOURCE (C, E s2) |
| FEATURE_ID = ID128, FEATURE_VERSION = VERSION_ID (<=128 bytes), reference = REF struct, byte equality | SOURCE-INF (D, Annex field types) |
| ids/versions never reused | SOURCE-INF (A items 3, 7; C l.499) |
| report field names (RESULTING_FEATURE_ID / FEATURE_VERSION / REGISTRY_ENTRY_REF) | SOURCE (C l.820) |
| hex text form; ASCII version profile; flat id space | PROPOSED (C1, C2) |
| entry reference = (REGISTRY_ENTRY, FEATURE_ID, FEATURE_VERSION, accepted-record hash) | PROPOSED (C3) |
| REGISTRY_ENTRY REF_TYPE symbol (numeric code held under D3) | PROPOSED, code HELD |
| reference classes and cross-class non-equality; replica mode labelling | PROPOSED (C4) |
| `read_entry` request/response/variants/basis/stale handling | PROPOSED |
| `result_ref` on REPORT_DISPOSITION; `effective_claim`; `settle_consumption`; refusal codes; legacy rule; no live re-verification in the derived consequence | PROPOSED (carried from the D-B/C package, now tied to the contract) |
| authentication, proof encoding, audit custody | HELD (D-AUTH, D-ENV, D-AUD) |

## 7. Acceptance vectors (PROPOSED expected outcomes; none executed)

S1 identity:
| ID | Input | Expected |
|---|---|---|
| S1-01 | FEATURE_ID of 16 bytes | accepted `ID128` |
| S1-02 | FEATURE_ID of 15 or 17 bytes, or `str` | `BAD_FEATURE_ID` |
| S1-03 | text form `00..0f` lowercase 32 hex | parses to the same 16 bytes |
| S1-04 | same text, uppercase hex | refused `BAD_FEATURE_ID` (no case folding) |
| S1-05 | FEATURE_VERSION `v1.2-a` | accepted |
| S1-06 | version empty / 129 bytes / contains space / non-ASCII | `BAD_FEATURE_VERSION` |
| S1-07 | replica token `mom4` used as FEATURE_ID | `BAD_FEATURE_ID` (never parsed) |
| S1-08 | canonical text `REGISTRY_ENTRY|<32hex>|<hexver>|<64hex>` | well-formed |
| S1-09 | the same with a missing field, an extra field, uppercase hex, a wrong hash length or an unknown class prefix | `RESULT_REF_MALFORMED` |
| S1-10 | `REPLICA_FEATURE_KEY|a/b/c/d` presented to an OFFICIAL check | `RESULT_REF_CLASS_NOT_ACCEPTED` |
| S1-11 | `PROPOSED:` placeholder or a BUILD_OUTPUT_PACKAGE id as result_ref | `RESULT_REF_CLASS_NOT_ACCEPTED` |
| S1-12 | same FEATURE_ID, different FEATURE_VERSION | different references, never equal |
| S1-13 | same id+version, different accepted hash | different references; `REGISTRY_ENTRY_CONFLICT` if both are claimed for one entry |
| S1-14 | two classes holding byte-identical payload text | never equal (class is part of the text) |
| S1-15 | ref of one instrument/timeframe scope vs another | the id space is flat; scope mismatch is detected by the entry content on read, not by the ref |

S2 readback:
| ID | Input | Expected |
|---|---|---|
| S2-01 | exact selector, entry live | `FOUND`, state and basis present, REUSE_EXISTING, no Registry write (store and journal unchanged) |
| S2-02 | exact selector, entry terminal RETIRED / REJECTED_INVALID | `FOUND` with `is_terminal`, never absent; no new candidate; no resurrection |
| S2-03 | no lineage, lookup complete | `ABSENT_COMPLETE`, creation may proceed |
| S2-04 | lookup could not cover a required scope/era (zero rows) | `INCOMPLETE`, fail closed `REGISTRY_LOOKUP_INCOMPLETE` |
| S2-05 | exact selector matching two distinct entries | `CONFLICT`, fail closed `REGISTRY_ENTRY_CONFLICT` |
| S2-06 | near equivalence only | `NEAR_MATCH`, `REVIEW_REQUIRED`, no consume |
| S2-07 | answer older than `min_basis` | `STALE`, fail closed `REGISTRY_READ_STALE` |
| S2-08 | reader assertion fails | `UNAUTHORIZED`, nothing written, `REGISTRY_READ_UNAUTHORIZED` (official path held; replica returns a labelled stand-in) |
| S2-09 | Registry unavailable | `UNAVAILABLE`, `REGISTRY_READ_UNAVAILABLE`, claim stays BOUND, retry allowed |
| S2-10 | response with two variants, none, an unknown variant or an unknown field | client refuses as malformed |
| S2-11 | cross-version: selector version differs from the found entry's version | no match; never a silent version substitution |
| S2-12 | cross-namespace: selector id in another instrument/timeframe entry content | read returns that entry as `FOUND`; the Tracker's scope check refuses the reuse for a different scope |
| S2-13 | a missing, ambiguous or conflicting existing ref supplied with a REUSE request | refuse; never create a second entry |
| S2-14 | replica reader result presented to an OFFICIAL consumer | class mismatch refused |

Consumption:
| ID | Input | Expected |
|---|---|---|
| C-01 | accepted new feature, final with `result_ref` of the accepted generation | `effective_claim` = CONSUMED_BY_FINAL; `settle_consumption` appends one CLAIM_CONSUMED with `identity_ref = result_ref.text` |
| C-02 | `settle_consumption` twice / concurrently | exactly one record; the second no-ops |
| C-03 | `consume(claim, X)` where final.result_ref = Y != X | `RESULT_REF_CONFLICT`, nothing written |
| C-04 | consume with a malformed reference | `RESULT_REF_MALFORMED` |
| C-05 | consumed record with X exists, later final with Y != X | the final refused, audit-only |
| C-06 | legacy final (no key) | `ACCEPTED_UNREFERENCED`; consume/settle refuse `RESULT_REF_UNRECORDED`; never auto-consumed |
| C-07 | crash after the final, before the consequence; cold restart | identical `effective_claim`; settle completes once |
| C-08 | crash between `settle` and its read-back | restart no-ops (record exists) |
| C-09 | grant revoked or order expired after the final | `settle_consumption` still succeeds (no live re-verification); `authorizes` stays false; accepted history unchanged |
| C-10 | REUSED final with the existing `entry_ref` | claim consumed with that ref; the namespace journal and identity store are unchanged (no second Registry effect) |
| C-11 | ACCEPTED order, a NEW claim/attempt on it | refused `ORDER_TERMINAL_FINAL_DISPOSITION`; consumption grants no fresh work |
| C-12 | failed intake (reject / VERSION_CONFLICT / S2 fail-closed variant) | claim RELEASED as today; retry allowed; `release` after a final still refused |
| C-13 | pipeline accept: witness vs `result_ref.text` | equal by construction; a forged witness refused `CLAIM_WITNESS_MISSING` |
| C-14 | race: acceptance vs a concurrent consume with a conflicting ref | one writer wins by CAS; the loser refused; invariant I1 (one accepted result) holds |
| C-15 | replay of an identical operation | returns the stored result and is labelled replay, never a current authenticated read |
| C-16 | final with `result_ref` of class `REPLICA_FEATURE_KEY` in an official deployment | refused `RESULT_REF_CLASS_NOT_ACCEPTED` |

## 8. One subsequent implementation batch (for Manager approval; NOT started)
Dependency order and exact affected paths (all inside this repository; no governing text committed):
1. `stage_a/registry_contract/` (new package): `references.py` (class labels, FEATURE_ID/VERSION validators, canonical text parse/format, equality), `readback.py` (request/response/variant types, client-side variant handling, replica reader over `tracker_identity`).
2. `tracker_component/lifecycle.py` (`dispose` optional `result_ref`, validation), `tracker_component/claims.py` (`effective_claim`, `settle_consumption`, `consume` reference check), `tracker_component/projection.py` only if the projection must expose `result_ref`.
3. `stage_a/tracker/pipeline.py` (`_accept` witness alignment, S2 call before acceptance, REUSE path, `effective_claim` read).
4. Tests: `tests/trk_stage_a/test_r57_registry_references.py`, `..._registry_readback.py`, `..._consume_contract.py` (vectors S1-*, S2-*, C-* above), updates to `test_r57_consume_reference_characterization.py` (the three behaviours that change are flipped deliberately and named), crash and race tests following the `settle` precedent (R49/R50), a guard-removal sweep through the corrected runner (`mutation_sweep_r57_tagged_union.py` structure) limited to the new guards.
5. Evidence per batch: fail-before on the exact reviewed head, one whole synthetic CI at the final head, evidence-class labels, no qualification claim.
Held inside that batch until their inputs exist: official `read_class = REGISTRY_READ`, authentication, proof, audit custody, any real Registry connection.
Compatibility/migration: additive optional key only; legacy finals keep their meaning (4.6); no journal-kind or schema-version change; `PROPOSED:` placeholder retained for pre-acceptance reports; nothing is rewritten.

## 9. Consolidated decision list (minimal; Owner/Manager acts)
| ID | Decision | Recommended | Alternative |
|---|---|---|---|
| C1 | FEATURE_ID wire/text | ID128 on the wire; 32 lowercase hex text; flat Registry-wide space | base32 text; scope-prefixed ids |
| C2 | FEATURE_VERSION profile | ASCII `[A-Za-z0-9][A-Za-z0-9._-]{0,127}`, byte-exact, case-sensitive | UTF-8 NFC up to 128 bytes |
| C3 | REGISTRY_ENTRY_REF derivation | (REGISTRY_ENTRY, FEATURE_ID, FEATURE_VERSION, accepted-record hash); REF_TYPE numeric code left to D3 | independent entry id; hash over entry content (needs b1) |
| C4 | replica mode | allowed ONLY as the labelled classes `REPLICA_FEATURE_KEY` / `REPLICA_READ`, never satisfying an official check | forbid replica mode (then no executable reference until the Registry supplies a reader) |
| C5 | allocation scheme | Registry function chooses (unique, never reused, opaque); contract fixes only those properties | none (the choice is theirs) |
| C6 | empty VERSION_ID | keep the repository's refusal (record the Manager's answer) | allow per Annex text |
| H1 | D-AUTH, D-ENV, D-AUD | hold; exact inputs in 3.6 | none |

Not decided by this package: any principal, grant, key, signer, trust anchor, audit store or Registry deployment; D-B/C runtime coupling (held until this contract is adopted through the existing process); b1-b12, Health U1-U6, SALIX AI, Stage B.

## 10. Preserved gates
Step 1 `d4e845e24ccf8d8c7f648bb31a5f612b9c7ea19d`, PR408 and the base `118ebaa17c8c4cc427ffac356580d2ebc0997784` are untouched. D-H, D19/D22 (no repeat vote), D15, the strict Branch A clock (unqualified, no Branch B fallback), Health U1-U6, A07 OPEN, P12 UNSATISFIED, 100 qualifiers unawarded, QC34/Stage A HOLD and D4/K3/first-case/per-row acceptance are unchanged and separate Manager acts. The R06 receipt remains coder-reported. No merge, force push, governing Drive write, grant, principal change, source promotion, award or activation.
