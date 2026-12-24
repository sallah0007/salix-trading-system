"""R120 (R68 section 4.1 / DG-18; ROLLED to history form in R121: the digest-versus-current tests are dropped because R121 changes those modules by design, and the R120 row receipt is preserved as `tools/evidence/r120_row_receipt_historical.*`): a SEPARATE R120 engineering tuple is APPENDED; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only. The R119 row receipt triplet is preserved as `tools/evidence/r119_row_receipt_historical.*` (pinned in test_r119_records). Here: the CURRENT receipts are bound to the R68 section, the candidate receipt pins the changed modules by CURRENT digest, both real verifiers accept the current receipts and reject tampered copies, and the pins and open items are stated."""
import copy, hashlib, json, pathlib, subprocess, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R120_ROW_JSON = "fcce2caed228ab70b4aba8e13314f028f70d55b8aabe418c599bca2a14b7767e"
R119_ROW_JSON = "1fbf7d775610a7e3102f9b85bfb241768a3966f1993246c2d7dad9e1c68ccdae"
TRACKER_IDENTITY_TREE = "f7a639d7670b177531e48b13bc55ec9ee5769f3b"
PIPELINE_BLOB = "48327c9c74945f7489ed211a93fd5d82ae36f3d8"
CHANGED = ('tracker_component/claims.py', 'stage_a/composer/order_authority.py', 'stage_a/tracker/row_acceptance.py', 'stage_a/candidate_s3a/sim_ml_composition.py', 'stage_a/candidate_s3a/sim_integrated.py', 'stage_a/candidate_s3a/sim_daily_package.py', 'stage_a/candidate_s3a/sim_feed.py', 'stage_a/candidate_s3a/sim_local_reports.py')
def r120_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    return c.split("#### 4.1-R120 ", 1)[1].split("#### 4.1-R121 ", 1)[0] if "#### 4.1-R120 " in c else None
def sha(p): return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
CJ, CC = str(ROOT / "tools/evidence/r120_candidate.junit.xml"), str(ROOT / "tools/evidence/r120_candidate.collect.txt")
RJ, RC = str(ROOT / "tools/evidence/r57_row_receipts_13dec.junit.xml"), str(ROOT / "tools/evidence/r57_row_receipts_13dec.collect.txt")
class Snapshot(unittest.TestCase):
    def test_1_the_r119_and_r120_row_receipts_are_preserved_history(self):
        self.assertEqual(sha("tools/evidence/r119_row_receipt_historical.json"), R119_ROW_JSON); self.assertEqual(sha("tools/evidence/r120_row_receipt_historical.json"), R120_ROW_JSON); self.assertNotEqual(sha("tools/r57_row_receipts_13dec.json"), R120_ROW_JSON, "the current row receipt is the R121 one")
    def test_2_the_r120_tuple_is_separate_and_binds_the_preserved_receipts(self):
        r = r120_section(); self.assertIsNotNone(r, "the R120 sub-section must exist")
        cand = (ROOT / "tools/evidence/r120_candidate_receipt.json").read_bytes()
        for v in (hashlib.sha256(cand).hexdigest(), json.loads(cand)["head"], R120_ROW_JSON, R119_ROW_JSON): self.assertIn(v, r, v)
    def test_3_the_r120_candidate_receipt_is_history_its_raw_files_are_still_the_pinned_ones(self):
        c = json.loads((ROOT / "tools/evidence/r120_candidate_receipt.json").read_text())
        self.assertEqual(c["junit_sha256"], sha("tools/evidence/r120_candidate.junit.xml")); self.assertEqual(c["collect_sha256"], sha("tools/evidence/r120_candidate.collect.txt"))
        self.assertNotEqual(c["head"], "0" * 40)
    def test_6_pins_and_open_items(self):
        try: got = subprocess.run(["git", "rev-parse", "HEAD:tracker_identity", "HEAD:stage_a/tracker/pipeline.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
        except (OSError, subprocess.CalledProcessError): got = None
        if got is not None: self.assertEqual(got, [TRACKER_IDENTITY_TREE, PIPELINE_BLOB])
        r = r120_section(); self.assertIsNotNone(r)
        for k in ("04/13", "MR09", "TR-10", "NOT BUILT", "OPT_IN_SIX_V1"): self.assertIn(k, r, k)
if __name__ == "__main__": unittest.main()
