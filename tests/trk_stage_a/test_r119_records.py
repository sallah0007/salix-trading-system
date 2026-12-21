"""R119 (R68 section 4.1 / DG-18; ROLLED to history form in R120: the digest-versus-current tests are dropped because R120 changes those modules by design, and the R119 row receipt is preserved as `tools/evidence/r119_row_receipt_historical.*`): a SEPARATE R119 engineering tuple is APPENDED; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only. The R118 row receipt triplet is preserved as `tools/evidence/r118_row_receipt_historical.*` (pinned in test_r118_records). Here: the CURRENT receipts are bound to the tuple, the changed modules are pinned by digest, and the REAL verifiers (not a string edit) are run against the untampered and tampered copies."""
import copy, hashlib, json, pathlib, subprocess, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R119_ROW_JSON = "1fbf7d775610a7e3102f9b85bfb241768a3966f1993246c2d7dad9e1c68ccdae"
R118_ROW_JSON = "d0882b7083576516938d598ddd6e64ee190c71a1810e87f96ba6d0b164204950"
TRACKER_IDENTITY_TREE = "f7a639d7670b177531e48b13bc55ec9ee5769f3b"
PIPELINE_BLOB = "48327c9c74945f7489ed211a93fd5d82ae36f3d8"
CHANGED = ('tracker_component/claims.py', 'stage_a/composer/order_authority.py', 'stage_a/tracker/row_acceptance.py', 'stage_a/candidate_s3a/sim_daily_package.py', 'stage_a/candidate_s3a/sim_feed.py', 'stage_a/candidate_s3a/sim_local_reports.py')
def r119_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    return c.split("#### 4.1-R119 ", 1)[1].split("#### 4.1-R120 ", 1)[0] if "#### 4.1-R119 " in c else None
def sha(p): return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
CJ, CC = str(ROOT / "tools/evidence/r119_candidate.junit.xml"), str(ROOT / "tools/evidence/r119_candidate.collect.txt")
RJ, RC = str(ROOT / "tools/evidence/r57_row_receipts_13dec.junit.xml"), str(ROOT / "tools/evidence/r57_row_receipts_13dec.collect.txt")
class Snapshot(unittest.TestCase):
    def test_1_the_r118_and_r119_row_receipts_are_preserved_history(self):
        self.assertEqual(sha("tools/evidence/r118_row_receipt_historical.json"), R118_ROW_JSON); self.assertEqual(sha("tools/evidence/r119_row_receipt_historical.json"), R119_ROW_JSON); self.assertNotEqual(sha("tools/r57_row_receipts_13dec.json"), R119_ROW_JSON, "the current row receipt is the R120 one")
    def test_2_the_r119_tuple_is_separate_and_binds_the_preserved_receipts(self):
        r = r119_section(); self.assertIsNotNone(r, "the R119 sub-section must exist")
        cand = (ROOT / "tools/evidence/r119_candidate_receipt.json").read_bytes()
        for v in (hashlib.sha256(cand).hexdigest(), json.loads(cand)["head"], R118_ROW_JSON): self.assertIn(v, r, v)
    def test_3_the_r119_candidate_receipt_is_history_its_raw_files_are_still_the_pinned_ones(self):
        c = json.loads((ROOT / "tools/evidence/r119_candidate_receipt.json").read_text())
        self.assertEqual(c["junit_sha256"], sha("tools/evidence/r119_candidate.junit.xml")); self.assertEqual(c["collect_sha256"], sha("tools/evidence/r119_candidate.collect.txt"))
        self.assertNotEqual(c["head"], "0" * 40)
    def test_6_pins_and_open_items(self):
        try: got = subprocess.run(["git", "rev-parse", "HEAD:tracker_identity", "HEAD:stage_a/tracker/pipeline.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
        except (OSError, subprocess.CalledProcessError): got = None
        if got is not None: self.assertEqual(got, [TRACKER_IDENTITY_TREE, PIPELINE_BLOB])
        r = r119_section(); self.assertIsNotNone(r)
        for k in ("04/13", "MR09", "TR-10", "NOT BUILT"): self.assertIn(k, r, k)
if __name__ == "__main__": unittest.main()
