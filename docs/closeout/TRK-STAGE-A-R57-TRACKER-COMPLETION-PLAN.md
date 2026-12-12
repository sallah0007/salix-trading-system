# TRK Stage A - R57 full-Tracker completion plan (ONE reconciled plan and ONE decision register)

STATUS      = CODER FINDING, not a SALIX decision. CODER FINDING != SALIX DECISION; NO_STEP_AUTO_AUTHORIZES_THE_NEXT = TRUE. Nothing here adopts a policy, appoints a principal/clock/provider/signer, issues an identity, awards a qualifier, clears a gate or promotes a source. Drive is read-only for the Coder; the Manager records any decision in Drive.
DERIVATION  = CODER_AUTHORED_READING of this repository's closeout documents and code at the head named in the return (no new source hunt; one named Health V3 check is carried held, section 2). Source text is cited by Drive ID and section, never copied. INDEPENDENTLY_DERIVED is claimed for nothing.
REUSES      = `TRK-STAGE-A-R57-REGISTRY-CONTRACT-CANDIDATE.md` (spec; new 2.2 and 5.5 hold the D-1 and D-4 proposals), `TRK-STAGE-A-R57-TRACKER-CLOSURE-MAP.md` (section 8 row inventory, section 9), `TRK-STAGE-A-R57-REMAINING-WORK-MAP.md` (b1-b12, B09, B12, SEGMENT A), `TRK-STAGE-A-R57-SOURCE-VERIFICATION.md` (s8 A1-A9, currentness correction), `TRK-STAGE-A-R57-D-B-C-SOURCE-TO-DESIGN-PACKAGE.md`, `docs/proposals/R54_DECISION_PACK.md` (R54P), `docs/proposals/D6_composer_s27_mapping.md` (D6P), `stage_a/schema/candidate_code_tables.py` (pinned by `tests/trk_stage_a/test_r56_candidate_code_tables_pin.py`).

## 0. Where the work stands (in words; no percentage)

The 62-row inventory (YES 21, PORTS_ONLY 3, CANDIDATE_ONLY 31, UNPOINTED 1, NONE 6; overlapping holds S 33, O 12, M 14, W 8) counts pointers and holds; the 86 vectors (38 executed new, 8 executed legacy, 20 PARTIAL, 20 HELD) count a test classification. They measure different things, overlap, and are **not** converted to one completion figure.

**Already verified at code scope (a repository test run, not a Manager acceptance and not a qualification):** the Tracker pipeline and its ports, Gateway/FW/ML ports, Health B0 envelope, Core, the Registry replica (R7 s1-6), and the isolated synthetic Registry Batch 1 substrate (candidate codecs, structural checkers and traces A/B/C, evidence store, refusing official interfaces). The Manager accepted Batch 1's two replay corrections at that scope (review of head `8ba4c993`); that is not whole-Registry acceptance, merge approval or Batch 2 authorization.

**Not established:** every governed instance (layouts, code tables, predicates, thresholds, providers, principals, clocks), the official atomic Registry effect, and every Manager/Codex assurance act. No further Stage A code is source-supported without choosing policy (REMAINING-WORK-MAP (a)); code is released decision by decision (section 5).

## 1. Settled; not re-asked

Step 1 accepted at `d4e845e24ccf8d8c7f648bb31a5f612b9c7ea19d`; PR408 and base `118ebaa1` untouched; D-A interpretation (i); D-E implemented; D-H recorded (RELEASED is not CLOSED; legitimate failed-intake retry preserved); "official Registry rules first"; D1 install point recorded (admission held); B05 Owner reservation; D9 code-side mapping; D12' reason-to-status rule; R7 s1-6 as the replica's conditional design; strict Branch A unqualified with **no** Branch B fallback; D19/D22 effectiveness pending, no repeat vote; Owner delegation 2A (this repository only; a merge is a code event). Registry specification revision 9 is a **non-authoritative technical candidate** accepted for isolated synthetic work; candidate acceptance is not governing adoption and not qualification.

## 2. Currentness (no silent substitution)

| Topic | Operative | Historical or superseded |
|---|---|---|
| Health extension | Master Health Stage A Extension **V3** `1paXK6vPORaZ4QtQo3Vv3f49h7w2oHVt1-McSC2g6Bkk` (its B0 envelope is the sole operative common envelope; s G makes NEWS_CONTEXT_HEALTH_PROFILE_HOME required before first FW/ML execution, no profile promoted; s A makes News/Context Health a separate home); `health/envelope.py` already follows V3 | Extension **V2** `1JIJFa4e8DQx2piugWiamzCo8DuPIrWKGJNGNdw1udjg` (history inside V3). V2 s13-s14 is cited only for two propositions read there: advanced blast radius is future Main Health work; thresholds, flap thresholds and critical-set lists are deferred to separately governed policy |
| Held check **V3-CHECK** | confirm that V3 carries those two propositions unchanged (one focused read of V3) | **Held, not blocking.** The two propositions touch D-13 (Health) only; they do not affect the Registry segment S-1 or the byte/code family S-3, so independent preparation proceeds without the read. The read is done before D-13 is put to decision |
| Health pointers | Matrix V5 register (ML Health V2, Connected Contract V0.38) | lower pointers in Master Health Core (A9); old text preserved |
| Batch 1 authorization | closure map section 9 and 6: isolated, non-authoritative candidate, authorized at the revision 8 decision | the earlier "not authorized / do not start" wording and the ask to "adopt revision 8 as the candidate basis" (reconciled in the closure map) |

## 3. Phases (finite; each names what it needs)

i. Batch 1 closure: Manager acceptance of the candidate substrate at its scope (the corrections are accepted; whole-Registry acceptance is separate).
ii. Official Registry effect: D-1 to D-5, then D-6 for coupling; engineering S-1/S-2 after a release; qualification external (E-1, E-3, E-5, E-7).
iii. Byte/code/grammar and admission policies: D-7, D-3, then D-8 to D-14 (Composer mapping, classification, lifecycle, relationship, ledger, Health).
iv. Services: D-15 (shadow/ML instances) and the durable services and scheduler/resolver, which are **engineering** once decided and **external** only where a provider must exist (E-2, E-3).
v. Qualification: provider, clock, principal, evidence (E-1 to E-8), kept separate from component completion.
vi. Manager/Codex closure: D4, K3, first-case, per-row acceptance, A07-1..4, P12, QC34 (M-1 to M-4), in their established order.
**Stage separation.** Phases i-vi are Stage A. Stage B (production shadow scheduling, qualified shadow rows, live provider connections, deployment, activation) is a separate authorization; A07/P12/qualifier awards are not Stage B. SALIX AI is separate from both.

## 4. Decision register D-1 to D-16 (the only register; one row per decision; summaries here, candidate text where stated)

| ID | Decision | Decider | Needed by | Candidate text |
|---|---|---|---|---|
| D-1 | I-ATOM-1: the atomic mechanism the specification assumes (**first**) | Manager (records); Owner/Platform for provider facts | S-1, S-2 | spec **2.2** (ownership matrix, linearization, traces); summary 4.1 |
| D-2 | Registry identity policy clauses (I-POL-1 content: C1, C2, C3, C5, C6, E1, E4, E5) | Owner, Spec | S-1 | 4.2 below |
| D-3 | Type, tag and REF assignments for the Registry objects | A02/Spec | S-1, S-3 | 4.3 below |
| D-4 | Ordered preimages for `lookup_binding_digest`, `pins_digest`, `reader_context_digest` | Spec | S-1 | spec **5.5** (reference corrected: these are `OPERATION_EVIDENCE_V1` fields, spec **5.2**; the reader digest is a 9.2 envelope field) |
| D-5 | Visibility-policy sufficiency | Spec | S-1 | 4.5 below |
| D-6 | G3/F5 consumed-consequence clause and result-reference class | Manager with the source owner | S-2 | 4.6 below |
| D-7 | b1+b2 byte layouts, code tables, grammar, pairing (ceilings unresolved) | Spec / A02 | S-3 | 4.7 below |
| D-8 | D6 Composer s27/s28 mapping | Composer + Spec; Manager (C25) | S-4 | REMAINING-WORK-MAP b3; `docs/proposals/D6_composer_s27_mapping.md` (confirm D6P; Q1; R1) |
| D-9 | Request-class selector (D8, TR-06) | Spec/Composer | S-4 | REMAINING-WORK-MAP b4 (S1: explicit closed three-value field; absent or unknown refuses) |
| D-10 | Lifecycle edges and DISCARDED (B11) | Registry function | S-4; D-2 (E1) | REMAINING-WORK-MAP b6 (E1: the Registry function supplies the edge list; DISCARDED stays an exact string, class UNLISTED, until then) |
| D-11 | Relationship reference (B09) | Spec; Health | S-4 | REMAINING-WORK-MAP "B09" (C1 `RelationshipRef(id, hash)`; H1) |
| D-12 | ADD-4 ledger (B12) | Spec; Registry/ADD-4 | S-4 | REMAINING-WORK-MAP "B12" (L1 append-only transition log, as-of-T by fold) |
| D-13 | Health: D17 home, D18 thresholds, B15/TR-08, B16 | Manager (D17); Health (D18, B15/TR-08) | S-5 | REMAINING-WORK-MAP b8; NEWS-CONTEXT-HEALTH-PROFILE-CANDIDATE (D17-O3 drafting direction; D18-O1; B16 deferred to Main Health); **V3-CHECK first** |
| D-14 | D15 extension; D16 value | Manager/Owner + Time | S-5 | REMAINING-WORK-MAP b11 (D15 none; D16 is a measurement, E-6) |
| D-15 | Shadow/ML instances and liveness (D10, B23, TR-14) | ML source owner; Platform; Owner | S-6 | REMAINING-WORK-MAP b9/b10/b12 and SOURCE-VERIFICATION A1-A3 (O2 governed instances; L-a no takeover) |
| D-16 | **Governing adoption** of the Registry specification as Registry policy (a later action; the candidate basis was already accepted at revision 8 and is not this row) | Manager | wiring to any runtime caller; any claim that the candidate is governing policy | adopt, amend or reject; **not** needed to build S-1 as an unwired candidate (section 5) |

### 4.1 D-1 summary and what the earlier draft got wrong
The earlier draft recommended "one conditional append that names the expected C, N and O heads". That fences nothing: naming or recording heads leaves the journals independently writable between the read and the append. The corrected candidate is spec 2.2: **one authority journal `RAJ` owns every authoritative mutable fact** (C is the natural host; N becomes a projection with a derived head; this is a change in concurrency domain, basis-vector semantics and the N writer path, not a record-location change), the single linearization point is the conditional append of the commit unit, the compare is head equality at the head the projection was pinned to plus provider-evaluated deadline, configuration generation and writer epoch, and every EXTERNAL fact (clock, anchor, signer, reader authorization, any scope outside `RAJ`) is named, not hidden. Alternatives: B (independent journals plus a multi-object conditional transaction; depends on a provider primitive no source supplies) or C (keep HELD). Specification choice here; building it (S-1) and qualifying it (E-1, E-3) are separate. Provider assumptions PA-1 to PA-5 are named in 2.2.

### 4.2 D-2: the clauses being decided (spec locations; each is a separate yes/amend/no)
| Item | Proposed clause (spec location) | Unresolved choice |
|---|---|---|
| I-POL-1 | the approved identity-policy **text** (spec 14, 16: not established; C1-C6 below are proposed content for it) | the policy owner supplies or approves the text |
| C1 | `feature_id` is a Builder-proposed `ID128` inside the hashed manifest; the effect issues it (spec 5.0) | Builder-proposed (as drafted) versus Registry-allocated at the effect (the latter changes identity derivation because `feature_id` is inside the manifest hash) |
| C2 | strict identifier profile: whole-token ASCII, tokens 1..64, version 1..128, `..` refused, nothing stripped or normalized; non-conforming existing names are `LEGACY_NONCONFORMING_IDENTIFIER` (spec 10; `TOKEN64` in spec 4) | adopt strict, or keep the legacy `.match` pattern |
| C3 | entry reference carrier `REGISTRY_ENTRY|<id hex32>|<version>|<binding hex64>`, display only; the byte form of `entry_ref` is the Annex REF assigned in D-3 (spec 5.0, 9.3) | carrier only (as drafted) versus an Annex REF struct |
| C5 | Registry-wide `feature_id` uniqueness, enforced as N2 by a Registry-wide index (spec 2.1, 5.0) | Registry-wide (enforceable with one `RAJ`) versus per-namespace |
| C6 | entry-version profile `[A-Za-z0-9][A-Za-z0-9._-]*`, 1..128 bytes, no `..`, empty refused (spec 4) | adopt, or a different version grammar |
| E1 | `reusable_states` defaults empty, so a FOUND exact is REVIEW_REQUIRED except the retained REJECTED_INVALID exception (spec 8) | empty (as drafted) versus a named set (needs D-10) |
| E4 | cutover: finals carry `result_contract = "R57-RC1"`; a final is legacy only before a platform-recorded cutover position (I-CUT-1), otherwise `LEGACY_OR_UNDECLARED`, fail closed (spec 10) | the position is **external** (E-2); the fail-closed default is the only part decidable now |
| E5 | `UNPROVEN` replica results exist for synthetic controls only (spec 9) | confirm scope |

### 4.3 D-3: proposed assignments (ALL UNADOPTED candidates; the codec uses them today)
Candidate values in `stage_a/tracker/registry_candidate_synthetic/objects.py` and spec 9.7. Approving D-3 means assigning these (or other) values under a schema version.
| Family | Candidate assignment |
|---|---|
| domain strings (`BYTE_STRING`, first field) | each prefixed `SALIX_R57_`: `ENTRY_PREIMAGE_V1`, `OPERATION_BINDING_V1`, `OPERATION_EVIDENCE_V1`, `S2_CONTENT_REQUEST_V1`, `S2_VISIBILITY_V1`, `S2_RESULT`, `S2_DELIVERY_V1`, `S2_DELIVERY_DIGEST`, `S2_ORIGIN_ATTEST_V1`, `S2_COMPANION_V1`, `S2_EVIDENCE_V1`; plus (D-4) `LOOKUP_BINDING_V1`, `PINS_V1`, `READER_CONTEXT_V1`; each object also carries `UINT16 1` (version binding) |
| S2 variant tag (`UINT8`) | 1 FOUND, 2 NEAR_MATCH, 3 ABSENT_COMPLETE, 4 INCOMPLETE, 5 CONFLICT, 6 STALE, 7 UNAUTHORIZED, 8 UNAVAILABLE (0 reserved/invalid) |
| `visibility_class` | 0 NONE_DETERMINED (tags 7, 8 only), 1 FULL_REGISTRY, 2 RESTRICTED_SCOPES |
| `selector_kind` | 1 by_ref, 2 by_identity, 3 by_content_identity |
| `basis_mode` / `lookup_era_scope` | basis_mode 1 CURRENT, 2 AT; era 1 ERA_1_ONLY, 2 ALL_ERAS |
| `delivery_mode`; `read_class` | delivery 1 CURRENT, 2 REPLAY; read_class 1 authoritative-current, 2 synthetic replica, 3 historical |
| `operation_type` | not numeric: closed `BYTE_STRING` tokens `ACCEPT_NEW`, `REUSE_EXISTING`, `REJECT_INTAKE` |
| presence and flags | `UINT8` 0 or 1 (`has_origin`, `BASIS_SLOT.present`, optional fields) |
| Annex REF for `ENTRY_REF` and `AuthorityRef` | **unassigned**: no Annex family names a registry-entry or authority reference; the 30 REF types of `candidate_code_tables.py` (D-7) do not include them. A02/Spec must name the families before a REF code exists; the candidate keeps `ENTRY_REF` as an opaque `BYTE_STRING` 1..512 |
Regeneration consequence: assigning different values regenerates the Registry golden bytes once (independent writer `tools/r57_registry_golden.py`) and the vector manifest is unchanged unless a vector's evidence changes.

### 4.4 D-4
Spec 5.5 gives the three ordered typed preimages (domain, `UINT16` version, field order, optional framing, version binding) and states what each does not decide (the pins' values are I-ENV-1; the reader digest is not an authentication). The reference is corrected: `lookup_binding_digest` and `pins_digest` are `OPERATION_EVIDENCE_V1` fields (spec 5.2), not `OPERATION_BINDING_V1` (5.1) fields; `reader_context_digest` is a delivery-envelope field (9.2 iv). Acceptance: a Trace B recomputation of `lookup_binding_digest` from the frozen `CCRB` and result bytes; `pins_complete` recomputed; no code exists yet (it follows adoption).

### 4.5 D-5: visibility policy, three separate things
(a) **Pinned policy identity**: `VISIBILITY_V1.visibility_policy` is a `POLICY_REF {id, version, hash}` that names which governed visibility policy the responder applied. (b) **Coverage rule** (what the visible scopes must cover): for class 2, every scope the query requires lies inside `visible_scopes`; for class 1 no scope restriction; class 0 only for tags 7 and 8. This is **already enforced** and is only a necessary condition. (c) **Current authorization**: the reader's authorization at decision time, carried as `reader_context_digest` (5.5) and verified by I-AUTH-1; it is not derivable from the visibility bytes and is never inferred from them. Proposed sufficiency rule: the consumer supplies the visibility policy it expects (a `POLICY_REF`); a delivery is sufficient only if its `visibility_policy` equals the expected one **and** the coverage rule holds; (c) stays a separate held input. Unresolved choice: whether sufficiency is exactly this (policy equality plus coverage), or the policy defines a richer relation that Spec must state. On approval the named HOLD `visibility_policy_sufficiency_beyond_scope_coverage` is removed only together with a test of the stated relation.

### 4.6 D-6: the clause and what is unresolved
Clauses in the source set (cited, not copied): R4 G3 (A01 F4.md l.34, candidate history, selected by reference through R7 s3): an ACCEPTED or REUSED outcome marks the claim CONSUMED with the exact canonical result reference; R5 (F5.md last paragraph, "not independently rechecked"): consumption, release and abandonment are deterministic effects derived by the commit service, and if storage cannot commit them together, materialised views derive terminal status from the same accepted generation and never authorise from a stale view. Proposed wording for adoption: "the consumed consequence of an ACCEPT or REUSE final is recorded in the same conditional append that records the final and carries the final's `result_ref`; a reader derives effective claim state from one pinned basis (`effective_claim`, D-B/D-C package s3)." With D-1 candidate A this is one append; without it the legacy `settle_consumption` reconcile applies (package s3). **Unresolved:** D-S1 (which reference class counts as the canonical result reference: REPLICA_FEATURE_KEY or REGISTRY_ENTRY_REF; package s2, s7), D-S2 (existing-entry readback port and layout), and the legacy `ACCEPTED_UNREFERENCED` rule (package s6). Acceptance: the tests of package s3-s7 plus a SPENT versus ACCEPTED settlement and consumer audit (closure map section 9) before any relabel.

### 4.7 D-7 worksheet (b1 then b2, one family, so every candidate hash regenerates once)
**Order of decision.** (1) b1 object encoding approach, (2) the per-object worksheets, (3) b2 numbering, (4) b2 grammar, pairing and ceilings.
| Step | Candidate (existing proposal) | Unresolved |
|---|---|---|
| b1 approach | O1-A (REMAINING-WORK-MAP b1): each non-quant object is a **fixed-order struct** of Annex Sec I primitives (SHA-256 raw 32 bytes; INT64 ns timestamps; ID128; VERSION_ID; REF; ENUM `UINT16`; LIST `UINT32`) with a `UINT8` presence flag per optional field; hash = SHA-256 of the canonical struct. Alternatives: O1 (R54P s2 TLV envelope), O2 (source-supplied layouts; none found) | Spec chooses; adoption is per object |
| b1 objects and their names today | Observation: nine fact names `instrument, timeframe, bar_identity, broker_time, utc_time, broker_utc_rule, source_provider, raw_source_version, schema_version` (`OBS_FACTS_CANDIDATE`); FINAL_RESOLUTION identity: `consumer_id, manifest_or_dataset_binding_id, scope, window_fence_id`; TrackerSnapshotManifest: seven held field instances (R54P s2); PACKAGE/H1: 19 required fields in `gateway/h1_record.TypedH1`; Event/EventContext, registry entry and status record per R54P s2 | field **types**, order, optionality, hash coverage for each (the typed worksheet the Spec function fills: name, Annex primitive, required/optional) |
| b2 numbering N1 | declaration order of the Annex lists from 1, 0 reserved and refused, append-only. The full candidate table is **`stage_a/schema/candidate_code_tables.py`** (15 enums, 46 symbols, 30 REF types, pinned by SHA-256 `b9a09c913b7d480b948937ad7c3c6c0f5c7a5e8769e74d37f50498e264ff0cb5` in `test_r56_candidate_code_tables_pin.py`). Examples: `PROGRAM_CAPABILITY_CLASS` 1 SCALAR_RECURRENCE .. 5 SCALAR_CLOSED_FORM_RATIO; `COMPONENT_TYPE` 1 BINARY64_SCALAR, 2 FIXED_VECTOR_BINARY64, 3 FIXED_MATRIX_BINARY64; `REF_TYPE` 1 PROGRAM_REF .. 30 ABSENCE_HANDLING_RULE_REF. Enums whose members no source lists (opcodes, DATA_VINTAGE_MODE beyond three, reason codes) are **absent, not invented** | opcode codes and the unlisted enum members; alternative N2 (a separately governed code registry) |
| b2 grammar O3 | node-list canonical encoding (the manifest `nodes` order, topologically sorted, operands by node id, `select` lazy by reachability); O2 branch-skip postfix only if a flat byte program is required | confirm O3, or state that a flat program is required |
| b2 pairing P1 | SCALAR rank 0 no dimensions; FIXED_VECTOR rank 1, one dimension; FIXED_MATRIX rank 2, two dimensions; anything else refuses | needs confirmation |
| b2 ceilings | seven names (`MAX_OPCODE_COUNT_PER_PROGRAM, MAX_BRANCH_COUNT, MAX_VECTOR_LENGTH, MAX_MATRIX_ROWS, MAX_MATRIX_COLS, MAX_STATE_ELEMENTS, MAX_REDUCTION_LENGTH`) bound to a governed `RESOURCE_CEILING_REF` instance | **the values are unresolved and unsourced; no value is proposed**; `MAX_NODES/MAX_WINDOW` stay labelled UNGOVERNED defaults |
| other b2 | multi-branch CASE tie rule, MAX_STATE_ELEMENTS counting, K3 invocation and first-case instance (Manager acts, M-1) | Spec; Manager |
**Regeneration consequence.** Adopting b1 and b2 together regenerates every candidate hash once (JSON candidate codecs replaced behind their encode/decode interfaces); the Registry golden bytes regenerate once if D-3 assigns different values. Acceptance: round-trip and canonical-bytes tests per object; presence-flag and unknown-enum refusal; hash-order tests against the Annex orders; opcode-set equality negatives; ceiling-exceeded refusals; independent oracle re-derivation by Codex (D4).

### 4.8 External inputs and Manager/Codex acts (named once; cited above by id)
**External (code cannot manufacture them):** E-1 a qualified atomic provider meeting PA-1..PA-5 (I-ATOM-1); E-2 durable stores, anchors and indexes (I-IDX-1, I-AUD-1, I-REG-1, I-RES-1, I-CUT-1, I-ENV-1) and the cutover position; E-3 provider, restore, split-brain and durability qualification (B18-B21, D5, TR-11); E-4 principals, grants, trust-anchor appointment and install admission (D1, D2, B22, TR-02, TR-07); E-5 proof and attestation validators and signers (I-PROOF-1, I-AUTH-1); E-6 measured SETTLEMENT_DELAY and certified lag (D16); E-7 trusted clock and host qualification (I-CLK-1); E-8 Drive Activity coverage evidence and custodian receipt (A07-3). **Manager/Codex acts:** M-1 D4 independent re-derivation, K3 and first-case instances; M-2 per-row acceptance and the B17/B24/D7/TR-05/TR-09 records; M-3 A07-1, A07-2, A07-4 (QC34 ALERT HOLD); M-4 P12 and the 100 qualifiers (unawarded).

## 5. Next segment: ONE prerequisite matrix (largest coherent next implementation segment)

**S-1 = Registry Batch 2: the official conditional effect (`COMMIT_NEW`/`COMMIT_REUSE`, R0 and P1-P9) over the chosen mechanism, built unwired as an isolated candidate over a reference/test adapter.** Not started; it is held until the Manager releases the Batch 2 hold.
| Prerequisite | Kind | Needed to **build** S-1 | Needed to claim **qualified authority** | State |
|---|---|---|---|---|
| D-1 mechanism chosen (candidate A or B or C) | decision | yes | yes | proposed (spec 2.2) |
| D-2 identity policy clauses (at least C1, C2, C5, C6, E1) | decision | yes | yes | proposed (4.2) |
| D-3 assignments (or a Manager statement that the candidate values stay) | decision | yes (values must be fixed) | yes | proposed (4.3) |
| D-4 preimages | decision | yes | yes | proposed (spec 5.5) |
| D-5 visibility sufficiency | decision | yes (or the HOLD stays and the effect treats it as held) | yes | proposed (4.5) |
| Explicit **release of the Batch 2 hold** (engineering authorization, unwired, candidate scope) | Manager act | yes | n/a | not given |
| `RAJ` reference adapter (in-repository, tests only), commit unit, projection and the N-to-projection change, effect code, vector re-classification by evidence | **engineering** | this is the work | n/a | after release |
| D-16 governing adoption | decision | **no** (an unwired candidate does not need it) | yes, before any runtime caller or any claim of governing behaviour | later |
| E-1 qualified atomic provider (PA-1..PA-5) | external | no | yes | none exists |
| E-3 restore/split-brain/durability qualification | external | no | yes | none |
| E-5 proof and attestation validators and signers (I-PROOF-1, I-AUTH-1) | external | no: the validators keep refusing | yes | none; inputs stay held |
| E-7 trusted clock (I-CLK-1; strict Branch A, no Branch B fallback) | external | no: P5 time part refuses | yes | none |
| Final acceptance (M-2 per-row, M-1 D4 independent re-derivation) | Manager/Codex | no | yes | later |

**What S-1 can and cannot say after it is built:** the effect, its predicates and refusals are implemented and tested against a test adapter and the 20 HELD and 20 PARTIAL vectors are re-classified **only** where a test exercises the real effect; every authority input still refuses until its E input exists, so nothing is qualified or authoritative. Engineering tasks are not external blockers: only the rows marked external are.
**Other segments and what they need.** S-2 (D-B/D-C coupling and the SPENT audit): S-1's mechanism, D-6 and a SPENT versus ACCEPTED settlement. S-3 (byte/code/grammar landing): D-7 and D-3 (and D-16 where the objects become governing); engineering after release; D4 re-derivation by Codex. S-4 (Composer, classification, lifecycle, relationship, ledger): D-8 to D-12. S-5 (Health profile, thresholds): D-13 (after V3-CHECK) and D-14. S-6 (shadow/ML instances): D-15 and E-2/E-3. None is started.

**Recommended decision request.** One review of D-1 to D-5 (the Registry set that releases S-1) with D-7 and D-3 decided in the same session (they release S-3 and fix S-1's values); D-16 is a separate, later action. Releasing S-1 additionally needs the explicit engineering authorization above.

## 6. What remains after the next batch (kept separate)

Services and Composer/lifecycle/Health work (S-4 to S-6; the scheduler/resolver, durable stores and `reusable_states` follow D-2/D-10 and are engineering once decided, with providers external); qualification (E-1 to E-8: atomic provider, durable stores and anchors, restore/split-brain, principals and grants, proof validators and signers, measured settlement delay, clock/host, Drive Activity evidence); Manager/Codex closure (M-1 D4, K3, first-case; M-2 per-row acceptance and B17/B24/D7/TR-05/TR-09 records; M-3 A07-1, A07-2, A07-4 with QC34 ALERT HOLD; M-4 P12 and the 100 qualifiers, unawarded). Stage B and SALIX AI are outside this plan.
