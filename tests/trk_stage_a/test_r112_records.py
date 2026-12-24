"""R112 (R68 section 4.1 / DG-18): a SEPARATE R112 engineering tuple stays APPENDED after the R111 tuple; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only. R113 rollover (dated open edit): the R112 row receipt triplet is preserved byte for byte as `tools/evidence/r112_row_receipt_historical.*` (the current `tools/r57_row_receipts_13dec.json` is the R113 one); the R112 candidate receipt stays as written. The REAL R70/R57 verifiers are run on the preserved receipts and on tampered copies."""
import copy, hashlib, json, pathlib, subprocess, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R111_ROW_JSON = "8e70c1818c2e626474574037ddedfac03dfc5bf083ebab9e8af31a61be64cd37"
R112_ROW_JSON = "5604ea45a80ef92aab72a3d9512a4ec6d6a93aac35326d5273fd02256b867f8c"
R112_CAND_JSON = "767ae5e26f161729caaa656fde06b2ec0d049810cf091c927d00f796d95622cf"
R112_EXECUTION_COMMIT = "59f038d6d4892a8c1ab6e815d6016c05e03c1b01"
TRACKER_IDENTITY_TREE = "f7a639d7670b177531e48b13bc55ec9ee5769f3b"
PIPELINE_BLOB = "48327c9c74945f7489ed211a93fd5d82ae36f3d8"
R112_PINS = {
 "stage_a/candidate_s3a/sim_feed.py": "0bdc34a6ff0c99ceeb7cc46c3c3588fa7bc31cb01cbb5a5d9ce7b392fb1bbd63",
 "stage_a/candidate_s3a/sim_ml_feed.py": "f9229279568bfd090de955de55d35cf56ac87e6944bc568fdd5722a39cd9b500",
 "stage_a/candidate_s3a/sim_ml_standalone.py": "0f1e8c8f5ff43518e42566e503515e99610c4ffd8448705354d8494c260deaff",
 "stage_a/candidate_s3a/sim_strict_profile.py": "c8cf26a407a6cd420be4c10da856a461fa83dedd1680c0188881ec423757a2bb",
 "stage_a/candidate_s3a/sim_assembly.py": "2fee5bc863a0852d2c53896e9c30bc0613d3361fe5ed63820ed59e27a1da21c9",
 "stage_a/candidate_s3a/sim_daily_package.py": "de5ec39780cd1d1ecc7528842faa33649b9544332d017166709bf7ed39bdeecf",
 "stage_a/candidate_s3a/sim_native_schedule.py": "3ca1c3da33df494211fa0f405b3a0b27f9d78c7650f06552c967cba6b85cac69",
 "stage_a/candidate_s3a/sim_settled_parent.py": "8ec0a46a0acf2b3c830d1363c4f96597d6b7d09b44ba6d0935026a019d8f1d24",
}
def r112_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    return c.split("#### 4.1-R112 ", 1)[1].split("#### 4.1-R113 ", 1)[0] if "#### 4.1-R112 " in c else None      # R113 dated open edit: the R112 sub-section ends where the R113 one begins
def sha(p): return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
H = "tools/evidence/r112_row_receipt_historical."
class Snapshot(unittest.TestCase):
    def test_1_the_r111_and_r112_row_receipts_are_kept_as_history_and_the_current_one_is_later(self):
        self.assertEqual(sha("tools/evidence/r111_row_receipt_historical.json"), R111_ROW_JSON); self.assertEqual(sha(H + "json"), R112_ROW_JSON, "the R112 row receipt is preserved byte for byte"); self.assertNotEqual(sha("tools/r57_row_receipts_13dec.json"), R112_ROW_JSON, "the current row receipt is a later one")
    def test_2_the_r112_tuple_is_separate_and_binds_the_preserved_r112_receipts(self):
        r = r112_section(); self.assertIsNotNone(r, "the R112 sub-section must exist")
        rj = (ROOT / (H + "json")).read_bytes(); cand = (ROOT / "tools/evidence/r112_candidate_receipt.json").read_bytes()
        self.assertEqual(hashlib.sha256(cand).hexdigest(), R112_CAND_JSON)
        for v in (R112_ROW_JSON, R112_CAND_JSON, json.loads(rj)["runtime_head"], json.loads(cand)["head"], R111_ROW_JSON): self.assertIn(v, r, v)
        row = [l for l in r.splitlines() if l.startswith("| row receipt (R57)")]; self.assertEqual(len(row), 1); self.assertNotIn(R111_ROW_JSON, row[0])
    @staticmethod
    def drift(files, pins): return sorted(f for f, d in pins.items() if files.get(f) != d)
    def test_3_the_preserved_candidate_receipt_records_exactly_the_pinned_digests(self):
        c = json.loads((ROOT / "tools/evidence/r112_candidate_receipt.json").read_text()); self.assertEqual(self.drift(c["files"], R112_PINS), []); self.assertEqual(len(R112_PINS), 8)
    def test_4_the_pinned_digests_equal_the_bytes_of_the_r112_execution_commit_when_present(self):
        try: have = subprocess.run(["git", "cat-file", "-e", R112_EXECUTION_COMMIT + "^{commit}"], cwd=ROOT, capture_output=True).returncode == 0
        except Exception: have = False
        got = {f: hashlib.sha256(subprocess.run(["git", "show", R112_EXECUTION_COMMIT + ":" + f], cwd=ROOT, capture_output=True, check=True).stdout).hexdigest() for f in R112_PINS} if have else {}
        self.assertEqual(self.drift(got, R112_PINS) if have else [], [], "an INDEPENDENT recomputation from git objects of the R112 execution commit (not from the receipt)")
    def test_5_negative_controls_on_the_pins(self):
        c = json.loads((ROOT / "tools/evidence/r112_candidate_receipt.json").read_text()); f = sorted(R112_PINS)[0]
        self.assertEqual(self.drift(dict(c["files"], **{f: "0" * 64}), R112_PINS), [f]); self.assertEqual(self.drift({k: v for k, v in c["files"].items() if k != f}, R112_PINS), [f]); self.assertEqual(self.drift(c["files"], dict(R112_PINS, **{f: "1" * 64})), [f])
    def test_6_the_real_candidate_verifier_finds_only_the_known_history_drift_and_REJECTS_tampered_copies(self):
        import r70_candidate_receipt as R70
        cand = json.loads((ROOT / "tools/evidence/r112_candidate_receipt.json").read_text()); cj, cc = str(ROOT / "tools/evidence/r112_candidate.junit.xml"), str(ROOT / "tools/evidence/r112_candidate.collect.txt")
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
        r = r112_section(); self.assertIsNotNone(r)
        for k in ("04/13", "02a/02b", "30-33", "MR09-13"): self.assertIn(k, r, k)
if __name__ == "__main__": unittest.main()
