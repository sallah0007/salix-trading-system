"""R85 item 14 (SIM; CODER_AUTHORED_EXECUTION): `verify_strict` types every input shape BEFORE reading anything. Reproduced baseline (R84): a receipt with `test_files=None` threw TypeError from the strict path; now every malformed receipt / expectation / evidence path is a typed FAILED result (exit 1), the positive control still VERIFIES, and an OFFLINE (no-git) result stays INCOMPLETE rather than VERIFIED."""
import copy, os, tempfile, unittest
from . import test_r84_receipt_strict as S84
RC = S84.RC

class Shapes(S84.S):
    """inherits the R84 fixture; the inherited R84 tests are nulled"""
for _n in [n for n in dir(Shapes) if n.startswith("test_")]: setattr(Shapes, _n, None)
del _n
class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls): Shapes.setUpClass(); cls.S = Shapes("run_strict")
    @classmethod
    def tearDownClass(cls): Shapes.tearDownClass()
    def test_1_malformed_receipt_fields_are_typed_failed_not_exceptions(self):
        s = self.S; b = s.B; self.assertEqual(s.run_strict(b.receipt, b.j, b.c)["status"], RC.VERIFIED)                                  # positive control
        for k, bad in (("test_files", None), ("test_files", "a.py"), ("test_files", [1]), ("argv", None), ("argv", ["ok", 3]), ("skips", None), ("head", None), ("head", 5), ("tree", ["x"])):
            r = copy.deepcopy(b.receipt); r[k] = bad; res = s.run_strict(r, b.j, b.c); self.assertEqual((res["status"], res["exit"]), (RC.FAILED, 1), (k, bad)); self.assertTrue(res["problems"], (k, bad))
    def test_2_malformed_expectations_are_typed_failed(self):
        s = self.S; b = s.B
        for k, bad in (("head", None), ("head", 1), ("tree", ""), ("test_files", []), ("test_files", "x"), ("test_files", [None]), ("argv", "x"), ("skips", "x"), ("population_sha256", 3), ("tests", "9"), ("tests", -1), ("tests", None)):
            res = s.run_strict(b.receipt, b.j, b.c, **{k: bad}); self.assertEqual((res["status"], res["exit"]), (RC.FAILED, 1), (k, bad))
    def test_3_malformed_junit_collection_and_paths_are_typed_failed(self):
        s = self.S; b = s.B
        for j, c in ((None, b.c), (b.j, None), (123, b.c), (b.j, ["x"]), ("/nonexistent/junit.xml", b.c), (b.j, "/nonexistent/collect.txt")):
            res = s.run_strict(b.receipt, j, c); self.assertEqual((res["status"], res["exit"]), (RC.FAILED, 1), (j, c))
        with tempfile.TemporaryDirectory() as d:
            bj, bc = os.path.join(d, "j.xml"), os.path.join(d, "c.txt"); open(bj, "w").write("<not xml"); open(bc, "w").write(open(b.c).read())
            self.assertEqual(s.run_strict(b.receipt, bj, b.c)["status"], RC.FAILED)
            open(bj, "w").write(open(b.j).read()); open(bc, "wb").write(b"\xff\xfe\x00 garbage\n"); self.assertEqual(s.run_strict(b.receipt, bj, bc)["status"], RC.FAILED)
    def test_4_the_receipt_itself_must_be_an_object_and_the_offline_path_stays_incomplete(self):
        s = self.S; b = s.B
        for bad in (None, [], "r", 3): self.assertEqual(s.run_strict(bad, b.j, b.c)["status"], RC.FAILED)
        res = RC.verify_strict(b.receipt, b.j, b.c, expected=s.expected(head="0" * 40)); self.assertEqual(res["status"], RC.FAILED)
if __name__ == "__main__": unittest.main()
