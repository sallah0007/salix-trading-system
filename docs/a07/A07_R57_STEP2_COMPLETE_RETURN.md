# A07 Step 2 complete return (8 Dec 2026, Sydney) — A07-1 to A07-4

STATUS: Coder finding and PROPOSALS only. Nothing here adopts, incorporates, awards, waives, releases or merges. Coder authors, Codex (Manager/code reviewer) reviews, Sallah keeps final sign-off (Addendum R02 working roles; independence limitation explicit: Manager reconciliations are not third-party independent acceptance). Drive was read only. No private governing text is copied; sources are cited by ID and locator. Starts at head `d5456d2b`; all 100 qualifiers stay UR/unawarded; QC34 ALERT(HOLD); Stage A HOLD; READY_TO_CODE NO; strict fence unchanged.

| Obligation | State |
|---|---|
| A07-1 per-qualifier confirmation (100 rows) | **Coder side COMPLETE** (direct writer/readback check done, register reconciled, no further source-backed code defect found). **READY FOR NAMED DECISIONS** (ML source owner decides, Manager records p459 incorporation): the batch in section 1.4. |
| A07-2 R06 V03 reconciliation | **Coder side COMPLETE** for the recommended Owner-signs (P-A) route: exact edit, new bytes/hash, rebinding list, tool + tests, validation against the four V03 cases. **READY FOR A NAMED DECISION** (Owner: P-A or P-B and the terminal act; Manager: Drive incorporation/readback). |
| A07-3 whole-domain history | **BLOCKED on specific external evidence**: no domain-wide Activity export or custodian receipt exists in the authorised sources (section 3). |
| A07-4 QC34 | **BLOCKED / reconciled**: criteria and remaining prerequisites enumerated (section 4); needs Manager evidence production, not Coder work. |

## 1. A07-1

### 1.1 Operative sources resolved by exact ID (not by an older file's matching number)
- Matrix V5 (uploaded `2b2be8e8…`, 275,840 B) states repeatedly that "Matrix V5 / Connected Contract V0.38 operative; V6/V0.39 candidates", and the R11 entry records the successor Connected Contract `1TtQlv3wX5yOegpFJbP2Zc6BKh0crSWaIMo9W7gmlkoQ` as Owner-approved design source with EFFECTIVENESS PENDING that "does not switch operative technical roles". The operative Contract is therefore the ORIGINAL Drive `1neiQsQ9AG-QKdyMgOqJxXE026D0uY___yhfGaTlIJ8Y` (title "…CONNECTED CONTRACT V0.38 — MATRIX V4 — 2026-09-22", modified 2026-09-22T13:55:26Z).
- I exported that exact Drive object as text this pass and compared it with the copy I read earlier (uploaded `443b41b5…`/`376bcff4…`, identical hashes): equal after whitespace/escape normalisation (279,367 characters each). So the earlier NL-0098 read WAS against the operative Contract. DERIVATION_CLASS = INDEPENDENTLY_DERIVED; METHOD = Drive export vs upload, whitespace and backslash-escape stripped, byte-equal; limit: the raw Google-Doc export bytes differ from the markdown upload, so this is a text-equality finding, not a raw-hash equality; REPRODUCIBLE_BY_MANAGER = YES.
- The R10 pointer file `0818063f…` ("_CONNECTED_CONTRACT_V0.38___2026-09-24") is NOT a Contract: it is an R7 BuildPlan source pointer. It must not be read as the Contract.
- ML Core V1.16: the supplied Drive ID `1cf1uR0wJLPVsWitIy9aVLM9CZPk2fyd4bP_3tFyLKrw` and the uploaded `53471e4d…` paragraph copy (p = non-empty paragraph ordinal, same convention as the register).

### 1.2 Direct writer/readback check on upstream identity/version, prediction time and consumption boundary
| Question | Governing home | Finding | Code / test |
|---|---|---|---|
| Upstream identity | Contract: ML receiving package must bind learned-feature lineage "including UPSTREAM_MODEL_ID / UPSTREAM_GENERATION_ID where applicable"; ancestry closure over learned-derived feature→UPSTREAM ids, missing/unknown/incomplete fails closed (ML_STANDALONE). Composer V9 s27/s38.2/s28 (mutant 77). | Governed. | `build_output_check` (`LEARNED_DERIVED_WITHOUT_UPSTREAM_GENERATION_IDENTITY`), `quant_intake_adapter._check_ancestry`; `test_r13_build_output`, `test_r54_s27_s28`. |
| Applicability | Contract section T-ML: field applicability is DERIVED from the bound ML manifest class and generation authority class, "NEVER ASSERTED BY THE RECEIVER"; a receiver-asserted "not applicable" is not a governed disposition; where derived applicability requires a field and it is absent the package FAILS CLOSED. | New this pass. Applies to the fields the Contract names. Intake derives learned-derived from the verified manifest's fit references, not from a receiver assertion. Whether a package can understate learned-ness by declaring empty fit references is not decided by any source I read; closure over the declared edges is the defence and its resolver has no owner (report stays UNKNOWN). | `_check_ancestry` NOT_REQUIRED branch (no fit refs); no change. |
| Model version bound to the exact generation | Neither the Contract nor Composer names UPSTREAM_MODEL_VERSION. Only p998 (after p459) does. | Not governed. GENERATION_ID is the only exact identity; the version is an opaque echo compared to a readback. | `UPSTREAM_METADATA_KEYS`; `test_r56_upstream_metadata_readback`. |
| Training window | Contract: "fitting windows and fitted/learned state lineage where present" (generic); p998 names UPSTREAM_TRAIN_WINDOW. | Generic lineage governed; the upstream-bound field is historical-only. | same |
| Prediction time and consumption boundary | Contract: "causal availability" and "eligibility-as-of-T" are required bindings (generic); p997/p998 name PREDICTION_TS and the causal method. | Prediction existing before consumption is NOT shown anywhere in code: PREDICTION_TS is compared for equality only, and `CAUSAL_FOR_EVALUATED_FORECAST` is a supplied boolean. | `MLConsumerPath._upstream_forecast_blockers`; `test_r56_upstream_forecast_relation`. |
| Evidence class | Contract: evidence classes (operational vs research) must not share identity/lineage (generic, FW/hypothesis scope); p998 names UPSTREAM_EVIDENCE_CLASS. | Same pattern. | same |
**Result:** no source-backed reachable defect and no code change. The optional/supplied design is the correct consequence of p998 not being incorporated (CLAUDE.md: work depending on an unresolved source question is built only as far as the open decision allows). Recommendation unchanged (NL-0098 option 1): incorporate p997-998 by explicit delta; the Contract's generic "causal availability / fitting windows" bindings then give the delta a home, and Contract/Composer owner confirms the six field names. Consequence if not: option 2/3 as in the PR body; the supplied boolean stays the only causal evidence.

### 1.3 Targeted adversarial re-probes of the remaining groups (no new defect)
Scope/class (pooled vs singleton; fixed at f6b52f46/d5456d2b), shadow records and event identity (`ShadowLedger`: duplicate event id across triggers REFUSED, terminal immutable, duplicate exact repeat no-op, retroactive denominator after seal refused; probe run this pass), current trust and forensic history (`trust` fails closed; `annotated()` has no staleness and no production caller), research and closure proofs (resolver ownerless; reports UNKNOWN). Findings kept as source questions, not defects: the shadow expected-trigger set is caller-supplied because the schedule is source-owned (p325), so a coverage pair cannot prove the denominator was the governed schedule; there is no code deriving PREDICTION_EVENT_ID (p1455 minimum fields INSTRUMENT_ID, GENERATION_ID, TARGET_ID, HORIZON_ID, FORECAST_TS; p1588 trigger identity) and the codec is source-owned, so none is invented. Existing owners: `generation_lifecycle.EventIdentity`, `ShadowLedger`.

### 1.4 Source-disposition batch (all remaining groups; deduplicated; per-row detail stays in the register and the R56 rewalks)
Recommendation, affected rows, missing definition/source, deciding role. "ML SO" = ML source owner; "Mgr" = Manager (records p459 incorporation in Drive; Coder cannot).
| # | Group (rows) | Recommendation | Exact source / missing definition | Decides |
|---|---|---|---|---|
| G1 | 12-row package: 11, 12, 15, 16, 18, 20, 21, 95, 96, 97, 98, 100 | Incorporate the master duty plus each historical detail by explicit delta, preserving the current ledger/snapshot duties: 11/12 keep p297-302 and do not infer seven alert owners from p1395; 15/16 add p1403 per-use cache check and invalidation (N, N+1 = previous, next authoritative generation; no one-generation lag); 18/95/96 add the resolver's own resolved-through version (p1602, p543-546) and name the carrier; 97/100 keep caller visibility (p1602) and ledger closure of the event interval (p1642) as two evidences; 20/21/98 keep the tests, decide separately whether the recipes (p548-553, p1606, p1650) become normative. | p459 explicit incorporation; outward carrier shape; closure producer; review 7512377694 | ML SO decides, Mgr records |
| G2 | Upstream fields 1, 2, 3 (NL-0098) | Option 1 (section 1.2). | p997-998; ledger readback owner | ML SO with Contract/Composer owner; Mgr records |
| G3 | Resolved-through and lineage: 19 (NL-0030) | Same decision as 18/95/96 (one carrier). | p313/p319, p543-545, p1602 | ML SO |
| G4 | Scope/class: 57, 62 (NL-0143/0167), 60 (NL-0162), 64, 70 (NL-0174/0187) | 57/62 keep FIT_INSTRUMENT_SET (fit rule, p236-241) and decide separately whether a persisted-artifact scope field (p1272 ARTIFACT_INSTRUMENT_SCOPE, distinct subject) and a before-each-use frequency are added; 60 history-only unless the owner wants the manifest-bound compatibility exception (p1329), in which case incorporate it explicitly; 64/70 decide display coverage (current p331-334 vs p1409 every display) and the exhaustive value list as two items. | p1272, p1329, p1409, p1349 (examples only) | ML SO; code already enforces the ordinary singleton rule |
| G5 | Shadow/event identity: 66, 67, 68 (NL-0186), 73, 75, 89, 90, 92 | 66-68 incorporate the all-reader prohibition only with its complete field contract and reader evidence (p1407, p1420); 75/89 incorporate the minimum identity lists (p1455, p1588) and leave the derivation codec to the owner; 90 statement of knowledge-time composition; 92 enumerate redelivery/restart/catch-up/backlog paths (p313 names only crash-before-snapshot); 73 one sentence extending p316 to FORENSIC_AUDIT. | field contract; codec; path enumeration | ML SO |
| G6 | Current trust and forensic history: 78, 79, 81, 84, 85, 86, 88 | Per PR body: preserve originals; decide whether the selected D19/D22 route meets p1505-1508/p1556-1559 (D26 effectiveness); name the removed/irrelevant/remediated finding values and the record owner (81); field minimum for revoked lineage (78). | D26; field list; finding vocabulary | ML SO / Mgr reconciliation (not a Sallah vote) |
| G7 | Research and closure statements: 25, 26, 28, 32, 35, 40, 41, 42, 48, 50, 55; ABSENT 7, 36, 44; LINEAGE 38, 39, 51 | Per row: supply the one missing statement or record an explicit history-only decision (R56 rewalk table gives the exact input per row); 28 is a Manager wording correction; 50 Owner confirmation; 55 Manager re-anchor with reopen path. 27, 33 are COVERED (settled); 29 COVERED with one conditional residual. | per row in `A07_R56_ROWS_REMAINING_19_REWALK.md` | ML SO; Mgr for 28, 55 |
| G8 | Storage/export distinctness 23 | Statement of mechanical distinctness for storage and export planes; no export plane exists. | p326-330, p333 | ML SO |
| G9 | COVERED rows (43) and NOT_A_NORMATIVE_CLAUSE labels (4, 5, 49, 85: obligations 4, 5, 85 stay unresolved; 49 label only) and no-hit rows (16, keyword miss is not absence) | Confirm COVERED rows as consistent; no-hit rows need the owner's read of the whole master section, not a keyword result. | register | ML SO / Mgr |
No qualifier is awarded by any recommendation. Awards stay with the source owner's confirmation under D22/D24/D26.

## 2. A07-2: Owner-signs (P-A) proposal for R06 V03 — PROPOSAL, nothing incorporated

### 2.1 What was verified this pass (supersedes "hash not recomputed")
- R06 candidate `V240_VERSIONED_VALIDITY_RULE_R06_CANDIDATE.json` (Drive `1V5bv2QrbD0U22ExYUbz4FuwHkvXTsCSe`): I downloaded the bytes through the connector (it does write bytes to a file) and the V240 packet member: both 13,903 B, SHA256 `f9d9aa9a28ec999e66b14e0791124292478ac19b9b13419674821f1553057f59`, equal to the published value. DERIVATION_CLASS = INDEPENDENTLY_DERIVED; REPRODUCIBLE_BY_MANAGER = YES. (The earlier "INSUFFICIENT_EVIDENCE for the hash" statements in the closeout are superseded for R06 only; the QC34 register hash is still not recomputed.)
- Case specification file `V240_P12_CASE_SPECIFICATIONS_66.json` in the V240 return: SHA256 `fe394c462949a0f2cfdfd41e79d7ab6619fdd40ef3ed483c3122bc6df4b09948`, 66 cases, all NOT RUN.
- The two schema members were verified earlier (section 10 of the challenge record): body 3d2905e7… (6,472 B), closed ec024433… (5,033 B).

### 2.2 The exact edit (P-A)
In the predicate with `id` = V03, append to its `require` string (every other byte unchanged):
` The three accountable roles are those of the accepted Owner staffing direction: production author, Manager and code reviewer, and Owner. The Owner role is the single terminal assessor and writer. The record states the independence limitation: the author and reviewer relations are declared as they are, and no independence beyond that declaration is claimed.`
No key is added, removed or renamed; the original V03 sentences stay, so the exclusion of the candidate author and of the relied-return author stays true (the Owner is neither).

### 2.3 Reproducible hash / rebinding impact
`python -I tools/r57_r06_pa_edit.py <original R06 json> --out <candidate> --cases <case json>` (tests `test_r57_r06_pa_edit.py`, 11 tests, mutants killed: wrong insertion offset, dropping the return-author exclusion, dropping the candidate-author exclusion, dropping the separation-evidence requirement). Run on the real bytes:
| | Original | P-A candidate |
|---|---|---|
| Bytes | 13,903 | 14,262 (+359) |
| SHA256 | f9d9aa9a28ec999e66b14e0791124292478ac19b9b13419674821f1553057f59 | 9ddc2f17d2a0c0f90dbd8ff27ec30acd4b600db18efffa0454b96c0898d39267 |
| Changed JSON paths | — | `/predicate_all_of[2]/require` only (proved by structural diff) |
The tool refuses any input that is not the published original, refuses its own output, and refuses a second application. The candidate bytes are NOT committed (they contain the governed rule text); they are reproduced by the tool from the Drive original.
Bindings of the OLD digest that exist and would rebind (found by search in the V240 return): `MANIFEST_SHA256.json` (member list) and `V240_RULE_READABILITY_DOCUMENTARY_CHECK.json` (contains the literal rule digest). Later rebinds from earlier analysis, not text changes: `validity_rule_ref`, `manifest_ref`, `checklist_ref`, the post-incorporation Governance object (V09), the attestation `issuer_eligibility_ref` target record (must carry the independence-limitation record). Schemas: both members byte-identical under P-A (body-schema description of `independent_return_ref` stays true; closed schema carries no role text).

### 2.4 Validation against the existing negatives
Original case file available and opened. Cases touching V03: V240-P12-08 SELF_AWARD (assessor set to candidate author, REFUSE), -09 SHARED_ACCOUNT (separation evidence deleted, REFUSE), -37 ASSESSOR_IS_RETURN_AUTHOR (assessor set to relied-return author, REFUSE), -10 and -66 touch V03 together with V07/V10/V13. A Coder MODEL of the documented V03 exclusions (not the Drive reader; the 66 cases stay NOT RUN) gives, with the R02 roles (candidate author Claude, return author Codex):
| Case | Original V03 | P-A V03 |
|---|---|---|
| PF-01 baseline, Owner assessor | PASS | PASS |
| P12-08 | REFUSE | REFUSE |
| P12-09 | REFUSE | REFUSE |
| P12-37 | REFUSE | REFUSE |
| Codex as assessor (the unapproved arrangement) | REFUSE | REFUSE |
P-A therefore leaves every existing V03 negative valid and unchanged. For contrast (P-B, not recommended by size of change): case -37 as written would REFUSE the approved Codex arrangement, so a successor case plus a body-schema change would be needed. This is a model of the documented rule text, not a run of the governed cases.

### 2.5 What remains, and who
Genuinely reserved acts, none performed or implied here: (1) the Owner chooses P-A or P-B and accepts the exact wording; (2) the Owner confirms that terminal assessment/writing is part of his reserved final act (R02 does not say so); (3) incorporation of the edited bytes into Drive, the post-incorporation Governance object and byte readback, and the rebinding of the manifest, checklist and readability check are Drive writes (Manager-only); (4) the actual terminal assessment, acceptance of S and the history evidence (V10) are separate and not Coder work. Provider accounts do not prove actor relationships (V03's own last sentence): the Owner account is the only Drive account in the metadata, so actor provenance needs separate evidence.

## 3. A07-3: whole-domain history
Searched the authorised sources: the connector (file metadata, revisions, permissions only; no Activity/change-feed), the Drive full-text search for Activity/audit/custodian terms (returned unrelated governed documents, no export), the uploaded packets, and the Addendum.
- **Actual evidence found:** `A07_ACTIVITY_OBSERVATION_R01` (Manager-observed Google Drive Activity API diagnostic, 29 Oct): two files (Governance, Journal), window 2026-10-28T00:00:00Z-03:10:00Z, six EDIT activities, single page, no page token, no ancestor/root query, read-only Activity scope, Manager transcription of the Owner approval (not a Google consent receipt), response text not an original wire capture.
- **What it establishes:** the route returns visible activity for those two files in that window; six timestamps correspond to the held revision lists (0.402-0.875 s later).
- **Uncovered:** every other file of domain D; every interval outside 3h10m on 28 Oct; event classes not present in the sample (access/member change, ownership change, trash/restore, deletion, revision purge, edit-and-restore, out-of-visibility activity); retention and visibility horizon; the accepted S (domain definition). The provider documents visibility-dependent omission and action grouping, so the sample does not establish absence of unreported events.
- **No custodian receipt** for a domain-wide export exists in the sources. No invented history, no waiver.
- **Needed (Drive owner/admin or custodian, through Manager):** a read-only Drive Activity or Workspace audit export for the governed domain D over the interval to be named in accepted S, with retention and horizon statement. **When supplied:** V10 can be evaluated against it, the 40 event/class cells can be matched to actual events, and case P12-64..66 evidence becomes producible.

## 4. A07-4: QC34 reconciliation
Criteria stated in the operative Matrix V5 (V188/V189 records and gates): remaining currentness work = (1) justified complete and disjoint operative-unit and competing-claim populations, (2) classify remaining candidate claims, (3) compute the counters, (4) reconcile every applicable canonical/control record, (5) final read-only seven-file QC after the last governing write with Matrix last. Plus the TOTAL36 write fence (changed governing state requires fresh QC).
| Evidence now | Criterion | Status |
|---|---|---|
| Filename counter 0 at the observed 284-folder superset; four other counters null/UNKNOWN (V188); later records: four formal currentness counters NULL/UNSEALED; V208 scoped zeros are scoped | counters computed over complete populations | NOT MET |
| 17 finite partitions / 254 units; 19 source bodies and full competing-claim/counter populations incomplete | populations | NOT MET |
| QC34-SHELL-20261014 OPEN; Class B currentness HOLD | shell closure | NOT MET |
| Seven-file semantic QC; Matrix last | final QC | NOT RUN, and under the TOTAL36 write fence any governed write since may require fresh QC (the Matrix text states the rule; whether the December register writes trigger it is the Manager's classification) |
| QC34 register `49b23475…` (21,077 B) | register identity | not recomputed here (INSUFFICIENT_EVIDENCE as an independent derivation) |
Remaining release prerequisites (Manager evidence production): the counter populations and classification, reconciliation of the applicable canonical/control records including the 7-8 Dec register entries, fresh final seven-file QC with Matrix last. A07 acceptance does not grant QC34 PASS or a counter zero, and nothing here changes ALERT(HOLD).

## 5. One combined request (remaining decisions and evidence)
1. **ML source owner (with Contract/Composer owner for G2):** decide G1-G9 above, in batches. Becomes possible: every one of the 100 rows can be confirmed, incorporated by delta or recorded history-only; the Coder then implements only what an incorporated delta requires (carrier fields, ledger readbacks, field minimums) with the existing tests.
2. **Manager:** record p459 incorporation decisions in Drive; Drive incorporation, rebinding and byte readback of the R06 edit if the Owner chooses P-A.
3. **Owner:** choose P-A or P-B for V03 and confirm the terminal act. Becomes possible: R06 can be incorporated and read back; V03 stops conflicting with the staffing direction.
4. **Drive custodian via Manager:** the domain-wide Activity/audit export (section 3). Becomes possible: V10 evaluation.
5. **Manager:** QC34 counter populations and fresh final QC (section 4).
Nothing above is a next-row assignment; independent Step 2 items were all advanced in this pass.
