"""R100 item 16 (R68 section 4.1 / DG-18): the R99 engineering tuple (dated; Manager-recorded values are MANAGER_CLAIM) and a SEPARATE R100 tuple are APPENDED inside the current section after the R98 reviewed snapshot; nothing historical is rewritten. Each tuple lives in its own sub-section so a cell of one is never read as the other's. CODER_AUTHORED_EXECUTION. The existing coherence test in test_r68_records.py is unchanged."""
import hashlib, json, pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R68-MANAGER-RECORDS.md"
R98_EVIDENCE = "30f04253f257604f79544af9b96e6342d6f7cd78"
R99_NEED = ("956054dd1cfcf3ed3159bb12ec6c01538ce07f99", "8f94bcb3e6cb170098339764816eae903086f5b0", "589c76cb85588a2541786a491cfaf22277486b37", "4d6e217f9f5a0aa4539e93d7318ba7c3657fb062",
            "490264e0732d0022ad6511fcda09495a03e36e0c", "3b69065a56f75f1ca3d535d58b4f1b9e045dd287", "5f6556bd54175e189a5da211fdc394d8079b708b038dc06e8e2e643fa5e922fd",
            "80c19bfc583c4193b661cf96a2510549bf14b20cb66924d13a2c7b2394b606b2", "4b0b6c0672bc555199679c193b7234ecba69676148ee8660762c6301074f14cf", "49711808857", "153133910676", "153133910904",
            "610c0660f39bb5dbe07d1f03f1d96261494874f8", "3,079 collected", "3,078 passed", "7,064", "605 subtests", "MANAGER_CLAIM", "2026-12-14", "2026-12-16T13:53:10+11:00")
def cur():
    t = DOC.read_text(); return t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
def parts():
    c = cur(); assert c.count("#### 4.1-R99 ") == 1, "exactly one R99 sub-section"
    r98, rest = c.split("#### 4.1-R99 ", 1)
    if "#### 4.1-R100 " in rest:
        r99, r100 = rest.split("#### 4.1-R100 ", 1)
        r100 = r100.split("#### 4.1-R101 ", 1)[0]          # R101 (dated 16 Dec 2026) appends its own sub-section after this one
    else: r99, r100 = rest, None
    return r98, r99, r100
class Snapshots(unittest.TestCase):
    def test_1_the_r99_tuple_is_appended_dated_and_apart_from_the_r98_snapshot(self):
        r98, r99, r100 = parts()
        for need in R99_NEED: self.assertIn(need, r99, need)
        self.assertIn(R98_EVIDENCE, r98); self.assertNotIn(R98_EVIDENCE, r99, "the R98 reviewed snapshot is kept whole and apart")
        self.assertIn("a2961e7a73cf0fdf6768dcafaba14e37084f0bee14141a8c2d1cb79e6c0917d3", r98)      # the R98 row receipt cell is untouched
    def test_2_the_r99_candidate_receipt_in_the_tree_matches_the_recorded_tuple(self):
        """DERIVATION_CLASS CODER_AUTHORED_READING. Only files in the working tree are used (a CI checkout has no history, and this test must not skip): the R99 candidate receipt is kept at its path as history. The commit trees and the row-receipt cells are Manager-recorded (MANAGER_CLAIM) and were cross-read from git at the named commits in the R100 closeout."""
        raw = (ROOT / "tools/evidence/r99_candidate_receipt.json").read_bytes(); rc = json.loads(raw)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), "80c19bfc583c4193b661cf96a2510549bf14b20cb66924d13a2c7b2394b606b2")
        self.assertEqual((rc["head"], len(rc["files"]), rc["junit_counts"]["tests"]), ("589c76cb85588a2541786a491cfaf22277486b37", 187, 1069))
    def test_3_the_r100_tuple_is_separate_and_binds_the_R100_receipts_kept_as_history(self):
        """R101 (dated edit, 16 Dec 2026): the CURRENT row receipt moved to R101; the R100 row receipt is preserved byte-for-byte at tools/evidence/r100_row_receipt_historical.json and this test now binds THAT file (its sha is unchanged: bab10d95...)."""
        r98, r99, r100 = parts()
        if r100 is None: self.skipTest("the R100 sub-section is appended after the receipts are built (see the R100 closeout)")
        rj = (ROOT / "tools/evidence/r100_row_receipt_historical.json").read_bytes(); cand = (ROOT / "tools/evidence/r100_candidate_receipt.json").read_bytes()
        h = hashlib.sha256(rj).hexdigest(); self.assertIn(h, r100); self.assertNotIn(h, r99)
        self.assertIn(hashlib.sha256(cand).hexdigest(), r100); self.assertIn(json.loads(rj)["runtime_head"], r100); self.assertIn(json.loads(cand)["head"], r100)
        self.assertNotIn("5f6556bd54175e189a5da211fdc394d8079b708b038dc06e8e2e643fa5e922fd", r100, "the R99 row receipt hash is never presented as the R100 one")
    def test_4_the_check_can_fail(self):
        r98, r99, r100 = parts()
        self.assertTrue(any(n not in r99.replace("490264e0732d0022ad6511fcda09495a03e36e0c", "x") for n in R99_NEED), "a removed cell is noticed")
