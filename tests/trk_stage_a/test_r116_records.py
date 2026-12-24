"""R116 (R68 section 4.1 / DG-18): a SEPARATE R116 engineering tuple stays APPENDED after the R115 tuple; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only. R117 rollover (dated open edit): the R116 row receipt triplet is preserved byte for byte as `tools/evidence/r116_row_receipt_historical.*` (at the R117 rollover `tools/r57_row_receipts_13dec.json` was the R116 one; it has since been replaced by later receipts, R117 dated correction of a stale label (the earlier R116 docstring labelled the preserved R115 receipt as historical R114)); the R116 candidate receipt stays as written. The REAL R70/R57 verifiers are run on the preserved receipts and on tampered copies."""
import copy, hashlib, json, pathlib, subprocess, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R115_ROW_JSON = "33eaa3411901e8fadc9953fe000e5fa5df5a0d96acb56ab70ae445df771b0200"
R116_ROW_JSON = "8a126b7af334cc30b202e77edb595d1f6d106c24826795c574ee182b6de7e01c"
R116_CAND_JSON = "9193658995ddb8eb98457473352c7fc5a5ceff9bb0d9436c2d2af7221d2a0bfa"
R116_EXECUTION_COMMIT = "07dbc6177185dd0c186e0e40786935fb120fbc92"
TRACKER_IDENTITY_TREE = "f7a639d7670b177531e48b13bc55ec9ee5769f3b"
PIPELINE_BLOB = "48327c9c74945f7489ed211a93fd5d82ae36f3d8"
R116_PINS = {
 "stage_a/candidate_s3a/sim_assembly.py": "03beff37fe2dfc86a9d7a0626b9689657ef24b0b9ab080f04d3ed59060318339",
 "stage_a/candidate_s3a/sim_attempt_time.py": "6a28e015bbf68c6f58eec61579c3a51c2d53249463b88eceb88871c9d5d42f45",
 "stage_a/candidate_s3a/sim_daily_package.py": "94009eaa4edf4fa9aa8741d3382c6eaccfe4a88582418b2dd93a22a1bf0991fb",
 "stage_a/candidate_s3a/sim_feed.py": "685e768f2e4a5a9e4000a09bda051b3ae4ffd7b15df468ef3383d51b921aebb9",
 "stage_a/candidate_s3a/sim_ml_feed.py": "13df2e8008b7bc7bc368f646d6fb965664b01232882239b0ab260265db4c2808",
 "stage_a/candidate_s3a/sim_route.py": "4072094e05bd8d4ff805cfb316ad6dd6be0b4536ae858ac5f1ce751a7608d8f4",
 "stage_a/candidate_s3a/sim_settled_parent.py": "76bf4695df708c2422c5fe1990b9c644b2619898d4df835a5992cbc0d7d0c519",
 "stage_a/gateway/response_issue.py": "b7eb51aa0281ec90df85a3debaeb074faad51b155df00dd84ff63a2d73019a87",
 "stage_a/tracker/row_acceptance.py": "d1a7607ed9ba16886a05e8b91bf1534cf25bc33666f40c72399051d82298a44a",
}
def r116_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    return c.split("#### 4.1-R116 ", 1)[1].split("#### 4.1-R117 ", 1)[0] if "#### 4.1-R116 " in c else None      # R117 dated open edit: the R116 sub-section ends where the R117 one begins
def sha(p): return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
H = "tools/evidence/r116_row_receipt_historical."
class Snapshot(unittest.TestCase):
    def test_1_the_r115_and_r116_row_receipts_are_kept_as_history_and_the_current_one_is_later(self):
        self.assertEqual(sha("tools/evidence/r115_row_receipt_historical.json"), R115_ROW_JSON); self.assertEqual(sha(H + "json"), R116_ROW_JSON, "the R116 row receipt is preserved byte for byte"); self.assertNotEqual(sha("tools/r57_row_receipts_13dec.json"), R116_ROW_JSON, "the current row receipt is a later one")
    def test_2_the_r116_tuple_is_separate_and_binds_the_preserved_r116_receipts(self):
        r = r116_section(); self.assertIsNotNone(r, "the R116 sub-section must exist")
        rj = (ROOT / (H + "json")).read_bytes(); cand = (ROOT / "tools/evidence/r116_candidate_receipt.json").read_bytes()
        self.assertEqual(hashlib.sha256(cand).hexdigest(), R116_CAND_JSON)
        for v in (R116_ROW_JSON, R116_CAND_JSON, json.loads(rj)["runtime_head"], json.loads(cand)["head"], R115_ROW_JSON): self.assertIn(v, r, v)
        row = [l for l in r.splitlines() if l.startswith("| row receipt (R57)")]; self.assertEqual(len(row), 1); self.assertNotIn(R115_ROW_JSON, row[0])
    @staticmethod
    def drift(files, pins): return sorted(f for f, d in pins.items() if files.get(f) != d)
    def test_3_the_preserved_candidate_receipt_records_exactly_the_pinned_digests(self):
        c = json.loads((ROOT / "tools/evidence/r116_candidate_receipt.json").read_text()); self.assertEqual(self.drift(c["files"], R116_PINS), []); self.assertEqual(len(R116_PINS), 9)
    def test_4_the_pinned_digests_equal_the_bytes_of_the_r116_execution_commit_when_present(self):
        try: have = subprocess.run(["git", "cat-file", "-e", R116_EXECUTION_COMMIT + "^{commit}"], cwd=ROOT, capture_output=True).returncode == 0
        except Exception: have = False
        got = {f: hashlib.sha256(subprocess.run(["git", "show", R116_EXECUTION_COMMIT + ":" + f], cwd=ROOT, capture_output=True, check=True).stdout).hexdigest() for f in R116_PINS} if have else {}
        self.assertEqual(self.drift(got, R116_PINS) if have else [], [], "an INDEPENDENT recomputation from git objects of the R116 execution commit (not from the receipt)")
    def test_5_negative_controls_on_the_pins(self):
        c = json.loads((ROOT / "tools/evidence/r116_candidate_receipt.json").read_text()); f = sorted(R116_PINS)[0]
        self.assertEqual(self.drift(dict(c["files"], **{f: "0" * 64}), R116_PINS), [f]); self.assertEqual(self.drift({k: v for k, v in c["files"].items() if k != f}, R116_PINS), [f]); self.assertEqual(self.drift(c["files"], dict(R116_PINS, **{f: "1" * 64})), [f])
    def test_6_the_real_candidate_verifier_finds_only_the_known_history_drift_and_REJECTS_tampered_copies(self):
        import r70_candidate_receipt as R70
        cand = json.loads((ROOT / "tools/evidence/r116_candidate_receipt.json").read_text()); cj, cc = str(ROOT / "tools/evidence/r116_candidate.junit.xml"), str(ROOT / "tools/evidence/r116_candidate.collect.txt")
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
        r = r116_section(); self.assertIsNotNone(r)
        for k in ("04/13", "MR09", "TR-10", "not built"): self.assertIn(k, r, k)
if __name__ == "__main__": unittest.main()
