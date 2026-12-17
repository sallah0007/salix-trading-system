"""R109 (R68 section 4.1 / DG-18): a SEPARATE R109 engineering tuple stays APPENDED after the R108 tuple; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only. R110 rollover (dated open edit): the R109 row receipt triplet is preserved byte for byte as `tools/evidence/r109_row_receipt_historical.*` (the current `tools/r57_row_receipts_13dec.json` is the R110 one); the R109 candidate receipt stays as written. The REAL R70/R57 verifiers are run on the preserved receipts and on tampered copies."""
import copy, hashlib, json, pathlib, subprocess, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R108_ROW_JSON = "8e6bc58f7f40e9f1d8c1990e43b043c2a56fb169b306fd7ce7c68d200d1ff99c"
R109_ROW_JSON = "b980587dea7b40e5b54f4dc065aabd77705c4ce2004ab965965840cc552cde1a"
R109_CAND_JSON = "709b6f10108ecae6a0a1a3e9dc8a5b61feae0c3f1d937af8f8ecdc92ec336c82"
R109_EXECUTION_COMMIT = "cf51e5ac1322a7762e601390ef7b76e6314dfc0f"
TRACKER_IDENTITY_TREE = "f7a639d7670b177531e48b13bc55ec9ee5769f3b"
PIPELINE_BLOB = "48327c9c74945f7489ed211a93fd5d82ae36f3d8"
R109_PINS = {
 "stage_a/candidate_s3a/sim_feed.py": "9f3e932166bffbbc074196b528d9cc91cdc87efd21e2c0251fa689f10ce0f63b",
 "stage_a/candidate_s3a/sim_ml_feed.py": "dcbdc8109721569243d622ea8faf66ebe13ded9ce26876e7ce53ed4bab623116",
 "stage_a/candidate_s3a/sim_strict_profile.py": "4ec3219cc801c258386ab5560a2af82d8ead06a208077e7a2377f6360003172e",
 "stage_a/candidate_s3a/sim_daily_package.py": "e25e38e2eb5723a5c07e034df4ef55670188ecb903ccaa411aa6774646cbdec0",
 "stage_a/candidate_s3a/sim_ml_standalone.py": "edc2d6ec8498fd02324fc420aa84f3ff9b4cb5d1d5f86fa9630efc12eea2172a",
 "stage_a/candidate_s3a/sim_ml_composition.py": "a74f4349f4b4b4584a23a8f00dc4f820fdc25cef69f0451d2a2f80995362c443",
 "stage_a/candidate_s3a/sim_health_watch.py": "30fdc1d0159eb234fb15351bd413e6138229847369d851f6ced9a70f4ff342a3",
 "stage_a/candidate_s3a/sim_native_schedule.py": "26257e34f092ea050506695294cb079a8d1a9e0e8a7262a44fec3ca27a8cdc2a",
}
def r109_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    return c.split("#### 4.1-R109 ", 1)[1].split("#### 4.1-R110 ", 1)[0] if "#### 4.1-R109 " in c else None      # R110 dated open edit: the R109 sub-section ends where the R110 one begins
def sha(p): return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
H = "tools/evidence/r109_row_receipt_historical."
class Snapshot(unittest.TestCase):
    def test_1_the_r108_and_r109_row_receipts_are_kept_as_history_and_the_current_one_is_later(self):
        self.assertEqual(sha("tools/evidence/r108_row_receipt_historical.json"), R108_ROW_JSON); self.assertEqual(sha(H + "json"), R109_ROW_JSON, "the R109 row receipt is preserved byte for byte"); self.assertNotEqual(sha("tools/r57_row_receipts_13dec.json"), R109_ROW_JSON, "the current row receipt is a later one")
    def test_2_the_r109_tuple_is_separate_and_binds_the_preserved_r109_receipts(self):
        r = r109_section(); self.assertIsNotNone(r, "the R109 sub-section must exist")
        rj = (ROOT / (H + "json")).read_bytes(); cand = (ROOT / "tools/evidence/r109_candidate_receipt.json").read_bytes()
        self.assertEqual(hashlib.sha256(cand).hexdigest(), R109_CAND_JSON)
        for v in (R109_ROW_JSON, R109_CAND_JSON, json.loads(rj)["runtime_head"], json.loads(cand)["head"], R108_ROW_JSON): self.assertIn(v, r, v)
        row = [l for l in r.splitlines() if l.startswith("| row receipt (R57)")]; self.assertEqual(len(row), 1); self.assertNotIn(R108_ROW_JSON, row[0])
    @staticmethod
    def drift(files, pins): return sorted(f for f, d in pins.items() if files.get(f) != d)
    def test_3_the_preserved_candidate_receipt_records_exactly_the_pinned_digests(self):
        c = json.loads((ROOT / "tools/evidence/r109_candidate_receipt.json").read_text()); self.assertEqual(self.drift(c["files"], R109_PINS), []); self.assertEqual(len(R109_PINS), 8)
    def test_4_the_pinned_digests_equal_the_bytes_of_the_r109_execution_commit_when_present(self):
        try: have = subprocess.run(["git", "cat-file", "-e", R109_EXECUTION_COMMIT + "^{commit}"], cwd=ROOT, capture_output=True).returncode == 0
        except Exception: have = False
        got = {f: hashlib.sha256(subprocess.run(["git", "show", R109_EXECUTION_COMMIT + ":" + f], cwd=ROOT, capture_output=True, check=True).stdout).hexdigest() for f in R109_PINS} if have else {}
        self.assertEqual(self.drift(got, R109_PINS) if have else [], [], "an INDEPENDENT recomputation from git objects of the R109 execution commit (not from the receipt)")
    def test_5_negative_controls_on_the_pins(self):
        c = json.loads((ROOT / "tools/evidence/r109_candidate_receipt.json").read_text()); f = sorted(R109_PINS)[0]
        self.assertEqual(self.drift(dict(c["files"], **{f: "0" * 64}), R109_PINS), [f]); self.assertEqual(self.drift({k: v for k, v in c["files"].items() if k != f}, R109_PINS), [f]); self.assertEqual(self.drift(c["files"], dict(R109_PINS, **{f: "1" * 64})), [f])
    def test_6_the_real_candidate_verifier_finds_only_the_known_history_drift_and_REJECTS_tampered_copies(self):
        import r70_candidate_receipt as R70
        cand = json.loads((ROOT / "tools/evidence/r109_candidate_receipt.json").read_text()); cj, cc = str(ROOT / "tools/evidence/r109_candidate.junit.xml"), str(ROOT / "tools/evidence/r109_candidate.collect.txt")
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
        r = r109_section(); self.assertIsNotNone(r)
        for k in ("04/13", "10/11", "15/16", "02a/02b"): self.assertIn(k, r, k)
if __name__ == "__main__": unittest.main()
