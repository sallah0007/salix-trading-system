# R69 S-3a consolidated byte table: the one bounded landing proposal (non-operative)

STATUS = CODER FINDING != SALIX DECISION; NO_STEP_AUTO_AUTHORIZES_THE_NEXT = TRUE. Every clause is a PROPOSAL. Nothing is adopted, no code is assigned, no ceiling value, vocabulary, hash coverage or producer is invented, and no stage_a byte landing is released by this document. It answers the three MEDIUM findings of the Manager's R68 review (H2 completeness, Event/Daily exactness and hash/record distinction, scalar ceiling prerequisites) and the assigned completeness audit of every object in S-3a.

> **R70 CORRECTIONS (Manager R69-M1, R69-M2; history below preserved).** (1) REF-typed fields: the Annex already specifies the structured REF (type, target id, target version, hash presence and hash) and `stage_a/schema/candidate_code_tables.py` already holds REF families (SOURCE_OR_CAUSAL_POLICY_REF, HEALTH_RESOLUTION_REF, TEMPORAL_CONTRACT_REF, REASON_REF and others). The statements below that REF-typed fields become opaque bytes pending families are WRONG for those families: the R70 candidate keeps the structured encoding per field and uses a labelled candidate opaque field only where no family exists (per-field map in the [R70 candidate build](TRK-STAGE-A-R70-CANDIDATE-BUILD.md)). (2) Ceilings: the Annex requires all seven ceilings to be bound and rejects unspecified or default ceilings; it does not establish that an explicitly supplied zero is forbidden. The "absent, zero or defaulted ... refused" sentence in section 4 is corrected to: absent or defaulted refuses; an explicit zero is a bound (any positive-only rule would be a provisional candidate constraint needing a Spec decision, not an Annex fact); the "waive" alternative of D-S3A-25 cannot be implemented under the current Annex. (3) Section 6 "none blocks encoding" is narrowed: mandatory closed-vocabulary fields refuse when their set is absent; the candidate was built and tested with explicit synthetic fixtures, which are not usable governed inputs. (4) R71 (profile V2): the candidate now follows this table where it is explicit: COVERAGE_BASIS has ONE presence byte for the applicability group, scope_kind and TAGGED_VALUE value_kind are UINT8, VOC values are TOKEN64, and snapshot instrument_id/timeframe_or_event_class are TOKEN64 (D-S3A-01). The ordering sentence in section 2 ("ascending raw bytes of the canonical element encoding") and the explicit "ascending by timeframe bytes" / "by node id raw bytes" rows are not the same rule for variable-length text: the candidate orders KEYED lists by raw key bytes and unique by key, and orders other "ascending" lists by the whole element encoding (length prefix first); this is stated in candidate choice R70-04 and is a Spec question for adoption.

S-3A-SCOPE-ID = R69-S3A-V1. This marker names the scope below. The R68 specification section 1 and 4, the R68 Manager-records segment table, the per-part data and the register summary refer to this scope; where they differ from this document, this document governs for S-3a and the earlier text is preserved as history.

DERIVATION_CLASS = CODER_AUTHORED_READING. EXACT_INPUTS: Connected Contract V0.38 `1neiQsQ9AG-QKdyMgOqJxXE026D0uY___yhfGaTlIJ8Y` ("STAGE A FROZEN - 02 - CONNECTED CONTRACT V0.38 - MATRIX V4", re-opened read-only 14 Dec 2026: H1 and H2 field lists, conditional rules, COVERAGE_BASIS definition); Typed Annex V1.2 `13PE_pli3ZlFjjPdhHtWtLyyH2XdAv8XGA4FN0KGcIlA` and News Hub V2 `1GSaxvVSkRmJDOgr7SqbPO2vHmuWEASVHzmn6Nuc5Ehw` (read-only, R68); the completion plan 4.7 worksheet (inherited, audited here); repository: `stage_a/gateway/v038.py`, `gateway/contracts.py`, `gateway/context_delivery.py`, `context/news_hub_v2.py`, `core/tracker_core.py`, `tracker/registry_semantics.py`, `composer/expression/`. Not re-opened: Parent V1.2, Master Health V3, Matrix V5 (inherited evidence). Limits: the Annex carries IMPLEMENTATION AUTHORITY = NO and forbids unspecified or default ceilings; News Hub V2 carries READY_TO_CODE NO in its header; a recorded governing byte source does not grant implementation authority. Whether to release S-3a for building is the Manager's act. REPRODUCIBLE_BY_MANAGER = YES. INDEPENDENTLY_DERIVED is claimed for nothing; D4 and Parent s3 independence remain the Manager's.

## 0. Findings of this audit (found by comparing the worksheet with the contract and the code)
| ID | Finding | Disposition |
|---|---|---|
| R69-A1 | The plan 4.7 b1-4 H1 table omits source-listed fields: `COVERAGE_BASIS`, `REVOCATION_WATERMARK_REF`/`REVOCATION_WATERMARK_OBSERVED_AT`, `MANIFEST_OR_DATASET_BINDING_ID` (the code reads it in `h1_record.py`), `CONSUMER_STAGE`, `STAGE_ADVANCE_EVENT_REF`, `RESEARCH_FAMILY_REFERENCE`, `FAMILY_LEDGER_STATE_REF` (the last four are in Contract V0.38 H1 CONDITIONAL and in no stage_a module). | Added to the H1 table 3.4. The four last fields have no consumer in the repository; they are carried as opaque optional fields (decision D-S3A-08). |
| R69-A2 | My R68 recommendation C-H1-2 treated `PACKAGE_HASH` and `FINAL_PACKAGE_HASH` as hashes over the other H1 fields. The Contract calls them "PACKAGE_HASH / content hash" and the final package hash; the code docstring says their coverage is unsourced (D13). They are hashes of the bound package, not of the H1 record. | R68 C-H1-2 is WITHDRAWN. In S-3a they are caller-supplied `HASH256` values; the codec checks length only and computes neither. Their coverage stays an external Spec input (D-S3A-05). |
| R69-A3 | R68 section 4 omitted the scalar ceiling counting rules from S-3a's prerequisites; the Manager-records segment table already required `ceilings.py` to change. | Corrected in section 4 and the decision list (D-S3A-23..26). |
| R69-A4 | The R68 H2 "slash item" resolutions R-S1/R-S2 concern DAILY fields only. H2 `CONTEXT_PACKAGE_ID / HASH` and `CONTEXT_OMISSIONS / REASON_CODES` were unresolved while R68 section 1 said H2 was in S-3a. | Resolved here as separate recommendations R-H2-1, R-H2-2 with alternatives (3.5). The producer of those values does not exist in the repository, so the codec can encode them while the binding path keeps refusing (section 6). |
| R69-A5 | The repository models source "A / B" items as "either name" (`news_hub_v2.EVENT_REQUIRED`), including `REVISION_ID / REVISION_SEQ`; R68 R-E6 recommended two required fields. | Kept as a visible choice D-S3A-14 with the resolver consequence stated. |
| R69-A6 | The resolver reads a `PRIOR_COVERAGE_ISSUED_AT` key from the daily record (`news_hub_v2.py`); no source field list names it. | S-3a Daily does not carry it; the issue time must come from the referenced prior object at the contextual layer (V-D2); landing changes the resolver input. |
| R69-A7 | H1 code (`check_h1_h2_agree`) also compares `OPTIONAL_DEGRADED_POLICY_REF` and `PRIOR_COVERAGE_OBJECT_REF` on H1. The Contract lists `PRIOR_COVERAGE_OBJECT_REF` on H2 only. | Decision D-S3A-07: H1 excludes it in S-3a. |

## 1. S-3a scope (one definition)
IN: Observation facts, FINAL_RESOLUTION identity, TrackerSnapshotManifest, H1 CONSUMER_BINDING (all source-listed required and conditional fields), H2 EVENT_CONTEXT_DELIVERY_BINDING (all source-listed fields), EVENT_RECORD, DAILY_EVENT_STATE_RECORD, the shared COVERAGE_BASIS structure, and the stateless scalar program (opcodes 1-15; INPUT and CONSTANT nodes; one scalar output).
OUT (refused by the codec): vector and matrix nodes, FIXED_SUM, FIXED_DOT, STATE_READ, state outputs, windowed constructs, a separate CASE operator, NEUTRAL_GOVERNED_PACKAGE (class refused until governed), REF-family codes for ENTRY_REF/AuthorityRef (opaque bytes only), any vocabulary value not in a supplied closed set.
Capability consequence: a stateless, window-free scalar program cannot be a SCALAR_RECURRENCE, ELEMENTWISE_FIXED_SHAPE_RECURRENCE, BOUNDED_REDUCTION or BOUNDED_STATE_TABLE program (each needs state or a reduction construct). S-3a can declare only SCALAR_CLOSED_FORM_RATIO; a program structurally beyond it fails PROFILE_ONLY certification (Annex V1.1 rule 4). Whether that class label suits every stateless scalar program is a certification question (D-S3A-26).

## 2. Conventions: record bytes, hash preimage, digest, validation layers
- **Primitives** as Annex section I (ID128 16 bytes; VERSION_ID UINT32 length plus UTF-8 1..128; TIMESTAMP_UTC INT64 ns; ENUM UINT16; BINARY64_BITS 8 bytes finite; BYTE_STRING UINT32 length plus bytes; LIST UINT32 count; optional = presence byte 0x00/0x01 then value). TOKEN64 = bytes matching `[A-Za-z0-9][A-Za-z0-9._-]{0,63}`.
- **Record bytes** = the fields in the table order, each encoded as its primitive; optional fields carry a presence byte; a self-hash field, where an object has one, is the LAST field.
- **Hash preimage** = `BYTE_STRING(domain)` followed by the record bytes of every field EXCEPT the self-hash field (same order). Objects with a self-hash (EVENT_RECORD, DAILY_EVENT_STATE_RECORD): the stored hash is the final record field; decoding recomputes the preimage hash and compares the 32 bytes with `bytes ==`; a mismatch refuses. Objects without a self-hash (all others): no hash is stored in the record; the identity digest is `SHA-256(BYTE_STRING(domain) || record bytes)`, derived on demand.
- **Validation layers:** L0 codec-local (one field: type, bounds, enum or vocabulary membership, presence byte, finite float, list order and duplicates, exact round trip); L1 same-record cross-field (groups, comparisons); L2 contextual (needs another object, a store lookup or evidence; owner named). A single-record codec establishes L0 and L1 only. L2 is never implied by a decode.
- **Ordering rule for lists:** "ascending" means ascending raw bytes of the canonical element encoding, duplicates refused; "ordered" means order is semantic and preserved.
- **REF-typed items** are opaque `BYTE_STRING 1..512` until REF families are assigned (DG-01b). *(R70 correction: only for fields with no existing Annex/candidate-table family; known families keep the structured REF encoding.)*
- **Closed vocabularies** (fields marked VOC) are codec parameters: the codec encodes a value only if it is in the supplied closed set; with no set supplied it refuses.

## 3. Object tables

### 3.1 Observation facts (domain `SALIX_R57_OBSERVATION_V1`; no self-hash; owner of L2: Tracker core / Registry function)
| # | Field | Primitive and bounds | Presence | Basis |
|---|---|---|---|---|
| 1 | instrument | BYTE_STRING TOKEN64 | required | [C] `core/tracker_core.py`; D-S3A-01 |
| 2 | timeframe | BYTE_STRING TOKEN64 | required | same |
| 3 | bar_identity | BYTE_STRING 1..256 opaque | required | [C] |
| 4 | broker_time | BYTE_STRING 1..128 identity text | required | [C]; D-S3A-02 |
| 5 | utc_time | TIMESTAMP_UTC | required | [A] |
| 6 | broker_utc_rule | VERSION_ID | required | [C] |
| 7 | source_provider | BYTE_STRING 1..128 | required | [C] |
| 8 | raw_source_version | VERSION_ID | required | [C] |
| 9 | schema_version | VERSION_ID | required | [C] |
L0: each bound and type. L1: none. L2: the instance values (which bar, which rule) are Registry-function supplied (DG-14); the codec never validates them against a source.

### 3.2 FINAL_RESOLUTION identity (domain `SALIX_R57_FINAL_RESOLUTION_IDENTITY_V1`; no self-hash)
| # | Field | Primitive and bounds | Presence |
|---|---|---|---|
| 1 | consumer_id | BYTE_STRING 1..128 | required |
| 2 | manifest_or_dataset_binding_id | BYTE_STRING 1..256 | optional (presence byte) |
| 3 | scope | BYTE_STRING 1..256 | required |
| 4 | window_fence_id | BYTE_STRING 1..256 | required |
L2 (owner Gateway, `gateway/v038.py check_binding_matches_identity`): an H1 that carries MANIFEST_OR_DATASET_BINDING_ID must equal this identity's; the two ids stay distinct fields.

### 3.3 TrackerSnapshotManifest (domain `SALIX_R57_TRACKER_SNAPSHOT_MANIFEST_V1`; no self-hash; fixed 18 fields)
| # | Field | Primitive and bounds | Presence |
|---|---|---|---|
| 1-9 | tracker_snapshot_id, instrument_id, timeframe_or_event_class, canonical_bar_or_event_identity, broker_server_time_identity, utc_identity, broker_utc_rule_version, source_provider_identity, raw_source_version | BYTE_STRING 1..256 each (instrument_id and timeframe_or_event_class follow D-S3A-01) | required |
| 10-12 | tracker_schema_calculation_family_version, data_quality_missingness_staleness, creation_effective_available_asof_identities | BYTE_STRING 1..256 each | required |
| 13 | data_vintage_mode | ENUM {1 ORIGINAL_AS_OBSERVED, 2 CURRENT_CORRECTED, 3 CURRENT_RECOMPUTED} (names source-backed, numbers proposed) | required |
| 14 | external_enrichment_ids | LIST<BYTE_STRING 1..256> ascending, duplicates refused, count 0..N | required (empty list allowed); D-S3A-03 |
| 15 | fence_read_boundary_identity | BYTE_STRING 1..256 | required |
| 16 | query_asof | TIMESTAMP_UTC | required |
| 17 | snapshot_fence_ts | TIMESTAMP_UTC | required |
| 18 | timeframe_watermarks | LIST<{BYTE_STRING TOKEN64 timeframe, TIMESTAMP_UTC}> ascending by timeframe bytes, unique, count 1..N | required |
L1: query_asof <= snapshot_fence_ts; each watermark <= snapshot_fence_ts. L2 (owner Registry function): the seven held instances (fields 1, 5-6, 10-12, 15) and the half-open inclusion rule (included iff available_asof < fence) are applied by the consumer, not by the codec.

### 3.4 H1 CONSUMER_BINDING (domain `SALIX_R57_H1_CONSUMER_BINDING_V1`; no self-hash; owner of L2: Gateway)
Record order = Contract V0.38 H1 list order for the required fields, then the conditional fields (each with a presence byte) in the order shown. `PACKAGE_HASH` and `FINAL_PACKAGE_HASH` keep their list positions as caller-supplied HASH256 values (R69-A2).
| # | Field | Primitive and bounds | Presence | Notes |
|---|---|---|---|---|
| 1 | CONSUMER_BINDING_ID | BYTE_STRING 1..256 | required | |
| 2 | CONSUMER_ID | BYTE_STRING 1..128 | required | values FW, ML, other authorized consumer; VOC optional |
| 3 | TARGET_CONSUMER | BYTE_STRING 1..128 | required | |
| 4 | REQUEST_ID | BYTE_STRING 1..256 | required | source "REQUEST_ID / consumer-local request/configuration reference": one field |
| 5 | BOUND_FEATURE_IDS_AND_VERSIONS | LIST<{ID128, VERSION_ID}> ascending, duplicates refused, count 1..N | required | D-S3A-04 |
| 6 | BOUND_PAYLOAD_OR_PACKAGE_ID | BYTE_STRING 1..256 | required | |
| 7 | PACKAGE_CLASS | ENUM {1 FW_PACKAGE, 2 ML_PACKAGE, 3 NEUTRAL_GOVERNED_PACKAGE} | required | 3 refused until governed |
| 8 | PACKAGE_HASH | HASH256 (supplied) | required | coverage external (D-S3A-05) |
| 9 | PURPOSE | BYTE_STRING 1..256 | required | one field for "purpose / run / attempt / generation context" |
| 10 | TEMPORAL_CONTRACT_ID | BYTE_STRING 1..512 (opaque REF) | required | D-S3A-06 |
| 11 | ELIGIBILITY_AS_OF_T | TIMESTAMP_UTC | required | |
| 12 | SOURCE_VINTAGE_CAUSAL_POLICY_ID | BYTE_STRING 1..512 (opaque REF) | required | one field for "SOURCE / VINTAGE / CAUSAL_POLICY_ID" |
| 13 | RESOLVER_POLICY_ID | BYTE_STRING 1..512 (opaque REF) | required | |
| 14 | OMISSIONS_EXCLUSIONS_REASON_CODES | LIST<TAGGED_ENUM_OR_REF> ordered as supplied, count 0..N | required (empty allowed) | element accepted only if its enum code or REF_TYPE is in a supplied closed table (D-S3A-21) |
| 15 | FINAL_PACKAGE_HASH | HASH256 (supplied) | required | |
| 16 | CREATED_TS | TIMESTAMP_UTC | required | |
| 17 | ISSUER | ENUM {1 TRACKER_CONSUMER_GATEWAY} | required | |
| 18 | BOUND_HEALTH_RESOLUTION_REF | BYTE_STRING 1..512 (opaque REF) | required | required by the code for every delivery (source: authority-bearing ordinary delivery) |
| 19 | BOUND_HEALTH_RESOLVED_AT | TIMESTAMP_UTC | required | |
| 20 | RESOLUTION_VISIBILITY_WATERMARK | struct: UINT64 status_log_position; TIMESTAMP_UTC resolver_observed_time; presence byte + BYTE_STRING 1..512 status_log_ref | optional | required for decision-window bindings (L2) |
| 21 | MANIFEST_OR_DATASET_BINDING_ID | BYTE_STRING 1..256 | optional | when tied to a governed manifest/dataset binding |
| 22 | ML_MANIFEST_CLASS | ENUM {1 OFFICIAL_ML_TRAINING_MANIFEST, 2 ML_SIMULATION_MANIFEST, 3 RESEARCH_MANIFEST} | optional | when CONSUMER_ID = ML |
| 23 | GENERATION_AUTHORITY_CLASS | ENUM {1 ML_STANDALONE, 2 ML_FW_AUGMENTED} | optional | when CONSUMER_ID = ML |
| 24 | CONSUMER_STAGE | BYTE_STRING TOKEN64 VOC | optional | when stage-gated delivery applies; no vocabulary in any source read; D-S3A-08 |
| 25 | STAGE_ADVANCE_EVENT_REF | BYTE_STRING 1..512 | optional | when the binding depends on governed stage advancement |
| 26-29 | CONTEXT_REQUIREMENT_CLASS, SOURCE_AVAILABILITY_STATE, COVERAGE_STATE, EVENT_PRESENCE_STATE | ENUMs as in 3.7 | optional group G-CTX (each has its own presence byte; the group must be all present or all absent) | when Event/Context is requested/evaluated |
| 30 | COVERAGE_BASIS | COVERAGE_BASIS struct (3.8) | optional | when coverage is evaluated |
| 31-32 | APPLICABILITY_MAP_ID, APPLICABILITY_MAP_VERSION | BYTE_STRING 1..128; VERSION_ID | optional group (both or none) | when context relevance is applicability-mapped |
| 33 | OPTIONAL_DEGRADED_POLICY_REF | BYTE_STRING 1..512 | optional | when OPTIONAL degraded/unknown use is permitted |
| 34 | RESEARCH_FAMILY_REFERENCE | BYTE_STRING 1..512 | optional | D-S3A-08 |
| 35 | FAMILY_LEDGER_STATE_REF | BYTE_STRING 1..512 | optional | D-S3A-08 |
| 36-37 | REVOCATION_WATERMARK_REF, REVOCATION_WATERMARK_OBSERVED_AT | BYTE_STRING 1..512; TIMESTAMP_UTC | optional group (both or none) | when cached/read-path currentness depends on bounded-age revocation evidence |
L0: every bound, enum membership, list order, duplicates, HASH256 length. L1 (V-H1-1..): the groups above are all-or-none; ML_MANIFEST_CLASS and GENERATION_AUTHORITY_CLASS present iff CONSUMER_ID is ML or PACKAGE_CLASS is ML_PACKAGE (the repository derives ML applicability from the record, `h1_is_ml`); CONSUMER_ID FW with ML_PACKAGE, or ML with FW_PACKAGE, refused; COVERAGE_BASIS present when G-CTX is present and COVERAGE_STATE is not NOT_EVALUATED. L2 (Gateway): watermark present for decision-window bindings; ML classes equal the bound manifest/generation (`check_h1_ml_binding`); features resolve in the Registry; H1/H2 agreement (3.5); stage and research-family fields have no consumer in the repository, so no L2 check exists for fields 24, 25, 34, 35 (they are carried, not interpreted).

### 3.5 H2 EVENT_CONTEXT_DELIVERY_BINDING (domain `SALIX_R57_H2_CONTEXT_BINDING_V1`; no self-hash; owner of L2: Gateway with the Event/Context owner)
Record order = Contract V0.38 H2 list order (required items) then the two conditional items. Source slash items are resolved by recommendation R-H2-1 and R-H2-2.
| # | Field | Primitive and bounds | Presence | Notes |
|---|---|---|---|---|
| 1 | CONSUMER_BINDING_ID | BYTE_STRING 1..256 | required | equals the H1's |
| 2 | CONTEXT_REQUIREMENT_CLASS | ENUM {1 REQUIRED, 2 OPTIONAL, 3 NOT_REQUESTED} | required | |
| 3 | SOURCE_AVAILABILITY_STATE | ENUM {1 AVAILABLE, 2 UNAVAILABLE, 3 NOT_EVALUATED} | required | |
| 4 | COVERAGE_STATE | ENUM {1 COMPLETE, 2 PARTIAL, 3 DELAYED, 4 UNKNOWN, 5 NOT_EVALUATED} | required | |
| 5 | EVENT_PRESENCE_STATE | ENUM {1 EVENTS_PRESENT, 2 NO_EVENT_RECORDED, 3 UNKNOWN, 4 NOT_EVALUATED} | required | |
| 6 | COVERAGE_BASIS | COVERAGE_BASIS struct (3.8) | required | required even when COVERAGE_STATE is NOT_EVALUATED (code rule) |
| 7 | REQUESTED_WINDOW_START | TIMESTAMP_UTC | required | |
| 8 | REQUESTED_WINDOW_END | TIMESTAMP_UTC | required | end closure D-S3A-11 |
| 9 | EVENT_RECORD_REFS | LIST<BYTE_STRING 1..512> ascending, duplicates refused, count 0..N | required (empty list is a stated empty set) | |
| 10 | APPLICABILITY_MAP_ID | BYTE_STRING 1..128 | optional group with 11 | "where applicability mapping is used" |
| 11 | APPLICABILITY_MAP_VERSION | VERSION_ID | optional group | |
| 12 | AVAILABLE_ASOF | TIMESTAMP_UTC | required | the binding decision cutoff |
| 13 | CONTEXT_PACKAGE_ID | BYTE_STRING 1..256 | required | R-H2-1 |
| 14 | CONTEXT_PACKAGE_HASH | HASH256 (supplied) | required | R-H2-1; coverage external |
| 15 | CONTEXT_OMISSIONS_REASON_CODES | LIST<TAGGED_ENUM_OR_REF> ordered as supplied, count 0..N | required (empty allowed) | R-H2-2; closed-table rule as H1 field 14 |
| 16 | OPTIONAL_DEGRADED_POLICY_REF | BYTE_STRING 1..512 | optional | |
| 17 | PRIOR_COVERAGE_OBJECT_REF | BYTE_STRING 1..512 | optional | |
- **R-H2-1 (recommended):** two fields, ID and hash, as the H1 pair PACKAGE ID and HASH are two fields. Alternative: one opaque REF; alternative: omit and keep H2 `CONTEXT_PACKAGE_*` refused (H2 then excluded from S-3a, see decision D-S3A-09).
- **R-H2-2 (recommended):** one list of reason codes, following the Annex XII precedent `OMISSIONS_EXCLUSIONS_REASON_CODES: LIST<TAGGED_ENUM_OR_REF>` and the Daily field 11 resolution. Alternative: two fields (omitted item identifiers; reason codes).
L0: bounds, enum membership, list order. L1 (V-H2-1..): APPLICABILITY pair all-or-none; OPTIONAL_DEGRADED_POLICY_REF present when CONTEXT_REQUIREMENT_CLASS is OPTIONAL and the context is degraded (EVENT_PRESENCE_STATE UNKNOWN or NOT_EVALUATED, or COVERAGE_STATE not COMPLETE, or SOURCE_AVAILABILITY_STATE not AVAILABLE); PRIOR_COVERAGE_OBJECT_REF present when SOURCE_AVAILABILITY_STATE is UNAVAILABLE and COVERAGE_STATE is COMPLETE (both existing code rules, `check_h2`); REQUESTED_WINDOW_START < END. L2 (Gateway/Event owner): the H1 announces the context (G-CTX present and class not NOT_REQUESTED) iff an H2 is supplied (`check_h2_applicability`); H1 and H2 agree on CONSUMER_BINDING_ID, ELIGIBILITY_AS_OF_T = AVAILABLE_ASOF, the four enums, COVERAGE_BASIS bytes, the APPLICABILITY pair (both none or equal) and the two policy/prior refs where the H1 carries them (`check_h1_h2_agree`); EVENT_RECORD_REFS resolve to stored records; a PRIOR_COVERAGE_OBJECT_REF names an immutable coverage object that fully contains the window and was issued by the cutoff (presence is not proof). H1 coupling: H1 fields 26-32 and 33 are the H1 copy of H2 fields 2-6, 10-11 and 16; agreement is L2.

### 3.6 EVENT_RECORD (domain `SALIX_R57_EVENT_RECORD_V1`; self-hash EVENT_RECORD_HASH is the LAST field; owner of L2: Event/Context store and resolver)
Fields 1-29 as in the R68 specification 2.3 (types unchanged: those tables remain the field list; the R68 recommendations R-E1..R-E9 apply, with R-E6 now D-S3A-14). Conditional fields with exact types (each with a presence byte, in this order):
| # | Field | Primitive and bounds | Group |
|---|---|---|---|
| 30 | CONSENSUS_VALUE | TAGGED_VALUE | G-CONS |
| 31 | CONSENSUS_AVAILABLE_ASOF | TIMESTAMP_UTC | G-CONS |
| 32 | CONSENSUS_VALUE_VINTAGE | BYTE_STRING 1..128 | G-CONS |
| 33 | PREVIOUS | TAGGED_VALUE | G-PREV |
| 34 | PREVIOUS_AVAILABLE_ASOF | TIMESTAMP_UTC | G-PREV |
| 35 | ACTUAL_VALUE | TAGGED_VALUE | G-ACT |
| 36 | ACTUAL_RELEASE_AT | TIMESTAMP_UTC | G-ACT (optional within) |
| 37 | ACTUAL_PUBLICLY_AVAILABLE_AT | TIMESTAMP_UTC | G-ACT |
| 38 | ACTUAL_SALIX_RECEIVED_AT | TIMESTAMP_UTC | G-ACT |
| 39 | ACTUAL_AVAILABLE_ASOF | TIMESTAMP_UTC | G-ACT |
| 40 | IMPACT_RATING | BYTE_STRING TOKEN64 VOC | G-IMP |
| 41 | IMPACT_RATING_VINTAGE | BYTE_STRING 1..128 | G-IMP |
| 42 | SUPERSEDES_REF | BYTE_STRING 1..512; recommended value: the predecessor's EVENT_RECORD_HASH (32 bytes) | single |
| 43 | EVENT_RECORD_HASH | HASH256 | self-hash, last, not optional |
TAGGED_VALUE = UINT8 value_kind {1 BINARY64_BITS finite, 2 BYTE_STRING 1..256} then the value (D-S3A-15). Vocabulary fields 23, 24, 25, 27 and 40 are `BYTE_STRING TOKEN64` VOC (bounds 1..64, closed set supplied). Preimage = domain then fields 1-42 as record bytes; the stored field 43 is checked as in section 2.
L1 (V-E1..V-E4, V-E6): G-CONS = {30, 31, 32} all or none; G-PREV = {33, 34} all or none; G-IMP = {40, 41} all or none; if ACTUAL_VALUE is present then 37, 38, 39 are present, otherwise 36-39 are absent; ACTUAL_AVAILABLE_ASOF equals max(ACTUAL_PUBLICLY_AVAILABLE_AT, ACTUAL_SALIX_RECEIVED_AT) compared as encoded UTC nanoseconds (the governed TIME_NORMALISATION_ID is applied by the producer before encoding; the codec does not normalise); vocabulary values must be in the supplied sets.
**V-E5 (revision lineage), split by layer.** L0/L1 only: REVISION_SEQ >= 1; SUPERSEDES_REF, when present, has the proposed bound. **L2 (owner: the Event/Context store append path and `context/news_hub_v2.py`; required lookup: the stored record whose EVENT_RECORD_HASH equals SUPERSEDES_REF):** the predecessor exists; it has the same EVENT_RECORD_ID; its REVISION_SEQ is strictly lower; its stored hash re-verifies. A record with no SUPERSEDES_REF must have no earlier record under the same EVENT_RECORD_ID. A single-record decode proves none of this. Existing evidence: `news_hub_v2` selects by HIGHEST_REVISION_SEQ and `test_r13_context_resolver` / `test_r14_event_causality` exercise it; no stored-lineage append check was found in `event_context_store.py` in the searched terms (NOT_FOUND_IN_SEARCHED_TERMS), so this L2 check is new work at landing.

### 3.7 DAILY_EVENT_STATE_RECORD (domain `SALIX_R57_DAILY_EVENT_STATE_V1`; self-hash RECORD_HASH is the LAST field; L2 owner: Event/Context store and resolver)
Serialized and preimage order (the three conditionals sit before the hash; the R68 numbering that called the hash "field 12" is superseded):
| # | Field | Primitive and bounds | Presence |
|---|---|---|---|
| 1 | DAILY_EVENT_STATE_ID | BYTE_STRING 1..256 | required |
| 2 | GOVERNED_SCOPE | UINT8 scope_kind {1 INSTRUMENT, 2 MARKET, 3 CONTEXT} then BYTE_STRING 1..256 | required |
| 3 | GOVERNED_DAY | BYTE_STRING exactly 10 bytes `YYYY-MM-DD` (D-S3A-18) | required |
| 4 | ISSUED_AT | TIMESTAMP_UTC | required |
| 5 | CONTEXT_REQUIREMENT_CLASS | ENUM {1 REQUIRED, 2 OPTIONAL, 3 NOT_REQUESTED} | required |
| 6 | SOURCE_AVAILABILITY_STATE | ENUM {1 AVAILABLE, 2 UNAVAILABLE, 3 NOT_EVALUATED} | required |
| 7 | COVERAGE_STATE | ENUM {1 COMPLETE, 2 PARTIAL, 3 DELAYED, 4 UNKNOWN, 5 NOT_EVALUATED} | required |
| 8 | EVENT_PRESENCE_STATE | ENUM {1 EVENTS_PRESENT, 2 NO_EVENT_RECORDED, 3 UNKNOWN, 4 NOT_EVALUATED} | required |
| 9 | COVERAGE_BASIS | COVERAGE_BASIS struct (3.8) | required |
| 10 | SOURCE_POLICY_VERSION | VERSION_ID | required |
| 11 | OMISSIONS_DELAYS_REASON_CODES | LIST<TAGGED_ENUM_OR_REF> ordered as supplied, count 0..N | required (empty allowed) |
| 12 | OPTIONAL_DEGRADED_POLICY_REF | BYTE_STRING 1..512 | optional |
| 13 | CORRECTS_DAILY_EVENT_STATE_ID | BYTE_STRING 1..256 | optional |
| 14 | PRIOR_COVERAGE_OBJECT_REF | BYTE_STRING 1..512 | optional |
| 15 | RECORD_HASH | HASH256 | self-hash, last |
L1: V-D1 NO_EVENT_RECORDED requires COVERAGE_STATE COMPLETE; V-D2 UNAVAILABLE with COMPLETE requires PRIOR_COVERAGE_OBJECT_REF present; V-D3 field 12 present only when the class is OPTIONAL; V-D5 coverage window start < end. L2 (owner Event/Context resolver): V-D2 contextual half: the referenced object is immutable, fully contains the window and has ISSUED_AT <= the decision cutoff (its issue time comes from that object, not from the record: R69-A6); V-D6 CORRECTS_... names an existing record with the same GOVERNED_SCOPE and GOVERNED_DAY; the record may not be joined to any bar or decision earlier than ISSUED_AT; a missing daily record is UNKNOWN or an alarm, never a quiet day (existing resolver behaviour).

### 3.8 COVERAGE_BASIS struct (shared by Daily field 9, H1 field 30, H2 field 6; no domain of its own; part of each parent's bytes)
SOURCE_SET LIST<BYTE_STRING 1..128> ascending, duplicates refused, count 1..N; EVENT_CLASSES LIST<BYTE_STRING 1..128> ascending, duplicates refused, count 1..N; presence byte then (APPLICABILITY_MAP_ID BYTE_STRING 1..128, APPLICABILITY_MAP_VERSION VERSION_ID); WINDOW_START TIMESTAMP_UTC; WINDOW_END TIMESTAMP_UTC (closure D-S3A-11); VINTAGE_BASIS BYTE_STRING 1..128. Source: the Contract and News Hub define COVERAGE_BASIS as "governed source set x event classes x applicability-map ID/version x requested window/vintage basis", with no layout; the struct is a proposal (D-S3A-12). L1: window start < end. L2 agreement: identical bytes in H1, H2 and the daily record the H2 was resolved from.

### 3.9 Scalar program (domain `SALIX_R57_PROGRAM_V1`; no self-hash; L2 owner: Composer certification)
Layout as the R68 specification 3.1 (OUTPUT_MODE byte, STATE_SCHEMA presence byte, inputs, nodes, output node id, fit refs) with these explicit bounds and rules. Inputs: LIST<VERSION_ID> ascending, duplicates refused, count 0..N, each a declared input name. Nodes: LIST<NODE> ascending by node id raw bytes, duplicate ids refused, count 1..N. node_id VERSION_ID matching `[A-Za-z0-9][A-Za-z0-9_.-]{0,63}`. node_kind UINT8 {1 OPERATOR, 2 INPUT, 3 CONSTANT}; kinds 4-7 refused. OPERATOR: opcode UINT16 in 1..15, operand count = the opcode's arity (1: NEGATE, ABS, SQRT_GUARDED; 2: ADD, SUBTRACT, MULTIPLY, DIVIDE_GUARDED, MIN_TOTAL, MAX_TOTAL, LT, LE, GE, GT, EQ_CANONICAL; 3: SELECT), operands ordered node ids, each an existing node. INPUT: input_name must be in the declared inputs. CONSTANT: BINARY64_BITS finite. Output node id: an F64-typed node. Fit refs: LIST<{UINT64 generation >= 1, HASH256}> ascending generation, duplicates refused, count 0..N.
L0: all of the above bounds. L1 (whole-program): acyclic; every node reachable from the output through all operands (both SELECT branches); static typing (comparisons return BOOL; SELECT is (BOOL, T, T); a BOOL is never an arithmetic operand or the output); constants finite before any evaluation; at most the ceilings of section 4. L2 (Composer certification, manifest): OPCODE_SET_USED equals the set re-extracted from these bytes (ascending, no duplicates, membership in the bound operator set); a program capability declaration exists and its class is compatible; RESOURCE_CEILING_REF resolves.

## 4. Ceilings applicable to S-3a (design) versus values (external)
S-3a scalar programs are subject to the ceiling binding as a whole: the Annex requires `RESOURCE_CEILING_REF` to resolve and bind all seven named ceilings, with no unspecified or default ceiling. Absent or defaulted means certification is REFUSED; an absent value is never read as zero, a default or a waiver. *(R70 correction: an explicitly supplied zero is a bound, not shown to be forbidden by the Annex.)*
| Ceiling | Applies to a scalar program as | Counting rule (recommended; alternative) | Decision |
|---|---|---|---|
| MAX_OPCODE_COUNT_PER_PROGRAM | the number of OPERATOR nodes must be <= the bound value | operator nodes only (alternative: all nodes, today's `ceilings.py` counting) | D-S3A-23 |
| MAX_BRANCH_COUNT | the number of SELECT nodes must be <= the bound value | SELECT nodes (R-C1); alternative under R-C2: plus CASE arms | D-S3A-24 |
| MAX_VECTOR_LENGTH, MAX_MATRIX_ROWS, MAX_MATRIX_COLS | measured quantity is 0 (no vector or matrix exists); satisfied for any bound value, but the values must still be bound | maximum dimension over the program (R68 3.7) | D-S3A-25 |
| MAX_STATE_ELEMENTS | measured quantity is 0 (S-3a programs are stateless; STATE_SCHEMA presence byte 0); values must still be bound | sum over state components (R68 3.7) | D-S3A-25 |
| MAX_REDUCTION_LENGTH | measured quantity is 0 (no FIXED_SUM/FIXED_DOT) | longest reduction operand | D-S3A-25 |
The numeric values of all seven are EXTERNAL governed inputs and are not proposed. Choosing the counting rules is design work that S-3a needs; the values only decide which programs certify. Landing consequence: `stage_a/composer/expression/ceilings.py` counting is updated to the adopted rules (today: opcode count = all nodes), with tests.

## 5. Compact decision list (every choice is a Spec recommendation, not a decision; owner decides, Manager records)
| ID | Choice | Recommendation | Alternative | Owner | Objects |
|---|---|---|---|---|---|
| D-S3A-01 | instrument/timeframe representation | TOKEN64 tokens | ID128 plus governed mapping object | Spec | Observation, snapshot manifest, Registry SCOPE |
| D-S3A-02 | broker_time type | BYTE_STRING 1..128 | TIMESTAMP_UTC | Spec | Observation |
| D-S3A-03 | external_enrichment_ids order and emptiness | ascending, empty allowed | order significant; non-empty | Spec | snapshot manifest |
| D-S3A-04 | bound feature list order and minimum | ascending, count >= 1 | order significant; count >= 0 | Spec | H1 field 5 |
| D-S3A-05 | PACKAGE_HASH / FINAL_PACKAGE_HASH / CONTEXT_PACKAGE_HASH | caller-supplied HASH256; coverage external; codec computes nothing (replaces R68 C-H1-2) | Spec defines coverage; codec computes | Spec | H1 8, 15; H2 14 |
| D-S3A-06 | REF-typed items before REF families exist (R70: applies ONLY to fields with no family; known families keep the structured REF) | opaque BYTE_STRING 1..512 for unmapped fields | assign REF families now (DG-01b) | Spec/A02 | H1, H2, Event, Daily |
| D-S3A-07 | PRIOR_COVERAGE_OBJECT_REF on H1 | excluded (source lists it on H2 only) | keep as optional (current code reads it) | Spec | H1 |
| D-S3A-08 | H1 conditional extras (CONSUMER_STAGE, STAGE_ADVANCE_EVENT_REF, RESEARCH_FAMILY_REFERENCE, FAMILY_LEDGER_STATE_REF) | carried as opaque optional fields, no L2 check | exclude from S-3a and refuse | Spec/Gateway | H1 24, 25, 34, 35 |
| D-S3A-09 | H2 inclusion | include with R-H2-1/R-H2-2 | exclude H2 and H1 fields 26-32, 33 from S-3a | Spec | H2, H1 |
| D-S3A-10 | RESOLUTION_VISIBILITY_WATERMARK layout | one optional struct (position, observed time, optional ref) | two or three separate optional fields | Spec/Gateway | H1 20 |
| D-S3A-11 | window end closure | half-open (end exclusive) | closed | Spec | H2 8, COVERAGE_BASIS, Daily |
| D-S3A-12 | COVERAGE_BASIS layout | struct of 3.8 | opaque BYTE_STRING owned by the Context owner | Spec/Context | Daily, H1, H2 |
| D-S3A-13 | Event slash items R-E1..R-E5, R-E7..R-E9 | as R68 2.3 | per-item alternatives | Spec | EVENT_RECORD |
| D-S3A-14 | REVISION_ID / REVISION_SEQ | two fields (resolver input changes) | alias, as the repository models "either name" | Spec/Context | EVENT_RECORD |
| D-S3A-15 | value typing | TAGGED_VALUE | BINARY64_BITS only | Spec | EVENT_RECORD 30, 33, 35 |
| D-S3A-16 | vintage and release types | opaque BYTE_STRING; RELEASE_NUMBER UINT64 | TIMESTAMP_UTC; opaque string | Spec | EVENT_RECORD 9, 11, 12 |
| D-S3A-17 | record hash placement and coverage | last field, preimage = all other fields | none | Spec | EVENT_RECORD, DAILY |
| D-S3A-18 | GOVERNED_DAY form | 10-byte ISO date text | UINT32 day number | Spec/Context | Daily |
| D-S3A-19 | Daily slash items R-S1/R-S2 | as R68 2.4 | two lists / separate version field | Spec | Daily |
| D-S3A-20 | closed vocabularies supplied | codec parameters, refuse when absent | Spec lists members now | Context/Health/Spec | Event 23-25, 27, 40; H1 24 |
| D-S3A-21 | reason-code tables | closed table parameter, empty list always legal | Spec supplies a member table | Health/Spec | H1 14, H2 15, Daily 11 |
| D-S3A-22 | SELECT/CASE | R-C1 (SELECT only) | R-C2, R-C3 (R68 3.4) | Spec | program |
| D-S3A-23 | opcode count rule | operator nodes | all nodes | Spec | program, ceilings.py |
| D-S3A-24 | branch count rule | SELECT nodes | plus CASE arms under R-C2 | Spec | program |
| D-S3A-25 | ceilings with measure 0 | satisfied but must be bound | ~~waive~~ (R70: not implementable under the current Annex) | Spec | program |
| D-S3A-26 | capability class for S-3a programs | SCALAR_CLOSED_FORM_RATIO only | Spec names another class | Spec/certification | program |
| D-S3A-27 | D-7/D-3 adoption of codes (opcodes 1-15, enums above) | candidate numbering N1 and tables | supply real tables | Spec; Manager records | all |

## 6. Remaining real external inputs (not derivable by the Coder)
Numeric values of the seven ceilings; closed vocabularies (QUALITY_STATE, SOURCE_CONTRACT_STATE, MISSINGNESS_STALENESS_STATE, CAUSAL_AVAILABILITY, IMPACT_RATING, CONSUMER_STAGE) and the reason-code tables; the coverage definition of PACKAGE_HASH, FINAL_PACKAGE_HASH and CONTEXT_PACKAGE_HASH; the producer of CONTEXT_PACKAGE_ID/HASH and CONTEXT_OMISSIONS_REASON_CODES values (the News Hub component, not in this repository: `bind_event_context` keeps listing them as held until it exists); the seven snapshot instances (DG-14); REF family codes (DG-01b). Not every item blocks encoding: mandatory closed-vocabulary fields refuse when their set is absent (R70 narrowing; a candidate can be built and tested with explicit synthetic fixtures, which are not usable governed inputs); the others block only the dependent validity or binding.

## 7. Clause-to-check matrix for S-3a
| Check group | Objects | Evidence today | At landing |
|---|---|---|---|
| L0 bounds, enums, lists, presence, exact round trip | all | `test_schema_annex` (Annex objects), `test_r57_registry_candidate_codec` (Registry candidate), none for these objects | NEW per object (golden plus negatives) |
| Hash model: stored hash last, recompute and compare; derived digest elsewhere | Event, Daily; others | none | NEW (mutation of one byte must change or refuse) |
| L1 groups and comparisons (V-H1, V-H2, V-E1..4, V-E6, V-D1..5) | H1, H2, Event, Daily | `test_r56_h1_class_fields_exact`, `test_r54_h1_conditional`, `test_r43_event_context_store`, `test_r14_event_causality`, `test_r46_event_context_correction` over dict forms | re-express over bytes; NEW where the dict form never checked it |
| L2 H1/H2 agreement and applicability | H1, H2 | `test_r55_gateway_context_delivery`, `test_r55_consumer_context_path` | unchanged semantics; fields added (CONTEXT_PACKAGE_*) refuse until a producer exists |
| L2 revision lineage (V-E5) | Event | resolver tests only | NEW store-append check |
| L2 prior-coverage containment and issue time (V-D2) | Daily | resolver tests use a supplied issue-time key | change resolver input; NEW |
| Ceiling counting and absent-ceiling refusal | program | `test_r12_ceilings` (current counting) | NEW (rules change); absent/zero/default refused |
| Forward compatibility (S-3a goldens unchanged when S-3b is enabled) | program | none | NEW |
| Independent oracle re-derivation | all | none | Manager/Codex act |
These checks exist or are to be written; the R68 and R69 documentation tests only check strings, counts and cross-references and do not prove semantic completeness.

## 8. Migration and hash effects
Replaces the sorted-key JSON candidate codecs for the S-3a objects and programs; every derived candidate hash regenerates once; no production data exists. Unaffected: Annex-defined objects, the Registry candidate codecs and goldens, prior receipts. Adding S-3b later adds accepted node kinds and header values only and must leave every S-3a byte unchanged.
