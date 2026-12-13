"""R57 amendment 4, item 5: the Registry sweep's evidence reader is a FULL match on authentic identities, rejects a repeated testcase entry, validates parameter ids against the actually collected ones, requires the whole collection to have executed in EVERY phase, and treats a failing collection command as a table defect. Controlled junit XML over the Manager's real identity; no allegation against the actual 103 results (those are re-run on the final head)."""
import importlib, unittest, xml.etree.ElementTree as ET
from unittest import mock

M = "tests.trk_stage_a.mutation_sweep_r57_registry_candidate"
CLS = "tests.trk_stage_a.test_r57_registry_candidate_amend3.TraceAQuery"; NAME = "test_control_normal_a_fails_min_basis_not_satisfied"
ID = "test_r57_registry_candidate_amend3.py::TraceAQuery::" + NAME
OTHER = "test_r57_registry_candidate_amend3.py::TraceAQuery::test_invalid_query_forms_are_typed_fails_not_escaped_errors"
def sw(): return importlib.import_module(M)
def tree(*cases):
    root = ET.Element("testsuite")
    for cn, name, kids in cases:
        tc = ET.SubElement(root, "testcase", classname=cn, name=name)
        for tag, msg in kids: ET.SubElement(tc, tag, message=msg)
    return ET.ElementTree(root)
F = ("failure", "assert False")
KNOWN = {ID: frozenset({""}), OTHER: frozenset({""})}

class Identity(unittest.TestCase):
    def test_control_the_real_identity_is_authentic_and_caught(self):
        o, e = sw().parse_junit(tree((CLS, NAME, [F]), (CLS, OTHER.split("::")[-1], [])), KNOWN); self.assertEqual((o, e), ({ID: "assertion", OTHER: "pass"}, []))
    def test_a_trailing_newline_on_classname_or_name_is_not_an_identity(self):
        for cn, nm in ((CLS + "\n", NAME), (CLS, NAME + "\n"), (CLS + "\n", NAME + "\n"), (CLS, NAME + "[x]\n"), (CLS + "\r", NAME)):
            with self.subTest(cn=repr(cn[-3:]), nm=repr(nm[-4:])):
                o, e = sw().parse_junit(tree((cn, nm, [F])), KNOWN); self.assertTrue(e); self.assertNotIn(ID, o)
        self.assertIsNone(sw()._identity(CLS + "\n", NAME)); self.assertIsNone(sw()._identity(CLS, NAME + "\n"))
    def test_an_identical_repeated_testcase_entry_is_ambiguous_even_with_the_same_outcome(self):
        o, e = sw().parse_junit(tree((CLS, NAME, [F]), (CLS, NAME, [F])), KNOWN); self.assertTrue([x for x in e if "duplicate testcase entry" in x], e)
        o, e = sw().parse_junit(tree((CLS, NAME, []), (CLS, NAME, [])), KNOWN); self.assertTrue([x for x in e if "duplicate testcase entry" in x], e)
    def test_an_invented_parameter_on_an_unparameterized_method_is_refused_but_a_collected_one_is_accepted(self):
        o, e = sw().parse_junit(tree((CLS, NAME + "[foreign]", [F])), KNOWN); self.assertTrue([x for x in e if "parameter not in the collection" in x], e); self.assertNotIn(ID, o)
        pk = {ID: frozenset({"FileStore", "InMemoryStore"})}
        for p in ("FileStore", "InMemoryStore"):
            o, e = sw().parse_junit(tree((CLS, NAME + "[%s]" % p, [F])), pk); self.assertEqual((o, e), ({ID: "assertion"}, []))
        o, e = sw().parse_junit(tree((CLS, NAME + "[Other]", [F])), pk); self.assertTrue(e)
    def test_genuine_pytest_subtest_representation_is_preserved(self):
        o, e = sw().parse_junit(tree((CLS, NAME, [F, F, F])), KNOWN); self.assertEqual((o, e), ({ID: "assertion"}, []))
        o, e = sw().parse_junit(tree((CLS, NAME + " [m] (i=1)", [F])), KNOWN); self.assertEqual((o, e), ({ID: "assertion"}, []))

class Coverage(unittest.TestCase):
    def run_of(self, *cases):
        t = tree(*cases); o, e, x = sw().parse_junit_full(t, KNOWN); return sw().Run(1, o, e, "", True, x)
    def test_a_mutation_run_that_omits_another_collected_identity_is_not_credited(self):
        S = sw()
        with mock.patch.object(S, "_KNOWN", KNOWN):
            full = self.run_of((CLS, NAME, [F]), (CLS, OTHER.split("::")[-1], []))
            self.assertEqual(S.classify([ID], full, "x")[0], "CAUGHT_INTENDED"); self.assertIsNone(S.coverage_defect(full))
            part = self.run_of((CLS, NAME, [F])); c, d = S.classify([ID], part, "x"); self.assertEqual(c, "INFRA"); self.assertIn("COVERAGE", d)
            self.assertIn("absent", S.clean_run_defect([ID], sw().Run(0, {ID: "pass"}, [], "", True, {(ID, "")})))
    def test_a_parameter_that_did_not_execute_is_a_coverage_gap(self):
        S = sw(); pk = {ID: frozenset({"A", "B"})}
        with mock.patch.object(S, "_KNOWN", pk):
            t = tree((CLS, NAME + "[A]", [F])); o, e, x = S.parse_junit_full(t, pk); self.assertIn("absent", S.coverage_defect(S.Run(1, o, e, "", True, x)))
    def test_without_a_collected_set_there_is_no_coverage_claim(self):
        S = sw()
        with mock.patch.object(S, "_KNOWN", None): self.assertIsNone(S.coverage_defect(S.Run(1, {}, [], "", True, set())))

class ExecutionPopulation(unittest.TestCase):
    S = ("skipped", "skipped by a controlled mutation")
    def test_a_controlled_skip_of_a_different_collected_method_is_not_executed_and_cannot_credit_a_catch(self):
        S = sw(); other = OTHER.split("::")[-1]
        with mock.patch.object(S, "_KNOWN", KNOWN):
            t = tree((CLS, NAME, [F]), (CLS, other, [("skipped", "x")])); o, e, x = S.parse_junit_full(t, KNOWN); run = S.Run(1, o, e, "", True, x)
            self.assertEqual(o[OTHER], "skipped"); self.assertNotIn((OTHER, ""), x); c, d = S.classify([ID], run, "x"); self.assertEqual(c, "INFRA"); self.assertIn("COVERAGE", d)
            self.assertIn("absent", S.clean_run_defect([ID], S.Run(0, {ID: "pass", OTHER: "skipped"}, [], "", True, {(ID, "")})))
    def test_the_set_form_of_the_collection_has_the_same_rule_and_a_full_run_is_still_credited(self):
        S = sw()
        with mock.patch.object(S, "_KNOWN", {ID, OTHER}):
            self.assertIsNotNone(S.coverage_defect(S.Run(1, {ID: "assertion", OTHER: "skipped"}, [], "", True))); self.assertIsNone(S.coverage_defect(S.Run(1, {ID: "assertion", OTHER: "pass"}, [], "", True)))
        with mock.patch.object(S, "_KNOWN", KNOWN):
            o, e, x = S.parse_junit_full(tree((CLS, NAME, [F, F]), (CLS, OTHER.split("::")[-1], [])), KNOWN); self.assertEqual(S.classify([ID], S.Run(1, o, e, "", True, x), "x")[0], "CAUGHT_INTENDED")          # real subtest representation (several failures under one testcase) is still executed
class Collection(unittest.TestCase):
    def test_a_failing_or_empty_collection_command_is_a_table_defect(self):
        S = sw()
        for rc, out in ((2, "x.py::C::t\n"), (1, ""), (0, ""), (0, "no tests ran"), (0, "ERROR tests/x.py\nx.py::C::t")):
            with self.subTest(rc=rc, out=out[:12]):
                with self.assertRaises(S.CollectionFailed): S._parse_collection(rc, out)
    def test_collected_parameter_ids_are_kept_not_stripped(self):
        S = sw(); k = S._parse_collection(0, "tests/trk_stage_a/f.py::C::t_a[FileStore]\ntests/trk_stage_a/f.py::C::t_a[Mem]\ntests/trk_stage_a/f.py::C::t_b\n\n3 tests collected")
        self.assertEqual(k, {"f.py::C::t_a": frozenset({"FileStore", "Mem"}), "f.py::C::t_b": frozenset({""})})
    def test_main_reports_a_collection_failure_as_a_table_defect_and_runs_nothing(self):
        import contextlib, io, sys
        S = sw(); out = io.StringIO()
        def boom(): raise S.CollectionFailed("collection rc=2")
        with mock.patch.object(S, "known_tests", boom), mock.patch.object(S, "git", lambda *a: ""), mock.patch.object(S, "pytest", lambda: self.fail("must not run")), mock.patch.object(sys, "argv", ["sweep"]), contextlib.redirect_stdout(out):
            self.assertEqual(S.main(), 5)
        self.assertIn("SWEEP TABLE DEFECT", out.getvalue()); self.assertIsNone(S._KNOWN)
if __name__ == "__main__": unittest.main()
