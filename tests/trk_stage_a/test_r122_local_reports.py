"""R122 S3 (L11/L12; SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False; read only). Each test pins a failure the Manager reported on 54afefaa (reproduced by design analysis of the old code; the old-code controls are in the removal harness)."""
import unittest
from stage_a.candidate_s3a import sim_local_reports as R
from stage_a.errors import Refusal
from .test_r119_local_reports import GOOD, EVID, SRC, AUTH, IDENT, PROOF, U, RECORDS, Mr10Mr13
from .r126_dest import complete
OK = dict(cadence_known=True, calendar_known=True, adapter_known=True)
def code(f):
    try: f()
    except Refusal as e: return e.code
def V(row, **k): return R.validate_composer_row(row, **dict(dict(evidence=dict(EVID), source_values=SRC, request=AUTH), **k))
class Composer(unittest.TestCase):
    def test_1_the_baseline_verifies_and_each_unauthorised_change_is_refused_singly(self):
        self.assertTrue(V(dict(GOOD))["verified_use"])
        for n, ch in (("second parent RAW-3", {"Raw parent IDs": "RAW-1,RAW-3"}), ("symbol", {"Exact broker symbol": "EURUSD.test"}), ("timeframe", {"Timeframe": "M15"}), ("formula", {"Raw field or formula": "apple minus orange"}), ("future candle close", {"Candle close UTC": "2026-01-01T13:00:00Z"})):
            got = V(dict(GOOD, **ch)); self.assertFalse(got["verified_use"], n); self.assertTrue(got["problems"], n)
    def test_2_the_coherent_raw3_edit_with_matching_source_arithmetic_is_still_refused(self):
        src = dict(SRC, **{"RAW-3": "2456.24"}); row = dict(GOOD, **{"Raw parent IDs": "RAW-1,RAW-3", "Input values": "2565.24 minus 2456.24 = 109.00", "Sample value": "109"})
        self.assertEqual(R.validate_composer_row(row, evidence=dict(EVID), source_values=src)["problems"], [], "WITHOUT the authorised request the substitution is arithmetically coherent (the old defect)")
        got = V(row, source_values=src); self.assertFalse(got["verified_use"]); self.assertIn("RAW_PARENTS_NOT_THE_AUTHORISED_ORDERED_PARENTS", got["problems"])
    def test_3_no_authorised_request_withholds_and_a_malformed_one_is_a_problem(self):
        got = R.validate_composer_row(dict(GOOD), evidence=dict(EVID), source_values=SRC); self.assertFalse(got["verified_use"]); self.assertIn("AUTHORISED_REQUEST_NOT_SUPPLIED_NO_REQUEST_COMPARISON", got["withheld"])
        self.assertIn("AUTHORISED_REQUEST_MALFORMED", V(dict(GOOD), request=dict(AUTH, parents="RAW-1,RAW-2"))["problems"]); self.assertIn("AUTHORISED_REQUEST_MALFORMED", V(dict(GOOD), request={k: v for k, v in AUTH.items() if k != "symbol"})["problems"])
class Candle(unittest.TestCase):
    def test_3b_a_candle_that_had_not_closed_when_the_value_was_created_is_refused_even_if_the_request_names_it(self):
        late = "2026-01-01T13:00:00Z"; got = V(dict(GOOD, **{"Candle close UTC": late}), request=dict(AUTH, candle_close=late))
        self.assertEqual(got["problems"], ["CANDLE_CLOSE_AFTER_THE_VALUE_WAS_CREATED"]); self.assertFalse(got["verified_use"])
class Proof(unittest.TestCase):
    def test_4_a_proven_use_row_of_another_delivery_does_not_verify_this_one(self):
        base = V(dict(GOOD)); FW = complete({"Receipt ID": "RC-F", "Package ID": "PK-F", "Use reference": "U-F", "Requested by": "FW", "Request version": "v1", "Destination": "FW", "Route": "A", "Dispatch cadence": "15", "Selection revision": "r1", "Status": "proven-use", "Sample value": "11.25"})
        self.assertTrue(R.verified_use(FW, expected=FW, proof=PROOF, base=base, identity=IDENT, **OK)["verified_use"])
        ml = dict(PROOF, series=("ML", "EURUSD", "RANGE", "M15"), stream="B", receipt="RC-WRONG"); got = R.verified_use(FW, expected=FW, proof=ml, base=base, identity=IDENT, **OK)
        self.assertFalse(got["verified_use"]); self.assertEqual(sorted(w for w in got["why"] if w.startswith("PROOF_NOT_FOR_THIS_DELIVERY")), ["PROOF_NOT_FOR_THIS_DELIVERY:receipt", "PROOF_NOT_FOR_THIS_DELIVERY:series", "PROOF_NOT_FOR_THIS_DELIVERY:stream"])
        for k, v in (("sample", "9.99"), ("stream", "B"), ("receipt", "RC-M")): self.assertFalse(R.verified_use(FW, expected=FW, proof=dict(PROOF, **{k: v}), base=base, identity=IDENT, **OK)["verified_use"], k)
        self.assertIn("PROOF_IDENTITY_NOT_SUPPLIED", R.verified_use(FW, expected=FW, proof=PROOF, base=base, **OK)["why"])
class Status(unittest.TestCase):
    C = {"series": ("FW", "X", "V", "H1"), "check": 1000, "stream": "A", "revision": "r1", "cutoff": 0, "interval_minutes": 15}
    def row(self, ev, now=2000, c=None):
        c = c or self.C; return R.report([c], {R.ckey(c): ev}, now=now)["rows"][0]
    def test_5_produced_false_with_use_or_receipt_is_never_current(self):
        for ev in (dict(produced=False, use_confirmed=True, receipt="R-1"), dict(produced=False, display_confirmed=True, receipt=True), dict(produced=False, receipt="R-1")):
            r = self.row(ev); self.assertEqual((r["status"], r["current"]), ("held", "NOT_CURRENT:CONTRADICTORY_NOT_PRODUCED_WITH_RECEIPT_USE_OR_DISPLAY"), ev)
        self.assertEqual(self.row(dict(produced=False))["status"], "missing"); self.assertEqual(self.row(dict(use_confirmed=True, receipt="R-1"))["current"], "CURRENT_PROOF")
    def test_6_evidence_for_a_check_after_now_is_never_a_proof(self):
        r = self.row(dict(use_confirmed=True, receipt="R-1"), now=500); self.assertEqual((r["status"], r["current"]), ("held", "NOT_CURRENT:EVIDENCE_FOR_A_CHECK_AFTER_NOW")); self.assertEqual(self.row({}, now=500)["status"], "due")
    def test_7_a_punctuation_or_placeholder_receipt_is_not_a_receipt(self):
        for rc in ("\u2014", "-", "...", "N/A", "n/a", "\u2013", " "): 
            r = self.row(dict(use_confirmed=True, receipt=rc)); self.assertNotEqual(r["current"], "CURRENT_PROOF", repr(rc)); self.assertNotEqual(r["status"], "proven-use", repr(rc))
class Due(unittest.TestCase):
    S, E = U(2026, 1, 1), U(2026, 1, 3)
    def st(self, **k): return dict(dict(recipient="FW", symbol="X", variable="V", interval="H1", revision="r1", cutoff=0, effective_from=self.S, interval_minutes=15, included=True, stream="A"), **k)
    K = ("A", ("FW", "X", "V", "H1"))
    def test_8_an_exclusion_that_begins_at_the_query_start_is_still_the_first_excluded_check(self):
        x = self.st(included=False, effective_from=self.S + 3600, revision="r2"); got, firsts = R.due_checks([self.st(), x], self.S + 3600, self.E)
        self.assertEqual(firsts.get(self.K), self.S + 3600); full = R.due_checks([self.st(), x], self.S, self.E)[1]; self.assertEqual(full.get(self.K), self.S + 3600)
    def test_9_a_reactivated_revision_never_borrows_the_earlier_revisions_first_exclusion(self):
        x = self.st(included=False, effective_from=self.S + 3600, revision="r2"); y = self.st(effective_from=self.S + 6300 - 6300 % 900, revision="r3"); got, firsts = R.due_checks([self.st(), x, y], self.S, self.E)
        rows = R.report(got, {}, now=self.E)["rows"]; r1 = [r for r in rows if r["revision"] == "r1"][0]; r3 = [r for r in rows if r["revision"] == "r3"][0]
        self.assertEqual(R.drill_down(r3, firsts, [], {})["first_excluded_check_utc"], None); self.assertIsNone(R.drill_down(r1, firsts, [], {})["first_excluded_check_utc"], "r1 itself never carried the exclusion (r2 did)")
        self.assertEqual(firsts[self.K], self.S + 3600); self.assertEqual(firsts.episodes[self.K], [(self.S + 3600, "r2")])
    def test_10_a_stream_b_demand_keeps_the_cutoff_it_was_recorded_under(self):
        a = self.st(stream="B", cutoff=0, demands=(self.S + 930 - 930 % 900 + 30,)); b = self.st(stream="B", cutoff=900, effective_from=self.S + 900)
        got, _ = R.due_checks([a, b], self.S, self.E); self.assertEqual([(c["check"], c["revision"], c["cutoff"]) for c in got], [(self.S + 930, "r1", 0)], "no new demand and the recorded cutoff is not moved to 900")
class Mr10(unittest.TestCase):
    CH = Mr10Mr13.CH
    def test_11_integer_one_is_not_the_boolean_true_in_the_evidence_record(self):
        recs = {k: dict(v) for k, v in RECORDS.items()}; self.assertTrue(R.join_mr10(dict(self.CH), records=recs)["complete"])
        recs[self.CH["evidence"]["validation"]] = {"link": "validation", "value": 1}; got = R.join_mr10(dict(self.CH), records=recs); self.assertFalse(got["complete"]); self.assertIn("EVIDENCE_UNRESOLVED_OR_DIFFERENT:validation", got["withheld"])
        recs = {k: dict(v) for k, v in RECORDS.items()}; recs[self.CH["evidence"]["tracker_acceptance"]] = {"link": "tracker_acceptance", "value": 1}; self.assertIn("EVIDENCE_UNRESOLVED_OR_DIFFERENT:tracker_acceptance", R.join_mr10(dict(self.CH), records=recs)["withheld"])
    def test_12_a_record_of_another_order_is_no_evidence_and_strict_scope_requires_the_binding(self):
        recs = {k: dict(v, order="ORD-9") for k, v in RECORDS.items()}; got = R.join_mr10(dict(self.CH), records=recs); self.assertFalse(got["complete"]); self.assertTrue(any(w.startswith("EVIDENCE_FOR_ANOTHER_ORDER:") for w in got["withheld"]))
        ok = {k: dict(v, order="ORD-1", requester=self.CH["requester"], request_id="REQ-1") for k, v in RECORDS.items()}; self.assertTrue(R.join_mr10(dict(self.CH, request_id="REQ-1"), records=ok, strict_scope=True)["complete"])      # R123: strict scope binds order, requester AND request id
        self.assertFalse(R.join_mr10(dict(self.CH), records={k: dict(v) for k, v in RECORDS.items()}, strict_scope=True)["complete"])
class Csv(unittest.TestCase):
    def test_13_a_single_leading_bom_round_trips_and_a_second_or_inner_one_fails(self):
        cols = R.COMPOSER_COLUMNS; row = dict(GOOD); text = R.export_rows(cols, [row])
        self.assertIsNone(code(lambda: R.import_rows(cols, "\ufeff" + text))); self.assertEqual(R.import_rows(cols, text), [row]); self.assertEqual(R.import_rows(cols, "\ufeff" + text), [row])
        self.assertEqual(code(lambda: R.import_rows(cols, "\ufeff\ufeff" + text)), "SIM_LOCAL_REPORT_IMPORT_HEADER_NOT_THE_EXACT_COLUMNS")
        self.assertEqual(code(lambda: R.import_rows(cols, text.replace("Instrument", "\ufeffInstrument", 1).replace("\ufeffInstrument", "Instrument\ufeff", 1))), "SIM_LOCAL_REPORT_IMPORT_HEADER_NOT_THE_EXACT_COLUMNS")
if __name__ == "__main__": unittest.main()
