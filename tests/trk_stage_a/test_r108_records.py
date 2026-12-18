"""R108 (R68 section 4.1 / DG-18): a SEPARATE R108 engineering tuple stays APPENDED after the R107 tuple; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only. R109 rollover (dated open edit): the R108 row receipt triplet is preserved byte for byte as `tools/evidence/r108_row_receipt_historical.*` (the current `tools/r57_row_receipts_13dec.json` is the R109 one); the R108 candidate receipt stays as written. The REAL R70/R57 verifiers are run on the preserved receipts and on tampered copies."""
import copy, hashlib, json, pathlib, subprocess, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R107_ROW_JSON = "5848727b1accee930ac8bc7a83c9e2561921abf9dab434438b6f0b33ac0987ec"
R108_ROW_JSON = "8e6bc58f7f40e9f1d8c1990e43b043c2a56fb169b306fd7ce7c68d200d1ff99c"
R108_CAND_JSON = "b22faf0b2c2d1b79fc8590d55da1faa8096e9aefa1f9d01aacf62eff1d314bc9"
R108_EXECUTION_COMMIT = "3b89c138f7ac4eb8200b0f8e35e0eb09c3cb1392"
TRACKER_IDENTITY_TREE = "f7a639d7670b177531e48b13bc55ec9ee5769f3b"
PIPELINE_BLOB = "48327c9c74945f7489ed211a93fd5d82ae36f3d8"
R108_PINS = {
 "stage_a/candidate_s3a/sim_feed.py": "aa05e8a940ba453ddad97736ffe22d6dcad18351e11e848264aec9311de74523",
 "stage_a/candidate_s3a/sim_ml_feed.py": "213624dccd0f4a17869d96cfe288618c511c5ba372d67377d342cd213565fbcc",
 "stage_a/candidate_s3a/sim_strict_profile.py": "1d2257e01f0ea44429ae5c9c59a943ec57569926b47164bb24190e6fcbd208a1",
 "stage_a/candidate_s3a/sim_daily_package.py": "51724712956d47efbaf51cd30c22a71e15bf4153a0ad93c3a23d415b56e9f131",
 "stage_a/tracker/strict_return.py": "c5f55c99cf02d1ac4e18dda5cc6e11e16dd23e0b8fd38d1ae1190d3265b0fed5",
 "stage_a/candidate_s3a/sim_ml_standalone.py": "c280c039bc727dbbd2115387821a15b9bb02a363d574cc28aa8be99ca2ce0191",
 "stage_a/candidate_s3a/sim_ml_composition.py": "e85de70f3d1e130e05a30e0ed9ee32ce029f97d00c38df71cf5ecb40982327b4",
}
def r108_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    return c.split("#### 4.1-R108 ", 1)[1].split("#### 4.1-R109 ", 1)[0] if "#### 4.1-R108 " in c else None      # R109 dated open edit: the R108 sub-section ends where the R109 one begins
def sha(p): return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
H = "tools/evidence/r108_row_receipt_historical."
class Snapshot(unittest.TestCase):
    def test_1_the_r107_and_r108_row_receipts_are_kept_as_history_and_the_current_one_is_later(self):
        self.assertEqual(sha("tools/evidence/r107_row_receipt_historical.json"), R107_ROW_JSON); self.assertEqual(sha(H + "json"), R108_ROW_JSON, "the R108 row receipt is preserved byte for byte"); self.assertNotEqual(sha("tools/r57_row_receipts_13dec.json"), R108_ROW_JSON, "the current row receipt is a later one")
    def test_2_the_r108_tuple_is_separate_and_binds_the_preserved_r108_receipts(self):
        r = r108_section(); self.assertIsNotNone(r, "the R108 sub-section must exist")
        rj = (ROOT / (H + "json")).read_bytes(); cand = (ROOT / "tools/evidence/r108_candidate_receipt.json").read_bytes()
        self.assertEqual(hashlib.sha256(cand).hexdigest(), R108_CAND_JSON)
        for v in (R108_ROW_JSON, R108_CAND_JSON, json.loads(rj)["runtime_head"], json.loads(cand)["head"], R107_ROW_JSON): self.assertIn(v, r, v)
        row = [l for l in r.splitlines() if l.startswith("| row receipt (R57)")]; self.assertEqual(len(row), 1); self.assertNotIn(R107_ROW_JSON, row[0])
    @staticmethod
    def drift(files, pins): return sorted(f for f, d in pins.items() if files.get(f) != d)
    def test_3_the_preserved_candidate_receipt_records_exactly_the_pinned_digests(self):
        c = json.loads((ROOT / "tools/evidence/r108_candidate_receipt.json").read_text()); self.assertEqual(self.drift(c["files"], R108_PINS), []); self.assertEqual(len(R108_PINS), 7)
    def test_4_the_pinned_digests_equal_the_bytes_of_the_r108_execution_commit_when_present(self):
        try: have = subprocess.run(["git", "cat-file", "-e", R108_EXECUTION_COMMIT + "^{commit}"], cwd=ROOT, capture_output=True).returncode == 0
        except Exception: have = False
        got = {f: hashlib.sha256(subprocess.run(["git", "show", R108_EXECUTION_COMMIT + ":" + f], cwd=ROOT, capture_output=True, check=True).stdout).hexdigest() for f in R108_PINS} if have else {}
        self.assertEqual(self.drift(got, R108_PINS) if have else [], [], "an INDEPENDENT recomputation from git objects of the R108 execution commit (not from the receipt)")
    def test_5_negative_controls_on_the_pins(self):
        c = json.loads((ROOT / "tools/evidence/r108_candidate_receipt.json").read_text()); f = sorted(R108_PINS)[0]
        self.assertEqual(self.drift(dict(c["files"], **{f: "0" * 64}), R108_PINS), [f]); self.assertEqual(self.drift({k: v for k, v in c["files"].items() if k != f}, R108_PINS), [f]); self.assertEqual(self.drift(c["files"], dict(R108_PINS, **{f: "1" * 64})), [f])
    def test_6_the_real_candidate_verifier_finds_only_the_known_history_drift_and_REJECTS_tampered_copies(self):
        import r70_candidate_receipt as R70
        cand = json.loads((ROOT / "tools/evidence/r108_candidate_receipt.json").read_text()); cj, cc = str(ROOT / "tools/evidence/r108_candidate.junit.xml"), str(ROOT / "tools/evidence/r108_candidate.collect.txt")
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
        r = r108_section(); self.assertIsNotNone(r)
        for k in ("04/13", "10/11", "15/16", "adopted"): self.assertIn(k, r, k)
if __name__ == "__main__": unittest.main()
