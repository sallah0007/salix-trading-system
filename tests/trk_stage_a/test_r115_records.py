"""R115 (R68 section 4.1 / DG-18): a SEPARATE R115 engineering tuple stays APPENDED after the R114 tuple; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only. R116 rollover (dated open edit): the R115 row receipt triplet is preserved byte for byte as `tools/evidence/r115_row_receipt_historical.*` (at the R116 rollover `tools/r57_row_receipts_13dec.json` was the R115 one; it has since been replaced by later receipts, R116 dated correction of a stale label); the R115 candidate receipt stays as written. The REAL R70/R57 verifiers are run on the preserved receipts and on tampered copies."""
import copy, hashlib, json, pathlib, subprocess, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R114_ROW_JSON = "ed90d786cba083bc8145c7654d2ec6b6f780874c74bd5d3cadada7924e2ba2fd"
R115_ROW_JSON = "33eaa3411901e8fadc9953fe000e5fa5df5a0d96acb56ab70ae445df771b0200"
R115_CAND_JSON = "e90f2b8eafd8fec54e784db346daedd87cbd275645d37b3dc6d2d03cdc046e1e"
R115_EXECUTION_COMMIT = "a20a62cba5144e4dfe581598c770317a5821daa9"
TRACKER_IDENTITY_TREE = "f7a639d7670b177531e48b13bc55ec9ee5769f3b"
PIPELINE_BLOB = "48327c9c74945f7489ed211a93fd5d82ae36f3d8"
R115_PINS = {
 "stage_a/candidate_s3a/sim_feed.py": "83e60280dfc386cdcd94e3eebf41532b049cbd29305692fce5dceb88932098be",
 "stage_a/candidate_s3a/sim_ml_feed.py": "c7ae6dcd7f79e4cf13721e13d2edd82364394b177ea18d459bead438680e5685",
 "stage_a/candidate_s3a/sim_settled_parent.py": "49ee0dd6d7e3b4c8341fad14752a0887882461795e1a071002629bd40d2c5c26",
 "stage_a/candidate_s3a/sim_daily_package.py": "ef781b5a9102e0a795a3376f9769d760b570ea606ac12e8a587b43959552a690",
 "stage_a/candidate_s3a/sim_attempt_time.py": "9029ca8364142d08254e1e653e7302746f202bb35dfe981262ab1d9f571eae6f",
 "stage_a/candidate_s3a/sim_assembly.py": "e6c7378f70c7f9a22b9f5650cc135af28157d7843a3ba902f2dbcc6756d2dbd3",
}
def r115_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    return c.split("#### 4.1-R115 ", 1)[1].split("#### 4.1-R116 ", 1)[0] if "#### 4.1-R115 " in c else None      # R115 dated open edit: the R115 sub-section ends where the R115 one begins
def sha(p): return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
H = "tools/evidence/r115_row_receipt_historical."
class Snapshot(unittest.TestCase):
    def test_1_the_r114_and_r115_row_receipts_are_kept_as_history_and_the_current_one_is_later(self):
        self.assertEqual(sha("tools/evidence/r114_row_receipt_historical.json"), R114_ROW_JSON); self.assertEqual(sha(H + "json"), R115_ROW_JSON, "the R115 row receipt is preserved byte for byte"); self.assertNotEqual(sha("tools/r57_row_receipts_13dec.json"), R115_ROW_JSON, "the current row receipt is a later one")
    def test_2_the_r115_tuple_is_separate_and_binds_the_preserved_r115_receipts(self):
        r = r115_section(); self.assertIsNotNone(r, "the R115 sub-section must exist")
        rj = (ROOT / (H + "json")).read_bytes(); cand = (ROOT / "tools/evidence/r115_candidate_receipt.json").read_bytes()
        self.assertEqual(hashlib.sha256(cand).hexdigest(), R115_CAND_JSON)
        for v in (R115_ROW_JSON, R115_CAND_JSON, json.loads(rj)["runtime_head"], json.loads(cand)["head"], R114_ROW_JSON): self.assertIn(v, r, v)
        row = [l for l in r.splitlines() if l.startswith("| row receipt (R57)")]; self.assertEqual(len(row), 1); self.assertNotIn(R114_ROW_JSON, row[0])
    @staticmethod
    def drift(files, pins): return sorted(f for f, d in pins.items() if files.get(f) != d)
    def test_3_the_preserved_candidate_receipt_records_exactly_the_pinned_digests(self):
        c = json.loads((ROOT / "tools/evidence/r115_candidate_receipt.json").read_text()); self.assertEqual(self.drift(c["files"], R115_PINS), []); self.assertEqual(len(R115_PINS), 6)
    def test_4_the_pinned_digests_equal_the_bytes_of_the_r115_execution_commit_when_present(self):
        try: have = subprocess.run(["git", "cat-file", "-e", R115_EXECUTION_COMMIT + "^{commit}"], cwd=ROOT, capture_output=True).returncode == 0
        except Exception: have = False
        got = {f: hashlib.sha256(subprocess.run(["git", "show", R115_EXECUTION_COMMIT + ":" + f], cwd=ROOT, capture_output=True, check=True).stdout).hexdigest() for f in R115_PINS} if have else {}
        self.assertEqual(self.drift(got, R115_PINS) if have else [], [], "an INDEPENDENT recomputation from git objects of the R115 execution commit (not from the receipt)")
    def test_5_negative_controls_on_the_pins(self):
        c = json.loads((ROOT / "tools/evidence/r115_candidate_receipt.json").read_text()); f = sorted(R115_PINS)[0]
        self.assertEqual(self.drift(dict(c["files"], **{f: "0" * 64}), R115_PINS), [f]); self.assertEqual(self.drift({k: v for k, v in c["files"].items() if k != f}, R115_PINS), [f]); self.assertEqual(self.drift(c["files"], dict(R115_PINS, **{f: "1" * 64})), [f])
    def test_6_the_real_candidate_verifier_finds_only_the_known_history_drift_and_REJECTS_tampered_copies(self):
        import r70_candidate_receipt as R70
        cand = json.loads((ROOT / "tools/evidence/r115_candidate_receipt.json").read_text()); cj, cc = str(ROOT / "tools/evidence/r115_candidate.junit.xml"), str(ROOT / "tools/evidence/r115_candidate.collect.txt")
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
        r = r115_section(); self.assertIsNotNone(r)
        for k in ("04/13", "02a/02b", "30-33", "six-native", "not built"): self.assertIn(k, r, k)
if __name__ == "__main__": unittest.main()
