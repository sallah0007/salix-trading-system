# A07 ALL100 qualifiers — Coder semantic comparison (R55)

Status: Coder reading, scoped finding pending independent review. CODER FINDING != SALIX DECISION. No qualifier is awarded; all 100 remain UR / QUALIFIED false. No governing-source text is copied: sources cited by paragraph number only (MLCore native paragraph N = pN; current controlling = p1–p459) and by artifact ID.

## Evidence floor
- DERIVATION_CLASS: INDEPENDENTLY_DERIVED for the class/gap/recommendation columns (each of the 100 packets read by Coder: qualifier wording, historical source, controlling MLCore paragraphs, V235 oracle text); R52 class column is carried from the committed R52 record for comparison only.
- EXACT_INPUTS: V232 finite-41-unit residual (100 qualifier_dispositions), V235 crosswalk (manager_comparisons[unit].positive_negative_test.canonical_text), MLCore native paragraph file (1692 lines), docs/a07/V232_26S_R52_PROPOSED_DISPOSITION_RECORD.csv.
- METHOD: per qualifier, read wording → read cited and token-searched paragraphs in p1–459 → read oracle → assign class → state gap/missing input/role/recommendation. Token searches (present in p1–459 vs only after 459) are string presence only, not absence proof of meaning.
- REPRODUCIBLE_BY_MANAGER: YES for CSV generation from the CSV's own columns; the class judgements are reviewer judgement and require independent review.

## Result counts (Coder class)
- ABSENT_IN_CURRENT_1-459: 3
- COVERED: 43
- LINEAGE_ONLY_AFTER_459: 5
- NOT_A_NORMATIVE_CLAUSE: 4
- PARTIAL: 45
- Coder class agrees with R52 class: 79 / 100; differs: 21

## Rows where Coder class differs from R52 class

| # | unit/q | Coder | R52 | note |
|---|---|---|---|---|
| 4 | NL-0225 q1 | NOT_A_NORMATIVE_CLAUSE | PROCESS_OR_BINDING_NOTE | process notes superseded; oracle tests freeze/reopen authority, not a domain list |
| 5 | NL-0263 q1 | NOT_A_NORMATIVE_CLAUSE | PROCESS_OR_BINDING_NOTE | process notes superseded; oracle tests freeze/reopen authority, not a domain list |
| 7 | NL-0087 q2 | ABSENT_IN_CURRENT_1-459 | HISTORY_ONLY_GAP | no oracle for PERFORMANCE_WHEN_PREDICTING |
| 9 | NL-0180 q1 | COVERED | REPLACED_EXPLICITLY | mutable lifecycle state explicitly replaced; revoked≠superseded retained |
| 15 | NL-0184 q2 | PARTIAL | NOT_ESTABLISHED | per-use cache validation not established (D26) |
| 19 | NL-0030 q2 | LINEAGE_ONLY_AFTER_459 | CONTAINER_ONLY | resolved-through identity absent in 1-459 |
| 20 | NL-0034 q1 | PARTIAL | COVERED_BY_PROPOSED | general architecture adversarial family and freshness duty are covered; the qualifier's extra conditions (REQU |
| 21 | NL-0034 q2 | PARTIAL | COVERED_BY_PROPOSED | general architecture adversarial family and freshness duty are covered; the qualifier's extra conditions (REQU |
| 25 | NL-0056 q1 | PARTIAL | PROPOSED_WORDING_ONLY | selective/versioned/validated covered; raw-observation retention and redundancy testing absent (differs from R |
| 27 | NL-0056 q3 | COVERED | PARTIAL | p56 states the functional boundary; oracle covers persisting a reusable private transform as an ML shadow libr |
| 33 | NL-0076 q1 | COVERED | PARTIAL | covered/partial |
| 36 | NL-0076 q4 | ABSENT_IN_CURRENT_1-459 | SELF_ADMITTED_RESIDUAL | no anchor in 1-459 |
| 38 | NL-0078 q2 | LINEAGE_ONLY_AFTER_459 | PARTIAL | lineage-only |
| 39 | NL-0078 q3 | LINEAGE_ONLY_AFTER_459 | HISTORY_STRENGTHENER_UNRESOLVED | oracle states rejection when no defensible boundary; current paragraphs give causally governed missing/stale/i |
| 51 | NL-0113 q2 | LINEAGE_ONLY_AFTER_459 | CONTAINER_ONLY | no current wording |
| 55 | NL-0126 q3 | PARTIAL | WORDING_CARRIES | p203 says no reopen now; Owner-governed reopen path wording is carried by V235 but its ranges omit p203 (ancho |
| 60 | NL-0162 q3 | LINEAGE_ONLY_AFTER_459 | PARTIAL_LINEAGE_ONLY | compatibility-contract exception only in lineage |
| 84 | NL-0223 q2 | PARTIAL | WORDING_DIVERGES_FROM_HISTORICAL_MUST | dynamic trust resolution (p319) replaces the mandatory annotation; wording diverges from the historical MUST |
| 89 | NL-0249 q1 | PARTIAL | COVERED_BY_PROPOSED | payload fields FORECAST_TS/INSTRUMENT_ID in the applicable payload list do not by themselves establish the gov |
| 95 | NL-0258 q1 | PARTIAL | COVERED_BY_PROPOSED | epoch/watermark present; resolver-level minimum fields not enumerated |
| 98 | NL-0262 q1 | PARTIAL | COVERED_BY_PROPOSED | general architecture adversarial family and freshness duty are covered; the qualifier's extra conditions (REQU |

## Cross-cutting findings
1. Rows 20, 21, 98 (root review correction): p361 names only a general adversarial test family and p319 a freshness duty; the REQUIRED / HELD-BACK / dedicated lag-injection / lagged-replica conditions are not established by any cited controlling source. Class PARTIAL. Adding an oracle case would not create the missing normative requirement.
2. Anchor/wording defects: row 55 (V235 ranges omit p203), row 89 (V235 wording omits forecast timestamp+instrument although p405–p424 state it).
3. Rows 84, 85, 88 (annotation vs dynamic trust resolution, NL-0223): reconcile with already-selected D19/D22 and pending effectiveness/D26 duties; NOT a fresh Owner choice; underlying obligation UR. Row 50 (self-containment confirmation) remains an Owner-reserved confirmation.
4. Tokens present only after p459 (lineage region): POCKET_SUPPORT_STATE, ARTIFACT_INSTRUMENT_SCOPE, POOLED_MODEL_CLASS, DERIVED_FROM_REVOKED_GENERATION_ID, CONTRIBUTOR_LATER_REVOKED, EVENT_TS, ASOF_TS_RECONSTRUCTED. Any tracker code that treats them as current field names would be inventing grammar (D13); none is invented here.
5. Row 25 differs from R52 ('no anchor'): Coder finds p253 covers selective/versioned/validated; retention/redundancy remain absent → PARTIAL.
6. Rows 4, 5, 49, 85 are reviewer-note labels only; the underlying unresolved historical-equivalence/programme obligations are not erased.

7. Citation corrections (root review of PR189): row 27 now cites p56; row 29 stale 'rename-only' withdrawn (oracle already has class/failure cases; residual = class-to-attempt binding sentence only; the lower-case class phrases are present at p250, p268, p333); row 43 adds p276. Row 23 (root review correction): COVERED withdrawn; PARTIAL with unresolved storage/export planes. Rows 1–3 now carry per-row gaps (upstream model/version; upstream train window/evidence class; upstream prediction ts + causal generation method). Row 89 PARTIAL: payload fields are not the trigger identity relation. Rows 84/85/88 reconcile with already-selected D19/D22 and pending effectiveness; no fresh Owner choice.

## Full per-qualifier record
See `V232_26S_R55_CODER_SEMANTIC_COMPARISON_ALL100.csv` (columns: wording, historical source key, V235 disposition/family, oracle canonical text, Coder class, controlling paragraphs, oracle coverage, equivalence gap, missing input, source-owner ROLE, recommendation, R52 class, agreement, award).

## Not closed
Equivalence of every qualifier to the historical source remains UR. A07/COVERAGE OPEN; A07/P12/N2 UNSATISFIED; no award, no qualification, no gate cleared by this document.

| # | unit q | Coder class | paragraphs | gap | missing input | ROLE | recommendation |
|---|---|---|---|---|---|---|---|
| 1 | NL-0098 q1 | PARTIAL | p296 (generation records its own model ID/version/hash); p404 | oracle tests omitted generation/fit/evidence identity and future-fitted upstream; p296 describes the CURRENT generation's own identity, which is not automatically upstream-bound metadata | relation binding UPSTREAM_MODEL_ID/UPSTREAM_MODEL_VERSION to a consumed upstream model (distinct from the consuming generation's own model ID/version) | Source owner | Name the upstream-model relation; keep UR |
| 2 | NL-0098 q2 | PARTIAL | p296 (training dataset/window identity, evidence class of the generation itself) | same: own-generation fields are not upstream-bound; oracle covers omission of fit/evidence identity only generically | relation binding UPSTREAM_TRAIN_WINDOW and UPSTREAM_EVIDENCE_CLASS to the consumed upstream artifact (window identity and evidence class of the upstream, not of the consumer) | Source owner | Name the upstream train-window/evidence-class relation; keep UR |
| 3 | NL-0098 q3 | PARTIAL | p296 (no causal-generation-method statement); p324 for event identity | no current statement binding UPSTREAM_PREDICTION_TS to the consumed upstream prediction, nor stating the causal generation method (e.g. out-of-fold vs refit); oracle covers future-fitted upstream but not the method statement | relation for UPSTREAM_PREDICTION_TS and a causal-generation-method statement | Source owner | Name the upstream prediction-time relation and method statement; keep UR |
| 4 | NL-0225 q1 | NOT_A_NORMATIVE_CLAUSE | none | process notes superseded; oracle tests freeze/reopen authority, not a domain list | none; label is a reviewer note: underlying unresolved historical-equivalence/programme obligation is NOT erased | Manager | Record as superseded process note; no clause |
| 5 | NL-0263 q1 | NOT_A_NORMATIVE_CLAUSE | none | process notes superseded; oracle tests freeze/reopen authority, not a domain list | none; label is a reviewer note: underlying unresolved historical-equivalence/programme obligation is NOT erased | Manager | Record as superseded process note; no clause |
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
| 20 | NL-0034 q1 | PARTIAL | p361 (general adversarial test family incl. stale caches); p319 (current-trust freshness duty) | general architecture adversarial family and freshness duty are covered; the qualifier's extra conditions (REQUIRED, HELD-BACK, dedicated artificial lag injection / lagged-replica stale-answer scenario) are not established by p361 or p319 | a controlling source stating the held-back/mandatory lag-injection test requirement. Adding an oracle case would not create that normative requirement | Source owner (ML source / Manager reconciliation) | Split functional family (covered) from the extra conditions (unresolved); no oracle addition substitutes for the missing source |
| 21 | NL-0034 q2 | PARTIAL | p361 (general adversarial test family incl. stale caches); p319 (current-trust freshness duty) | general architecture adversarial family and freshness duty are covered; the qualifier's extra conditions (REQUIRED, HELD-BACK, dedicated artificial lag injection / lagged-replica stale-answer scenario) are not established by p361 or p319 | a controlling source stating the held-back/mandatory lag-injection test requirement. Adding an oracle case would not create that normative requirement | Source owner (ML source / Manager reconciliation) | Split functional family (covered) from the extra conditions (unresolved); no oracle addition substitutes for the missing source |
| 22 | NL-0038 q1 | COVERED | p326,p327,p330 | covered; storage/export distinctness only in scorecard | none | none | Equivalence UR |
| 23 | NL-0038 q2 | PARTIAL | p326,p327,p330 (dispositions and separate visibility); p333 scorecard | dispositions/separate visibility supported; the qualifier's MECHANICALLY DISTINCT storage / evidence-analysis / dashboard / export / Owner-scorecard treatment is not established for storage and export planes | statement of mechanical distinctness for storage and export planes | Source owner | Bound the covered part (dispositions, visibility, scorecard); preserve unresolved storage/export planes |
| 24 | NL-0042 q1 | COVERED | p203 | covered | none | none | Equivalence UR |
| 25 | NL-0056 q1 | PARTIAL | p253 | selective/versioned/validated covered; raw-observation retention and redundancy testing absent (differs from R52 'no anchor') | retention/redundancy statement | Source owner | Strengthener decision |
| 26 | NL-0056 q2 | PARTIAL | p424 (28: payload only) | partial | full field/semantic statement | Source owner | Strengthener decision |
| 27 | NL-0056 q3 | COVERED | p56 (private ML-local transforms ML-owned; reusable/persistent/materialized/independently monitored/meaningful transforms cross the Tracker boundary); p47,p51 | p56 states the functional boundary; oracle covers persisting a reusable private transform as an ML shadow library, missing identity/time contract, and availability-as-predictive; no missing input from this reading (equivalence UR) | none | none | Equivalence UR |
| 28 | NL-0063 q1 | PARTIAL | p424 (28: payload only) | partial | full field/semantic statement | Source owner | Strengthener decision |
| 29 | NL-0065 q1 | COVERED | p167-p178 (family/multiplicity accounting); p274-p276 (p275 retains failures, actual search breadth, evidence exposures); p268 (confirmatory/exploratory evidence discipline); p333 (confirmatory/exploratory class in the Owner scorecard); p250 (confirmatory/exploratory status of candidate features); lower-case occurrences also at p259,p280,p381,p383,p400 (located, not read for this row) | STALE DESCRIPTIONS WITHDRAWN: (1) the stored oracle is not rename-only: it already tests omitted CONFIRMATORY/EXPLORATORY class and removal of failed/rejected attempts and carries explicit proposed (NOT RUN) boundary additions; (2) my earlier claim that the class labels do not occur in p1-459 was a case-sensitive search artefact: the lower-case source phrases are present. Remaining residual only: p275's ledger field list does not itself name the class, so the binding of the class to each research attempt record (versus discipline/scorecard/feature-status level) is not stated in one sentence | none new; no oracle repair and no new enum spelling demanded | Source owner (only if the class-to-attempt binding is judged to need an explicit sentence) | Equivalence UR; no new vocabulary request |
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
| 43 | NL-0080 q2 | COVERED | p174-p176 (cross-program exposure); p276 (exhaustible/versioned held-back families; repeated redesign after exposure consumes the generation) | exposure visible/versioned and repeated-redesign-consumes both stated; oracle covers exposure ledger and fresh generation | none | none | Equivalence UR |
| 44 | NL-0080 q3 | ABSENT_IN_CURRENT_1-459 | none in 1-459 | scoped held-back pass claim has no controlling paragraph; oracle refuses 'untouched/universal' | controlling clause for scoped held-back pass | Source owner | Incorporation decision |
| 45 | NL-0096 q1 | COVERED | p265 | NO MODEL valid outcome; oracle boundary case covers | none | none | Equivalence UR |
| 46 | NL-0096 q2 | COVERED | p208,p211,p393 | no engine control / no forced profit covered | none | none | Equivalence UR |
| 47 | NL-0099 q1 | COVERED | p286 | INSUFFICIENT_EVIDENCE/no universal floor covered | none | none | Equivalence UR |
| 48 | NL-0099 q2 | PARTIAL | p286,p400 | POCKET_SUPPORT_STATE name and component list not in 1-459 (token after-459) | component list | Source owner | Strengthener decision |
| 49 | NL-0099 q3 | NOT_A_NORMATIVE_CLAUSE | none | source/target range difference inside mapping; not normative | none; label is a reviewer note: underlying unresolved historical-equivalence/programme obligation is NOT erased | Manager | Mark not-a-clause; no action |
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
| 84 | NL-0223 q2 | PARTIAL | p319 | dynamic trust resolution (p319) replaces the mandatory annotation; wording diverges from the historical MUST | annotation-vs-dynamic equivalence determination under the selected D19/D22 records | Source owner / Manager reconciliation (selected D19/D22 and D26 duties pending effectiveness) | Reconcile with already-selected D19/D22 and pending effectiveness; underlying obligation stays UR; no fresh Owner choice or repeated approval ask |
| 85 | NL-0224 q1 | NOT_A_NORMATIVE_CLAUSE | p319,p361 | reviewer-note label only; the underlying NL-0223/NL-0224 annotation-vs-dynamic-trust historical-equivalence obligation stays UNRESOLVED (UR) and current trust requirements are retained | same as row 84; no obligation erased by the label | Source owner (pending effectiveness of selected D19/D22 and D26) | Resolve with 0223; label does not discharge the obligation |
| 86 | NL-0242 q1 | PARTIAL | p319,p333 | stale views cannot masquerade; per-artifact freshness carrier not required | carrier requirement | Source owner | Strengthener decision |
| 87 | NL-0242 q2 | COVERED | p298,p319 | covered | none | none | Equivalence UR |
| 88 | NL-0242 q3 | PARTIAL | p316,p319 | dynamic read is an alternative mechanism to immutability-plus-annotation; equivalence needs determination | same as row 84 | Source owner / Manager reconciliation (selected D19/D22 and D26 duties pending effectiveness) | Reconcile with row 84; no fresh Owner choice; obligation stays UR |
| 89 | NL-0249 q1 | PARTIAL | p405-p424 (payload field list, AS-APPLICABLE); p324 (deterministic event identity for shadow predictions) | payload fields FORECAST_TS/INSTRUMENT_ID in the applicable payload list do not by themselves establish the governed deterministic TRIGGER/event identity relation; p324 governs shadow prediction event identity, not forecast-trigger event identity | controlling binding of forecast-trigger causal event identity (trigger identity relation), same missing-minimum-identity-field pattern as row 75 | Source owner | Retain missing relation as partial; V235 wording correction still needed |
| 90 | NL-0249 q2 | PARTIAL | p424 | target/horizon in payload; source-event and knowledge-time composition not stated | composition statement | Source owner | Strengthener decision |
| 91 | NL-0249 q3 | COVERED | p313,p316 | covered | none | none | Equivalence UR |
| 92 | NL-0250 q1 | PARTIAL | p310,p313,p316 | crash-before-snapshot covered; redelivery/catch-up/backlog not named | path enumeration | Source owner | Strengthener decision |
| 93 | NL-0250 q2 | COVERED | p299,p310,p313 | covered | none | none | Equivalence UR |
| 94 | NL-0250 q3 | COVERED | p298,p313 | covered | none | none | Equivalence UR |
| 95 | NL-0258 q1 | PARTIAL | p298,p319 | epoch/watermark present; resolver-level minimum fields not enumerated | field enumeration | Source owner | Strengthener decision |
| 96 | NL-0258 q2 | PARTIAL | p319 | resolver's own resolved-through version not stated | resolved-through version | Source owner | Restore delta recommended |
| 97 | NL-0258 q3 | PARTIAL | p319 | caller-determinable coverage unbound | coverage rule | Source owner | Strengthener decision |
| 98 | NL-0262 q1 | PARTIAL | p361 (general adversarial test family incl. stale caches); p319 (current-trust freshness duty) | general architecture adversarial family and freshness duty are covered; the qualifier's extra conditions (REQUIRED, HELD-BACK, dedicated artificial lag injection / lagged-replica stale-answer scenario) are not established by p361 or p319 | a controlling source stating the held-back/mandatory lag-injection test requirement. Adding an oracle case would not create that normative requirement | Source owner (ML source / Manager reconciliation) | Split functional family (covered) from the extra conditions (unresolved); no oracle addition substitutes for the missing source |
| 99 | NL-0262 q2 | COVERED | p319,p333 | covered | none | none | Equivalence UR |
| 100 | NL-0266 q1 | PARTIAL | p313 | slice completeness gate present; how ledger proves closure unbound | closure-proof statement | Source owner | Strengthener decision |
