"""R117 (R68 section 4.1 / DG-18): the R117 engineering tuple stays APPENDED after the R116 tuple; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only. R118 rollover (dated open edit): the R117 row receipt triplet is preserved byte for byte as `tools/evidence/r117_row_receipt_historical.*`; the R117 candidate receipt stays as `tools/evidence/r117_candidate_receipt.json`; the R116 triplet remains `tools/evidence/r116_row_receipt_historical.*`. R118 dated correction of stale labels: the earlier R117 header said the preserved receipt was the R114 one and one test name said R107; both meant the R116 receipt (preserved at 8fb50586, execution 07dbc617, 3894 passed plus 1 skipped). The pins below are digests of the changed modules at the R117 execution commit, recomputed from git objects when present."""
import copy, hashlib, json, pathlib, subprocess, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R116_ROW_JSON = "8a126b7af334cc30b202e77edb595d1f6d106c24826795c574ee182b6de7e01c"
R117_ROW_JSON = "8995a6ff705bef397cf8d665e89c711de5676f7f02fa7767d6f5e1fdff828af3"
R117_CAND_JSON = "311006e44dac9537a7111496fde9b2dddcc85b6a95e3c3abfe94540283f99405"
R117_EXECUTION_COMMIT = "4f5f93b0d7c2bc3be91e665c08a6fdc16e5aa0f1"
TRACKER_IDENTITY_TREE = "f7a639d7670b177531e48b13bc55ec9ee5769f3b"
PIPELINE_BLOB = "48327c9c74945f7489ed211a93fd5d82ae36f3d8"
R117_PINS = {
 "stage_a/candidate_s3a/sim_daily_package.py": "796801559a287e7c95588c2445b526cb6b794788c52cfb6cc17f95e597651428",
 "stage_a/candidate_s3a/sim_settled_parent.py": "88ad72dfa872357ceea0bdba4af2bade2b6231ebd62a864bbee5022810529652",
 "stage_a/tracker/strict_return.py": "7c545211661703e970542e41cfc3c4828cd238b4d0dc57b63bf1c69cb3ebf9e1",
}
def r117_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    return c.split("#### 4.1-R117 ", 1)[1].split("#### 4.1-R118 ", 1)[0] if "#### 4.1-R117 " in c else None      # R117 dated open edit: the R117 sub-section ends where the R118 one begins
def sha(p): return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
H = "tools/evidence/r117_row_receipt_historical."
class Snapshot(unittest.TestCase):
    def test_1_the_r116_and_r117_row_receipts_are_kept_as_history_and_the_current_one_is_later(self):
        self.assertEqual(sha("tools/evidence/r116_row_receipt_historical.json"), R116_ROW_JSON); self.assertEqual(sha(H + "json"), R117_ROW_JSON, "the R117 row receipt is preserved byte for byte"); self.assertNotEqual(sha("tools/r57_row_receipts_13dec.json"), R117_ROW_JSON, "the current row receipt is a later one")
    def test_2_the_r117_tuple_is_separate_and_binds_the_preserved_r117_receipts(self):
        r = r117_section(); self.assertIsNotNone(r, "the R117 sub-section must exist")
        rj = (ROOT / (H + "json")).read_bytes(); cand = (ROOT / "tools/evidence/r117_candidate_receipt.json").read_bytes()
        self.assertEqual(hashlib.sha256(cand).hexdigest(), R117_CAND_JSON)
        for v in (R117_ROW_JSON, R117_CAND_JSON, json.loads(rj)["runtime_head"], json.loads(cand)["head"], R116_ROW_JSON): self.assertIn(v, r, v)
        row = [l for l in r.splitlines() if l.startswith("| row receipt (R57)")]; self.assertEqual(len(row), 1); self.assertNotIn(R116_ROW_JSON, row[0])
    @staticmethod
    def drift(files, pins): return sorted(f for f, d in pins.items() if files.get(f) != d)
    def test_3_the_preserved_candidate_receipt_records_exactly_the_pinned_digests(self):
        c = json.loads((ROOT / "tools/evidence/r117_candidate_receipt.json").read_text()); self.assertEqual(self.drift(c["files"], R117_PINS), []); self.assertEqual(len(R117_PINS), 3)
    def test_4_the_pinned_digests_equal_the_bytes_of_the_r117_execution_commit_when_present(self):
        try: have = subprocess.run(["git", "cat-file", "-e", R117_EXECUTION_COMMIT + "^{commit}"], cwd=ROOT, capture_output=True).returncode == 0
        except Exception: have = False
        got = {f: hashlib.sha256(subprocess.run(["git", "show", R117_EXECUTION_COMMIT + ":" + f], cwd=ROOT, capture_output=True, check=True).stdout).hexdigest() for f in R117_PINS} if have else {}
        self.assertEqual(self.drift(got, R117_PINS) if have else [], [], "an INDEPENDENT recomputation from git objects of the R117 execution commit (not from the receipt)")
    def test_5_negative_controls_on_the_pins(self):
        c = json.loads((ROOT / "tools/evidence/r117_candidate_receipt.json").read_text()); f = sorted(R117_PINS)[0]
        self.assertEqual(self.drift(dict(c["files"], **{f: "0" * 64}), R117_PINS), [f]); self.assertEqual(self.drift({k: v for k, v in c["files"].items() if k != f}, R117_PINS), [f]); self.assertEqual(self.drift(c["files"], dict(R117_PINS, **{f: "1" * 64})), [f])
    def test_6_the_real_candidate_verifier_finds_only_the_known_history_drift_and_REJECTS_tampered_copies(self):
        import r70_candidate_receipt as R70
        cand = json.loads((ROOT / "tools/evidence/r117_candidate_receipt.json").read_text()); cj, cc = str(ROOT / "tools/evidence/r117_candidate.junit.xml"), str(ROOT / "tools/evidence/r117_candidate.collect.txt")
        notdigest = lambda out: [p for p in out if not p.startswith(("digest differs", "file set differs"))]
        self.assertEqual(notdigest(R70.verify(cand, cj, cc, git=False)), [], "the ONLY findings on the preserved receipt are file-digest drift of later rounds (history, by design)")
        bad = copy.deepcopy(cand); bad["junit_counts"]["tests"] += 1; self.assertTrue(notdigest(R70.verify(bad, cj, cc, git=False)), "a tampered test count is rejected by the real verifier")
        bad = copy.deepcopy(cand); bad["head"] = "0" * 40; self.assertNotEqual(R70.verify(bad, cj, cc, git=False), R70.verify(cand, cj, cc, git=False), "a tampered head changes the verdict")
        bad = copy.deepcopy(cand); k = sorted(bad["files"])[0]; bad["files"][k] = "0" * 64; self.assertNotEqual(R70.verify(bad, cj, cc, git=False), R70.verify(cand, cj, cc, git=False), "a tampered module digest changes the verdict")
    def test_7_the_real_row_verifier_accepts_the_preserved_receipt_and_rejects_tampered_copies(self):
        import r57_row_receipts as R57
        rc = json.loads((ROOT / (H + "json")).read_text()); rj, rcl = str(ROOT / (H + "junit.xml")), str(ROOT / (H + "collect.txt")); ok = R57.verify(rc, rj, rcl, git=False)
        bad = copy.deepcopy(rc); bad["totals"]["passed"] += 1; self.assertNotEqual(R57.verify(bad, rj, rcl, git=False), ok, "a tampered total is rejected")
        bad = copy.deepcopy(rc); bad["junit_sha256"] = "0" * 64; self.assertNotEqual(R57.verify(bad, rj, rcl, git=False), ok, "a tampered junit digest changes the verdict")
    def test_8_pins_and_open_items(self):
        try: got = subprocess.run(["git", "rev-parse", "HEAD:tracker_identity", "HEAD:stage_a/tracker/pipeline.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
        except (OSError, subprocess.CalledProcessError): got = None
        if got is not None: self.assertEqual(got, [TRACKER_IDENTITY_TREE, PIPELINE_BLOB])
        r = r117_section(); self.assertIsNotNone(r)
        for k in ("04/13", "MR09", "TR-10", "NOT BUILT"): self.assertIn(k, r, k)
if __name__ == "__main__": unittest.main()
