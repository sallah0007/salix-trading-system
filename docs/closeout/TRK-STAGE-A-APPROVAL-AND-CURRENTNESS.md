# Tracker approval and currentness register

**Dated Manager status reconciliation: 13 December 2026, Sydney.**
Checked implementation snapshot: `7a3a44f23f669deb31b86996208c32385ff2e03f` (PR409, Amendment 11). This register records existing scope and review dispositions; it grants no new engineering, merge, policy or operational authority. **Sections 1–5 are the dated 7a3a44f snapshot and are retained as history; section 6 records the status of the later heads.** A later push requires a new exact-head review entry. A branch name, green CI, an older “CURRENT” heading or a Coder VERIFIED_AT_SCOPE label is not approval.

## 1. Which code is approved, and for what

| Item | Exact anchor | Recorded status and boundary |
| --- | --- | --- |
| Accepted Step 1 | `d4e845e24ccf8d8c7f648bb31a5f612b9c7ea19d` | Existing bounded Manager acceptance for D11/D12, recorded in the persistent checklist and combined closeout (PR407 comment 7505258599). Preserve that acceptance and evidence. It is not whole Tracker, later changed code, operational qualification or merge approval for PR408/409. |
| Default branch main | `20ef05f73b7fd2af52c4d8357db7ad78de0f8064` | Hosted main at this audit; it does not contain the open PR408/409 stack. “On main” and “approved” are separate facts. |
| Step 2 base, PR408 / r56-s38 | `118ebaa17c8c4cc427ffac356580d2ebc0997784` | OPEN, UNMERGED; base main as above. Historical Step 2 delivery and source work; no whole Step 2 acceptance established. Preserve this base and history. |
| Active full-Tracker candidate, PR409 / r57-tracker-finish-1 | `7a3a44f23f669deb31b86996208c32385ff2e03f` | OPEN, UNMERGED; stacked on PR408. Authorized implementation and repairs, UNDER REVIEW. Latest Manager verdict AMEND, not ACCEPT. No blanket approval of the 157 changed paths or 62 inventory rows. |
| Isolated Registry Batch 1 | Candidate scope recorded in the R57 closure map and completion plan; earlier replay corrections recorded at `8ba4c993` | Candidate work and the named scoped correction acceptance remain at their recorded scope only. Official interfaces refuse; this is not whole Registry approval or governing adoption. Subsequent changes need their own review. |
| Amendment 12 (as of 7a3a44f) | No completed pushed delivery established at this audit | Historical row. Four connected B14 corrections commissioned; later delivered at `9ba1f18` (section 6). |
| Registry Batch 2, D-B/C coupling and SPENT relabel | Existing holds | HELD. The standing full-component work authorization does not silently remove these explicit holds. |

Approved-to-build, implemented, independently reviewed, scoped-accepted, merged and qualified are different statuses. Preserve each scope rather than replacing it with one “done” flag.

## 2. Latest test evidence and unresolved review

For the checked PR409 head, hosted run [49055481650](https://github.com/sallah0007/salix-trading-system/actions/runs/49055481650), jobs 150894379595 and 150894379706, ran `python -B -m pytest tests -q`: **5,226 passed, 1 skipped, 489 subtests passed each**. Raw logs name checkout `7b382752f57d662049bda925a1a7d5c0deb1b006`; GitHub comparison against the head returned zero changed files. These are interim synthetic results for that tree, not final full-Tracker acceptance. The quiet logs do not identify the skip; resolve it explicitly in the final receipt. Earlier test counts are historical receipts, not tests of later code.

Dated history at 7a3a44f: Manager review record 146 retained four B14 findings, all assigned together for Amendment 12 (their later disposition is in section 6; do not read them as still failing or as accepted):

| ID | Open finding at the checked head | Required closure evidence |
| --- | --- | --- |
| B14-A12-1 | A stored segment added during verification can be missed by the promoting result or recovery reaffirmation. | Complete population coverage before/during/after verification; both FW and ML deny invalid/unknown coverage, including cold restart; genuine repair controls. |
| B14-A12-2 | Direct stored-value recording can use a clean foreign store to promote the owner's Core despite unavailable owner evidence. | Owner binding checked at every recording boundary, including direct APIs; valid reopened owner handles and unrelated controls. |
| B14-A12-3 | A second publication-path instance over the same journals can append without the configured instance's Health invalidation hook. | Alternate/reopened paths and interruption controls; no stale consumption; exact retry and refusal preserve no-churn behavior. |
| B14-A12-4 | A copied adjudication with a replaced token can retain its mint; prototype recording can claim coverage it did not verify. | Fresh decision/evaluation binding and verified coverage at the recording seam; revoked/stale/copy controls and genuine combined/standalone cases. |

These are recorded Manager findings, not newly executed probes in this documentation audit. The prior independent selected 161-case run and mutation work retain their stated partial-tree/unittest limits. They do not override these findings. **B14 was OPEN_REVIEW / AMEND at 7a3a44f** despite the retained Coder VERIFIED_AT_SCOPE label.

## 3. Stale statements and their replacements

| Surface / text | Status at this audit | Use instead |
| --- | --- | --- |
| README and preservation index “current” 29 November pause / PR167 checkpoint | STALE AS CURRENT STATUS; retained historical preservation evidence | This dated register and the actual open PR heads. No current pause is inferred. |
| Checklist 8 December CURRENT pointer and earlier sequential no-next-work wording | HISTORICAL checkpoint. Step 1 acceptance remains valid; blanket prohibition on already-authorized engineering is superseded. | Continue the approved full-component repair work; keep the explicit Registry/merge/qualification holds. |
| Combined closeout R32/R37/R49 and later CURRENT/latest headings | DATED SOURCE/CODE RECEIPTS; not selectors for the latest PR409 head | The relevant exact historical receipt plus current changed-code review; no automatic transfer of acceptance. |
| Remaining-work map “no genuinely unblocked” and “code-event hygiene: none outstanding” | SUPERSEDED as blanket present-tense claims by subsequent authorized repairs and current findings | Source-owned values remain held, but ordinary source-backed engineering defects can be repaired. |
| Completion plan “no further Stage A code is source-supported” | SUPERSEDED as a blanket restriction; its genuine source/decision dependencies are retained | Reconcile each dependency against the actual current code and Manager disposition. |
| Completion plan “None is started” for S-2 through S-6 | HISTORICAL planning snapshot, not a fresh inventory of every subpart | Verify each subpart; no inference that all are complete or all absent. |
| Completion plan b2 claim that DATA_VINTAGE_MODE names were not found | STALE; contradicts its corrected b1-3 row | The three source-named modes are recorded in b1-3; numeric assignment and other unsourced choices remain held. |
| Closure map FINISH-TRACE blob 7101bf9d137ec09e316b288c2c2cd9ed7d124616 | HISTORICAL pin | Trace blob at the audited head is `635917d5d9376143a79b05a45ce5d04d3bb82295`; recompute after any trace edit. |
| B14 VERIFIED_AT_SCOPE and amendment “all fixed” narratives | CODER-SCOPE/HISTORICAL RECEIPTS, qualified by later AMEND findings | Section 2's open review disposition until exact replacement code passes independent review. |
| R57 source-verification opening Health V2 rows | HISTORICAL reading, not current source selection | The later V3 correction and completion-plan section 2; this audit does not amend governed sources. |
| 8 December queue and generated closure CSV | Historical inventory / Coder classification, not an approval register | Read with this status overlay and current trace; preserve the 62 row identities and generator provenance. |

A superseded summary does not make the underlying runtime code obsolete. Do not remove or disable code, tests, source clauses, preserved branches or evidence merely because their filenames are old. This audit found status/navigation drift; it did not classify every older code path as dead or redundant.

## 4. Final integration and merge review

1. Refresh main, PR408 and PR409 full SHAs and PR states. Keep their stack order explicit; do not test main and call it the full open candidate.
2. Enumerate the actual final changes from the accepted Step 1/base and the precise reviewed candidate. Reconcile all 62 rows and the Registry items outside that inventory to source, code, tests, review disposition and residual owner/input.
3. Close the four findings above only with replacement commit, positive/negative evidence, both consumer paths and restart controls; retain any remaining limitations. Update this register and generated trace/map together where affected.
4. Run the complete required synthetic suite on the final combined tree. Record command, environment, raw logs, tested SHA/tree, skips, affected mutation results and survivors. Old results do not follow a changed tree automatically.
5. Record independent Manager review and explicit merge clearance for the actual final head. A new push invalidates an assumed head match; refresh the review scope. Historical receipts remain preserved.
6. Keep formal source effectiveness, provider/clock/principal qualifications, D4/K3/first-case/per-row acceptance, A07/P12 and final QC as their separate requirements.

No merge is authorized by this register. No force-push or history deletion. Step 1 preserved; Step 2/A07 OPEN; P12 UNSATISFIED; 100 qualifiers unawarded; QC34/Stage A HOLD; D19/D22 effectiveness pending without a repeat vote; strict Branch A; Health U1-U6 unresolved. SALIX AI and Stage B remain separate.

## 5. Audit coverage

Retrieved full file versions and reviewed the status/navigation and approval passages in README, CLAUDE.md, preservation index, persistent checklist, R57 completion plan, remaining-work map, closure map and finish trace; inspected relevant CURRENT/navigation and final-receipt sections of the large combined closeout. Checked the source-verification opening table against the later recorded V3 correction, 62-row queue context, current Manager review record, PR408/409 metadata and main. The recursive hosted tree was complete and contained no AGENTS.md. This is a bounded documentation/currentness audit, not a new line-by-line review of all runtime code, a complete source re-adjudication, or an inventory of every historical branch. No runtime/test/schema/CSV content is changed.

## 6. Current-head status and reconciled proposals

Recorded 13 December 2026, Sydney, at the combined delivery that follows Manager review of Amendment 13. A document cannot contain its own commit id: the final pushed head, full-suite result and hosted raw-log receipts of that delivery are recorded in the PR409 description and the Coder return, and a later push needs a fresh entry. Statements marked MANAGER_STATED come from the Manager's brief and were not re-derived by the Coder.

| Item | Exact anchor | Distinct statuses (do not merge them into one flag) |
| --- | --- | --- |
| Step 1 | `d4e845e24ccf8d8c7f648bb31a5f612b9c7ea19d` | Approved, implemented, independently reviewed and accepted at BOUNDED SIMULATION SCOPE (receipt: PR407 comment 7505258599). Not merged-as-whole-Tracker, not qualified. |
| PR408 base | `118ebaa17c8c4cc427ffac356580d2ebc0997784` | Open, unmerged, preserved. No whole Step 2 acceptance. |
| PR409 Amendment 12 | `9ba1f18fb24e04115cb9ac9f7eaa33caa1abc233` (parent `7a3a44f`) | Implemented; hosted 5261 passed / 1 skipped / 519 subtests on both jobs (150926700728, 150926700936, preview `88a64916…`, Coder-read). MANAGER_STATED: raw jobs and 209 focused passes verified; the original growth, all-foreign-store, second-path-same-handle and replaced-proof controls stand at tested scope; further gaps were assigned, delivered as Amendment 13. Not accepted. |
| PR409 Amendment 13 | `01465cbfa19952a75e6b90d189c7cc78a98a9bea` (parent `9ba1f18`) | Implemented; hosted jobs 150948901703 and 150948901929, 5320 passed / 1 skipped / 539 subtests, checkout `c3ec8c2778f4d5f13ad027b755d15263643d3aad` (zero file differences; MANAGER_STATED independently verified; no `PytestUnraisableExceptionWarning` in those runs). **UNDER MANAGER REVIEW, not accepted.** |
| PR411 TR-06 lineage recheck | Manager draft `a336a0c53aa9dc703a51c784fa16e7efe4026e03` (parent `9ba1f18`) | Independently reviewed by the Coder at scope (Coder-authored execution, not Manager review): sound as a SECOND OBSERVATION, not atomic fencing; ported unchanged as `072fe51`; review hardening `f80f503` (the first lineage read was typed and held when malformed, one shared check, a tuple answer is a valid read). Not accepted, not merged. PR411 is superseded as a proposal by these commits once PR409 is reviewed; it is not closed here. |
| PR410 documentation reconciliation | Manager draft `ee13cb496f337e9ffb96de622e1758115e270fbb` (parent `7a3a44f`) | Ported as a normal commit; notices updated to point to this section and dated at their checked head; no runtime, test, schema or CSV change in the port. PR410 is superseded as a proposal by that commit once PR409 is reviewed; it is not closed here. |
| Registry Batch 2, D-B/C coupling, SPENT relabel, replica policy, new same-request policy | Existing holds | HELD, untouched. |

**B14 findings of section 2 (dated, 7a3a44f):** the four A12 items were assigned to Amendment 12; the later Manager findings (owning acceptance unreadable, mix-and-match direct records, the joined paused-writer/lost-write interleaving, another handle of the same backing store, and the hosted 3.12 warning) were assigned to Amendment 13. Their disposition at `01465cb` is: delivered, Coder-scoped (VERIFIED_AT_SCOPE), Manager review open. No row is accepted by this register; no queue row acceptance is invented.

**Receipts keep their dates.** 5,226/1/489 (jobs 150894379595 / 150894379706, checkout `7b382752…`) belongs to `7a3a44f`-era code; 5261/1/519 belongs to `9ba1f18`; 5320/1/539 belongs to `01465cb`. A count never transfers to a changed tree. The single skipped test is the original-bytes (R06) skip named in the closure map; the combined delivery receipt names it from a `-rs` run.

**Current navigation.** The active full-Tracker candidate is PR409 on PR408; use `git` for the head, not a document that predates it. Superseded or duplicate proposals: PR410 (documentation) and PR411 (TR-06) are both contained in PR409 and neither is closed or merged here. This section clears no gate: D-H RELEASED is not CLOSED; D19/D22 effectiveness pending (no repeat vote); strict Branch A; Health U1–U6 unresolved; A07 OPEN; P12 UNSATISFIED; 100 qualifiers unawarded; QC34/Stage A HOLD; Step 1 and PR408 preserved; SALIX AI separate.

