# TRK Stage A - Step 3 dependency package (generated, R57)

Coder findings and recommendations only; CODER FINDING != SALIX DECISION. Nothing here decides, waives or clears a gate. Source: `TRK-STAGE-A-R57-COMPONENT-QUEUE-62.csv` (62 component rows) plus the A07 evidence record.

Queue status counts: IMPLEMENTATION_ACTIONED 15, MANAGER_REVIEW_OR_RECORDING_REQUIRED 15, OPERATIONAL_INSTANCE_OR_QUALIFICATION_REQUIRED 8, SOURCE_DESIGN_DECISION_REQUIRED 20, SOURCE_SUPPLIED 4.


## Genuine missing decisions (grouped; each row stays in the queue with its own consequence)

| Group | Decision / input | Owner | Rows | Coder recommendation | Blocks |
|---|---|---|---|---|---|
| S3-1 | Principal appointment and resolver install point | Owner (D2 appoints); D1 install point already recorded by Manager, admission/permission held | D1, D2, B22, TR-02 | The D1 install point is recorded (tracker_identity.store._governed_construction_authority via ConstructionAuthorityBinding to ClaimService.authorizes; production default refuses). Remaining: the Owner appoints the D2 principal set and the principal/source admission is made; nothing is installed until permitted. Until then accept_finding and TR-02 stay held. | qualified resolver, accept_finding principal admission, TR-02 admission |
| S3-2 | Normative bytes: wire layouts, ENUM/REF_TYPE/opcode assignments, QuantManifest bytes | Spec owner (A02/Spec function) | D3, D13, B01, B06, TR-01, TR-03, TR-04 | Approve the R54_DECISION envelope/code-table proposal where it matches the source, or supply the normative bytes. All current hashes stay labelled CANDIDATE until then. | pipeline wiring of admit_observation, durable record encoding, normative hash pins |
| S3-3 | Health profile, thresholds and non-required-consumer rule | Health function (D17/D18); Spec function (B16) | D17, D18, B15, TR-08, B16 | Supply the per-subject profile home and thresholds. For B16 the Coder recommends keeping UNDETERMINED non-required consumers fail-closed (current behaviour) unless the Spec owner states otherwise. | Health EXPECTATION admission, subject coverage |
| S3-4 | Specification statements the code cannot invent | Spec function / Research function | B04, B08, B09, B11, B12, D6, D8 | Decide each missing statement (battery content, similarity detector scope, response-package reference, allowed lifecycle edges, ADD-4 ledger schema, section-27 applicability and keys, DIRECT_TRACKER_FEATURE selector). Recommendations are in the queue column held_input_owner_consequence. | the named prototype/fail-closed paths only |
| S3-5 | Provider and operational qualification (D10 storage vs unbound scheduler/policy; D12' external qualification/history only) | Platform / Registry / Research / Drive admin / Manager-Owner (D16) | B18, B19, B20, D5, D16, A07-3, TR-11, D10, D12' | Qualify providers (restore/split-brain, evidence store, battery instance), measure SETTLEMENT_DELAY, supply the Drive Activity export. D10: the owning journal/HEAD storage path is the part that can be qualified; the shadow scheduler (`ml/shadow_publication` has NO production caller) and the lifecycle edge/policy named on the detailed D10 row remain UNBOUND source/operating items. No engineering-complete claim is made for D10 as a whole. | source/operational qualification, any promotion beyond simulation |
| S3-6 | Manager recordings and independent derivations | Manager / Owner / Codex | B17, B24, D4, D7, A07-1, A07-2, A07-4, TR-05, TR-09 | B17 wire object is a source decision (not inferred). Name the certified-ABSENT certifier (D7), have Codex re-derive the oracle (D4), confirm A07 qualifiers per D22/D24/D26 (A07-1), keep QC34 ALERT(HOLD) (A07-4). | independence claims, A07 awards, QC34, review of TR-05/TR-09 |

## Recorded or settled since the queue was written (history preserved in the status column)
B05: RECORDED_8Dec: Owner reservation recorded from frozen Master s6; no downgrade authorized or proposed; downgrade path stays unapproved. Not outstanding. (Tracker B05 = reconstructability reservation; unrelated to Composer B05 manifest producer.), D1: INSTALL_POINT_RECORDED_ADMISSION_HELD: Manager recorded the prospective install point at code scope (tracker_identity.store._governed_construction_authority(verified) -> stage_a.tracker.ConstructionAuthorityBinding -> tracker_component.claims.ClaimService.authorizes; PR #408 comment 7511452954, MANAGER_CLAIM; 9 binding tests passed). Production default still refuses, installed=false. Principal/source admission and permission to install remain held., D12': DECIDED_AND_IMPLEMENTED: the trigger was positively decided by the Register (Manager: decision 3) and implemented (gateway/v038.py status_for_reason: exact-match unknown reasons REJECTED_FAIL_CLOSED, late admission REQUEST_AFTER_CUTOFF; Step 1 accepted at d4e845e2). The need for a new decision ended; only external qualification/history remains (S3-5). Original status kept as history., D9: RECORDED_8Dec: Manager code-side mapping recorded (comment 7511366134, receipt stands). Not outstanding. Grants no authority.

## Rows not in a decision group
Implemented/source-supplied and needing no decision: D12, D14, TR-06, TR-10.

## Implemented at their scope, input or decision still required
These rows are built and tested at their own scope; each still lists an input, instance or decision owned elsewhere in its held_input_owner_consequence field.
B02, B03, B07, B10, B13, B14, B21, B23, D11, D15, TR-07, TR-12, TR-13, TR-14, TR-15.

## A07 decisions (separate)
Row 11/12/15/16/18/20/21/95-97/98/100 duty is stated at master level; the historical detail needs an incorporation decision under ML Core V1.16 p459 (Manager). The redelivery caller and trigger identity, MISSED-versus-QUARANTINED taxonomy, closure producer, resolved-through epoch/version carrier and the upstream-model fields of rows 1-3 belong to the ML source/operating roles. None changes a qualifier: all 100 stay UR/unawarded.
