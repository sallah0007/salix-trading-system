# R57 Registry contract package (CANDIDATE REVISION 3, specification only): S1 identity, S2 readback, acceptance/recovery/consumption

```
STATUS      = CANDIDATE PROPOSAL, revision 3. Not adopted. Not a SALIX decision (CODER FINDING != SALIX DECISION; NO_STEP_AUTO_AUTHORIZES_THE_NEXT = TRUE).
SUPERSEDES  = revision 2 (f11a634e761ce9d0d54c9b7ffa60c419222678be, Manager verdict AMEND) and revision 1 (d0eecc05...). Both stay in git history, not operative.
COMMISSION  = Owner: "official Registry rules first" (settled; not re-requested). Trading SALIX Tracker Step 2 only. SALIX AI and Stage B separate.
EXECUTION   = Specification and read-only derivation only. No Registry test, runtime edit, sweep or suite was run for this revision. Every "expected outcome" is PROPOSED.
BOUNDARY    = No runtime coupling, no replica authorization, no principal/grant/key/signer/trust anchor/audit store, no Registry deployment, no promotion, no merge, no governing Drive write, no gate change.
SOURCE RULE = governing sources are cited by ID and range and paraphrased; none is copied into git.
```

## 0. What changed since revision 2 (retained / amended / withdrawn / held)

| Item | Revision 2 | Revision 3 |
|---|---|---|
| Acyclic precommit reference + separate `AuthorityRef` | proposed | **RETAINED**, amended: `materialization_hash` removed from the preimage (section 6); operation binding split into a separate issuance digest (section 4.3) |
| ALL_ERAS absence distinction, early-duplicate path before reserve, authenticated-current-read boundary, cutover/non-downgrade, candidate identifier profile | proposed | **RETAINED**; scope token upgraded to a vector protocol (section 8.3) |
| "three journals" (claims, namespace, dispositions) | stated | **CORRECTED**: claims, attempts, orders and dispositions share ONE component journal (`ReplicaLifecycle` extends `ClaimService`; `_order_final` reads dispositions from the same projection, `claims.py:134-139`). The pipeline's second journal class is the per-namespace journal. Two journal classes, not three |
| D1 "consumed" vs "accepted history" | blurred | **AMENDED**: D1 is the authority-exercise point, not accepted history; official issuance is D3 (section 5) |
| `EntryRefIssuance` self-consistency | proposed | **AMENDED**: provenance binding plus an explicit blocked input (section 5.5) |
| Crash recovery claimed "retry completes" | assumed from content addressing | **REPLACED** by a specified mechanism (section 6) |
| single `derived_from_seq` | stated | **WITHDRAWN**; replaced by a named basis vector (section 7) |
| E2 "REUSED consumption is only candidate text" | held | **AMENDED**: selected by reference, behaviour text still candidate (section 1, row F) |
| E1 vs ST-01 (REUSE_EXISTING for every FOUND) | inconsistent | **AMENDED**: report-only identification separated from eligibility (section 9) |
| C5 Registry-wide uniqueness | decision only | **AMENDED**: a real dependency of official issuance, with a named missing input (section 4.2, 11) |
| S1-12 "reordered fields change the hash" | wrong for sorted JSON | **WITHDRAWN**; vectors rewritten for a byte-exact positional preimage (section 12) |
| C3 hash over accepted record | withdrawn in rev 2 | stays withdrawn |

## 1. Source adjudication

Evidence floor for every row: DERIVATION_CLASS = CODER_AUTHORED_READING (not independently re-read by the Manager); REPRODUCIBLE_BY_MANAGER = YES by opening the cited place. "Re-read r3" marks passages opened in this revision.

| # | Source / range | Status | Settles | Does NOT settle |
|---|---|---|---|---|
| A | Registry/Tracker core `13xguXv2mAI66sfFezFTcKbIechejaarwfk6YlASCkBU` (etag `MjAyNi0wOS0yMlQwMjoxNzoyNC45MDFa`), "Builder to Tracker registration path" items 2, 3, 6, 7, 8, 9 (text offsets about 26200-28700) (re-read in rev 2) | FROZEN (Manager freeze 2026-09-16; implementation authorization NO) | registry queried before creation across current AND historical states; exact governed identity returns the terminal canonical identity and governed state, naming REJECTED_INVALID, RETIRED and DISCARDED resolution (near offset 26525); never "not found" when governed lineage exists; entry is sole lifecycle authority; survivor resolution transitive/acyclic, no resurrection | grammar, wire type, reference form, readback operation |
| B | Same document, state list (about offsets 30392-30573) | FROZEN | named states PROPOSED, REGISTERED, VALIDATION, ACTIVE, ACTIVE_ON_DEMAND, EXPERIMENTAL_UNCLASSIFIED, QUARANTINED, DORMANT, SUPPRESSED, DEPRECATED, RETIRED, REJECTED_INVALID "as applicable"; DISCARDED is in item 3 but not in this list | which states are terminal or reusable |
| C | A01 `Trading_Sources/live_core.txt` l.337, l.609-621, l.797-799, l.806-833 (section 28 report, re-read r3) | FROZEN Composer/Tracker text as carried | report field names; `INTAKE_VERDICT = ACCEPT_FOR_REGISTRY, REUSE_EXISTING, REJECT_FAIL_CLOSED, REVIEW_REQUIRED, QUARANTINE_REQUIRED`; `IDENTITY_DECISION = NEW_CANONICAL_FEATURE, REUSE_EXISTING_CANONICAL_FEATURE, NEW_VERSION_OR_RELATIONSHIP, MATERIAL_ALTERNATIVE, PURE_DUPLICATE_CANONICAL_SURVIVOR, REJECTED_INVALID, REVIEW_REQUIRED`; a separate report field `CURRENTNESS / HEALTH / ELIGIBILITY_INITIAL_STATE`; package never becomes the entry | type or derivation of REGISTRY_ENTRY_REF |
| D | Typed Annex V1.2 `13PE_pli3ZlFjjPdhHtWtLyyH2XdAv8XGA4FN0KGcIlA` (Owner-frozen Matrix-pinned adjunct; IMPLEMENTATION AUTHORITY = NO; re-read in rev 2) | FROZEN adjunct for QUANT objects | ID128 = 16 raw bytes (hex display only, never hashed as a substitute); VERSION_ID = UINT32 length + UTF-8, maximum 128 bytes, **no minimum stated**; REF = u16 REF_TYPE + id + version (zero length when absent) + hash flag + optional 32-byte hash; all multi-byte integers big-endian; manifest `FEATURE_ID` ID128 is inside `MANIFEST_HASH`; "no second artifact/program registry" | any Registry-entry layout (b1), numeric REF_TYPE code for an entry (D3), any text/journal carrier |
| E | R7 `17s4MY6_7gPX4KmTqdDqLq4zkFEPYTYPi` ("Composer_Binding_V2_R7_SUCCESSOR_PROPOSED.md", 33,636 bytes, sha256 prefix `464724759119a752a623a3d5`, **re-read r3**: sections 2, 3 and 9) | s1-6 SELECTED conditional design for the isolated replica (per the lifecycle module docstring and the R49 Matrix selection it cites); s7-9 fences remain | s2: the constrained commit service authenticates originating evidence (operation id, type, exact subject, namespace, payload digest, signer, grant/configuration generations), rereads the authoritative predecessor, checks mutable dependencies and "derives only the authorized transition"; every mutable dependency must be HEAD-ordered or atomically fenced "otherwise dependent effects refuse"; staging allocates or reserves no FEATURE_ID / FEATURE_VERSION / REGISTRY_ENTRY_REF and prospective values are non-authoritative content; a new proposal "derives its identifiers under the approved identity policy"; exact replay authenticates current read access; unknown outcome resolves by authoritative readback. s3: revocation makes nonterminal orders REVOKED, "already terminal accepted history remains immutable"; clean close/revocation/quarantine/expiry "deterministically releases, abandons, consumes or fences as R4 G3/R5 specify". s9: classification only; requested decision is review of the design, "not permission to code" | the approved identity policy text, any grammar, any principal/signer/clock |
| F | A01 `F4.md` l.30-38 (R4 G3 order-action table, re-read r3) and l.41; `F5.md` l.12 (R5 derived consumption, re-read r3) | proposed addenda (R7 s9 lists F4 G1-G3 and F5 D1-D3 as proposed source basis; F4 l.41 and F5 say review/source-owner disposition and proof are still required) | G3 row ACCEPTED or REUSED: atomically mark the claim CONSUMED with the exact canonical result reference, including the already-existing result for reuse, no new claim for that identity; QUARANTINED: claim ABANDONED plus a separate quarantine block; F5: consumption is a deterministic effect of the authorized operation and accepted state, views derive status from the same accepted generation, "source-owner proof of that mapping is required" | the reference form; atomic multi-journal commit |
| G | Replica code at the exact head (read r3): `pipeline.py:316-363` (`_accept`), `claims.py:194-211` (`_verify_order`), `:322-333` (`consume`), `:131-139` (`_order_terminal`, `_order_final`), `:277-284` (`revoke_order`), `lifecycle.py:240-290` (`dispose`), `canonical.py` (`canonical_json`), `materialization/stateful_materializer.py` (blob `4e93e1ebae6a74fa8221ae60a0cde048cd0b80ad`), `identifiers.py`, `lookup_adapter.py`, `tracker_identity/{search,intake}.py` | CODE FACT, candidate/unqualified | see sections 5-8 | the replica is not the Registry |

**Resolution of the R7 s3 / "Consumption consequence" evidence conflict (once, with locations).**
- Decisive passage: R7 s3, last-but-one paragraph (selected range s1-6): the consequence of close/revocation/quarantine/expiry is that the system "releases, abandons, consumes or fences as R4 G3/R5 specify".
- What is selected: the **design responsibility and effect category** (a deterministic consume/release/abandon/fence consequence exists and is specified elsewhere, and is derived from the same accepted state). That is selected by reference, not by copy.
- What is not selected: the **referenced text itself** (F4 G3 table, F5 paragraph) keeps its own status (proposed addenda; source-owner disposition and proof still required per F4 l.41 and F5 l.12). R7 s9 is outside the selected range and cannot elevate it.
- Result: the D-B/C package "selected by reference" label is correct for responsibility and effect category; revision 2's "not selected" was too strong; reading G3's REUSED row as an adopted operative rule would be too strong the other way. This package therefore uses G3/F5 as the specified direction, applies it where a claim exists, and keeps implementation permission separate (R7 s9: not permission to code; a Coder implements only an effective bounded commission).

**Adjudication findings (framing first).**
1. The sources settle behaviour, not wire form. No source defines a registry-entry reference, a readback operation, an authentication scheme or the "approved identity policy". Anything below that does so is a proposal.
2. R7 s2 requires "mutable dependency HEAD-ordered or atomically fenced, otherwise dependent effects refuse". With two journal classes and no atomic commit across them, a step that depends on a mutable record of the other journal would have to refuse. Section 5 therefore makes every cross-journal dependency an **immutable record link**, not a mutable read.
3. The Annex manifest hashes `FEATURE_ID`. So the identifier a Builder puts in the manifest is fixed before the Tracker accepts anything; section 4.2 states what that means for "no staging allocation".

## 2. Master dependency order (acyclic)

Two journal classes: **C** = the component journal (orders, claims, attempts, dispositions; one head), **N(ns)** = the per-namespace journal. Object store **O** holds content-addressed immutable bytes. No atomicity across C, N and O is assumed.

| Step | Effect | Store, linearization point | Depends on (immutable links only) |
|---|---|---|---|
| P0 | compute `entry_preimage`, `binding_hash`, `entry_ref` | pure | manifest-derived hashes, admitted claim/attempt facts |
| D0 | persist the issuance preimage object `entry-preimage/<binding_hash>` | O `put_if_absent` | P0. Implies no acceptance, issuance or visibility (4.4) |
| S2a | official read of the exact selector, CURRENT, min_basis = predecessor vector | read | none |
| D1 | `CLAIM_CONSUMED` with `identity_ref = entry_ref`, `issuance_digest`, `namespace`, `build_id` | C head CAS (`ClaimService._commit`) | P0, D0, S2a, live authority checks at the C head (5.2) |
| D2 | persist verified `rec` (existing key `accepted-materialization/<hash>`) | O `put_if_absent` | the recomputed `rec` of this run |
| S2b | official read again; predecessor vector must equal S2a's for the required scopes | read | D1 |
| D3 | `CANONICAL_ACCEPTED` | N(ns) head CAS pinned to one head | D1 record link (`claim_witness`), D2, P0 recomputed equal to D1's `identity_ref`, namespace fence |
| D4 | final `REPORT_DISPOSITION` with `result_ref` | C head CAS | D3 `AuthorityRef(ns, seq, hash)` link, D1 link |
| D5 | `settle_consumption` (only on the component-only path, 7.3) | C head CAS | a valid final |
Hash arrows: D1 <- P0; D3 <- D1; D4 <- D3. No arrow returns. P0 contains no record hash and no report hash.

## 3. Wire and type profile (closed; this is a proposal layered on the Annex primitives)

Encoding rule: **authority bytes are raw and positional; JSON/hex text is carrier or display only and is never hashed as a substitute.** `tracker_component.canonical.canonical_json` (sorted keys, exact `str/int/bool/None/list/dict` only, no bytes, no floats) is the encoding of journal bodies; every byte field in a journal body therefore appears as a lowercase hex string and is parsed back strictly to raw bytes before any hash is computed.

| Type | Definition | Bounds / validation |
|---|---|---|
| `UINT16/UINT32/UINT64` | big-endian unsigned (Annex) | value in range; JSON number must be an exact `int` (not bool) |
| `BYTE_STRING` | UINT32 length + bytes (Annex) | length stated per use |
| `ID128` | exactly 16 raw bytes | carrier: 32 lowercase hex characters; uppercase or any other length refused `BAD_FEATURE_ID` |
| `HASH256` | exactly 32 raw bytes | carrier: 64 lowercase hex; otherwise `BAD_HASH` |
| `VERSION_ID` | UINT32 length + UTF-8 (Annex) | **Annex: maximum 128 bytes, no minimum stated.** Repository: refuses length 0 (`encoding.py:62`). Entry-version profile (C6): 1..128 bytes, ASCII `[A-Za-z0-9][A-Za-z0-9._-]*`, no `..`; reason for the minimum: the Annex REF encodes an absent version as zero length, so an empty entry version would be indistinguishable from "no version" |
| `TOKEN64` | ASCII `[A-Za-z0-9][A-Za-z0-9._-]*`, 1..64 bytes, no `..`, whole-token match | instrument, timeframe, era id, journal id, replica feature id |
| `OPAQUE128` | ASCII printable except space, `|`, control characters; 1..128 bytes | order_id, request_id, claim_id, build_id, operation id, subject_key |
| `STATE_NAME`, `REASON_CODE`, `DIMENSION_NAME` | ASCII `[A-Z][A-Z0-9_]*`, 1..64 bytes | the Registry's state string is carried exactly; never remapped |
| `BASIS` | `{journal_id: TOKEN64, epoch: UINT64, seq: UINT64, head_hash: HASH256}`; seq may be 0 at an epoch fence (R7 s2: sequence resets per epoch, monotonic only within an epoch) | comparison: two BASIS values compare only when `journal_id` and `epoch` are equal (then by `seq`); equal `seq` requires equal `head_hash`, otherwise `BASIS_FORK`; a different epoch is `NOT_COMPARABLE` and counts as STALE for a `min_basis` check (no chain proof is defined; held) |
| `BASIS_VECTOR` | list of 1..8 `BASIS`, distinct `journal_id`, sorted ascending by `journal_id` bytes | encoding for hashing: UINT32 count, then per entry BYTE_STRING journal_id, UINT64 epoch, UINT64 seq, 32 raw head_hash |
| `SCOPE` | `{instrument: TOKEN64, timeframe: TOKEN64, era_id: TOKEN64}` | a `required_scopes` list is 1..64 unique scopes, sorted by (instrument, timeframe, era_id) |
| `POLICY_REF` | `{id: TOKEN64, version: VERSION_ID, hash: HASH256}` | |
| `PROOF` (shape only) | `{proof_type: TOKEN64, signer_ref: OPAQUE128, statement: bytes <= 4096}` | shape validation never confers authority (8.4) |
| `READER_ASSERTION` (shape only) | `{assertion_type: TOKEN64, body: bytes <= 4096}` | forwarded, never inspected here |
| lists | candidates <= 32, chain <= 32, reasons <= 16, differing dimensions <= 16 | an over-bound list is refused before use |

### 3.1 `ENTRY_PREIMAGE_V1` (identity; byte-exact, positional)
Concatenation, in this order, no separators:
1. `BYTE_STRING("SALIX_R57_ENTRY_PREIMAGE_V1")` (domain separator, ASCII)
2. `UINT16` schema = 1
3. `ID128` feature_id (16 raw bytes; no length prefix)
4. `VERSION_ID` feature_version
5. `BYTE_STRING` instrument (TOKEN64)
6. `BYTE_STRING` timeframe (TOKEN64)
7. `BYTE_STRING` subject_key (OPAQUE128, exactly as bound in the claim)
8. `HASH256` manifest_hash, 9. `HASH256` graph_hash, 10. `HASH256` program_hash (32 raw bytes each, parsed from the lowercase 64-hex the replica carries)
`binding_hash = SHA-256(ENTRY_PREIMAGE_V1 bytes)` (raw 32 bytes). The hash input is the raw bytes above; JSON/hex never enters the digest. Fields are positional, so "reordering" is not representable; a swap of two hash values changes the digest; a missing or extra field cannot be encoded and is refused by the schema.
Excluded on purpose: any journal record hash, any report hash, `materialization_hash`, certification/verification hashes, attempt time (section 6 explains why).

### 3.2 `ENTRY_REF` carrier (display/transport; not the digest input)
`REGISTRY_ENTRY|<feature_id hex32>|<feature_version>|<binding_hash hex64>`. Strict parser: exactly four fields split on `|` (`|` is outside every field alphabet), lowercase hex only, fixed lengths, version per `VERSION_ID` profile, nothing before or after. The Annex REF mapping (`REF_TYPE`, id, version, hash) is UNASSIGNED: the numeric type code needs D3, and the `binding_hash` is a Tracker-defined binding hash, not claimed to be an Annex TARGET_HASH (no entry layout, b1).

### 3.3 Closed journal-body schemas (additive keys; unknown keys refused; JSON key order is irrelevant)
- `CLAIM_CONSUMED` (existing kind) adds `issuance_digest` (hex64), `namespace` (string), `build_id` (OPAQUE128). A body missing them is a pre-contract record (5.6).
- `REPORT_DISPOSITION` (existing kind) adds `result_contract` (`"R57-RC1"`) and `result_ref`: `{class, text, read_class, basis: BASIS_VECTOR-as-list, proof: {accepted: {namespace, seq, hash}}}` or `null` per verdict (10.1).

## 4. S1 identity, ownership and issuance provenance

### 4.1 Four reference classes (retained)
`REGISTRY_ENTRY` (official, the only class an official consumption result may carry); `REPLICA_FEATURE_KEY` (synthetic only); `PROSPECTIVE_PLACEHOLDER` (`"PROPOSED:" + key`; staged report only; never a result); `SUPPLIED_OPAQUE` (never). A BUILD_OUTPUT_PACKAGE is never an entry (C l.797-799). Equality is within a class only.

### 4.2 Why a Builder-proposed FEATURE_ID is permitted prospective content, and what official issuance additionally needs
- Source fit (R7 s2): prospective values are "non-authoritative content only", and staging "allocates or reserves" nothing. A `FEATURE_ID` carried in the hashed manifest is such content: it is a field of the package, no record anywhere reserves it, two Builders can propose the same value and neither holds anything, and nothing becomes visible to a registry, Gateway or consumer until the accepted chain admits it. It becomes an entry identity only when the Tracker's acceptance act commits it. That is "Tracker issues by acceptance".
- The sources also say a new proposal "derives its identifiers under the approved identity policy" (R7 s2). That policy is not among the retrieved sources. So the Builder-proposed-id rule is a **proposal conditional on that policy**, not an established allocation mechanism.
- **Uniqueness is a real dependency of official issuance.** The namespace journal (`ns = instrument/timeframe/feature_id`) enforces one accepted generation per version inside one namespace only. It cannot see an entry with the same ID128 under another scope or a different subject. Official issuance therefore requires a Registry-wide id-to-entry uniqueness linearization owned by the Registry function (held input **I-REG-1**, section 11). Until it exists, official issuance is blocked; the replica may only run synthetic controls.
- Alternatives (rejected): pre-issued allocation record (new journal kind and exposure before acceptance, contradicts R7 s2); id derived from the first-version subject key (a changed version would change the entry id, contradicting the version-versus-identity rule at C l.609-621).

### 4.3 Two digests (entry identity vs operation provenance)
- `entry_ref` identifies the entry. It must be the same for two requests that carry the same manifest, so it contains no order/request/claim/attempt fields.
- `issuance_digest` identifies one admitted operation: `SHA-256( BYTE_STRING("SALIX_R57_ISSUANCE_V1") || ENTRY_PREIMAGE_V1 bytes || BYTE_STRING order_id || BYTE_STRING request_id || BYTE_STRING claim_id || BYTE_STRING build_id || UINT64 reservation_generation || HASH256 lookup_binding_digest )`. This is the "payload digest" of R7 s2's originating-evidence list. `lookup_binding_digest = SHA-256(domain || POLICY_REF || BYTE_STRING era_id || scope-vector digest || BASIS_VECTOR bytes of the S2a read)`; it ties lookup policy, scope, era and currentness to the committing operation (8.3).

### 4.4 D0 preimage object (neither staging allocation nor issuance)
`entry-preimage/<binding_hash hex>` in the object store holds the exact `ENTRY_PREIMAGE_V1` bytes plus the claim/attempt facts of 4.3. It is written before D1 with `put_if_absent` (same bytes or `IntegrityFailure`). It is not referenced by any journal, report, registry, Gateway or consumer, so it is not a reservation and not visible; its existence implies nothing about acceptance or availability of the id. It exists so a cold restart can find the manifest and recompute (section 6).

### 4.5 Exclusive authority to choose the preimage (the poisoning outcome)
Finding: `consume` today accepts any text from any caller that reaches the claim service (pinned by the characterization test), and a typed self-consistent issuance would only prove internal consistency, not who may choose the preimage.
Proposed binding, enforced **before** D1 on the replica:
1. `consume` takes a typed `EntryRefIssuance {preimage bytes, build_id, issuance_digest, originating_evidence}`; it recomputes `binding_hash`, `entry_ref` and `issuance_digest` from the preimage and the live claim/attempt records and refuses any mismatch.
2. The attempt `build_id` must be `ADMITTED`, bound to this claim, order and `request_id`, with the current `reservation_generation` (the same checks `admit_attempt`/`dispose` already use), and `preimage.subject_key == claim.subject_key`.
3. The D0 object for this `binding_hash` must exist and equal the supplied preimage; the manifest artifact must exist at `artifact_key(manifest_hash)` and recompute to the three hashes.
4. One preimage per admitted attempt: the pipeline records `attempt-preimage/<build_id>` with `put_if_absent` holding `binding_hash`; `consume` requires it to equal this issuance. A second, different issuance for the same attempt is refused `ATTEMPT_PREIMAGE_CONFLICT` before consumption.
5. `originating_evidence` carries the R7 s2 fields (operation id, operation type, exact subject, namespace, payload digest = `issuance_digest`, signer, grant generation, configuration generation) as a typed slot.
What this closes on the replica: a bare string, an inconsistent issuance, a second different issuance for one attempt, and an issuance for another claim/order/request/generation.
What it cannot close: the first-writer of the attempt's preimage can still be an unauthenticated co-resident caller, because no principal, signer or grant-holder proof exists (R7 s3 appoints none; the module docstring says grant ids are opaque strings). **Therefore official consumption is BLOCKED on input I-AUTH-1: verification of `originating_evidence` (signer authenticated, authorized for `build_id`'s builder grant at the recorded grant generation, over `issuance_digest`).** Until it exists the poisoning outcome is not closed; it is also not a Manager-act item. The replica batch (section 13, Batch 1) does not claim official issuance.

### 4.6 Same-manifest competing requests and claims
Fact: `_accept` returns an existing acceptance when the namespace already holds the version with the same `manifest_hash`, before it reads this caller's claim (`pipeline.py:330` versus `:332`). That would hand caller B an `_RecordView` of caller A's record while B's claim is neither consumed nor released, and B's outcome would link to a witness for A's claim.
Proposed rule (necessary change): the idempotent return is permitted only if the existing accepted body's `claim_witness` resolves to a consumed record whose `claim_id == this caller's claim_id` (same request). Otherwise caller B is a duplicate of an accepted entry: the outcome is `DUPLICATE_OF_ACCEPTED` carrying the existing `entry_ref` (via S2) and A's accepted `AuthorityRef` as a proof of the entry, flagged `linked_claim = A's claim` and `consumed_by_this_request = false`; B's claim is RELEASED with reason `DUPLICATE_OF_ACCEPTED` (permitted: B's claim is BOUND and B's order has no final; D-H failed-intake release stays); no second consume, no second acceptance, no second Registry effect. B's final, if any, never states that B's claim witnessed the accepted record.

## 5. The acceptance decision and its linearization

### 5.1 Code facts versus proposed rule
Code facts (replica, candidate/unqualified): `claims.consume` re-verifies order existence, issuer anchor, source binding, subject, expiry, order revocation and grant revocation at the C head at commit (`_verify_order`), and review-pending; `_accept` checks the namespace fence before and after, consumes if the claim is BOUND, then requires the consumed witness to equal the reference; after any claim of the order is CONSUMED, `_order_terminal` is true and `_verify_order` skips the grant-revocation check but still checks `ORDER_REVOKED`, issuer anchor and expiry; `revoke_order` refuses an order whose history is consumed/final (`ORDER_TERMINAL_AUDIT_ONLY`); grant revocation consequences apply only to nonterminal orders (`lifecycle.py:61`).
Source-selected: R7 s2 (re-read, HEAD-ordered or atomically fenced dependencies, otherwise dependent effects refuse; payload digest and grant generation bound by originating evidence) and R7 s3 (terminal accepted history immutable; nonterminal orders are revoked).
These do not state when authority is spent for a two-journal acceptance. Proposed rule below.

### 5.2 Proposed rule R-ACC-1 (recommended)
- **D1 is the single authority-exercise and acceptance-decision point.** At the C head CAS, all live checks run exactly as today (order, issuer anchor, subject, expiry, order revocation, grant revocation, review pending) **plus** the new checks: issuance provenance (4.5), S2a predecessor vector, attempt currentness. D1 binds `issuance_digest` and records `verified_at_head_seq`. D1 is **not accepted history and issues no identity.**
- **Official identity issuance is D3.** D3 does not re-verify mutable authority; its authority dependency is the **immutable D1 record** (named by `claim_witness`), so no mutable cross-journal dependency exists (the R7 s2 refusal condition is not triggered). D3 requires: namespace fence current (existing, both before and at commit), same-generation P0 equality with D1, S2b vector equal, and the version/manifest conflict checks (existing).
- **D2 and D4 (and D5) are deterministic completion** of the authority exercised at D1: they carry the D1 link, re-derive from immutable records, and add no new authority.
Why this is explicit and not silent: after D1 the order is terminal-by-consumption in the replica (`_order_terminal`); explicit revocation is refused for it; grant revocation does not reach it. The rule states that this is the intended meaning: the authority was spent once, at D1, and a later revocation or expiry must not turn a half-completed spend into an unrecoverable orphan or relabel history. Support: the code facts above; R7 s3 "nonterminal" wording and "accepted history immutable" (analogy: for consumed-not-yet-accepted the source is silent; this rule is the proposal); R7 s2 "dependent effects refuse" avoided by making D1 immutable. No grant check is added to the historical consequence, and no required check is removed before new acceptance.
Alternatives: **R-ACC-2** re-verify authority at D3 by reading the C head (a mutable cross-journal read; TOCTOU, and per R7 s2 the dependent effect must then refuse unless atomically fenced; a refusal after D1 strands the claim consumed with no effect). **R-ACC-3** accepted-first (D3 before D1): authority could be exercised after identity issuance; the existing "consume before effect" ordering is lost. **R-ACC-4** one atomic multi-journal commit: needs a provider primitive (held, I-ATOM-1); would remove CONSUMED_UNACCEPTED entirely.

### 5.3 Between every durable step (finite event table, PROPOSED outcomes)
Events: (a) issuer/builder grant revoked; (b) order expiry (`valid_until_seq` passed); (c) explicit order revocation; (d) review becomes pending; (e) quarantine or other S2-visible predecessor movement (including a new exact match); (f) namespace fence loss.

| Event | before D1 | D1 -> D3 | D3 -> D4 | after D4 |
|---|---|---|---|---|
| (a) grant revoked | D1 refuses `ORDER_REVOKED_BY_GRANT`; claim stays BOUND, release path as today | no effect (order terminal; grant check relaxed by code fact); D3 proceeds | no effect; D4 does not consult grants | audit-only; history immutable |
| (b) expiry | D1 refuses `ORDER_EXPIRED` | D3 proceeds (authority verified at D1 `verified_at_head_seq`; D3 checks only that D1's `verified_at_head_seq <= valid_until_seq`); **necessary change:** `dispose`/`settle` must not re-apply the live expiry check for completion of a D1-exercised order (today `dispose` calls `_verify_order`, which would refuse `ORDER_EXPIRED` after D1) | same relaxation for D4 | no effect |
| (c) explicit order revocation | D1 refuses | impossible: `revoke_order` refuses (`ORDER_TERMINAL_AUDIT_ONLY`) | impossible | impossible |
| (d) review pending | D1 refuses `ORDER_REVIEW_PENDING` | review pauses new admission/acceptance (R7 s3), but D3 is deterministic completion of authority already spent; proposed: a review recorded after D1 does not block D3 (a review recorded before D1 was refused at D1) | no effect | no effect |
| (e) predecessor moved / quarantine / new exact match | S2a decides; moved => no D1 | S2b differs from S2a for any required scope => D3 refused `PREDECESSOR_CHANGED`; claim stays CONSUMED, order unaccepted, state `CONSUMED_UNACCEPTED_SPENT` (a governed new order is the only way forward; no same-order revival) | an entry for the id appearing after D3 is a Registry-wide uniqueness matter (I-REG-1), not a Tracker retry | S2 reads report it |
| (f) namespace fence lost | D1 may proceed; D2/D3 refused `StaleFence`; retry after re-acquiring the fence | D3 refused `StaleFence`; claim CONSUMED_UNACCEPTED; completion by retry after re-fence | D4 independent of the namespace fence (reads D3 by AuthorityRef); proceeds | none |
Events inside the D1 CAS itself are linearized by the C head CAS; events inside the D3 CAS by the N(ns) head CAS. No rule above depends on both heads moving together.

### 5.4 Terminal outcomes that are specified, not blockers
`CONSUMED_UNACCEPTED_SPENT` (S2b moved or version conflict after D1): authority spent without effect; recorded as an effective state; the order cannot accept; new work needs a new governed order. `CONSUMED_UNACCEPTED_RETRYABLE` (crash or fence loss before D3, inputs unchanged): completes by resubmission (section 6). The two are separated by whether a deterministic recomputation still equals D1's reference and S2b still equals S2a.

### 5.5 What remains blocked for official issuance
I-AUTH-1 (originating-evidence verification, 4.5), I-REG-1 (Registry-wide uniqueness linearization, 4.2), I-ATOM-1 optional (atomic multi-journal commit, 5.2 alternative R-ACC-4), the approved identity policy (R7 s2), and the Registry-side proof/validation (I-PROOF-1, 8.4).

### 5.6 Compatibility with pre-contract records
A consumed record with no `issuance_digest` is pre-contract: classed `LEGACY_CONSUMED`, never official, and the replica text `instrument/timeframe/feature_id/feature_version` stays class `REPLICA_FEATURE_KEY`. Nothing is rewritten.

## 6. Crash recovery as a specified mechanism

Facts (exact head): `materialize` (blob `4e93e1eb...`) first persists the manifest artifact `put_if_absent` at `artifact_key(manifest_hash)` (before verification and before `_accept`), then derives `rec` from the manifest, the verifier-authored probe (`probe_for(encode_manifest(manifest))`), and evaluator behaviour (batch and incremental), with `materialization_hash = domain_hash("SALIX_MATERIALIZATION_V1", canonical_bytes(rec))`. `rec` is persisted at D2, after D1. So `materialization_hash` is **not** durable before D1 and depends on code behaviour; a restart that changed the evaluator would recompute a different value. Revision 2's P0 included it; that is **withdrawn**.

Chosen mechanism (recommended): **provably reconstructible fixed preimage.** The preimage uses only `manifest_hash`, `graph_hash`, `program_hash` (pure functions of the manifest bytes, which are durable before D1 under `artifact_key(manifest_hash)`), the manifest's feature key fields, and the claim's `subject_key`. All are recomputable from durable data alone.
Algorithm pins required: the manifest encoding/hash derivation (`encode_manifest`, `build_artifact` hashes) is itself the identity, so its version is the manifest's own schema version; the `SALIX_MATERIALIZATION_V1` domain and the materializer/evaluator/probe/certifier implementation identities affect only `rec` and the accepted body, not the reference. They are recorded in the D0 object as `recovery_pins` for diagnosis; a restart whose pins differ still completes (a fresh `rec` is derived and D3 records that new `rec`), because nothing durable names the earlier `rec`. Pins are therefore diagnostic, not part of the reference.
Alternative (not recommended): persist the validated `rec` (and `ver`) under a non-accepted prefix before D1 (no acceptance implied); needed only if the reference were to bind `rec`. Cost: more durable pre-effect data and pin handling for no identity benefit.

Cold restart, step by step (retry-driven; the replica pipeline is submission-driven and "reruns stages"):
1. Find: `request_claim[request_id]` gives the claim; `claim.state == CONSUMED` and `identity_ref`/`issuance_digest` present => spent; the `entry-preimage/<binding_hash>` object (named by `identity_ref`) gives the manifest hash and the claim/attempt facts.
2. Inventory: a read-only `pending_recoveries()` lists consumed claims with no D3 (state `CONSUMED_UNACCEPTED_RETRYABLE`) and the manifest hash to resubmit. No autonomous completion is specified or claimed.
3. Complete: the Builder resubmits the same package (same `request_id`). The pipeline reruns admission/certification/materialization/verification, recomputes P0, finds the claim already CONSUMED with an equal `identity_ref` and equal `issuance_digest`, skips D1, and runs D2, S2b, D3, D4. A resubmission with a different manifest recomputes a different reference and is refused `CLAIM_WITNESS_MISSING` (the claim remains `CONSUMED_REF_UNREACHABLE` for that package; the original package still completes).
Crash table (every durable step; no atomic cross-store assumption):
| Crash/unknown after | Durable state | Recovery |
|---|---|---|
| P0, before D0 | none | retry |
| D0 | preimage object | retry; `put_if_absent` same bytes |
| S2a | none | retry (read) |
| D1 unknown (`UnknownCommit`) | maybe consumed | read the claim by id: equal `identity_ref` and `issuance_digest` => landed; absent => retry D1 with the same issuance; different text => `RESULT_REF_CONFLICT` |
| D1 | consumed | resubmit (3.); state `CONSUMED_UNACCEPTED_RETRYABLE` |
| D2 | object | idempotent put |
| S2b | none | retry; moved => `CONSUMED_UNACCEPTED_SPENT` |
| D3 `HeadMismatch` | none | existing loop; same manifest and **same claim witness** => idempotent record; same manifest and another claim => 4.6; different manifest => `VERSION_CONFLICT` |
| D3 unknown | maybe accepted | existing `find_attempt` by position and exact body |
| D3 | accepted, no final | D4 using the existing `AuthorityRef`; no second D3 |
| D4 lost CAS/unknown | maybe final | read by order; equal `result_ref` => idempotent; unequal => `RESULT_REF_CONFLICT` |

## 7. `effective_claim`: named basis vector and precedence

### 7.1 Read protocol (no global snapshot)
`effective_claim(claim_id)` returns a `BASIS_VECTOR` with one entry for the component journal C and one per namespace journal it had to read, plus its derived state. Protocol: (1) sync and read the C head H1; (2) compute claim, attempt and disposition facts from the C prefix <= H1; (3) if the consumed record names a namespace, read the N(ns) head and the records through it (a pinned prefix; later appends do not change records <= seq); (4) re-read C; if its head differs from H1 repeat (bounded, as `_basis` does, then refuse `FENCE_RACE_EXHAUSTED`). Consistency claimed: each component is a prefix-consistent read; cross-journal ordering is claimed **only through immutable hash links** (D1 record named by D3; D3 `AuthorityRef` named by D4). No atomic snapshot across C and N is inferred. A consumer compares vectors per `journal_id` using the `BASIS` comparison of section 3.

### 7.2 Deterministic precedence (first match wins, on the pinned vector)
1. RELEASED journaled => `RELEASED`.
2. CONSUMED journaled with `issuance_digest`: D3 exists and names this consumed record and equal reference => `CONSUMED_ACCEPTED`; plus a valid final => `CONSUMED_BY_FINAL`; no D3 => `CONSUMED_UNACCEPTED_RETRYABLE` or `_SPENT` (5.4); consumed text not reachable by recomputation => `CONSUMED_REF_UNREACHABLE`. Without `issuance_digest` => `LEGACY_CONSUMED`.
3. BOUND journaled and a **valid final** exists for this claim's attempt (verdict `ACCEPT_FOR_REGISTRY` or `REUSE_EXISTING`, contract marker, consistent `result_ref`, proof verified) => `CONSUMED_BY_FINAL` with `materialized = false`. **A valid final makes effective consumption true before CLAIM_CONSUMED is materialized** (the earlier design's purpose); `settle_consumption` later appends the existing CLAIM_CONSUMED kind whose `identity_ref` equals the final's reference, and the state does not change. A final without `result_ref` => `ACCEPTED_UNREFERENCED` (legacy rules, 10.2).
4. otherwise BOUND.
Survives restart: every state is a pure function of journal prefixes and object bytes. Survives later revocation/expiry: rules 2-3 consult no grant and no live expiry; `authorizes` for the order stays false once a final exists (I2). Fresh work is never granted: a consumed or final order refuses new attempts (`ORDER_TERMINAL_FINAL_DISPOSITION`, existing).

### 7.3 Two paths, one contract
Pipeline path: D1 precedes D3 and D4. Component-only path: a final is written while the claim is BOUND (rule 3), then `settle_consumption` materializes. **Necessary change (code fact):** `dispose` requires `claim.state == "BOUND"` (`lifecycle.py` `CLAIM_NOT_BOUND`), so today a final cannot be written after the pipeline's D1. The contract requires `dispose` to accept a FINAL when the claim is CONSUMED with an `identity_ref` equal to the final's `result_ref.text` and a consistent `issuance_digest`, and to refuse any other combination.

## 8. S2 readback

### 8.1 Operation and responsibilities
`read_entry(request) -> response`, read-only, writes no Registry effect. Behaviour is source-derived (A items 2-3, 6-7); format and bounds are proposed; authentication, proof and audit are held (section 11).

### 8.2 Request (closed; unknown or duplicate field => `READ_REQUEST_MALFORMED`)
`request_id` OPAQUE128; `selector` exactly one of: `by_ref {entry_ref carrier}`, `by_identity {feature_id ID128, feature_version VERSION_ID, optional scope SCOPE}`, `by_content_identity {content_digest HASH256, content_bytes <= 65536, content_schema {id TOKEN64, version VERSION_ID, hash HASH256}}` (the reader recomputes the content key and refuses a supplied composite, matching the replica rule `SUPPLIED_CONTENT_KEY_NOT_ACCEPTED_RECOMPUTED_FROM_CONTENT`); `scope_requirement {lookup_era_scope in {ERA_1_ONLY, ALL_ERAS}, required_scopes (SCOPE list), search_policy POLICY_REF}`; `basis_mode` `CURRENT` or `AT BASIS_VECTOR`; optional `min_basis BASIS_VECTOR`; `reader_assertion` (shape only).

### 8.3 Absence, scope vector and commit-time revalidation
- `ABSENT_COMPLETE` only if the response states `lookup_era_scope = ALL_ERAS`, `lookup_complete = true`, `searched_scopes == required_scopes` of the governed policy named by `search_policy`, covers current and historical states, carries a `BASIS_VECTOR` with one entry per searched scope, and the **proof validates** (8.4). ERA_1-only absence is `INCOMPLETE` (`lookup_adapter.py`; the replica's `ALL_ERAS` always appends `ALL_ERAS_COVERAGE_INCOMPLETE`, `search.py:87-91`).
- **Scope vector protocol.** A multi-scope predecessor is a vector, not a scalar head: `SCOPE_HEAD_VECTOR` = one `BASIS` per required scope, collected with a double read (read twice, accept only if equal; otherwise retry) so it is not torn. At commit (S2b, and the Registry function's own linearization at issuance) the vector is re-collected and must equal the lookup's vector for **every required scope**: a new entry in any required scope invalidates a global-absence claim. A concurrent change in an unrelated scope (not in `required_scopes`) is irrelevant. A change in a required scope that cannot match the subject still invalidates (conservative); narrowing that needs a Registry-supplied per-subject index head and is not proposed (held).
- The committing operation carries `lookup_binding_digest` inside `issuance_digest` (4.3): policy, scope vector, era and basis are part of the exact payload the originating evidence signs; a commit whose lookup differs from the signed lookup is refused.
- `safe_intake_built_identity` accepts no lookup token (signature at `tracker_identity/intake.py:58-65`), so the replica binds no predecessor at commit; the contract change is to add the vector check.

### 8.4 Shape validation versus proof validation
A `PROOF`/`READER_ASSERTION` that passes shape validation is **not authority**. Every official result, including `ABSENT_COMPLETE`, `FOUND`, `NEAR_MATCH`, `CONFLICT` and `INCOMPLETE`-with-reasons, must carry a proof that an authenticated validator has verified over (request digest, selector digest, scope digest, response digest, basis vector). No validator exists (D-ENV/D-AUTH held, I-PROOF-1). Until it does, every response is `UNPROVEN` and a consumer treats it as non-official: fail closed for any official decision.

### 8.5 Variants and consumer checks (retained, with the bounds of section 3)
`FOUND`, `NEAR_MATCH`, `ABSENT_COMPLETE`, `INCOMPLETE`, `CONFLICT`, `STALE`, `UNAUTHORIZED`, `UNAVAILABLE`; exactly one; each carries `request_digest`, `selector_digest`, `scope_digest`; a mismatch is `RESPONSE_BINDING_MISMATCH`; any unknown field, second variant or over-bound list is malformed. `FOUND` carries `entry_ref`, `governed_state` (`STATE_NAME`, exact), `chain_evidence` (<= 32 elements, each `{entry_ref, governed_state}`), `basis_vector`, `proof`, `read_class`. `min_basis` across namespaces/epochs: every journal in `min_basis` must appear in the answer's vector, with equal epoch and `seq >=` the minimum; an absent journal or different epoch is STALE.

### 8.6 State class, terminal evidence, eligibility and consumption (separate)
`state_class` is computed by the client from the exact string: `LISTED_REGISTRY_CORE` (list B), `LISTED_REPLICA_ONLY` (replica vocabulary such as CURRENT, SUPERSEDED), `UNLISTED` (for example DISCARDED, named in item 3 but absent from list B). `terminal_by_source = true` only for REJECTED_INVALID, RETIRED and DISCARDED (A item 3); no other state is declared terminal or live here. No lifecycle state is voted. Chain cases: cycle => `CONFLICT(CHAIN_CYCLE)`; unresolved survivor => `INCOMPLETE(CHAIN_ORPHAN)`; two survivors => `CONFLICT`; longer than 32 => `INCOMPLETE`; QUARANTINED entry => `FOUND`, not eligible; lineage anywhere in the chain is never absence.

## 9. Stage semantics and eligibility (report-only identification vs operational eligibility)

Source split: the §28 report carries identity (`IDENTITY_DECISION`, `RESULTING_FEATURE...`) separately from `CURRENTNESS / HEALTH / ELIGIBILITY_INITIAL_STATE` (C l.806-833). Identification that an exact entry exists is source-derived (A item 3, C l.337). No source maps a state to reuse eligibility.
Proposed report rule (E1, recommended default, **amends revision 2 ST-01**): the Tracker adds an `EXISTING_IDENTITY_EVIDENCE` block `{entry_ref, governed_state, state_class, terminal_by_source, basis_vector, read_class}` to the report and sets the eligibility field to the entry's state string verbatim; the Tracker draws no eligibility conclusion. `INTAKE_VERDICT = REUSE_EXISTING` is emitted only when the entry's state is in a Manager-adopted `reusable_states` set. That set is EMPTY until adopted, so every `FOUND` exact currently yields `REVIEW_REQUIRED` with the evidence block: no duplicate is created, no resurrection occurs, and no reuse is concluded.

| Case at stage E (before reserve; no claim) | `INTAKE_VERDICT` / `IDENTITY_DECISION` (default, empty set) | Evidence | Claim effect |
|---|---|---|---|
| FOUND, ordinary listed state | `REVIEW_REQUIRED` / `REVIEW_REQUIRED`; once a set is adopted and contains the state: `REUSE_EXISTING` / `REUSE_EXISTING_CANONICAL_FEATURE` | block present | none |
| FOUND, REJECTED_INVALID | `REJECT_FAIL_CLOSED` / `REJECTED_INVALID` | block, `terminal_by_source` | none |
| FOUND, RETIRED | `REVIEW_REQUIRED` / `REVIEW_REQUIRED` (no resurrection without new material evidence, A item 7) | block | none |
| FOUND, DISCARDED or other `UNLISTED` | `REVIEW_REQUIRED` / `REVIEW_REQUIRED`, reason `STATE_UNLISTED` | block | none |
| FOUND, QUARANTINED | `REVIEW_REQUIRED` / `REVIEW_REQUIRED` | block | none |
| NEAR_MATCH | `REVIEW_REQUIRED` | candidates | none |
| ABSENT_COMPLETE, proof valid | proceed to reserve | | claim reserved afterwards |
| anything else | `REJECT_FAIL_CLOSED`, reason code per variant | | none |
Stage R (`_register_baseline`, claim BOUND): the same mapping, but `_reject` releases the claim (`INTAKE_FAILED:*`); retry allowed. Stage A (`_accept`): S2 is not run for the verdict; only S2b (5.3). The replica's current behaviour (REUSE_EXISTING for any non-near duplicate, `pipeline.py:129-132`) is a necessary change under this default; if the Manager prefers to keep identification-only semantics for REUSE_EXISTING, that is decision E1 (alternative).
Consumption on REUSED: G3's direction (selected by reference, section 1) applies only where a claim exists. At stage E no claim exists, so there is nothing to consume. When a final REUSE_EXISTING is written while a claim is BOUND (component path), effective consumption follows rule 3 of 7.2 with the existing entry's reference.

## 10. Replay, current read, cutover and non-downgrade (retained, tightened)

### 10.1 Replay versus authorized current read
`get_recorded_result(op_id, request_digest)` returns the stored historical result; `read_entry_current(...)` is an authenticated current read. Exact replay **requires current read authorization now** (R7 s2): after access loss it is refused `REPLAY_READ_UNAUTHORIZED` with no content. Same `op_id` with a different `request_digest` => `OP_ID_CONFLICT`. A replay is labelled `HISTORICAL_REPLAY` with its original basis vector, never counts as a freshness proof, never as an authenticated read. Unknown outcome: retry with the same `op_id`; durable => the recorded result, otherwise one execution. Superseded report: the replica returns the CURRENT disposition (pinned by the characterization test); whether replay returns the recorded original, the current, or both stays held under D-F/G. D-ENV, D-AUTH, D-AUD stay held; D19/D22 effectiveness stays pending, no vote.

### 10.2 Cutover
After cutover every final carries `result_contract = "R57-RC1"`; ACCEPTED/REUSED carry `result_ref`, others carry `result_ref = null`; the writer refuses an ACCEPTED/REUSED final without a valid `result_ref` (`RESULT_REF_REQUIRED`). A final is LEGACY only if it has neither marker nor ref **and** precedes a platform-recorded cutover position (held input I-CUT-1). With no recorded position an absent marker reads `LEGACY_OR_UNDECLARED`: fail closed for consumption, reported distinctly, never silently legacy. A record with the marker but no ref for ACCEPTED/REUSED is `RESULT_REF_MISSING_IN_CONTRACT_FINAL`.

### 10.3 Consistency and non-downgrade
`class`, carrier prefix, `read_class` and basis must agree: `REGISTRY_ENTRY` with `REGISTRY_READ` (official, held) or `REPLICA_FEATURE_KEY` with `REPLICA_READ`; a mix is `RESULT_REF_INCONSISTENT`. `result_ref.proof.accepted` (an `AuthorityRef`) must resolve to a D3 whose body names the D1 witness and whose recomputed P0 equals `result_ref.text`. A later record may not replace a `REGISTRY_ENTRY` result with a `REPLICA_FEATURE_KEY` one. The basis in `result_ref` must be at least the S2 `min_basis` for a REUSED final, or the D3 `AuthorityRef` for an ACCEPTED final.

## 11. Identifier controls (retained; exact behaviour reproduced in revision 2)

Current replica check: `^[A-Za-z0-9][A-Za-z0-9_.\-]{0,63}$` with `re.match` (`identifiers.py:7,10`): a 64-character token followed by one line feed passes and is retained in all four fields; `a..b` passes the token check but `head_key` refuses a namespace containing `..` for instrument, timeframe and feature_id (not the version). Proposed strict profile: whole-token (`fullmatch`/`\A..\Z`), ASCII, per-field lengths (3: 64 characters for token fields; 128 bytes for version), `..` refused in every identifier field. Controls: 64 passes, 64 + LF refused, 65 refused for token fields; 128-byte version passes, 129 refused, 128 characters containing a multibyte character (over 128 bytes) refused; empty, LF, CR, tab, space, NUL, `/`, `|`, `..`, leading `-` or `.`, non-ASCII refused; `v1` != `V1`; a `str` subclass refused. Migration: no stripping or normalization of any stored identity; existing names failing the strict profile are reported `LEGACY_NONCONFORMING_IDENTIFIER`, not rewritten and not treated as official. Version 64-vs-128: replica tokens (1..64) are a strict subset of the entry-version profile (1..128).

## 12. Decisions and held inputs, in three classes

### (i) Adjudicable by the Manager from sources
| ID | Question | Recommendation | Basis |
|---|---|---|---|
| M1 | status of the G3/F5 consumption text | design responsibility and effect category selected by reference (R7 s3); referenced text candidate; implementation permission separate | section 1 |
| M2 | does D1 count as accepted history | no; D1 = authority exercise, D3 = issuance (R-ACC-1) | 5.2; code facts |
| M3 | two journal classes, not three | component journal + namespace journals | code fact, section 0 |
| M4 | Annex mapping of the entry reference | UNASSIGNED; Annex supplies primitives only | row D |
| M5 | DISCARDED representation | unlisted exact string, `terminal_by_source` by item 3, no lifecycle vote | 8.6 |
| M6 | `materialization_hash` in the reference | excluded; reconstructible preimage | section 6 |

### (ii) Genuine new policy choices (Owner/Manager)
| ID | Choice | Recommended | Alternatives |
|---|---|---|---|
| C1 | FEATURE_ID provenance | Builder-proposed in the hashed manifest, issued by Tracker acceptance, conditional on the approved identity policy | pre-issued allocation record; derived from first subject |
| C2 | identifier profile | strict ASCII whole-token profile (section 3, 11) | UTF-8 up to 128 bytes with a normalization rule |
| C3 | reference form | `(REGISTRY_ENTRY, FEATURE_ID, FEATURE_VERSION, binding_hash)` over the byte-exact preimage; `AuthorityRef` separate | accepted-first ordering; hash over entry content (needs b1) |
| C4 | replica mode | synthetic controls only, labelled classes, never official | forbid |
| C5 | FEATURE_ID uniqueness scope | unique per entry Registry-wide, enforced by the Registry function | unique per scope |
| C6 | empty VERSION_ID | refuse (Annex REF encodes absence as zero length) | allow |
| R | acceptance rule | R-ACC-1 | R-ACC-2, R-ACC-3, R-ACC-4 |
| E1 | state-to-reuse eligibility | `reusable_states` empty until adopted; every FOUND => REVIEW_REQUIRED with evidence | REUSE_EXISTING for all (identification-only) |
| E2 | REUSED with a BOUND claim | consume with the existing entry reference (G3 direction) | release |
| E4 | cutover position | platform-recorded position | time-based |
| E5 | `UNPROVEN` replica results | permitted for synthetic controls only | forbid |

### (iii) Provider, security and qualification inputs that drafting cannot manufacture
| ID | Input | Needed for |
|---|---|---|
| I-AUTH-1 | principal/signer scheme and grant-holder proof for `originating_evidence` bound to `issuance_digest` and builder grant generation | closing the consume-first poisoning outcome; official consumption |
| I-REG-1 | Registry-wide id-to-entry uniqueness linearization and the per-scope head vector the Registry function can attest | official issuance; ABSENT_COMPLETE; C5 |
| I-PROOF-1 | proof statement layout, signer, key reference, digest rule, validator (D-ENV) | any official S2 result |
| I-AUD-1 | audit record kind, store, custody (D-AUD) | refused-read and conflict evidence |
| I-ATOM-1 | atomic multi-journal commit primitive | only if R-ACC-4 is chosen |
| I-CUT-1 | recorded cutover position | legacy vs undeclared finals |
| I-POL-1 | the "approved identity policy" text for identifier derivation (R7 s2) | C1 |
| b1, D3 | entry layout and numeric REF_TYPE | any Annex REF mapping |
None is adopted by implication; none is appointed here.

## 13. Acceptance vectors (PROPOSED expected outcomes; none executed)

Preimage and carriers:
| ID | Input | Expected |
|---|---|---|
| P-01 | identical inputs twice | identical bytes and `binding_hash` |
| P-02 | swap graph_hash and program_hash values | different `binding_hash` |
| P-03 | JSON body keys reordered | same digest (journal JSON is sorted; digest uses raw bytes) |
| P-04 | JSON body with a missing or extra key | refused by the closed schema |
| P-05 | feature_id as 15/17 bytes, `str`, uppercase hex | `BAD_FEATURE_ID` |
| P-06 | hash field uppercase, 63/65 hex, non-hex | `BAD_HASH` |
| P-07 | carrier with 3/5 fields, uppercase hex, unknown prefix, trailing text | `RESULT_REF_MALFORMED` |
| P-08 | version empty, 129 bytes, `|`, space, LF, non-ASCII, `..` | `BAD_FEATURE_VERSION` |
| P-09 | version exactly 128 ASCII bytes | accepted |
| P-10 | preimage containing a record hash, report hash or materialization hash | not encodable (no such field) |
| P-11 | a hex string substituted for raw bytes in the digest input | different digest; refused by a test that recomputes from raw |
| P-12 | `PROPOSED:` placeholder, package id, `REPLICA_FEATURE_KEY` text in an official check | `RESULT_REF_CLASS_NOT_ACCEPTED` |
| P-13 | `AuthorityRef` where an entry ref is required, and the reverse | refused |
Issuance provenance and competing requests:
| ID | Input | Expected |
|---|---|---|
| I-01 | consume with a bare string | refused |
| I-02 | issuance whose preimage subject_key differs from the claim | refused |
| I-03 | issuance for another claim/order/request/generation | refused |
| I-04 | second different issuance for the same attempt | `ATTEMPT_PREIMAGE_CONFLICT`, nothing consumed |
| I-05 | missing D0 object or missing manifest artifact | refused before D1 |
| I-06 | first-writer unauthenticated caller with an internally consistent issuance | accepted on the replica; official path blocked (I-AUTH-1); recorded as residual |
| I-07 | same manifest, different request/claim (4.6) | `DUPLICATE_OF_ACCEPTED`, B released, no consume, no second D3, no false witness link |
| I-08 | same manifest, same claim, replay | the existing accepted record (idempotent) |
| I-09 | different manifest, same version | `VERSION_CONFLICT` |
Order, recovery, events (rows follow section 5.3 and 6):
| ID | Input | Expected |
|---|---|---|
| E-01 | grant revoked before D1 | refused at D1; BOUND |
| E-02 | grant revoked between D1 and D3 | D3 proceeds; no grant check added |
| E-03 | expiry before D1 | `ORDER_EXPIRED` |
| E-04 | expiry between D1 and D4 | D3 and D4 proceed; the `dispose` completion path does not re-apply live expiry |
| E-05 | explicit order revoke after D1 | `ORDER_TERMINAL_AUDIT_ONLY` |
| E-06 | review recorded after D1 | does not block D3 |
| E-07 | predecessor vector moved after D1 | `PREDECESSOR_CHANGED`; `CONSUMED_UNACCEPTED_SPENT` |
| E-08 | namespace fence lost between D1 and D3 | `StaleFence`; `CONSUMED_UNACCEPTED_RETRYABLE`; retry completes |
| R-01 | crash after each of D0, D1, D2, S2b, D3 | recovery per the section 6 table; no duplicate effect |
| R-02 | resubmission after a materializer/evaluator change | completes with a new `rec`; reference unchanged |
| R-03 | resubmission with a different manifest | `CLAIM_WITNESS_MISSING`; original package still completes |
| R-04 | `pending_recoveries()` | lists consumed, unaccepted claims with manifest hash |
| R-05 | `dispose` FINAL after D1 with equal reference | accepted; with unequal reference refused |
effective_claim and cutover:
| ID | Input | Expected |
|---|---|---|
| F-01 | BOUND claim + valid final | `CONSUMED_BY_FINAL`, `materialized=false`; `settle_consumption` appends one record; state unchanged |
| F-02 | same, after grant revoked or order expired | same state; `authorizes` false |
| F-03 | restart between final and settle | identical derived state |
| F-04 | concurrent consume and settle, equal / different refs | one record / `RESULT_REF_CONFLICT` |
| F-05 | vector with two journals, C moved during the read | re-read; bounded; refuse on exhaustion |
| F-06 | `min_basis` with a journal missing, or a different epoch | STALE |
| F-07 | equal seq, different head_hash | `BASIS_FORK` |
| F-08 | marker present, ref missing | `RESULT_REF_MISSING_IN_CONTRACT_FINAL` |
| F-09 | no marker, no cutover position known | `LEGACY_OR_UNDECLARED`, fail closed |
| F-10 | class REGISTRY_ENTRY with `REPLICA_READ` | `RESULT_REF_INCONSISTENT` |
| F-11 | later record replacing official with replica class | refused |
S2:
| ID | Input | Expected |
|---|---|---|
| S-01 | exact selector, ordinary listed state, empty reusable set | `FOUND`; report `REVIEW_REQUIRED` with evidence; no write |
| S-02 | REJECTED_INVALID | `REJECT_FAIL_CLOSED` / `REJECTED_INVALID`, evidence |
| S-03 | RETIRED, DISCARDED (unlisted), QUARANTINED | `REVIEW_REQUIRED`, evidence; no resurrection |
| S-04 | ERA_1-only absence | `INCOMPLETE` |
| S-05 | `ALL_ERAS` replica lookup | `INCOMPLETE (ALL_ERAS_COVERAGE_INCOMPLETE)` |
| S-06 | `ABSENT_COMPLETE` shape-valid, proof unvalidated | `UNPROVEN`, not official |
| S-07 | required_scopes not equal to searched_scopes | `INCOMPLETE` |
| S-08 | vector changed in one required scope between S2a and S2b | `PREDECESSOR_CHANGED` |
| S-09 | change only in an unrelated scope | no effect |
| S-10 | two entries for an exact selector | `CONFLICT` |
| S-11 | survivor cycle / orphan / two survivors / >32 | `CONFLICT` / `INCOMPLETE` / `CONFLICT` / `INCOMPLETE` |
| S-12 | EURUSD/H4/X/v1 vs XAUUSD/H4/X/v1 | each selector returns only its own entry; cross-scope id reuse refused by I-REG-1 once official |
| S-13 | response digest differs from the request | `RESPONSE_BINDING_MISMATCH` |
| S-14 | over-bound list, two variants, unknown field | malformed |
| S-15 | stale versus `min_basis` | `STALE` |
| S-16 | `by_content_identity` with a supplied composite | refused |
Stage and replay:
| ID | Input | Expected |
|---|---|---|
| T-01 | early duplicate (stage E) | no claim, no release, evidence block, no registry effect |
| T-02 | S2 not proceeding at stage E | no claim; retry allowed |
| T-03 | S2 not proceeding at stage R | claim RELEASED; retry allowed |
| T-04 | failure after D1 | `CONSUMED_UNACCEPTED_*`, not released |
| T-05 | REUSED final with a BOUND claim | effective consumption with the existing reference |
| Q-01 | exact replay, current authorization | `HISTORICAL_REPLAY` |
| Q-02 | exact replay after access loss | `REPLAY_READ_UNAUTHORIZED`, no content |
| Q-03 | same op_id, different digest | `OP_ID_CONFLICT` |
Identifiers: 64 pass; 64+LF, 65, `..`, NUL, tab refused for token fields; 128-byte version passes; multibyte over 128 bytes refused; stored identity never stripped (`LEGACY_NONCONFORMING_IDENTIFIER`).
C4 synthetic vectors only: they exercise the encoders and validators with `REPLICA_FEATURE_KEY`/`REPLICA_READ` and never satisfy an official check.

## 14. Implementation plan (split; neither batch is started)

**Batch 1: replica-synthetic contract (implementable after Manager adoption of the contract; makes no official claim).** Order: (1) `stage_a/registry_contract/{types,preimage,carrier,basis,identifiers_strict}.py` (byte-exact encoders and strict validators); (2) `stage_a/registry_contract/{readback,results}.py` (closed schemas, bounds, consumer checks, replica reader labelled `UNPROVEN`); (3) `tracker_component/claims.py` (`EntryRefIssuance` consume with provenance checks, `effective_claim` vector, `settle_consumption`), `tracker_component/lifecycle.py` (`dispose` after-D1 acceptance, completion paths without live expiry/grant, `result_contract`/`result_ref`); (4) `stage_a/tracker/pipeline.py` (D0/S2a/S2b ordering, attempt-preimage, same-manifest rule 4.6, P0 recomputation, `pending_recoveries`), `tracker_identity/intake.py` (vector check), `stage_a/tracker/quant_intake_adapter.py` (gate from S2). Tests: `tests/trk_stage_a/test_r57_registry_{preimage,carrier,basis,readback,issuance,recovery,effective_claim,cutover,identifiers}.py` for the vectors of section 13, deliberate flips of `test_r57_consume_reference_characterization.py` (named), guard-removal controls on the new guards. Evidence: fail-before at the reviewed head, one hosted CI at the final head, evidence classes labelled `CODER_AUTHORED_EXECUTION`.
**Batch 2: official issuance and readback: BLOCKED** on I-AUTH-1, I-REG-1, I-PROOF-1, I-AUD-1, I-POL-1 (and b1/D3 for any Annex mapping). No official claim can be made by Batch 1.
Compatibility: additive optional keys only; no new journal kind or schema-version change; legacy and pre-contract records read unchanged and fail closed; nothing rewritten.

## 15. Source and probe limits (this revision)

Opened in revision 3: R7 (size and hash prefix verified against the pinned values; sections 2, 3, 9 read); F4 l.30-41 and F5 l.12; `live_core` l.797-833; code at the exact head (files in row G). Carried forward and not re-opened: the Registry core duplicate `1eZThdek...`, Annex ranges beyond those read in revision 2, SHARED_v17, F2/F3. Not established: retry-stability of `rec` (now irrelevant to the reference), the identity policy text, whether the manifest artifact survives object-store retention, the exact `probe_for`/`certify` implementation identities. Executions: none beyond reading files, computing a file size and a hash prefix. INDEPENDENTLY_DERIVED is claimed for nothing; the Manager review of revision 2 (CI run 48919608675, jobs 150455208575/150455208868, 4578 passed, checkout b533dfd4... with zero changed files) verifies existing-code CI only, not any proposed behaviour.

## 16. Preserved gates
Step 1 `d4e845e24ccf8d8c7f648bb31a5f612b9c7ea19d`, PR408 and base `118ebaa17c8c4cc427ffac356580d2ebc0997784` untouched. D-H, D19/D22 (effectiveness pending, no vote), D15, strict Branch A clock (no Branch B), Health U1-U6, A07 OPEN, P12 UNSATISFIED, 100 qualifiers unawarded, QC34/Stage A HOLD, D4/K3/first-case/per-row acceptance unchanged separate Manager acts. R06 stays coder-reported. No merge, force push, governing Drive write, grant, principal or key change, source promotion, award or activation.
