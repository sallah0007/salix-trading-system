"""R57 amendment 10 (item 5): controlled tests of the shared sweep harness itself. Each case builds a tiny target + test pair in a temp directory and runs the REAL `sweep_harness.sweep` against it, so a harness that credits the wrong thing fails here (the cases are the exact exposures reported on 342048a)."""
import contextlib, io, os, pathlib, re, tempfile, textwrap, unittest
from . import sweep_harness as SH

def sweep_one(test_src, target_src="MODE = 0\n", old="MODE = 0", new="MODE = 1", crlf=False):
    """-> (mutant line class, whole stdout, target bytes before, after)."""
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d); name = "t%d" % (abs(hash(test_src + target_src)) % 10**8)
        tb = target_src.replace("\n", "\r\n").encode() if crlf else target_src.encode()
        (d / (name + "_target.py")).write_bytes(tb); (d / ("test_" + name + ".py")).write_text(test_src.replace("TARGET", name + "_target"))
        out = io.StringIO()
        with contextlib.redirect_stdout(out): rc = SH.sweep([(str(d / (name + "_target.py")), old, new)], [str(d / ("test_" + name + ".py"))], label="ctl", timeout=120)
        s = out.getvalue(); m = re.search(r"mutant\s+0 (\S+)", s)
        return (m.group(1) if m else None), s, tb, (d / (name + "_target.py")).read_bytes(), rc

BASE = """
import unittest, TARGET
class T(unittest.TestCase):
    def test_a(self): self.assertEqual(TARGET.MODE, 0)
"""
class SweepHarnessControls(unittest.TestCase):
    def test_a_genuine_assertion_kill_is_KILLED_ASSERTION_and_the_restored_bytes_match(self):
        c, s, before, after, rc = sweep_one(BASE); self.assertEqual(c, "KILLED_ASSERTION"); self.assertEqual(before, after); self.assertIn("RESTORED_BYTE_FOR_BYTE=True", s); self.assertEqual(rc, 0)
    def test_an_all_skipped_baseline_is_not_clean_and_the_sweep_is_void(self):
        c, s, *_ = sweep_one("import pytest, TARGET\n@pytest.mark.skip\ndef test_a(): assert TARGET.MODE == 0\n"); self.assertIsNone(c); self.assertIn("BASELINE NOT CLEAN", s)
    def test_a_mutant_that_skips_a_baseline_test_and_fails_another_is_unstable_not_a_kill(self):
        src = """
import pytest, TARGET
def test_a(): assert True
def test_b():
    if TARGET.MODE == 1: pytest.skip("skipped only under the mutant")
    assert True
def test_c():
    assert TARGET.MODE == 0
"""
        c, *_ = sweep_one(src); self.assertEqual(c, "INVALID_UNSTABLE_TEST_SET")
    def test_a_mutant_that_replaces_a_test_with_a_different_one_that_fails_is_unstable(self):
        src = """
import TARGET
if TARGET.MODE == 0:
    def test_old(): assert True
else:
    def test_new(): assert False
"""
        c, *_ = sweep_one(src); self.assertEqual(c, "INVALID_UNSTABLE_TEST_SET")
    def test_an_exception_class_whose_name_merely_starts_with_AssertionError_is_not_an_assertion(self):
        src = """
import TARGET
class _E(Exception): pass
_E.__name__ = _E.__qualname__ = "AssertionError (other)"
def test_a():
    if TARGET.MODE == 1: raise _E("boom")
"""
        c, *_ = sweep_one(src); self.assertTrue(c.startswith("INVALID_INFRASTRUCTURE:UNREADABLE"), c)          # amendment 11: `AssertionError (other)` is neither a clean class token nor structured type evidence => unreadable => never a kill
    def test_an_ImportError_whose_message_says_assert_false_is_invalid_infrastructure(self):
        src = """
import TARGET
def test_a():
    if TARGET.MODE == 1: raise ImportError("assert false")
"""
        c, *_ = sweep_one(src); self.assertTrue(c.startswith("INVALID_INFRASTRUCTURE"), c)
    def test_an_ordinary_exception_is_KILLED_EXCEPTION_ONLY_and_stays_distinct_from_an_assertion(self):
        src = "import TARGET\ndef test_a():\n    if TARGET.MODE == 1: raise ValueError('x')\n"
        c, *_ = sweep_one(src); self.assertEqual(c, "KILLED_EXCEPTION_ONLY")
    def test_genuine_pytest_subtests_all_assertions_are_KILLED_ASSERTION_and_mixed_types_are_KILLED_MIXED(self):
        for body, want in (("with self.subTest(1): self.assertEqual(TARGET.MODE, 0)\n        with self.subTest(2): self.assertTrue(TARGET.MODE == 0)", "KILLED_ASSERTION"),
                           ("with self.subTest(1): self.assertEqual(TARGET.MODE, 0)\n        with self.subTest(2):\n            if TARGET.MODE: raise ValueError('v')", "KILLED_MIXED")):
            with self.subTest(want):
                src = "import unittest, TARGET\nclass T(unittest.TestCase):\n    def test_a(self):\n        " + body + "\n"
                c, *_ = sweep_one(src); self.assertEqual(c, want)
    def test_a_syntax_error_mutant_and_a_collection_error_are_invalid_never_kills(self):
        c, *_ = sweep_one(BASE, new="MODE = = 1"); self.assertTrue(c.startswith("INVALID_INFRASTRUCTURE"), c)
        c, *_ = sweep_one("import TARGET\nimport definitely_missing_module_xyz\ndef test_a(): assert TARGET.MODE == 0\n"); self.assertIsNone(c)          # baseline not clean: void
    def test_CRLF_source_bytes_survive_a_sweep_exactly(self):
        c, s, before, after, rc = sweep_one(BASE, target_src="MODE = 0\nOTHER = 1\n", crlf=True); self.assertEqual(c, "KILLED_ASSERTION"); self.assertEqual(before, after); self.assertIn(b"\r\n", after)
    def test_a_clean_run_that_differs_in_executed_tests_from_the_baseline_is_unstable(self):
        src = """
import TARGET
def test_a(): assert True
if TARGET.MODE == 1:
    def test_extra(): assert True
"""
        c, *_ = sweep_one(src); self.assertEqual(c, "INVALID_UNSTABLE_TEST_SET")

if __name__ == "__main__": unittest.main()
