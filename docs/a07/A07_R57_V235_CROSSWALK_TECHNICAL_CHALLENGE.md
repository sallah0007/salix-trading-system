# A07 / R57 — Technical challenge of the V235 crosswalk candidate (339 bodies)

Consolidated CORRECTION to the Step 2 full-stage report on PR #408. CODER FINDING != SALIX DECISION. Nothing here is an award, adjudication, source adoption, waiver, gate movement or merge; Manager owns every disposition. No private source, comparison or oracle text appears here: rows are cited by ID only, and the figures come from `tools/r57_v235_crosswalk_check.py` (tests: `tests/trk_stage_a/test_r57_v235_crosswalk_check.py`), which the Manager can rerun on the private file.

## 0. Inputs and evidence class
| Item | Class | Inputs / method |
|---|---|---|
| File identity | INDEPENDENTLY_DERIVED | `V235_CROSSWALK_CANDIDATE.json`, 3,404,881 B, SHA256 282d0fd2d541562ca956b973e9aa9b4888ee302ca06d37cf1948cd382f9ad7fb (recomputed) |
| 339 historical-range, 900 current-range, 339 oracle digests | INDEPENDENTLY_DERIVED | recomputed from the stored line text; canonical form = each line LF-terminated (join plus trailing LF); a join without the trailing LF matches 0 of 1,239. Result 339/339, 900/900, 339/339, no mismatch. Reproducible by Manager: YES |
| 315 INCORPORATED-AT / 23 SUPERSEDED-BY / 1 RESIDUAL; 339 manager_adjudicated, 0 independently_accepted | INDEPENDENTLY_DERIVED | counted by the tool |
| 17 native sources, 491 / 5 / 21 coordinate matches | MANAGER_CLAIM | I did not reopen the native sources in this pass: INSUFFICIENT_EVIDENCE for those figures. Digest agreement proves the stored text is internally consistent, NOT that it is the right text |
| Internal consistency | INDEPENDENTLY_DERIVED | target id = source key + line for 339/339; every INCORPORATED-AT row has a current source with the same source id (0 exceptions) |

Not shown by any of this: that a comparison is true, or that an oracle can fail on the clause it is attached to. Sections 2-3 are about that.

## 1. (a) Groups already covered — preserved, not redone
- 41 of the 339 are the units of the 100-row register work (all 41 present, none missing); 298 have no earlier Coder challenge. Their earlier dispositions (R42/R43/R47/R52/R55/R57 and the Manager's corrections of rows 28/55) stand unchanged.
- Resolver/ledger family (NL-0028..0034, 0258, 0262, 0264..0266, 0269, 0270): `stage_a/tracker/historical_eligibility.py` already requires resolved-through, an exactly complete prefix, closure asserted at the resolved basis and an optional epoch bound, with the composed crash/lag/redelivery test. That is a technical mapping, not a per-clause PASS (one shared oracle serves these rows, see 3).
- Causal direction: `stage_a/tracker/evidence_truth.py` refuses BACKWARD/FUTURE/CENTERED evidence (test_r26). It is the only code in this repository related to NL-0364 (see 2).

## 2. (b) Source-to-task/test/interface claims at actual scope, incl. non-ML families
- The 80 non-ML rows: only the mappings above, plus `stage_a/ops/rehearsal.py` as the nearest code to the FWCore rehearsal rows (NL-0339..0347; six are SUPERSEDED-BY "scoped"). I did NOT open those code paths against each row this pass: INSUFFICIENT_EVIDENCE for Stream-B separation/five-panel view (NL-0326..0336), R6Plan bypass prohibitions (NL-0354..0360), Step7/TradingQC process rows, ComposerCore review/freeze rows. They are statements about process, review protocol and scope, not Tracker code behaviour.
- External-data alignment (EDMP NL-0361..0367, target A13): the repository has no multi-source join, alignment ID/VERSION or omitted-versus-sentinel extension code. "Nearest/symmetric joins prohibited" and "single-source reference is omitted, never null/empty/sentinel" therefore belong to the FW/ML profile that implements the join. The only sentinel in Tracker code (`PACKAGE_HASH_NOT_CANONICAL`, quant intake) substitutes for an unhashable package in a refusal report, not for an absent extension. Decision needed from the source owner: which component implements the join.
- ML generation lifecycle on the A22/A23 targets (request snapshot NL-0195/0196, access modes 0198/0212, outcome-to-own-generation binding 0192/0209, MODEL_ID+VERSION without INSTRUMENT_ID 0191, recovery parity 0183, instrument namespace 0114..0116/0139): no implementing code was found in the repository outside the forecast-payload shape check (INSTRUMENT_ID required) and the receiver's ancestry closure. They are open ML-component work, not missing Tracker tests. No code was added: the interface owner for these is not established.
- A17 has NO rows in the 339 (target prefixes: A22 184, A23 77, A02 13, A25 11, A20 9, A11 9, A19 7, A14 7, A13 7, A24 6, A15 4, A07 3, A09 2). The crosswalk therefore cannot be cited as coverage of the Quant family.

## 3. (c) Mismatched clauses and oracles (for Manager decision)
The crosswalk uses 104 distinct comparison texts and 145 distinct oracles for 339 rows; 236 rows share 42 oracles (8 groups mix sources or targets; NL-0005/NL-0007 share one benign text across two Health sources). I flagged 39 rows whose comparison text has almost no overlap with their own source or oracle (a mechanical screen, not a verdict).
- **NL-0087 (recorded RESIDUAL), confirmed as recorded.** Its own comparison says the cited current ranges do not establish PERFORMANCE_WHEN_PREDICTING or the profile of suppressed cases; its oracle exercises only threshold-raising after inspecting confirmatory errors with hidden removed events. So the oracle cannot fail on the residual part. Source-owner decision: is the historical requirement incorporated or not.
- **NL-0187: comparison subject differs from the source.** The source requires visible model-research class on displayed contributions; the comparison speaks of one final disposition per logical trigger. The oracle fits the source. Correction is to the comparison text (Manager). Ten more rows have an oracle that fits their source while the comparison is family-level: NL-0023, 0024, 0165, 0229, 0248, 0253, 0271, 0295, 0296, 0509. NL-0364 sits in this pattern too: seven EDMP rows share one comparison about omitted alignment references, which does not address join direction.
- **Oracle cannot distinguish the clause:** NL-0228 (interpretation rule for "inherits Forward-Walk" tested only by runtime FW unreachability); NL-0194 (append-only lifecycle ledger bound to manifest hash tested only by crash/mix/corrupt/revoked-fallback); NL-0264/0265/0266 (three distinct properties, one oracle; failure would not say which property failed); NL-0227 (augmented class remains distinct) shares the standalone-unreachability oracle; NL-0133 (ledger fields) tested only by rename/restart reset.
- **Not a mismatch (stated so it is not re-raised):** of the 28 weak-on-both rows, 8 are headings, list introductions or structural fragments whose role and oracle boundary already say "parent-scope accounting, no standalone clause PASS" (e.g. NL-0362, 0029, 0034, 0267).
- 23 SUPERSEDED-BY: MLCore freeze-status 14, FWCore rehearsal 6, ComposerCore 1, MLCore lifecycle storage 1, cache-vs-snapshot 1. I checked each cites a current source; I did not judge whether each superseding text is correct (Manager/source owner).

## 4. (d) Fixes within remit
No code defect was confirmed, so no production code changed. Added: the reproducible checker and its tests (9; four deliberate mutants run: LF-terminated digest form, inverted historical check, source-axis and low-agreement threshold were each caught; a first target-axis mutant broke syntax and proves nothing, so that axis is covered by test only).

## 5. (e) The four inventory families
| Family | Readable technical mapping | Not readable / external decision |
|---|---|---|
| A17 Quant / DR1 / stateful parent / typed annex / profile | Tracker intake adapter and its five mandatory unverified duties exist (no evidence provider in the repository); none of the 339 targets A17 | DR1 identity, stateful-parent and typed-annex content and profile owner: not in the admitted sources I could read |
| A24 Master/component/contract Health, News/Context first use | 6 crosswalk rows (NL-0005, 0337, 0338, 0371..0373); R53/R55/R56 Health traces exist in docs/closeout | first-use rules for News/Context beyond those rows; contract Health owner |
| A07 Stage B actual segment source identities and seams | 3 rows (NL-0440..0442) point at the evolution companion; Stage A seam code is the Step 2 work already returned | actual Stage B segment identities: not in any admitted source I read |
| A07.COVERAGE 339 bodies | supplied crosswalk; digests recompute; 41 rows tied to the register | acceptance of the 298 unchallenged rows' comparisons; independent acceptance is 0 of 339 |

## 6. Remaining external decisions (grouped, one request)
1. Source owner: NL-0087 incorporation; the FW/ML owner of multi-source alignment and of the generation lifecycle rows in 2.
2. Manager: correct the comparison text for the 11 rows in 3, and decide whether the shared oracles for NL-0228/0194/0264-0266/0227/0133 need per-clause oracles or a stated parent-scope role.
3. Owner/Manager: identities for A17 and Stage B; scope of A24 first use.
Held: QC34 ALERT(HOLD), Stage A HOLD, READY_TO_CODE NO, all 100 qualifiers UR/unawarded. Lenses: mathematical NA (no new proof), data science YES (sample/shared-oracle accounting), architecture YES, adversarial YES (comparison/oracle subject swap, fail-open readers), microstructure NA (no executable path), governance YES, falsification YES (mutants).
