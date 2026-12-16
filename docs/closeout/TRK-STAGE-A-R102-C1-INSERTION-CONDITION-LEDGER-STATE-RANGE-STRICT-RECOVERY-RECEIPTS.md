# TRK Stage A — R102 consolidated Tracker Step 2 engineering segment (S0–S3)

Status words: SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED. `qualified` stays False. Option B, strict opt-in SIM only. NOT a Tracker readiness claim. CODER FINDING != SALIX DECISION. No gate, hold, acceptance or stage is cleared by this segment; a merge is a code event only. Evidence classes: my runs are CODER_AUTHORED_EXECUTION, my reads CODER_AUTHORED_READING; nothing here is INDEPENDENTLY_DERIVED. Drive was NEVER opened (R96–R102).

## 0. Read limits and S0

- Pins verified at start (git, local): R101 tip `a3a1d274c8e766eeb4225e2927c4d5f53e0926ce` tree `855025499439907cd32dab62eda1dfc5d2b610f5`; the R101 chain `01a17af8`, `4f620dbb`, `2964c78c`; R100 `8ef8c14e`, `7ff8c58c`; R99 `490264e0`; R98 `8df4d829`; R97 `c0dba814`; R96 `e63942da`; R95 `05595a36`; #409 `e463037b`, #408 `118ebaa1`, #407 `d4e845e2` (bounded only); main `20ef05f7`. All trees and ancestries matched; #412 excluded.
- Clause findings (Connected V0.38 G7 725–730; Registry ADD-1 225–232, §9 280–285, §§4–5 113–118; Health V3 §§7/11/12; Parent binary64 123–147; Build E-07 2578–2586) are the BRIEF's supplied findings: MANAGER_CLAIM; I did not open those sources. No H1→H4 close formula is authorised; that seam stays HELD and no H4 close is inferred from H1.
- Correction accepted: my R101 claim that a pinned file was stale was WRONG. `test_r57_row_receipts_integrity.py` and `test_r101_records.py` were neither in the R101 row list nor the candidate list. No R101 receipt was stale and none was rebuilt; the R101 row receipt is preserved byte for byte (`tools/evidence/r101_row_receipt_historical.*`, json sha256 `0ca773af01a384d1352c0b3f63aebaea0d0bb8ea71af44f73d26b058ca720397`). The tests I edited are listed separately in section 3.
- Reproduction: each defect was reproduced on the unmodified tip (`a3a1d274`, a detached worktree) before the edit: `tools/evidence/r102_repro_before.txt`; after: `r102_repro_after.txt`.

## 1. Items

| Item | Found on `a3a1d274` | R102 change | Tests |
|---|---|---|---|
| S1 C1 model (B20 B14–16 D18 TR-08) | `d |= x` through a `GenDict` was untracked (`dict.__ior__` is a C slot that never calls `update`) | `GenDict7.__ior__` | `test_r102_c1_model` |
| S1 joint effect (B14–16 B18 D5 D18 TR-08/11 B21/23) | a wrapper that changes Health / Feed prerequisite / authority immediately before the real `put_if_absent` was not seen: R101 compared at the guard, before the final reads | `sim_prerequisites.py`: ONE in-process condition layer on the store (`install`, `conditioned`, `Versioned`, `Boundary`); the effect puts evaluate the bound snapshot, Feed prerequisite, the same Health decision, the same epoch, the ancestry fence and the versioned inputs INSIDE the store call just before the insertion. A store that does not apply the condition is a typed hold AFTER the put (named limit: the bytes may already exist) | `test_r102_effect` |
| S1/P6 publication exclusion | a reader plus a no-op `publication` / `put_phase` published `(1,1)` | `sim_ancestry.native_source` / `require_exclusion`: only the native `AuthoritativeSource` with no class or instance override of `get, token, _mutate, replace, drop, put_phase, publication` | `test_r102_publication` |
| S2 reader consistency (B03 B11–16 B21 TR-07/11/13–15) | five replacements of the observed ledger (extra keys, prefix change, other key, trailing LF, UTF-16) read as unknown by `read_ledger` but raised no derive problem | `strict_observed` (exact key set, sorted, no duplicates, exact canonical bytes); `derive` and `current_use` use it | `test_r102_ledger` |
| S2 arithmetic (B11–14; D4 supporting only) | an RSI state tamper after a correct refusal verified | `_state_challenge`: after every refusal and accepted row the rows, keys/order, types, binary64 bits, program and `program_hash` equal the independent accepted input | `test_r102_numeric` |
| S2 market / recording inputs (B01–03 D7 D13 D14 D17 TR-03/10/12) | extras time `2**62` accepted by both Feeds (p4 was held); steps near the limit passed `check_steps`; `10**5000` raised a raw `ValueError` | the existing `INT_LIMIT = 2**62` applies to extras, p4, save, rights, approval, step availability and fence, compared before any conversion; no cutoff is governed or invented | `test_r102_range` |
| S2 strict recovery (B03 B11–16 B21/23) | the conditional put result was ignored (`False` with nothing stored read OK); a witness revoked just before the put still succeeded; a finish-then-delete restored a DIFFERENT format (fmt2) | `_strict_restore`: exact witnessed legacy bytes, witness re-verified at the insertion, `True` or identical readback required, no other format ever written; decision table extended first (test docstring) | `test_r102_recording` |
| S3 receipts (B18 B24 TR-09 A07-3) | deleting `junit_schema` from the R101 row JSON, or changing the R99 date over the old XML, still verified `[]` | explicit schema required; only the ORIGINAL historical (sha, date) tuples may omit it | `test_r102_receipts` |
| S3 journal (A07-4 evidence only) | candidate: compare a reopen with the FIRST resolution | WITHDRAWN: a legitimate cold reopen then failed (6 tests); the R101 comparison is kept; the residual is pinned | `test_r102_journal` |
| S3 crash / fault | — | crash before and after the effect put and the strict restore put, warm and cold | `test_r102_crash` |
| S3 trace | — | `tools/r102_trace.py`, `tools/evidence/r102_*.tsv`; the order shows the conditions inside the window immediately before each effect put | `test_r102_trace` |

## 2. Recording / retention decision table (extended BEFORE the change; the full table is the docstring of `test_r102_recording.py`)

Strict mode only: decision lost with output surviving and a VALID witness = one conditional put of the exact witnessed legacy bytes, verified at the insertion and by readback; every other witness state, a false / foreign / unapplied result, or other bytes = typed hold with nothing duplicated; loss of decision AND output is not a recovery; reservations surviving / first use / total loss are named; all open attempts and the last 30 days of closed attempts stay visible; visibility is NO deletion authority; nothing is deleted. `strict_loss` stays False by default; `Feed._recorder` does not select it; the R86/R89 legacy path stays explicitly unqualified.

## 3. Edits to existing tests and runtime (dated 2026-12-16; each noted openly; listed separately from the receipts' file lists)

- Removal-control tests that remove ONE older guard now run under `r102_controls.legacy` (disabling only the two R102 layers): `test_r100_publication` (Standalone test_3, Composition test_8), `test_r99_effect_instant` (Composition test_4, test_7, Standalone test_9). `test_r101_publication` test_7 also patches `AN.require_exclusion` and `PQ.conditioned`.
- `test_r100_numeric` test_3: `[NAN] * 4` → `[NAN] * 20` (4 checks × (1 R100 + 4 state refusals)).
- `test_r101_recording` test_6: the control also removes `_strict_restore`; `test_r93_standalone` test_13: gate calls 2 → 3 (the insertion condition).
- Trace tests: `test_r99_trace` / `test_r100_trace` tolerate the ONE relocated edge (the effect put reaches `put_if_absent` through `sim_prerequisites:put`); `test_r101_trace` test_1 now pins the R101 files by sha256 and requires only-adds; equality moved to `test_r102_trace`.
- `test_r101_records` binds the PRESERVED R101 receipt and ends the R101 section at `#### 4.1-R102`.
- Runtime files: `sim_prerequisites.py` (new), `sim_ancestry.py`, `sim_ml_composition.py`, `sim_ml_standalone.py`, `sim_stored_values.py`, `sim_composite.py`, `sim_numeric.py`, `sim_feed.py`, `sim_recording.py`. Tools: `r57_row_receipts.py` (`HISTORICAL_RECEIPT_DATES`, explicit schema), `r57_closure_map.py`, `r70_candidate_receipt.py`, `r102_trace.py`.

## 4. Limits (named once)

- A revocation or fence move landing between the condition and the insertion INSIDE one store call is not excluded: one in-process boundary; no cross-process exclusion, durable intent or provenance is appointed (Sallah and the storage/publisher owners).
- Raw `dict.__ior__(d, x)` / `dict.update(d, x)` that leave the content identical are untracked and undetectable.
- A foreign store that ignores the condition is held AFTER the put (the bytes may already exist).
- A restoration identical to the original is not bound to the source version (`current_use` recomputes eligibility).
- A copy of an already-chained drifted reopen passes the semantic journal check (needs an independently bound expected resolution; none is governed).
- Total loss of decision, output and reservations is indistinguishable from a first use.
- `INT_LIMIT` is a SIM bound, not a governed cutoff; the raw→stored seam and the H1→H4 mapping stay HELD.
- D4/Parent and the independent TR-09 stay Manager work; none of the seven gaps (B24 D3 D7 D12 D17 A07-3 A07-4) is closed by pointing.

## 5. Receipts (CODER_AUTHORED_EXECUTION; counts are not added across the two receipts)

| Item | Value | How to reproduce |
|---|---|---|
| EXECUTION runtime head (row receipt AND candidate receipt executed at) | `727ac9acf6ded8163ac7b3bbc34696d499235e7a` (a documentation-only commit and the receipts follow it; `git diff 727ac9ac HEAD --stat -- stage_a tracker_component` is empty) | `git rev-parse` on that commit |
| row receipt (R57) | `tools/r57_row_receipts_13dec.json`, sha256 `33a9c139d3fa09b41a23b6d1a435c33a482a1481c84ce1ded5bf7c7b6ca257a9`, runtime head `727ac9acf6ded8163ac7b3bbc34696d499235e7a`, code digest `95bcbbb8e7f7e96b8f07f7c0292435550b324211c50d93da546e4b30734c8d2d`, date `2026-12-17` from the raw JUnit timestamp `2026-12-17T00:15:31.900813+11:00`, `junit_schema` `pytest-junit-xml-v1` | `sha256sum`; `python tools/r57_row_receipts.py verify tools/r57_row_receipts_13dec.json tools/evidence/r57_row_receipts_13dec.junit.xml tools/evidence/r57_row_receipts_13dec.collect.txt` |
| row receipt scope | the pointed set of 280 test files: 3,332 collected, 3,331 passed, 1 skipped (the R06 real-originals case), 242 passing subtests not attributable to a file; JUnit sha256 `2c14c68eeb8a3fe3735a1e9b61b61159b78bbfa4d2142fe46bc267e0113b40e8`, collection sha256 `56e9fdfea33abdf92e4c02ad90ea49a5dac83af0796186ab562fed716070c0d7`; the 14 `mutation_sweep_*` scripts, `sweep_harness.py` and `tests/provider_conformance/README.md` are named in the closure map but are outside pytest collection; an earlier row run of the same set was discarded (it executed while its own collection file was being rewritten, so one receipt test failed on that inconsistency; the set, the head and the code were unchanged) | receipt fields `totals`, `files`, `junit_sha256`, `collect_sha256` |
| candidate receipt | `tools/evidence/r102_candidate_receipt.json`, sha256 `887a1cdd716edb8f1b29da71dfa844c3df0ac60639b3f3cf5f0fd868aedbd930`, runtime head `727ac9acf6ded8163ac7b3bbc34696d499235e7a`; the R101 and earlier candidate receipts stay at their paths as history | `sha256sum`; `python tools/r70_candidate_receipt.py verify tools/evidence/r102_candidate_receipt.json tools/evidence/r102_candidate.junit.xml tools/evidence/r102_candidate.collect.txt` |
| candidate receipt scope | 220 covered files, 154 test files, 1,318 tests (0 failures, 0 errors, 0 skipped); JUnit sha256 `75ff58700458bafa894c59cbdb5591ad981732bd936034810f5cf68cc2a22481`, collection sha256 `31481b6e9adc26b0d68b1cf4ca5d6c5392b0a3569cfb718dcd493bf975200158`; it is not the row receipt; 1220 collected identities appear in both receipts, so the two counts are never added | receipt fields `files`, `junit_counts`; set intersection of the two collection files |
| preserved history | `tools/evidence/r101_row_receipt_historical.{json,junit.xml,collect.txt}` (sha256 of the json `0ca773af01a384d1352c0b3f63aebaea0d0bb8ea71af44f73d26b058ca720397`, unchanged and NOT rebuilt: the R101 scopes never contained `test_r57_row_receipts_integrity.py` or `test_r101_records.py`, so my R101 "stale pinned file" claim was wrong and is withdrawn); `tools/evidence/r100_row_receipt_historical.*` (json `bab10d95516738268c2c2e038795e10652d2bb305358e0df8e24d84b4545f9e3`) and `r99_row_receipt_historical.*` (json `5f6556bd54175e189a5da211fdc394d8079b708b038dc06e8e2e643fa5e922fd`) | `sha256sum` |
| changed runtime files vs R101 | `stage_a/candidate_s3a/` `sim_prerequisites.py` (new), `sim_ancestry.py`, `sim_ml_composition.py`, `sim_ml_standalone.py`, `sim_stored_values.py`, `sim_composite.py`, `sim_numeric.py`, `sim_feed.py`, `sim_recording.py`; tools `r57_row_receipts.py`, `r57_closure_map.py`, `r70_candidate_receipt.py`, `r102_trace.py`; SIM only, no readiness claim | `git diff a3a1d274 727ac9ac --stat -- stage_a tools` |


## 6. Self-review (source → caller → effect → negative test → limitation)

Each guard was removed and the relevant test fails: the condition layer (`test_r102_effect` removal controls, `legacy` decorator), `native_source` (`test_r102_publication`), `strict_observed` (`test_r102_ledger` test_1), the state challenge (`test_r102_numeric`), `INT_LIMIT` (`test_r102_range` test_8), the conditional-result check (`test_r102_recording` test_9), the historical tuples (`test_r102_receipts` test_9). A candidate that did not survive its own check was withdrawn and reverted (section 1, journal).

## 7. Ten lenses

Software Architecture YES; Distributed Systems YES (one in-process boundary only, named); Data Lineage YES; Quant Research YES; ML Engineering YES; Market Data YES (no cutoff invented; H1→H4 HELD); Rights/Compliance YES (no durable intent, no deletion); Governance Currentness YES (no gate moved); Adversarial YES; Falsification YES (every control was shown to fail).

## 8. Held / unchanged

Registry Batch 1 isolated; Batch 2 / D-B / C / SPENT held; Step 2/4; A07 open; P12 unsatisfied; 100 unawarded; QC34 / Stage A hold; Trading only; Sallah has the final say. Nothing here changes a gate, a PR or a label.
