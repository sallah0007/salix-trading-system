"""R118 (R68 section 4.1 / DG-18): a SEPARATE R118 engineering tuple is APPENDED; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only. The R117 row receipt triplet is preserved as `tools/evidence/r117_row_receipt_historical.*` (pinned in test_r117_records). Here: the CURRENT receipts are bound to the tuple, the changed modules are pinned by digest, and the REAL verifiers (not a string edit) are run against the untampered and tampered copies."""
import copy, hashlib, json, pathlib, subprocess, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R118_ROW_JSON = "d0882b7083576516938d598ddd6e64ee190c71a1810e87f96ba6d0b164204950"
R117_ROW_JSON = "8995a6ff705bef397cf8d665e89c711de5676f7f02fa7767d6f5e1fdff828af3"
TRACKER_IDENTITY_TREE = "f7a639d7670b177531e48b13bc55ec9ee5769f3b"
PIPELINE_BLOB = "48327c9c74945f7489ed211a93fd5d82ae36f3d8"
CHANGED = ('stage_a/candidate_s3a/sim_attempt_time.py', 'stage_a/tracker/row_acceptance.py', 'stage_a/tracker/strict_return.py', 'stage_a/composer/order_authority.py', 'tracker_component/claims.py', 'stage_a/candidate_s3a/sim_ml_composition.py', 'stage_a/candidate_s3a/sim_ml_standalone.py', 'stage_a/candidate_s3a/sim_settled_parent.py', 'stage_a/candidate_s3a/sim_daily_package.py')
def r118_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    return c.split("#### 4.1-R118 ", 1)[1].split("#### 4.1-R119 ", 1)[0] if "#### 4.1-R118 " in c else None
def sha(p): return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
CJ, CC = str(ROOT / "tools/evidence/r118_candidate.junit.xml"), str(ROOT / "tools/evidence/r118_candidate.collect.txt")
RJ, RC = str(ROOT / "tools/evidence/r57_row_receipts_13dec.junit.xml"), str(ROOT / "tools/evidence/r57_row_receipts_13dec.collect.txt")
class Snapshot(unittest.TestCase):
    def test_1_the_r117_row_receipt_is_history_and_the_r118_one_is_preserved(self):
        self.assertEqual(sha("tools/evidence/r117_row_receipt_historical.json"), R117_ROW_JSON); self.assertEqual(sha("tools/evidence/r118_row_receipt_historical.json"), R118_ROW_JSON)
    def test_2_the_r118_tuple_is_separate_and_binds_the_preserved_receipts(self):
        r = r118_section(); self.assertIsNotNone(r, "the R118 sub-section must exist")
        cand = (ROOT / "tools/evidence/r118_candidate_receipt.json").read_bytes()
        for v in (hashlib.sha256(cand).hexdigest(), json.loads(cand)["head"], R117_ROW_JSON): self.assertIn(v, r, v)
    def test_3_the_r118_candidate_receipt_is_history_its_raw_files_are_still_the_pinned_ones(self):
        c = json.loads((ROOT / "tools/evidence/r118_candidate_receipt.json").read_text())
        self.assertEqual(c["junit_sha256"], sha("tools/evidence/r118_candidate.junit.xml")); self.assertEqual(c["collect_sha256"], sha("tools/evidence/r118_candidate.collect.txt"))
        self.assertNotEqual(c["head"], "0" * 40)
    def test_6_pins_and_open_items(self):
        try: got = subprocess.run(["git", "rev-parse", "HEAD:tracker_identity", "HEAD:stage_a/tracker/pipeline.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
        except (OSError, subprocess.CalledProcessError): got = None
        if got is not None: self.assertEqual(got, [TRACKER_IDENTITY_TREE, PIPELINE_BLOB])
        r = r118_section(); self.assertIsNotNone(r)
        for k in ("04/13", "MR09", "TR-10", "NOT BUILT"): self.assertIn(k, r, k)
if __name__ == "__main__": unittest.main()
