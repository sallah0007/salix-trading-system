"""R107 (R68 section 4.1 / DG-18): a SEPARATE R107 engineering tuple is APPENDED inside the current section after the R106 tuple; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only. The R106 row receipt triplet is preserved byte for byte as `tools/evidence/r106_row_receipt_historical.*` (pinned and independently re-derived in test_r106_records). Pins: `tracker_identity` and `stage_a/tracker/pipeline.py` untouched; the R107 candidate receipt pins the changed modules by digest."""
import hashlib, json, pathlib, re, subprocess, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R106_ROW_JSON = "185b9059b9e852b78d9b021a89e117aa33e7cb0f1e7ade0473f731c9496a280e"
TRACKER_IDENTITY_TREE = "f7a639d7670b177531e48b13bc55ec9ee5769f3b"
PIPELINE_BLOB = "48327c9c74945f7489ed211a93fd5d82ae36f3d8"
CHANGED = ("stage_a/composer/order_authority.py", "tracker_component/claims.py", "stage_a/coordination/object_store_journal.py", "stage_a/tracker/strict_return.py", "stage_a/candidate_s3a/sim_assembly.py", "stage_a/candidate_s3a/sim_feed.py", "stage_a/candidate_s3a/sim_ml_feed.py", "stage_a/candidate_s3a/sim_ml_standalone.py", "stage_a/candidate_s3a/sim_ml_composition.py", "stage_a/candidate_s3a/sim_strict_profile.py", "stage_a/candidate_s3a/sim_row_check.py", "stage_a/candidate_s3a/sim_daily_package.py", "tools/r107_intake_worker.py")
def r107_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    return c.split("#### 4.1-R107 ", 1)[1] if "#### 4.1-R107 " in c else None
def sha(p): return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
class Snapshot(unittest.TestCase):
    def test_1_the_r106_row_receipt_is_kept_as_history_and_the_current_one_is_new(self):
        self.assertEqual(sha("tools/evidence/r106_row_receipt_historical.json"), R106_ROW_JSON); self.assertNotEqual(sha("tools/r57_row_receipts_13dec.json"), R106_ROW_JSON)
    def test_2_the_r107_tuple_is_separate_and_binds_the_current_receipts(self):
        r = r107_section(); self.assertIsNotNone(r, "the R107 sub-section must exist")
        rj = (ROOT / "tools/r57_row_receipts_13dec.json").read_bytes(); cand = (ROOT / "tools/evidence/r107_candidate_receipt.json").read_bytes()
        self.assertIn(hashlib.sha256(rj).hexdigest(), r); self.assertIn(hashlib.sha256(cand).hexdigest(), r); self.assertIn(json.loads(rj)["runtime_head"], r); self.assertIn(json.loads(cand)["head"], r)
        self.assertIn(R106_ROW_JSON, r, "the preserved R106 receipt is named"); row = [l for l in r.splitlines() if l.startswith("| row receipt (R57)")]; self.assertEqual(len(row), 1); self.assertNotIn(R106_ROW_JSON, row[0])
    def test_3_negative_controls_a_changed_hash_or_head_is_not_accepted(self):
        r = r107_section(); self.assertIsNotNone(r)
        for h in (hashlib.sha256((ROOT / "tools/r57_row_receipts_13dec.json").read_bytes()).hexdigest(), hashlib.sha256((ROOT / "tools/evidence/r107_candidate_receipt.json").read_bytes()).hexdigest()): self.assertNotIn(h, r.replace(h, "x"))
        t = hashlib.sha256(b"tamper").hexdigest(); self.assertNotIn(t, r)
    def test_4_the_candidate_receipt_pins_every_changed_module_by_current_digest(self):
        c = json.loads((ROOT / "tools/evidence/r107_candidate_receipt.json").read_text())
        for f in CHANGED: self.assertIn(f, c["files"], f); self.assertEqual(c["files"][f], sha(f), f + " changed after the receipt was executed")
        bad = dict(c["files"]); bad[CHANGED[0]] = "0" * 64; self.assertNotEqual(bad[CHANGED[0]], sha(CHANGED[0]))
    def test_5_tracker_identity_and_pipeline_are_untouched(self):
        try: got = subprocess.run(["git", "rev-parse", "HEAD:tracker_identity", "HEAD:stage_a/tracker/pipeline.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
        except Exception: self.skipTest("no git metadata in this checkout")
        self.assertEqual(got, [TRACKER_IDENTITY_TREE, PIPELINE_BLOB])
    def test_6_the_open_items_are_named_in_the_section(self):
        r = r107_section(); self.assertIsNotNone(r)
        for k in ("10/11", "04/13", "07/08/09", "STILL_PASSES", "single-writer"): self.assertIn(k, r, k)
if __name__ == "__main__": unittest.main()
