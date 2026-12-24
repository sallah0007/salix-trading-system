# R77 — leaf-only refusal, strict candidate certification, and the C1 decision record

Status: CODER_AUTHORED_EXECUTION (tests) / CODER_AUTHORED_READING (sources, code). CODER FINDING != SALIX DECISION. Nothing here adopts a source, approves a migration, closes a row or stage, qualifies a candidate, or changes a gate. No governing text is copied; sources are cited by Drive ID and section only.

## 0. Source read scope (actual)
| source | Drive ID | read by the Coder in this pass | note |
|---|---|---|---|
| Typed Schema Annex V1.2 (Matrix V5) | `13PE_pli3ZlFjjPdhHtWtLyyH2XdAv8XGA4FN0KGcIlA` | WHOLE document text (read-only), including the V1.2 overlay rule B (program opcode set equality), the retained V1.1 capability fields (`OPCODE_SET_USED`: keyed LIST of ENUM, cardinality `[1..N]`, canonical ascending opcode code, duplicates prohibited) and the V1.1 certification requirements | retained rules stay operative unless explicitly superseded; the overlay does not change the `[1..N]` cardinality |
| Parent V1.2 controlling overlay | `1i5P8zxQmvBDKz397BxIUKM8AnBY00-ItzLMOjNGOkRM` | NOT re-opened by the Coder in R77; the Manager's statement of its section 3 is relied on as MANAGER_CLAIM | INSUFFICIENT_EVIDENCE for a Coder reading in this pass |
| Registry (frozen) | `1eZThdektQNUc5uCNOM96K_rquZYOBoPMonjI3kX4CHo` | ADD-1 and section 9 (R76 pass; not re-read in R77) | explicit governed L2 applicability; non-applicability needs a governed correctness justification |
Sources preserved; no write, no adoption.

## 1. R76-M1 — leaf-only graphs (candidate path)
Defect (R76): `check_wire_declaration` accepted `[]` for a leaf-only program and a test expected it. The retained cardinality is `[1..N]`; exact empty-set equality does not satisfy it, and no source assigns a code to INPUT/CONSTANT.
Repair: `scalar.wire_operator_codes` still EXTRACTS `[]` for a leaf-only or constant-only graph (raw support kept: extraction success). `check_wire_declaration` now refuses every declaration (`[]`, `[1]`, ...) for such a program with `CAND_WIRE_LEAF_ONLY_CERTIFICATION_REFUSED_SOURCE_AMENDMENT_REQUIRED` (certification permission: refused until an explicit source amendment settles it). No code is invented; cardinality is not silently changed. A nonempty program needs a nonempty exact declaration (positive cases kept).

## 2. R76-M2 — strict candidate certification/evaluation
- `adapter.run_candidate_program_strict(program_bytes, meta, series, decl, ceiling_ref, ceiling_values, class_compat_accepted, wire_declared, opcode_mapping)` and `scalar.certify_candidate_strict`: every argument required; `None` declaration or mapping refuses (`CAND_STRICT_WIRE_DECLARATION_REQUIRED`, `CAND_STRICT_MAPPING_REQUIRED`) before any decode-dependent effect; no default mapping; the declaration is never generated from the bytes. One bytes object feeds decode, manifest, digest and wire extraction; declaration, mapping, decl and ceilings are deep-copied once. Order: Composer-internal name checks (separate, unchanged) then the independent wire check then the compatibility gate then evaluation: a refusal evaluates nothing (hook-verified).
- The prototype route `run_candidate_program` is unchanged: unsupplied declaration still evaluates and reports `wire_declaration = NOT_SUPPLIED`, no `certification_path` key. It is NOT claimed to satisfy the new contract. Result of the strict path reports `certification_path = STRICT_CANDIDATE_WIRE_DECLARATION`, `wire_declaration = VERIFIED_AGAINST_BYTES` and the unchanged unqualified labels.
- Tests: `tests/trk_stage_a/test_r76_wire_declaration.py` classes `Wire` (9, M1 expectations updated) and `Strict` (5): positive evaluation, absent declaration/mapping, malformed forms and mapping mismatch with the checker's codes, internal-name check still separate, leaf-only refusal before evaluation, compatibility gate not bypassed, snapshot stability and non-bytes refusal. Controls (each restored after): removing the strict-required guard fails 1; removing the leaf-only refusal fails 2.

## 3. R76-M3 — C1 decision record (design only; adoption-dependent runtime stays HELD)
### 3.1 Standing of the options
C2 (the L2 row requirement begins at the first maintenance) is NOT an equally compliant reading of Registry ADD-1: ADD-1 requires L2 applicability to be explicit per governed definition, and a requirement that exists only because a maintenance call happened is not a governed definition. C2 would need an explicit governing amendment. The runtime today follows the first-maintenance behaviour (R76 tests execute it); the HELD label in these documents is DOCUMENTARY and is not a claim that runtime delivery is blocked.
### 3.2 What already exists (CODER_AUTHORED_READING; reuse, no second authority)
- `Composition.L2Applicability(scope_ref, contract_ref, required)` is supplied at `accept_and_publish`; `tracker/l2_scope.py` (`ResolvedL2Scope`, `judge_l2_scope`, `adjudicate`) resolves it fail-closed: unbound, unknown, foreign (subject/version/scope/contract differ), candidate-not-admitted, stale, revoked all give UNAVAILABLE; only an admitted, current, unrevoked, exactly matching scope gives REQUIRED or NOT_REQUIRED_ADMITTED.
- An admitted NOT_REQUIRED scope records durable `L2` coverage with its basis (`note_l2_basis`, first basis wins) and the Core re-proves it at each fresh promotion (`_exemption_proven`).
- Coverage kinds in the Core: `SEGMENTS`, `ROWS`, `L2` (+ the `L2_NOT_REQUIRED` claim). `_expand`: SEGMENTS or an admitted `L2_NOT_REQUIRED` answers a required `L2` mark; NEITHER answers `ROWS`. `require_coverage` is durable and grow-only.
- Gap: the existing applicability concerns the STORED-VALUE (segment) L2 of the feature and is read at acceptance. Nothing resolves an applicability for the ROW/materialization L2; ROWS becomes required only at the first `record_row_maintenance`.
### 3.3 Recommended C1 design (for a Manager/Owner decision)
1. **Scope key (exact).** Feature id + feature version AND materialization scope (instrument, timeframe, materialization version) AND scope kind `ROWS`. A record for another feature/version/scope/kind is FOREIGN (existing `L2_SCOPE_FOREIGN` behaviour).
2. **Record fields.** The existing `ResolvedL2Scope` shape (scope_ref, contract_ref, feature_key, feature_version, required, admitted, current, revoked) plus: `scope_kind` (`STORED_VALUES` | `ROWS`), the materialization scope, `source_authority_ref` + `version` (the governing record, e.g. Registry ADD-1 contract binding), and, for NOT_APPLICABLE, the governed correctness justification ref. Extend the existing resolver slot; do not add a second resolver or registry.
3. **Outcomes.** REQUIRED => `require_coverage(key, "ROWS")`. NOT_APPLICABLE_BY_GOVERNED_DEFINITION (admitted, current, unrevoked) => a durable rows-exemption basis analogous to `note_l2_basis` (needs a new rows-scoped claim, because `L2_NOT_REQUIRED` does not answer ROWS). Absent / unbound / unknown / foreign / candidate / stale / revoked => UNAVAILABLE => `RECORDING_HEALTH = UNKNOWN / NOT_HEALTHY` per ADD-1, using the existing hard-hold request mechanism; no silent fallback to L1 or SEGMENTS-only health.
4. **When durable (before affected new consumption).** At the subject's first row publication (the existing BEFORE phase of the publication hook) and again at registration and at `recover_publication`, before any new window may bind. Never at first maintenance.
5. **Restart/recovery.** `recover_publication` re-resolves the record; a REQUIRED subject is not reaffirmed on SEGMENTS alone (already true once ROWS is durable); an exemption is re-proven, not trusted from durable state.
6. **Exemption currentness.** The record must be current and unrevoked at every fresh promotion (existing `_exemption_proven` pattern); revocation or staleness re-opens verification.
7. **Excluded:** a universal ROWS trigger, a blanket exemption, a default-policy change, any migration or rewrite of historical R73 evidence (separate P-1 material, non-operative).
### 3.4 Why implementation stays held
Step 3 (absent record => UNKNOWN) changes today's delivery behaviour for every subject with published rows and no record, i.e. a default-policy change; the records themselves do not exist. Both need adoption.
### 3.5 Remaining decider and inputs
- **Decider:** Manager recommends, Owner decides (SALIX governance), recorded by the Manager in Drive.
- **Decision text to record:** "C1 adopted: row/materialization L2 applicability is a governed per-feature-version/scope record resolved through the existing L2 scope resolver; absent record = L2 UNAVAILABLE = Recording Health UNKNOWN; C2 not adopted" (or an explicit Registry amendment adopting C2).
- **Inputs needed:** (a) the governed applicability records (or a statement that none exist) for each existing feature version with published rows; (b) the transition rule for already-published subjects with no record; (c) authority for the new rows-scoped exemption claim. A coder segment would be commissioned after (a)-(c).

## 4. Held and not claimed
No migration; no historical rewrite; no source adoption; no class acceptance or governed numbering invented; no closure/merge/gate; D4/Parent independence with the Manager.


R78 additions to section 3.3 (from executed controls, see [R78](TRK-STAGE-A-R78-SAME-PROGRAM-ARTIFACT-BINDING-AND-C1-CONTROLS.md)): the requirement must be made durable BEFORE the verification request (a crash after only the request is healed by SEGMENTS-only recovery; after only the requirement it is held); the Core subject key has no materialization component and coverage is grow-only, so a mixed required/exempt rule needs a materialization-granular key and a rows-scoped exemption claim; revocation writes the request before new use.
