# R68 S-3 specification proposal: exact layouts, program grammar and ceiling semantics (non-operative)

STATUS = CODER FINDING != SALIX DECISION; NO_STEP_AUTO_AUTHORIZES_THE_NEXT = TRUE. Every clause below is a PROPOSAL. Nothing is adopted, no code is assigned, no ceiling value is invented, and nothing here releases implementation. This document answers Manager finding R67-M1 and supersedes the R67 decision-material statement that "D-7 and D-3 alone make S-3 b1/b2 buildable": that statement was too broad. The corrected position is the bounded subset in section 1.

DERIVATION_CLASS = CODER_AUTHORED_READING. EXACT_INPUTS: Typed Schema Annex V1.2 `13PE_pli3ZlFjjPdhHtWtLyyH2XdAv8XGA4FN0KGcIlA` (re-opened read-only 14 Dec 2026; text carries IMPLEMENTATION AUTHORITY = NO, forbids unspecified/default ceilings, sections I, II, III, V, XII, "OPERATIVE" overlays V1.1 and V1.2); News Hub Event/Context Delivery Contract V2 `1GSaxvVSkRmJDOgr7SqbPO2vHmuWEASVHzmn6Nuc5Ehw` (re-opened read-only 14 Dec 2026; sections 1, 2, 9.0, 9.2, 9.2A, 9.3; its top header records READY_TO_CODE NO and no implementation authority); the completion plan 4.7 worksheet; repository modules named below. Parent V1.2 `1i5P8zxQmvBDKz397BxIUKM8AnBY00-ItzLMOjNGOkRM` was NOT re-opened in R68; operator names and arithmetic rules come from the Annex V1.1 overlay and from the repository's earlier recorded readings, and are inherited evidence. REPRODUCIBLE_BY_MANAGER = YES. INDEPENDENTLY_DERIVED is claimed for nothing.

Authority limits carried: a governing byte source named by a Manager record does not by itself grant implementation authority (Annex header). Building an isolated, unwired candidate under the Owner delegation of CLAUDE.md 2A is distinct from any governing use; whether S-3a is released for building is the Manager's act.

> **R69 SUPERSESSION (14 Dec 2026).** The S-3a scope, the H2 row, section 4, the Event/Daily field numbering (RECORD_HASH is the LAST serialized field, after the conditional fields) and the C-H1-2 recommendation that PACKAGE_HASH/FINAL_PACKAGE_HASH cover the other H1 fields (WITHDRAWN: those are package hashes, caller-supplied) are completed and corrected in the [R69 S-3a byte table](TRK-STAGE-A-R69-S3A-BYTE-TABLE.md), scope R69-S3A-V1. Where this document differs for S-3a, the R69 table governs; the text below is preserved as history. Section 3.7 counting rules for MAX_OPCODE_COUNT_PER_PROGRAM and MAX_BRANCH_COUNT are S-3a prerequisites (R69 section 4); the vector, matrix, reduction and state ceilings are measured as 0 in S-3a but must still be bound.

## 1. Bounded implementable subset (S-3a) and what stays refused (S-3b)

S-3a is the largest subset that this document specifies completely, so that an implementer chooses nothing. Everything outside it is refused by the codec (fail closed) until a separate adoption.

| Object or form | In S-3a | Specified in | Remaining dependency |
|---|---|---|---|
| Observation facts (b1-1) | yes | plan 4.7 b1-1 plus 2.2 here | choice C-OBS below, D-7/D-3 adoption |
| FINAL_RESOLUTION identity (b1-2) | yes | plan 4.7 b1-2 | D-7/D-3 |
| TrackerSnapshotManifest (b1-3) | yes | plan 4.7 b1-3 | D-7/D-3; the seven instances stay external inputs (DG-14) |
| H1 CONSUMER_BINDING (b1-4) | yes | plan 4.7 b1-4 | D-7/D-3; PACKAGE_CLASS class 3 refused |
| H2 context binding (b1-5) | yes | plan 4.7 b1-5 plus 2.3 here | D-7/D-3; R69 supersedes this cell: H2 is specified in R69 3.5 with its two slash items proposed as R-H2-1/R-H2-2 (R-S1/R-S2 concern the Daily record only) |
| EVENT_RECORD | yes, with closed vocabularies supplied as codec parameters | 2.3 | D-7/D-3; vocabulary lists for QUALITY_STATE, SOURCE_CONTRACT_STATE, MISSINGNESS_STALENESS_STATE, CAUSAL_AVAILABILITY, IMPACT_RATING (absent in sources; the codec refuses every value until a closed set is supplied) |
| DAILY_EVENT_STATE_RECORD | yes, same vocabulary rule | 2.4 | same |
| Scalar program (opcodes 1-15, INPUT and CONSTANT nodes, single scalar output) | yes | 3.1-3.4 | D-7/D-3; ceiling VALUES external |
| Vector and matrix nodes, FIXED_SUM, FIXED_DOT (opcodes 16-25), STATE_READ, vector/matrix constants, multi-output transition programs | NO: refused (S-3b) | 3.5-3.7 propose rules | adoption of P-01e..P-01g; ceiling VALUES external |
| Windowed constructs (lag, rolling_*) | NO: refused | plan 4.7 missing (c) | source must supply them |
| CASE as a separate operator | NO: refused | 3.4 | Spec confirmation (R-C1) |
| Annex objects with no governed REF family (ENTRY_REF, AuthorityRef) | opaque BYTE_STRING only | plan 4.3 last row | DG-01b |

Forward compatibility of S-3a (the property that makes the subset safe to build first): the S-3a program header carries one OUTPUT_MODE byte and one presence byte for STATE_SCHEMA_VERSION, and the node-kind and opcode code spaces reserve the S-3b values, so adopting S-3b later ADDS accepted values and does not change any S-3a byte or hash. This is testable (check X-01 in section 5: S-3a golden vectors stay byte-identical when the S-3b rules are enabled).

## 2. Object layouts

Conventions (Annex section I, unchanged): SHA-256 raw 32 bytes; TIMESTAMP_UTC signed INT64 ns big-endian; ID128 16 raw bytes; VERSION_ID = UINT32 length + UTF-8, 1..128; ENUM UINT16 big-endian, unknown code refuses; BOOL one byte; BINARY64_BITS 8 raw bytes; BYTE_STRING UINT32 length + bytes; LIST UINT32 count + elements; optional field = one presence byte 0x00/0x01 then the value iff 1; no presence is ever inferred. Each object hash = SHA-256 over `BYTE_STRING(domain)` then the fields in the order listed. Type basis column: [A] the Annex or source names this type; [S] the source names the field and its meaning but not its type; [P] pure proposal.

### 2.1 Recommended choices for the open items of b1-1..b1-4 (one place; each with its alternative)
| Choice | Recommendation | Alternative | Effect of the alternative |
|---|---|---|---|
| C-OBS-1 instrument and timeframe representation | `BYTE_STRING` tokens 1..64 (the repository, the Registry candidate and the Observation facts already carry tokens); no object holds both forms | `ID128` with one governed token-to-ID128 mapping object (fields: token, ID128, issuing authority, version) | adds the mapping object and changes b1-1 fields 1-2, b1-3 fields 2-3 and the Registry SCOPE; Annex objects already typed ID128 would need that mapping at the Annex boundary either way |
| C-OBS-2 `broker_time` | `BYTE_STRING` 1..128 identity text (as in the snapshot manifest) | `TIMESTAMP_UTC` | only valid if it is an instant, which no source states |
| C-OBS-3 `utc_time` | `TIMESTAMP_UTC` | none | string form is refused |
| C-H1-1 external_enrichment_ids and BOUND_FEATURE_IDS_AND_VERSIONS order | ascending raw bytes, duplicates refused | order significant | changes hash identity of reordered inputs |
| C-H1-2 PACKAGE_HASH coverage | all H1 fields except the two hash fields, in the b1-4 table order | Spec supplies a different order | regenerates only H1 vectors |
These are recommendations for the Spec decision; none is adopted.

### 2.2 b1 objects
The field tables of the completion plan 4.7 (b1-1 nine fields, b1-2 four fields, b1-3 eighteen fields, b1-4 nineteen fields plus the three conditional groups) are the single table and are not repeated; section 2.1 closes their open choices. No second scheme exists.

### 2.3 EVENT_RECORD (source: News Hub V2 9.0; domain `SALIX_R57_EVENT_RECORD_V1` [P]; hash field `EVENT_RECORD_HASH` [P], because 9.0 defines no record-level hash)
Resolution of source slash items (the source writes alternatives with "/"; no source says whether each is an alias or two fields):

| Item in the source | Recommendation | Alternative | Basis |
|---|---|---|---|
| R-E1 `EVENT_ID / EVENT_RECORD_ID` | one field `EVENT_RECORD_ID` (EVENT_ID is the V1 name; 9.1 and the V1 body use EVENT_ID alone) | two fields | V1 to V2 naming |
| R-E2 `EVENT_TYPE / EVENT_CLASS` | one field `EVENT_CLASS` | two fields | same |
| R-E3 `SOURCE_PROVIDER_ID / PROVIDER_ID` | one field `PROVIDER_ID` | two fields | 9.1 lists PROVIDER_ID alone |
| R-E4 `SOURCE_VERSION / SOURCE_VINTAGE` | one field `SOURCE_VERSION` (VALUE_VINTAGE and SCHEDULE_VINTAGE already exist as separate fields) | two fields (adds a SOURCE_VINTAGE field) | no source defines a distinct source vintage |
| R-E5 `INSTRUMENT / MARKET / CONTEXT_SCOPE` | one tagged field: `UINT8 scope_kind` {1 INSTRUMENT, 2 MARKET, 3 CONTEXT} then BYTE_STRING 1..256 | three optional fields | exactly one is meaningful per record |
| R-E6 `REVISION_ID / REVISION_SEQ` | two fields: `REVISION_ID` BYTE_STRING 1..128 and `REVISION_SEQ` UINT64 | alias | identity and order are different facts (9.1 lists REVISION_SEQ alone) |
| R-E7 `MISSINGNESS / STALENESS STATE` | one field `MISSINGNESS_STALENESS_STATE` | two fields | |
| R-E8 `REVISION / CORRECTION LINEAGE` | `LIST<BYTE_STRING 1..512>` of exact predecessor record references (opaque until DG-01b) | REF list | |
| R-E9 `GOVERNING_MANIFEST_OR_PACKAGE_ID / HASH` | two fields: ID BYTE_STRING 1..256 and HASH256 | one combined REF | parallels the H1 ID/hash pairs |

REQUIRED fields in hash order (each exactly once, no presence byte):
| # | Field | Type | Basis | Note |
|---|---|---|---|---|
| 1 | EVENT_RECORD_ID | BYTE_STRING 1..256 | [P] | R-E1 |
| 2 | EVENT_CLASS | BYTE_STRING 1..128 | [P] | R-E2 |
| 3 | SOURCE_ID | BYTE_STRING 1..128 | [P] | |
| 4 | PROVIDER_ID | BYTE_STRING 1..128 | [P] | R-E3 |
| 5 | SOURCE_VERSION | VERSION_ID | [A] primitive | R-E4 |
| 6 | SOURCE_CONTRACT_VERSION | VERSION_ID | [A] | |
| 7 | CONTEXT_SCOPE | tagged, R-E5 | [P] | |
| 8 | EVENT_SCHEDULED_AT | TIMESTAMP_UTC | [S] | name says a time |
| 9 | SCHEDULE_VINTAGE | BYTE_STRING 1..128 | [S] | opaque identity text; alternative TIMESTAMP_UTC if Spec says it is an instant |
| 10 | SCHEDULE_CLOCK_DOMAIN | BYTE_STRING 1..128 | [S] | |
| 11 | VALUE_VINTAGE | BYTE_STRING 1..128 | [S] | same remark |
| 12 | RELEASE_NUMBER | UINT64 | [P] | alternative opaque BYTE_STRING if releases are not numeric |
| 13 | REVISION_ID | BYTE_STRING 1..128 | [P] | R-E6 |
| 14 | REVISION_SEQ | UINT64 | [P] | strictly increasing per (EVENT_RECORD_ID lineage) |
| 15 | REVISION_AVAILABLE_AT | TIMESTAMP_UTC | [S] | |
| 16 | PUBLICLY_AVAILABLE_AT | TIMESTAMP_UTC | [S] | |
| 17 | SALIX_RECEIVED_AT | TIMESTAMP_UTC | [S] | SALIX-generated |
| 18 | AVAILABLE_ASOF | TIMESTAMP_UTC | [S] | |
| 19 | SOURCE_TIMEZONE | BYTE_STRING 1..64 | [S] | zone identifier text |
| 20 | TIME_NORMALISATION_ID | VERSION_ID | [S] | |
| 21 | KNOWABILITY_MODE | ENUM {1 OBSERVED, 2 MODELED_VALIDATED, 3 MODELED_EXPLORATORY, 4 UNKNOWN} | names [A source], numbers [P] | |
| 22 | FACTUAL_PAYLOAD_HASH | HASH256 | [S] | |
| 23 | QUALITY_STATE | BYTE_STRING 1..64 token | [S] | closed vocabulary parameter; no member list in any source |
| 24 | SOURCE_CONTRACT_STATE | BYTE_STRING 1..64 token | [S] | same |
| 25 | MISSINGNESS_STALENESS_STATE | BYTE_STRING 1..64 token | [S] | same |
| 26 | REVISION_CORRECTION_LINEAGE | LIST<BYTE_STRING 1..512> | [P] | R-E8; empty list for a first record |
| 27 | CAUSAL_AVAILABILITY | BYTE_STRING 1..64 token | [S] | same vocabulary rule |
| 28 | GOVERNING_MANIFEST_OR_PACKAGE_ID | BYTE_STRING 1..256 | [P] | R-E9 |
| 29 | GOVERNING_MANIFEST_OR_PACKAGE_HASH | HASH256 | [P] | |

CONDITIONAL fields (each with a presence byte, in this order, after field 29): 30 CONSENSUS_VALUE, 31 CONSENSUS_AVAILABLE_ASOF (TIMESTAMP_UTC), 32 CONSENSUS_VALUE_VINTAGE (BYTE_STRING 1..128), 33 PREVIOUS, 34 PREVIOUS_AVAILABLE_ASOF, 35 ACTUAL_VALUE, 36 ACTUAL_RELEASE_AT, 37 ACTUAL_PUBLICLY_AVAILABLE_AT, 38 ACTUAL_SALIX_RECEIVED_AT, 39 ACTUAL_AVAILABLE_ASOF, 40 IMPACT_RATING (token), 41 IMPACT_RATING_VINTAGE (BYTE_STRING 1..128), 42 SUPERSEDES_REF (BYTE_STRING 1..512). Value fields 30, 33, 35 are a tagged value `UINT8 value_kind {1 BINARY64_BITS, 2 BYTE_STRING 1..256}` then the value (the sources name no value type; alternative: BINARY64_BITS only).

Presence and validity rules (each is a check in section 5):
- V-E1 group G-CONS = {30, 31, 32} all present or all absent; G-PREV = {33, 34} all or none; G-IMP = {40, 41} all or none.
- V-E2 group G-ACT = {35, 36, 37, 38, 39}: if ACTUAL_VALUE is present then 37, 38, 39 are present (source: "REQUIRED whenever ACTUAL is present"); 36 is present when the source provides a release time (source: conditional). Proposal: if ACTUAL_VALUE is absent then 36-39 are absent.
- V-E3 ACTUAL_AVAILABLE_ASOF == max(ACTUAL_PUBLICLY_AVAILABLE_AT, ACTUAL_SALIX_RECEIVED_AT), compared on UTC ns after TIME_NORMALISATION_ID has been applied by the caller (the codec compares encoded values; it does not apply a normalisation, which is a governed id).
- V-E4 an ACTUAL whose component is missing is not consumable (source rule); the codec refuses to encode ACTUAL_VALUE without 37-39.
- V-E5 REVISION_SEQ strictly increases along a lineage and SUPERSEDES_REF is present iff REVISION_SEQ is not the first in the lineage (proposal; source: "where a predecessor/revision exists").
- V-E6 every vocabulary field is encoded only when its value belongs to the supplied closed set; with no set supplied the codec refuses (fail closed).
Hash: `EVENT_RECORD_HASH` = SHA-256 over domain, fields 1-29 in order, then fields 30-42 each as presence byte plus value. The hash field itself is not covered. Unresolved choices that change bytes if the Spec chooses the alternative: R-E1..R-E9, value kind, RELEASE_NUMBER, VINTAGE types.

### 2.4 DAILY_EVENT_STATE_RECORD (source: News Hub V2 9.2A; domain `SALIX_R57_DAILY_EVENT_STATE_V1` [P]; the source's RECORD_HASH is the hash field)
| # | Field | Type | Basis | Note |
|---|---|---|---|---|
| 1 | DAILY_EVENT_STATE_ID | BYTE_STRING 1..256 | [P] | |
| 2 | GOVERNED_SCOPE | tagged as R-E5 | [P] | |
| 3 | GOVERNED_DAY | BYTE_STRING exactly 10 bytes `YYYY-MM-DD` | [P] | the day boundary rule belongs to the governed calendar of the scope (calendar authority is outside this record); alternative UINT32 day number |
| 4 | ISSUED_AT | TIMESTAMP_UTC | [S] | |
| 5 | CONTEXT_REQUIREMENT_CLASS | ENUM {1 REQUIRED, 2 OPTIONAL, 3 NOT_REQUESTED} | names [A], numbers [P] | |
| 6 | SOURCE_AVAILABILITY_STATE | ENUM {1 AVAILABLE, 2 UNAVAILABLE, 3 NOT_EVALUATED} | same | |
| 7 | COVERAGE_STATE | ENUM {1 COMPLETE, 2 PARTIAL, 3 DELAYED, 4 UNKNOWN, 5 NOT_EVALUATED} | same | |
| 8 | EVENT_PRESENCE_STATE | ENUM {1 EVENTS_PRESENT, 2 NO_EVENT_RECORDED, 3 UNKNOWN, 4 NOT_EVALUATED} | same | never a boolean (source) |
| 9 | COVERAGE_BASIS | struct: SOURCE_SET LIST<BYTE_STRING 1..128> ascending, duplicates refused; EVENT_CLASSES LIST<BYTE_STRING 1..128> ascending, duplicates refused; APPLICABILITY presence byte then (APPLICABILITY_MAP_ID BYTE_STRING 1..128, APPLICABILITY_MAP_VERSION VERSION_ID); WINDOW_START TIMESTAMP_UTC; WINDOW_END_EXCLUSIVE TIMESTAMP_UTC; VINTAGE_BASIS BYTE_STRING 1..128 | [P] from the source's "source set x event classes x map version x window/vintage basis" | the source names the four components, not a struct layout; half-open window is proposed, alternative closed |
| 10 | SOURCE_POLICY_VERSION | VERSION_ID | [S] | R-S1: the source's `SOURCE_SET / SOURCE_POLICY_VERSION` becomes SOURCE_SET inside field 9 and this separate field |
| 11 | OMISSIONS_DELAYS_REASON_CODES | LIST<TAGGED_ENUM_OR_REF> | [A] type from Annex XII reuse | R-S2: one list; alternative two lists (omissions, delays) plus reason codes |
| 12 | RECORD_HASH | HASH256 | [S] | |
Conditional (presence byte each, after field 11): OPTIONAL_DEGRADED_POLICY_REF, CORRECTS_DAILY_EVENT_STATE_ID (BYTE_STRING 1..256), PRIOR_COVERAGE_OBJECT_REF (BYTE_STRING 1..512). REF-typed items are opaque bytes until the REF family exists (DG-01b).
Validity rules: V-D1 NO_EVENT_RECORDED requires COVERAGE_STATE = COMPLETE; V-D2 UNAVAILABLE with COMPLETE is refused unless PRIOR_COVERAGE_OBJECT_REF is present (the codec checks presence only; whether that object fully contains the window and was issued by the cutoff is a resolver check, not a codec check); V-D3 OPTIONAL_DEGRADED_POLICY_REF is present only when the class is OPTIONAL; V-D4 REQUIRED, OPTIONAL and NOT_REQUESTED with any dimension NOT_EVALUATED encode but never satisfy a requirement (the resolver already fails closed); V-D5 window start < end; V-D6 CORRECTS_... present means a new record, never a rewrite. RECORD_HASH = SHA-256 over domain and fields 1-11 plus the three conditionals as presence byte plus value, excluding field 12.

## 3. Program grammar

### 3.1 Scalar subset (S-3a), types and typing
Value types: F64 and BOOL only. Typing table (static, before any evaluation): OPERATOR nodes 1-9 (ADD, SUBTRACT, MULTIPLY, DIVIDE_GUARDED, NEGATE, ABS, SQRT_GUARDED, MIN_TOTAL, MAX_TOTAL) take F64 operands and return F64; 10-14 (LT, LE, GE, GT, EQ_CANONICAL) take two F64 and return BOOL; 15 SELECT takes (BOOL, T, T) and returns T where T is F64 (BOOL results are not a legal program output and not an arithmetic operand). INPUT and CONSTANT nodes are F64. The program output node must be F64.
Layout (fixed order, domain `SALIX_R57_PROGRAM_V1` [P]): 1 `UINT8 OUTPUT_MODE` {1 SINGLE_SCALAR; S-3a accepts only 1; 2 reserved for STATE_OUTPUTS}; 2 `UINT8 present` then `VERSION_ID STATE_SCHEMA_VERSION` iff 1 (S-3a accepts only 0); 3 `LIST<VERSION_ID>` inputs ascending raw bytes, duplicates refused; 4 `LIST<NODE>` ascending by node id; 5 `VERSION_ID` output node id; 6 `LIST<{UINT64 generation >= 1, HASH256}>` fit refs. NODE: `VERSION_ID node_id`; `UINT8 node_kind` {1 OPERATOR, 2 INPUT, 3 CONSTANT; 4-7 reserved and refused in S-3a}; `UINT8 present` + `UINT16 opcode` iff 1 (OPERATOR only); `LIST<VERSION_ID> operands` (semantic order); `UINT8 present` + `VERSION_ID input_name` iff 1 (INPUT only); `UINT8 present` + `BINARY64_BITS` iff 1 (CONSTANT only, finite). All of this is the plan 4.7 O3 grammar with the two header bytes added, so S-3a does not need S-3b to change it.

### 3.2 Numbering (N1, recommended; unadopted)
Codes 1-25 in the order the Annex V1.1 overlay and the repository record (ADD 1 through FIXED_DOT 25), 0 reserved. S-3a accepts 1-15; 16-25 are assigned and refused until S-3b. Only numbers 1-25 are fixed by this proposal; the source supplies the names, not the numbers.

### 3.3 Hash and migration (program)
Adopting N1 and O3 replaces the sorted-key JSON program hash: every program hash regenerates once with the other b1/b2 objects; the manifest field PROGRAM_CAPABILITY_DECLARATIONS binds program refs by canonical bytes and is unaffected structurally.

### 3.4 SELECT and CASE: one recommended interpretation, labelled alternatives
The source writes the item as `SELECT/CASE` with the words "declared bounded branches only"; no source states that CASE is a distinct operator and no source gives a multi-branch priority rule.
- **Recommendation R-C1 (requires Spec confirmation, not adopted automatically):** the operator table has SELECT only. A multi-way selection is expressed as nested SELECT nodes; each SELECT node counts once toward MAX_BRANCH_COUNT. The word CASE denotes this idiom, not an opcode. Effect: no code 26; no tie rule needed (nesting order is the priority and is explicit in the node graph).
- **Alternative R-C2:** CASE is a separate member (code 26), variadic `(c1, v1, ..., cn, vn, default)` with first-true priority; needs a variadic arity rule, a count rule for MAX_BRANCH_COUNT (n) and a tie rule (first true wins). Larger grammar; changes opcode-set equality vectors.
- **Alternative R-C3:** keep CASE refused and say so in the table (recommended fallback if Spec cannot confirm R-C1 quickly). Effect: none on SELECT.
This replaces the earlier P-01c "alias" recommendation, which is withdrawn as stated there: it presumed R-C1 and presented it as the recommendation without the alternatives table.

### 3.5 Shaped operand typing (S-3b proposal; refused in S-3a)
Value types add VEC(n) for FIXED_VECTOR_BINARY64 and MAT(r,c) for FIXED_MATRIX_BINARY64 with the dimensions known statically (from the bound state schema or from a constant). No broadcast: a scalar and a vector never mix (the source: shape mismatch fails closed). Rules: 16-19 VECTOR_ELEMENTWISE_{ADD, SUBTRACT, MULTIPLY, DIVIDE_GUARDED}: both operands VEC(n) with equal n, result VEC(n); 20-23 MATRIX_ELEMENTWISE_*: both MAT(r,c) equal, result MAT(r,c); 24 FIXED_SUM: one VEC(n), result F64, accumulation ascending index from canonical +0, sequential ADD only; 25 FIXED_DOT: two VEC(n) equal n, result F64, each product rounded first then sequentially added, no FMA, no reassociation (Annex V1.1 rule 7). Not admitted: general matmul, transpose, inverse, solve, element extraction, reshape, vector-from-scalars (the source lists no such operator, so a vector can only originate from a state read, an input of vector type or a vector constant). The existing module `stage_a/composer/expression/typed_shapes.py` already implements these operations and refuses the nodes in `schema.py`.

### 3.6 State-component addressing (S-3b proposal)
The Annex defines STATE_COMPONENTS (name, type, rank, dimensions, invariant ref, published) and the STATE_TUPLE (all components in schema order) but defines no way for a program to name a component. Proposal: node kind 4 `STATE_READ` (presence + `VERSION_ID component_name`, must exist in the bound STATE_SCHEMA; its type is the component's declared type) reads the PREDECESSOR state at this step; kind 5 `VECTOR_CONSTANT` (`UINT32 n` then n BINARY64_BITS) and kind 6 `MATRIX_CONSTANT` (`UINT32 r`, `UINT32 c`, row-major r*c BINARY64_BITS), all finite; kind 7 reserved. Header OUTPUT_MODE 2 STATE_OUTPUTS: the program output is `LIST<{VERSION_ID component_name, VERSION_ID node_id}>` ascending by component name, exactly one entry per state component, each node's type equal to the component's type; the header STATE_SCHEMA_VERSION presence byte is 1. A projection program keeps OUTPUT_MODE 1 (single F64, the published projection) and may use STATE_READ over the updated state when the manifest says so (that data-flow choice, previous versus updated state, is a Spec choice: recommended predecessor state for transitions and the NEW state for projections, alternative predecessor for both). Alternative A-FLAT: one output node producing a single flattened vector; rejected because it needs a flatten/convention the Annex does not state.

### 3.7 Ceiling semantics (design) versus ceiling values (external)
The seven ceiling NAMES are source-defined and bound by a governed RESOURCE_CEILING_REF; no default is accepted. **VALUES are external governed inputs and are not proposed.** The COUNTING semantics are design work and are proposed here:
| Ceiling | Recommended counting rule | Alternative | Note |
|---|---|---|---|
| MAX_OPCODE_COUNT_PER_PROGRAM | number of OPERATOR nodes | all nodes (today's code counts every node) | recommended rule changes today's prototype count; the landing must update `ceilings.py` and its tests |
| MAX_BRANCH_COUNT | number of SELECT nodes (R-C1) | plus CASE arms under R-C2 | |
| MAX_VECTOR_LENGTH | maximum n over every VEC(n) in the program and its bound state schema | state only | |
| MAX_MATRIX_ROWS, MAX_MATRIX_COLS | maximum r, maximum c over every MAT(r,c) | | |
| MAX_STATE_ELEMENTS | sum over STATE_COMPONENTS of 1 (scalar), n (vector), r*c (matrix), computed in unbounded integers and compared before allocation; state only | state plus intermediate working values | the name says state; the alternative needs a working-set rule |
| MAX_REDUCTION_LENGTH | n of the longest FIXED_SUM or FIXED_DOT operand | | |
Declared ceilings that are absent, zero or a default are refused (Annex rule 6). Counting rules are checked at certification, before any evaluation.

## 4. What this makes fully specified, and what it does not
(R69: S-3a also needs the scalar ceiling counting rules of 3.7 for MAX_OPCODE_COUNT_PER_PROGRAM and MAX_BRANCH_COUNT; see R69 section 4.) After adoption of D-7, D-3 and the section 2.1, 2.3, 2.4 and 3.1-3.4 recommendations (or the Spec's recorded alternatives), S-3a has no remaining implementer choice except the supplied vocabularies and the external ceiling values (which only affect which programs certify, not the bytes). S-3b additionally needs the adoption of 3.5-3.7 and the data-flow choice in 3.6. REF-family codes (DG-01b) remain a dependency for any field that is an opaque byte string here.

## 5. Clause-to-check matrix (existing evidence versus checks to be written at landing)
| Check | Clause | Evidence today | At landing |
|---|---|---|---|
| X-01 S-3a goldens unchanged when S-3b enabled | 1 | none | NEW golden pair |
| X-02 header OUTPUT_MODE 2 or presence 1 refused in S-3a | 3.1 | none | NEW negatives |
| X-03 node kinds 4-7 refused in S-3a | 3.1 | `schema.UNKNOWN_OPCODE` refuses prototype kinds | NEW per kind |
| X-04 opcode-set equality (extra, missing, unknown, duplicate) | 3.2 | `test_r12_sqe_opset`, `test_r56_capability_sets_exact` over JSON identities | re-run over the new bytes |
| X-05 scalar typing: BOOL not arithmetic, not output | 3.1 | `test_r45_select_compare`, `test_r46_lazy_parity` | unchanged semantics, new bytes |
| X-06 lazy-select reachability and untaken-branch domain failures | 3.4 | `test_r46_lazy_parity`, `test_r47_select_incremental` | unchanged |
| X-07 finite-constant check before evaluation | 3.1 | evaluator `check_constants` tests | new bytes |
| X-08 R-C1 nested SELECT counts per node | 3.4, 3.7 | none | NEW |
| X-09 shape mismatch fails closed, FIXED_SUM/DOT order and no FMA | 3.5 | `test_r46_typed_shapes` (unwired module) | S-3b wiring tests |
| X-10 STATE_READ unknown component refused; output set equals schema | 3.6 | none | NEW (S-3b) |
| X-11 each ceiling counting rule and refusal when absent | 3.7 | `test_r12_ceilings` (current counting) | NEW (counting changes) |
| X-12 EVENT_RECORD groups V-E1..V-E6 | 2.3 | `test_r43_event_context_store`, `test_r14_event_causality` cover resolver semantics, not bytes | NEW codec tests |
| X-13 DAILY record V-D1..V-D6 | 2.4 | `test_r46_event_context_correction`, `test_r56_walk_c_news_hub` | NEW codec tests |
| X-14 object round-trip, presence-flag and unknown-enum refusal | 2 | `test_schema_annex` (Annex objects), Registry candidate codec tests | NEW per object |
| X-15 independent oracle re-derivation | all | none | Manager/Codex act (inputs prepared, P-18d) |

## 6. Hash and migration summary
Replaces: sorted-key JSON candidate codecs for Observation, FINAL identity, snapshot manifest, H1, Event/Context objects and programs. Regenerates: every candidate hash derived from them, once, with D-3 values; the Registry golden bytes only if D-3 changes values. Unchanged: Annex objects already byte-specified (manifest, rows, transitions), the Registry candidate codecs, receipts of prior runs (they are history). Legacy data written under the JSON candidates carries the labelled provisional marker and is not migrated; there is no production data.
