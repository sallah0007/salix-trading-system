# TRK-STAGE-A R104 closeout (consolidated Tracker Step 2 engineering segment: exact recovery, joint approval/Health, durable cross-process publication)

Status words: SIM only, opt-in only, `qualified` stays False, labels SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED. Nothing here is a readiness claim, a gate change, a qualification or an adoption. A merge, a passing test or the Owner delegation clears no gate. Step 2 of 4 stays open; A07, P12, QC34, Registry Batch 2/D-B/C/SPENT and 100-unawarded stay as they were. Google Drive was never opened (READ-ONLY, not needed). No private governing text is committed.

Started 2026-12-17 06:45:13 +1100 on `9f71c8ae19840b660dcc1a31ab62940585b6ff4b` (#413 head, equal to local; no unpublished work). Local checkpoints: S3 `becd27d` (06:52), S1 `6a78160`, S2 `9fcab8f` and later; times in the return.

## Labelled skeleton
See `TRK-STAGE-A-R104-skeleton.md`.

## Issue 1: exact recovery on the normal connected paths (B03 B11-16 B21/23 D10 D11 D15 D16 TR-07 TR-13-15)
- Counterexample (`tools/evidence/r104_repro_before.txt`, run on `9f71c8a`): legacy default cold recovery re-created a DIFFERENT decision: original 453 bytes (sha256 prefix d58960bb64cfde35), recovered 463 bytes (e08724a7e2572bcc), `same_as_original=False`, still COMPLETE_VERIFIED. No connected entry existed.
- R104: `Feed.new_connected` / `Feed.compose_connected` / `sim_open.open_connected` (FW/ML and ML-only). The strict plan is fixed at creation, the independent expectation `expect_strict_loss is True` is REQUIRED (omitted, False, 1 or "True" are held), a pre-damage witness of the CURRENT format (label CUR) is verified at open and at every resume, and `resume` holds with `SIM_FEED_CONNECTED_RECOVERY_NOT_CURRENT_HELD`. A decision and its output both lost while a verified pinned witness names the key is held (`SIM_RECORDING_STRICT_TOTAL_LOSS_OF_A_WITNESSED_DECISION_HELD`). The connected flag is locked (flip/omit cannot fall back).
- After (`r104_repro_after.txt`): FW and ML-only recover exactly 463 bytes, `same_as_original=True` (sha256 prefixes e08724a7e2572bcc and f5a3f84d487e3438), COMPLETE_VERIFIED; a revoked witness holds with zero bytes written.
- Legacy compatibility is UNCHANGED and isolated: the legacy default path still recreates the different bytes (shown in the after file as well), reads as LEGACY_ABSENT and is never connected-eligible. Historical records and legitimate reads are unchanged.
- Tests: `test_r104_recovery` (witness loss/unbound/revoked, wrong operation/value, conflicting bytes, interrupted restore, lost ack, repeated restart, legacy plan, flipped flag, rollback).

## Issue 2: joint approval / authority / Health / prerequisites; the R102 discrepancy
- `sim_sources`: `JointSources` interface; `UnappointedSources` FAILS CLOSED (`SIM_JOINT_SOURCES_UNAPPOINTED_HELD`); `SimFixtureSources` is accepted only with the label `SIM_FIXTURE_NOT_AN_APPOINTED_SOURCE`. `connect` locks the strict joint mode on the consume object (`ConnectedMixin`): a switch or an omitted expectation cannot make a held result eligible; an unconfigured connected object refuses before any write; LEGACY_ABSENT is never eligible when connected; a FW/ML object also needs a connected Feed with a current strict basis. Existing authority/Health re-reads at the effect instant (R97-R101) are unchanged.
- **Interpretation to confirm (not defined in the brief):** the "R102 numeric/Health discrepancy" is read as: the maintenance paths (`reverify_accepted`, `reverify_pinned`, scheduled and triggered passes, renewal exemption) recorded Health PASS from the verifier although the independent numeric check said NO_POSITIVE_ORACLE (matched refusals, no defined value, no series). R104 adds an opt-in `positive=` hook; a PASS whose positive comparison is not established is NOT recorded as Health (earlier verdicts stand), a FAIL is still recorded, and exemptions are preserved and labelled (`sim_numeric.PositiveGate`). The series is supplied, not an appointed oracle. Tests: `test_r104_positive`, `test_r104_joint`.
- Unappointed (named, not invented): APPROVAL and PREREQUISITE identity sources. Governing reference: the Owner's appointment of joint-approval sources; owner Sallah with the storage/publisher owners; impact: connected use stays HELD in production-like use; fixtures prove the mechanism only.

## Issue 3: durable cross-process publication
- `DurableObjectStore` (sqlite3 file, shared versioned inputs in the same database) with `insert_conditional`: the condition and the insertion run in ONE `BEGIN IMMEDIATE` transaction, and `set_input`/`declare_input` take the same lock, so publishers and revokers are one atomic decision across processes. `DurableBoundary`/`DurableVersioned` bind it to the existing boundary; a durable store without its own durable boundary and a durable boundary on a non-durable store are held; other non-native stores keep the R103 hold. The native in-memory path is unchanged.
- Spawned processes (`tools/r104_xproc_worker.py`, `test_r104_xproc`): concurrent writers (exactly one effect), withdrawal wins, publication wins, ABA version move, joint identity change, crash before/after begin, check, insert and commit (`os._exit(97)`), lost ack, rollback, restart, stale versions, exact retry, racing revoker, augmented FW+ML consume over a shared durable issuer role (3 writes, 2 effect keys, one record set). No partial visible success, no duplicate receipts.
- **This is TEST-STORE proof, not production qualification.** Cross-process exclusion, durable intent and provenance appointments remain with Sallah and the storage/publisher owners. Limit: a deferred `BEGIN` in place of `BEGIN IMMEDIATE` is not detected by a test (it degrades to busy/contention, not wrong state), so that guard has no removal control.

## Evidence
- Guard removal in disposable copies: `tools/evidence/r104_guard_removal.txt` (11 of 11 break an assertion).
- Repro before/after: `tools/evidence/r104_repro_before.txt`, `r104_repro_after.txt` (`r104_repro.py`).
- Existing tests: no existing test was edited for R104 except the records tests that bind the preserved R103 receipt; the R103 row receipt triplet is preserved as `tools/evidence/r103_row_receipt_historical.*`.

## Ten lenses (named evidence and limits; no all-YES summary)
1. Software Architecture: YES for the connected mode locks and durable store seam; NO for production store qualification.
2. Distributed Systems: PARTIAL: cross-process atomic decision, crash and lost-ack shown on a sqlite SIM store; production exclusion/intent/provenance remain with the owners (NO).
3. Data Lineage: PARTIAL: exact witnessed bytes shown (CUR witness); the witness is SIM_PORT, not an appointed source.
4. Quant Research: PARTIAL: positive-comparison gate is opt-in and series-supplied; no oracle appointed.
5. ML Engineering: PARTIAL: FW/ML and ML-only receipts exercised in SIM; no production FW/ML change.
6. Market Data: PARTIAL: no H1->H4 close formula authorised or inferred.
7. Rights/Compliance: PARTIAL: retained, not re-derived.
8. Governance Currentness: YES that no gate/authority state changed.
9. Adversarial: PARTIAL: omitted/flipped/stale flags, swapped boundary, ABA, revoked witness tested; raw `__dict__` writes are outside the lock and are named (a test uses one deliberately).
10. Falsification: YES: 11/11 removal controls and before/after repros.

## Receipts and heads
Identities, hashes and commands are in [R68 Manager records](TRK-STAGE-A-R68-MANAGER-RECORDS.md) section 4.1-R104 and register entry 7.59.
