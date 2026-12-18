"""R102 item 35 (S3; B18 B24 TR-09 A07-3; CODER_AUTHORED_EXECUTION; receipt bookkeeping only; no readiness claim).
FOUND on R101 `a3a1d274` (tools/evidence/r102_repro_receipts.py): (1) a copy of the R101 row JSON with `junit_schema` deleted still verified `[]` (the schema defaulted to the expected value); (2) a copy of the pinned R99 historical receipt with its date changed to 2000-01-01, over the SAME raw XML, still verified `[]` (`date_findings` flags it, `verify` did not).
R102: a receipt without `junit_schema` is accepted ONLY when its raw-suite sha256 is one of the ORIGINAL historical (sha, date) tuples (R99 49108ece.. / 2026-12-14, R100 a500bee2.. / 2026-12-16) AND its date is that original date. Every modern receipt must carry the explicit schema. Preserved: the R99 and R100 historical JSON are byte-identical (shas below); nothing is rewritten."""
import copy, hashlib, json, pathlib, sys, tempfile, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "tools"))
import r57_row_receipts as RR
E = ROOT / "tools" / "evidence"
R99 = "5f6556bd54175e189a5da211fdc394d8079b708b038dc06e8e2e643fa5e922fd"; R100 = "bab10d95516738268c2c2e038795e10652d2bb305358e0df8e24d84b4545f9e3"
def cur():
    rc = json.loads((ROOT / "tools" / "r57_row_receipts_13dec.json").read_text()); return rc, ROOT / rc["junit_path"], E / "r57_row_receipts_13dec.collect.txt"
def hist(n):
    b = E / ("r%d_row_receipt_historical" % n); return json.loads(b.with_suffix(".json").read_text()), b.with_suffix(".junit.xml"), b.with_suffix(".collect.txt")
class Schema(unittest.TestCase):
    def test_1_deleting_junit_schema_from_the_current_row_receipt_is_refused(self):
        rc, x, c = cur(); self.assertEqual(RR.verify(rc, x, c, git=False), []); a = copy.deepcopy(rc); del a["junit_schema"]
        self.assertEqual(RR.verify(a, x, c, git=False), ["JUNIT_SCHEMA_MISSING_AND_NOT_A_PINNED_HISTORICAL_RECEIPT"])
    def test_2_an_unknown_or_malformed_schema_value_is_refused(self):
        rc, x, c = cur()
        for v in ("pytest-junit-xml-v2", "", None, 1, ["pytest-junit-xml-v1"]):
            a = copy.deepcopy(rc); a["junit_schema"] = v; self.assertIn("JUNIT_SCHEMA_DIFFERS", RR.verify(a, x, c, git=False), repr(v))
class Historical(unittest.TestCase):
    def test_3_the_preserved_historical_receipts_are_byte_identical_and_still_verify_with_their_original_dates(self):
        for n, sha, date in ((99, R99, "2026-12-14"), (100, R100, "2026-12-16")):
            p = E / ("r%d_row_receipt_historical.json" % n); self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(), sha); rc, x, c = hist(n)
            self.assertEqual(rc["date"], date); self.assertEqual(RR.verify(rc, x, c, git=False), [], n)
    def test_4_an_altered_date_over_the_old_raw_xml_is_no_longer_a_historical_receipt(self):
        for n in (99, 100):
            rc, x, c = hist(n)
            for d in ("2000-01-01", "2026-12-15", "2026-12-17", ""):
                a = copy.deepcopy(rc); a["date"] = d; self.assertIn("HISTORICAL_RECEIPT_DATE_ALTERED", RR.verify(a, x, c, git=False), (n, d))
    def test_5_the_historical_exception_is_not_reachable_by_another_raw_report(self):
        rc, x, c = cur(); a = copy.deepcopy(rc); del a["junit_schema"]
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "o.xml"; p.write_bytes(x.read_bytes() + b"\n"); a["junit_sha256"] = hashlib.sha256(p.read_bytes()).hexdigest(); self.assertIn("JUNIT_SCHEMA_MISSING_AND_NOT_A_PINNED_HISTORICAL_RECEIPT", RR.verify(a, p, c, git=False))
    def test_6_the_historical_tuples_are_exactly_the_two_original_ones(self):
        self.assertEqual(RR.HISTORICAL_RECEIPT_DATES, {"49108ece589dc5f29f9e68bb8548e228873fbb9af47beebb32e7d1c0b50e78aa": "2026-12-14", "a500bee2854a690a5605ea4138da8f0922a292877c86bbfb58ea7159f69f1280": "2026-12-16"})
class Timestamps(unittest.TestCase):
    def check(self, body):
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "t.xml"; p.write_text(body, encoding="utf-8")
            try: RR.junit_timestamp(p); return "OK"
            except RR.Invalid as e: return str(e).split(":")[0]
    def test_7_actual_xml_suites_malformed_duplicate_conflicting_and_offsetless_timestamps_each_have_their_own_reason(self):
        S = lambda *ts: "<testsuites>" + "".join('<testsuite name="s" tests="1"%s></testsuite>' % ((' timestamp="%s"' % t) if t is not None else "") for t in ts) + "</testsuites>"
        self.assertEqual(self.check(S("2026-12-16T23:00:00+11:00")), "OK"); self.assertEqual(self.check(S("2026-12-16T23:00:00+11:00", "2026-12-16T23:00:00+11:00")), "OK", "duplicate equal values are one shared value")
        self.assertEqual(self.check(S("2026-12-16T23:00:00+11:00", "2026-12-16T23:00:01+11:00")), "JUNIT_TIMESTAMP_CONFLICT"); self.assertEqual(self.check(S(None)), "JUNIT_TIMESTAMP_ABSENT"); self.assertEqual(self.check(S("2026-12-16T23:00:00+11:00", None)), "JUNIT_TIMESTAMP_CONFLICT")
        self.assertEqual(self.check(S("2026-12-16T23:00:00")), "JUNIT_TIMESTAMP_WITHOUT_OFFSET"); self.assertEqual(self.check(S("not-a-time")), "JUNIT_TIMESTAMP_MALFORMED")
    def test_8_local_and_utc_dates_across_the_offset_boundary_are_accepted_nothing_else(self):
        body = '<testsuites><testsuite name="s" timestamp="2026-12-17T01:30:00+11:00"></testsuite></testsuites>'
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "u.xml"; p.write_text(body, encoding="utf-8"); ts, local, utc = RR.junit_timestamp(p); self.assertEqual((local, utc), ("2026-12-17", "2026-12-16"))
            for d, ok in (("2026-12-17", True), ("2026-12-16", True), ("2026-12-15", False), ("2026-12-18", False)): self.assertEqual(RR.date_findings({"junit_timestamp": ts, "date": d}, p) == [], ok, d)
class Controls(unittest.TestCase):
    def test_9_removal_control_with_the_R101_defaulting_both_counterexamples_verify_again(self):
        keep = RR.HISTORICAL_RECEIPT_DATES; RR.HISTORICAL_RECEIPT_DATES = {}
        try:
            rc, x, c = hist(99); a = copy.deepcopy(rc); a["date"] = "2000-01-01"; self.assertNotIn("HISTORICAL_RECEIPT_DATE_ALTERED", RR.verify(a, x, c, git=False), "date check removed")
        finally: RR.HISTORICAL_RECEIPT_DATES = keep
        rc, x, c = hist(99); a = copy.deepcopy(rc); a["date"] = "2000-01-01"; self.assertIn("HISTORICAL_RECEIPT_DATE_ALTERED", RR.verify(a, x, c, git=False), "restored")
if __name__ == "__main__": unittest.main()
