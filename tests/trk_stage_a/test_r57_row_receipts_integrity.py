"""R58 receipt integrity (Manager 13 Dec): a dated receipt is valid only if its raw JUnit report is tied to real file/test identities and is internally consistent. Pins the REJECTION of malformed, foreign, duplicate, nameless and inconsistent evidence, the legitimate parameterization/subtest/skip cases,
regeneration parity of the committed receipt from the committed raw report, and the staleness detection. SYNTHETIC reports for the controls; the committed receipt is CODER_AUTHORED_EXECUTION, not independent execution and not an acceptance."""
import hashlib, importlib.util, json, pathlib, shutil, sys, tempfile, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("rr13", str(ROOT / "tools" / "r57_row_receipts.py")); RR = importlib.util.module_from_spec(spec); sys.modules["rr13"] = RR; spec.loader.exec_module(RR)
def case(cls, name, kind=None): return '<testcase classname="%s" name="%s" time="0.0">%s</testcase>' % (cls, name, {"fail": '<failure message="x"/>', "error": '<error message="x"/>', "skip": '<skipped message="s"/>', None: ""}[kind])
def suite(cases, tests=None, failures=0, errors=0, skipped=0):
    n = len(cases) if tests is None else tests
    return '<?xml version="1.0"?><testsuites><testsuite name="pytest" errors="%d" failures="%d" skipped="%d" tests="%d">%s</testsuite></testsuites>' % (errors, failures, skipped, n, "".join(cases))
class Controls(unittest.TestCase):
    def setUp(self):
        self.d = pathlib.Path(tempfile.mkdtemp()); (self.d / "tests" / "x").mkdir(parents=True); (self.d / "tests" / "x" / "test_a.py").write_text("def test_a(): pass\n"); (self.d / "tests" / "x" / "test_b.py").write_text("def test_b(): pass\n")
    def tearDown(self): shutil.rmtree(self.d)
    def load(self, xml):
        p = self.d / "r.xml"; p.write_text(xml); return RR.load(p, self.d)
    def bad(self, xml, frag):
        with self.assertRaises(RR.Invalid) as c: self.load(xml)
        self.assertIn(frag, str(c.exception))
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
    def test_build_ties_identities_blobs_and_digest_and_verify_reproduces_it_and_detects_each_tamper(self):
        (self.d / "stage_a").mkdir(); (self.d / "stage_a" / "m.py").write_text("X = 1\n"); xml = self.d / "r.xml"; xml.write_text(suite([case("tests.x.test_a", "t1"), case("tests.x.test_b", "t2", "skip")], skipped=1))
        rc = RR.build(xml, "deadbeef", "cmd", self.d); self.assertEqual(rc["unlisted_passed_subtests"], 0); self.assertEqual(rc["totals"], {"passed": 1, "skipped": 1, "failed": 0}); self.assertEqual(RR.verify(rc, xml, self.d), []); self.assertEqual(RR.staleness(rc, self.d), [])
        t = json.loads(json.dumps(rc)); t["files"]["tests/x/test_a.py"]["passed"] = 2; self.assertIn("COUNTS_DIFFER:tests/x/test_a.py", RR.verify(t, xml, self.d))
        t = json.loads(json.dumps(rc)); t["files"]["tests/x/test_a.py"]["ids_sha256"] = "0" * 64; self.assertIn("IDENTITIES_DIFFER:tests/x/test_a.py", RR.verify(t, xml, self.d))
        t = json.loads(json.dumps(rc)); t["files"]["tests/x/test_b.py"]["skipped_ids"] = []; self.assertIn("SKIPS_DIFFER:tests/x/test_b.py", RR.verify(t, xml, self.d))
        t = json.loads(json.dumps(rc)); t["unlisted_passed_subtests"] = 5; self.assertIn("SUBTEST_SURPLUS_DIFFERS", RR.verify(t, xml, self.d))
        t = json.loads(json.dumps(rc)); del t["files"]["tests/x/test_b.py"]; self.assertTrue(any(w.startswith("FILE_SET_DIFFERS") for w in RR.verify(t, xml, self.d)))
        xml.write_text(suite([case("tests.x.test_a", "t1"), case("tests.x.test_b", "t2")])); self.assertIn("JUNIT_SHA256_DIFFERS", RR.verify(rc, xml, self.d))
        xml.write_text(suite([case("tests.x.test_a", "t1"), case("tests.x.test_b", "t2", "skip")], skipped=1))
        (self.d / "tests" / "x" / "test_a.py").write_text("def test_a(): assert 1\n"); self.assertEqual(RR.staleness(rc, self.d), ["FILE_CHANGED:tests/x/test_a.py"])
        (self.d / "stage_a" / "m.py").write_text("X = 2\n"); self.assertIn("CODE_DIGEST_DIFFERS", RR.staleness(rc, self.d)); (self.d / "tests" / "x" / "test_b.py").unlink(); self.assertIn("FILE_GONE:tests/x/test_b.py", RR.staleness(rc, self.d))
class Committed(unittest.TestCase):
    def setUp(self): self.rc = json.load(open(ROOT / "tools" / "r57_row_receipts_13dec.json")); self.raw = ROOT / "tools" / "evidence" / "r57_row_receipts_13dec.junit.xml"
    def test_the_committed_receipt_is_exactly_what_the_committed_raw_report_says(self): self.assertEqual(RR.verify(self.rc, self.raw, ROOT), [])
    def test_the_committed_receipt_is_current_for_this_checkout_and_records_its_command_and_environment(self):
        self.assertEqual(RR.staleness(self.rc, ROOT), []); self.assertTrue(all(self.rc.get(k) for k in ("command", "python", "pytest", "platform", "runtime_head", "date", "junit_sha256", "code_digest")))
    def test_no_collected_file_is_zero_passed_and_the_only_skip_is_the_named_one(self):
        zero = [f for f, v in self.rc["files"].items() if v["passed"] == 0]; self.assertEqual(zero, [])
        skips = {i for v in self.rc["files"].values() for i in v["skipped_ids"]}; self.assertEqual(len(skips), self.rc["totals"]["skipped"]); self.assertTrue(all("test_r57_r06_pa_edit" in i for i in skips), skips)
    def test_the_tr06_receipt_includes_the_lineage_recheck_review_file(self):
        import csv; rows = {r["row"]: r for r in csv.DictReader(open(ROOT / "docs/closeout/TRK-STAGE-A-R57-TRACKER-CLOSURE-MAP.csv"))}
        self.assertIn("tests/trk_stage_a/test_r57_tr06_lineage_recheck_review.py", rows["TR-06"]["test_files_at_head"]); self.assertIn("tests/trk_stage_a/test_r57_tr06_lineage_recheck_review.py", self.rc["files"])
        self.assertIn("2 files", rows["TR-06"]["test_receipt_13dec"])
if __name__ == "__main__": unittest.main()
