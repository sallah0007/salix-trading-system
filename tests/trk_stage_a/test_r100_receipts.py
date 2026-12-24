"""R100 item 16 (S3; B18 B24 TR-09; CODER_AUTHORED_EXECUTION; receipt bookkeeping only; no readiness claim).
FOUND: 55 of 62 closure-receipt cells carried the date `2026-12-14`, which was the DEFAULT argument of `tools/r57_row_receipts.build` and not the execution date: the raw R99 JUnit says `2026-12-16T13:53:10+11:00`. R100: the receipt date is DERIVED from the raw suite's own timestamp (`junit_timestamp`), an explicit date that disagrees is refused, the timestamp is part of the receipt and is re-validated by `verify`, and `date_findings` reports a historical receipt (no timestamp field) without rewriting it: the R99 receipt still verifies against its own raw report and its wrong date is NAMED, never silently fixed."""
import hashlib, json, os, pathlib, subprocess, sys, tempfile, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "tools"))
import r57_row_receipts as RR
R99 = "490264e0732d0022ad6511fcda09495a03e36e0c"
def git_show(path): return subprocess.run(["git", "show", "%s:%s" % (R99, path)], cwd=ROOT, capture_output=True, check=True).stdout
JUNIT = '<?xml version="1.0"?><testsuites><testsuite name="pytest" errors="0" failures="0" skipped="0" tests="1" time="0.1" timestamp="%s"><testcase classname="tests.trk_stage_a.test_tiny" name="test_a" time="0.01"/></testsuite></testsuites>'
class Dates(unittest.TestCase):
    def repo(self, td, ts):
        r = pathlib.Path(td) / "r"; (r / "tests" / "trk_stage_a").mkdir(parents=True); (r / "tests" / "trk_stage_a" / "test_tiny.py").write_text("def test_a(): pass\n"); (r / "j.xml").write_text(JUNIT % ts); (r / "c.txt").write_text("tests/trk_stage_a/test_tiny.py::test_a\n\n1 test collected\n")
        run = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=r, capture_output=True, text=True, check=True).stdout.strip(); run("init", "-q"); run("add", "-A"); run("commit", "-qm", "x"); return r, run("rev-parse", "HEAD")
    def build(self, td, ts, **k):
        r, head = self.repo(td, ts); keep = RR.code_digest_at; RR.code_digest_at = lambda h, root=None: "d" * 64
        try: return RR.build(r / "j.xml", r / "c.txt", head, "j.xml", root=r, pytest_version="9.0", **k), r
        finally: RR.code_digest_at = keep
    def test_1_the_date_is_derived_from_the_raw_suite_an_explicit_wrong_date_is_refused_and_verify_checks_it(self):
        with tempfile.TemporaryDirectory() as td:
            rc, r = self.build(td, "2026-12-16T13:53:10.492816+11:00"); self.assertEqual((rc["date"], rc["junit_timestamp"]), ("2026-12-16", "2026-12-16T13:53:10.492816+11:00")); self.assertEqual(RR.date_findings(rc, r / "j.xml"), [])
            self.assertEqual(RR.verify(rc, r / "j.xml", r / "c.txt", root=r, git=False), [])
            bad = dict(rc, date="2026-12-14"); self.assertIn("DATE_DIFFERS_FROM_THE_JUNIT_TIMESTAMP", RR.verify(bad, r / "j.xml", r / "c.txt", root=r, git=False)); self.assertTrue(RR.date_findings(bad, r / "j.xml"))
            bad2 = dict(rc, junit_timestamp="2026-12-14T00:00:00+00:00"); self.assertIn("JUNIT_TIMESTAMP_DIFFERS", RR.verify(bad2, r / "j.xml", r / "c.txt", root=r, git=False))
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(RR.Invalid) as cm: self.build(td, "2026-12-16T13:53:10+11:00", date="2026-12-14")
            self.assertTrue(str(cm.exception).startswith("DATE_DIFFERS_FROM_THE_JUNIT_TIMESTAMP"))
        with tempfile.TemporaryDirectory() as td:
            rc, r = self.build(td, "2026-12-16T01:00:00+11:00", date="2026-12-15"); self.assertEqual(rc["date"], "2026-12-15", "the UTC date of the same instant is accepted (the offset is part of the evidence)")
    def test_2_an_absent_or_malformed_timestamp_is_never_invented(self):
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "x.xml"
            for body, why in ((JUNIT.replace(' timestamp="%s"', ""), "JUNIT_TIMESTAMP_ABSENT"), (JUNIT % "yesterday", "JUNIT_TIMESTAMP_MALFORMED"), (JUNIT % "2026-12-16T13:53:10", "JUNIT_TIMESTAMP_WITHOUT_OFFSET")):
                p.write_text(body)
                with self.assertRaises(RR.Invalid) as cm: RR.junit_timestamp(p)
                self.assertTrue(str(cm.exception).startswith(why), (why, str(cm.exception)))
    def test_3_the_historical_r99_receipt_still_verifies_against_its_own_raw_report_and_its_date_is_named_not_rewritten(self):
        with tempfile.TemporaryDirectory() as td:
            E = ROOT / "tools" / "evidence"; rc = json.loads((E / "r99_row_receipt_historical.json").read_text()); xml = E / "r99_row_receipt_historical.junit.xml"; col = E / "r99_row_receipt_historical.collect.txt"      # verbatim copies of the R99 receipt files at 490264e0 (a CI checkout has no history; sha256 5f6556bd... asserted below)
            self.assertEqual(hashlib.sha256((E / "r99_row_receipt_historical.json").read_bytes()).hexdigest(), "5f6556bd54175e189a5da211fdc394d8079b708b038dc06e8e2e643fa5e922fd")
            self.assertEqual(rc["date"], "2026-12-14"); self.assertNotIn("junit_timestamp", rc); self.assertEqual(RR.verify(rc, xml, col, git=False), [], "the historical receipt is preserved and verifies")
            self.assertEqual(RR.date_findings(rc, xml), ["DATE_NOT_BOUND_TO_THE_RAW_SUITE", "DATE_DIFFERS_FROM_THE_JUNIT_TIMESTAMP:2026-12-14!=2026-12-16"]); self.assertEqual(RR.junit_timestamp(xml)[0][:19], "2026-12-16T13:53:10")
class Current(unittest.TestCase):
    def test_4_the_committed_current_row_receipt_binds_its_date_to_its_raw_suite(self):
        rc = json.loads((ROOT / "tools" / "r57_row_receipts_13dec.json").read_text()); xml = ROOT / "tools" / "evidence" / "r57_row_receipts_13dec.junit.xml"
        f = RR.date_findings(rc, xml)
        if "junit_timestamp" in rc: self.assertEqual(f, [], "a receipt built by R100 tooling binds its date to its raw suite")
        else: self.assertEqual(f[0], "DATE_NOT_BOUND_TO_THE_RAW_SUITE", "until the R100 receipt is generated the committed one is the HISTORICAL R99 receipt, named as such (never counted as bound)")
if __name__ == "__main__": unittest.main()
