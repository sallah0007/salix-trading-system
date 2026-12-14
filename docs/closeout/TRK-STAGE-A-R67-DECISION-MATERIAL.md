# R67 decision-ready material (non-operative proposals; one package)

STATUS = CODER FINDING != SALIX DECISION; NO_STEP_AUTO_AUTHORIZES_THE_NEXT = TRUE. Every proposal below is NON-OPERATIVE until the named decider records it in the governed Drive record. Nothing here adopts a policy, assigns a code, appoints a principal, certifies a measurement or clears a hold. DERIVATION_CLASS = CODER_AUTHORED_READING; INDEPENDENTLY_DERIVED is claimed for nothing; REPRODUCIBLE_BY_MANAGER = YES (same repository files). Registry Batch 2, D-B/C coupling and SPENT changes stay held and are not chosen here. No measured threshold, provider evidence, principal identity or grant is invented: where one is needed, the exact fields and the responsible role are listed instead.

Reuse: this package extends, and does not replace, [the completion plan](TRK-STAGE-A-R57-TRACKER-COMPLETION-PLAN.md) sections 4.1-4.8 (D-1..D-16 register, D-7 worksheet 4.7, D-3 table 4.3). Where a proposal id says "plan 4.x" the plan text is the single scheme and this file adds only what the plan lacks. Part-level status is in [R67 part dispositions](TRK-STAGE-A-R67-PART-DISPOSITIONS.md).

## 0. Who decides what (kept apart)

| Role | Items |
|---|---|
| Spec / A02 owner | P-01a..d, P-02a..d, P-03a..b, P-05a, P-10, P-14e, plus Registry D-3, D-4, D-5, D-7 |
| Registry function owner | P-06a, P-06c, P-07, P-14a, P-15, Registry D-1 provider facts |
| Health owner | P-05b, P-08a..c |
| ML source owner | P-11a..d |
| Platform owner (evidence) | P-12a..c, P-17 |
| Owner (Sallah) only | P-16 appointments and grants, QC34 (P-18h), D-2 identity policy text |
| Manager (records) | P-04, P-06b, P-08d, P-09, P-11e, P-13, P-18a..j, D-1, D-6 |

No technical question is put to the Owner that a source or a concrete recommendation below settles.

## 1. Registry prerequisites D-1..D-5, D-7 and D-3 (decision form)

| ID | Choice | Alternatives | Recommendation | Consequence if adopted | Testable acceptance |
|---|---|---|---|---|---|
| D-1 | Atomic mechanism (plan 4.1, spec 2.2) | A one authority journal RAJ with one conditional append; B independent journals plus a multi-object conditional transaction (needs a provider primitive no source supplies); C keep HELD | A, recorded as a specification choice only; it does not release S-1 or S-2 | N becomes a projection at a common RAJ cut; one BASIS entry; any RAJ append moves the head (coarser invalidation); provider facts PA-1..PA-3 and EXT-1 still required before any qualified claim | Trace A/B/C vectors and RAJ-basis tests keep passing; a changed external anchor with an unchanged value refuses (EXT-1 negative) |
| D-2 | Identity policy clauses C1, C2, C3, C5, C6, E1, E4, E5 (plan 4.2) | per-clause alternatives in the plan table | Adopt C1 Builder-proposed ID128; C2 strict profile; C3 carrier display-only; C5 Registry-wide uniqueness; C6 version profile; E1 empty reusable set; E4 fail-closed default only; E5 synthetic only | Fixes Registry identity derivation inputs; legacy names classify as LEGACY_NONCONFORMING_IDENTIFIER | Per-clause refusal vectors; golden regenerated once |
| D-3 | Type/tag/REF assignments (plan 4.3) | keep candidate values; or assign others under a schema version | Assign the candidate values under schema version 1, except REF families for ENTRY_REF and AuthorityRef, which stay opaque until A02 names families | Golden bytes unchanged if candidate values kept | `test_r56_candidate_code_tables_pin` and Registry golden tests unchanged |
| D-4 | Ordered preimages of lookup_binding_digest, pins_digest, reader_context_digest (plan 4.4, spec 5.5) | none proposed beyond the spec | Adopt spec 5.5 | Adds three domain strings; pins' values stay I-ENV-1 | Trace B recomputation from frozen CCRB and result bytes |
| D-5 | Visibility sufficiency (plan 4.5) | policy equality plus coverage; or a richer relation stated by Spec | Policy equality plus coverage; current authorization stays a separate input | The HOLD `visibility_policy_sufficiency_beyond_scope_coverage` is removed only together with a test of the stated relation | Equality-mismatch and coverage-gap negatives |
| D-7 | b1+b2 layouts and grammar (plan 4.7) | O1-A Annex primitives; O1 TLV (not recommended); O2 source layouts (none found) | O1-A with N1 numbering; CASE as a separate member only if Spec confirms (P-01c); windowed constructs refused | Every candidate hash regenerates once with D-3 | Round-trip, hash-order, opcode-set equality negatives, seven ceiling refusals |
| D-3/D-7 coupling | One regeneration | two regenerations | Decide together | Single golden regeneration by `tools/r57_registry_golden.py` | Manifest drift tests |

**R68 CORRECTION (Manager finding R67-M1): the next sentence about D-7 and D-3 alone was too broad. Only the bounded subset S-3a of [the R68 specification proposal](TRK-STAGE-A-R68-S3-SPECIFICATION-PROPOSAL.md) is fully specified after the recommended choices; shaped-operand forms (S-3b) stay refused.** Becomes buildable after D-1..D-5 plus an explicit Batch 2 release: Batch 2 effect over a reference adapter (S-1). After D-7 and D-3 only: the S-3 landing of b1/b2 byte codecs (needs no provider). Held: Batch 2, D-B/C coupling and SPENT audit.

## 2. Proposals by part (each non-operative)

### P-01a
Numeric ENUM codes: adopt the declaration-order candidate in `stage_a/schema/candidate_code_tables.py` (0 reserved, append-only) under schema version 1. Alternative: source-supplied codes (none found). Evidence needed: Spec record naming the version. Hash consequence: none if candidate kept. Buildable after: typed-program serializer (P-01d).
### P-01b
REF_TYPE codes: keep the 30 candidate codes; add families for registry entry and authority references only when A02 names them. Alternative: assign now (rejected: no source names the families). Fields needed: family name, owning schema, version.
### P-01c
**SUPERSEDED by R68 specification 3.4 (alias recommendation withdrawn; R-C1 recommendation with R-C2 and R-C3 alternatives, none automatic).** Earlier text: Opcode numbering N1 (plan 4.7: 1 ADD .. 25 FIXED_DOT). Open choice: CASE as member 26 versus alias of SELECT. Recommendation: alias, with multi-branch priority left refused until Spec states a tie rule. Alternatives: separate member with first-true priority. Consequence of the alias: no new code, OPCODE_SET_USED unaffected.
### P-01d
Program grammar O3 (plan 4.7): fixed-order nodes by id, INPUT/CONSTANT/OPERATOR kinds, BINARY64_BITS constants, Kahn smallest-id order never entering a hash. Alternative O3-IDX (not recommended). Windowed constructs stay refused. Acceptance: Annex hash-order tests, extra/missing/unknown/duplicate opcode-set negatives, ceiling refusals.
### P-02a
Observation layout (plan 4.7 b1-1): nine fields as proposed there. Open: INSTRUMENT_ID/TIMEFRAME_ID as tokens or ID128. Recommendation: tokens inside Registry and Observation, with one explicit mapping table object if ID128 is ever required; no object holds both forms. Fields needed for a mapping: token, ID128, issuing authority, version.
### P-02b
FINAL_RESOLUTION identity (plan 4.7 b1-2): four fields in the stated order. Replace the labelled candidate hashes after adoption.
### P-02c
H1 CONSUMER_BINDING layout (plan 4.7 b1-4) with the coverage order stated there; PACKAGE_CLASS enum FW_PACKAGE, ML_PACKAGE, NEUTRAL_GOVERNED_PACKAGE (class 3 refused until a governed enumeration exists).
### P-02d
**SUPERSEDED by R68 specification 2.3 and 2.4 (exact field orders, types, presence rules and slash-item resolutions).** Earlier text: H2 and Event/Daily records: names and enum vocabularies are source-named (News Hub V2 s1/s9.0/s9.2A); proposal is to type them with Annex primitives. The two slash items need either a split into two fields each or a statement that they are one identity pair; recommendation: split (ID plus HASH256; omissions list plus reason-code list). Held until Spec confirms.
### P-03a
Registry entry preimage: adopt the verified candidate ENTRY_PREIMAGE_V1 (spec 5.0, 9.7) with D-3.
### P-03b
Survivor slot: proposal is a presence byte plus entry reference (ENTRY_REF opaque bytes) with the acyclic, transitive, terminating rule enforced by the integrity checker. Direction field (NATIVE/BUILDER) is an ENUM. Alternative: slot stored in the disposition history only.
### P-04
Manager record text (Manager-ready): "Typed Schema Annex V1.2 (Drive 13PE_pli3ZlFjjPdhHtWtLyyH2XdAv8XGA4FN0KGcIlA) is recorded as the governing byte source for the QuantManifest, subject to the numeric code decisions of DG-01." Recording this makes no row accepted.
### P-05a
Response-package reference wire form: three ID/HASH pairs from the RG field paragraph as fixed-order BYTE_STRING 1..256 plus HASH256, domain `SALIX_R57_RESPONSE_PACKAGE_REF_V1` (proposal). Alternative: Annex REF family.
### P-05b
Health sub-surface: needs the field list the sub-surface carries, its storage location and its owner. No field is proposed.
### P-05c
Issuing provider: needs principal identity, scope, validity interval, grantor. Owner act under P-16.
### P-06a
Lifecycle edge table: Registry owner supplies edges between the lifecycle states the code already names; unlisted edges refuse. A Coder candidate list is not offered because no source lists states beyond the names in RG.
### P-06b
Manager record: DISCARDED is terminal and not resurrected without new evidence (consistent with RG wording for the other terminal states).
### P-06c
Subject-to-version mapping: fields needed: subject identity, version binding rule, owner. Nothing can be defaulted.
### P-07
ADD-4 ledger: proposed L1 append-only transition log with fields (position, entry reference, state, effective time T, evidence reference); as-of-T by fold (plan D-12). Field list adoption by the Registry owner.
### P-08a
Health thresholds: required fields per threshold: value, unit, subject/profile, measurement method, evidence reference, certifier, validity interval. No value is proposed.
### P-08b
Per-subject assertions: needs the assertion table (subject, profile, assertion name, requiredness).
### P-08c
Reason-code registry: needs versioned registry with code, recovery class, owner.
### P-08d
UNDETERMINED non-required use. A: treat as non-blocking, record reason; B: treat as blocking until classified; C: keep the refusal. Recommendation: C until the Health owner chooses; either A or B needs one test per branch.
### P-09
**SUPERSEDED by R68 Manager records section 3 (four separate acts: designation, content, admission/activation, qualification).** Earlier text: Manager-ready record (DG-09): "NEWS_CONTEXT_HEALTH_PROFILE_HOME is [home identifier to be named by the Manager]. Source: Master Health Stage A Extension V3 (Drive 1paXK6vPORaZ4QtQo3Vv3f49h7w2oHVt1-McSC2g6Bkk) section G (required before first FW/ML execution; none promoted) and section A (separate home). Profile identity: [id/version/hash to be named]. Effective: from recording." Evidence the Coder prepared: `stage_a/health/profile_registry.py` fail-closed until a profile is admitted; `test_r56_health_profile_registry`. Draft options for the home: (1) a registry object under the Health owner, (2) a section inside Master Health Core. Recommendation: option 1 (keeps News/Context Health a separate home as section A states). After recording, buildable: admission of the profile through the registry; D18 thresholds still wait on P-08a.
### P-10
Request-class selector: explicit closed three-value field carrying the routing names; absent or unknown refuses (completion plan D-9 S1). Alternative: derive from adapter outcome (current behaviour, no DIRECT producer).
### P-11a
Shadow event id: BYTE_STRING fields INSTRUMENT_ID, GENERATION_ID, TARGET_ID, HORIZON_ID, TIMESTAMP FORECAST_TS in that order under a new domain string; D22 effectiveness first (P-11e).
### P-11b
Schedule: needs cadence, window, owner, time zone, clock domain. Stage B scheduling excluded.
### P-11c
Lifecycle fence: needs the source object, its identity and currentness rule.
### P-11d
J2 catalog snapshot and reverse-H1 mapping: needs the instances (catalog id/version/hash, mapping id/version/hash) from the ML source owner.
### P-11e
Manager record: D22 effectiveness decision, by ID, or a separate derivation source.
### P-12a
Settlement delay S: needs value, unit, clock domain, measurement window, method, certifier, validity (plan E-6). Not proposed.
### P-12b
Certified lag: same fields plus the maximum visibility lag evidence.
### P-12c
Calendar/watermark: needs calendar identity and version, watermark source, owner.
### P-13
Manager record: either "no new-request event is defined; late and refused finality unchanged" (recommended: the five CR decisions stand) or a named event with its rule. With "none", nothing is built.
### P-14a
Seven snapshot instances: needs snapshot id, broker/UTC identities, schema/calculation version, quality/staleness, creation/effective/as-of identities, fence-read identity.
### P-14b
Scope instances: needs scope id, population rule, owner.
### P-14c
Neutral package authorisation: needs an authorising record naming allowed classes; the empty set keeps refusing.
### P-14d
Applicability predicate and fitting-contract reference: needs map id/version and the predicate text from the source owner.
### P-14e
CONSUMER_BINDING_ID derivation: proposal is a hash over the ordered H1 identity fields (consumer id, request id, manifest/dataset binding id) under a new domain; alternative: Registry-allocated. Spec chooses.
### P-15a
Validation battery: governed object with version, hash, labels and ground-truth reference; Registry validation owner supplies or approves.
### P-15b
Detector policy home: needs the owning document and version.
### P-16
Owner appointment record fields (no identity is invented): principal identity, role, scope, validity from/to, grantor, revocation rule. Roles needed: construction, status, Gateway, certifier, shadow publisher.
### P-17
External evidence fields: provider identity and version, conformance report reference (PA-1..PA-6), clock qualification, restore/split-brain report, evidence store identity, Drive Activity coverage evidence and custodian receipt. Responsible role: Platform owner; Owner signs qualification.
### P-18a
**SUPERSEDED by R68 Manager records section 4 (populated records for P-18a..j).** Earlier text: Manager-ready record (DG-18 release identity): coupling object fields: release id, git commit, tree, schema version, candidate-table digest, receipt runtime head, recorded-by, recorded-at. The Coder can supply the commit, tree, table digest and receipt head as inputs from the repository; the Manager records the object. Not an independent re-derivation.
### P-18b
Later schema for B24: Manager commissions; fields unknown.
### P-18c
Install-point admission: Manager records after P-16 appointments.
### P-18d
D4 oracle inputs prepared by the Coder: golden vectors under `tests/trk_stage_a/test_r56_d4_annex_vectors.py` and manifest hash vectors, with the independent writer `tools/r57_registry_golden.py`. These are inputs only; the re-derivation is a Manager/Codex act.
### P-18e
Certified-ABSENT: Manager defines the role or records that none exists; absence binding stays as built.
### P-18f
Status extension: Manager records none, or the new reason-to-status entries.
### P-18g
A07-1, A07-2, A07-4: Manager recordings; QC34 hold preserved.
### P-18h
QC34: Owner decision; no Coder proposal.
### P-18i
Composer upstream confirmation: Manager record.
### P-18j
Parent s3 independence determination: Manager record of whether the Manager/Codex re-derivation satisfies it.

## 3. What becomes buildable after each decision (precise)

| Decision | Buildable afterwards (isolated, unwired, candidate scope) | Still held |
|---|---|---|
| DG-01 + DG-02 (P-01*, P-02*) | typed program serializer; Observation/H1/FINAL/H2 byte codecs and vectors | caller binding to real instances (DG-14), qualification |
| DG-03/P-03 + D-3 | production entry and survivor-slot codec | official effect (Batch 2) |
| P-06a | lifecycle edge enforcement in B11/B13 | real status principals (P-16) |
| P-07 | B12 ledger over a test store | production store (P-17) |
| P-10 | request-class selector binding | DIRECT producer predicate beyond the field |
| P-09 | News/Context profile admission | D18 values |
| P-11e then P-11a | shadow event id derivation | schedule and fence (P-11b,c) |
| P-12a..c | B02 caller wiring | qualification |
| Others | nothing until the named input exists | -- |
Real-provider qualification is not a prerequisite for the isolated engineering tasks in this table.
