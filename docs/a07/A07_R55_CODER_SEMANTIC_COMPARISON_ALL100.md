# A07 ALL100 qualifiers — Coder semantic comparison (R55)

Status: Coder reading, scoped finding pending independent review. CODER FINDING != SALIX DECISION. No qualifier is awarded; all 100 remain UR / QUALIFIED false. No governing-source text is copied: sources cited by paragraph number only (MLCore native paragraph N = pN; current controlling = p1–p459) and by artifact ID.

## Evidence floor
- DERIVATION_CLASS: INDEPENDENTLY_DERIVED for the class/gap/recommendation columns (each of the 100 packets read by Coder: qualifier wording, historical source, controlling MLCore paragraphs, V235 oracle text); R52 class column is carried from the committed R52 record for comparison only.
- EXACT_INPUTS: V232 finite-41-unit residual (100 qualifier_dispositions), V235 crosswalk (manager_comparisons[unit].positive_negative_test.canonical_text), MLCore native paragraph file (1692 lines), docs/a07/V232_26S_R52_PROPOSED_DISPOSITION_RECORD.csv.
- METHOD: per qualifier, read wording → read cited and token-searched paragraphs in p1–459 → read oracle → assign class → state gap/missing input/role/recommendation. Token searches (present in p1–459 vs only after 459) are string presence only, not absence proof of meaning.
- REPRODUCIBLE_BY_MANAGER: YES for CSV generation from the CSV's own columns; the class judgements are reviewer judgement and require independent review.

## Result counts (Coder class)
- ABSENT_IN_CURRENT_1-459: 3
- COVERED: 48
- LINEAGE_ONLY_AFTER_459: 5
- NOT_A_NORMATIVE_CLAUSE: 4
- PARTIAL: 40
- Coder class agrees with R52 class: 82 / 100; differs: 18

## Rows where Coder class differs from R52 class

Note: the agreement count is a coarse label match. Rows 4, 5, 7, 9, 36 differ only in label vocabulary (same substance as R52); rows 15, 19, 23, 25, 27, 33, 38, 39, 51, 55, 60, 84, 95 are substantive differences of degree or kind, stated in the table.

| # | unit/q | Coder | R52 | note |
|---|---|---|---|---|
| 4 | NL-0225 q1 | NOT_A_NORMATIVE_CLAUSE | PROCESS_OR_BINDING_NOTE | process notes superseded; oracle tests freeze/reopen authority, not a domain list |
| 5 | NL-0263 q1 | NOT_A_NORMATIVE_CLAUSE | PROCESS_OR_BINDING_NOTE | process notes superseded; oracle tests freeze/reopen authority, not a domain list |
| 7 | NL-0087 q2 | ABSENT_IN_CURRENT_1-459 | HISTORY_ONLY_GAP | no oracle for PERFORMANCE_WHEN_PREDICTING |
| 9 | NL-0180 q1 | COVERED | REPLACED_EXPLICITLY | mutable lifecycle state explicitly replaced; revoked≠superseded retained |
| 15 | NL-0184 q2 | PARTIAL | NOT_ESTABLISHED | per-use cache validation not established (D26) |
| 19 | NL-0030 q2 | LINEAGE_ONLY_AFTER_459 | CONTAINER_ONLY | resolved-through identity absent in 1-459 |
| 23 | NL-0038 q2 | COVERED | PARTIAL | covered; storage/export distinctness only in scorecard |
| 25 | NL-0056 q1 | PARTIAL | PROPOSED_WORDING_ONLY | selective/versioned/validated covered; raw-observation retention and redundancy testing absent (differs from R |
| 27 | NL-0056 q3 | COVERED | PARTIAL | document-level ownership only |
| 33 | NL-0076 q1 | COVERED | PARTIAL | covered/partial |
| 36 | NL-0076 q4 | ABSENT_IN_CURRENT_1-459 | SELF_ADMITTED_RESIDUAL | no anchor in 1-459 |
| 38 | NL-0078 q2 | LINEAGE_ONLY_AFTER_459 | PARTIAL | lineage-only |
| 39 | NL-0078 q3 | LINEAGE_ONLY_AFTER_459 | HISTORY_STRENGTHENER_UNRESOLVED | oracle states rejection when no defensible boundary; current paragraphs give causally governed missing/stale/i |
| 51 | NL-0113 q2 | LINEAGE_ONLY_AFTER_459 | CONTAINER_ONLY | no current wording |
| 55 | NL-0126 q3 | PARTIAL | WORDING_CARRIES | p203 says no reopen now; Owner-governed reopen path wording is carried by V235 but its ranges omit p203 (ancho |
| 60 | NL-0162 q3 | LINEAGE_ONLY_AFTER_459 | PARTIAL_LINEAGE_ONLY | compatibility-contract exception only in lineage |
| 84 | NL-0223 q2 | PARTIAL | WORDING_DIVERGES_FROM_HISTORICAL_MUST | dynamic trust resolution replaces mandatory annotation (wording diverges from historical MUST) |
| 95 | NL-0258 q1 | PARTIAL | COVERED_BY_PROPOSED | epoch/watermark present; resolver-level minimum fields not enumerated |

## Cross-cutting findings
1. Oracle gaps (add a case, Manager as oracle author): rows 20–21 (lagged replica/stale answer), 98 (resolver/index lag injection).
2. Anchor/wording defects: row 55 (V235 ranges omit p203), row 89 (V235 wording omits forecast timestamp+instrument although p405–p424 state it).
3. Owner-choice rows: 84, 85, 88 (annotation vs dynamic trust resolution, linked to NL-0223); row 50 (self-containment confirmation).
4. Tokens present only after p459 (lineage region): POCKET_SUPPORT_STATE, ARTIFACT_INSTRUMENT_SCOPE, POOLED_MODEL_CLASS, DERIVED_FROM_REVOKED_GENERATION_ID, CONTRIBUTOR_LATER_REVOKED, EVENT_TS, ASOF_TS_RECONSTRUCTED. Any tracker code that treats them as current field names would be inventing grammar (D13); none is invented here.
5. Row 25 differs from R52 ('no anchor'): Coder finds p253 covers selective/versioned/validated; retention/redundancy remain absent → PARTIAL.
6. Rows 4–5, 49, 85 are not independent normative clauses.

## Full per-qualifier record
See `V232_26S_R55_CODER_SEMANTIC_COMPARISON_ALL100.csv` (columns: wording, historical source key, V235 disposition/family, oracle canonical text, Coder class, controlling paragraphs, oracle coverage, equivalence gap, missing input, source-owner ROLE, recommendation, R52 class, agreement, award).

## Not closed
Equivalence of every qualifier to the historical source remains UR. A07/COVERAGE OPEN; A07/P12/N2 UNSATISFIED; no award, no qualification, no gate cleared by this document.

| # | unit q | Coder class | paragraphs | gap | missing input | ROLE | recommendation |
|---|---|---|---|---|---|---|---|
| 1 | NL-0098 q1 | PARTIAL | p296 | oracle tests model-identity swap; does not test a causal-generation-method statement | UPSTREAM_MODEL_VERSION as a distinct field; causal-generation-method statement | Source owner (MLCore author/Owner) | Strengthener decision; keep UR |
| 2 | NL-0098 q2 | PARTIAL | p296 | oracle tests model-identity swap; does not test a causal-generation-method statement | UPSTREAM_MODEL_VERSION as a distinct field; causal-generation-method statement | Source owner (MLCore author/Owner) | Strengthener decision; keep UR |
| 3 | NL-0098 q3 | PARTIAL | p296 | oracle tests model-identity swap; does not test a causal-generation-method statement | UPSTREAM_MODEL_VERSION as a distinct field; causal-generation-method statement | Source owner (MLCore author/Owner) | Strengthener decision; keep UR |
| 4 | NL-0225 q1 | NOT_A_NORMATIVE_CLAUSE | none | process notes superseded; oracle tests freeze/reopen authority, not a domain list | none | Manager | Record as superseded process note; no clause |
| 5 | NL-0263 q1 | NOT_A_NORMATIVE_CLAUSE | none | process notes superseded; oracle tests freeze/reopen authority, not a domain list | none | Manager | Record as superseded process note; no clause |
| 6 | NL-0087 q1 | COVERED | p333,p326,p330 | oracle tests threshold tuning/hidden events; coverage/abstention reportable | none | none | Equivalence UR pending independent review |
| 7 | NL-0087 q2 | ABSENT_IN_CURRENT_1-459 | none (token only in lineage region) | no oracle for PERFORMANCE_WHEN_PREDICTING | current-source statement or explicit history-only decision | Source owner | History-only decision or restore delta |
| 8 | NL-0087 q3 | COVERED | p274 | selection/exposure stated | none | none | Equivalence UR |
| 9 | NL-0180 q1 | COVERED | p297,p298 | mutable lifecycle state explicitly replaced; revoked≠superseded retained | none | none | Equivalence UR |
| 10 | NL-0180 q2 | COVERED | p297,p298 | mutable lifecycle state explicitly replaced; revoked≠superseded retained | none | none | Equivalence UR |
| 11 | NL-0180 q3 | PARTIAL | p299-p302 | seven-service load-vs-serve not proven (D26) | per-service load/serve contract | Source owner | Strengthener decision |
| 12 | NL-0180 q4 | PARTIAL | p302 | fail-closed present; alert duty absent (D24) | alert duty statement | Source owner | Strengthener decision |
| 13 | NL-0180 q5 | COVERED | p303,p318 | forensic read-only covered | none | none | Equivalence UR |
| 14 | NL-0184 q1 | COVERED | p309,p311,p316,p318 | covered | none | none | Equivalence UR |
| 15 | NL-0184 q2 | PARTIAL | p310 | per-use cache validation not established (D26) | per-use cache-validation rule | Source owner | Strengthener decision |
| 16 | NL-0184 q3 | PARTIAL | p310 | per-use cache validation not established (D26) | per-use cache-validation rule | Source owner | Strengthener decision |
| 17 | NL-0184 q4 | COVERED | p309,p311,p316,p318 | covered | none | none | Equivalence UR |
| 18 | NL-0030 q1 | PARTIAL | p319 | partial | resolved-through identity statement | Source owner | Strengthener decision |
| 19 | NL-0030 q2 | LINEAGE_ONLY_AFTER_459 | container only | resolved-through identity absent in 1-459 | resolved-through identity | Source owner | Incorporation decision |
| 20 | NL-0034 q1 | COVERED | p361 | held-back test covered; oracle lacks lagged-replica/stale-answer case | oracle case for lagged replica/stale answer | Manager (oracle author) | Add oracle case; keep UR |
| 21 | NL-0034 q2 | COVERED | p361 | held-back test covered; oracle lacks lagged-replica/stale-answer case | oracle case for lagged replica/stale answer | Manager (oracle author) | Add oracle case; keep UR |
| 22 | NL-0038 q1 | COVERED | p326,p327,p330 | covered; storage/export distinctness only in scorecard | none | none | Equivalence UR |
| 23 | NL-0038 q2 | COVERED | p326,p327,p330 | covered; storage/export distinctness only in scorecard | none | none | Equivalence UR |
| 24 | NL-0042 q1 | COVERED | p203 | covered | none | none | Equivalence UR |
| 25 | NL-0056 q1 | PARTIAL | p253 | selective/versioned/validated covered; raw-observation retention and redundancy testing absent (differs from R52 'no anchor') | retention/redundancy statement | Source owner | Strengthener decision |
| 26 | NL-0056 q2 | PARTIAL | p424 (28: payload only) | partial | full field/semantic statement | Source owner | Strengthener decision |
| 27 | NL-0056 q3 | COVERED | p47,p51 | document-level ownership only | none | none | Equivalence UR |
| 28 | NL-0063 q1 | PARTIAL | p424 (28: payload only) | partial | full field/semantic statement | Source owner | Strengthener decision |
| 29 | NL-0065 q1 | COVERED | p250 | covered; oracle rename-only | none | none | Equivalence UR |
| 30 | NL-0073 q1 | COVERED | p391 | covered | none | none | Equivalence UR |
| 31 | NL-0073 q2 | COVERED | p391 | covered | none | none | Equivalence UR |
| 32 | NL-0073 q3 | PARTIAL | none specific | diversity-by-target/model class not stated | statement of diversity rule | Source owner | Strengthener decision |
| 33 | NL-0076 q1 | COVERED | p250,p379 | covered/partial | none | none | Equivalence UR |
| 34 | NL-0076 q2 | COVERED | p250,p379 | covered/partial | none | none | Equivalence UR |
| 35 | NL-0076 q3 | PARTIAL | p128,p168 | partial | completeness of statement | Source owner | Strengthener decision |
| 36 | NL-0076 q4 | ABSENT_IN_CURRENT_1-459 | none | no anchor in 1-459 | current-source statement | Source owner | Incorporation or history-only decision |
| 37 | NL-0078 q1 | COVERED | p247 | covered | none | none | Equivalence UR |
| 38 | NL-0078 q2 | LINEAGE_ONLY_AFTER_459 | lineage only | lineage-only | incorporation decision | Source owner | Incorporation decision |
| 39 | NL-0078 q3 | LINEAGE_ONLY_AFTER_459 | none in 1-459 (exclusion rule lineage-only) | oracle states rejection when no defensible boundary; current paragraphs give causally governed missing/stale/imputed states only | incorporation decision for exclusion rule | Source owner | Incorporation decision; keep UR |
| 40 | NL-0079 q1 | PARTIAL | p236,p237,p239 | fitted artifacts carry fit set; versioned contract for EVERY information-altering stage not stated | versioned-contract-per-stage statement | Source owner | Strengthener decision |
| 41 | NL-0079 q2 | PARTIAL | p250,p256 | composed intervals named; rejection of raw lookback/scalar maximum not stated | explicit rejection sentence | Source owner | Restore delta recommended |
| 42 | NL-0080 q1 | PARTIAL | p273,p346 | mutation/stress families named; three-way split (transparent/generated/held-back) not instantiated | three-family split statement | Source owner | Strengthener decision |
| 43 | NL-0080 q2 | COVERED | p174-p176 | exposure visible/versioned; oracle covers exposure ledger | none | none | Equivalence UR |
| 44 | NL-0080 q3 | ABSENT_IN_CURRENT_1-459 | none in 1-459 | scoped held-back pass claim has no controlling paragraph; oracle refuses 'untouched/universal' | controlling clause for scoped held-back pass | Source owner | Incorporation decision |
| 45 | NL-0096 q1 | COVERED | p265 | NO MODEL valid outcome; oracle boundary case covers | none | none | Equivalence UR |
| 46 | NL-0096 q2 | COVERED | p208,p211,p393 | no engine control / no forced profit covered | none | none | Equivalence UR |
| 47 | NL-0099 q1 | COVERED | p286 | INSUFFICIENT_EVIDENCE/no universal floor covered | none | none | Equivalence UR |
| 48 | NL-0099 q2 | PARTIAL | p286,p400 | POCKET_SUPPORT_STATE name and component list not in 1-459 (token after-459) | component list | Source owner | Strengthener decision |
| 49 | NL-0099 q3 | NOT_A_NORMATIVE_CLAUSE | none | source/target range difference inside mapping; not normative | none | Manager | Mark not-a-clause; no action |
| 50 | NL-0113 q1 | PARTIAL | p335,p336,p47 | both evidence kinds present; self-containment sentence absent | self-containment statement | Owner (confirmation) | Owner confirmation |
| 51 | NL-0113 q2 | LINEAGE_ONLY_AFTER_459 | none | no current wording | history-only decision | Source owner | History-only with disclosed effect |
| 52 | NL-0122 q1 | COVERED | p208-p211 | purpose/no control/Owner future authority covered; oracle denies undeclared edge | none | none | Equivalence UR |
| 53 | NL-0126 q1 | COVERED | p2,p203,p346 | no FW reopen now covered | none | none | Equivalence UR |
| 54 | NL-0126 q2 | COVERED | p225,p227,p228 | covered | none | none | Equivalence UR |
| 55 | NL-0126 q3 | PARTIAL | p203 | p203 says no reopen now; Owner-governed reopen path wording is carried by V235 but its ranges omit p203 (anchor mismatch) | re-anchor with explicit reopen path | Manager (anchor) | Re-anchor recommended |
| 56 | NL-0143 q1 | COVERED | p236,p404 | INSTRUMENT_ID covered; token ARTIFACT_INSTRUMENT_SCOPE only after 459 | none for INSTRUMENT_ID | none | Equivalence UR |
| 57 | NL-0143 q2 | PARTIAL | p241,p404 | missing-scope fails closed; ARTIFACT_INSTRUMENT_SCOPE not named | field name decision | Source owner | Strengthener decision |
| 58 | NL-0162 q1 | COVERED | p297-p299 | manifest integrity + latest lifecycle state eligible; covered | none | none | Equivalence UR |
| 59 | NL-0162 q2 | COVERED | p309,p310,p361 | same-snapshot rule covered | none | none | Equivalence UR |
| 60 | NL-0162 q3 | LINEAGE_ONLY_AFTER_459 | container only | compatibility-contract exception only in lineage | incorporation decision | Source owner | Incorporation decision |
| 61 | NL-0167 q1 | COVERED | p237,p239 | covered | none | none | Equivalence UR |
| 62 | NL-0167 q2 | PARTIAL | p241,p340 | mismatch fails closed; 'before EACH use' in sequential batch not stated | per-use rule | Source owner | Strengthener decision |
| 63 | NL-0174 q1 | COVERED | p240,p294 | separate class covered | none | none | Equivalence UR |
| 64 | NL-0174 q2 | PARTIAL | p260,p333,p334 | class visible in scorecard; artifact field/value set undefined (POOLED_MODEL_CLASS only after 459) | field and value set | Source owner | Strengthener decision (open Q03) |
| 65 | NL-0174 q3 | COVERED | p294,p340 | covered | none | none | Equivalence UR |
| 66 | NL-0186 q1 | PARTIAL | p323,p361 | immutable prospective record; record-level all-or-nothing not stated | atomicity statement | Source owner | Strengthener decision |
| 67 | NL-0186 q2 | PARTIAL | p310,p323,p324 | identity fields exist; mandatory field set unbound | field set | Source owner | Strengthener decision |
| 68 | NL-0186 q3 | PARTIAL | p361 | reader-side non-observation not stated | reader-side rule | Source owner | Strengthener decision |
| 69 | NL-0187 q1 | COVERED | p334 | covered | none | none | Equivalence UR |
| 70 | NL-0187 q2 | PARTIAL | p333 | Owner-review minimum, not a field on EVERY displayed contribution | 'every' statement | Source owner | Strengthener decision |
| 71 | NL-0199 q1 | COVERED | p316 | covered | none | none | Equivalence UR |
| 72 | NL-0199 q2 | COVERED | p303,p318 | covered | none | none | Equivalence UR |
| 73 | NL-0199 q3 | PARTIAL | p315,p316 | replay/reconciliation bound to recorded identity; forensic audit binding not stated | audit binding sentence | Source owner | Strengthener decision |
| 74 | NL-0200 q1 | COVERED | p324 | covered | none | none | Equivalence UR |
| 75 | NL-0200 q2 | PARTIAL | p324 | 'governed identity' only; five-field minimum and global uniqueness not stated | field minimum | Source owner | Strengthener decision |
| 76 | NL-0200 q3 | COVERED | p328 | covered | none | none | Equivalence UR |
| 77 | NL-0220 q1 | COVERED | p304,p305 | covered (field name after 459) | none | none | Equivalence UR |
| 78 | NL-0220 q2 | PARTIAL | p304 | ancestry and scope stated; minimum lineage field set absent | field set | Source owner | Restore delta recommended |
| 79 | NL-0220 q3 | PARTIAL | p303 | read-only audit mode; no-laundering sentence absent (p304-p305 partially cover) | explicit sentence | Source owner | Strengthener decision |
| 80 | NL-0221 q1 | COVERED | p304 | covered | none | none | Equivalence UR |
| 81 | NL-0221 q2 | PARTIAL | p304 | review stated; recording original reason and removed/irrelevant/remediated finding not stated | record fields | Source owner | Restore delta recommended |
| 82 | NL-0221 q3 | COVERED | p304,p305 | covered | none | none | Equivalence UR |
| 83 | NL-0223 q1 | COVERED | p298,p323 | append-only ledger + immutable records; covered | none | none | Equivalence UR |
| 84 | NL-0223 q2 | PARTIAL | p319 | dynamic trust resolution replaces mandatory annotation (wording diverges from historical MUST) | Owner choice: annotation vs dynamic | Owner | Owner decision |
| 85 | NL-0224 q1 | NOT_A_NORMATIVE_CLAUSE | p319,p361 | inherits 0223; not independent | Owner choice as 0223 | Owner | Resolve with 0223 |
| 86 | NL-0242 q1 | PARTIAL | p319,p333 | stale views cannot masquerade; per-artifact freshness carrier not required | carrier requirement | Source owner | Strengthener decision |
| 87 | NL-0242 q2 | COVERED | p298,p319 | covered | none | none | Equivalence UR |
| 88 | NL-0242 q3 | PARTIAL | p316,p319 | dynamic read is alternative mechanism; equivalence needs decision | Owner choice as 0223 | Owner | Owner decision |
| 89 | NL-0249 q1 | COVERED | p405-p424 | forecast timestamp + instrument identity in payload; V235 wording does not state it (wording correction) | V235 wording correction | Manager | Wording correction |
| 90 | NL-0249 q2 | PARTIAL | p424 | target/horizon in payload; source-event and knowledge-time composition not stated | composition statement | Source owner | Strengthener decision |
| 91 | NL-0249 q3 | COVERED | p313,p316 | covered | none | none | Equivalence UR |
| 92 | NL-0250 q1 | PARTIAL | p310,p313,p316 | crash-before-snapshot covered; redelivery/catch-up/backlog not named | path enumeration | Source owner | Strengthener decision |
| 93 | NL-0250 q2 | COVERED | p299,p310,p313 | covered | none | none | Equivalence UR |
| 94 | NL-0250 q3 | COVERED | p298,p313 | covered | none | none | Equivalence UR |
| 95 | NL-0258 q1 | PARTIAL | p298,p319 | epoch/watermark present; resolver-level minimum fields not enumerated | field enumeration | Source owner | Strengthener decision |
| 96 | NL-0258 q2 | PARTIAL | p319 | resolver's own resolved-through version not stated | resolved-through version | Source owner | Restore delta recommended |
| 97 | NL-0258 q3 | PARTIAL | p319 | caller-determinable coverage unbound | coverage rule | Source owner | Strengthener decision |
| 98 | NL-0262 q1 | COVERED | p319,p361 | family named; oracle does not inject resolver/index lag | oracle case | Manager (oracle author) | Add oracle case |
| 99 | NL-0262 q2 | COVERED | p319,p333 | covered | none | none | Equivalence UR |
| 100 | NL-0266 q1 | PARTIAL | p313 | slice completeness gate present; how ledger proves closure unbound | closure-proof statement | Source owner | Strengthener decision |
