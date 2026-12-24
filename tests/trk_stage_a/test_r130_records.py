"""R130 (ROLLED to history form in R131: the digest-versus-current and verifier-against-current tests are dropped because R131 changes those modules and receipts by design; the R130 row receipt is preserved as `tools/evidence/r130_row_receipt_historical.*`, the R130 candidate receipt stays as written) (R68 section 4.1 / DG-18): a SEPARATE R130 engineering tuple was APPENDED; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only."""
import hashlib, json, pathlib, subprocess, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R129_ROW_JSON = "57a9dc5858f0518b32d65c2d078eb886a1cbd3589dbdc35860fcf61bd76a93cf"
R130_ROW_JSON = "80f170c555b923623e4aa44d7f3a1aef86a9607fc0d36dd96fcfed6305a426e7"
R130_CAND_JSON = "274c7484171691f423b835a858c48844fd426551bcad39c83c555aa4ef11daab"
TRACKER_IDENTITY_TREE = "f7a639d7670b177531e48b13bc55ec9ee5769f3b"
PIPELINE_BLOB = "48327c9c74945f7489ed211a93fd5d82ae36f3d8"
def r130_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    return c.split("#### 4.1-R130 ", 1)[1].split("#### 4.1-R129 ", 1)[0] if "#### 4.1-R130 " in c else None
def sha(p): return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
class Snapshot(unittest.TestCase):
    def test_1_the_r129_and_r130_row_receipts_are_history_and_the_current_one_is_new(self):
        self.assertEqual(sha("tools/evidence/r129_row_receipt_historical.json"), R129_ROW_JSON); self.assertEqual(sha("tools/evidence/r130_row_receipt_historical.json"), R130_ROW_JSON); self.assertNotEqual(sha("tools/r57_row_receipts_13dec.json"), R130_ROW_JSON)
    def test_2_the_r130_tuple_is_separate_and_binds_the_preserved_receipts(self):
        r = r130_section(); self.assertIsNotNone(r, "the R130 sub-section must exist")
        for v in (R130_ROW_JSON, R130_CAND_JSON, "224d216a5a3f3b5693eb11ae37d231e3d4da73c3", R129_ROW_JSON): self.assertIn(v, r, v)
    def test_3_the_r130_candidate_receipt_is_history_its_raw_files_are_still_the_pinned_ones(self):
        self.assertEqual(sha("tools/evidence/r130_candidate_receipt.json"), R130_CAND_JSON); c = json.loads((ROOT / "tools/evidence/r130_candidate_receipt.json").read_text())
        self.assertEqual(c["junit_sha256"], sha("tools/evidence/r130_candidate.junit.xml")); self.assertEqual(c["collect_sha256"], sha("tools/evidence/r130_candidate.collect.txt")); self.assertNotEqual(c["head"], "0" * 40)
    def test_6_pins_and_open_items(self):
        try: got = subprocess.run(["git", "rev-parse", "HEAD:tracker_identity", "HEAD:stage_a/tracker/pipeline.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
        except (OSError, subprocess.CalledProcessError): got = None
        if got is not None: self.assertEqual(got, [TRACKER_IDENTITY_TREE, PIPELINE_BLOB])
        r = r130_section(); self.assertIsNotNone(r)
        for k in ("04/13", "MR09", "TR-10", "NOT BUILT", "OPT_IN_SIX_V1"): self.assertIn(k, r, k)
if __name__ == "__main__": unittest.main()
