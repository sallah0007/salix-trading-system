"""R131 (ROLLED to history form in R132: the current-digest and verifier-against-current tests are dropped because R132 changes sim_feed.py and sim_tick_journal.py and the receipts by design; the R131 row receipt is preserved as tools/evidence/r131_row_receipt_historical.*) (R68 section 4.1 / DG-18): a SEPARATE R131 engineering tuple is APPENDED; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only. The R130 row receipt triplet is preserved as `tools/evidence/r130_row_receipt_historical.*` (pinned in test_r130_records). Here: the CURRENT receipts are bound to the R68 section, the candidate receipt pins the changed modules by CURRENT digest, both real verifiers accept the current receipts and reject tampered copies, and the pins and open items are stated."""
import copy, hashlib, json, pathlib, subprocess, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R130_ROW_JSON = "80f170c555b923623e4aa44d7f3a1aef86a9607fc0d36dd96fcfed6305a426e7"
R131_ROW_JSON = "82b9266b1a26ec16cc1284ac4ad4eb5655e6f1bd2ec7c2dc17db96af308b8378"
R131_CAND_JSON = "9bdedab97cd88d4e30169dfe6b36cc9c3f0143e0548a55f84c5f4c46b525ceed"
TRACKER_IDENTITY_TREE = "f7a639d7670b177531e48b13bc55ec9ee5769f3b"
PIPELINE_BLOB = "48327c9c74945f7489ed211a93fd5d82ae36f3d8"
CHANGED = ('stage_a/candidate_s3a/sim_feed.py', 'stage_a/candidate_s3a/sim_tick_journal.py')
def r131_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    return c.split("#### 4.1-R131 ", 1)[1].split("#### 4.1-R130 ", 1)[0] if "#### 4.1-R131 " in c else None
def sha(p): return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
CJ, CC = str(ROOT / "tools/evidence/r131_candidate.junit.xml"), str(ROOT / "tools/evidence/r131_candidate.collect.txt")
RJ, RC = str(ROOT / "tools/evidence/r57_row_receipts_13dec.junit.xml"), str(ROOT / "tools/evidence/r57_row_receipts_13dec.collect.txt")
class Snapshot(unittest.TestCase):
    def test_1_the_r130_and_r131_row_receipts_are_history_and_the_current_one_is_new(self):
        self.assertEqual(sha("tools/evidence/r130_row_receipt_historical.json"), R130_ROW_JSON); self.assertEqual(sha("tools/evidence/r131_row_receipt_historical.json"), R131_ROW_JSON); self.assertNotEqual(sha("tools/r57_row_receipts_13dec.json"), R131_ROW_JSON)
    def test_2_the_r131_tuple_is_separate_and_binds_the_preserved_receipts(self):
        r = r131_section(); self.assertIsNotNone(r, "the R131 sub-section must exist")
        for v in (R131_ROW_JSON, R131_CAND_JSON, R130_ROW_JSON): self.assertIn(v, r, v)
    def test_3_the_r131_candidate_receipt_is_history_its_raw_files_are_still_the_pinned_ones(self):
        self.assertEqual(sha("tools/evidence/r131_candidate_receipt.json"), R131_CAND_JSON); c = json.loads((ROOT / "tools/evidence/r131_candidate_receipt.json").read_text())
        self.assertEqual(c["junit_sha256"], sha("tools/evidence/r131_candidate.junit.xml")); self.assertEqual(c["collect_sha256"], sha("tools/evidence/r131_candidate.collect.txt"))
    def test_6_pins_and_open_items(self):
        try: got = subprocess.run(["git", "rev-parse", "HEAD:tracker_identity", "HEAD:stage_a/tracker/pipeline.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
        except (OSError, subprocess.CalledProcessError): got = None
        if got is not None: self.assertEqual(got, [TRACKER_IDENTITY_TREE, PIPELINE_BLOB])
        r = r131_section(); self.assertIsNotNone(r)
        for k in ("04/13", "MR09", "TR-10", "NOT BUILT", "OPT_IN_SIX_V1"): self.assertIn(k, r, k)
if __name__ == "__main__": unittest.main()
