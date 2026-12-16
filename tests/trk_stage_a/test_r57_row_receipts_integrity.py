"""R58 receipt integrity (Manager 13 Dec): a dated receipt is valid only if its raw JUnit report is tied to real file/test identities and is internally consistent. Pins the REJECTION of malformed, foreign, duplicate, nameless and inconsistent evidence, the legitimate parameterization/subtest/skip cases,
regeneration parity of the committed receipt from the committed raw report, and the staleness detection. SYNTHETIC reports for the controls; the committed receipt is CODER_AUTHORED_EXECUTION, not independent execution and not an acceptance."""
import hashlib, importlib.util, json, pathlib, shutil, subprocess, sys, tempfile, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("rr13", str(ROOT / "tools" / "r57_row_receipts.py")); RR = importlib.util.module_from_spec(spec); sys.modules["rr13"] = RR; spec.loader.exec_module(RR)
def case(cls, name, kind=None): return '<testcase classname="%s" name="%s" time="0.0">%s</testcase>' % (cls, name, {"fail": '<failure message="x"/>', "error": '<error message="x"/>', "skip": '<skipped message="s"/>', None: ""}[kind])
def suite(cases, tests=None, failures=0, errors=0, skipped=0):
    n = len(cases) if tests is None else tests
    return '<?xml version="1.0"?><testsuites><testsuite name="pytest" errors="%d" failures="%d" skipped="%d" tests="%d" timestamp="2026-12-14T12:00:00+11:00">%s</testsuite></testsuites>' % (errors, failures, skipped, n, "".join(cases))
def collect_txt(ids, n=None): return "\n".join(ids) + "\n\n%d tests collected in 0.01s\n" % (len(ids) if n is None else n)
def git(d, *a): return subprocess.run(["git", "-C", str(d)] + list(a), capture_output=True, check=True, text=True).stdout.strip()
class Controls(unittest.TestCase):
    def setUp(self):
        self.d = pathlib.Path(tempfile.mkdtemp()); (self.d / "tests" / "x").mkdir(parents=True); (self.d / "tests" / "x" / "test_a.py").write_text("def test_a(): pass\n"); (self.d / "tests" / "x" / "test_b.py").write_text("def test_b(): pass\n")
    def tearDown(self): shutil.rmtree(self.d)
    def load(self, xml):
        p = self.d / "r.xml"; p.write_text(xml); return RR.load(p, self.d)
    def bad(self, xml, frag):
        got = None
        try: self.load(xml)
        except RR.Invalid as e: got = "INVALID:" + str(e)
        except Exception as e: got = "ESCAPED_AS_%s_NOT_A_TYPED_REJECTION: %s" % (type(e).__name__, e)      # recorded OUTSIDE the except block so the failure is a plain assertion, not a chained exception
        self.assertTrue(got is not None and got.startswith("INVALID:") and frag in got, got or "DID_NOT_RAISE " + frag)
    def test_a_valid_report_maps_cases_to_files_and_counts_pass_skip_fail(self):
        f = self.load(suite([case("tests.x.test_a", "test_one"), case("tests.x.test_a.TestC", "test_two", "skip"), case("tests.x.test_b", "test_three", "fail")], failures=1, skipped=1))
        self.assertEqual({k: (v["passed"], v["skipped"], v["failed"]) for k, v in f.items()}, {"tests/x/test_a.py": (1, 1, 0), "tests/x/test_b.py": (0, 0, 1)})
    def test_parameterized_names_stay_distinct_and_are_all_counted(self):
        f = self.load(suite([case("tests.x.test_a", "test_p[1]"), case("tests.x.test_a", "test_p[2]"), case("tests.x.test_a", "test_p[True]")])); self.assertEqual(f["tests/x/test_a.py"]["passed"], 3)
    def test_a_duplicated_testcase_is_rejected_not_counted_twice(self):
        self.bad(suite([case("tests.x.test_a", "test_one"), case("tests.x.test_a", "test_one")]), "DUPLICATE_TESTCASE")
    def test_a_nameless_or_classless_case_is_rejected_not_counted_as_passed(self):
        self.bad(suite([case("tests.x.test_a", "")]), "WITHOUT_NAME"); self.bad(suite([case("", "test_one")]), "WITHOUT_NAME")
    def test_a_foreign_classname_is_rejected(self):
        self.bad(suite([case("tests.other.test_zzz", "test_one")]), "FOREIGN_CLASSNAME")
    def test_inconsistent_suite_totals_are_rejected_each_way(self):
        c = [case("tests.x.test_a", "t1"), case("tests.x.test_a", "t2", "fail")]
        self.bad(suite(c, failures=0), "INCONSISTENT_TOTALS"); self.bad(suite(c, failures=1, skipped=1), "INCONSISTENT_TOTALS"); self.bad(suite(c, tests=1, failures=1), "INCONSISTENT_TOTALS")      # a suite that lists FEWER tests than there are cases
        self.bad(suite(c, failures=1, errors=1), "INCONSISTENT_TOTALS")
    def test_passed_subtests_are_the_only_allowed_surplus_and_are_recorded_not_attributed(self):
        f = self.load(suite([case("tests.x.test_a", "t1")], tests=4)); self.assertEqual(f.unlisted_subtests, 3)
    def test_empty_malformed_and_attribute_garbage_are_rejected(self):
        self.bad(suite([]), "NO_TESTCASE"); self.bad("<testsuites>", "MALFORMED_XML"); self.bad("<foo/>", "NO_TESTSUITE")
        self.bad('<testsuites><testsuite tests="x" failures="0" errors="0" skipped="0">' + case("tests.x.test_a", "t") + "</testsuite></testsuites>", "MALFORMED_SUITE_ATTRIBUTE")
    def test_a_classname_naming_a_real_source_module_or_a_non_test_file_is_rejected(self):
        (self.d / "stage_a").mkdir(); (self.d / "stage_a" / "m.py").write_text("X = 1\n"); (self.d / "tests" / "x" / "helper.py").write_text("def test_h(): pass\n")
        self.bad(suite([case("stage_a.m.Fake", "test_invented")]), "NOT_A_TEST_FILE"); self.bad(suite([case("tests.x.helper", "test_h")]), "NOT_A_TEST_FILE")
    def test_collection_binding_rejects_an_invented_method_and_a_collected_but_unexecuted_test(self):
        ok = ["tests/x/test_a.py::test_one", "tests/x/test_a.py::TestC::test_two"]
        f = RR.load(self._w(suite([case("tests.x.test_a", "test_one"), case("tests.x.test_a.TestC", "test_two")])), self.d, ok); self.assertEqual(f["tests/x/test_a.py"]["passed"], 2)
        for xml, frag in ((suite([case("tests.x.test_a", "test_one"), case("tests.x.test_a.TestC", "test_two"), case("tests.x.test_a", "test_invented")]), "EXECUTED_NOT_COLLECTED"), (suite([case("tests.x.test_a", "test_one")]), "COLLECTED_NOT_EXECUTED"),
                          (suite([case("tests.x.test_a", "test_one"), case("tests.x.test_a.Other", "test_two")]), "EXECUTED_NOT_COLLECTED")):
            with self.assertRaises(RR.Invalid) as c: RR.load(self._w(xml), self.d, ok)
            self.assertIn(frag, str(c.exception))
    def _w(self, xml): p = self.d / "r.xml"; p.write_text(xml); return p
    def test_the_collected_list_rejects_duplicates_foreign_lines_a_missing_or_disagreeing_summary(self):
        def bad(txt, frag):
            (self.d / "c.txt").write_text(txt)
            got = None
            try: RR.parse_collected(self.d / "c.txt")
            except RR.Invalid as e: got = "INVALID:" + str(e)
            except Exception as e: got = "ESCAPED_AS_%s_NOT_A_TYPED_REJECTION: %s" % (type(e).__name__, e)
            self.assertTrue(got is not None and got.startswith("INVALID:") and frag in got, got or "DID_NOT_RAISE " + frag)
        bad(collect_txt(["tests/x/test_a.py::t", "tests/x/test_a.py::t"]), "DUPLICATE_COLLECTED"); bad(collect_txt(["stage_a/m.py::t"]), "FOREIGN_COLLECT_LINE"); bad(collect_txt(["tests/x/test_a.py::t"], n=2), "COLLECT_SUMMARY_DISAGREES"); bad("tests/x/test_a.py::t\n", "COLLECT_SUMMARY_MISSING")
        (self.d / "c.txt").write_text(collect_txt(["tests/x/test_a.py::t", "tests/x/test_a.py::u"])); self.assertEqual(RR.parse_collected(self.d / "c.txt"), ["tests/x/test_a.py::t", "tests/x/test_a.py::u"])
    def _repo(self, test_a="def test_a(): pass\n"):
        d = self.d; git(d, "init", "-q", "."); (d / "stage_a").mkdir(exist_ok=True); (d / "stage_a" / "m.py").write_text("X = 1\n"); (d / "tests" / "x" / "test_a.py").write_text(test_a)
        git(d, "add", "-A"); git(d, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "c1"); return git(d, "rev-parse", "HEAD")
    def _built(self, cases, skipped=0, tests=None, test_a="def test_a(): pass\n", pytest_version="9.1.1"):
        head = self._repo(test_a); xml = self._w(suite(cases, skipped=skipped, tests=tests)); ids = ["tests/x/test_a.py::" + __import__("re").search(r' name="([^"]+)"', c).group(1) for c in cases]
        col = self.d / "c.txt"; col.write_text(collect_txt(ids)); rc = RR.build(xml, col, head, "r.xml", self.d, date="2026-12-14", pytest_version=pytest_version); return head, xml, col, rc      # R100: these synthetic suites carry no timestamp, so the date is explicit (build fails closed without one; test_r100_receipts covers the derived date)
    def test_build_ties_identities_blobs_command_and_commit_and_verify_reproduces_it(self):
        head, xml, col, rc = self._built([case("tests.x.test_a", "t1"), case("tests.x.test_a", "t2", "skip")], skipped=1)
        self.assertEqual((rc["unlisted_passed_subtests"], rc["totals"], rc["argv"][:4], rc["junit_path"]), (0, {"passed": 1, "skipped": 1, "failed": 0}, ["python", "-B", "-m", "pytest"], "r.xml")); self.assertEqual(rc["command"], " ".join(rc["argv"]))
        self.assertEqual(RR.verify(rc, xml, col, self.d), []); self.assertEqual(RR.staleness(rc, self.d), [])
    def test_verify_detects_each_tamper_of_counts_identities_skips_files_surplus_command_and_reports(self):
        head, xml, col, rc = self._built([case("tests.x.test_a", "t1"), case("tests.x.test_a", "t2", "skip")], skipped=1)
        def tamper(f):
            t = json.loads(json.dumps(rc)); f(t)
            out = esc = None
            try: out = RR.verify(t, xml, col, self.d)
            except Exception as e: esc = "VERIFY_ESCAPED_AS_%s: %s" % (type(e).__name__, e)      # a tampered receipt is reported, never an untyped crash
            self.assertIsNone(esc, esc); return out
        self.assertIn("COUNTS_DIFFER:tests/x/test_a.py", tamper(lambda t: t["files"]["tests/x/test_a.py"].update(passed=2))); self.assertIn("IDENTITIES_DIFFER:tests/x/test_a.py", tamper(lambda t: t["files"]["tests/x/test_a.py"].update(ids_sha256="0" * 64)))
        self.assertIn("SKIPS_DIFFER:tests/x/test_a.py", tamper(lambda t: t["files"]["tests/x/test_a.py"].update(skipped_ids=[]))); self.assertIn("SUBTEST_SURPLUS_DIFFERS", tamper(lambda t: t.update(unlisted_passed_subtests=5)))
        self.assertTrue(any(w.startswith("FILE_SET_DIFFERS") for w in tamper(lambda t: t["files"].pop("tests/x/test_a.py"))))
        self.assertIn("COMMAND_DIFFERS_FROM_THE_CANONICAL_ONE", tamper(lambda t: t.update(argv=t["argv"] + ["-x"], command=" ".join(t["argv"] + ["-x"])))); self.assertIn("COMMAND_DIFFERS_FROM_THE_CANONICAL_ONE", tamper(lambda t: t.update(command="something else")))
        self.assertIn("COLLECT_COMMAND_DIFFERS_FROM_THE_CANONICAL_ONE", tamper(lambda t: t.update(collect_argv=["python"]))); self.assertIn("COLLECTED_COUNT_DIFFERS", tamper(lambda t: t.update(collected=7))); self.assertEqual(tamper(lambda t: t.pop("argv")), ["RECEIPT_FIELD_MISSING:argv"])
        xml.write_text(suite([case("tests.x.test_a", "t1"), case("tests.x.test_a", "t2")])); self.assertIn("JUNIT_SHA256_DIFFERS", RR.verify(rc, xml, col, self.d))
        xml.write_text(suite([case("tests.x.test_a", "t1"), case("tests.x.test_a", "t2", "skip")], skipped=1)); col.write_text(collect_txt(["tests/x/test_a.py::t1"])); self.assertIn("COLLECT_SHA256_DIFFERS", RR.verify(rc, xml, col, self.d))
    def test_the_tested_commit_is_tied_to_the_tested_files_and_the_code_digest_and_a_wrong_or_unknown_head_is_rejected(self):
        head, xml, col, rc = self._built([case("tests.x.test_a", "t1")]); (self.d / "tests" / "x" / "test_a.py").write_text("def test_a(): assert 1\n"); (self.d / "stage_a" / "m.py").write_text("X = 2\n"); git(self.d, "add", "-A"); git(self.d, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "c2"); h2 = git(self.d, "rev-parse", "HEAD")
        self.assertEqual(RR.verify(rc, xml, col, self.d), [])      # the receipt still names c1 and c1 still has exactly those blobs
        t = json.loads(json.dumps(rc)); t["runtime_head"] = h2; w = RR.verify(t, xml, col, self.d); self.assertIn("BLOB_AT_RUNTIME_HEAD_DIFFERS:tests/x/test_a.py", w); self.assertIn("CODE_DIGEST_AT_RUNTIME_HEAD_DIFFERS", w)      # a receipt claiming the later commit is refused
        t["runtime_head"] = "0" * 40; self.assertTrue(any(x.startswith("RUNTIME_HEAD_NOT_VERIFIABLE") for x in RR.verify(t, xml, col, self.d)))
        self.assertEqual(RR.staleness(rc, self.d), ["FILE_CHANGED:tests/x/test_a.py", "CODE_DIGEST_DIFFERS"]); (self.d / "tests" / "x" / "test_a.py").unlink(); self.assertIn("FILE_GONE:tests/x/test_a.py", RR.staleness(rc, self.d))
    def test_a_surplus_of_passed_subtests_needs_subtest_support_and_a_subtest_source_and_is_never_counted_as_passed(self):
        head, xml, col, rc = self._built([case("tests.x.test_a", "t1")], tests=4, test_a="def test_a(subtests):\n    with subtests.test(i=1): pass\n"); self.assertEqual((rc["unlisted_passed_subtests"], rc["totals"]["passed"]), (3, 1)); self.assertEqual(RR.verify(rc, xml, col, self.d), [])
        t = json.loads(json.dumps(rc)); t["pytest"] = "8.4.0"; self.assertIn("SURPLUS_WITHOUT_SUBTEST_SUPPORT_OR_SOURCE", RR.verify(t, xml, col, self.d))      # an older pytest has no subtests: an arbitrary surplus is not credited
    def _fresh_build(self, **k):
        d2 = pathlib.Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, d2); (d2 / "tests" / "x").mkdir(parents=True); old = self.d; self.d = d2
        try: return self._built([case("tests.x.test_a", "t1")], **k)
        finally: self.d = old
    def test_a_surplus_with_no_subtest_source_in_any_tested_file_is_rejected_at_build(self):
        with self.assertRaises(RR.Invalid) as c: self._fresh_build(tests=4, test_a="def test_a(): pass\n")
        self.assertIn("SURPLUS_WITHOUT_SUBTEST_SUPPORT_OR_SOURCE", str(c.exception))
class Committed(unittest.TestCase):
    def setUp(self): self.rc = json.load(open(ROOT / "tools" / "r57_row_receipts_13dec.json")); self.raw = ROOT / "tools" / "evidence" / "r57_row_receipts_13dec.junit.xml"; self.col = ROOT / "tools" / "evidence" / "r57_row_receipts_13dec.collect.txt"
    def test_the_committed_receipt_is_exactly_what_the_committed_raw_report_says(self):
        import subprocess
        have = subprocess.run(["git", "cat-file", "-e", self.rc["runtime_head"] + "^{commit}"], cwd=ROOT, capture_output=True).returncode == 0
        full = RR.verify(self.rc, self.raw, self.col, ROOT)      # raw JUnit + raw collection + command + tested commit
        if have: self.assertEqual(full, [])
        else:      # a SHALLOW checkout (the hosted job fetches depth 1) cannot hold the tested commit: the ONLY allowed difference is the typed, named limit, and everything not needing the commit must still re-derive exactly
            self.assertEqual(subprocess.run(["git", "rev-parse", "--is-shallow-repository"], cwd=ROOT, capture_output=True, text=True).stdout.strip(), "true")
            self.assertEqual(len(full), 1); self.assertTrue(full[0].startswith("RUNTIME_HEAD_NOT_VERIFIABLE:"), full)
            self.assertEqual(RR.verify(self.rc, self.raw, self.col, ROOT, git=False), [])
    def test_the_committed_receipt_is_current_for_this_checkout_and_records_its_command_and_environment(self):
        self.assertEqual(RR.staleness(self.rc, ROOT), []); self.assertTrue(all(self.rc.get(k) for k in ("command", "argv", "python", "pytest", "platform", "runtime_head", "date", "junit_sha256", "collect_sha256", "code_digest")))
    def test_no_collected_file_is_zero_passed_and_the_only_skip_is_the_named_one(self):
        zero = [f for f, v in self.rc["files"].items() if v["passed"] == 0]; self.assertEqual(zero, [])
        skips = {i for v in self.rc["files"].values() for i in v["skipped_ids"]}; self.assertEqual(len(skips), self.rc["totals"]["skipped"]); self.assertTrue(all("test_r57_r06_pa_edit" in i for i in skips), skips)
    def test_the_receipt_claims_the_actual_totals_of_the_raw_report_and_the_dated_clarification_of_the_earlier_count_holds(self):
        import xml.etree.ElementTree as ET
        cases = list(ET.parse(self.raw).getroot().iter("testcase")); sk = [c for c in cases if c.find("skipped") is not None]
        self.assertEqual((len(cases), len(cases) - len(sk), len(sk)), (self.rc["totals"]["passed"] + self.rc["totals"]["skipped"], self.rc["totals"]["passed"], self.rc["totals"]["skipped"])); self.assertEqual(self.rc["collected"], len(cases))
        self.assertEqual((self.rc["totals"]["passed"], self.rc["totals"]["skipped"], self.rc["totals"]["failed"]), (len(cases) - len(sk), len(sk), 0))
        reg = (ROOT / "docs/closeout/TRK-STAGE-A-APPROVAL-AND-CURRENTNESS.md").read_text(); self.assertIn("1432 distinct testcases = 1431 passed + 1 skipped", reg); self.assertIn("209 surplus passed subtests", reg)      # the dated clarification of the d202aae count (the earlier prose said 1430)
    def test_the_tr06_receipt_includes_the_lineage_recheck_review_file(self):
        import csv; rows = {r["row"]: r for r in csv.DictReader(open(ROOT / "docs/closeout/TRK-STAGE-A-R57-TRACKER-CLOSURE-MAP.csv"))}
        self.assertIn("tests/trk_stage_a/test_r57_tr06_lineage_recheck_review.py", rows["TR-06"]["test_files_at_head"]); self.assertIn("tests/trk_stage_a/test_r57_tr06_lineage_recheck_review.py", self.rc["files"])
        self.assertIn("3 files", rows["TR-06"]["test_receipt_13dec"])   # R101 (dated 2026-12-16): was "2 files"; the R101 causal test file is now a pointer for TR-06 (a pointer added, no expectation relaxed)
if __name__ == "__main__": unittest.main()
