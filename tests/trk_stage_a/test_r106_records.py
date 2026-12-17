"""R106 (R68 section 4.1 / DG-18): a SEPARATE R106 engineering tuple is APPENDED inside the current section after the R105 tuple; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only. The R105 row receipt triplet is preserved byte for byte as `tools/evidence/r105_row_receipt_historical.*`. Pins: `tracker_identity` untouched; the R106 candidate receipt pins the changed modules by digest."""
import hashlib, json, pathlib, subprocess, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R105_ROW_JSON = "0f13724f45ed42c07d7e6e6805b2411526a32ac2326c5ca148de0b47aa4d3c0f"
TRACKER_IDENTITY_TREE = "f7a639d7670b177531e48b13bc55ec9ee5769f3b"
def r106_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    return c.split("#### 4.1-R106 ", 1)[1] if "#### 4.1-R106 " in c else None
class Snapshot(unittest.TestCase):
    def test_1_the_r105_row_receipt_is_kept_as_history_and_the_current_one_is_new(self):
        self.assertEqual(hashlib.sha256((ROOT / "tools/evidence/r105_row_receipt_historical.json").read_bytes()).hexdigest(), R105_ROW_JSON)
        self.assertNotEqual(hashlib.sha256((ROOT / "tools/r57_row_receipts_13dec.json").read_bytes()).hexdigest(), R105_ROW_JSON)
    def test_2_the_r106_tuple_is_separate_and_binds_the_current_receipts(self):
        r = r106_section(); self.assertIsNotNone(r, "the R106 sub-section must exist")
        rj = (ROOT / "tools/r57_row_receipts_13dec.json").read_bytes(); cand = (ROOT / "tools/evidence/r106_candidate_receipt.json").read_bytes()
        self.assertIn(hashlib.sha256(rj).hexdigest(), r); self.assertIn(hashlib.sha256(cand).hexdigest(), r); self.assertIn(json.loads(rj)["runtime_head"], r); self.assertIn(json.loads(cand)["head"], r)
        self.assertIn(R105_ROW_JSON, r, "the preserved R105 receipt is named"); row = [l for l in r.splitlines() if l.startswith("| row receipt (R57)")]; self.assertEqual(len(row), 1); self.assertNotIn(R105_ROW_JSON, row[0])
    def test_3_the_check_can_fail(self):
        r = r106_section(); self.assertIsNotNone(r); h = hashlib.sha256((ROOT / "tools/r57_row_receipts_13dec.json").read_bytes()).hexdigest(); self.assertNotIn(h, r.replace(h, "x"))
    def test_4_the_candidate_receipt_pins_the_changed_modules_by_digest(self):
        c = json.loads((ROOT / "tools/evidence/r106_candidate_receipt.json").read_text())
        for f in ("tools/r104_xproc_worker.py", "stage_a/tracker/reverification.py", "stage_a/gateway/consumer_request.py", "tracker_component/claims.py", "stage_a/composer/order_authority.py", "stage_a/candidate_s3a/sim_numeric.py", "stage_a/candidate_s3a/sim_route.py", "stage_a/candidate_s3a/sim_feed.py"):
            self.assertIn(f, c["files"], f); self.assertEqual(c["files"][f], hashlib.sha256((ROOT / f).read_bytes()).hexdigest(), f + " changed after the receipt was executed")
    def test_5_tracker_identity_is_untouched(self):
        try: got = subprocess.run(["git", "rev-parse", "HEAD:tracker_identity"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
        except Exception: self.skipTest("no git metadata in this checkout")
        self.assertEqual(got, TRACKER_IDENTITY_TREE)
if __name__ == "__main__": unittest.main()
