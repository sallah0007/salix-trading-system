# R57 D-B/D-C source-to-design package (supersedes the shape section of CONSUMED-CONSEQUENCE-PROPOSAL.md; NO behavioural coupling implemented)

Coder finding only. Candidate/replica scope. Source adjudication, D4 and final review stay with the Manager. No Owner policy, grant, principal, qualifier, source promotion or activation is inferred from missing text. Governing-source text is cited by ID and range and paraphrased, never copied.

```
DERIVATION_CLASS        = INDEPENDENTLY_DERIVED for the passages below (opened this pass through the read-only Drive connector or the extracted A01 packet); MANAGER_CLAIM for Matrix V5 selection of R7 s1-6 (taken from the earlier R57 R7 reconciliation trace, not re-opened this pass)
EXACT_INPUTS            = R7 `17s4MY6_7gPX4KmTqdDqLq4zkFEPYTYPi` (read in full this pass); A01 packet zip `1cOo3r0AxF3ImXUs2bP3kZEEBY86dNeYM` entries Trading_Sources/{F2,F3,F4,F5,SHARED_v17}.md and live_core.txt / live_tracker.txt / live_binding.txt (extracted copy, SHA-256 of the zip 24c8677a...53271 per the earlier trace); Registry/Tracker core `13xguXv2mAI66sfFezFTcKbIechejaarwfk6YlASCkBU` (the same text sits in `1eZThdektQNUc5uCNOM96K_rquZYOBoPMonjI3kX4CHo`); repository head of this PR
METHOD                  = keyword and section search of each source, then a caller trace (grep of every call site) and probes of current behaviour pinned as tests/trk_stage_a/test_r57_consume_reference_characterization.py
REPRODUCIBLE_BY_MANAGER = YES
```

## 1. Source retrieval: what is selected/operative, what is candidate, what is absent

Status vocabulary: SELECTED = R7 s1-6 as the conditional design source for the isolated replica (per Matrix V5, see the derivation note above); FROZEN = the frozen Composer/Tracker core text; CANDIDATE = F2..F5 and the R7 text outside s1-6 (R7 s9 itself says R2-R5 "remain history"); ABSENT = no text found.

| Need | Where text exists (ID, range) | Status | What it does NOT define |
|---|---|---|---|
| **S1 canonical result identity / REGISTRY_ENTRY_REF** | Frozen Composer s28 field list (A01 live_core.txt l.806-833): the report carries RESULTING_FEATURE_ID / FEATURE_VERSION / REGISTRY_ENTRY_REF "where applicable". live_core.txt l.799 and the R2 recovery copy l.1099: safe intake creates a registry entry derived from and referencing the package; the package is never the entry. R7 s2: staging allocates or reserves no FEATURE_ID, FEATURE_VERSION or REGISTRY_ENTRY_REF; prospective values are non-authoritative; an existing canonical reference stays an existing reference. Registry/Tracker core (13xguXv2...), Builder to Tracker path items 3 and 6: an exact existing identity is returned together with its governed state; the existing feature-registry entry is the sole authority for lifecycle state. | FROZEN (s28, Registry core) + SELECTED (R7 s2) | No grammar, length, alphabet or derivation for FEATURE_ID, FEATURE_VERSION or REGISTRY_ENTRY_REF; no statement that the entry reference equals any feature key; no producer function. Repo corroboration: `stage_a/tracker/build_output_check.py` l.17 lists REGISTRY_ENTRY_REF among fields a BUILD package may not carry, so the reference cannot come from the builder side. |
| **S2 existing-entry readback (REUSE_EXISTING)** | Registry/Tracker core, Builder to Tracker path item 3 (existing identity returned with its terminal/live state, never reported as not found when lineage exists). R4 G3 ACCEPTED/REUSED row (A01 F4.md l.34): consume with the exact canonical result reference "including the already-existing result for reuse". R7 s7: REUSE_EXISTING carries the exact existing-result reference and no second registry effect. SHARED_v17.md l.92 and l.229: reuse creates no second registry effect; exact authorised replay returns the stored disposition. | FROZEN behaviour + SELECTED/CANDIDATE wording | No port, operation, wire layout, authentication or access rule for reading an existing entry; R7 s7 is outside the s1-6 selection I could verify. Repo: `identity_lookup`/`subject_terminal_resolution` read identity-store matches (used in `pipeline._intake_identity`, l.300-306), which is the replica's own store, not a registry entry reference. |
| **Operation envelope** | R7 s2: authenticated originating evidence binds a unique operation id, operation type, exact subject, replica namespace, intended payload digest, signer and the relevant grant/configuration generations; the commit service authenticates, rereads the predecessor, checks mutable dependencies, derives the transition. F2 RC-A and F4 G1 name "the R2 typed operation envelope" and F4 G1 says every row uses it. | FIELD LIST: SELECTED (R7 s2). Typed envelope body: CANDIDATE (R2/F2 history) | Field encodings, signer and key material, the trust anchor, the signing algorithm, replica namespace spelling, the per-operation payload digest rule. F3 (candidate): "genesis authorization and trust anchor custody remain source-owner decisions". |
| **Current-read authentication** | R7 s2: "exact replay authenticates current read access and returns the recorded operation result"; s3 table row "Audit/conflict readback": authenticated reference/access, no construction or registry effect. SHARED_v17.md l.202/l.229 (candidate): authenticated submitter, current grant and generation at the commit; exact authorised replay. | SELECTED (R7 s2, s3 rows) | Who the reader is, which grant authorises a read, how currentness of that grant is proven, what a failed authentication writes. No read principal exists (R7 s3 appoints none). |
| **Audit custody** | R7 s2: a failed stage leaves audit evidence only; late output under an invalid generation remains audit evidence (s3 last paragraph, s30 reference). R7 s3 table: "Authoritative audit/conflict origin" is a new principal proposed, "none in E-06 list"; F2 audit-only row (A01 F2.md l.18): Tracker intake/audit authority, no registry write authority. | SELECTED (R7 s2/s3 as design responsibilities); principals NOT appointed | The audit record kind, its home journal or store, retention, custody, who may read it. The existing replica sink (`rejected_transition_sink`) is an optional port, not a governed audit custody. |
| **Consumption consequence** | R4 G3 (CANDIDATE history, F4.md l.34): ACCEPTED/REUSED atomically marks the claim CONSUMED with the exact canonical result reference. R5 last paragraph (F5.md, "not independently rechecked"): consumption/release/abandonment are deterministic effects derived by the commit service; if storage cannot commit them together, materialised views derive terminal status from the same accepted generation and never authorise from a stale view. R7 s3 last-but-one paragraph (SELECTED): clean close/revocation/quarantine/expiry "deterministically releases, abandons, consumes or fences as R4 G3/R5 specify". | SELECTED by reference to G3/R5 (R7 s3, s9 source basis) | "Exact canonical result reference" is not given a type or grammar anywhere; the reference text in G3 is the only statement. |

Finding S-ABSENT: no retrieved source in the Registry/Tracker/Composer set defines S1 or S2 beyond the passages above. They cannot be derived from the repository. The decision table in section 7 lists the missing source or value.

## 2. Gap (1): three references that must not be equated

| Reference | Where it exists today | Class | Qualified? |
|---|---|---|---|
| `fk.key()` = `instrument/timeframe/feature_id/feature_version` | `stage_a/identifiers.py` l.32; `pipeline._accept` l.336-337 passes it as the consume `identity_ref`, and records it as `feature_key` in the accepted body | REPLICA_FEATURE_KEY: deterministic, derived by code from the admitted definition | Qualified only as the replica's own acceptance identity. No source says it is the canonical result reference. |
| `"PROPOSED:" + fk.key()` | `pipeline.py` l.274 (report `registry_ref`) | PROSPECTIVE_PLACEHOLDER: R7 s2 says prospective values are non-authoritative | No: must never be consumed or compared as a result reference. |
| Registry entry reference | absent | REGISTRY_ENTRY_REF | Not producible here (S1 absent). |
| A reference supplied to `dispose`/`consume` by a caller | tests only | SUPPLIED_OPAQUE | No. Opaque, bounded, never evidence of a registry entry. |

Rule for the design: a result reference is stored with an explicit class. Equality between classes is never inferred. The pipeline's existing witness check (`identity_ref == fk.key()`) is a class-REPLICA_FEATURE_KEY comparison and stays that. Only the Manager can declare which class counts as "the canonical result reference" (D-S1 in section 7).

## 3. Gap (2): the same-generation effective consumption (existing journal kinds only)

Today (probe, pinned in the characterisation tests): after a final disposition the order reads ACCEPTED at the same head and `authorizes`/snapshot/gate/binding all fail closed, but `claim()` still reads BOUND, no CLAIM_CONSUMED exists and the final record carries no reference. Raw readers of `claim()["state"]` therefore still see BOUND.

Design (candidate, for approval): one pinned-basis read `effective_claim(claim_id)` that returns, from ONE `_basis()`:
`{claim_id, journaled_state, effective_state, result_ref, result_ref_class, derived_from_seq}` where
- `effective_state` is the journaled state unless the claim is BOUND and its order holds a FINAL disposition at that basis; then it is CONSUMED_BY_FINAL with `result_ref` taken from that final record (or ACCEPTED_UNREFERENCED when the record has none, section 6).
- The read validates nothing time- or grant-dependent beyond what was true when the final was recorded: R7 s3 keeps already-terminal accepted history immutable, so later grant revocation or expiry cannot undo it (this is the stranded-claim finding, section 4).
- Every eligibility consumer already asks for order state at the same basis (done this pass, D-E); the only raw BOUND reader that acts on the result is `pipeline._accept` l.332-336, which would move to `effective_claim` when the lifecycle ledger is ever wired to it. No other consumer reads the claim state (caller trace, section 5).

The materialised consequence uses the EXISTING kind CLAIM_CONSUMED (body: claim_id, identity_ref, verified_at_head_seq), written by an idempotent reconcile `settle_consumption` (precedent: `settle`). Its `identity_ref` MUST equal the final's `result_ref`. The reference is added only as an optional additive key of the existing REPORT_DISPOSITION body (no new kind, no new journal, no second authority: the derived view is a pure function of existing records).

## 4. Gap (3): crash/restart and races, with the one-accepted-result invariant

Invariant I1 (one accepted result): for one order at one accepted generation there is at most one FINAL disposition (already enforced, Segment D) and at most one CLAIM_CONSUMED per claim (CAS plus `CLAIM_NOT_BOUND`), and when both exist `consumed.identity_ref == final.result_ref`. Invariant I2: no read ever reports an order as authorised while a FINAL exists at the pinned basis (done: D-E).

| Interleaving | Today | Required under the design |
|---|---|---|
| Crash after the final record, before the consequence | claim BOUND, order ACCEPTED, authorises False (probe) | cold restart reads the same effective state from the journal alone; the reconcile completes the consequence once |
| Reconcile vs pipeline `consume` with a MATCHING reference | not coupled | one wins by CAS; the loser sees CLAIM_NOT_BOUND and verifies the existing consumed record equals the final's reference: no-op |
| Reconcile vs `consume` with a CONFLICTING reference | the pipeline can consume any reference after a final (probe, test 2): first writer wins and nothing compares it with the accepted result | refuse `RESULT_REF_CONFLICT` before writing; a conflicting consumed record that already exists blocks the final (fail closed, audit evidence only) |
| A final arrives after a consume with reference X and result_ref Y != X | refused today only because a consumed claim makes the order audit-only | stays refused; I1 holds |
| Grant revoked or order expired AFTER the final | consume is refused (ORDER_REVOKED_BY_GRANT / ORDER_EXPIRED) and release is refused (ORDER_TERMINAL_FINAL_DISPOSITION): the claim is STRANDED BOUND forever (probe, test 3) | the derived consequence must not re-run the time/grant verification of the live order; it relies on the verification recorded at the final. Safe because it adds no authority, and R7 s3 keeps accepted history immutable |
| Two services reconcile concurrently | not applicable | CAS: one append, the other re-reads and no-ops (precedent R49/R50 race tests for `settle`) |

New defect found (pre-existing, replica-only, fail-closed, not unsafe): the stranded BOUND claim after a final followed by grant revocation or expiry. It can only occur once `dispose` is wired to a caller (none exists today) and is documented, not fixed, because the correct fix is the consequence in section 3 and that is not approved.

## 5. Caller and consumer trace (every consumer; evidence class: Coder grep at this head)

| Consumer | Reads | Effect on the design |
|---|---|---|
| `pipeline._accept` l.332-337 | raw `claim()` then `consume(claim, fk.key())` then `consumed_record` witness | the only raw BOUND reader that acts; keeps REPLICA_FEATURE_KEY semantics |
| `pipeline._reject` / `_release` l.126, l.142 | `release` on failed intake | unchanged; standalone release stays (D-H resolved) |
| `pipeline` l.149/l.159 | `verified_order(...).constraints` (history readback) | unchanged |
| `authority_bridge` l.16 | `authorizes` | already fail-closed for ACCEPTED and REVIEW_PENDING |
| `construction_binding` l.50 | `claim_order_snapshot_state` | already holds ORDER_NOT_OPEN |
| `composer/build_gate` l.20 | `verified_open_order` | already one basis |
| `ReplicaLifecycle.dispose / record_review / current_disposition / report_readback` | no non-test caller | not wired to the pipeline, so no production path exercises the windows |

## 6. Gap (4): legacy finals with no result reference (deterministic rule, candidate)

Every existing REPORT_DISPOSITION final lacks `result_ref` (probe test 1). Rule: such a final reads `ACCEPTED_UNREFERENCED`: authorisation stays refused (already so), the claim is never auto-consumed, and `consume` after it refuses `RESULT_REF_UNRECORDED` rather than inventing a reference. Closing it needs a Manager/Registry-supplied reference recorded by a later governed operation; no code derives one. The same rule applies if the Manager declares no class eligible (D-S1).

## 7. Gap (5): exact replay is not current-read authentication; decision table

Exact replay today (probe, characterisation test 4): `reserve` and `admit_attempt` return the recorded result; `dispose` returns the recorded result only for the CURRENT report (a retry of a superseded report, e.g. R1 after R2, returns R2 and writes nothing while `report_readback` still returns R1; CORRECTED in the 2026-12-12 follow-up); `issue_order`, `consume`, `record_review` and `release` refuse a replay. R7 s2 says replay "authenticates current read access", and no principal, grant or authentication mechanism exists; so replay behaviour must stay a recorded-result retrieval and must NEVER be presented as an authenticated read. They are separate operations in the design: replay = same operation id and digest returns the stored result; current-read = a future authenticated reader (absent). Making replay uniform is held (D-G) because the digest rule is not defined (envelope encodings absent).

| Decision | Missing source/value | Responsible function | Options | Affected paths | Executable now within existing authority |
|---|---|---|---|---|---|
| D-S1 result reference class | grammar and equality of REGISTRY_ENTRY_REF / FEATURE_ID versus feature key | Registry function (Manager adjudicates) | (a) replica scope: REPLICA_FEATURE_KEY is the reference, clearly labelled non-registry; (b) wait for the Registry entry reference | `dispose`, `consume`, pipeline witness, report field | the design, the read-only `effective_claim` shape and the tests above; NOT the coupling |
| D-S2 existing-entry readback | port, wire layout, authentication | Registry function + Platform | (a) supplied opaque reference for REUSE only, class SUPPLIED_OPAQUE, no registry claim; (b) wait for a registry readback port | REUSE_EXISTING consequence | nothing for REUSE beyond the typed slot |
| D-ENV operation envelope | field encodings, signer, trust anchor, digest rule | source owner / grant-security function | none selectable from text | replay uniformity, authenticated replay | nothing (held, D-G) |
| D-AUTH current-read authentication | reader principal, grant, currentness proof | grant/security function | none | read ports | nothing (held) |
| D-AUD audit custody | record kind, home, retention | Tracker intake/audit function | none | `rejected_transition_sink` successor | the optional sink stays a test port |

## 8. Complete remaining-work map for full Tracker closure (one reconciliation; sources: this package, TRK-STAGE-A-R56-RECONCILIATION-RECORD s5, R57 completion pass WS3/WS4)

| Class | Items | Owner of the next step |
|---|---|---|
| Coder, already authorised | none remaining that is independent: all replica lifecycle, one-basis, D-E, D-H work is merged into PR409 pending review; coupling of dispose and consume is NOT approved | - |
| Source or function input needed (this package) | D-S1 result reference class; D-S2 existing-entry readback; D-ENV envelope encodings; D-AUTH current-read authentication; D-AUD audit custody; D-G replay uniformity (depends on D-ENV) | Registry function, grant/security function, Tracker audit function; adjudication by the Manager |
| Source/provider inputs from earlier maps (unchanged) | B01, B02, B03 instances; B07/B10/B17/B18/B24 and Binding clauses 6-10; B09/B21 response-package reference; B14/B19/B20 scope and battery definitions; D3 code tables; D13 wire layouts; D16 settlement delay; D17/D18 Health profile and thresholds; D24/D26 ML alert and cache; E09 carrier/codec; custody/anchor, holdout identity, durable carrier | per R56 record s5 |
| Owner/Manager decisions | D2/B22 principal appointment; D4 independent authorship (Manager); D5/D11 selections and D7 certifier; D10 provider qualification; A07 OPEN; P12 UNSATISFIED; 100 qualifiers unawarded; QC34/Stage A HOLD; row 50 (Owner), row 55 (Manager) | Owner/Manager |
| Clock and lease | strict Branch A real time primitive/clock unqualified; lease-dependent effects refuse; Branch B not a fallback | source owner/provider |
| Health | candidate only; U1-U6 inputs outstanding | Health function |
| Manager-owned review | PR408/PR409 review before merge; D4 and final whole-component acceptance | Manager |
| Separate tracks | Stage B; SALIX AI | not part of this closure |

## 9. Strict status

Nothing here changes the Step 1 acceptance, D15, D19/D22, A07, P12, QC34/Stage A HOLD or qualifier state; no merge; no Drive write. The only code added is a characterisation test file; no production source changed in this segment.

## 10. Trace corrections (Manager review of 71580ae6, 2026-12-12)
- **B12 / ADD-4 consumer-feature eligibility** is `TrackerCore.eligible_asof` (stage_a/core/tracker_core.py, as-of replay `_replay(asof_seq)` over the Core's own journal, chain-status binding, qualified use HELD with `undetermined_inputs`). It is NOT `stage_a/tracker/historical_eligibility.py`, which reconstructs ML GENERATION eligibility (MLCore p313/p319/p361 two-part gate) and is a different object. Earlier rows that pointed B12 at historical_eligibility (R52 source-side re-read, R55 B-table, R57 remaining-work-map lines 29/71/74) are corrected by this note; the ADD-4 ledger schema and typed inputs remain source-absent. New tests (test_r57_b12_asof_replay_basis.py) pin that a captured `asof_seq` basis is unchanged by later records, including a later-appended record with an earlier timestamp; a mutant replaying at head fails 2 of 3.
- **dispose replay**: see section 7 and test_a_dispose_retry_of_a_superseded_report_returns_the_CURRENT_disposition. Uniform replay and any authenticated replay stay held under D-F/G; R7 s5 says exact old-report readback returns the old report, which `report_readback` does and a `dispose` retry does not; that difference is recorded, not changed.
