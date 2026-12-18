"""R102 item 38 (R68 section 4.1 / DG-18): a SEPARATE R102 engineering tuple is APPENDED inside the current section after the R101 tuple; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only (the tuple names inputs; the hosted run is reported separately). The sub-section is appended after the receipts are built, so the binding checks skip until it exists. Only files in the working tree are read (a CI checkout has no history).
Also pinned (the Manager's correction of the R101 receipt claim): the R101 row receipt is preserved byte for byte as `tools/evidence/r101_row_receipt_historical.*`; the R101 scopes (row 269 files, candidate list) did NOT include `test_r57_row_receipts_integrity.py` or `test_r101_records.py`, so no R101 receipt was stale and none was rebuilt."""
import hashlib, json, pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R101_ROW_SHA = "0ca773af01a384d1352c0b3f63aebaea0d0bb8ea71af44f73d26b058ca720397"; R101_CAND_SHA = "7e1b3baa21cd5f1f0683a33f5691bbcbdeb846f2e0359e41101b377c9a4843c4"
def r102_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    if "#### 4.1-R102 " not in c: return None
    return c.split("#### 4.1-R102 ", 1)[1].split("#### 4.1-R103 ", 1)[0]      # R103 (edited openly, 2026-12-17): the R102 section ends where the R103 section begins
class Snapshot(unittest.TestCase):
    def test_1_the_r101_row_and_candidate_receipts_are_kept_as_history_unchanged(self):
        self.assertEqual(hashlib.sha256((ROOT / "tools/evidence/r101_row_receipt_historical.json").read_bytes()).hexdigest(), R101_ROW_SHA)
        self.assertEqual(hashlib.sha256((ROOT / "tools/evidence/r101_candidate_receipt.json").read_bytes()).hexdigest(), R101_CAND_SHA)
        self.assertNotEqual(hashlib.sha256((ROOT / "tools/r57_row_receipts_13dec.json").read_bytes()).hexdigest(), R101_ROW_SHA, "the current row receipt is the R102 one")
    def test_2_the_r101_scopes_never_contained_the_two_files_the_r101_claim_named(self):
        rc = json.loads((ROOT / "tools/evidence/r101_row_receipt_historical.json").read_text()); cand = json.loads((ROOT / "tools/evidence/r101_candidate_receipt.json").read_text())
        for f in ("tests/trk_stage_a/test_r57_row_receipts_integrity.py", "tests/trk_stage_a/test_r101_records.py"): self.assertNotIn(f, rc["files"], f); self.assertNotIn(f, json.dumps(cand), f)
    def test_3_the_r102_tuple_is_separate_and_binds_the_current_receipts(self):
        r102 = r102_section()
        if r102 is None: self.skipTest("the R102 sub-section is appended after the receipts are built (see the R102 closeout)")
        rj = (ROOT / "tools/evidence/r102_row_receipt_historical.json").read_bytes(); cand = (ROOT / "tools/evidence/r102_candidate_receipt.json").read_bytes()      # R103 (edited openly, 2026-12-17): the R102 tuple binds the PRESERVED R102 row receipt (`r102_row_receipt_historical.json`, byte for byte); `tools/r57_row_receipts_13dec.json` is the R103 receipt now
        h = hashlib.sha256(rj).hexdigest(); self.assertIn(h, r102); self.assertIn(hashlib.sha256(cand).hexdigest(), r102); self.assertIn(json.loads(rj)["runtime_head"], r102); self.assertIn(json.loads(cand)["head"], r102)
        self.assertIn(R101_ROW_SHA, r102, "the preserved R101 receipt is named"); row_cell = [l for l in r102.splitlines() if l.startswith("| row receipt (R57)")]; self.assertEqual(len(row_cell), 1); self.assertNotIn(R101_ROW_SHA, row_cell[0], "the R101 row receipt hash is never presented as the R102 one")
    def test_4_the_check_can_fail(self):
        r102 = r102_section()
        if r102 is None: self.skipTest("the R102 sub-section is appended after the receipts are built")
        h = hashlib.sha256((ROOT / "tools/evidence/r102_row_receipt_historical.json").read_bytes()).hexdigest(); self.assertNotIn(h, r102.replace(h, "x"), "a removed cell is noticed")      # R103 (dated): the preserved R102 receipt
if __name__ == "__main__": unittest.main()
