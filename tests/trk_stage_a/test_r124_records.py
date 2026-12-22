"""R124 (ROLLED to history form in R125: the digest-versus-current and verifier-against-current tests are dropped because R125 changes those modules and receipts by design; the R124 row receipt is preserved as `tools/evidence/r124_row_receipt_historical.*`) (R68 section 4.1 / DG-18): a SEPARATE R124 engineering tuple is APPENDED; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only. The R123 row receipt triplet is preserved as `tools/evidence/r123_row_receipt_historical.*`. Here: the R124 candidate receipt and its raw files stay pinned as history, the R124 sub-section binds the preserved receipts, and the pins and open items hold."""
import hashlib, json, pathlib, subprocess, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R123_ROW_JSON = "5adee27eb1b9a2dc2835be7ac1a4be4a1bfdcdb0a4c403b28d59e3e95a511f27"
R124_ROW_JSON = "c5870825c1b37c667ff283f87735eb126950fe9f89ff941fd3343c5aad2eea9d"
R124_CAND_JSON = "2b8a116f36018d815c7fb18d0bdc3751885eccb0b88d00c810cd0152b498a529"
TRACKER_IDENTITY_TREE = "f7a639d7670b177531e48b13bc55ec9ee5769f3b"
PIPELINE_BLOB = "48327c9c74945f7489ed211a93fd5d82ae36f3d8"
def r124_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    return c.split("#### 4.1-R124 ", 1)[1].split("#### 4.1-R123 ", 1)[0] if "#### 4.1-R124 " in c else None
def sha(p): return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
class Snapshot(unittest.TestCase):
    def test_1_the_r124_row_receipt_is_history_and_the_current_one_is_new(self):
        self.assertEqual(sha("tools/evidence/r123_row_receipt_historical.json"), R123_ROW_JSON); self.assertEqual(sha("tools/evidence/r124_row_receipt_historical.json"), R124_ROW_JSON); self.assertNotEqual(sha("tools/r57_row_receipts_13dec.json"), R124_ROW_JSON)
    def test_2_the_r124_tuple_is_separate_and_binds_the_preserved_receipts(self):
        r = r124_section(); self.assertIsNotNone(r, "the R124 sub-section must exist")
        for v in (R124_ROW_JSON, R124_CAND_JSON, "466c320e884bba6f2a08690c34ab599d372b411b", R123_ROW_JSON): self.assertIn(v, r, v)
    def test_3_the_r124_candidate_receipt_is_history_its_raw_files_are_still_the_pinned_ones(self):
        self.assertEqual(sha("tools/evidence/r124_candidate_receipt.json"), R124_CAND_JSON); c = json.loads((ROOT / "tools/evidence/r124_candidate_receipt.json").read_text())
        self.assertEqual(c["junit_sha256"], sha("tools/evidence/r124_candidate.junit.xml")); self.assertEqual(c["collect_sha256"], sha("tools/evidence/r124_candidate.collect.txt")); self.assertNotEqual(c["head"], "0" * 40)
    def test_6_pins_and_open_items(self):
        try: got = subprocess.run(["git", "rev-parse", "HEAD:tracker_identity", "HEAD:stage_a/tracker/pipeline.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
        except (OSError, subprocess.CalledProcessError): got = None
        if got is not None: self.assertEqual(got, [TRACKER_IDENTITY_TREE, PIPELINE_BLOB])
        r = r124_section(); self.assertIsNotNone(r)
        for k in ("04/13", "MR09", "TR-10", "NOT BUILT", "OPT_IN_SIX_V1"): self.assertIn(k, r, k)
if __name__ == "__main__": unittest.main()
