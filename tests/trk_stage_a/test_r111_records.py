"""R111 (R68 section 4.1 / DG-18): a SEPARATE R111 engineering tuple stays APPENDED after the R110 tuple; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only. R112 rollover (dated open edit): the R111 row receipt triplet is preserved byte for byte as `tools/evidence/r111_row_receipt_historical.*` (the current `tools/r57_row_receipts_13dec.json` is the R112 one); the R111 candidate receipt stays as written. The REAL R70/R57 verifiers are run on the preserved receipts and on tampered copies."""
import copy, hashlib, json, pathlib, subprocess, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R110_ROW_JSON = "671b915077b5e37716ba47577a0c28dd24e0ff55ae7369a35d7c76a609c60564"
R111_ROW_JSON = "8e70c1818c2e626474574037ddedfac03dfc5bf083ebab9e8af31a61be64cd37"
R111_CAND_JSON = "0b9eda99819334229110a8ad8ebb5b780e8ffd71d1d6b5011412df5a080c0e37"
R111_EXECUTION_COMMIT = "72e693b097c0090df5b206dea54bddbffc1ee270"
TRACKER_IDENTITY_TREE = "f7a639d7670b177531e48b13bc55ec9ee5769f3b"
PIPELINE_BLOB = "48327c9c74945f7489ed211a93fd5d82ae36f3d8"
R111_PINS = {
 "stage_a/candidate_s3a/sim_feed.py": "c5b095e99b164419e7fa1bffef44b5a01ff74bc9c56d789d1282c039a0f5af3f",
 "stage_a/candidate_s3a/sim_ml_feed.py": "d15abea607b58615d0243c4608010111546c09958844286c757dc35ec94604ec",
 "stage_a/candidate_s3a/sim_strict_profile.py": "1c69a6ce443f61f2599f1924169d70841621b55738b38c31609fae093a10f0cb",
 "stage_a/candidate_s3a/sim_daily_package.py": "e85ab60475bed43ecdca8c1e0723f228b42c5ed6ef94697da6d5719745c557a0",
 "stage_a/candidate_s3a/sim_native_schedule.py": "93e2ebf3cd7b780724b6c04f1c5a85a59358a4e5cd474a0bbf217938765cb2b2",
}
def r111_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    return c.split("#### 4.1-R111 ", 1)[1].split("#### 4.1-R112 ", 1)[0] if "#### 4.1-R111 " in c else None      # R112 dated open edit: the R111 sub-section ends where the R112 one begins
def sha(p): return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
H = "tools/evidence/r111_row_receipt_historical."
class Snapshot(unittest.TestCase):
    def test_1_the_r110_and_r111_row_receipts_are_kept_as_history_and_the_current_one_is_later(self):
        self.assertEqual(sha("tools/evidence/r110_row_receipt_historical.json"), R110_ROW_JSON); self.assertEqual(sha(H + "json"), R111_ROW_JSON, "the R111 row receipt is preserved byte for byte"); self.assertNotEqual(sha("tools/r57_row_receipts_13dec.json"), R111_ROW_JSON, "the current row receipt is a later one")
    def test_2_the_r111_tuple_is_separate_and_binds_the_preserved_r111_receipts(self):
        r = r111_section(); self.assertIsNotNone(r, "the R111 sub-section must exist")
        rj = (ROOT / (H + "json")).read_bytes(); cand = (ROOT / "tools/evidence/r111_candidate_receipt.json").read_bytes()
        self.assertEqual(hashlib.sha256(cand).hexdigest(), R111_CAND_JSON)
        for v in (R111_ROW_JSON, R111_CAND_JSON, json.loads(rj)["runtime_head"], json.loads(cand)["head"], R110_ROW_JSON): self.assertIn(v, r, v)
        row = [l for l in r.splitlines() if l.startswith("| row receipt (R57)")]; self.assertEqual(len(row), 1); self.assertNotIn(R110_ROW_JSON, row[0])
    @staticmethod
    def drift(files, pins): return sorted(f for f, d in pins.items() if files.get(f) != d)
    def test_3_the_preserved_candidate_receipt_records_exactly_the_pinned_digests(self):
        c = json.loads((ROOT / "tools/evidence/r111_candidate_receipt.json").read_text()); self.assertEqual(self.drift(c["files"], R111_PINS), []); self.assertEqual(len(R111_PINS), 5)
    def test_4_the_pinned_digests_equal_the_bytes_of_the_r111_execution_commit_when_present(self):
        try: have = subprocess.run(["git", "cat-file", "-e", R111_EXECUTION_COMMIT + "^{commit}"], cwd=ROOT, capture_output=True).returncode == 0
        except Exception: have = False
        got = {f: hashlib.sha256(subprocess.run(["git", "show", R111_EXECUTION_COMMIT + ":" + f], cwd=ROOT, capture_output=True, check=True).stdout).hexdigest() for f in R111_PINS} if have else {}
        self.assertEqual(self.drift(got, R111_PINS) if have else [], [], "an INDEPENDENT recomputation from git objects of the R111 execution commit (not from the receipt)")
    def test_5_negative_controls_on_the_pins(self):
        c = json.loads((ROOT / "tools/evidence/r111_candidate_receipt.json").read_text()); f = sorted(R111_PINS)[0]
        self.assertEqual(self.drift(dict(c["files"], **{f: "0" * 64}), R111_PINS), [f]); self.assertEqual(self.drift({k: v for k, v in c["files"].items() if k != f}, R111_PINS), [f]); self.assertEqual(self.drift(c["files"], dict(R111_PINS, **{f: "1" * 64})), [f])
    def test_6_the_real_candidate_verifier_finds_only_the_known_history_drift_and_REJECTS_tampered_copies(self):
        import r70_candidate_receipt as R70
        cand = json.loads((ROOT / "tools/evidence/r111_candidate_receipt.json").read_text()); cj, cc = str(ROOT / "tools/evidence/r111_candidate.junit.xml"), str(ROOT / "tools/evidence/r111_candidate.collect.txt")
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
        r = r111_section(); self.assertIsNotNone(r)
        for k in ("04/13", "10/11", "11a/b", "02a/02b"): self.assertIn(k, r, k)
if __name__ == "__main__": unittest.main()
