"""R107 (R68 section 4.1 / DG-18): a SEPARATE R107 engineering tuple stays APPENDED inside the current section after the R106 tuple; nothing historical is rewritten. CODER_AUTHORED_READING of repository files only. R108 rollover (dated open edit): the R107 row receipt triplet is preserved byte for byte as `tools/evidence/r107_row_receipt_historical.*` and the R107 candidate receipt stays at its path; the thirteen R107 module digests are PINNED below, re-derived from the git objects of the R107 execution commit, and the receipt verifiers are exercised against tampered copies. Pins: `tracker_identity` and `stage_a/tracker/pipeline.py` untouched."""
import copy, hashlib, json, pathlib, subprocess, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R106_ROW_JSON = "185b9059b9e852b78d9b021a89e117aa33e7cb0f1e7ade0473f731c9496a280e"
R107_ROW_JSON = "5848727b1accee930ac8bc7a83c9e2561921abf9dab434438b6f0b33ac0987ec"
R107_CAND_JSON = "c05aa3dd6f1fb38792461816fd24629ce128d23890b15cc4ce02eeced5676920"
R107_EXECUTION_COMMIT = "49b3eb19dab056d9e1b970df01f87e70904c19a9"
TRACKER_IDENTITY_TREE = "f7a639d7670b177531e48b13bc55ec9ee5769f3b"
PIPELINE_BLOB = "48327c9c74945f7489ed211a93fd5d82ae36f3d8"
R107_PINS = {
 "stage_a/composer/order_authority.py": "c8a4844d67efdaa3cd85be4cd5f375e5e19608fa3a054e4231d0022cfd63cea2",
 "tracker_component/claims.py": "769f5425bed8bc6d425e1a6998dc7d17b2e9f9d174e983921a903804053dca14",
 "stage_a/coordination/object_store_journal.py": "63cab7aee352b8fadb0c4a9f2c82e4e7643099e3348fe44f2c7d9c1b519600f5",
 "stage_a/tracker/strict_return.py": "187d2c76467de5e67d192913eaee8e11afa17100ab0ee477f43cb610987ed3a5",
 "stage_a/candidate_s3a/sim_assembly.py": "6d625da1af713977bf2bb8b30ef2c4e4a6d8ba1242eef0c2b5d625e925e2180e",
 "stage_a/candidate_s3a/sim_feed.py": "57a034908991de7e6751180060dcf5da13ca935b070eed035a8c0a4cceff4da2",
 "stage_a/candidate_s3a/sim_ml_feed.py": "b851de1e6476b2be873ce06f7c770e1ec49346c05330cbfed77652297410f658",
 "stage_a/candidate_s3a/sim_ml_standalone.py": "c280c039bc727dbbd2115387821a15b9bb02a363d574cc28aa8be99ca2ce0191",
 "stage_a/candidate_s3a/sim_ml_composition.py": "e85de70f3d1e130e05a30e0ed9ee32ce029f97d00c38df71cf5ecb40982327b4",
 "stage_a/candidate_s3a/sim_strict_profile.py": "e3c8e412086205021babff1b2d52ff618204601b31d2f664e0c313dcc0bf1c63",
 "stage_a/candidate_s3a/sim_row_check.py": "1f96a02d542874db73a9a96bebd192fc0a1fb659b1c82dd80dabb4d33de50757",
 "stage_a/candidate_s3a/sim_daily_package.py": "d32042dbe09092f0dc1ab8aacb8869a22c418b2d1581b55bc1ac76b6b77739aa",
 "tools/r107_intake_worker.py": "73fa291b2db7a6254021a40af550cf3dda924888faead50ce8beab635667b00e",
}
def r107_section():
    t = DOC.read_text(); c = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    return c.split("#### 4.1-R107 ", 1)[1].split("#### 4.1-R108 ", 1)[0] if "#### 4.1-R107 " in c else None      # R108 dated open edit: the R107 sub-section ends where the R108 one begins
def sha(p): return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
class Snapshot(unittest.TestCase):
    def test_1_the_r106_and_r107_row_receipts_are_kept_as_history_and_the_current_one_is_later(self):
        self.assertEqual(sha("tools/evidence/r106_row_receipt_historical.json"), R106_ROW_JSON); self.assertEqual(sha("tools/evidence/r107_row_receipt_historical.json"), R107_ROW_JSON, "the R107 row receipt is preserved byte for byte"); self.assertNotEqual(sha("tools/r57_row_receipts_13dec.json"), R107_ROW_JSON, "the current row receipt is a later one")
    def test_2_the_r107_tuple_is_separate_and_binds_the_preserved_r107_receipts(self):
        r = r107_section(); self.assertIsNotNone(r, "the R107 sub-section must exist")
        rj = (ROOT / "tools/evidence/r107_row_receipt_historical.json").read_bytes(); cand = (ROOT / "tools/evidence/r107_candidate_receipt.json").read_bytes()
        self.assertEqual(hashlib.sha256(cand).hexdigest(), R107_CAND_JSON); self.assertIn(R107_ROW_JSON, r); self.assertIn(R107_CAND_JSON, r); self.assertIn(json.loads(rj)["runtime_head"], r); self.assertIn(json.loads(cand)["head"], r)
        self.assertIn(R106_ROW_JSON, r, "the preserved R106 receipt is named"); row = [l for l in r.splitlines() if l.startswith("| row receipt (R57)")]; self.assertEqual(len(row), 1); self.assertNotIn(R106_ROW_JSON, row[0])
    @staticmethod
    def drift(files, pins): return sorted(f for f, d in pins.items() if files.get(f) != d)
    def test_3_the_preserved_candidate_receipt_records_exactly_the_pinned_digests(self):
        c = json.loads((ROOT / "tools/evidence/r107_candidate_receipt.json").read_text()); self.assertEqual(self.drift(c["files"], R107_PINS), []); self.assertEqual(len(R107_PINS), 13)
    def test_4_the_pinned_digests_equal_the_bytes_of_the_r107_execution_commit_when_present(self):
        try: have = subprocess.run(["git", "cat-file", "-e", R107_EXECUTION_COMMIT + "^{commit}"], cwd=ROOT, capture_output=True).returncode == 0
        except Exception: have = False
        got = {f: hashlib.sha256(subprocess.run(["git", "show", R107_EXECUTION_COMMIT + ":" + f], cwd=ROOT, capture_output=True, check=True).stdout).hexdigest() for f in R107_PINS} if have else {}
        self.assertEqual(self.drift(got, R107_PINS) if have else [], [], "an INDEPENDENT recomputation from git objects of the R107 execution commit (not from the receipt)")
    def test_5_negative_controls_on_the_pins(self):
        c = json.loads((ROOT / "tools/evidence/r107_candidate_receipt.json").read_text()); f = sorted(R107_PINS)[0]
        self.assertEqual(self.drift(dict(c["files"], **{f: "0" * 64}), R107_PINS), [f]); self.assertEqual(self.drift({k: v for k, v in c["files"].items() if k != f}, R107_PINS), [f]); self.assertEqual(self.drift(c["files"], dict(R107_PINS, **{f: "1" * 64})), [f])
    def test_6_the_real_candidate_verifier_finds_only_the_known_history_drift_and_REJECTS_tampered_copies(self):
        import r70_candidate_receipt as R70
        cand = json.loads((ROOT / "tools/evidence/r107_candidate_receipt.json").read_text()); cj, cc = str(ROOT / "tools/evidence/r107_candidate.junit.xml"), str(ROOT / "tools/evidence/r107_candidate.collect.txt")
        notdigest = lambda out: [p for p in out if not p.startswith(("digest differs", "file set differs"))]
        self.assertEqual(notdigest(R70.verify(cand, cj, cc, git=False)), [], "the ONLY findings on the preserved receipt are file-digest drift of later rounds (history, by design); counts, junit and collection are consistent")
        bad = copy.deepcopy(cand); bad["junit_counts"]["tests"] += 1; self.assertTrue(notdigest(R70.verify(bad, cj, cc, git=False)), "a tampered test count is rejected by the real verifier")
        bad = copy.deepcopy(cand); bad["head"] = "0" * 40; self.assertNotEqual(R70.verify(bad, cj, cc, git=False), R70.verify(cand, cj, cc, git=False), "a tampered head changes the verdict")
        bad = copy.deepcopy(cand); k = sorted(bad["files"])[0]; bad["files"][k] = "0" * 64; self.assertNotEqual(R70.verify(bad, cj, cc, git=False), R70.verify(cand, cj, cc, git=False), "a tampered module digest changes the verdict")
    def test_7_tracker_identity_and_pipeline_are_untouched(self):
        try: got = subprocess.run(["git", "rev-parse", "HEAD:tracker_identity", "HEAD:stage_a/tracker/pipeline.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
        except Exception: self.skipTest("no git metadata in this checkout")
        self.assertEqual(got, [TRACKER_IDENTITY_TREE, PIPELINE_BLOB])
    def test_8_the_open_items_are_named_in_the_section(self):
        r = r107_section(); self.assertIsNotNone(r)
        for k in ("10/11", "04/13", "07/08/09", "STILL_PASSES", "single-writer"): self.assertIn(k, r, k)
if __name__ == "__main__": unittest.main()
