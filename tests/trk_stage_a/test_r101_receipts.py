"""R101 item 35 (S3; B18 B24 TR-09 A07-3; CODER_AUTHORED_EXECUTION; receipt bookkeeping only; no readiness claim).
FOUND on R100 (tools/evidence/r101_repro_before.txt section 35): `junit_timestamp()` ran a regex over the first 20000 bytes of the raw report, so a copy of the R100 row report with `<!-- <testsuite timestamp="2000-01-01T00:00:00+00:00"/> -->` inserted before the first real `<testsuite` (and the receipt copy's junit_sha256 / date / junit_timestamp updated to match) made `verify(...)` and `date_findings(...)` both return []; independently, DELETING the timestamp and writing a wrong date also made `verify` return [] because a receipt without `junit_timestamp` was silently treated as historical.
R101: the raw report is read with a real XML parser (comments are never elements); the schema is explicit (`pytest-junit-xml-v1`: root testsuites/testsuite, every `testsuite` element carries ONE shared ISO-8601 timestamp with its UTC offset); a missing, conflicting, malformed or offset-less timestamp, an unknown root, and a date that is neither the local nor the UTC date of the timestamp are all refused; a receipt without `junit_timestamp` verifies ONLY when its raw report is a pinned historical one (the R99 receipt, by the sha256 of its ORIGINAL raw XML). No test reads git history: everything below runs with `git=False` from a directory that has no repository (a shallow hosted checkout works)."""
import copy, hashlib, json, os, pathlib, re, sys, tempfile, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "tools"))
import r57_row_receipts as RR
E = ROOT / "tools" / "evidence"
def bits():
    rc = json.loads((ROOT / "tools" / "r57_row_receipts_13dec.json").read_text()); xml = ROOT / rc["junit_path"]; col = ROOT / "tools" / "evidence" / "r57_row_receipts_13dec.collect.txt"; return rc, xml, col
def spoof(td, comment="<!-- <testsuite timestamp=\"2000-01-01T00:00:00+00:00\"/> -->"):
    rc, xml, col = bits(); raw = xml.read_bytes().decode("utf-8"); i = raw.index("<testsuite "); new = raw[:i] + comment + raw[i:]; p = pathlib.Path(td) / "spoof.xml"; p.write_text(new, encoding="utf-8")
    rc2 = dict(rc, junit_sha256=hashlib.sha256(p.read_bytes()).hexdigest(), date="2000-01-01", junit_timestamp="2000-01-01T00:00:00+00:00"); return rc2, p, col
class Spoof(unittest.TestCase):
    def test_1_a_commented_suite_element_cannot_set_the_timestamp_or_the_date_and_the_real_one_is_what_is_read(self):
        with tempfile.TemporaryDirectory() as td:
            rc2, p, col = spoof(td); real = bits()[0]["junit_timestamp"]; self.assertEqual(RR.junit_timestamp(p)[0], real)
            v = RR.verify(rc2, p, col, git=False); self.assertTrue(any(x.startswith("JUNIT_TIMESTAMP_DIFFERS") for x in v), v); self.assertTrue(any(x.startswith("DATE_DIFFERS_FROM_THE_JUNIT_TIMESTAMP") for x in v), v); self.assertTrue(RR.date_findings(rc2, p))
    def test_2_a_cdata_or_attribute_text_that_looks_like_a_suite_is_not_an_element(self):
        with tempfile.TemporaryDirectory() as td:
            rc, xml, col = bits(); raw = xml.read_text(encoding="utf-8"); i = raw.index("<testsuite "); p = pathlib.Path(td) / "x.xml"
            p.write_text(raw[:i] + '<properties><property name="x" value="&lt;testsuite timestamp=&quot;2000-01-01T00:00:00+00:00&quot;"/></properties>' + raw[i:], encoding="utf-8"); self.assertEqual(RR.junit_timestamp(p)[0], rc["junit_timestamp"])
    def test_3_deleting_the_timestamp_and_writing_a_wrong_date_no_longer_verifies(self):
        with tempfile.TemporaryDirectory() as td:
            rc, xml, col = bits(); raw = xml.read_text(encoding="utf-8"); p = pathlib.Path(td) / "d.xml"; p.write_text(re.sub(r' timestamp="[^"]+"', "", raw, count=1), encoding="utf-8")
            r = {k: v for k, v in rc.items() if k not in ("junit_timestamp", "junit_schema")}; r["junit_sha256"] = hashlib.sha256(p.read_bytes()).hexdigest(); r["date"] = "2026-12-14"
            self.assertIn("JUNIT_TIMESTAMP_FIELD_MISSING_AND_NOT_A_PINNED_HISTORICAL_RECEIPT", RR.verify(r, p, col, git=False)); self.assertTrue(RR.date_findings(r, p))
class Schema(unittest.TestCase):
    def check(self, body, why):
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "s.xml"; p.write_text(body, encoding="utf-8")
            with self.assertRaises(RR.Invalid) as cm: RR.junit_timestamp(p)
            self.assertTrue(str(cm.exception).startswith(why), (why, str(cm.exception)))
    def test_4_missing_conflicting_malformed_unknown_and_offsetless_are_each_refused_with_their_own_reason(self):
        s = lambda t: '<testsuite name="pytest" tests="1"%s><testcase classname="a" name="b"/></testsuite>' % t; T = ' timestamp="2026-12-16T13:00:00+11:00"'
        self.check('<?xml version="1.0"?><testsuites>' + s("") + "</testsuites>", "JUNIT_TIMESTAMP_ABSENT")
        self.check("<testsuites>" + s(T) + s(' timestamp="2026-12-16T14:00:00+11:00"') + "</testsuites>", "JUNIT_TIMESTAMP_CONFLICT")
        self.check("<testsuites>" + s(T) + s("") + "</testsuites>", "JUNIT_TIMESTAMP_CONFLICT")
        self.check("<testsuites>" + s(' timestamp="yesterday"') + "</testsuites>", "JUNIT_TIMESTAMP_MALFORMED")
        self.check("<testsuites>" + s(' timestamp="2026-12-16T13:00:00"') + "</testsuites>", "JUNIT_TIMESTAMP_WITHOUT_OFFSET")
        self.check("<report>" + s(T) + "</report>", "JUNIT_SCHEMA_UNKNOWN_ROOT"); self.check("<testsuites>" + s(T), "JUNIT_XML_MALFORMED"); self.check("<testsuites></testsuites>", "JUNIT_TIMESTAMP_ABSENT")
    def test_5_the_timezone_and_the_date_agree_the_local_or_the_utc_date_is_accepted_nothing_else(self):
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "t.xml"; p.write_text('<testsuites><testsuite name="pytest" timestamp="2026-12-16T01:00:00+11:00"/></testsuites>', encoding="utf-8")
            self.assertEqual(RR.junit_timestamp(p), ("2026-12-16T01:00:00+11:00", "2026-12-16", "2026-12-15"))
            for d, ok in (("2026-12-16", True), ("2026-12-15", True), ("2026-12-14", False), ("2026-12-17", False)): self.assertEqual(not RR.date_findings({"date": d, "junit_timestamp": "2026-12-16T01:00:00+11:00"}, p), ok, d)
class Historical(unittest.TestCase):
    def test_6_the_pinned_r99_receipt_still_verifies_and_its_date_is_named_never_rewritten(self):
        rc = json.loads((E / "r99_row_receipt_historical.json").read_text()); xml = E / "r99_row_receipt_historical.junit.xml"; col = E / "r99_row_receipt_historical.collect.txt"
        self.assertEqual(rc["junit_sha256"], "49108ece589dc5f29f9e68bb8548e228873fbb9af47beebb32e7d1c0b50e78aa"); self.assertIn(rc["junit_sha256"], RR.HISTORICAL_NO_TIMESTAMP_JUNIT_SHA256)
        self.assertEqual(RR.verify(rc, xml, col, git=False), []); self.assertEqual(RR.date_findings(rc, xml), ["DATE_NOT_BOUND_TO_THE_RAW_SUITE", "DATE_DIFFERS_FROM_THE_JUNIT_TIMESTAMP:2026-12-14!=2026-12-16"])
    def test_7_a_different_raw_report_cannot_borrow_the_historical_exception(self):
        with tempfile.TemporaryDirectory() as td:
            rc = json.loads((E / "r99_row_receipt_historical.json").read_text()); xml = E / "r99_row_receipt_historical.junit.xml"; col = E / "r99_row_receipt_historical.collect.txt"; p = pathlib.Path(td) / "h.xml"; p.write_bytes(xml.read_bytes().replace(b"<testsuites", b"<testsuites ", 1))
            r = dict(rc, junit_sha256=hashlib.sha256(p.read_bytes()).hexdigest()); self.assertIn("JUNIT_TIMESTAMP_FIELD_MISSING_AND_NOT_A_PINNED_HISTORICAL_RECEIPT", RR.verify(r, p, col, git=False))
class Shallow(unittest.TestCase):
    def test_8_the_current_receipt_is_bound_to_the_raw_suite_and_needs_no_git_history(self):
        rc, xml, col = bits(); self.assertEqual(rc.get("junit_schema", RR.JUNIT_SCHEMA), RR.JUNIT_SCHEMA); self.assertEqual(RR.date_findings(rc, xml), [])
        keep = os.getcwd()
        with tempfile.TemporaryDirectory() as td:
            os.chdir(td)
            try: self.assertEqual(RR.date_findings(rc, xml), []); v = RR.verify(rc, xml, col, git=False); self.assertFalse([x for x in v if x.startswith(("JUNIT_", "DATE_"))], v)
            finally: os.chdir(keep)
    def test_9_removal_control_the_old_regex_reader_accepts_the_commented_suite(self):
        with tempfile.TemporaryDirectory() as td:
            rc2, p, col = spoof(td); head = p.read_bytes()[:20000].decode("utf-8", "replace"); m = re.search(r"<testsuite\b[^>]*\btimestamp=\"([^\"]+)\"", head)
            self.assertEqual(m.group(1), "2000-01-01T00:00:00+00:00", "the R100 regex reader read the comment: the parser is what closes it")
if __name__ == "__main__": unittest.main()
