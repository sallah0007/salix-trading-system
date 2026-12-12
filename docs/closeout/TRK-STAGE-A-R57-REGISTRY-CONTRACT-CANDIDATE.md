# R57 Registry contract package (CANDIDATE REVISION 2, specification only): S1 identity, S2 existing-entry readback, acceptance-to-consumption

```
STATUS        = CANDIDATE PROPOSAL, revision 2. Not adopted. Not a SALIX decision (CODER FINDING != SALIX DECISION; NO_STEP_AUTO_AUTHORIZES_THE_NEXT = TRUE).
SUPERSEDES    = revision 1 at d0eecc0523cacc96a44c417393bb742f6188b08a (Manager verdict AMEND). Revision 1 stays in git history, not operative.
COMMISSION    = Owner: "official Registry rules first" (relayed by the Manager). Trading SALIX Tracker Step 2 only. SALIX AI and Stage B separate.
EXECUTION     = No Registry test, runtime edit, sweep or suite was run for this revision. The only executions are the CODER-run reproduction probes of section 12 (read-only, uncommitted). Every "expected outcome" is PROPOSED.
BOUNDARY      = No runtime coupling, no replica authorization, no principal/grant/key/signer/audit store, no Registry deployment, no promotion, no merge, no governing Drive write, no gate change.
SOURCE RULE   = governing sources are cited by ID and range and paraphrased; none is copied into git.
```

## 0. Revision log: what revision 1 got wrong (withdrawn explicitly)

| # | Revision-1 statement | Verdict | Where fixed |
|---|---|---|---|
| R1 | C3 reference hash = hash of the accepted record, equality of witness generalised from `fk.key()` | WITHDRAWN. Cyclic: the consumed record would need the accepted record hash, while the accepted body embeds the consumed record hash (`pipeline.py:336-356` for the witness and body; whole-body hashing at `claims.py:322-333`, `journal_port.py:38-39`, `object_store_journal.py:86-88`). Changing the equality check cannot break a hash cycle | section 3 |
| R2 | S2 `ABSENT_COMPLETE` mapped from the replica `ABSENT*` outcomes | WITHDRAWN. `tracker_component/lookup_adapter.py` already states ERA_1 structural absence is NOT global absence and only `LookupOutcome.ABSENT` may proceed; the replica's `lookup_era_scope="ALL_ERAS"` can never certify completeness (it appends `ALL_ERAS_COVERAGE_INCOMPLETE`, `tracker_identity/search.py:88-91`) | section 4 |
| R3 | revision 1 section 3.4 (claim stays BOUND) vs section 4.8/C-12 (claim RELEASED) | INCONSISTENT. Stage was never stated. At the actual early duplicate path no claim exists at all | section 5 |
| R4 | C-10 "REUSED final consumes the claim with the existing ref" | WITHDRAWN as source-derived. It rests on R4-G3 / R7 s7, which are candidate text (F-history), not a selected operative rule; and the replica's REUSE path happens before any claim is reserved | sections 5, 8 |
| R5 | the Annex fixes the official Registry reference form; hex text form offered as a choice | OVERSTATED. The Annex supplies field primitives for the objects it covers; hex is display-only there; no Registry entry layout or Registry REF type exists | section 2, 9 |
| R6 | "a final without `result_ref` is LEGACY" | UNSAFE. A new writer could emit a reference-less final that reads as legacy | section 7 |
| R7 | replay vs current read treated as a replica note | INCOMPLETE. R7 s2 requires current-read authentication even for exact replay | section 6 |
| R8 | token profile quoted from the pattern, not its behaviour | INCORRECT. The actual check accepts a trailing line feed and `..` | section 9 |

## 1. Source adjudication (what each source actually settles)

Evidence floor for every row: DERIVATION_CLASS = CODER_AUTHORED_READING (not independently re-read by the Manager), REPRODUCIBLE_BY_MANAGER = YES by opening the cited place. Rows marked RE-READ were opened in this revision; the rest are carried forward and say so.

| # | Source / range | Status | Settles | Does NOT settle |
|---|---|---|---|---|
| A | Registry/Tracker core `13xguXv2mAI66sfFezFTcKbIechejaarwfk6YlASCkBU` (Google Doc, modified 2026-09-21T09:58:35Z, etag `MjAyNi0wOS0yMlQwMjoxNzoyNC45MDFa`), section "Builder to Tracker registration path" items 2, 3, 6, 7, 8, 9 (character offsets around 26200-28700 of the text) (RE-READ) | FROZEN (Manager freeze 2026-09-16; implementation authorization NO) | registry queried before creation across current AND historical states; an exact governed identity returns the terminal canonical identity AND its governed state, naming terminal REJECTED_INVALID, RETIRED and DISCARDED resolution (item 3, near offset 26525); never "not found" when governed lineage exists; the entry is the sole lifecycle authority (item 6); survivor resolution transitive/acyclic/terminating, no resurrection (item 7) | grammar, wire type, entry-reference form, readback operation |
| B | Same document, state list (around offsets 30392-30573) (RE-READ) | FROZEN | the named governed states PROPOSED, REGISTERED, VALIDATION, ACTIVE, ACTIVE_ON_DEMAND, EXPERIMENTAL_UNCLASSIFIED, QUARANTINED, DORMANT, SUPPRESSED, DEPRECATED, RETIRED, REJECTED_INVALID, "as applicable". DISCARDED is named in item 3 but is NOT in this list | which states are terminal; whether DISCARDED is a state or a resolution word. Revision 2 does not vote on this (section 4.4) |
| C | A01 packet `1cOo3r0AxF3ImXUs2bP3kZEEBY86dNeYM`, `Trading_Sources/live_core.txt` l.337 (EXACT_MATCH block returns canonical FEATURE_ID, FEATURE_VERSION and lifecycle state); l.499; l.609-621 (identity vs version vs payload; exact same feature+version => reuse, near-equivalence is a review trigger only); l.797-799 (safe intake creates a registry entry derived from and referencing the package; the package is not the entry); l.806-833 (section 28 report field NAMES incl. RESULTING_FEATURE_ID / FEATURE_VERSION / REGISTRY_ENTRY_REF "where applicable") (read earlier, extracted copy not committed) | FROZEN Composer/Tracker text as carried | report field names; exact match returns id, version, state; package is not an entry | type or derivation of REGISTRY_ENTRY_REF |
| D | Typed Annex V1.2 `13PE_pli3ZlFjjPdhHtWtLyyH2XdAv8XGA4FN0KGcIlA` "STAGE A FROZEN QUANT - TYPED SCHEMA ANNEX V1.2 - MATRIX V5 - 2026-09-23" (RE-READ in full). Status overlay: Owner-frozen Matrix-pinned adjunct, IMPLEMENTATION AUTHORITY = NO; retained "NON-GOVERNING" wording describes the predecessor state. Section I primitives (character offsets about 6422/6444 for ID128/VERSION_ID and 9928-10942 for REF/ENUM/tagged forms per the Manager's pointers); the manifest schema lists FEATURE_ID as ID128 and FEATURE_VERSION as VERSION_ID, both inside MANIFEST_HASH; STAGED_CANDIDATE carries EXPECTED_CANONICAL_TARGET_KEY as a REF; sections VI/XII | FROZEN adjunct for QUANT objects | ID128 = 16 raw bytes with display "may use lowercase canonical hex" (display only; authority encoding is raw bytes; hex "is display-only and never hashed as a substitute"); VERSION_ID = UINT32 length + UTF-8, maximum 128 bytes, no stated minimum; REF = u16 REF_TYPE (closed numeric code, unknown fails closed) + target id + target version + hash-present flag + optional 32-byte hash; "No second artifact/program registry is created" | any Registry-entry layout (the Annex lists QUANT objects only; b1), any numeric REF_TYPE code for a registry entry (D3), any text/journal-string form, any rule that the Annex REF IS the official Registry REF. It supports the field PRIMITIVES where an object it covers carries them |
| E | R7 `17s4MY6_7gPX4KmTqdDqLq4zkFEPYTYPi` s1-6 (SELECTED conditional design) and s7 (CANDIDATE): carried forward from the D-B/C package, not re-opened this revision | SELECTED (s1-6) | staging allocates/reserves no FEATURE_ID / FEATURE_VERSION / REGISTRY_ENTRY_REF and prospective values are non-authoritative (s2); current read authentication applies even to an exact replay (s2, per the Manager's adjudication); accepted history is immutable under later revocation/expiry (s3) | grammar, readback operation, authentication scheme |
| F | A01 `F2..F5.md`, `SHARED_v17.md` (carried forward) | CANDIDATE history unless an operative reference selects a row | R4 G3 (consumed with the canonical result reference on accept/reuse) and R5 (consumption derived from the same accepted generation) | not selected; used only as design input, never as authority |
| G | Replica code (facts read in this revision) | CODE FACT | `stage_a/identifiers.py:7,10` token pattern with `$` and `.match`; `tracker_component/lookup_adapter.py` gate; `tracker_identity/search.py:87-91` ALL_ERAS always incomplete; `tracker_identity/intake.py:58-65` `safe_intake_built_identity(target_store, candidate, era_boundary, search_policy, normalizer)` takes NO lookup result/token, so the replica binds no predecessor at commit; `tracker_identity/lifecycle.py` replica vocabulary {CURRENT; DEPRECATED, SUPERSEDED, RETIRED, REJECTED_INVALID, QUARANTINED}, which differs from list B | the replica is a stand-in, not the Registry |

**Adjudication findings (framing first).**
1. The sources settle behaviour, not wire form. No source defines a registry-entry reference, so any such form is a proposal, and the Annex cannot be cited as selecting one.
2. The Annex manifest carries `FEATURE_ID` inside `MANIFEST_HASH`. Any identifier that the Tracker "allocates" after the manifest is hashed cannot appear in that manifest. So official FEATURE_ID cannot be allocated after build without breaking manifest identity; section 2.2 states the consequence.
3. The replica uses text tokens (`feature_id`, `feature_version`) while the Annex uses ID128 / VERSION_ID. That is a representation gap, not an equivalence.
4. The replica lifecycle vocabulary (CURRENT, SUPERSEDED...) is not the Registry core list. Neither contains DISCARDED.

## 2. S1: identity and ownership (proposal)

### 2.1 Four reference classes, never equated
| Class | Meaning | Official consumption result? |
|---|---|---|
| `REGISTRY_ENTRY` | reference to an existing Tracker-issued Registry entry | YES (only official class) |
| `REPLICA_FEATURE_KEY` | `FeatureKey.key()` of the isolated replica | NO (labelled synthetic only) |
| `PROSPECTIVE_PLACEHOLDER` | `"PROPOSED:" + key` in a staged report | NEVER (R7 s2) |
| `SUPPLIED_OPAQUE` | any caller string, including a builder package id | NEVER |
A BUILD_OUTPUT_PACKAGE is none of these (C l.797-799; `build_output_check.FORBIDDEN_FIELDS`). Equality exists only within a class; cross-class comparison is a mismatch, never an inferred match.

### 2.2 FEATURE_ID: who issues (sole Tracker issuance preserved; Registry function inside that boundary)
Source-derived: manifest `FEATURE_ID` is ID128 and hash-covered (D). Staging allocates nothing (E s2).
Proposed (C1/C5 revised): the manifest's `FEATURE_ID` is a **Builder-proposed, non-authoritative value**. It becomes an official entry identity ONLY when the Tracker's acceptance act commits it. The Tracker issues by acceptance: the first accepted generation that carries (instrument, timeframe, FEATURE_ID, FEATURE_VERSION) establishes the entry; uniqueness is enforced by the existing namespace/version conflict (`VERSION_CONFLICT`), by the S2 exact read before creation (`CONFLICT` when the same id is held by a different subject), and by `SUBJECT_ALREADY_CLAIMED`. No allocation record, no counter and no reservation is written at staging, build or claim time, so there is no staging allocation or exposure. A new version of an existing feature carries the existing entry's FEATURE_ID found by S2 (C l.609-621).
Alternatives: (B) Tracker pre-issues an id before build through an allocation record: rejected, it needs a new journal kind and an exposure before acceptance (conflicts with E s2). (C) derive the id from the first-version subject key: rejected, a materially changed version would change the id, contradicting "version = changed content, same identity".
Consequence for the replica: `FeatureKey.feature_id` is a text token, not ID128. Replica mode labels it `REPLICA_FEATURE_KEY` and never accepts it in an official check.

### 2.3 FEATURE_VERSION and the identifier profile (proposed, distinct from the Annex)
The Annex primitive is VERSION_ID: 1..128 UTF-8 bytes (no minimum stated; the repository additionally refuses an empty value, `encoding.py:62`). The replica token is 1..64 characters. The **profile below is a proposal layered on the primitive, not Annex text**:
- Whole-token match only (`\A...\Z` / `fullmatch`), never `$`; ASCII only; first character alphanumeric; remaining `[A-Za-z0-9._-]`; length bounds below; the substring `..` refused in every identifier field (it is already refused by object-store namespace keys for the first three fields, `keys.py:_ns`); byte-exact, case-sensitive; no trimming, NFC, case folding or any silent normalization anywhere.
- Length: `FEATURE_VERSION` 1..128 bytes (the Annex ceiling); `instrument`, `timeframe`, replica `feature_id` stay 1..64 (compatibility). So 64 and 128 are different ceilings for different fields; 65 characters is refused for the 64-field and accepted for the version up to 128.
- FEATURE_ID wire value is ID128 (16 raw bytes). Hex is a display option only (lowercase), never the authority form and never hashed.

### 2.4 REGISTRY_ENTRY_REF (acyclic; full derivation in section 3)
Components (all fixed before any durable acceptance step):
`REF_SYMBOL = REGISTRY_ENTRY` (numeric code unassigned; D3 held), `target_id = FEATURE_ID` (ID128), `target_version = FEATURE_VERSION`, `binding_hash = SHA-256(canonical ENTRY_SUBJECT_PREIMAGE)` (section 3.1).
Mapping to an Annex REF is UNASSIGNED, not selected: the Annex `TARGET_HASH` is a hash of a target artifact, and no Registry entry layout exists (b1), so `binding_hash` is a Tracker-defined binding hash and is NOT claimed to equal an Annex TARGET_HASH.
Journal-string carrier (display/transport, not authority; a carrier is needed because journal bodies are JSON strings):
`REGISTRY_ENTRY|<feature_id lowercase hex 32>|<feature_version>|<binding_hash lowercase hex 64>`
Strict carrier parser: exactly four `|`-separated fields; prefix exact; hex lowercase fixed length; version passes section 2.3; any other form `RESULT_REF_MALFORMED`. Because `|` is outside the version alphabet, no field can contain the separator. Alternatives: JSON object with typed members (more typing, larger journal bodies); base32 (no benefit).
Equality: byte-equality of the validated carrier, within a class.

### 2.5 Distinguish AuthorityRef from the entry reference
| Object | Fields | What it identifies | Used for |
|---|---|---|---|
| `AuthorityRef` (existing replica) | `(namespace, seq, record_hash)` | one journal record at a position | **post-commit proof** that a particular accepted record exists |
| `REGISTRY_ENTRY_REF` (proposed) | `(REGISTRY_ENTRY, FEATURE_ID, FEATURE_VERSION, binding_hash)` | an entry (subject + generation facts) | **the result reference** carried by consumed and final records |
They are never interchangeable and neither contains the other's hash. This is what removes the cycle.

### 2.6 Ownership
| Item | Owner |
|---|---|
| issuance of the entry reference | the Tracker acceptance act (sole issuer); the Registry function is the entry-registration step inside that boundary; Composer/Builder/Gateway/staging issue nothing |
| validators and preimage function | Tracker contract helper (pure, no I/O) |
| lifecycle state of an entry | the Registry entry (A item 6), never inferred from claim/order/journal |
| implementation + qualification of an official reader | the Registry function owner; qualification is a Manager act; none exists today |

## 3. C3 redesigned: an acyclic reference, with ordering and recovery

### 3.1 Cycle, and the break
Cycle (revision 1): `consumed.identity_ref` needs `accepted.record_hash`; `accepted.body.claim_witness` embeds `consumed.record_hash`. Whole-body hashing means no equality-check change can resolve it.
Break: the **result reference is a pure function of immutable pre-commit facts and contains no journal record hash**. `ENTRY_SUBJECT_PREIMAGE` (canonical JSON, domain tag `R57-ENTRY-REF-V1`) =
`{subject_key (claim content-identity composite), instrument, timeframe, feature_id, feature_version, manifest_hash, graph_hash, program_hash, materialization_hash}`.
Excluded on purpose: `claim_witness`, any record hash, `safe_intake_report_hash`/report hash, attempt id and attempt time, certification and verification hashes (they stay in the accepted body; their retry-determinism is not established, see 3.5).
Consequence: the same inputs always yield the same reference, so a retry after any crash recomputes the identical text (idempotent) and no allocation record is needed.

### 3.2 Dependency order (acyclic) and owning CAS points
| Step | Durable effect | Store / linearization point | Contains | Depends on |
|---|---|---|---|---|
| P0 | none (pure) compute `entry_ref` | none | `ENTRY_SUBJECT_PREIMAGE`, `binding_hash` | admission facts, `rec` |
| D1 | `CLAIM_CONSUMED` | claims journal CAS (`ClaimService._commit` head CAS) | `identity_ref = entry_ref` | P0, claim BOUND, order verification |
| D2 | accepted materialization put | object store `put_if_absent` (content-addressed) | exact `rec` bytes | none |
| D3 | `CANONICAL_ACCEPTED` | namespace journal CAS (`j.append(basis, ...)`) pinned to one head | body incl. `claim_witness = claims#seq:hash(D1)` and `safe_intake_report_hash` of the STAGED report | D1, D2, P0 recomputed and equal to D1's ref |
| D4 | final REPORT_DISPOSITION with `result_ref` | report/disposition journal CAS | `result_ref = {entry_ref, proof = AuthorityRef(ns, seq, hash of D3), basis, class, read_class}` | D3 |
Hash dependencies are D1 <- P0; D3 <- D1; D4 <- D3. No arrow returns to an earlier record, so there is no cycle. Three journals exist (claims, namespace, dispositions); this design does NOT assume an atomic commit across them: each step is its own CAS and the recovery table (3.4) covers a crash between any two.

### 3.3 Staged report versus accepted hash; no staging allocation or exposure
The staged report keeps `RESULTING_FEATURE.REGISTRY_ENTRY_REF = "PROPOSED:" + key` (class PROSPECTIVE_PLACEHOLDER) and its `FINAL_REPORT_HASH` is what D3 embeds as `safe_intake_report_hash`. The report is NOT re-minted after acceptance. The official reference lives only in the D1 consumed record and the D4 disposition `result_ref`; a consumer assembling a section-28 view reads `REGISTRY_ENTRY_REF` from the disposition and records its source. The placeholder is never copied into `result_ref`. The entry reference text exists in no claim record before D1, no staged record, no report, no exposure to Gateway or consumers before D3 and D4 are durable. Whether a consumer may see the consumed record before D3 is refused by 3.6 (CONSUMED_UNACCEPTED).

### 3.4 Crash and race table (every durable step)
| Event | State left | Recovery (deterministic) |
|---|---|---|
| crash before D1 | nothing | retry recomputes P0 and proceeds |
| D1 commit unknown (`UnknownCommit`) | maybe consumed | read back claim by `claim_id`: `identity_ref == entry_ref` => landed, continue; absent => retry D1 with the same text; a different text => `RESULT_REF_CONFLICT` |
| crash after D1, before D2 | CONSUMED, no accepted | effective state `CONSUMED_UNACCEPTED` (3.6); retry recomputes the identical text, finds consumed, skips consume, completes D2/D3 (this is the pipeline's existing behaviour: consume only if BOUND, then witness check) |
| crash after D2, before D3 | object exists | idempotent put; retry D3 |
| D3 lost CAS (`HeadMismatch`) | none | existing loop: rebuild at the new head; if the version is now accepted with the same `manifest_hash` return the existing record (idempotent replay); a different manifest => `VERSION_CONFLICT` |
| D3 unknown commit | maybe accepted | existing `find_attempt` by position and exact body |
| crash after D3, before D4 | accepted, order has no final | disposition retry writes D4 whose `result_ref.proof` is the existing accepted AuthorityRef; duplicate D3 impossible (replay returns the same record) |
| D4 lost CAS / unknown | no/maybe final | read back by order; an existing final with an equal `result_ref` is idempotent; an unequal one `RESULT_REF_CONFLICT` |
| a competing `consume(claim, X)` before D1 (consume-first) | CONSUMED with X | if `X != entry_ref`, D3's witness check fails (`CLAIM_WITNESS_MISSING`) and the order cannot accept: a poisoning path. Today `consume` accepts any text (pinned by `test_r57_consume_reference_characterization.py`). Proposed: `consume` requires a typed `EntryRefIssuance` (preimage + carrier) and verifies `H(preimage) == binding_hash`, `preimage.subject_key == claim.subject_key` and the carrier class; a bare string is refused. Residual: a caller that holds claim-service authority and builds a valid issuance for a different manifest of the same subject can still consume first. That is an authority-holder behaviour, surfaced as `CONSUMED_REF_UNREACHABLE`, and needs a Manager act to resolve; it is not claimed closed |
| duplicate D3 for the same version | none | `VERSION_CONFLICT`/idempotent replay; at most one accepted generation per (namespace, version) |
| concurrent dispose with a different ref after D1 | none | `RESULT_REF_CONFLICT`, nothing written |
| grant revoked/expired between steps | | D1 re-verifies live authority (unchanged); D3/D4 and every later derived read do not re-verify live grant (E s3: accepted history is immutable) |

### 3.5 Unknowns stated honestly
- Retry-stability of `materialization_hash` across a crash is assumed from content addressing (the pipeline compares stored bytes and raises on mismatch) but was NOT proven here: INSUFFICIENT_EVIDENCE. If any input to the preimage were not retry-stable, a retry after D1 would fail closed (`CLAIM_WITNESS_MISSING`), not duplicate. Acceptance vector A-11 requires a restart test.
- Whether b1 (registry-entry layout) is needed: NOT needed for this design (the binding hash covers Tracker-held facts, not an entry layout). b1 IS needed before `binding_hash` could be redefined as an Annex TARGET_HASH, or before an official Registry reader returns entry content to bind against. It is a dependency of the official reader (section 4), not of acceptance.

### 3.6 Effective states (derived, one pinned basis; no new journal kind)
`effective_claim(claim_id)` returns exactly one of: `BOUND`, `RELEASED`, `CONSUMED_UNACCEPTED` (D1 present, no D3), `CONSUMED_ACCEPTED` (D1 and D3 consistent, D4 absent), `CONSUMED_BY_FINAL` (D4 consistent), `ACCEPTED_UNREFERENCED` (legacy, 7.2), `CONSUMED_REF_UNREACHABLE` (consumed text not equal to any reachable recomputation), plus `result_ref`, `class`, `derived_from_seq`. Consumers needing an accepted entry require `CONSUMED_ACCEPTED` or `CONSUMED_BY_FINAL` and re-verify the proof (3.2 D3 recomputation); `CONSUMED_UNACCEPTED` is never presented as an accepted entry.

## 4. S2: readback (proposal) with scope, currentness and fail-closed consumers

### 4.1 What is source-derived vs proposed
BEHAVIOUR (A items 2-3, 6-7) is source-derived. The request/response format, bounds and consumer checks are proposed. Authentication, proof encoding and audit custody are held (D-AUTH, D-ENV, D-AUD): only opaque slots are specified.

### 4.2 Scope and era completeness (replaces revision-1 mapping)
- `ABSENT_COMPLETE` is allowed ONLY when the answer states `lookup_complete = true`, `lookup_era_scope = ALL_ERAS` and `searched_scopes == required_scopes` of the governed search policy named by `search_policy_ref` (id, version, hash), covering current AND historical states (A item 2).
- Replica reality: `ALL_ERAS` always yields `ALL_ERAS_COVERAGE_INCOMPLETE`; the replica's best result is `ABSENT_IN_ERA_1` or `ABSENT_EXACT_STRUCTURAL_IN_ERA_1`, which map to `INCOMPLETE`, never `ABSENT_COMPLETE` (`lookup_adapter.py`).
- Required inputs for an official global-absence proof (held): the Registry's enumeration of all eras/scopes, the governed required-scope set, and a completeness statement bound to a basis. Without them the answer is `INCOMPLETE`.

### 4.3 Request (typed, closed; unknown/duplicate field refused `READ_REQUEST_MALFORMED`)
`request_id` (<=128 ASCII, the section-2.3 alphabet), `selector` = exactly one of `by_ref` (a `REGISTRY_ENTRY` carrier), `by_identity` (`feature_id` ID128 + `feature_version`), `by_content_identity` (the replica's PRE_ID subject: instrument, timeframe, candidate content); `scope` {`lookup_era_scope`, `required_scopes` (<=64 entries), `search_policy_ref`}; `basis` = `CURRENT` or `AT {epoch, seq, head_hash}`; optional `min_basis`; `reader_assertion` (opaque, forwarded). Every list/string/number has a stated bound; an over-bound request is refused before any lookup.

### 4.4 Response variants (exactly one; typed bounds; each variant carries `request_digest`, `selector_digest`, `scope_digest`)
| Variant | Required fields | Consumer check (fail closed) |
|---|---|---|
| `FOUND` | `entry_ref`, `governed_state` (exact string), `state_class`, `chain_evidence`, `basis`, `proof` slot, `read_class` | digests equal the request's; `entry_ref` parses; selector matches the entry (id+version or content key); basis not older than `min_basis`; `read_class` consistent with class (7.3) |
| `NEAR_MATCH` | candidates (<=32), differing dimensions, basis | review required, never reuse |
| `ABSENT_COMPLETE` | 4.2 completeness fields, basis, proof slot | every 4.2 condition re-checked by the consumer; anything missing => treat as `INCOMPLETE` |
| `INCOMPLETE` | reasons (<=16 codes), basis | never absence |
| `CONFLICT` | candidates (<=32) | stop |
| `STALE` | `required_basis`, `actual_basis` | stop |
| `UNAUTHORIZED` | none | stop (official path held) |
| `UNAVAILABLE` | `retryable` | stop; retry |
A response with two variants, none, an unknown variant, unknown field, wrong digest, or any over-bound list is refused by the client as malformed. Responses are bound to the request: a response whose request/selector/scope digest differs is `RESPONSE_BINDING_MISMATCH`.

### 4.5 Terminal evidence, DISCARDED, eligibility and consumption are four separate things
- `governed_state` is the Registry's exact state string, never remapped. `state_class` is computed by the CLIENT from the string and the two lists in section 1: `LISTED_REGISTRY_CORE`, `LISTED_REPLICA_ONLY` (replica vocabulary such as CURRENT, SUPERSEDED), or `UNLISTED` (for example DISCARDED, which core item 3 names but the core state list omits). This represents DISCARDED without voting it as a lifecycle state and without dropping it.
- Source-named terminal resolution (A item 3): REJECTED_INVALID, RETIRED, DISCARDED. `chain_evidence.terminal_by_source = true` only for these three names. No other state is declared terminal or live by this package.
- `UNLISTED` or any state whose class this package cannot determine => the consumer fails closed for eligibility and reports the identity as evidence only.
- **Eligibility** (may the found entry be reused/consumed as a result) is a separate decision from found/not-found. Source-derived: report the identity and state, create no duplicate, no resurrection. Proposed default (decision E1): reuse eligibility is refused for every state until a governed rule maps states to eligibility; the identity and state are still reported.
- **Consumption** is a claim consequence (section 8) and never inferred from S2.

### 4.6 Survivor chain cases
`chain_evidence` = ordered list of (entry_ref, state) from the queried entry to the terminal survivor. Cycle => `CONFLICT(CHAIN_CYCLE)`. A survivor id that does not resolve (orphan) => `INCOMPLETE(CHAIN_ORPHAN)`. Two survivors for one entry (ambiguous) => `CONFLICT`. Chain longer than 32 => `INCOMPLETE(CHAIN_TOO_LONG)`. An entry whose own state is QUARANTINED => `FOUND`, `state_class` per list, not eligible; clearing one quarantine reason is not eligibility (B). Lineage present anywhere in the chain is never `ABSENT_COMPLETE`.

### 4.7 Stale AT versus CURRENT, and predecessor revalidation at commit
- `AT` basis returns the historical answer and states its basis; it is never usable for a creation decision. `CURRENT` states the basis head; a consumer that will commit passes `min_basis` and the answer older than that is `STALE`.
- Revalidation at commit: the replica's `safe_intake_built_identity` accepts no lookup result or token (signature, `intake.py:58-65`), so no predecessor is bound at commit. Proposed: the commit carries `lookup_basis` and `search_policy_ref`; the Registry function refuses `PREDECESSOR_CHANGED` if the scoped head has moved since `lookup_basis`, and the consumer repeats the S2 read at the commit basis. Absent-claim tokens stay `TYPE1_REFERENCE_ONLY` and `authorizes_construction = False`.

### 4.8 S2-12 with actual scope data (concrete)
Entry A = (`EURUSD`, `H4`, feature_id X, version `v1`); entry B = (`XAUUSD`, `H4`, same X, `v1`). The replica keys and namespaces differ (`EURUSD/H4/X` vs `XAUUSD/H4/X`; `FeatureKey` docstring TR-15). A request for (`XAUUSD`,`H4`,X,`v1`) returns B; it must never return A. Whether the same ID128 may exist under two instruments is a Registry-wide uniqueness question: proposed answer (C1) the FEATURE_ID is unique per entry across scopes; the replica namespace partitions by scope and so cannot enforce that alone, so an official reader must supply the cross-scope check (hold condition).

## 5. Stage-by-stage claim handling (reconciles revision-1 sections 3.4 and 4.8)

Actual early duplicate path (read this revision): `quant_intake_adapter.py:462-465` computes `construction_gate(pkg.lookup_outcome)` and a duplicate adds `("DUPLICATE","EXACT_OR_NEAR_MATCH_EXISTS")`; `reserve_authority` (`:472`) is separate and later. In `pipeline.py:197-208` an inadmissible package returns `_reject(pkg, adm, "ADMISSIBILITY")` BEFORE `reserve_authority` (`:208`), so `claim_id` is `None`, nothing is released and no claim ever existed; `_reject` (`:120-138`, duplicate decision at `:129`) emits `REUSE_EXISTING` with `registry_ref=None`. Note `pkg.lookup_outcome` is caller-supplied. This path is distinct from `_register_baseline` (`:298-315`, after claim and certification, using a fresh in-ERA_1 `identity_lookup`) and from `_accept` (`:316-`, after both).

| Stage | Claim exists? | S2 variant not proceeding (INCOMPLETE/CONFLICT/STALE/UNAUTHORIZED/UNAVAILABLE) | S2 FOUND exact |
|---|---|---|---|
| E: early admission, before reserve | NO | no claim; report only (`REJECT_FAIL_CLOSED` or review); retry reserves later; nothing BOUND or RELEASED | `REUSE_EXISTING`; report carries the existing `entry_ref` (class REGISTRY_ENTRY, official only; replica => placeholder-free `REPLICA_FEATURE_KEY`); NO claim, NO consumption, NO Registry write |
| R: `_register_baseline`, claim BOUND | YES (BOUND) | `_reject` RELEASES the claim (`INTAKE_FAILED:*`), retry allowed (D-H) | fail closed as today (`BASELINE_LOOKUP_NO_CLAIM`), claim RELEASED; no second registry effect |
| A: `_accept` | YES, consumed at D1 | not applicable: acceptance does not re-run S2 except the commit-time revalidation (4.7); a failure there before D1 releases, after D1 leaves `CONSUMED_UNACCEPTED` (3.4) | n/a |
| Uncertain commit | per 3.4 | read back, never a second write | read back |
Rule: "claim stays BOUND" (revision-1 3.4) is true only while a stage keeps the claim live and retry is intended inside the same attempt; the stage table above governs. REUSE never writes a Registry entry or allocates an id.

## 6. Replay versus authorized current read (R7 s2)
- Two operations, never conflated: `get_recorded_result(op_id, request_digest)` returns the stored historical outcome; `read_entry_current(...)` is an authenticated current read.
- Even an exact replay requires CURRENT read authorization now. If authorization is gone the replay is refused `REPLAY_READ_UNAUTHORIZED` and returns no recorded content (access loss is honoured).
- Binding: replay requires the same `op_id` AND the same `request_digest`; same id with a different digest => `OP_ID_CONFLICT`; same digest under a different id is a new operation.
- A replay is labelled `HISTORICAL_REPLAY` with its original basis and is never presented as current, never satisfies a freshness check, and never counts as an authenticated read.
- Unknown outcome: a caller retries with the same `op_id`; the service returns the recorded result if durable, otherwise executes once (idempotent).
- Superseded report: the replica currently returns the CURRENT disposition for a retry of a superseded report (pinned by test 4 of the characterization file). Whether replay returns the recorded original, the current one, or both with a `superseded_by` pointer is held under D-F/G; this package does not decide it.
- D-ENV, D-AUTH, D-AUD remain held (section 10). D19/D22 effectiveness stays pending; no vote is taken or implied here.

## 7. Cutover, legacy and non-downgrade
### 7.1 Contract marker
Every final written after cutover carries `result_contract = "R57-RC1"`; ACCEPTED and REUSED finals carry `result_ref`; REJECTED, REVIEW and similar finals carry `result_ref = null` with `result_contract`. The writer refuses to emit an ACCEPTED/REUSED final without a valid `result_ref` (`RESULT_REF_REQUIRED`).
### 7.2 Legacy
A final is LEGACY only if it has neither `result_contract` nor `result_ref` AND its journal position precedes the cutover position recorded by the deployment (a platform input; held). Until a cutover position exists, an absent marker reads `LEGACY_OR_UNDECLARED`: both legacy and "new writer bug" fail closed identically for consumption (`RESULT_REF_UNRECORDED`) and are reported distinctly. No code derives a reference for them; nothing is rewritten.
### 7.3 Consistency and non-downgrade
A `result_ref` is valid only if class, carrier prefix, `read_class` and basis agree: `REGISTRY_ENTRY` with `REGISTRY_READ` (official, held) or `REPLICA_FEATURE_KEY` with `REPLICA_READ`; any mix => `RESULT_REF_INCONSISTENT`. A record with `result_contract` present but `result_ref` missing for ACCEPTED/REUSED is `RESULT_REF_MISSING_IN_CONTRACT_FINAL`, never legacy. A later record cannot replace a `REGISTRY_ENTRY` result with a `REPLICA_FEATURE_KEY` one (non-downgrade); terminal finals are not rewritten. `basis` must be at least the S2 `min_basis` for REUSED, or the D3 AuthorityRef for ACCEPTED.

## 8. Acceptance to consumption (against this contract)
1. **Pipeline path** (consume before accept): D1 consumes with the entry reference; D4's `result_ref` must equal D1's `identity_ref` (I1: one final per generation, one consumed per claim). `effective_claim` reads one pinned basis.
2. **Component-only path** (a final written while the claim is BOUND): the claim reads `CONSUMED_BY_FINAL` only after an idempotent `settle_consumption` appends the existing CLAIM_CONSUMED kind with the final's `result_ref`; no new journal kind. `consume` after a final must equal the final's reference (`RESULT_REF_CONFLICT` otherwise).
3. **REUSED**: at stage E there is no claim and nothing to consume (section 5). Consuming a BOUND claim on a REUSED final rests only on candidate text (R4 G3/R7 s7); it is held as decision E2 and not implemented. A pre-existing stranded BOUND claim after a REUSED final (release refused by `ORDER_TERMINAL_FINAL_DISPOSITION`) is documented, not fixed.
4. **Later revocation/expiry** never rewrites accepted history; it stops fresh work only. `settle_consumption` does not re-run live grant/expiry (E s3); D1 does (unchanged).
5. Terminal consequence versus fresh-work permission: consumed/accepted authorizes nothing new; a new attempt needs a new governed order. `authorizes` stays false for an accepted order.
6. Failed-intake release/retry (D-H) preserved: RELEASED standalone claim is not an order CLOSED.
7. Necessary contract change vs already working: working today = one-basis reads, consume-before-accept ordering, witness check, release refusal after final, replay of accepted. Changes = reference form, `EntryRefIssuance` validation on consume, `result_ref`/`result_contract` on dispositions, `effective_claim` states, S2 client.

## 9. Identifier controls (strict whole-token) and migration
Reproduction (CODER-run, read-only; section 12): the current check `^[A-Za-z0-9][A-Za-z0-9_.\-]{0,63}$` with `.match` accepts a 64-character token followed by one line feed and RETAINS the line feed in all four FeatureKey/Scope fields; `a..b` passes the token check but `head_key(namespace)` raises `BAD_NAMESPACE` for instrument, timeframe and feature_id (not for version). A line-feed instrument also yields a namespace containing a line feed that the store accepts.
Strict profile (proposal, section 2.3): `fullmatch`, ASCII, explicit length per field, `..` refused everywhere.
Controls (all PROPOSED): 64 chars pass for token fields; 64 + LF refused; 65 refused for token fields; 128-byte version passes; 129 refused; 128 bytes with a multibyte character (byte length >128) refused; empty refused; LF, CR, tab, space, NUL, `/`, `|`, trailing `.` handling per profile, `..`, leading `-` or `.`, non-ASCII, mixed case distinct (`v1` != `V1`), str subclass refused.
Migration (no silent normalization): the strict validator is introduced only for new writes and for a read-side audit. Existing journal names are never rewritten or stripped. A stored name that fails the strict profile is reported (`LEGACY_NONCONFORMING_IDENTIFIER`) and the entry is not treated as official; it is not trimmed. No known production data exists in the replica; the check is a report, not a repair.

## 10. D-ENV / D-AUTH / D-AUD (interfaces only; implementation hold)
| Held item | Exact input required | Hold |
|---|---|---|
| D-AUTH | principal identity scheme, read grant artifact, grant currentness proof at the read basis, trust anchor | no official `FOUND`/`UNAUTHORIZED` path; replica reader only |
| D-ENV | proof statement layout over (request digest, response digest, basis), signer and key reference, digest rule | `proof` opaque, responses `UNPROVEN` |
| D-AUD | audit record kind, home store, retention and custody for refused reads, conflicts, replay refusals | optional replica sink stays a test port |
| D-F/G | replay uniformity | held |
| b1 | registry-entry layout and hash coverage | needed before an official reader and before any Annex TARGET_HASH mapping |
| D3 | numeric REF_TYPE code for `REGISTRY_ENTRY` | carrier uses the symbol only |
None is adopted by implication.

## 11. Acceptance vectors (PROPOSED expected outcomes; none executed)
Identity (S1):
| ID | Input | Expected |
|---|---|---|
| S1-01 | FEATURE_ID of 16 raw bytes | accepted |
| S1-02 | 15 or 17 bytes, or a `str` | `BAD_FEATURE_ID` |
| S1-03 | carrier with uppercase hex, short/long hex, 3 or 5 fields, unknown prefix | `RESULT_REF_MALFORMED` |
| S1-04 | version with `|`, space, LF, non-ASCII, `..`, empty, 129 bytes | `BAD_FEATURE_VERSION` |
| S1-05 | version of 128 bytes ASCII | accepted |
| S1-06 | instrument/timeframe/replica id of 64 chars | accepted; 64 + LF refused; 65 refused |
| S1-07 | `a..b` as instrument, timeframe or feature_id | refused by the strict profile (and `BAD_NAMESPACE` at storage) |
| S1-08 | replica token used as official FEATURE_ID | refused |
| S1-09 | same id, different version / same id+version, different binding_hash | different references; same id+version with different binding_hash for one entry => `REGISTRY_ENTRY_CONFLICT` |
| S1-10 | `PROPOSED:` placeholder, package id, `REPLICA_FEATURE_KEY` in an official check | `RESULT_REF_CLASS_NOT_ACCEPTED` |
| S1-11 | cross-version: selector v1, found v2 | no match, no substitution |
| S1-12 | preimage with an added/removed/reordered field | different `binding_hash` |
| S1-13 | preimage containing a record hash or report hash | refused (excluded fields) |
Acyclicity and ordering (A):
| ID | Input | Expected |
|---|---|---|
| A-01 | compute reference twice from identical inputs | identical |
| A-02 | D1 then D3 then D4 | each hash depends only on earlier steps; verifier recomputation of D3 equals D1's text |
| A-03 | crash after D1 | `CONSUMED_UNACCEPTED`; retry completes with the same text |
| A-04 | `UnknownCommit` at D1 | read back by claim id; no second consume |
| A-05 | D3 `HeadMismatch` | rebuild; same manifest => replay of the existing accepted record; different manifest => `VERSION_CONFLICT` |
| A-06 | crash after D3 before D4 | D4 uses existing AuthorityRef; no second D3 |
| A-07 | consume-first with a different text | `CLAIM_WITNESS_MISSING`/`CONSUMED_REF_UNREACHABLE`; poisoning residual recorded |
| A-08 | bare string passed to consume | refused |
| A-09 | dispose with a ref differing from the consumed record | `RESULT_REF_CONFLICT` |
| A-10 | AuthorityRef presented where a result reference is required (or the reverse) | refused |
| A-11 | restart between steps with a rebuilt `rec` | identical preimage; otherwise fail closed with no duplicate |
| A-12 | legacy consumed text `instrument/timeframe/id/version` | class LEGACY_REPLICA, not official |
Readback (S2):
| ID | Input | Expected |
|---|---|---|
| S2-01 | exact selector, live entry | `FOUND`, no Registry write |
| S2-02 | terminal REJECTED_INVALID / RETIRED | `FOUND`, `terminal_by_source`, never absent, not eligible |
| S2-03 | state DISCARDED | `FOUND`, `state_class = UNLISTED`, fail-closed eligibility |
| S2-04 | ERA_1 absence only | `INCOMPLETE`, never `ABSENT_COMPLETE` |
| S2-05 | `ALL_ERAS` in the replica | `INCOMPLETE (ALL_ERAS_COVERAGE_INCOMPLETE)` |
| S2-06 | required_scopes not covered by searched_scopes | `INCOMPLETE` |
| S2-07 | `ABSENT_COMPLETE` missing any 4.2 field | consumer treats as `INCOMPLETE` |
| S2-08 | two entries for an exact selector | `CONFLICT` |
| S2-09 | survivor cycle / orphan / two survivors / too long | `CONFLICT` / `INCOMPLETE` / `CONFLICT` / `INCOMPLETE` |
| S2-10 | QUARANTINED entry | `FOUND`, not eligible |
| S2-11 | AT basis used for a creation decision | refused |
| S2-12 | EURUSD/H4/X/v1 vs XAUUSD/H4/X/v1 (4.8) | each selector returns only its own entry; cross-scope id reuse is a hold condition |
| S2-13 | response digest mismatching request/selector/scope | `RESPONSE_BINDING_MISMATCH` |
| S2-14 | over-bound list, two variants, unknown field | malformed |
| S2-15 | stale vs `min_basis` | `STALE` |
| S2-16 | commit after the scoped head moved | `PREDECESSOR_CHANGED` |
Stage handling and replay:
| ID | Input | Expected |
|---|---|---|
| ST-01 | early duplicate (stage E) | no claim, no release, report `REUSE_EXISTING` with the existing ref, no registry effect |
| ST-02 | S2 not proceeding at stage E | no claim; retry allowed |
| ST-03 | S2 not proceeding at stage R | claim RELEASED, retry allowed |
| ST-04 | failure after D1 | `CONSUMED_UNACCEPTED`, no release (consumed is not BOUND) |
| RP-01 | exact replay with current authorization | recorded result labelled `HISTORICAL_REPLAY` |
| RP-02 | exact replay after access loss | `REPLAY_READ_UNAUTHORIZED`, no content |
| RP-03 | same op_id, different digest | `OP_ID_CONFLICT` |
| RP-04 | replay presented as a current read | refused (label) |
Cutover and consistency:
| ID | Input | Expected |
|---|---|---|
| CT-01 | new ACCEPTED final without `result_ref` | writer refuses `RESULT_REF_REQUIRED` |
| CT-02 | final with marker but no ref | `RESULT_REF_MISSING_IN_CONTRACT_FINAL`, not legacy |
| CT-03 | final with neither marker nor ref, before cutover position | legacy, `RESULT_REF_UNRECORDED` |
| CT-04 | same, no cutover position known | `LEGACY_OR_UNDECLARED`, fail closed |
| CT-05 | class REGISTRY_ENTRY with read_class REPLICA_READ | `RESULT_REF_INCONSISTENT` |
| CT-06 | later record replaces official with replica class | refused (non-downgrade) |
| CT-07 | grant revoked/expired after the final | `settle_consumption` succeeds; `authorizes` stays false; history unchanged |
| CT-08 | concurrent consume vs settle, equal / different refs | one record / `RESULT_REF_CONFLICT` |
| CT-09 | REUSED final with a BOUND claim | held (E2); documented stranded behaviour |
| CT-10 | failed intake, then retry | released and retried as today |
C4 (replica) vectors are synthetic controls only: they exercise the validators with `REPLICA_FEATURE_KEY` and `REPLICA_READ` and can never satisfy an official check. They do not select replica mode as a decision.

## 12. Evidence for the reproduction claims (CODER_AUTHORED_EXECUTION, read-only, uncommitted)
| Claim | Method | Result |
|---|---|---|
| 64 chars + LF passes the token check and is retained | Python: `stage_a.identifiers._TOKEN.match("a"*64+"\n")`; `FeatureKey(Scope("a"*64+"\n","H4"),"f","v").key()` | match succeeded; key starts with the 64 chars and an embedded LF; `fullmatch` returns no match |
| `a..b` passes the token | `_TOKEN.match("a..b")` | matches |
| `..` refused at storage for first three fields only | `head_key(FeatureKey(...).namespace())` with `a..b` as instrument, timeframe, feature_id, then version | first three `BAD_NAMESPACE`; version as the fourth field is not part of the namespace and builds a key |
| a LF-bearing namespace is accepted by storage | `head_key("a"*64+"\n/H4/f")` | key built |
| replica ALL_ERAS never complete | read `tracker_identity/search.py:87-91` | `ALL_ERAS_COVERAGE_INCOMPLETE` appended |
| `safe_intake_built_identity` takes no lookup token | read `tracker_identity/intake.py:58-65` | no such parameter |
| cycle | read `pipeline.py:336-356`, `claims.py:322-333`, `journal_port.py:38-39`, `object_store_journal.py:86-88` | accepted body embeds consumed record hash; whole-body hashes |
INDEPENDENTLY_DERIVED is not claimed for any row.

## 13. One subsequent implementation batch (for Manager approval; NOT started)
Dependency order and exact paths (all in this repository):
1. `stage_a/registry_contract/` (new): `references.py` (classes, `ENTRY_SUBJECT_PREIMAGE`, binding hash, carrier parser, `AuthorityRef` distinct type), `identifiers_strict.py` (profile with whole-token controls), `readback.py` (request/response types, bounds, binding digests, state-class mapping, replica reader), `results.py` (`result_ref`, `result_contract`, consistency/non-downgrade validators).
2. `stage_a/identifiers.py`: switch to the strict whole-token check ONLY for new writes (no silent normalization of existing names); report-only audit for existing names.
3. `tracker_component/claims.py` (`consume` takes a typed `EntryRefIssuance`; `effective_claim`; `settle_consumption`), `tracker_component/lifecycle.py` (`dispose` `result_ref`/`result_contract` writer rules), `tracker_component/projection.py` only if projection exposes them.
4. `stage_a/tracker/pipeline.py` (`_accept` P0 recomputation and witness equality; stage E/R S2 client calls; `_reject` report ref), `stage_a/tracker/quant_intake_adapter.py` (gate input from S2, not caller-supplied outcome), `tracker_identity/intake.py` (commit-time `lookup_basis` revalidation).
5. Tests (new): `tests/trk_stage_a/test_r57_registry_references.py`, `..._registry_readback.py`, `..._registry_acyclic_order.py`, `..._registry_cutover.py`, `..._identifier_strict.py`; deliberate flips of `test_r57_consume_reference_characterization.py` (named). Guard-removal controls follow the corrected runner pattern, limited to new guards; crash and race tests follow the existing settle/accept precedents.
6. Evidence: fail-before on the reviewed head, one hosted CI at the final head, evidence classes labelled, no qualification claim, no whole-suite or sweep for the specification itself.
Held inside the batch: official `REGISTRY_READ`, authentication, proof, audit, any Registry connection, cross-scope id uniqueness enforcement.
Compatibility: additive optional keys (`result_ref`, `result_contract`); no new journal kind; no schema-version change; legacy records read unchanged and fail closed; staged placeholder retained.

## 14. Decisions (Owner/Manager only; recommended with traceable alternatives)
| ID | Decision | Recommended | Alternatives |
|---|---|---|---|
| C1 | FEATURE_ID issuance | Builder-proposed in the hashed manifest, issued by Tracker acceptance (2.2) | pre-issued allocation record (new kind, early exposure); derived from first subject key (breaks version identity) |
| C2 | identifier profile | strict ASCII whole-token profile of 2.3 (proposal on top of the Annex primitive) | accept any UTF-8 up to 128 bytes (needs a normalization rule no source gives) |
| C3 | entry reference | `(REGISTRY_ENTRY, FEATURE_ID, FEATURE_VERSION, binding_hash over the pre-commit preimage)`; AuthorityRef as separate proof | accepted-first ordering (consume after accept; weakens one-shot authority ordering); hash over entry content (needs b1) |
| C4 | replica mode | synthetic controls only, labelled classes, never official | forbid replica mode |
| C5 | cross-scope uniqueness of FEATURE_ID | unique per entry Registry-wide (official reader enforces) | unique per scope |
| C6 | empty VERSION_ID | keep the repository refusal | allow per the Annex's silence |
| E1 | state-to-eligibility mapping | refuse reuse for every state until a governed mapping exists | map a listed set now (needs an adopted rule) |
| E2 | claim handling on REUSED | hold; stage E has no claim | consume on REUSED (R4 G3 candidate) |
| E3 | DISCARDED representation | unlisted exact-string state, fail closed (4.5) | add it as a state (a lifecycle vote) |
| E4 | cutover position | platform-recorded position; until then `LEGACY_OR_UNDECLARED` | time-based cutover |
| H1 | D-AUTH, D-ENV, D-AUD, D-F/G, b1, D3 | hold; exact inputs in section 10 | none |
Not decided here: any principal, grant, key, signer, trust anchor, audit store or deployment; D-B/C runtime coupling; b1-b12; Health U1-U6; SALIX AI; Stage B.

## 15. Preserved gates
Step 1 `d4e845e24ccf8d8c7f648bb31a5f612b9c7ea19d`, PR408 and the base `118ebaa17c8c4cc427ffac356580d2ebc0997784` are untouched. D-H, D19/D22 (pending, no repeat vote), D15, the strict Branch A clock (no Branch B fallback), Health U1-U6, A07 OPEN, P12 UNSATISFIED, 100 qualifiers unawarded, QC34/Stage A HOLD, and D4/K3/first-case/per-row acceptance are unchanged separate Manager acts. R06 stays coder-reported. No merge, force push, governing Drive write, grant, source promotion, award or activation.
