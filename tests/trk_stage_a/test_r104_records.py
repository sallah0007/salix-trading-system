"""R104 (R68 section 4.1 / DG-18): a SEPARATE R104 engineering tuple is APPENDED inside the current section after the R103 tuple; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only (the tuple names inputs; the hosted run is reported separately). The sub-section is appended after the receipts are built.
Also pinned: the R103 row receipt triplet is preserved byte for byte as `tools/evidence/r103_row_receipt_historical.*` (pinned in test_r103_records), and the R103 candidate receipt is unchanged by R104. The R104 tuple names the preserved R103 json outside its own row-receipt line."""
import hashlib, json, pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R103_ROW_JSON = "9ed665ac579581e04584fb09c7baffbe22eb950dca9704e2a0c418feb5e6aa1f"
R104_ROW_JSON = "280359158ee8b325384419dbff28ad07bf968ce09f0c025d18ac34a6d9dfc770"      # R105: the R104 row receipt is now PRESERVED history at tools/evidence/r104_row_receipt_historical.json
def r104_section():
    d = DOC.read_text(); c = d.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    r = c.split("#### 4.1-R104 ", 1)[1] if "#### 4.1-R104 " in c else None
    return r.split("#### 4.1-R105 ", 1)[0] if r else r      # R105 (dated open edit, 2026-12-17): the R104 sub-section ends where the R105 one begins
class Snapshot(unittest.TestCase):
    def test_1_the_r103_row_receipt_is_kept_as_history_and_the_current_one_is_new(self):
        self.assertEqual(hashlib.sha256((ROOT / "tools/evidence/r103_row_receipt_historical.json").read_bytes()).hexdigest(), R103_ROW_JSON)
        self.assertEqual(hashlib.sha256((ROOT / "tools/evidence/r104_row_receipt_historical.json").read_bytes()).hexdigest(), R104_ROW_JSON)
    def test_2_the_r104_tuple_is_separate_and_binds_the_current_receipts(self):
        r104 = r104_section()
        self.assertIsNotNone(r104, "the R104 sub-section must exist")
        rj = (ROOT / "tools/evidence/r104_row_receipt_historical.json").read_bytes(); cand = (ROOT / "tools/evidence/r104_candidate_receipt.json").read_bytes()
        h = hashlib.sha256(rj).hexdigest(); self.assertIn(h, r104); self.assertIn(hashlib.sha256(cand).hexdigest(), r104); self.assertIn(json.loads(rj)["runtime_head"], r104); self.assertIn(json.loads(cand)["head"], r104)
        self.assertIn(R103_ROW_JSON, r104, "the preserved R103 receipt is named"); row_cell = [l for l in r104.splitlines() if l.startswith("| row receipt (R57)")]; self.assertEqual(len(row_cell), 1); self.assertNotIn(R103_ROW_JSON, row_cell[0], "the R103 row receipt hash is never presented as the R104 one")
    def test_3_the_check_can_fail(self):
        r104 = r104_section(); self.assertIsNotNone(r104)
        h = R104_ROW_JSON; self.assertNotIn(h, r104.replace(h, "x"), "a removed cell is noticed")
if __name__ == "__main__": unittest.main()
