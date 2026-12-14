# R68 Manager-ready records, reconciliation and post-decision engineering (non-operative)

STATUS = CODER FINDING != SALIX DECISION; NO_STEP_AUTO_AUTHORIZES_THE_NEXT = TRUE. These are concrete, NON-OPERATIVE proposed records for the Manager's own decisions (Manager findings R67-M2 and reconciliation item 3). Nothing here designates a home, assigns an identifier, appoints, admits, activates, qualifies or verifies anything. The independent D4 and Parent s3 determinations and every formal Manager decision remain the Manager's. DERIVATION_CLASS = CODER_AUTHORED_READING for source statements and CODER_AUTHORED_EXECUTION for repository facts; INDEPENDENTLY_DERIVED is claimed for nothing. REPRODUCIBLE_BY_MANAGER = YES.

Source checks: the Manager's live reads of Master Health V3 `1paXK6vPORaZ4QtQo3Vv3f49h7w2oHVt1-McSC2g6Bkk` (modified 2026-09-25: section G requires a governed profile or home, none promoted, runtime NOT READY) and Typed Annex V1.2 `13PE_pli3ZlFjjPdhHtWtLyyH2XdAv8XGA4FN0KGcIlA` (modified 2026-09-23: IMPLEMENTATION AUTHORITY = NO; no unspecified or default ceilings) are carried. The Coder re-opened the Annex and News Hub V2 (`1GSaxvVSkRmJDOgr7SqbPO2vHmuWEASVHzmn6Nuc5Ehw`) read-only on 14 Dec 2026. Master Health V3 was not re-opened by the Coder in R68; its statements here come from the Manager's check and from the repository profile candidate, which cites it. Citing a governing byte source does not grant implementation authority (P-04).

## 1. How the 59 parts are covered

[Per-part records](TRK-STAGE-A-R68-PART-RECORDS.md) (generated) give, for every part, the exact data needed, the facts derivable from the repository, why the rest cannot be derived, the decider, the consequence, proposed decision text and alternatives. Parts whose only honest content is "an external fact is missing" say so with the field list (for example DG-12, DG-16, DG-17); none was fabricated to reduce a count. The two parts the Manager named are expanded below.

## 2. S-3 buildability, corrected
The R67 sentence "D-7 and D-3 alone make S-3 b1/b2 buildable" is withdrawn as too broad. See the [S-3 specification proposal](TRK-STAGE-A-R68-S3-SPECIFICATION-PROPOSAL.md): S-3a (scalar programs and the b1/Event/Daily objects) is fully specified after the recommended choices; the shaped-operand forms are a separate, still-proposed subset S-3b and stay refused.

## 3. DG-09 (P-09): four acts that must not be confused

| Act | What it supplies | Fields it needs | Decider | Does it enable admission? |
|---|---|---|---|---|
| 1 Home designation | where the profile lives | home name; carrying document id and version; owning function | Manager | NO |
| 2 Complete profile content | the profile record itself | the 27-field B0 mapping with every slot supplied; U1 id/version, U2 subject identity, U3 producer identity/version/integrity scheme/HEALTH_EVENT_ID derivation/PRODUCER_SEQUENCE scope, U4 cadence assertion function, D18 vocabulary, thresholds, validity durations, flap limits, critical set, reason-code registry with recovery classes | Health function (with Registry/Context owner for U2, Platform/Security for U3) | NO, content only |
| 3 Admission and activation | the exact record returned by a supplied authority lookup, then activation | profile record bytes; authority lookup instance; Manager activation record | Manager | YES, only with acts 1 and 2 present |
| 4 Runtime qualification | real producer and providers behave as specified | producer instance, provider evidence (U6), run evidence | Platform/Owner | required for any operational claim |

Repository facts (evidence, not decisions): `HealthProfileRegistry.admit` returns UNSATISFIED with NO_AUTHORITY_RECORD when no authority record exists and refuses a different record under the same id and version; `resolve_for_envelope` refuses an envelope whose profile does not resolve; every Health decision stays `qualified=False` (`stage_a/health/profile_registry.py`, tests `test_r56_health_profile_registry*`). With acts 2-4 absent, every emission and admission path refuses or reports UNKNOWN; none returns HEALTHY (profile candidate section 10, item 5).

Proposed RECORD 1 (home designation only), alternatives and consequences:
- Naming scheme PROPOSAL: the home token is the source's own `NEWS_CONTEXT_HEALTH_PROFILE_HOME`; the envelope fields are `HEALTH_PROFILE_ID` and `HEALTH_PROFILE_VERSION`; proposed values for later assignment: id `NEWS_CONTEXT_HEALTH_PROFILE`, version `1`. The Matrix may assign others. No profile hash can exist until act 2 is complete and the record bytes are fixed; the hash is then `domain_hash` over the canonical record (candidate domain `SALIX_HEALTH_PROFILE_RECORD_CANDIDATE_V1` in the code) and is recorded by the Manager, never invented.
- Option A (recommended): a registry object under the Health function, because Master Health V3 section A keeps News/Context Health a separate home. Option B: a section inside Master Health Core (couples the profile to a frozen core document). Option C: a Matrix-promoted standalone document.
- Consequence of any option: designation unblocks drafting act 2 under a named owner and a named carrying document; it unblocks nothing at runtime.

## 4. DG-18 (P-18a..j): populated records

### 4.1 P-18a release-identity inputs: reviewed snapshot of R75 at commit 2efe9d39 (fixed, dated 14 December 2026)
One coherent tuple, every cell read at the same commit. It names inputs only (CODER_AUTHORED_READING for repository facts; CODER_AUTHORED_EXECUTION for the receipts' test runs). The documentation commit that carries this section is LATER than the commit named and is not named here; it changes the commit and tree but, being documentation only, not the receipts, the code tables or the runtime head. The R75 hosted run is NOT part of this snapshot (the document precedes the push); it is reported separately on the actual final head. Re-read the tuple at the commit you are citing.
| Item | Value | How to reproduce |
|---|---|---|
| commit (R75 evidence head, draft #413) | `2efe9d399a1571d19c0f3d2be43c6287415212a4` | `git rev-parse` on that commit |
| tree | `4233def751b2d18349be9121fc762a9d19f705cf` | `git rev-parse 2efe9d39^{tree}` |
| candidate code tables | `stage_a/schema/candidate_code_tables.py`, sha256 `41d420d3a4edbe2d32ee3f035b49f9cf4dbab00efea28a48ee3b01a69cc80717` | `sha256sum` (unchanged since R67; re-checked by the R68 test) |
| row receipt (R57) | `tools/r57_row_receipts_13dec.json`, sha256 `8c1e03e2cb75da59233392c4268fbfdf85d8f6664939130c1c078b79ca3ee5b7`, runtime head `91be3cfb7841aff31c7ce4ae6f3b3e74cb107da0`, code digest `f7b7a2e64517980a65816475ed1e82a519d3e72aa7d8af6e4efe807a8702bcdb` | `sha256sum` and field `runtime_head`; `python tools/r57_row_receipts.py verify` |
| row receipt scope | the pointed set of 62 rows / 59 parts: 1,899 collected, 1,898 passed, 1 skipped (`test_r57_r06_pa_edit.RealBytes.test_real_original_and_case_table`, the R06 real-originals case), 242 passing subtests not attributable to a file; JUnit sha256 `04a1043a08302491530cb2984b75a153f73da986fa0dabbef3b0f60fe1ee7123`, collection sha256 `6ce6221f99e87c7cd43a3ffb4e2c55d1d08f659fe15e6b585cc793c2d65ba4b0`; the code digest covers ALL of `stage_a/**`; it includes `tests/trk_stage_a/test_r74_runtime_repairs.py` (rows TR-04, TR-11, B14) and `tests/trk_stage_a/test_r75_upgrade_compat.py` (rows TR-04, B14) and holds NO candidate-package test | receipt fields `collected`, `totals`, `unlisted_passed_subtests`, `code_digest`, `junit_sha256`, `collect_sha256` |
| candidate receipt | `tools/evidence/r72_candidate_receipt.json`, sha256 `98b02bba6e92708c8712270e76a65dc9e9f45f7d2eb94bbaa016b10ad9ad81c0`, runtime head `8f5ee969e79e23361347a6dd3c711ad7838f8091` (UNCHANGED from R72) | `sha256sum`; `python tools/r70_candidate_receipt.py verify` |
| candidate receipt scope | the candidate S-3a package (10 covered files, 46 tests) ONLY; runtime-bound: executed at `8f5ee969`; no `stage_a/candidate_s3a/` file changed in R74, so the covered files are digest-identical at this commit (verifier prints `[]`) and it is not re-executed here; it is not the row receipt | receipt fields `binding`, `covers`, `files`, `junit_counts` |
| runtime vs evidence head | `91be3cfb` (R75 tests, docs, tool pointers) to `2efe9d39` (receipts, closure map, symbol trace) changes no `stage_a/` or test file | `git diff 91be3cfb 2efe9d39 --stat` |
| changed runtime files vs R74 (`551a5e2a`) | NONE: no `stage_a/` file changed in R75 (the code digest equals the R74 one); the pointed test set gained `test_r75_upgrade_compat.py` and changed `test_r74_runtime_repairs.py`, so the row receipt was regenerated | `git diff 551a5e2a 2efe9d39 --stat -- stage_a` |

#### 4.1-R74 Historical R74 snapshot (the R74-reviewed head 551a5e2a; SUPERSEDED as current by 4.1 after R75 regenerated the row receipt; kept whole)
One coherent tuple, every cell read at the same commit (R74, historical). It names inputs only (CODER_AUTHORED_READING for repository facts; CODER_AUTHORED_EXECUTION for the receipts' test runs). The documentation commit that carries this section is LATER than the commit named and is not named here; it changes the commit and tree but, being documentation only, not the receipts, the code tables or the runtime head. The R74 hosted run is NOT part of this snapshot (the document precedes the push); it is reported separately on the actual final head. Re-read the tuple at the commit you are citing.
| Item | Value | How to reproduce |
|---|---|---|
| commit (R74 evidence head, draft #413) | `929a78645573e49fccf7c9951f9cd2b913ecd55f` | `git rev-parse` on that commit |
| tree | `27f8ee46647a3dae2baeb7b648be54ab2b55f3f6` | `git rev-parse 929a7864^{tree}` |
| candidate code tables | `stage_a/schema/candidate_code_tables.py`, sha256 `41d420d3a4edbe2d32ee3f035b49f9cf4dbab00efea28a48ee3b01a69cc80717` | `sha256sum` (unchanged since R67; re-checked by the R68 test) |
| row receipt (R57) | `tools/r57_row_receipts_13dec.json`, sha256 `b2d8331aaa85a2293fefb335a66c6aebb71212236e5f2e4b6a062cb840e0a506`, runtime head `dd4b6de3335b19ca56e835e21f2d2845442d219b`, code digest `f7b7a2e64517980a65816475ed1e82a519d3e72aa7d8af6e4efe807a8702bcdb` | `sha256sum` and field `runtime_head`; `python tools/r57_row_receipts.py verify` |
| row receipt scope | the pointed set of 62 rows / 59 parts: 1,891 collected, 1,890 passed, 1 skipped (`test_r57_r06_pa_edit.RealBytes.test_real_original_and_case_table`, the R06 real-originals case), 242 passing subtests not attributable to a file; JUnit sha256 `3df44e1ce1723d873d3a3d2c51e3f5d7a9bbba269739554b401ec529b89fabba`, collection sha256 `d3738c124dc4218da90c5a24d6a7ecb128f2d2f29bc3bece8fe51bb5cd9f821e`; the code digest covers ALL of `stage_a/**`; it includes `tests/trk_stage_a/test_r74_runtime_repairs.py` (rows TR-04, TR-11, B14) and holds NO candidate-package test | receipt fields `collected`, `totals`, `unlisted_passed_subtests`, `code_digest`, `junit_sha256`, `collect_sha256` |
| candidate receipt | `tools/evidence/r72_candidate_receipt.json`, sha256 `98b02bba6e92708c8712270e76a65dc9e9f45f7d2eb94bbaa016b10ad9ad81c0`, runtime head `8f5ee969e79e23361347a6dd3c711ad7838f8091` (UNCHANGED from R72) | `sha256sum`; `python tools/r70_candidate_receipt.py verify` |
| candidate receipt scope | the candidate S-3a package (10 covered files, 46 tests) ONLY; runtime-bound: executed at `8f5ee969`; no `stage_a/candidate_s3a/` file changed in R74, so the covered files are digest-identical at this commit (verifier prints `[]`) and it is not re-executed here; it is not the row receipt | receipt fields `binding`, `covers`, `files`, `junit_counts` |
| runtime vs evidence head | `dd4b6de3` (code, tests, register 7.29) to `929a7864` (receipts, closure map, symbol trace) changes no `stage_a/` or test file | `git diff dd4b6de3 929a7864 --stat` |
| changed runtime files vs R73 (`17b2841b`) | `stage_a/ops/read_model.py`, `stage_a/tracker/materialization/row_store.py`, `stage_a/tracker/row_acceptance.py`, `stage_a/tracker/row_maintenance.py`, `stage_a/tracker/typed_profile.py`, `stage_a/tracker/verification/row_step_verifier.py` | `git diff 17b2841b 929a7864 --stat -- stage_a` |

#### 4.1-R72 Historical R72 snapshot (the R73-reviewed documentation head 17b2841b; SUPERSEDED as current by 4.1 after R74 regenerated the row receipt; kept whole)
One coherent tuple, every cell read at the same commit (R72, historical). It names inputs only; it is a Coder reading (CODER_AUTHORED_READING for repository facts, CODER_AUTHORED_EXECUTION for the receipts' test runs) and the hosted-run row is the Manager's own raw-log check (R72 review), carried here as a Manager claim. The documentation commit that carries this section is LATER than the commit named and is not named here; it changes the commit and tree but, being documentation only, not the receipts, the code tables or the runtime head. Re-read the tuple at the commit you are citing.
| Item | Value | How to reproduce |
|---|---|---|
| commit (R72 final head, draft #413) | `41a1b33ba8c44a23678c8b4e42b7e132b6be53bd` | `git rev-parse` on that commit |
| tree | `7c83bca52eacc0bc0c264189c23e5abb706675ad` | `git rev-parse 41a1b33b^{tree}` |
| hosted run | 49252045271, jobs 151524307161 (CPython 3.12) and 151524307646 (3.13), each 5807 passed, 1 skipped, 605 subtests, on exact head 41a1b33b | Manager-verified at the raw logs (R72 review); the run belongs to 41a1b33b only |
| candidate code tables | `stage_a/schema/candidate_code_tables.py`, sha256 `41d420d3a4edbe2d32ee3f035b49f9cf4dbab00efea28a48ee3b01a69cc80717` | `sha256sum` (unchanged since R67; re-checked by the R68 test) |
| row receipt (R57) | `tools/r57_row_receipts_13dec.json`, sha256 `e30a9d26a1f67b4c393138b75185a72032561e11690a6b70e7990b780424772c`, runtime head `8f5ee969e79e23361347a6dd3c711ad7838f8091`, code digest `969ea921f19133af07473b0e75fb60decd0b8de5bf336cb2708139460b101426` | `sha256sum` and field `runtime_head`; `python tools/r57_row_receipts.py verify` |
| row receipt scope | the pointed set of 62 rows / 59 parts: 1,876 collected, 1,875 passed, 1 R06 originals skip, 242 passing subtests not attributable to a file; the code digest covers ALL of `stage_a/**`; it holds NO candidate test and does not cover the candidate | receipt fields `collected`, `totals`, `unlisted_passed_subtests`, `code_digest` |
| candidate receipt | `tools/evidence/r72_candidate_receipt.json`, sha256 `98b02bba6e92708c8712270e76a65dc9e9f45f7d2eb94bbaa016b10ad9ad81c0`, runtime head `8f5ee969e79e23361347a6dd3c711ad7838f8091`, JUnit sha256 `6ee8cc990a217688503a564324dc33f929e0e268c0d1ae3f525be4e1d2766641`, collection sha256 `131a5b8a2296cab61ed6255c2564ae0fb11b2005d95c6a3e843e7519148a03d1` | `sha256sum`; `python tools/r70_candidate_receipt.py verify` |
| candidate receipt scope | the candidate S-3a package (10 covered files, 46 tests: codec 20, adapter 21, docs 5; 0 failures, 0 errors, 0 skips) ONLY; RUNTIME-BOUND: executed at `8f5ee969`, covered files digest-identical at 41a1b33b, not re-executed there; it is not the row receipt | receipt fields `binding`, `covers`, `files`, `junit_counts` |
| runtime vs final head | 8f5ee969 to 41a1b33b changes no candidate source or test; it adds the R72 candidate receipt files, the regenerated R57 row receipt and its evidence files, regenerated closure-map, symbol-trace and row-audit rows, and the pins of this document | `git diff 8f5ee969 41a1b33b --stat` |

#### 4.1-H Historical R67 tuple (SUPERSEDED as current; kept as its own evidence, not edited cell by cell)
Every value below belongs together at R67 and nowhere else. The R67 receipt bytes no longer exist in the working tree (the receipt file was regenerated at R70, R71 and R72 because its code digest covers all of `stage_a/`); they exist at their own ref.
| Item | R67 value | How to reproduce |
|---|---|---|
| commit / tree | `d7fa352eb07582db2f5b5f8f08b20a82cb562c21` / `03c8db1d5ded4cb60f2fdf7efbb67a34d45f7e96` | `git rev-parse d7fa352e` and `d7fa352e^{tree}` |
| row receipt at that ref | runtime head `7a7522d4aac35b832f62b12f2dfc9d02a3794a24`, sha256 `bbcd84ee856444fec433c36bd44813507c134cedcdd64396310944be15dc4477`, code digest `b595bdd1153ca3f21207b358a1c115aa7002fb13417a4724fc3c7bc997f80da9` (1,876 collected, 1,875 passed, 1 skipped) | `git show d7fa352e:tools/r57_row_receipts_13dec.json \| sha256sum` |
| candidate code tables | the same sha256 as the current snapshot (`41d420d3a4edbe2d32ee3f035b49f9cf4dbab00efea28a48ee3b01a69cc80717`) | `git show d7fa352e:stage_a/schema/candidate_code_tables.py \| sha256sum` |
| hosted run | 49227545998, jobs 151443441390 and 151443441702, each 5747 passed, 1 skipped, 605 subtests | Manager-verified at the raw logs (R67 review) |
The R67 statement that later documentation-only commits leave the receipt unchanged was true for R68 and R69 only. It does not hold across R70 to R72, which changed `stage_a/` and therefore regenerated the row receipt; use 4.1 for the current reading.

The object is not a governing wire object (0 hits for "release identity" in searched sources): it names inputs only. Recorded-by and recorded-at are the recording Manager's facts.

### 4.2 Dispositions with current source-backed state, proposed record and alternatives
| Part | Current state (evidence) | Proposed record (non-operative) | Alternative |
|---|---|---|---|
| P-18a B17 | release-identity wire object not recovered in the bounded Blueprint prefix (map row B17) | record the object of 4.1 as inputs only | wait for a Blueprint-defined wire object |
| P-18b B24 | Manager confirmed the schema is placed later in Blueprint section 22; no code pointer (map row B24) | "B24's detailed schema is not yet authored; B24 remains unimplemented" | Manager names the later blueprint document |
| P-18c D1 | install point recorded; production default refuses (`stage_a/authority.py`, `test_r55_tr02_single_path`) | admission held until the Owner's DG-16 appointment record | none before DG-16 |
| P-18d D4 | CODER inputs only: `test_r56_d4_annex_vectors.py` (9 tests), `test_r56_d4_manifest_hash_vectors.py` (5 tests), `tools/r57_registry_golden.py`, `stage_a/schema/independent.py`; all same-author | "D4 independent re-derivation pending; Coder inputs are not independent evidence" | none: only Manager/Codex re-derivation closes it |
| P-18e D7 | 0 hits for certified ABSENT; absence binding exists (`outcome_binding.py`, `test_r21_absence_binding`) | "no certified-ABSENT certifier role is defined; absence is never certified by code" | define role with certifier, scope, interval |
| P-18f | accepted Step 1 reason-to-status rule implemented (`v038.py`) | "no extension defined; the accepted rule stands" | list new reasons and statuses |
| P-18g A07-1/2 (A07-4 is the QC34 decision, P-18h) | A07-1 `tools/a07_r47_member_reconcile.py`; A07-2 `docs/a07/A07_R44_R06_V240_RECORD.md`, `tools/r57_r06_pa_edit.py`; the R06 real-bytes case is the one hosted skip and the R06 original is excluded from search | Manager records per-qualifier confirmations (A07-1, with the ML source owner) and R06 reconciliation (A07-2); candidate readings are not confirmation | none |
| P-18h QC34 | ALERT(HOLD) in the retained headers; Owner holds | "QC34 remains ALERT(HOLD) until the Owner decides otherwise" | Owner release (Owner act only; the Coder does not recommend it) |
| P-18i Composer upstream | `intake.py`, `test_r57_composer_verifier_profiles`; relation named in CA/R7 headers | Manager names the relation; until then Composer producer wiring (TR-05) stays held | keep held |
| P-18j Parent s3 | same-author verification code; TR-09 typed modules with caller tests | Manager records whether the Manager/Codex re-derivation satisfies Parent s3 independence | keep pending |

## 5. Reconciliation (completion plan, decision material, dispositions, register)
- The completion plan 4.7 stays the single b1/b2 worksheet. R68 adds the S-3 specification proposal for what 4.7 leaves open and does not introduce a competing scheme. Plan line 169 (shaped operands) and line 173 (MAX_STATE_ELEMENTS counting) are answered by specification sections 3.5-3.7 as PROPOSALS.
- R67 P-01c ("alias" recommendation) is withdrawn as stated and replaced by specification 3.4 (R-C1 recommendation with R-C2 and R-C3 alternatives, none automatic).
- R67 P-02d is superseded by specification 2.3 and 2.4; R67 P-09 and P-18 text is superseded by section 3 and 4.2 here and by the per-part records.
- The 62-row inventory and the separate Registry/A07 items keep their scope; no row disposition, lane or count changes in R68 (no pointer or runtime change).

## 6. Post-decision engineering actually required (what "mostly inputs, not code" means; a Coder assessment, not a Manager finding)
| Segment | Needs decided first | Engineering then required (modules and tests) |
|---|---|---|
| S-3a typed byte landing (scope R69-S3A-V1, see the [R69 S-3a byte table](TRK-STAGE-A-R69-S3A-BYTE-TABLE.md)); R70: an ISOLATED candidate of all eight objects exists (BUILT_CANDIDATE, SYNTHETICALLY_INTEGRATED, GOVERNED_NOT_ADOPTED, OPERATIONALLY_UNQUALIFIED: [R70 candidate build](TRK-STAGE-A-R70-CANDIDATE-BUILD.md)); R71 repaired it to profile V2 (see register 7.26); the GOVERNED landing below still waits on its decisions | D-7, D-3, the R69 byte table recommendations D-S3A-01..27 (including the scalar ceiling counting rules D-S3A-23..25, which are prerequisites of S-3a, not S-3b) | new typed codec modules for Observation, FINAL identity, snapshot manifest, H1, H2, EVENT_RECORD, DAILY_EVENT_STATE_RECORD and the scalar program (behind the existing encode/decode interfaces), replacement of JSON candidate hashes, regeneration of goldens, updates to `ceilings.py` counting (3.7), refusal lists in `schema.py`, new codec and negative tests X-01..X-14, mutation-proof of each refusal |
| S-3b shaped forms | S-3a plus adoption of 3.5-3.7 and the data-flow choice | wire `typed_shapes.py` into schema/evaluator/manifest, add STATE_READ and constant nodes, multi-output transition programs, X-09, X-10 |
| Registry Batch 2 (S-1) | D-1..D-5, D-7/D-3, explicit release (held) | RAJ reference adapter, commit unit, projection, effect code, vector reclassification |
| S-4 Composer/lifecycle/relationship/ledger | DG-06, 07, 10, 14 records | edge enforcement, ledger, selector binding; instances bound at a composition root |
| S-5 Health | DG-08, DG-09 acts 1-3 | profile admission through the registry, subject coverage, thresholds as supplied |
| S-6 shadow/ML | DG-11 | event-id derivation, J2/reverse-H1 instances |
| Not code | DG-12, 16, 17; most of DG-18 | measurements, appointments, qualification, Manager recordings |
So the remaining engineering is real (S-3a/b, Batch 2 and the S-4..S-6 bindings are substantial) but each piece waits on a named decision; the unbound seams and instances are external. No completion percentage is claimed.

## 7. Self-review notes
Contradictions checked: the R67 buildability sentence (withdrawn), P-01c alias wording (withdrawn), the closure-map counts (unchanged). Unsupported effectiveness claims: none; every "after decision X buildable" statement is conditional and names its remaining dependency. Hidden implementation choices found and surfaced: INSTRUMENT_ID/TIMEFRAME_ID representation, Event/Daily slash-item resolution, opcode-count rule (operators versus all nodes), state-read data flow, window closure. Not re-verified in R68: Parent V1.2 text, Master Health V3 text (Manager-read), Matrix V5.
