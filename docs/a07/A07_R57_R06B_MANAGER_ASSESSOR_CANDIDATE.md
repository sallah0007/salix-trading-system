# A07 R57 Step 2: R06B Manager-assessor candidate (P-B) under Sallah's declared roles

STATUS: PROPOSED CANDIDATE by the Coder. Not incorporated, not effective, not an appointment, not a pass, not a waiver of any failed test. No governing source rewritten, no Drive change made, no signature, no merge. No private source bytes or links are in this repository; the candidate files and the original-input receipts are held privately and handed to the Manager in the private conversation.

## 1. Declared roles (Sallah's staffing decision, 8 Dec 2026 22:45; not a third-party approval and not Sallah's signature)
- **Claude authored the candidate.** Claude completes the stage.
- **Codex wrote the relied-on review and issues the Step 2 verdict** (the single terminal assessor and writer), after independently reviewing the whole delivery. Codex gives the Step 2 okay only if it passes.
- **Sallah retains final whole-Tracker approval.** Nothing here is his signature and nothing here claims independence beyond this declaration.
This chooses staffing only. It does not pass anything, waive a failed test or approve anything not yet prepared.

## 2. What is built (tool `tools/r57_r06b_candidate.py`; reproducible; outputs only identities, sizes, hashes, counts)
Inputs: the four exact original members, each pinned by size and SHA256 (rule 13,903 B f9d9aa9a...; body schema 6,472 B 3d2905e7...; closed schema 5,033 B ec024433...; case specifications 276,070 B fe394c46...). Old values are pinned by SHA256 only, so no private text is stored in the tool. Originals are never modified; output goes to a NEW directory outside the repository.
Exact minimum changed text (the semantic delta is the first two; the identity changes keep the successor distinguishable from the original):
1. Rule predicate V03: keeps the candidate-author exclusion absolutely; replaces the relied-return-author exclusion by the approved narrow reviewer overlap, which requires an exact declaration in the issuer eligibility record (Manager-role holder wrote the relied review and issues the verdict; a different production author wrote the candidate; the Owner retains final whole-Tracker approval; the exception is bound to this rule, attempt and scope; no third-party independence, third-party approval or Owner signature is claimed). A missing, widened or falsely stated declaration refuses.
2. `independent_return_ref` description, in BOTH the rule and the body schema (the same sentence): "its author differs from the terminal assessor" becomes a statement that the author is declared in the issuer eligibility record and any overlap requires the narrow declaration. The key name is unchanged.
3. Identity: rule id and body-schema id gain a `B` marker.
4. Rebinding inside the rule: the `bound_rule_dependencies` entry for the body schema (path, bytes, SHA256). The closed schema is byte-identical and its binding is untouched.
Changed path sets are verified exactly: rule 6 paths, body schema 2 paths; any other change refuses. Rebinding outside these files (validity_rule_ref, schema_ref, manifest_ref, checklist_ref, the post-incorporation Governance object) is listed in the private rebinding manifest and is a Manager Drive action. The readability check was regenerated for the new rule digest (0 alphabetic runs of 28 or more).
Outputs (private): rule 14,536 B `26ad0c5d...`; body schema 6,585 B `970ec729...`; successor cases 24,410 B `3f85a8a8...`; rebinding manifest; readability check; change list (private: contains original text).

## 3. Cases (V03 reference model over a hypothetical PF01 fixture; every other predicate assumed satisfied; NOT the project reader; no runtime case run)
Historical cases are retained intact (the 66 original cases are bases; V240-P12-37 is superseded only for R06B evaluation). 16 successor cases plus 3 original-rule checks, 19 run, 0 mismatches:
- Approved narrow reviewer overlap with a complete declaration: PASS (the only overlap that passes).
- Historical refusal retained for UNAPPROVED overlap (no exception record): REFUSE; and under the ORIGINAL V03 the approved overlap still refuses, the old self-award still refuses, and an Owner assessor still passes.
- Candidate author is the assessor, even with a valid exception: REFUSE.
- Missing role evidence, missing Owner direction reference, third-party independence falsely claimed (in the record and in the body), Owner signature falsely claimed, Owner final approval not retained: each REFUSE.
- Exception bound to a different rule hash (including the ORIGINAL R06 hash), widened scope, reused for another attempt, wrong role assignment: each REFUSE.
- Three roles one principal, shared account without provenance: REFUSE (original cases 51 and 9 retained). No overlap and no exception: PASS.
Limit: the model checks structure, exact binding and the declared claims; it cannot prove that the cited Owner direction or role evidence exists. V03 still requires the actual accepted authority and eligibility records.

## 4. Tests and receipts
- `tests/trk_stage_a/test_r57_r06b_candidate.py` (12 tests, SYNTHETIC stand-ins only): build/verify/cases reproducibility and determinism, exact changed paths, rebinding, refusals (missing, size, hash, symlink member, old-value hash, duplicate key, BOM, non-UTF-8, non-JSON, NaN, output inside the repository / non-empty / equals input / symlink), tamper detection by `verify`, and eight deliberate mutants of the V03 model (inside the test file), all caught; four further mutants of tool guards (path-set check, rebinding check, size check, symlink check) were run by hand and each failed the suite, then were restored.
- Original-input runs (Coder, local, bytes from the authenticated V240 archive; archive members byte-identical to the supplied copies): `reproduce` rc 0; a second build is byte-identical (6 of 6 files). Failure paths exercised on the original inputs, each a typed refusal with rc 2 and no output left behind: missing case member, extra byte (size), flipped byte (hash), symlinked member, output inside the repository, non-empty output, output equal to input, symlinked output; `verify` refuses a restored old text, a wrong rebinding hash, an extra changed path and a missing output member; `cases` refuses non-reproducible successor cases. Previous safe-publication corrections applied: IDs/hashes/counts only on output, `python -I`, no private text in the repository.

## 5. What remains and who (no step auto-authorizes the next)
Manager: any Drive creation, revision or incorporation, the rebinding list above, the post-incorporation Governance object and byte readback. Codex: the independent whole-delivery review and the Step 2 verdict. Sallah: final whole-Tracker approval. A07-2 incorporation, the domain history evidence (V10) and the final QC remain on their existing holds.
