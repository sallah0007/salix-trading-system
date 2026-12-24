"""R127 (ROLLED to history form in R128: the digest-versus-current and verifier-against-current tests are dropped because R128 changes those modules and receipts by design; the R127 row receipt is preserved as `tools/evidence/r127_row_receipt_historical.*`) (R68 section 4.1 / DG-18): a SEPARATE R127 engineering tuple is APPENDED; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only. Here: the R127 tuple stays separate and binds the preserved receipts, and the pins and open items hold."""
import hashlib, json, pathlib, subprocess, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R126_ROW_JSON = "94f6022448fa98aa5e8b8e630fc5008980218d67dc5d9d08e88607ca57ed0106"
R127_ROW_JSON = "c27b9341186d9230b88bc31d833d066bae6f33cc029627dcd69e173419007608"
R127_CAND_JSON = "573f6df748bc9ee5686ef2b4d246f20fc7bbd2a7c562f345060bf4113bb9f8fa"
TRACKER_IDENTITY_TREE = "f7a639d7670b177531e48b13bc55ec9ee5769f3b"
PIPELINE_BLOB = "48327c9c74945f7489ed211a93fd5d82ae36f3d8"
def r127_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    return c.split("#### 4.1-R127 ", 1)[1].split("#### 4.1-R126 ", 1)[0] if "#### 4.1-R127 " in c else None
def sha(p): return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
class Snapshot(unittest.TestCase):
    def test_1_the_r127_row_receipt_is_history_and_the_current_one_is_new(self):
        self.assertEqual(sha("tools/evidence/r126_row_receipt_historical.json"), R126_ROW_JSON); self.assertEqual(sha("tools/evidence/r127_row_receipt_historical.json"), R127_ROW_JSON); self.assertNotEqual(sha("tools/r57_row_receipts_13dec.json"), R127_ROW_JSON)
    def test_2_the_r127_tuple_is_separate_and_binds_the_preserved_receipts(self):
        r = r127_section(); self.assertIsNotNone(r, "the R127 sub-section must exist")
        for v in (R127_ROW_JSON, R127_CAND_JSON, "662d6ad0aa8e6554e51a7a63fc2ea3c187200689", R126_ROW_JSON): self.assertIn(v, r, v)
    def test_3_the_r127_candidate_receipt_is_history_its_raw_files_are_still_the_pinned_ones(self):
        self.assertEqual(sha("tools/evidence/r127_candidate_receipt.json"), R127_CAND_JSON); c = json.loads((ROOT / "tools/evidence/r127_candidate_receipt.json").read_text())
        self.assertEqual(c["junit_sha256"], sha("tools/evidence/r127_candidate.junit.xml")); self.assertEqual(c["collect_sha256"], sha("tools/evidence/r127_candidate.collect.txt")); self.assertNotEqual(c["head"], "0" * 40)
    def test_6_pins_and_open_items(self):
        try: got = subprocess.run(["git", "rev-parse", "HEAD:tracker_identity", "HEAD:stage_a/tracker/pipeline.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
        except (OSError, subprocess.CalledProcessError): got = None
        if got is not None: self.assertEqual(got, [TRACKER_IDENTITY_TREE, PIPELINE_BLOB])
        r = r127_section(); self.assertIsNotNone(r)
        for k in ("04/13", "MR09", "TR-10", "NOT BUILT", "OPT_IN_SIX_V1"): self.assertIn(k, r, k)
if __name__ == "__main__": unittest.main()
