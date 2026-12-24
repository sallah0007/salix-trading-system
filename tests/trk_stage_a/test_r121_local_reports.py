"""R121 S3 (items 6/7; SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False; read only). Each test pins a failure the Manager reproduced on dadbbe77. The real 4,152-row history and 6,228-row destination samples were NOT opened by the Coder (INSUFFICIENT_EVIDENCE); the 11:15 / 173 case below is a SYNTHETIC check of the schedule mechanism only."""
import unittest
from stage_a.candidate_s3a import sim_local_reports as R
from stage_a.errors import Refusal
from .test_r119_local_reports import GOOD, EVID, SRC, V, J, PROOF, RECORDS, VU, Mr10Mr13 as _M, U
from .r126_dest import complete
CH = _M.CH
OK = dict(cadence_known=True, calendar_known=True, adapter_known=True)
FW = complete({"Receipt ID": "RC-F", "Package ID": "PK-F", "Use reference": "U-F", "Requested by": "FW", "Request version": "v1", "Destination": "FW", "Route": "A", "Dispatch cadence": "15", "Selection revision": "r1", "Status": "proven-use", "Sample value": "11.25"})
ML = complete({"Receipt ID": "RC-M", "Package ID": "PK-M", "Use reference": "U-M", "Requested by": "ML", "Request version": "v2", "Destination": "ML", "Route": "A", "Dispatch cadence": "15", "Selection revision": "r1", "Status": "proven-use", "Sample value": "11.25"})
def code(f):
    try: f()
    except Refusal as e: return e.code
class Arithmetic(unittest.TestCase):
    def test_1_input_values_not_available_is_refused_and_a_coherent_edit_is_reproved_from_independent_sources(self):
        r = V(dict(GOOD, **{"Input values": "not available"}), evidence=dict(EVID)); self.assertFalse(r["verified_use"]); self.assertIn("ARITHMETIC_NOT_RESOLVABLE", r["problems"])
        self.assertFalse(VU(FW, expected=FW, proof=PROOF, base=r, **OK)["verified_use"])
        self.assertFalse(V(dict(GOOD, **{"Sample value": "109"}), evidence=dict(EVID))["verified_use"], "109 alone fails for gold H1 range 11.25")
        coherent = dict(GOOD, **{"Input values": "2566.00 minus 2557.00 = 9.00", "Sample value": "9.00"}); self.assertEqual(R.validate_composer_row(coherent, evidence=dict(EVID))["problems"], [], "internally coherent")
        got = V(coherent, evidence=dict(EVID)); self.assertFalse(got["verified_use"]); self.assertIn("SAMPLE_VALUE_NOT_THE_INDEPENDENT_SOURCE_ARITHMETIC", got["problems"]); self.assertIn("INPUT_VALUES_NOT_THE_INDEPENDENT_SOURCE_VALUES", got["problems"])
        none = R.validate_composer_row(dict(GOOD), evidence=dict(EVID)); self.assertFalse(none["verified_use"]); self.assertIn("SOURCE_VALUES_NOT_SUPPLIED_NO_INDEPENDENT_REPROOF", none["withheld"])
        self.assertTrue(V(dict(GOOD), evidence=dict(EVID))["verified_use"], "restored")
class Destination(unittest.TestCase):
    def test_2_each_of_the_six_swapped_keys_is_refused_at_the_decision_on_both_sides(self):
        base = V(dict(GOOD), evidence=dict(EVID)); self.assertTrue(VU(FW, expected=FW, proof=PROOF, base=base, **OK)["verified_use"])
        for k in R.DEST_KEYS:
            fw, ml = dict(FW, **{k: ML[k]}), dict(ML, **{k: FW[k]}); self.assertIn("SWAPPED:" + k, R.swap_findings(fw, ml, {"FW": FW, "ML": ML}))
            for row, exp in ((fw, FW), (ml, ML)): got = VU(row, expected=exp, proof=PROOF, base=base, **OK); self.assertFalse(got["verified_use"], k); self.assertIn("DESTINATION_NOT_THE_EXPECTED_DELIVERY", got["why"])
    def test_3_no_proof_or_a_non_proving_status_or_a_placeholder_withholds(self):
        base = V(dict(GOOD), evidence=dict(EVID))
        for st in ("missing", "held", "quarantined", "receipt-only", "due", "displayed", "excluded", "unavailable"):
            self.assertFalse(VU(FW, expected=FW, proof=dict(PROOF, status=st, current="NOT_CURRENT:" + st.upper()), base=base, **OK)["verified_use"], st)
        self.assertFalse(VU(FW, expected=FW, proof=dict(PROOF, current="NOT_CURRENT:HELD"), base=base, **OK)["verified_use"])
        self.assertIn("PROOF_NOT_SUPPLIED", VU(FW, expected=FW, base=base, **OK)["why"]); self.assertIn("EXPECTED_DELIVERY_NOT_SUPPLIED", VU(FW, proof=PROOF, base=base, **OK)["why"])
        for ph in ("Missing", "n/a", "Held", "Quarantined", "Receipt only", "x", "not available"):
            row = dict(FW, **{"Use reference": ph}); got = VU(row, expected=row, proof=PROOF, base=base, **OK); self.assertFalse(got["verified_use"], ph); self.assertIn("DESTINATION_ROW_MISSING_INCOMPLETE_OR_PLACEHOLDER", got["why"])
class Chain(unittest.TestCase):
    def test_4_changing_tracker_order_requester_or_return_id_under_unchanged_evidence_is_incomplete(self):
        self.assertTrue(J(dict(CH))["complete"])
        for n in ("tracker_order", "requester", "return_id", "purpose", "idea", "authority", "formula_version", "final_use"):
            got = J(dict(CH, **{n: CH[n] + "-OTHER"})); self.assertFalse(got["complete"], n); self.assertIn("EVIDENCE_UNRESOLVED_OR_DIFFERENT:" + n, got["withheld"])
    def test_5_all_evidence_strings_x_never_complete_and_unresolvable_records_withhold(self):
        self.assertFalse(J(dict(CH, evidence={n: "x" for n in CH["evidence"]}))["complete"])
        self.assertFalse(J(dict(CH), records={})["complete"]); self.assertFalse(R.join_mr10(dict(CH))["complete"], "no independent records supplied")
        self.assertFalse(J(dict(CH), records=dict(RECORDS, **{"EV-requester": {"link": "purpose", "value": CH["requester"]}}))["complete"], "a record of another link")
class Revisions(unittest.TestCase):
    S, E = U(2026, 1, 1), U(2026, 1, 2)
    def st(self, **k): return dict(dict(recipient="FW", symbol="X", variable="V", interval="H1", revision="r1", cutoff=0, effective_from=self.S, interval_minutes=15, included=True, stream="A"), **k)
    def test_6_evidence_for_r1_cutoff_0_is_never_current_proof_for_r2_cutoff_50(self):
        c1 = {"series": ("FW", "X", "V", "H1"), "check": 1000, "stream": "A", "revision": "r1", "cutoff": 0, "interval_minutes": 15}; c2 = dict(c1, revision="r2", cutoff=50)
        ev = {R.ckey(c1): dict(use_confirmed=True, receipt=True)}; rep = R.report([c1, c2], ev, now=5000)
        self.assertEqual([(r["revision"], r["status"], r["current"]) for r in rep["rows"]], [("r1", "proven-use", "CURRENT_PROOF"), ("r2", "due", "NOT_CURRENT:DUE")])
        self.assertEqual(len(rep["conflicts"]), 1); self.assertEqual(rep["duplicates"], [])
        self.assertEqual(R.report([c1, dict(c1)], ev, now=5000)["duplicates"], [R.ckey(c1)], "an idempotent repeat is listed, not merged")
        self.assertEqual(R.report([c2], {(c2["series"], c2["check"], c2["stream"]): dict(use_confirmed=True, receipt=True)}, now=5000)["rows"][0]["status"], "due", "the old three-part key borrows nothing")
    def test_7_a_generator_of_one_valid_setting_yields_its_checks(self):
        one = self.st(); gen = (x for x in [one]); got = R.due_checks(gen, self.S, self.E)[0]; self.assertEqual(len(got), 96); self.assertEqual(got, R.due_checks([one], self.S, self.E)[0])
    def test_8_a_b_demand_recorded_under_a_superseded_revision_is_not_borrowed_and_repeats_are_idempotent(self):
        r1 = self.st(stream="B", demands=[930, 930], effective_from=0); r2 = self.st(stream="B", revision="r2", effective_from=900, demands=[])
        got = R.due_checks([r1, r2], 0, 1800)[0]; self.assertEqual(got, [], "930 was recorded under r1, r2 is effective and has no demand")
        one = R.due_checks([r1], 0, 1800)[0]; self.assertEqual([(c["check"], c["revision"]) for c in one], [(930, "r1")], "[930, 930] is ONE request")
        self.assertEqual(R.due_checks([r2, r1], 0, 1800)[0], got)
    def test_9_a_drilldown_borrows_no_history_case_or_exclusion_across_revision_or_stream(self):
        c1 = {"series": ("FW", "X", "V", "H1"), "check": 2000, "stream": "A", "revision": "r2", "cutoff": 50, "interval_minutes": 15}
        row = R.report([c1], {}, now=9000)["rows"][0]; hist = [dict(series=c1["series"], stream="A", revision="r1", cutoff=0, check=1000), dict(series=c1["series"], stream="B", revision="r2", cutoff=50, check=1000), dict(series=c1["series"], stream="A", revision="r2", cutoff=50, check=1000)]
        cases = {R.ckey(dict(c1, revision="r1", cutoff=0)): dict(reason="OLD", case="C1", role="R1")}; d = R.drill_down(row, {("B", c1["series"]): 7}, hist, cases)
        self.assertEqual((len(d["prior"]), d["reason"], d["case"], d["first_excluded_check_utc"]), (1, None, None, None)); self.assertEqual((d["instrument"], d["timeframe"], d["stream"], d["recipient"]), ("X", "H1", "A", "FW"))
    def test_10_the_hourly_anchor_at_11_15_gives_173_synthetic_checks_and_no_midnight_default(self):
        a = self.S + 11 * 3600 + 900; got = R.due_checks([self.st(interval_minutes=60, anchor=a, calendar="UTC-24x7")], self.S, a + 173 * 3600)[0]
        self.assertEqual((len(got), got[0]["check"], got[-1]["check"]), (173, a, a + 172 * 3600)); self.assertTrue(all((c["check"] - a) % 3600 == 0 for c in got))
class RoundTrip(unittest.TestCase):
    def test_11_the_full_55_67_and_24_column_csv_round_trips_separately_from_the_10_field_lookup_and_rejects_bad_headers(self):
        for cols in (R.VARIABLE_HISTORY_COLUMNS, R.DESTINATION_COLUMNS, R.COMPOSER_COLUMNS):
            rows = [{c: ("a,b" if i == 0 else 'q"x' if i == 1 else "l1\nl2" if i == 2 else "v%d" % i) for i, c in enumerate(cols)}, {c: "" for c in cols}]
            txt = R.export_rows(cols, rows); self.assertEqual(R.import_rows(cols, txt), rows); self.assertEqual(R.export_rows(cols, R.import_rows(cols, txt)), txt)
            h = list(cols)
            for bad in (h[:-1], h + ["x"], [h[1], h[0]] + h[2:], h[:-1] + [h[0]]): self.assertEqual(code(lambda: R.import_rows(cols, ",".join(bad) + "\n")), "SIM_LOCAL_REPORT_IMPORT_HEADER_NOT_THE_EXACT_COLUMNS")
            self.assertEqual(code(lambda: R.export_rows(cols, [dict(rows[0], EXTRA="x")])), "SIM_LOCAL_REPORT_EXPORT_ROW_NOT_THE_EXACT_COLUMNS")
        self.assertEqual((len(R.VARIABLE_HISTORY_COLUMNS), len(R.DESTINATION_COLUMNS), len(R.COMPOSER_COLUMNS), len(R.LOOKUP_FIELDS)), (55, 67, 24, 10))
if __name__ == "__main__": unittest.main()
