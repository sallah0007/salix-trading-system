"""R128 (ROLLED to history form in R129: the digest-versus-current and verifier-against-current tests are dropped because R129 changes those modules and receipts by design; the R128 row receipt is preserved as `tools/evidence/r128_row_receipt_historical.*`) (R68 section 4.1 / DG-18): a SEPARATE R128 engineering tuple is APPENDED; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only. Here: the R127 tuple stays separate and binds the preserved receipts, and the pins and open items hold."""
import hashlib, json, pathlib, subprocess, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R127_ROW_JSON = "c27b9341186d9230b88bc31d833d066bae6f33cc029627dcd69e173419007608"
R128_ROW_JSON = "75af375e8097094d7e00b2a262fe55c6f71530562e32af214667c934c875f3af"
R128_CAND_JSON = "5303f99307f536634906111a1c90bd1cb9aca26f061019483ecc6d02221870d9"
TRACKER_IDENTITY_TREE = "f7a639d7670b177531e48b13bc55ec9ee5769f3b"
PIPELINE_BLOB = "48327c9c74945f7489ed211a93fd5d82ae36f3d8"
def r128_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    return c.split("#### 4.1-R128 ", 1)[1].split("#### 4.1-R127 ", 1)[0] if "#### 4.1-R128 " in c else None
def sha(p): return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
class Snapshot(unittest.TestCase):
    def test_1_the_r128_row_receipt_is_history_and_the_current_one_is_new(self):
        self.assertEqual(sha("tools/evidence/r127_row_receipt_historical.json"), R127_ROW_JSON); self.assertEqual(sha("tools/evidence/r128_row_receipt_historical.json"), R128_ROW_JSON); self.assertNotEqual(sha("tools/r57_row_receipts_13dec.json"), R128_ROW_JSON)
    def test_2_the_r128_tuple_is_separate_and_binds_the_preserved_receipts(self):
        r = r128_section(); self.assertIsNotNone(r, "the R128 sub-section must exist")
        for v in (R128_ROW_JSON, R128_CAND_JSON, "39fb012309bd639cc97d00f90b6dcf1dacc22207", R127_ROW_JSON): self.assertIn(v, r, v)
    def test_3_the_r128_candidate_receipt_is_history_its_raw_files_are_still_the_pinned_ones(self):
        self.assertEqual(sha("tools/evidence/r128_candidate_receipt.json"), R128_CAND_JSON); c = json.loads((ROOT / "tools/evidence/r128_candidate_receipt.json").read_text())
        self.assertEqual(c["junit_sha256"], sha("tools/evidence/r128_candidate.junit.xml")); self.assertEqual(c["collect_sha256"], sha("tools/evidence/r128_candidate.collect.txt")); self.assertNotEqual(c["head"], "0" * 40)
    def test_6_pins_and_open_items(self):
        try: got = subprocess.run(["git", "rev-parse", "HEAD:tracker_identity", "HEAD:stage_a/tracker/pipeline.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
        except (OSError, subprocess.CalledProcessError): got = None
        if got is not None: self.assertEqual(got, [TRACKER_IDENTITY_TREE, PIPELINE_BLOB])
        r = r128_section(); self.assertIsNotNone(r)
        for k in ("04/13", "MR09", "TR-10", "NOT BUILT", "OPT_IN_SIX_V1"): self.assertIn(k, r, k)
if __name__ == "__main__": unittest.main()
