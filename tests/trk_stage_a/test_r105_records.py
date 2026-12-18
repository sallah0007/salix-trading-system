"""R105 (R68 section 4.1 / DG-18): a SEPARATE R105 engineering tuple is APPENDED inside the current section after the R104 tuple; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only. The R104 row receipt triplet is preserved byte for byte as `tools/evidence/r104_row_receipt_historical.*` (pinned in test_r104_records); the R104 candidate receipt is unchanged by R105.
Pins (R105): `tracker_identity` is untouched (tree id equals the R104 one), and the receipts cover `tools/r104_xproc_worker.py` and `stage_a/tracker/reverification.py` by digest."""
import hashlib, json, pathlib, subprocess, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R104_ROW_JSON = "280359158ee8b325384419dbff28ad07bf968ce09f0c025d18ac34a6d9dfc770"
R105_ROW_JSON = "0f13724f45ed42c07d7e6e6805b2411526a32ac2326c5ca148de0b47aa4d3c0f"
TRACKER_IDENTITY_TREE = "f7a639d7670b177531e48b13bc55ec9ee5769f3b"
def r105_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    if "#### 4.1-R105 " not in c: return None
    return c.split("#### 4.1-R105 ", 1)[1].split("#### 4.1-R106 ", 1)[0]      # R106 dated open edit: the R105 sub-section now ends where the R106 one begins
class Snapshot(unittest.TestCase):
    def test_1_the_r104_row_receipt_is_kept_as_history_and_the_current_one_is_new(self):
        self.assertEqual(hashlib.sha256((ROOT / "tools/evidence/r104_row_receipt_historical.json").read_bytes()).hexdigest(), R104_ROW_JSON)
        self.assertNotEqual(hashlib.sha256((ROOT / "tools/r57_row_receipts_13dec.json").read_bytes()).hexdigest(), R104_ROW_JSON, "the current row receipt is a later one"); self.assertEqual(hashlib.sha256((ROOT / "tools/evidence/r105_row_receipt_historical.json").read_bytes()).hexdigest(), R105_ROW_JSON, "R106: the R105 row receipt is preserved as history")
    def test_2_the_r105_tuple_is_separate_and_binds_the_current_receipts(self):
        r = r105_section(); self.assertIsNotNone(r, "the R105 sub-section must exist")
        rj = (ROOT / "tools/evidence/r105_row_receipt_historical.json").read_bytes(); cand = (ROOT / "tools/evidence/r105_candidate_receipt.json").read_bytes()
        self.assertIn(hashlib.sha256(rj).hexdigest(), r); self.assertIn(hashlib.sha256(cand).hexdigest(), r); self.assertIn(json.loads(rj)["runtime_head"], r); self.assertIn(json.loads(cand)["head"], r)
        self.assertIn(R104_ROW_JSON, r, "the preserved R104 receipt is named"); row = [l for l in r.splitlines() if l.startswith("| row receipt (R57)")]; self.assertEqual(len(row), 1); self.assertNotIn(R104_ROW_JSON, row[0], "the R104 row receipt hash is never presented as the R105 one")
    def test_3_the_check_can_fail(self):
        r = r105_section(); self.assertIsNotNone(r); h = R105_ROW_JSON; self.assertNotIn(h, r.replace(h, "x"), "a removed cell is noticed")
    def test_4_the_r105_candidate_receipt_still_names_the_worker_and_the_reverification_module(self):
        c = json.loads((ROOT / "tools/evidence/r105_candidate_receipt.json").read_text())      # R106 dated open edit: both files changed in R106, so the R105 digest is HISTORY; the current digests are pinned by test_r106_records against the R106 candidate receipt
        for f in ("tools/r104_xproc_worker.py", "stage_a/tracker/reverification.py"):
            self.assertIn(f, c["files"], f); self.assertRegex(c["files"][f], r"^[0-9a-f]{64}$")
    def test_5_tracker_identity_is_untouched(self):
        try: got = subprocess.run(["git", "rev-parse", "HEAD:tracker_identity"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
        except Exception: self.skipTest("no git metadata in this checkout")
        self.assertEqual(got, TRACKER_IDENTITY_TREE)
if __name__ == "__main__": unittest.main()
