# R57 Segment C2: CANDIDATE News/Context Health Profile and integration package (D17-O3 drafting direction)

**STATUS: CANDIDATE DRAFT. NOT PROMOTED. NOT A SOURCE. NO RUNTIME, PRODUCER, EXECUTION OR GRANT PERMISSION. NO OPERATIVE PROFILE ID.** Prepared by the Coder inside the approved closure work on the Manager's direction (2026-12-11, D17-O3 selected as the DRAFTING direction). Promotion, source effectiveness, thresholds and any profile identifier belong to the Manager/Health function and the Matrix. Nothing here decides D18, adopts b1-b12, or changes Step 1, A07, P12, QC34/Stage A HOLD. No source text is copied; sources are cited by Drive ID and section and paraphrased (field and enum NAMES are quoted because they are identifiers).

## 0. Source trace
DERIVATION_CLASS = INDEPENDENTLY_DERIVED (each source opened read-only through the Drive connector this session). REPRODUCIBLE_BY_MANAGER = YES. Evidence limit: visible-text retrieval, not native-pin or raw-file equality.
| ID | Source | Used for |
|---|---|---|
| S1 | Master Health Extension V3 `1paXK6vPORaZ4QtQo3Vv3f49h7w2oHVt1-McSC2g6Bkk` (11174 B; mod 2026-09-25T00:31:59Z; Matrix V3 promoted, Matrix V5 current) | B0 common envelope (sole operative union), C anti-replay, D expectation, E local vs carried, F recovery, G new subjects and the News/Context profile-home requirement, H block != control; section A separate authority homes; V2 body sections 5-8, 14 (invariants, recovery classes, history, deferred items) |
| S2 | News Hub Event/Context Delivery Contract V2 `1GSaxvVSkRmJDOgr7SqbPO2vHmuWEASVHzmn6Nuc5Ehw` | sections 1-2 dimensions and legality; 4 point in time; 5 applicability; 9.0 EVENT_RECORD; 9.2 legacy mapping; 9.2A DAILY_EVENT_STATE_RECORD; 9.3 first-execution gate; 9.4 Connected Contract carry |
| S3 | Tracker Health Profile V1 `1Wsqw3NRJBoBHn6zBlZIC_KhSjn4_DDxLAWINqFjOFBs` (Owner-frozen architecture) | structure precedent: ownership follows subject; boundary vs Contract/FW/Master; critical-set candidates versioned by CRITICAL_SET_ID/VERSION; calendar authority stays with the instrument/source profile; producer liveness is local |
| S4 | Matrix V5 head `1RRZD4i_81Q4L6koxqyNs4INELOuI8aKVupznM-aBmTc` | confirms V3 current (Manager-read; Coder read the R7 selector only) |
| S5 | Connected Contract V0.38 `1neiQsQ9AG-QKdyMgOqJxXE026D0uY___yhfGaTlIJ8Y` | H1/H2 context binding fields (searched in earlier passes; implemented in `gateway/context_delivery.py`) |
| S6 | Master Health Core `1QGcZiIQ...` s12-s14 (opened in an earlier pass) | blast radius is future Main Health work |

## 1. Profile identity and what it is
A dedicated News/Context Health Profile: the authority home for Health evidence about Event/Context ingestion, coverage attestation and context delivery, mapping OUTWARD only through the S1 B0 envelope (S1 section A keeps News/Context Health a separate home; section G requires a governed profile or home before first FW/ML execution and says none is promoted yet; S2 9.3 keeps the first-execution gate fail-closed). It is a domain/profile list that "maps into" B0; it is not a competing common-envelope schema, and (S1 D) it emits one EVIDENCE_REF, never EVIDENCE_REFS.
PROFILE_ID / PROFILE_VERSION / POLICY_ID / POLICY_VERSION = **UNRESOLVED (no identifier is invented here; the Manager/Matrix assigns them if the profile is ever promoted).**
Non-goals: no Health service, no producer, no threshold, no reason registry, no dashboard, no restoration or control (S1 H, BLOCK != CONTROL), no whole-graph blast radius, no change to the News Hub fields.

## 2. Ownership, subjects and boundaries (ownership follows SUBJECT, S3)
**Owned subjects (candidate list; the Health function confirms or amends):**
| Kind | Subject | Evidence home fact |
|---|---|---|
| N1 | Event/Context source availability per governed source (SOURCE_AVAILABILITY_STATE) | S2 s1, 9.2A |
| N2 | Daily coverage attestation per governed scope and day (DAILY_EVENT_STATE_RECORD: COVERAGE_STATE, EVENT_PRESENCE_STATE, COVERAGE_BASIS, OMISSIONS/DELAYS/REASON_CODES, RECORD_HASH, ISSUED_AT) | S2 9.2A |
| N3 | Event record intake and point-in-time integrity (EVENT_RECORD: vintage, revision lineage, PUBLICLY_AVAILABLE_AT vs SALIX_RECEIVED_AT, derived ACTUAL_AVAILABLE_ASOF, KNOWABILITY_MODE, QUALITY_STATE, SOURCE_CONTRACT_STATE) | S2 9.0 |
| N4 | Applicability-map version used (APPLICABILITY_MAP_ID/VERSION) and its historical replay | S2 s5, 9.3 item 7 |
| N5 | Context delivery handed to a consumer (H2 binding) | owned by Contract Health, NOT this profile: see below |
**Not owned (boundary):** the Tracker to FW/ML handoff instance and Gateway binding (Contract Health, S1 section A and S3 boundary); FW-local and ML-local states; Tracker feed/feature health (Tracker Health); Master derived OPERATIONAL_STATE (Master derives it; this profile never emits DERIVED_OPERATIONAL_STATE, matching `b0_producer`); the calendar/session authority (stays with the governed instrument/source profile, S3). A downstream component that sees a News/Context fault reports BLOCKED_BY_UPSTREAM, not a local failure (S1 V2 section 10); a local fact is never promoted to operational state (S1 E).
**Producer boundary:** the producer is whichever component owns the Event/Context ingestion and coverage surface (the "News Hub component", which is not in this repository, per `context/news_hub_v2.py`). Its identity, version and integrity binding are UNRESOLVED inputs (U3).

## 3. B0 mapping (every field of the S1 B0 union; no field dropped)
Class key: **SRC** = value comes from a source-named field; **PRD** = supplied by the producer instance at emission; **MAS** = derived at Master only; **UNR** = unresolved input, no value or default invented here.
| B0 field | Class | Candidate mapping / rule |
|---|---|---|
| SOURCE_AUTHORITY_REF | PRD/UNR | reference to the governed Event/Context source authority (SOURCE_ID, SOURCE_CONTRACT_VERSION, SOURCE_POLICY_VERSION from S2); the reference form is U3 |
| SUBJECT_IDENTITY (AUTHORITY_STATE + INSTRUMENT_ID) | UNR (U2) | one Health subject per (subject kind, governed scope, instrument); AUTHORITY_STATE and INSTRUMENT_ID retained so feed/instrument authority is not collapsed (S1 semantic dependencies). How a macro fact that applies to many instruments through APPLICABILITY_MAP (S2 s5) is carried is U2 |
| SUBJECT_VERSION_OR_HASH | SRC | RECORD_HASH (N2), FACTUAL_PAYLOAD_HASH + REVISION_ID (N3), APPLICABILITY_MAP_VERSION (N4), SOURCE_CONTRACT_VERSION (N1) |
| PRODUCER_ID / PRODUCER_VERSION | UNR (U3) | no producer exists in this repository |
| HEALTH_PROFILE_ID / VERSION | UNR (U1) | no identifier invented |
| HEALTH_POLICY_ID / VERSION | UNR (D18) | |
| PRODUCER_REPORTED_LOCAL_STATE | UNR (D18) | the source defines the envelope slot but no News/Context local-state vocabulary; the dimension values (section 4) are the EVIDENCE for any later mapping to a state; the mapping itself is a threshold/policy input and is not authored here |
| EVIDENCE_REF | SRC | ONE canonical reference to an immutable evidence bundle: DAILY_EVENT_STATE_ID + RECORD_HASH and the exact EVENT_RECORD ids/payload hashes consulted; the plural alias is never emitted (S1 D) |
| REASON_CODE / REASON_CODE_VERSION | UNR (D18) | the daily record carries OMISSIONS / DELAYS / REASON_CODES as facts (S2 9.2A); the governed registry that maps reason code to recovery class does not exist here |
| EXPECTATION_STATE | PRD under a governed assertion | EXPECTED / NOT_EXPECTED / EXPECTATION_UNKNOWN; default and fallback is EXPECTATION_UNKNOWN, never NOT_EXPECTED (S1 D); a requirement class is NOT an expectation (section 4, rule E4); who asserts expected daily-record cadence is U4. Implemented generically by `health/expectation.py` |
| VALIDITY_EXPIRES_AT | UNR (D18) | load-bearing for silence derivation (S1 semantic dependencies); the validity duration is a policy value, not invented |
| CRITICAL_SET_ID / VERSION; BLOCKING_CRITICAL_SET | UNR (D18) | membership deferred by S1 V2 s14 and versioned per S3; section 6 lists candidate subjects only |
| DEPENDENCY / UPSTREAM_REFS | SRC | source set, APPLICABILITY_MAP_ID/VERSION, TIME_NORMALISATION_ID, GOVERNING_MANIFEST_OR_PACKAGE_ID/HASH (S2 9.0), exact upstream coverage object via PRIOR_COVERAGE_OBJECT_REF where relied on |
| DERIVED_OPERATIONAL_STATE | MAS | never emitted by the producer |
| INCIDENT / ROOT_CAUSE_REF | PRD where present | |
| ACTION_CONSEQUENCE_REF | SRC | references only the EXISTING governed consequences (section 5); creates none |
| HEALTH_EVENT_ID | PRD | producer-minted; id derivation/encoding is source-undefined (same family as D13) |
| EFFECTIVE_ASOF | SRC | the instant the observation/evaluation is effective; for N2 not earlier than ISSUED_AT |
| AVAILABLE_ASOF | SRC | when the Health evidence became knowable; a daily attestation may not be joined to any bar or decision earlier than its ISSUED_AT (S2 9.2A) |
| EFFECTIVE_FROM / EFFECTIVE_TO / EFFECTIVE_FROM_BASIS | PRD | fault interval; EFFECTIVE_FROM_BASIS in OBSERVED / INFERRED_RETROACTIVE / UNKNOWN; the four timestamps are never collapsed (S1 V2 section B) |
| LAST_VERIFIED_GOOD_AT | PRD | last ACTUAL integrity verification, never a heartbeat; conservative back-bound when onset is unknown |
| PRODUCER_SEQUENCE / PRODUCER_SIGNATURE_OR_INTEGRITY_BINDING / HEALTH_ENVELOPE_SCHEMA_VERSION | UNR (U3) | anti-replay scope is producer/subject (S1 C); the scheme, key and schema version number are not defined by any source read |
Check against the code: `health/envelope.py` REQUIRED plus WHERE_APPLICABLE already cover every B0 slot named here; this package needs no envelope change.

## 4. Expectation and coverage dimensions (from S2) and legality rules the profile carries
Dimensions: CONTEXT_REQUIREMENT_CLASS = REQUIRED | OPTIONAL | NOT_REQUESTED; SOURCE_AVAILABILITY_STATE = AVAILABLE | UNAVAILABLE | NOT_EVALUATED; COVERAGE_STATE = COMPLETE | PARTIAL | DELAYED | UNKNOWN | NOT_EVALUATED; EVENT_PRESENCE_STATE = EVENTS_PRESENT | NO_EVENT_RECORDED | UNKNOWN | NOT_EVALUATED; COVERAGE_BASIS = governed source set x event classes x APPLICABILITY_MAP version x requested window/vintage basis; OPTIONAL_DEGRADED_POLICY_REF.
Rules (each sourced in S2 s2, 9.2, 9.2A; the profile only carries them as Health evidence rules):
- E1 NOT_REQUESTED != UNAVAILABLE; UNAVAILABLE != DELAYED; NOT_EVALUATED != UNKNOWN; NO_EVENT_RECORDED != UNKNOWN.
- E2 NO_EVENT_RECORDED requires COMPLETE coverage under the exact COVERAGE_BASIS; EVENTS_PRESENT with PARTIAL is legal but never exhaustive.
- E3 UNAVAILABLE with COMPLETE is invalid unless a previously completed immutable coverage object fully contains the requested window and was issued within the decision cutoff.
- E4 A missing DAILY_EVENT_STATE_RECORD is UNKNOWN or an alarm under governed policy, never a quiet-day inference; late information makes a correcting record and never rewrites the original; silence is interpreted only under a governed expectation and is never HEALTHY (S1 D).
- E5 Anti-look-ahead: ACTUAL is consumable only when its derived availability instant (maximum of public availability and SALIX receipt, under TIME_NORMALISATION_ID) is not after the cutoff; a missing component makes ACTUAL not consumable for authority-bearing use; PUBLICLY_AVAILABLE_AT is not SALIX_RECEIVED_AT.
Not defined by any source read, so NOT decided here: the mapping from these dimensions to a producer-reported local state; whether PARTIAL or DELAYED for a REQUIRED consumer is anything other than "not a satisfied requirement" (the repository fails closed on it as a labelled PROPOSED rule, D14); the scheduling of the expected daily record.

## 5. Evidence, currentness and recovery rules already sourced (carried, not new)
- Anti-replay (S1 C): PRODUCER_SEQUENCE monotonic within producer/subject scope; signature/integrity and schema validate before authority-bearing use; replayed or stale healthy evidence cannot restore current Health.
- Local vs carried (S1 E): LOCAL_STATE != OPERATIONAL_STATE; BLOCKED_BY_UPSTREAM != local failure.
- Recovery (S1 F and V2 section 6): LAST_VERIFIED_GOOD_AT is the back-bound; a heartbeat never clears integrity/provenance/lineage/time-semantics defects; the three recovery classes are fixed by reason code in a versioned governed registry (not authored here); restoration needing authority is a governed lifecycle/Decision Context event; flapping beyond a governed threshold escalates to review (threshold deferred).
- History (S1 V2 section 7): transitions and incidents are immutable canonical history; high-volume periodic observations may roll under governed policy.
- Consequences: Health may trigger only EXISTING fail-closed denial-of-use rules (S2: a REQUIRED consumer whose context is UNKNOWN fails closed; first FW/ML execution stays gated by S2 9.3). This profile creates, trains, promotes, restores, executes and trades nothing (S1 H).

## 6. Critical-set candidates (NOT membership; Health function decides, versioned by CRITICAL_SET_ID/VERSION per S3)
Candidates for review, each tied to a source rule: C1 daily coverage attestation for a REQUIRED consumer (a missing or not-yet-issued one is UNKNOWN, E4); C2 the ACTUAL availability fence fields (E5); C3 knowability/time-normalisation binding used for replay; C4 applicability-map version used at decision time. Aggregate healthy must not mask a critical member (S1 V2 section 5).

## 7. Consumer integration map (existing code and owners; no new wiring)
| Consumer / seam | Reads | Existing code | Gap kept explicit |
|---|---|---|---|
| FW and ML context requirement | requirement class, daily record, event records at a decision cutoff | `context/news_hub_v2.resolve_context`, `resolve_context_from_store` | ingestion/coverage PRODUCTION is the News Hub component (not here); real provider admission unqualified |
| Gateway H1/H2 context binding | stored facts through the Gateway only | `gateway/context_delivery.bind_event_context` | Contract Health owns the binding instance |
| Health envelope | B0 fields | `health/envelope.check_envelope`, `b0_producer.B0Producer` | profile, policy, critical set, reason registry, producer identity, thresholds are UNR; every decision stays qualified=False |
| Profile admission | profile record by (id, version) | `health/profile_registry.HealthProfileRegistry` (supplied authority lookup) | no real authority lookup |
| Expectation | assertions resolved by a supplied resolver | `health/expectation.expectation_for/silence_for` | the asserting function is U4 |
| Subject coverage report | subject kinds with an evidence source | `health/subject_coverage.coverage` | a News/Context kind would be added only after a governed subject list names it (S1 G lists News/Context deliveries as a subject class; the Build Plan 14 list in the repo has none) |
| Blast radius / impact | declared lineage only | `health/blast_radius` | see section 8 (B15/TR-08/B16) |
| Master Health | references and mappings only | not in this repository | derives OPERATIONAL_STATE; whole-graph radius is future Main Health |

## 8. B15 / TR-08 / B16 dispositions (same package)
- **B15 / TR-08 (EXPECTATION admission and per-subject profile/threshold assertions):** the News/Context part is covered by this candidate for structure only; EXPECTATION stays unadmitted for this subject until a governed profile (U1), an expectation-asserting function (U4) and D18 values exist. The generic carry and the UNKNOWN fallback are already built. DISPOSITION: structure drafted; admission blocked on U1, U4, D18. No default or invented value.
- **B16 (a non-required consumer with UNDETERMINED lineage):** no source read defines the consequence. Existing source rules stay as built: AFFECTED blocks (proven dependency), UNAFFECTED allows, UNDETERMINED with a REQUIRED use refuses (unproven independence, S2/Build Plan 13.1), and advanced whole-graph blast radius is future Main Health (S1 V2 sections 12-14; subsystems must not compute competing partial radii). The code names the non-required UNDETERMINED case `NO_SOURCE_RULE_UNDETERMINED_NON_REQUIRED_USE` and does not decide it. DISPOSITION: not silently decided. Candidate for the Manager only: (R-a) defer to Main Health with Stage A treating the named case as NO_SOURCE_RULE and surfacing it in evidence (RECOMMENDED: matches the source's deferral and needs no new rule), or (R-b) a Health-function-authored Stage A rule (needs a source home first). Required-consumer fail-closed is unchanged either way.
- **D18 (threshold values and membership):** carried as an explicit unresolved input (section 9); no value, default or profile id is proposed.

## 9. Unresolved inputs (the finite list; each names its owner)
| # | Input | Owner |
|---|---|---|
| U1 | Profile identifier/version and the document that would carry it (promotion path via the Matrix) | Manager |
| D18 | Local-state vocabulary and mapping, thresholds, VALIDITY durations, flap limits, critical-set membership, reason-code registry with recovery classes | Health function |
| U2 | SUBJECT_IDENTITY for a multi-instrument macro fact: one subject per instrument in applicability scope (candidate) versus a scope-level subject | Health function with the Registry/Context owner |
| U3 | Producer identity/version, SOURCE_AUTHORITY_REF form, HEALTH_EVENT_ID derivation/encoding, signature/integrity scheme, schema version number, PRODUCER_SEQUENCE scope | Platform/Security with the News Hub owner |
| U4 | The function that asserts expected daily-record cadence and its source (calendar authority stays with the instrument/source profile) | Context owner with the instrument/source profile owner |
| U5 | Whether PARTIAL/DELAYED for a REQUIRED consumer needs a rule beyond fail-closed (currently the repository's labelled PROPOSED rule) | Context owner |
| U6 | The News Hub ingestion/coverage production component, real providers and their qualification | Owner/Platform (outside this repository) |
| B16 | R-a or R-b above | Manager |

## 10. Finite acceptance criteria for this candidate (for the Manager's review and for any later implementation)
1. Mapping completeness: every B0 field of S1 appears in section 3 with a class; no field is dropped or renamed; EVIDENCE_REF is singular.
2. Boundary: each subject kind has exactly one owner; no kind duplicates a Contract, FW, ML, Tracker or Master subject; no DERIVED_OPERATIONAL_STATE is produced.
3. Source trace: every rule in sections 4-5 cites an S-row; every non-sourced statement is labelled PROPOSED or UNR.
4. Test matrix reuse: the S2 9.3 minimum cases (REQUIRED with each coverage/presence combination, OPTIONAL degraded with and without a policy reference, stale prior coverage, anti-look-ahead, revision lineage, applicability replay) are already exercised by `tests/` for `news_hub_v2`; any implementation must keep them passing and add: silence under EXPECTATION_UNKNOWN stays UNKNOWN; a missing daily record never reads as quiet; replayed healthy evidence cannot restore.
5. Fail-closed: with U1, U3, D18 unresolved, every emission and admission path refuses or reports UNKNOWN; none returns HEALTHY.
6. No promotion language: the profile carries no operative status until the Matrix says so.

Ten lenses: Software Architecture YES; Distributed Systems YES (anti-replay, producer boundary); Data Lineage YES (event/revision lineage, coverage basis); Quant Research NA (no statistic or strategy claim); ML Engineering YES (the ML consumer gate only); Market Data YES (event vintage and point-in-time semantics); Rights/Compliance YES (no source text copied); Governance Currentness YES (V3 current, Matrix V5; candidate not promoted); Adversarial YES (replay, quiet-day inference, look-ahead); Falsification YES (explicit unresolved inputs, no invented values).
