"""R129 (ROLLED to history form in R130: the digest-versus-current and verifier-against-current tests are dropped because R130 changes those modules and receipts by design; the R129 row receipt is preserved as `tools/evidence/r129_row_receipt_historical.*`, the R129 candidate receipt stays as written) (R68 section 4.1 / DG-18): a SEPARATE R129 engineering tuple is APPENDED; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only."""
import hashlib, json, pathlib, subprocess, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R128_ROW_JSON = "75af375e8097094d7e00b2a262fe55c6f71530562e32af214667c934c875f3af"
R129_ROW_JSON = "57a9dc5858f0518b32d65c2d078eb886a1cbd3589dbdc35860fcf61bd76a93cf"
R129_CAND_JSON = "62ff1943bf34011cfb4878d0a731b816aa10558e36e6c07f8b3196af03bff8ba"
TRACKER_IDENTITY_TREE = "f7a639d7670b177531e48b13bc55ec9ee5769f3b"
PIPELINE_BLOB = "48327c9c74945f7489ed211a93fd5d82ae36f3d8"
def r129_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    return c.split("#### 4.1-R129 ", 1)[1].split("#### 4.1-R128 ", 1)[0] if "#### 4.1-R129 " in c else None
def sha(p): return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
class Snapshot(unittest.TestCase):
    def test_1_the_r128_and_r129_row_receipts_are_history_and_the_current_one_is_new(self):
        self.assertEqual(sha("tools/evidence/r128_row_receipt_historical.json"), R128_ROW_JSON); self.assertEqual(sha("tools/evidence/r129_row_receipt_historical.json"), R129_ROW_JSON); self.assertNotEqual(sha("tools/r57_row_receipts_13dec.json"), R129_ROW_JSON)
    def test_2_the_r129_tuple_is_separate_and_binds_the_preserved_receipts(self):
        r = r129_section(); self.assertIsNotNone(r, "the R129 sub-section must exist")
        for v in (R129_ROW_JSON, R129_CAND_JSON, "74e24504d5d572f5693624cbc5f78d960c1fd831", R128_ROW_JSON): self.assertIn(v, r, v)
    def test_3_the_r129_candidate_receipt_is_history_its_raw_files_are_still_the_pinned_ones(self):
        self.assertEqual(sha("tools/evidence/r129_candidate_receipt.json"), R129_CAND_JSON); c = json.loads((ROOT / "tools/evidence/r129_candidate_receipt.json").read_text())
        self.assertEqual(c["junit_sha256"], sha("tools/evidence/r129_candidate.junit.xml")); self.assertEqual(c["collect_sha256"], sha("tools/evidence/r129_candidate.collect.txt")); self.assertNotEqual(c["head"], "0" * 40)
    def test_6_pins_and_open_items(self):
        try: got = subprocess.run(["git", "rev-parse", "HEAD:tracker_identity", "HEAD:stage_a/tracker/pipeline.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
        except (OSError, subprocess.CalledProcessError): got = None
        if got is not None: self.assertEqual(got, [TRACKER_IDENTITY_TREE, PIPELINE_BLOB])
        r = r129_section(); self.assertIsNotNone(r)
        for k in ("04/13", "MR09", "TR-10", "NOT BUILT", "OPT_IN_SIX_V1"): self.assertIn(k, r, k)
if __name__ == "__main__": unittest.main()
