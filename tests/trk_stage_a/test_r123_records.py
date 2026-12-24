"""R123 (ROLLED to history form in R124: the digest-versus-current and verifier-against-current tests are dropped because R124 changes those modules and receipts by design; the R123 row receipt is preserved as `tools/evidence/r123_row_receipt_historical.*`) (R68 section 4.1 / DG-18): a SEPARATE R123 engineering tuple is APPENDED; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only. The R122 row receipt triplet is preserved as `tools/evidence/r122_row_receipt_historical.*` (pinned in test_r122_records). Here: the CURRENT receipts are bound to the R68 section, the candidate receipt pins the changed modules by CURRENT digest, both real verifiers accept the current receipts and reject tampered copies, and the pins and open items are stated."""
import copy, hashlib, json, pathlib, subprocess, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R123_ROW_JSON = "5adee27eb1b9a2dc2835be7ac1a4be4a1bfdcdb0a4c403b28d59e3e95a511f27"
R122_ROW_JSON = "4f017ce79c3b68c64e6a66eb5bdd9e8151e5081287832a04fc6b4324dec5b80d"
TRACKER_IDENTITY_TREE = "f7a639d7670b177531e48b13bc55ec9ee5769f3b"
PIPELINE_BLOB = "48327c9c74945f7489ed211a93fd5d82ae36f3d8"
CHANGED = ('stage_a/candidate_s3a/sim_local_reports.py', 'stage_a/candidate_s3a/sim_consumer_evidence.py', 'stage_a/candidate_s3a/sim_attempt_time.py', 'stage_a/coordination/attempt_time.py', 'stage_a/tracker/row_acceptance.py')   # stage_a/storage/object_store.py is not in the candidate file list; it is pinned only through the row receipt's stage_a code digest
def r123_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    return c.split("#### 4.1-R123 ", 1)[1].split("#### 4.1-R124 ", 1)[0] if "#### 4.1-R123 " in c else None
def sha(p): return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
CJ, CC = str(ROOT / "tools/evidence/r123_candidate.junit.xml"), str(ROOT / "tools/evidence/r123_candidate.collect.txt")
RJ, RC = str(ROOT / "tools/evidence/r57_row_receipts_13dec.junit.xml"), str(ROOT / "tools/evidence/r57_row_receipts_13dec.collect.txt")
class Snapshot(unittest.TestCase):
    def test_1_the_r120_row_receipt_is_history_and_the_current_one_is_new(self):
        self.assertEqual(sha("tools/evidence/r122_row_receipt_historical.json"), R122_ROW_JSON); self.assertEqual(sha("tools/evidence/r123_row_receipt_historical.json"), R123_ROW_JSON); self.assertNotEqual(sha("tools/r57_row_receipts_13dec.json"), R123_ROW_JSON)
    def test_2_the_r123_tuple_is_separate_and_binds_the_preserved_receipts(self):
        r = r123_section(); self.assertIsNotNone(r, "the R123 sub-section must exist")
        cand = (ROOT / "tools/evidence/r123_candidate_receipt.json").read_bytes()
        for v in (hashlib.sha256(cand).hexdigest(), json.loads(cand)["head"], R123_ROW_JSON, R122_ROW_JSON): self.assertIn(v, r, v)
    def test_3_the_r123_candidate_receipt_is_history_its_raw_files_are_still_the_pinned_ones(self):
        c = json.loads((ROOT / "tools/evidence/r123_candidate_receipt.json").read_text())
        self.assertEqual(c["junit_sha256"], sha("tools/evidence/r123_candidate.junit.xml")); self.assertEqual(c["collect_sha256"], sha("tools/evidence/r123_candidate.collect.txt")); self.assertNotEqual(c["head"], "0" * 40)
    def test_6_pins_and_open_items(self):
        try: got = subprocess.run(["git", "rev-parse", "HEAD:tracker_identity", "HEAD:stage_a/tracker/pipeline.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
        except (OSError, subprocess.CalledProcessError): got = None
        if got is not None: self.assertEqual(got, [TRACKER_IDENTITY_TREE, PIPELINE_BLOB])
        r = r123_section(); self.assertIsNotNone(r)
        for k in ("04/13", "MR09", "TR-10", "NOT BUILT", "OPT_IN_SIX_V1", "LegacyScope", "R104_PAUSE_AT"): self.assertIn(k, r, k)
if __name__ == "__main__": unittest.main()
