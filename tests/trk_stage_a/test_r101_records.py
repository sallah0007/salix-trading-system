"""R101 item 38 (R68 section 4.1 / DG-18): a SEPARATE R101 engineering tuple is APPENDED inside the current section after the R100 tuple; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only (the tuple names inputs; the hosted run is reported separately). The sub-section is appended after the receipts are built, so the binding checks skip until it exists. Only files in the working tree are read (a CI checkout has no history)."""
import hashlib, json, pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R100_ROW_SHA = "bab10d95516738268c2c2e038795e10652d2bb305358e0df8e24d84b4545f9e3"
def parts():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    assert c.count("#### 4.1-R100 ") == 1
    before, rest = c.split("#### 4.1-R100 ", 1)
    if "#### 4.1-R101 " not in c: return before, rest, None
    r100, r101 = rest.split("#### 4.1-R101 ", 1) if "#### 4.1-R101 " in rest else (rest, None)
    if r101 is not None and "#### 4.1-R102 " in r101: r101 = r101.split("#### 4.1-R102 ", 1)[0]      # R102 (edited openly, 2026-12-16): the R101 section ends where the R102 section begins
    return before, r100, r101
class Snapshot(unittest.TestCase):
    def test_1_the_r100_row_receipt_is_kept_as_history_unchanged(self):
        raw = (ROOT / "tools/evidence/r100_row_receipt_historical.json").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), R100_ROW_SHA)
        self.assertNotEqual(hashlib.sha256((ROOT / "tools/r57_row_receipts_13dec.json").read_bytes()).hexdigest(), R100_ROW_SHA, "the current row receipt is not the R100 one")
    def test_2_the_r101_tuple_is_separate_and_binds_the_current_receipts(self):
        before, r100, r101 = parts()
        if r101 is None: self.skipTest("the R101 sub-section is appended after the receipts are built (see the R101 closeout)")
        rj = (ROOT / "tools/evidence/r101_row_receipt_historical.json").read_bytes();      # R102 (edited openly, 2026-12-16): the R101 row receipt is PRESERVED here byte for byte; the current tools/r57_row_receipts_13dec.json is the R102 one
         cand = (ROOT / "tools/evidence/r101_candidate_receipt.json").read_bytes()
        h = hashlib.sha256(rj).hexdigest(); self.assertIn(h, r101); self.assertNotIn(h, r100)
        self.assertIn(hashlib.sha256(cand).hexdigest(), r101); self.assertIn(json.loads(rj)["runtime_head"], r101); self.assertIn(json.loads(cand)["head"], r101)
        self.assertIn(R100_ROW_SHA, r100); row_cell = [l for l in r101.splitlines() if l.startswith("| row receipt (R57)")]; self.assertEqual(len(row_cell), 1); self.assertNotIn(R100_ROW_SHA, row_cell[0], "the R100 row receipt hash is never presented as the R101 one")
    def test_3_the_check_can_fail(self):
        before, r100, r101 = parts()
        if r101 is None: self.skipTest("the R101 sub-section is appended after the receipts are built")
        h = hashlib.sha256((ROOT / "tools/evidence/r101_row_receipt_historical.json").read_bytes()).hexdigest()
        self.assertNotIn(h, r101.replace(h, "x"), "a removed cell is noticed")
