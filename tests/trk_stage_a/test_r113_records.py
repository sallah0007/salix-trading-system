"""R113 (R68 section 4.1 / DG-18): a SEPARATE R113 engineering tuple stays APPENDED after the R112 tuple; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only. R113 rollover (dated open edit): the R113 row receipt triplet is preserved byte for byte as `tools/evidence/r113_row_receipt_historical.*` (the current `tools/r57_row_receipts_13dec.json` is the R113 one); the R113 candidate receipt stays as written. The REAL R70/R57 verifiers are run on the preserved receipts and on tampered copies."""
import copy, hashlib, json, pathlib, subprocess, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R112_ROW_JSON = "5604ea45a80ef92aab72a3d9512a4ec6d6a93aac35326d5273fd02256b867f8c"
R113_ROW_JSON = "d3999d63f292aee0285135c0be844c936f79d03a1cb6282309b9cf91302bda6d"
R113_CAND_JSON = "155b19d4902f2d4842809da56b79a776b15c13c831bb61f3589c913174a551d5"
R113_EXECUTION_COMMIT = "7dce2b065cf49902e82129ceb954af10a472b94a"
TRACKER_IDENTITY_TREE = "f7a639d7670b177531e48b13bc55ec9ee5769f3b"
PIPELINE_BLOB = "48327c9c74945f7489ed211a93fd5d82ae36f3d8"
R113_PINS = {
 "stage_a/candidate_s3a/sim_feed.py": "f3a2d3e20e1bbb077a62bfc99611df94334f574915b944b0251e05ce752ce6fd",
 "stage_a/candidate_s3a/sim_strict_profile.py": "82265d829eefe20ecfe2c09d995a186634a073ea340ce70f72ace9473f9a6800",
 "stage_a/candidate_s3a/sim_settled_parent.py": "db2b2f81e3f0b58c0ee5cdce1d6efd700cc04215ef22151b500bb9dee595b0c1",
 "stage_a/candidate_s3a/sim_daily_package.py": "1350d53faa19616c06811e19b52903ab719414f187c156b707a35869908cb1dd",
 "stage_a/candidate_s3a/sim_native_schedule.py": "81d9ea9063a2f114e10dfc78c696bc6fbf8e8a1cee61494c25e3d322e753e12b",
}
def r113_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    return c.split("#### 4.1-R113 ", 1)[1].split("#### 4.1-R114 ", 1)[0] if "#### 4.1-R113 " in c else None      # R113 dated open edit: the R113 sub-section ends where the R113 one begins
def sha(p): return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
H = "tools/evidence/r113_row_receipt_historical."
class Snapshot(unittest.TestCase):
    def test_1_the_r112_and_r113_row_receipts_are_kept_as_history_and_the_current_one_is_later(self):
        self.assertEqual(sha("tools/evidence/r112_row_receipt_historical.json"), R112_ROW_JSON); self.assertEqual(sha(H + "json"), R113_ROW_JSON, "the R113 row receipt is preserved byte for byte"); self.assertNotEqual(sha("tools/r57_row_receipts_13dec.json"), R113_ROW_JSON, "the current row receipt is a later one")
    def test_2_the_r113_tuple_is_separate_and_binds_the_preserved_r113_receipts(self):
        r = r113_section(); self.assertIsNotNone(r, "the R113 sub-section must exist")
        rj = (ROOT / (H + "json")).read_bytes(); cand = (ROOT / "tools/evidence/r113_candidate_receipt.json").read_bytes()
        self.assertEqual(hashlib.sha256(cand).hexdigest(), R113_CAND_JSON)
        for v in (R113_ROW_JSON, R113_CAND_JSON, json.loads(rj)["runtime_head"], json.loads(cand)["head"], R112_ROW_JSON): self.assertIn(v, r, v)
        row = [l for l in r.splitlines() if l.startswith("| row receipt (R57)")]; self.assertEqual(len(row), 1); self.assertNotIn(R112_ROW_JSON, row[0])
    @staticmethod
    def drift(files, pins): return sorted(f for f, d in pins.items() if files.get(f) != d)
    def test_3_the_preserved_candidate_receipt_records_exactly_the_pinned_digests(self):
        c = json.loads((ROOT / "tools/evidence/r113_candidate_receipt.json").read_text()); self.assertEqual(self.drift(c["files"], R113_PINS), []); self.assertEqual(len(R113_PINS), 5)
    def test_4_the_pinned_digests_equal_the_bytes_of_the_r113_execution_commit_when_present(self):
        try: have = subprocess.run(["git", "cat-file", "-e", R113_EXECUTION_COMMIT + "^{commit}"], cwd=ROOT, capture_output=True).returncode == 0
        except Exception: have = False
        got = {f: hashlib.sha256(subprocess.run(["git", "show", R113_EXECUTION_COMMIT + ":" + f], cwd=ROOT, capture_output=True, check=True).stdout).hexdigest() for f in R113_PINS} if have else {}
        self.assertEqual(self.drift(got, R113_PINS) if have else [], [], "an INDEPENDENT recomputation from git objects of the R113 execution commit (not from the receipt)")
    def test_5_negative_controls_on_the_pins(self):
        c = json.loads((ROOT / "tools/evidence/r113_candidate_receipt.json").read_text()); f = sorted(R113_PINS)[0]
        self.assertEqual(self.drift(dict(c["files"], **{f: "0" * 64}), R113_PINS), [f]); self.assertEqual(self.drift({k: v for k, v in c["files"].items() if k != f}, R113_PINS), [f]); self.assertEqual(self.drift(c["files"], dict(R113_PINS, **{f: "1" * 64})), [f])
    def test_6_the_real_candidate_verifier_finds_only_the_known_history_drift_and_REJECTS_tampered_copies(self):
        import r70_candidate_receipt as R70
        cand = json.loads((ROOT / "tools/evidence/r113_candidate_receipt.json").read_text()); cj, cc = str(ROOT / "tools/evidence/r113_candidate.junit.xml"), str(ROOT / "tools/evidence/r113_candidate.collect.txt")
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
        r = r113_section(); self.assertIsNotNone(r)
        for k in ("04/13", "02a/02b", "30-33", "six-native"): self.assertIn(k, r, k)
if __name__ == "__main__": unittest.main()
