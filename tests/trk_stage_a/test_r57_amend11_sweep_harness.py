"""R57 amendment 11 (item 4): the sweep harness reads STRUCTURED identities and failure evidence. Controlled JUnit reports go through the REAL `sweep_harness.parse`; one case also runs the real `sweep` end to end."""
import os, tempfile, unittest
from . import sweep_harness as SH
from .test_r57_amend10_sweep_harness import sweep_one

def parse(xml, rc=1):
    fd, p = tempfile.mkstemp(suffix=".xml"); os.close(fd)
    try:
        open(p, "w").write('<?xml version="1.0"?><testsuites><testsuite>%s</testsuite></testsuites>' % xml); return SH.parse(p, rc)
    finally: os.unlink(p)

class StructuredEvidence(unittest.TestCase):
    def test_a_type_only_ImportError_report_with_an_assert_false_message_is_infrastructure_not_a_kill(self):
        r = parse('<testcase classname="A" name="t"><failure type="ImportError" message="assert false"/></testcase>')
        self.assertEqual(r["kind"], "INVALID"); self.assertIn("INFRASTRUCTURE_ImportError", r["why"])
    def test_a_failure_with_no_structured_class_evidence_is_unreadable_and_invalid(self):
        r = parse('<testcase classname="A" name="t"><failure message="assert false"/></testcase>')
        self.assertEqual(r["kind"], "INVALID"); self.assertIn("UNREADABLE", r["why"])
    def test_a_type_that_contradicts_the_E_line_is_invalid(self):
        r = parse('<testcase classname="A" name="t"><failure type="AssertionError" message="m">E   ImportError: x</failure></testcase>')
        self.assertEqual(r["kind"], "INVALID"); self.assertIn("UNREADABLE_OR_CONTRADICTORY", r["why"])
    def test_a_genuine_assertion_by_type_or_by_E_line_is_a_kill(self):
        for el in ('<failure type="AssertionError" message="assert 1 == 0"/>', '<failure message="m">E   assert 1 == 0</failure>', '<failure type="AssertionError" message="m">E   assert 1 == 0</failure>'):
            r = parse('<testcase classname="A" name="t">%s</testcase>' % el); self.assertEqual(r["kind"], "FAILED", el); self.assertEqual(r["types"], ["AssertionError"])
    def test_colliding_joined_identities_are_distinct_structured_pairs(self):
        r = parse('<testcase classname="A::B" name="C"/><testcase classname="A" name="B::C"/>', rc=0)
        self.assertEqual(r["kind"], "CLEAN"); self.assertEqual(r["ids"], frozenset({("A::B", "C"), ("A", "B::C")}))
    def test_a_duplicate_pair_a_missing_classname_or_name_is_invalid(self):
        self.assertEqual(parse('<testcase classname="A" name="t"/><testcase classname="A" name="t"/>', rc=0)["why"], "DUPLICATE_TEST_IDENTITY")
        for tc in ('<testcase name="t"/>', '<testcase classname="" name="t"/>', '<testcase classname="A"/>'):
            self.assertEqual(parse(tc, rc=0)["why"], "MALFORMED_TESTCASE_IDENTITY", tc)
    def test_a_testcase_both_skipped_and_failed_is_invalid(self):
        self.assertEqual(parse('<testcase classname="A" name="t"><skipped/><failure type="AssertionError"/></testcase>')["why"], "MALFORMED_SKIPPED_AND_FAILED_IN_ONE_TESTCASE")
    def test_genuine_pytest_subtests_two_failure_children_in_one_testcase_are_preserved(self):
        r = parse('<testcase classname="A" name="t"><failure type="AssertionError" message="a"/><failure type="AssertionError" message="b"/></testcase>')
        self.assertEqual(r["kind"], "FAILED"); self.assertEqual(r["types"], ["AssertionError", "AssertionError"]); self.assertEqual(r["failed"], 1)
    def test_one_unreadable_child_among_genuine_ones_makes_the_whole_run_invalid(self):
        r = parse('<testcase classname="A" name="t"><failure type="AssertionError"/><failure message="x"/></testcase>'); self.assertEqual(r["kind"], "INVALID")
    def test_end_to_end_a_real_AssertionError_still_kills_and_a_real_ImportError_does_not(self):
        c, *_ = sweep_one("import unittest, TARGET\nclass T(unittest.TestCase):\n    def test_a(self): self.assertEqual(TARGET.MODE, 0)\n"); self.assertEqual(c, "KILLED_ASSERTION")
        c, *_ = sweep_one("import TARGET\ndef test_a():\n    if TARGET.MODE == 1: raise ImportError('assert false')\n"); self.assertTrue(c.startswith("INVALID_INFRASTRUCTURE") and "ImportError" in c, c)
if __name__ == "__main__": unittest.main()
