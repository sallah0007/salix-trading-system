"""Checks the vector-to-test manifest against the specification table and against the real test files (every named test must exist), and the A4 wording corrections."""
import ast, os, re, unittest
from tests.trk_stage_a import r57_registry_candidate_vector_manifest as M

HERE = os.path.dirname(__file__); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SPEC = os.path.join(ROOT, "docs", "closeout", "TRK-STAGE-A-R57-REGISTRY-CONTRACT-CANDIDATE.md")
MAP_MD = os.path.join(ROOT, "docs", "closeout", "TRK-STAGE-A-R57-TRACKER-CLOSURE-MAP.md")

def spec_ids():
    t = open(SPEC, encoding="utf-8").read(); sec = t[t.index("## 12."):t.index("## 13.")]
    return re.findall(r"^\| ((?:V|W|X|Y|F)-\d+[a-d]?) \|", sec, re.M)

def defined_tests(fname):
    tree = ast.parse(open(os.path.join(HERE, fname), encoding="utf-8").read()); out = set()
    for n in tree.body:
        if isinstance(n, ast.FunctionDef): out.add((None, n.name))
        if isinstance(n, ast.ClassDef):
            for m in n.body:
                if isinstance(m, ast.FunctionDef): out.add((n.name, m.name))
    return out

def exists(ref):
    parts = ref.split("::"); f = parts[0]; cls, name = (None, parts[1]) if len(parts) == 2 else (parts[1], parts[2])
    return os.path.exists(os.path.join(HERE, f)) and (cls, name) in defined_tests(f)

class Manifest(unittest.TestCase):
    def test_manifest_covers_exactly_the_86_spec_vectors(self):
        ids = spec_ids(); self.assertEqual(len(ids), 86); self.assertEqual(len(set(ids)), 86); self.assertEqual(sorted(ids), sorted(M.M))
        by = {p: sum(1 for i in ids if i.startswith(p)) for p in "VWXYF"}; self.assertEqual(by, {"V": 20, "W": 13, "X": 14, "Y": 33, "F": 6})
    def test_every_named_test_exists(self):
        for vid, (status, refs, held) in M.M.items():
            for ref in refs: self.assertTrue(exists(ref), (vid, ref))
        for k, ref in M.A_CONTROLS.items(): self.assertTrue(exists(ref), (k, ref))
    def test_statuses_are_consistent_with_their_evidence(self):
        for vid, (status, refs, held) in M.M.items():
            self.assertIn(status, (M.NEW, M.LEG, M.PART, M.HELD), vid)
            if status in (M.NEW, M.LEG): self.assertTrue(refs and held is None, vid)
            if status == M.PART: self.assertTrue(refs and held and len(held) > 20, vid)                        # the held remainder must be named, precisely
            if status == M.HELD: self.assertTrue(not refs and held and len(held) > 20, vid)
    def test_the_checker_can_fail(self):
        self.assertFalse(exists("test_r57_registry_candidate_codec.py::Primitives::test_this_does_not_exist")); self.assertFalse(exists("no_such_file.py::x")); self.assertNotIn("V-99", spec_ids())
    def test_counts_are_computed_not_asserted_by_hand(self):
        c = {}
        for s, _, _ in M.M.values(): c[s] = c.get(s, 0) + 1
        self.assertEqual(sum(c.values()), 86); self.assertEqual(c, EXPECTED_COUNTS)
    def test_new_status_never_names_a_held_dependency(self):
        for vid, (status, refs, held) in M.M.items():
            if status == M.NEW: self.assertIsNone(held, vid)

EXPECTED_COUNTS = {"EXECUTED_NEW": 38, "EXECUTED_LEGACY": 8, "PARTIAL": 20, "HELD": 20}                                # computed from the manifest at authoring time; changing a status must change this on purpose

PLAN = os.path.join(ROOT, "docs", "closeout", "TRK-STAGE-A-R57-TRACKER-COMPLETION-PLAN.md")
class PlanAndMapReconciliation(unittest.TestCase):
    def test_stale_batch1_rows_are_reconciled(self):
        mp = open(MAP_MD, encoding="utf-8").read()
        self.assertNotIn("is **not** within existing authority until the Manager adopts", mp); self.assertNotRegex(mp, r"\| \(e\) \| adopt, amend or reject the revision 8 specification as the candidate basis")
    def test_health_v2_is_marked_historical_and_v3_operative_where_the_map_cites_it(self):
        mp = open(MAP_MD, encoding="utf-8").read(); v3 = "1paXK6vPORaZ4QtQo3Vv3f49h7w2oHVt1-McSC2g6Bkk"
        for line in mp.splitlines():
            if "1JIJFa4e" in line: self.assertTrue("historical" in line and v3 in line, line[:120])
    def test_plan_is_one_register_with_unique_decision_ids_and_every_cross_reference_resolves(self):
        p = open(PLAN, encoding="utf-8").read(); reg = p[p.index("## 4. Decision register"):p.index("### 4.1")]
        ids = re.findall(r"^\| (D-\d+) \|", reg, re.M); self.assertEqual(ids, ["D-%d" % i for i in range(1, 17)])          # no duplicate and no competing register
        self.assertEqual(len(re.findall(r"^## 4\. Decision register", p, re.M)), 1)
        for ref in set(re.findall(r"\bD-(\d+)\b", p)): self.assertLessEqual(int(ref), 16, ref)
        for e in set(re.findall(r"\b([EM]-\d)\b", p)): self.assertIn("%s " % e, p[p.index("### 4.8"):p.index("## 5.")], e)               # every cited external/Manager id is defined once in 4.8
        spec = open(SPEC, encoding="utf-8").read()
        for sec in ("### 2.2 ", "### 5.5 "): self.assertIn(sec, spec)
    def test_plan_makes_no_completion_percentage(self):
        self.assertNotRegex(open(PLAN, encoding="utf-8").read(), r"\b\d{1,3}\s?%")

class SweepExpectations(unittest.TestCase):
    def test_every_mutation_names_intended_tests_that_exist(self):
        import importlib; sw = importlib.import_module("tests.trk_stage_a.mutation_sweep_r57_registry_candidate")
        names = set()
        for f in sw.TESTS: names |= {n for _, n in defined_tests(f)}
        self.assertGreaterEqual(len(sw.M), 103)
        for name, path, old, new, expected in sw.M:
            self.assertTrue(expected, name); self.assertNotEqual(old, new, name)
            for e in expected: self.assertIn(e, names, (name, e))              # R57 item 5: EXACT test identity (a truncated prefix used to match any longer name)
    def sw(self):
        import importlib; return importlib.import_module("tests.trk_stage_a.mutation_sweep_r57_registry_candidate")
    def mk(self, rc, outcomes, errors=(), have=True): return self.sw().Run(rc, dict(outcomes), list(errors), "", have)
    def test_the_sweep_classifier_can_fail(self):
        sw = self.sw(); T = "t.py::C::test_a"; A = "assertion"
        self.assertEqual(sw.classify([T], self.mk(0, {T: "pass"}))[0], "SURVIVED")
        self.assertEqual(sw.classify([T], self.mk(2, {}))[0], "INFRA")                                     # collection/internal error is not a catch
        self.assertEqual(sw.classify([T], self.mk(1, {T: "pass", "t.py::C::o": A}, ["ERROR x"]))[0], "INFRA")
        self.assertEqual(sw.classify([T], self.mk(1, {T: A}, have=False))[0], "INFRA")                      # no junit report = no evidence
        self.assertEqual(sw.classify([T], self.mk(1, {T: "pass", "t.py::C::o": A}))[0], "CAUGHT_OTHER")
        self.assertEqual(sw.classify([T], self.mk(1, {T: A}))[0], "CAUGHT_INTENDED")
    def test_missing_skipped_substituted_and_wrong_class_evidence_fails_closed(self):
        sw = self.sw(); T = "t.py::C::test_a"; A = "assertion"
        self.assertEqual(sw.classify([T], self.mk(1, {"t.py::D::test_a": A})), ("INFRA", "EVIDENCE_MISSING " + T))           # the same function name in ANOTHER class is a substitution, never a catch
        self.assertEqual(sw.classify([T], self.mk(1, {T: "skipped", "t.py::C::o": A})), ("INFRA", "INTENDED_SKIPPED " + T))
        self.assertEqual(sw.classify([T, "t.py::C::test_b"], self.mk(1, {T: A}))[0], "INFRA")                                 # one intended identity never ran
        self.assertEqual(sw.classify(["t.py::C::test_a"], self.mk(1, {"t.py::C::test_a_longer": A, "t.py::C::test_a": "pass"}))[0], "CAUGHT_OTHER")      # exact identity, not a substring
    def test_the_observed_per_run_kind_must_equal_the_declared_kind_in_both_directions(self):
        from unittest import mock
        sw = self.sw(); T, U = "t.py::C::test_a", "t.py::D::test_a"; A, E = "assertion", "error:TypeError"
        self.assertEqual(sw.classify([T], self.mk(1, {T: E}), "m"), ("KIND_MISMATCH", "observed error, declared assertion: %s (%s)" % (T, E)))           # an escaped exception is not an assertion catch unless declared
        with mock.patch.dict(sw.EXPECTED_KIND, {"m": "error"}):
            self.assertEqual(sw.classify([T], self.mk(1, {T: E}), "m"), ("CAUGHT_INTENDED_BY_DECLARED_ERROR", "error"))
            self.assertEqual(sw.classify([T], self.mk(1, {T: A}), "m")[0], "KIND_MISMATCH")                      # declared an error but it now fails by assertion: the table no longer describes the evidence
        with mock.patch.dict(sw.EXPECTED_KIND, {"m": "both"}):
            self.assertEqual(sw.classify([T, U], self.mk(1, {T: A, U: E}), "m"), ("CAUGHT_INTENDED_BY_DECLARED_ERROR", "both")); self.assertEqual(sw.classify([T, U], self.mk(1, {T: A, U: A}), "m")[0], "KIND_MISMATCH")
        self.assertEqual(sw.classify([T, U], self.mk(1, {T: A, U: E}), "m")[0], "KIND_MISMATCH")                  # mixed outcomes with nothing declared
        self.assertEqual(sw._kind("AssertionError: 1 != 2", ""), "assertion"); self.assertEqual(sw._kind("TypeError: x", ""), "error:TypeError"); self.assertEqual(sw._kind("Failed: DID NOT RAISE <class 'X'>", ""), "assertion")
        self.assertEqual(sw._kind("", "CodecError: boom"), "error:CodecError")
    def test_identities_are_exact_file_class_name_and_a_bare_name_resolves_to_every_backend(self):
        from unittest import mock
        sw = self.sw()
        with mock.patch.object(sw, "_MODULES", {"test_x"}): self.assertEqual(sw._identity("tests.trk_stage_a.test_x.Cls", "test_a[p1]"), "test_x.py::Cls::test_a"); self.assertEqual(sw._identity("tests.trk_stage_a.test_x", "test_a"), "test_x.py::test_a")
        col = {"f.py::InMemoryStore::test_k", "f.py::FileStore::test_k", "f.py::Other::test_kk"}
        self.assertEqual(sw.resolve(["test_k"], col), (["f.py::FileStore::test_k", "f.py::InMemoryStore::test_k"], [])); self.assertEqual(sw.resolve(["test_nope"], col), ([], ["test_nope"]))
    def drive(self, runs, expected=None):
        """Exercises the REAL `main` orchestration over disposable paths with a controlled pytest double (initial run, one mutation run, final run): no real source is mutated."""
        import contextlib, io, os, tempfile, sys
        from unittest import mock
        sw = self.sw(); ID = "test_x.py::C::test_a"; seq = [r(ID) if callable(r) else r for r in runs]
        with tempfile.TemporaryDirectory() as d:
            probe = os.path.join(d, "probe.py"); open(probe, "w").write("VALUE = 1\n"); out = io.StringIO()
            with mock.patch.object(sw, "M", [("probe", probe, "VALUE = 1", "VALUE = 2", ["test_a"])]), mock.patch.object(sw, "known_tests", lambda: {ID}), mock.patch.object(sw, "git", lambda *a: ""), \
                 mock.patch.object(sw, "pytest", lambda: seq.pop(0)), mock.patch.dict(sw.EXPECTED_KIND, expected or {}, clear=True), mock.patch.object(sys, "argv", ["sweep"]), contextlib.redirect_stdout(out):
                rc = sw.main()
            return rc, out.getvalue(), open(probe).read()
    def test_main_requires_the_final_unmutated_run_to_be_valid_evidence(self):
        sw = self.sw(); ID = "test_x.py::C::test_a"; R = sw.Run
        ok = lambda: R(0, {ID: "pass"}, [], "clean", True); caught = lambda: R(1, {ID: "assertion"}, [], "caught", True)
        rc, out, probe = self.drive([ok(), caught(), ok()]); self.assertEqual(rc, 0, out); self.assertIn("1 mutations: 1 caught", out); self.assertEqual(probe, "VALUE = 1\n")                 # control: restored bytes verified
        for name, final in (("report absent", R(0, {}, [], "FINAL REPORT ABSENT", False)), ("identity missing", R(0, {}, [], "no tests", True)), ("identity skipped", R(0, {ID: "skipped"}, [], "skipped", True)),
                            ("identity substituted", R(0, {"test_x.py::D::test_a": "pass"}, [], "other class", True)), ("report errors", R(0, {ID: "pass"}, ["ERROR collection"], "err", True)), ("a failing test", R(1, {ID: "pass", "t.py::X::o": "assertion"}, [], "fail", True)), ("rc 2", R(2, {ID: "pass"}, [], "x", True))):
            with self.subTest(final=name):
                rc, out, probe = self.drive([ok(), caught(), final]); self.assertEqual(rc, 1, name); self.assertIn("FINAL RUN IS NOT CLEAN EVIDENCE", out); self.assertEqual(probe, "VALUE = 1\n")
    def test_main_refuses_an_initial_run_that_is_not_clean_evidence(self):
        sw = self.sw(); ID = "test_x.py::C::test_a"; R = sw.Run
        for name, first in (("report absent", R(0, {}, [], "", False)), ("identity missing", R(0, {}, [], "", True)), ("skipped", R(0, {ID: "skipped"}, [], "", True)), ("failing", R(1, {ID: "assertion"}, [], "", True))):
            with self.subTest(first=name): rc, out, probe = self.drive([first]); self.assertEqual(rc, 3, name)
    def test_classify_treats_absent_or_malformed_evidence_as_infra_before_survived(self):
        sw = self.sw(); ID = "t.py::C::test_a"; R = sw.Run
        self.assertEqual(sw.classify([ID], R(0, {}, [], "", False))[0], "INFRA"); self.assertEqual(sw.classify([ID], R(0, {}, [], "", True))[0], "INFRA"); self.assertEqual(sw.classify([ID], R(0, {ID: "skipped"}, [], "", True))[0], "INFRA")
        self.assertEqual(sw.classify([ID], R(0, {ID: "pass"}, ["ERROR x"], "", True))[0], "INFRA"); self.assertEqual(sw.classify([ID], R(0, {ID: "pass"}, [], "", True))[0], "SURVIVED")      # only a VALID all-pass report is a survivor
    def test_a_mutation_run_with_a_missing_report_is_infra_and_fails_the_sweep(self):
        sw = self.sw(); ID = "test_x.py::C::test_a"; R = sw.Run; ok = R(0, {ID: "pass"}, [], "clean", True)
        rc, out, probe = self.drive([ok, R(1, {}, [], "no report", False), ok]); self.assertEqual(rc, 1); self.assertIn("INFRA", out); self.assertEqual(probe, "VALUE = 1\n")
    def test_junit_identities_must_be_authentic_and_outcomes_unambiguous(self):
        import xml.etree.ElementTree as ET
        from unittest import mock
        sw = self.sw()
        def tree(*cases):
            root = ET.Element("testsuite")
            for cn, name, kids in cases:
                tc = ET.SubElement(root, "testcase", classname=cn, name=name)
                for tag, msg in kids: ET.SubElement(tc, tag, message=msg)
            return ET.ElementTree(root)
        P = "tests.trk_stage_a.test_x."; F = ("failure", "AssertionError: 1 != 2"); E = ("failure", "KeyError: 'x'"); known = {"test_x.py::C::test_a", "test_x.py::C::test_b"}
        with mock.patch.object(sw, "_MODULES", {"test_x"}):
            ok, err = sw.parse_junit(tree((P + "C", "test_a", [F, F]), (P + "C", "test_b", [])), known); self.assertEqual((ok, err), ({"test_x.py::C::test_a": "assertion", "test_x.py::C::test_b": "pass"}, []))      # real forms: several failing subtests under one plain name
            ok, err = sw.parse_junit(tree((P + "C", "test_a[p1]", [F]), (P + "C", "test_a [m] (i=1)", [F])), known); self.assertEqual((ok, err), ({"test_x.py::C::test_a": "assertion"}, []))      # real parameter and subtest forms resolve to the same test
            self.assertEqual(sw.parse_junit(tree((P + "C", "test_a", [F, E])), known)[0], {"test_x.py::C::test_a": "error:KeyError"})                                                              # one escaped exception makes the test an error kind
            for name, cases in (("alien classname aliasing the real one", [("alien.test_x.C", "test_a", [F])]), ("suffix after the name", [(P + "C", "test_a other", [F])]), ("unknown module", [("tests.trk_stage_a.test_y.C", "test_a", [F])]),
                                ("skipped then failure in ONE testcase", [(P + "C", "test_a", [("skipped", "s"), F])]), ("failure then skipped", [(P + "C", "test_a", [F, ("skipped", "s")])]), ("setup error with a failure", [(P + "C", "test_a", [("error", "x"), F])]),
                                ("identity not collected", [(P + "C", "test_zzz", [F])]), ("two entries, different outcomes", [(P + "C", "test_a", [F]), (P + "C", "test_a", [])])):
                with self.subTest(case=name):
                    ok, err = sw.parse_junit(tree(*cases), known); self.assertTrue(err, name); self.assertFalse(any(v == "assertion" for v in ok.values()) and name.startswith(("alien", "suffix", "skipped", "failure then")), (name, ok))
    def test_an_ambiguous_testcase_is_never_credited_as_a_catch(self):
        sw = self.sw(); ID = "test_x.py::C::test_a"; R = sw.Run
        self.assertEqual(sw.classify([ID], R(1, {}, ["ERROR ambiguous outcome (skipped together with another result) " + ID], "", True))[0], "INFRA")
        self.assertEqual(sw.classify([ID], R(1, {ID: "assertion"}, ["ERROR unauthentic test identity 'alien.test_x.C' 'test_a'"], "", True))[0], "INFRA")
    def test_a_clean_run_must_contain_every_collected_test(self):
        from unittest import mock
        sw = self.sw(); ID = "test_x.py::C::test_a"; R = sw.Run
        with mock.patch.object(sw, "_KNOWN", frozenset({ID, "test_x.py::C::test_b"})): self.assertIn("collected tests absent", sw.clean_run_defect([ID], R(0, {ID: "pass"}, [], "", True))); self.assertIsNone(sw.clean_run_defect([ID], R(0, {ID: "pass", "test_x.py::C::test_b": "pass"}, [], "", True)))
    def test_every_expected_kind_entry_names_a_real_mutation_with_a_non_default_kind(self):
        sw = self.sw(); self.assertEqual(sorted(set(sw.EXPECTED_KIND) - {m[0] for m in sw.M}), []); self.assertTrue(set(sw.EXPECTED_KIND.values()) <= {"error", "both"})

class SpecAndMapWording(unittest.TestCase):
    def test_closure_map_labels_and_pointer(self):
        spec = open(SPEC, encoding="utf-8").read(); mp = open(MAP_MD, encoding="utf-8").read()
        self.assertNotRegex(spec, r"TRACKER-CLOSURE-MAP\.md`, section 8\b"); self.assertRegex(spec, r"TRACKER-CLOSURE-MAP\.md`, section 9\b")
        self.assertNotIn("code-complete", mp.lower())
        self.assertIn("PORTS_ONLY", mp); self.assertRegex(mp, r"ports and synthetic doubles")
    def test_spec_states_fork_before_stale_and_no_ancestry_claim(self):
        spec = open(SPEC, encoding="utf-8").read()
        for needle in ("before choosing STALE", "neither establishes ancestry", "BASIS_FORK", "Hash recomputation is **not** authentication", "canonical content-request bytes"): self.assertIn(needle, spec, needle)
        self.assertNotIn("canonical_request_bytes", spec)

if __name__ == "__main__": unittest.main()
