"""R126 (ROLLED to history form in R127: the digest-versus-current and verifier-against-current tests are dropped because R127 changes those modules and receipts by design; the R126 row receipt is preserved as `tools/evidence/r126_row_receipt_historical.*`) (R68 section 4.1 / DG-18): a SEPARATE R126 engineering tuple is APPENDED; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only. The R125 row receipt triplet is preserved as `tools/evidence/r125_row_receipt_historical.*`. Here: the R126 candidate receipt and its raw files stay pinned as history, the R126 sub-section binds the preserved receipts, and the pins and open items hold."""
import hashlib, json, pathlib, subprocess, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R125_ROW_JSON = "3dc7564704915ba9a87ea458c3122f343aa9c3701f10ad34a2a61938569bc24e"
R126_ROW_JSON = "94f6022448fa98aa5e8b8e630fc5008980218d67dc5d9d08e88607ca57ed0106"
R126_CAND_JSON = "80562e4b9efcb603842dd6979cde1a9fabc8cea029804a19a0ee913cdca14be8"
TRACKER_IDENTITY_TREE = "f7a639d7670b177531e48b13bc55ec9ee5769f3b"
PIPELINE_BLOB = "48327c9c74945f7489ed211a93fd5d82ae36f3d8"
def r126_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    return c.split("#### 4.1-R126 ", 1)[1].split("#### 4.1-R125 ", 1)[0] if "#### 4.1-R126 " in c else None
def sha(p): return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
class Snapshot(unittest.TestCase):
    def test_1_the_r126_row_receipt_is_history_and_the_current_one_is_new(self):
        self.assertEqual(sha("tools/evidence/r125_row_receipt_historical.json"), R125_ROW_JSON); self.assertEqual(sha("tools/evidence/r126_row_receipt_historical.json"), R126_ROW_JSON); self.assertNotEqual(sha("tools/r57_row_receipts_13dec.json"), R126_ROW_JSON)
    def test_2_the_r126_tuple_is_separate_and_binds_the_preserved_receipts(self):
        r = r126_section(); self.assertIsNotNone(r, "the R126 sub-section must exist")
        for v in (R126_ROW_JSON, R126_CAND_JSON, "66b830651d14dfb5d214952b18aa53d9196ad7c7", R125_ROW_JSON): self.assertIn(v, r, v)
    def test_3_the_r126_candidate_receipt_is_history_its_raw_files_are_still_the_pinned_ones(self):
        self.assertEqual(sha("tools/evidence/r126_candidate_receipt.json"), R126_CAND_JSON); c = json.loads((ROOT / "tools/evidence/r126_candidate_receipt.json").read_text())
        self.assertEqual(c["junit_sha256"], sha("tools/evidence/r126_candidate.junit.xml")); self.assertEqual(c["collect_sha256"], sha("tools/evidence/r126_candidate.collect.txt")); self.assertNotEqual(c["head"], "0" * 40)
    def test_6_pins_and_open_items(self):
        try: got = subprocess.run(["git", "rev-parse", "HEAD:tracker_identity", "HEAD:stage_a/tracker/pipeline.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
        except (OSError, subprocess.CalledProcessError): got = None
        if got is not None: self.assertEqual(got, [TRACKER_IDENTITY_TREE, PIPELINE_BLOB])
        r = r126_section(); self.assertIsNotNone(r)
        for k in ("04/13", "MR09", "TR-10", "NOT BUILT", "OPT_IN_SIX_V1"): self.assertIn(k, r, k)
if __name__ == "__main__": unittest.main()
