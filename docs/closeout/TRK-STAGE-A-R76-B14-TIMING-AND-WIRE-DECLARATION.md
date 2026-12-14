# R76 — B14 upgrade timing (conformance) and candidate wire-declaration check

Status: CODER_AUTHORED_EXECUTION / CODER_AUTHORED_READING. CODER FINDING != SALIX DECISION. Nothing here adopts a source, approves a migration, closes a row or stage, qualifies a candidate, or changes a gate. No governing text is copied; sources are cited by Drive ID and section only.

## Track 1 — when the R73 -> R74/R75 evidence difference becomes visible

### What the code does (CODER_AUTHORED_READING, `stage_a/tracker/`)
- `row_maintenance.record_row_maintenance` makes the subject REQUIRE its rows (`core.require_coverage(key, "ROWS")`, durable, grow-only) at its FIRST call. Row publication, `recover_publication` and `register_row_maintenance` do not.
- `Composition.recover_publication` re-verifies stored SEGMENTS and reaffirms health with `covers=("SEGMENTS",)`. A subject whose durable requirement already includes ROWS is therefore NOT restored by it.
- The Composition hooks (`_on_publication`, `_sync_population`, `_use_sync`) act only where `"ROWS"` is already required.
- Consequence over HISTORICAL (R73-accepted) rows: before the first maintenance the subject does not yet require rows, so SEGMENTS-only health lets NEW windows deliver; after maintenance finds `ROW_REVERIFICATION_DIFFERS_FROM_ACCEPTED_EVIDENCE` and records a non-pass, new windows are denied; with ROWS coverage already durable from an earlier pass, they are denied before any new maintenance.

### Executed (R76 evidence, `tests/trk_stage_a/test_r76_upgrade_timing.py`, legacy RowL2 and Typed routes, 8 tests)
Every case uses a TRUE restart: a new Core over the same journal, a new publication writer epoch, a new Composition and Gateway, then `recover_publication` with the owning stored inputs.
| id | case | result |
|---|---|---|
| a | never maintained, historical rows | health reaffirmed; fresh windows steps 0 and 1 deliver on FW and ML after restart AND after registering the row binding; the first maintenance records non-pass (twice on repeat); later windows deny |
| b | ROWS coverage durable from an earlier verified pass | SEGMENTS-only recovery does NOT reaffirm; fresh windows deny BEFORE any new maintenance and stay denied |
| c | an immutable final outcome committed earlier | the same window request replays the identical Binding / included result after the non-pass; NEW windows deny |
| d | current (R74/R75) twins | verify, deliver, also across a second restart |
Control: removing the ROWS requirement from `record_row_maintenance` makes both `test_b` cases fail (checked, file restored). LIMITS: the historical acceptance is the fidelity-checked R73 emulation (`test_r75_upgrade_compat.r73_era`), NOT a store physically written by the real R73 code. The Manager's own real-R73-store run is separate evidence and is not claimed here. R75 statements are limited accordingly: R75 demonstrates denial AFTER maintenance (and after prior coverage); it does not establish denial before maintenance. (The R75 E6 wording was also narrowed: its repeated legacy run is WARM, on one composition instance.)

### Source review (CODER_AUTHORED_READING)
Registry `1eZThdektQNUc5uCNOM96K_rquZYOBoPMonjI3kX4CHo`, ADD-1 (Recording / Materialization Verification) and section 9: L2 applicability is explicit per governed definition (`L2_REQUIREMENT = REQUIRED | NOT_APPLICABLE_BY_GOVERNED_DEFINITION`); REQUIRED with the verification path unavailable yields `RECORDING_HEALTH = UNKNOWN / NOT_HEALTHY`; no silent L2->L1 fallback; a consumer requiring healthy recording evidence must not bind on L1-only evidence. The page range p203-212 was not separately addressable in the text read (Drive text has no page numbers): INSUFFICIENT_EVIDENCE for the page mapping; the section text above is what was read.

### Source-backed gap and the open governing decision (not decided here)
The source makes L2 requirement a property of the governed verification contract. The repository knows a subject "requires rows" only from its first maintenance record. For a subject that has published rows but has never been maintained, no repository input says whether its row L2 is REQUIRED. Two concrete choices, both for the Manager/Owner:
- C1: declare, per feature version, the row `L2_REQUIREMENT` at admission (a governed input; a never-maintained REQUIRED subject would then hold health UNKNOWN until its first verification). Needs a governed source record; not inferable.
- C2: keep the current behaviour (requirement begins at the first maintenance) and state it as the governed rule. (R77: C2 is NOT an equally source-compliant reading of ADD-1; it needs an explicit governing amendment. See the R77 document, which prepares C1 as the recommended design.)
Not done: a universal new ROWS trigger, changed legacy defaults, migration, evidence rewrite, weakened control. Upgrades of historical row evidence stay HELD/UNSUPPORTED.

## Track 2 — candidate wire-declaration check (candidate only; unadopted, unqualified)
Sources recheck: Parent V1.2 t.0 2989-3070 and Typed Annex V1.2 1890-2101, 4204-4474 were NOT re-opened in this pass (no Drive page-range access; INSUFFICIENT_EVIDENCE for a fresh recheck). The rule applied is the one the Manager stated in the R76 brief and the R68 section 3.1 / R69 section 3.9 proposal text already in the repository: the declared operator set is extracted independently from the canonical bytes, excludes INPUT/CONSTANT, and must equal the declaration by exact ascending unique enum equality.
- `scalar.wire_operator_codes(bytes)`: own record-layout walk (does not call `decode_program`, the manifest or the evaluator); returns the ascending unique operator codes. `PB` of `test_r70_candidate_adapter` yields `[4, 13, 15]`.
- `scalar.check_wire_declaration(bytes, declared, mapping, manifest)`: plain-int list only (bool, tuple, subclasses refused), ascending, unique, every code in the supplied mapping, equal to the bytes' set; the mapping must agree with the decoder on every used code; the manifest's operator set must equal the bytes'; a leaf-only program (no operator node) refuses certification as of R77 (see the R77 document); extraction itself still returns []. Candidate refusal codes `CAND_WIRE_*`; no governed code invented.
- Wired into `certify_candidate` and `adapter.run_candidate_program(..., wire_declared=None, opcode_mapping=None)`: runs AFTER the unchanged Composer-internal checks (names including input/const) and BEFORE the compatibility gate and evaluation; both checks must pass. Declaration and mapping are deep-copied once; the same bytes object feeds decode, manifest, digest and wire extraction. Default (not supplied) behaviour is unchanged and reported as `wire_declaration = NOT_SUPPLIED`.
- Tests: `tests/trk_stage_a/test_r76_wire_declaration.py` (9): extraction, positive path, internal-vs-wire distinctness, malformed forms (duplicate, order, bool, tuple, names, unsupported 16/99, empty), repeated/nested operators, leaf-only and const-only, S-3b/unknown codes in bytes, trailing/truncated, mapping binding, snapshot and no-evaluation-after-refusal (an evaluator hook fires on the positive control only), manifest mismatch. Controls: breaking the extractor fails 8 tests; disabling the final equality fails 3.
- Not done: class-compatibility acceptance, governed codes, unrelated codec work, D4/Parent assurance (Manager-owned).


R77 supersession notes: the leaf-only treatment above (empty declaration accepted) was a defect (R76-M1) and is replaced; the optional checker is joined by a strict entry point (R76-M2); the C1/C2 text is completed by the R77 decision record (R76-M3). See [R77](TRK-STAGE-A-R77-STRICT-CERTIFICATION-AND-C1-DECISION-RECORD.md).
