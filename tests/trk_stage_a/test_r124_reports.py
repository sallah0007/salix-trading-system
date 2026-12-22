"""R124 S3 (SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False; read only, offline, no external service). TB74 reproductions on 7d5bff39 in `test_r119_local_reports`: a positive verified_use stayed True when ONLY the Route, the dispatch cadence or the Selection revision of the delivered row changed, and when BOTH Status and Sample value were deleted; `classify` gave CURRENT_PROOF to five checks that shared ONE receipt; `due_checks` scheduled an ML Stream B setting and a boolean demand time. The real 4152x55 and 6228x67 samples are NOT available to the Coder: those counts are MANAGER_CLAIM; the controls here are synthetic. Display never changes delivery or credit."""
import unittest
from stage_a.candidate_s3a import sim_local_reports as R
from stage_a.errors import Refusal
from .test_r119_local_reports import GOOD, EVID, SRC, AUTH, IDENT, PROOF
from .r126_dest import complete
OK = dict(cadence_known=True, calendar_known=True, adapter_known=True)
FW = complete({"Receipt ID": "RC-F", "Package ID": "PK-F", "Use reference": "U-F", "Requested by": "FW", "Request version": "v1", "Destination": "FW", "Route": "A", "Dispatch cadence": "15", "Selection revision": "r1", "Status": "proven-use", "Sample value": "11.25"})
BASE = R.validate_composer_row(dict(GOOD), evidence=dict(EVID), source_values=SRC, request=AUTH)
def VU(row, ident=IDENT, proof=PROOF, **k): return R.verified_use(row, expected=k.pop("expected", row), proof=proof, base=BASE, identity=ident, **dict(OK, **k))
def code(f):
    try: f(); return None
    except Refusal as e: return e.code
class Destination(unittest.TestCase):
    def test_1_the_positive_control_verifies(self): self.assertTrue(VU(dict(FW))["verified_use"])
    def test_2_route_cadence_or_selection_revision_changed_alone_is_refused(self):
        for col, val, why in (("Route", "B", "DESTINATION_ROUTE_NOT_THE_PROVEN_ONE"), ("Dispatch cadence", "60", "DESTINATION_DISPATCH_CADENCE_NOT_THE_PROVEN_ONE"), ("Selection revision", "r2", "DESTINATION_SELECTION_REVISION_NOT_THE_PROVEN_ONE")):
            row = dict(FW, **{col: val}); got = VU(row); self.assertFalse(got["verified_use"], col); self.assertIn(why, got["why"], col)
    def test_3_each_required_column_deleted_alone_and_status_with_sample_value_together_are_refused(self):
        for col in ("Status", "Sample value", "Route", "Dispatch cadence", "Selection revision"):
            row = {k: v for k, v in FW.items() if k != col}; got = VU(row); self.assertFalse(got["verified_use"], col); self.assertIn("DESTINATION_" + col.upper().replace(" ", "_") + "_MISSING", got["why"], col)
        both = {k: v for k, v in FW.items() if k not in ("Status", "Sample value")}; self.assertFalse(VU(both)["verified_use"])
    def test_4_the_proof_must_carry_the_same_route_and_cadence_as_the_identity(self):
        for k, v in (("route", "B"), ("cadence", "60")):
            got = VU(dict(FW), proof=dict(PROOF, **{k: v})); self.assertFalse(got["verified_use"], k); self.assertIn("PROOF_NOT_FOR_THIS_DELIVERY:" + k, got["why"], k)
        self.assertIn("PROOF_IDENTITY_NOT_SUPPLIED", VU(dict(FW), ident={k: v for k, v in IDENT.items() if k != "route"})["why"])
    def test_5_the_display_flag_never_changes_the_verdict(self):
        a = VU(dict(FW)); b = VU(dict(FW, **{"Display confirmed UTC": "2026-01-01T11:00:00Z"})); self.assertEqual(a, b)
class Classify(unittest.TestCase):
    def test_6_one_receipt_is_not_current_proof_for_five_checks(self):
        series = ("FW", "X", "V", "H1"); cs = [{"series": series, "check": 900 * i, "stream": "A", "revision": "r1", "cutoff": 0, "interval_minutes": 15} for i in range(1, 6)]
        ev = {R.ckey(c): {"receipt": "RC-ONE", "use_confirmed": True, "sample": "1"} for c in cs}; rows = R.report(cs, ev, now=10**6)["rows"]
        self.assertEqual({r["current"] for r in rows}, {"NOT_CURRENT:RECEIPT_REUSED_ACROSS_CHECKS"}); self.assertEqual({r["status"] for r in rows}, {"proven-use"})
        one = R.report(cs[:1], {R.ckey(cs[0]): ev[R.ckey(cs[0])]}, now=10**6)["rows"]; self.assertEqual(one[0]["current"], "CURRENT_PROOF")
        own = {R.ckey(c): dict(ev[R.ckey(c)], receipt="RC-" + str(i)) for i, c in enumerate(cs)}; self.assertEqual({r["current"] for r in R.report(cs, own, now=10**6)["rows"]}, {"CURRENT_PROOF"})
class Due(unittest.TestCase):
    def st(self, **k): return dict(dict(recipient="FW", symbol="X", variable="V", interval="H1", revision="r1", cutoff=0, effective_from=0, interval_minutes=15, included=True, stream="A"), **k)
    def test_7_ml_stream_b_and_a_boolean_demand_are_held_and_fw_stream_b_still_schedules(self):
        self.assertEqual(code(lambda: R.due_checks([self.st(stream="B", recipient="ML", demands=[900])], 0, 1800)), "SIM_LOCAL_REPORT_SETTING_MALFORMED")
        self.assertEqual(code(lambda: R.due_checks([self.st(stream="B", demands=[True])], 0, 1800)), "SIM_LOCAL_REPORT_SETTING_MALFORMED")
        self.assertEqual([c["check"] for c in R.due_checks([self.st(stream="B", demands=[900])], 0, 1800)[0]], [900])
class Csv(unittest.TestCase):
    def test_8_55_and_67_ordered_columns_round_trip_with_one_bom_and_a_second_fails(self):
        for cols, n in ((R.VARIABLE_HISTORY_COLUMNS, 55), (R.DESTINATION_COLUMNS, 67), (R.COMPOSER_COLUMNS, 24)):
            self.assertIsNotNone(cols); self.assertEqual(len(cols), n); self.assertEqual(len(set(cols)), n); row = {c: "v" + str(i) for i, c in enumerate(cols)}; text = R.export_rows(cols, [row])
            self.assertEqual(R.import_rows(cols, "\ufeff" + text), [row]); self.assertEqual(R.import_rows(cols, text), [row]); self.assertEqual(code(lambda: R.import_rows(cols, "\ufeff\ufeff" + text)), "SIM_LOCAL_REPORT_IMPORT_HEADER_NOT_THE_EXACT_COLUMNS")
            sw = list(cols); sw[0], sw[1] = sw[1], sw[0]; self.assertEqual(code(lambda: R.import_rows(sw, text)), "SIM_LOCAL_REPORT_IMPORT_HEADER_NOT_THE_EXACT_COLUMNS")
class Distinct(unittest.TestCase):
    def test_9_calculation_order_and_return_must_be_pairwise_distinct_each_pair_alone(self):
        ret = GOOD["Return ID"]; order = GOOD["Tracker order ID"]
        for name, mut in (("calc_eq_return", {"Calculation run": ret}), ("calc_eq_order", {"Calculation run": order}), ("order_eq_return", {"Return ID": order})):
            got = R.validate_composer_row(dict(GOOD, **mut), evidence=dict(EVID, **({"return_id": order} if name == "order_eq_return" else {})), source_values=SRC, request=AUTH)
            self.assertIn("CALCULATION_ORDER_RETURN_NOT_DISTINCT", got["problems"], name); self.assertFalse(got["verified_use"], name)
        self.assertTrue(R.validate_composer_row(dict(GOOD), evidence=dict(EVID), source_values=SRC, request=AUTH)["verified_use"])
if __name__ == "__main__": unittest.main()
