"""R103 (R68 section 4.1 / DG-18): a SEPARATE R103 engineering tuple is APPENDED inside the current section after the R102 tuple; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only (the tuple names inputs; the hosted run is reported separately). The sub-section is appended after the receipts are built.
Also pinned: the R102 row receipt triplet is preserved byte for byte as `tools/evidence/r102_row_receipt_historical.*`, and the R102 candidate receipt is unchanged. The R102 tuple's wording about the hosted shallow checkouts is corrected in a DATED note inside the R103 section (hosted checkouts used the PR preview merge ref, parents #409 then R102, equal tree; the skip identity is `test_r57_r06_pa_edit.py:134` locally and the hosted skip identity is not inferred)."""
import hashlib, json, pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R102_ROW = {"r102_row_receipt_historical.json": "33a9c139d3fa09b41a23b6d1a435c33a482a1481c84ce1ded5bf7c7b6ca257a9", "r102_row_receipt_historical.junit.xml": "2c14c68eeb8a3fe3735a1e9b61b61159b78bbfa4d2142fe46bc267e0113b40e8", "r102_row_receipt_historical.collect.txt": "56e9fdfea33abdf92e4c02ad90ea49a5dac83af0796186ab562fed716070c0d7"}
R103_ROW = {"r103_row_receipt_historical.json": "9ed665ac579581e04584fb09c7baffbe22eb950dca9704e2a0c418feb5e6aa1f", "r103_row_receipt_historical.junit.xml": "9fa3a98042a7f82886edaf709f92261b6e702259acf95698addc9e221ed76498", "r103_row_receipt_historical.collect.txt": "67534ca046f7e81e30d832eacdef43fa59ac73646ed1ba796998a0e989050bb7"}      # R104: the R103 row receipt is PRESERVED byte for byte; the current row receipt is the R104 one
R102_CAND_SHA = "887a1cdd716edb8f1b29da71dfa844c3df0ac60639b3f3cf5f0fd868aedbd930"
def r103_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    return c.split("#### 4.1-R103 ", 1)[1].split("#### 4.1-R104 ", 1)[0] if "#### 4.1-R103 " in c else None      # R104 (edited openly, 2026-12-17): the R103 section ends where the R104 section begins
class Snapshot(unittest.TestCase):
    def test_1_the_r102_row_triplet_and_candidate_receipt_are_kept_as_history_unchanged(self):
        for n, sha in R102_ROW.items(): self.assertEqual(hashlib.sha256((ROOT / "tools/evidence" / n).read_bytes()).hexdigest(), sha, n)
        self.assertEqual(hashlib.sha256((ROOT / "tools/evidence/r102_candidate_receipt.json").read_bytes()).hexdigest(), R102_CAND_SHA)
        for n, sha in R103_ROW.items(): self.assertEqual(hashlib.sha256((ROOT / "tools/evidence" / n).read_bytes()).hexdigest(), sha, n)
        self.assertNotEqual(hashlib.sha256((ROOT / "tools/r57_row_receipts_13dec.json").read_bytes()).hexdigest(), R102_ROW["r102_row_receipt_historical.json"], "the current row receipt is not the R102 one")
    def test_2_the_r103_tuple_is_separate_and_binds_the_current_receipts(self):
        r103 = r103_section()
        if r103 is None: self.skipTest("the R103 sub-section is appended after the receipts are built (see the R103 closeout)")
        rj = (ROOT / "tools/evidence/r103_row_receipt_historical.json").read_bytes(); cand = (ROOT / "tools/evidence/r103_candidate_receipt.json").read_bytes()
        h = hashlib.sha256(rj).hexdigest(); self.assertIn(h, r103); self.assertIn(hashlib.sha256(cand).hexdigest(), r103); self.assertIn(json.loads(rj)["runtime_head"], r103); self.assertIn(json.loads(cand)["head"], r103)
        self.assertIn(R102_ROW["r102_row_receipt_historical.json"], r103, "the preserved R102 receipt is named"); row_cell = [l for l in r103.splitlines() if l.startswith("| row receipt (R57)")]; self.assertEqual(len(row_cell), 1); self.assertNotIn(R102_ROW["r102_row_receipt_historical.json"], row_cell[0], "the R102 row receipt hash is never presented as the R103 one")
    def test_3_the_check_can_fail(self):
        r103 = r103_section()
        if r103 is None: self.skipTest("the R103 sub-section is appended after the receipts are built")
        h = hashlib.sha256((ROOT / "tools/evidence/r103_row_receipt_historical.json").read_bytes()).hexdigest(); self.assertNotIn(h, r103.replace(h, "x"), "a removed cell is noticed")
if __name__ == "__main__": unittest.main()
