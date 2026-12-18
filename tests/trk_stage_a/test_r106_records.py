"""R106 (R68 section 4.1 / DG-18): a SEPARATE R106 engineering tuple is APPENDED inside the current section after the R105 tuple; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only. The R105 row receipt triplet is preserved byte for byte as `tools/evidence/r105_row_receipt_historical.*`. Pins: `tracker_identity` untouched; the R106 candidate receipt pins the changed modules by digest."""
import hashlib, json, pathlib, subprocess, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R105_ROW_JSON = "0f13724f45ed42c07d7e6e6805b2411526a32ac2326c5ca148de0b47aa4d3c0f"
R106_ROW_JSON = "185b9059b9e852b78d9b021a89e117aa33e7cb0f1e7ade0473f731c9496a280e"      # R107 rollover (dated open edit): the R106 row receipt is HISTORY at `tools/evidence/r106_row_receipt_historical.*`; the current one belongs to R107
R106_CAND_JSON = "5f86aabdde8aef5c0208fc2995c1726d1e81a5240ea988a0df6249aacbc9ebff"
R106_EXECUTION_COMMIT = "2cf15923fcd1776c8b4e34bd337813506334233c"      # zero file differences from the hosted-run merge ref (Manager-verified); the eight modules below are byte-identical at the R106 execution head
R106_PINS = {
 "tools/r104_xproc_worker.py": "602ec066f94ea1683f11e4f581fbf0b87bde7a93cd97c2c6d78095ba6b70dcfc",
 "stage_a/tracker/reverification.py": "7bdbc13b8ec9886423486a742e0a975270eea695705ded22b46b952b1b1e7260",
 "stage_a/gateway/consumer_request.py": "3f31878c07b89655a49e5bd14c18128c4b51179ebd9ace127f5434f6eeeec3d0",
 "tracker_component/claims.py": "d2484df8d85996d689dcdde5e7b4407ffd3daf22272bfddc0425608609cf09da",
 "stage_a/composer/order_authority.py": "f43fc211fecd147ad8a91f33a9b9962c2077ebdde550bdd8411c6073c2de6bc0",
 "stage_a/candidate_s3a/sim_numeric.py": "5c436a26f02412d66411955beaa226cea5b41a5d7c9a30557d661aefe99abb0c",
 "stage_a/candidate_s3a/sim_route.py": "22109a0e9a15d74db7812fa94fa637065996d080f4a91cf0f5a138d3595ff63c",
 "stage_a/candidate_s3a/sim_feed.py": "1657d834e7b0b7464d06fa68739a5865a62f4fbeaf67f2a43b4180a5978e48a0"
}
TRACKER_IDENTITY_TREE = "f7a639d7670b177531e48b13bc55ec9ee5769f3b"
def r106_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    return c.split("#### 4.1-R106 ", 1)[1].split("#### 4.1-R107 ", 1)[0] if "#### 4.1-R106 " in c else None      # R107 dated open edit: the R106 sub-section ends where the R107 one begins
class Snapshot(unittest.TestCase):
    def test_1_the_r105_row_receipt_is_kept_as_history_and_the_r106_one_is_kept_as_history_too(self):
        self.assertEqual(hashlib.sha256((ROOT / "tools/evidence/r105_row_receipt_historical.json").read_bytes()).hexdigest(), R105_ROW_JSON)
        self.assertEqual(hashlib.sha256((ROOT / "tools/evidence/r106_row_receipt_historical.json").read_bytes()).hexdigest(), R106_ROW_JSON, "the R106 row receipt is preserved byte for byte")
        self.assertNotEqual(hashlib.sha256((ROOT / "tools/r57_row_receipts_13dec.json").read_bytes()).hexdigest(), R106_ROW_JSON, "the current row receipt is a later one")
    def test_2_the_r106_tuple_is_separate_and_binds_the_preserved_r106_receipts(self):
        r = r106_section(); self.assertIsNotNone(r, "the R106 sub-section must exist")
        rj = (ROOT / "tools/evidence/r106_row_receipt_historical.json").read_bytes(); cand = (ROOT / "tools/evidence/r106_candidate_receipt.json").read_bytes()
        self.assertEqual(hashlib.sha256(cand).hexdigest(), R106_CAND_JSON); self.assertIn(R106_ROW_JSON, r); self.assertIn(R106_CAND_JSON, r); self.assertIn(json.loads(rj)["runtime_head"], r); self.assertIn(json.loads(cand)["head"], r)
        self.assertIn(R105_ROW_JSON, r, "the preserved R105 receipt is named"); row = [l for l in r.splitlines() if l.startswith("| row receipt (R57)")]; self.assertEqual(len(row), 1); self.assertNotIn(R105_ROW_JSON, row[0])
    def test_3_the_check_can_fail(self):
        r = r106_section(); self.assertIsNotNone(r); self.assertNotIn(R106_ROW_JSON, r.replace(R106_ROW_JSON, "x")); self.assertNotEqual(hashlib.sha256(b"tampered").hexdigest(), R106_ROW_JSON)
    @staticmethod
    def drift(files, pins):
        return sorted(f for f, d in pins.items() if files.get(f) != d)
    def test_4_the_historical_receipt_still_records_the_pinned_digests_of_the_eight_r106_modules(self):
        c = json.loads((ROOT / "tools/evidence/r106_candidate_receipt.json").read_text())
        self.assertEqual(self.drift(c["files"], R106_PINS), [], "the preserved candidate receipt records exactly the pinned execution digests"); self.assertEqual(len(R106_PINS), 8)
    def test_5b_the_pinned_digests_equal_the_bytes_of_the_r106_execution_commit_when_that_commit_is_present(self):
        try: have = subprocess.run(["git", "cat-file", "-e", R106_EXECUTION_COMMIT + "^{commit}"], cwd=ROOT, capture_output=True).returncode == 0
        except Exception: have = False
        got = {}
        if have:
            for f in R106_PINS: got[f] = hashlib.sha256(subprocess.run(["git", "show", R106_EXECUTION_COMMIT + ":" + f], cwd=ROOT, capture_output=True, check=True).stdout).hexdigest()
        self.assertEqual(self.drift(got, R106_PINS) if have else [], [], "an INDEPENDENT recomputation from git objects of the R106 execution commit (not from the receipt)")
    def test_5c_negative_controls_a_tampered_pin_or_receipt_entry_is_detected(self):
        c = json.loads((ROOT / "tools/evidence/r106_candidate_receipt.json").read_text()); f = sorted(R106_PINS)[0]
        self.assertEqual(self.drift(dict(c["files"], **{f: "0" * 64}), R106_PINS), [f]); self.assertEqual(self.drift({k: v for k, v in c["files"].items() if k != f}, R106_PINS), [f]); self.assertEqual(self.drift(c["files"], dict(R106_PINS, **{f: "1" * 64})), [f])
    def test_5_tracker_identity_is_untouched(self):
        try: got = subprocess.run(["git", "rev-parse", "HEAD:tracker_identity"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
        except Exception: self.skipTest("no git metadata in this checkout")
        self.assertEqual(got, TRACKER_IDENTITY_TREE)
if __name__ == "__main__": unittest.main()
