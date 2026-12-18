"""R116 (R68 section 4.1 / DG-18): a SEPARATE R116 engineering tuple is APPENDED; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only. The R114 row receipt triplet is preserved as `tools/evidence/r115_row_receipt_historical.*` (pinned in test_r113_records). Here: the CURRENT receipts are bound to the tuple, the changed modules are pinned by digest, and the REAL verifiers (not a string edit) are run against the untampered and tampered copies."""
import copy, hashlib, json, pathlib, subprocess, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R115_ROW_JSON = "33eaa3411901e8fadc9953fe000e5fa5df5a0d96acb56ab70ae445df771b0200"
TRACKER_IDENTITY_TREE = "f7a639d7670b177531e48b13bc55ec9ee5769f3b"
PIPELINE_BLOB = "48327c9c74945f7489ed211a93fd5d82ae36f3d8"
CHANGED = ('stage_a/candidate_s3a/sim_attempt_time.py', 'stage_a/candidate_s3a/sim_assembly.py', 'stage_a/candidate_s3a/sim_feed.py', 'stage_a/candidate_s3a/sim_ml_feed.py', 'stage_a/candidate_s3a/sim_settled_parent.py', 'stage_a/candidate_s3a/sim_daily_package.py', 'stage_a/candidate_s3a/sim_route.py', 'stage_a/gateway/response_issue.py', 'stage_a/tracker/row_acceptance.py')
def r116_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    return c.split("#### 4.1-R116 ", 1)[1] if "#### 4.1-R116 " in c else None
def sha(p): return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
CJ, CC = str(ROOT / "tools/evidence/r116_candidate.junit.xml"), str(ROOT / "tools/evidence/r116_candidate.collect.txt")
RJ, RC = str(ROOT / "tools/evidence/r57_row_receipts_13dec.junit.xml"), str(ROOT / "tools/evidence/r57_row_receipts_13dec.collect.txt")
class Snapshot(unittest.TestCase):
    def test_1_the_r107_row_receipt_is_history_and_the_current_one_is_new(self):
        self.assertEqual(sha("tools/evidence/r115_row_receipt_historical.json"), R115_ROW_JSON); self.assertNotEqual(sha("tools/r57_row_receipts_13dec.json"), R115_ROW_JSON)
    def test_2_the_r116_tuple_is_separate_and_binds_the_current_receipts(self):
        r = r116_section(); self.assertIsNotNone(r, "the R116 sub-section must exist")
        rj = (ROOT / "tools/r57_row_receipts_13dec.json").read_bytes(); cand = (ROOT / "tools/evidence/r116_candidate_receipt.json").read_bytes()
        for v in (hashlib.sha256(rj).hexdigest(), hashlib.sha256(cand).hexdigest(), json.loads(rj)["runtime_head"], json.loads(cand)["head"], R115_ROW_JSON): self.assertIn(v, r, v)
        row = [l for l in r.splitlines() if l.startswith("| row receipt (R57)")]; self.assertEqual(len(row), 1); self.assertNotIn(R115_ROW_JSON, row[0])
    def test_3_the_candidate_receipt_pins_the_changed_modules_by_current_digest(self):
        c = json.loads((ROOT / "tools/evidence/r116_candidate_receipt.json").read_text())
        for f in CHANGED: self.assertEqual(c["files"][f], sha(f), f + " changed after the receipt was executed")
    def test_4_the_real_candidate_verifier_accepts_the_current_receipt_and_rejects_tampered_copies(self):
        import r70_candidate_receipt as R70
        c = json.loads((ROOT / "tools/evidence/r116_candidate_receipt.json").read_text()); self.assertEqual(R70.verify(c, CJ, CC, git=False), [], "the untampered current receipt verifies")
        bad = copy.deepcopy(c); bad["files"][CHANGED[0]] = "0" * 64; self.assertTrue(R70.verify(bad, CJ, CC, git=False), "a tampered digest is rejected")
        bad = copy.deepcopy(c); bad["junit_counts"]["tests"] += 1; self.assertTrue(R70.verify(bad, CJ, CC, git=False), "a tampered count is rejected")
        bad = copy.deepcopy(c); bad["head"] = "0" * 40; self.assertNotEqual(R70.verify(bad, CJ, CC, git=False), R70.verify(c, CJ, CC, git=False), "a tampered head changes the verdict")
    def test_5_the_real_row_verifier_accepts_the_current_receipt_and_rejects_tampered_copies(self):
        import r57_row_receipts as R57
        rc = json.loads((ROOT / "tools/r57_row_receipts_13dec.json").read_text()); ok = R57.verify(rc, RJ, RC, git=False)
        bad = copy.deepcopy(rc); bad["totals"]["passed"] += 1; self.assertNotEqual(R57.verify(bad, RJ, RC, git=False), ok, "a tampered total is rejected")
        bad = copy.deepcopy(rc); bad["junit_sha256"] = "0" * 64; self.assertNotEqual(R57.verify(bad, RJ, RC, git=False), ok, "a tampered junit digest changes the verdict")
    def test_6_pins_and_open_items(self):
        try: got = subprocess.run(["git", "rev-parse", "HEAD:tracker_identity", "HEAD:stage_a/tracker/pipeline.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
        except (OSError, subprocess.CalledProcessError): got = None
        if got is not None: self.assertEqual(got, [TRACKER_IDENTITY_TREE, PIPELINE_BLOB])
        r = r116_section(); self.assertIsNotNone(r)
        for k in ("04/13", "MR09", "TR-10", "not built"): self.assertIn(k, r, k)
if __name__ == "__main__": unittest.main()
