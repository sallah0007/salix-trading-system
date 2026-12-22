"""R125 S3 (SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False; read only, offline, no Power BI). TB74 reproductions on ae8b4b5f: (1) a destination row with all 67 columns filled and an independent `expected`: changing ONLY Instrument, Exact broker symbol, Timeframe, Variable ID, Check date UTC, Decision cutoff UTC, Units, Value ID and revision or Calculation run still gave verified_use True (Route and Sample value already failed); (2) the REAL `report([dict(IDENT, interval_minutes=15)], evidence, now=2000)` omitted route and cadence, so the proof it produces failed its own verifier; (3) `report(iter([check]), ...)` returned ZERO rows silently; (4) a receipt shared by two checks stopped counting as reused when the report was filtered to one of them."""
import unittest
from stage_a.candidate_s3a import sim_local_reports as R
from stage_a.errors import Refusal
from .test_r119_local_reports import IDENT, PROOF
from .test_r124_reports import FW, VU
def full():
    row = {c: "v-" + str(i) for i, c in enumerate(R.DESTINATION_COLUMNS)}
    row.update(FW); row.update({"Exact broker symbol": IDENT["series"][1], "Variable ID": IDENT["series"][2], "Timeframe": IDENT["series"][3]}); return row
CHANGED = ("Instrument", "Exact broker symbol", "Timeframe", "Variable ID", "Check date UTC", "Decision cutoff UTC", "Units", "Value ID and revision", "Calculation run", "Route", "Sample value")
class Matrix(unittest.TestCase):
    def test_1_the_full_67_column_positive_control_verifies(self):
        row = full(); self.assertEqual(len(row), 67); got = VU(dict(row), expected=dict(row)); self.assertTrue(got["verified_use"], got)
    def test_2_each_identity_column_changed_alone_is_refused_with_its_own_reason(self):
        for col in CHANGED:
            row = full(); exp = dict(row); row[col] = "CHANGED"; got = VU(row, expected=exp); self.assertFalse(got["verified_use"], col)
    def test_3_a_column_the_expected_record_does_not_cover_is_not_a_pass(self):
        for col in CHANGED[:9]:
            row = full(); exp = {k: v for k, v in row.items() if k != col}; got = VU(row, expected=exp); self.assertFalse(got["verified_use"], col); self.assertIn("DESTINATION_" + col.upper().replace(" ", "_") + "_NOT_THE_EXPECTED_ONE", got["why"])
    def test_4_a_symbol_variable_or_timeframe_that_is_not_the_proven_series_is_refused_even_if_expected_agrees(self):
        for col in ("Exact broker symbol", "Variable ID", "Timeframe"):
            row = full(); row[col] = "EURUSD"; got = VU(row, expected=dict(row)); self.assertFalse(got["verified_use"], col); self.assertIn("DESTINATION_" + col.upper().replace(" ", "_") + "_NOT_THE_PROVEN_SERIES", got["why"])
    def test_5_the_display_only_column_still_changes_nothing(self):
        row = full(); a = VU(dict(row), expected=dict(row)); row["Display confirmed UTC"] = "other"; self.assertEqual(VU(dict(row), expected=dict(row)), a)
class Producer(unittest.TestCase):
    CHECK = dict(IDENT, interval_minutes=15)
    def rows(self, checks, ev):
        return R.report(checks, ev, now=2000)["rows"]
    def test_6_the_real_report_row_carries_route_and_cadence_and_its_own_proof_verifies(self):
        ev = {R.ckey(self.CHECK): {"receipt": "RC-F", "use_confirmed": True, "sample": "11.25"}}
        row = self.rows([self.CHECK], ev)[0]; self.assertEqual((row.get("route"), row.get("cadence")), ("A", "15"))
        proof = {k: row[k] for k in ("series", "stream", "receipt", "sample", "check", "revision", "cutoff", "route", "cadence")}; proof.update(status=row["status"], current=row["current"]); ident = dict(proof); ident.pop("status"); ident.pop("current")
        got = R.verified_use(dict(FW), expected=dict(FW), proof=proof, base=__import__("tests.trk_stage_a.test_r124_reports", fromlist=["BASE"]).BASE, identity=ident, cadence_known=True, calendar_known=True, adapter_known=True); self.assertTrue(got["verified_use"], got)
    def test_7_an_iterator_is_listed_once_and_gives_the_same_rows_a_non_iterable_is_a_typed_hold(self):
        ev = {R.ckey(self.CHECK): {"receipt": "RC-F", "use_confirmed": True, "sample": "11.25"}}
        self.assertEqual(self.rows(iter([self.CHECK]), ev), self.rows([self.CHECK], ev)); self.assertEqual(len(self.rows(iter([self.CHECK]), ev)), 1)
        with self.assertRaises(Refusal) as c: R.report(5, ev, now=2000)
        self.assertEqual(c.exception.code, "SIM_LOCAL_REPORT_CHECKS_NOT_ITERABLE")
    def test_8_a_receipt_shared_with_a_check_that_the_report_was_filtered_away_is_still_reused(self):
        a = dict(self.CHECK); b = dict(self.CHECK, check=1900)
        ev = {R.ckey(x): {"receipt": "RC-ONE", "use_confirmed": True, "sample": "1"} for x in (a, b)}
        self.assertEqual(self.rows([a], ev)[0]["current"], "NOT_CURRENT:RECEIPT_REUSED_ACROSS_CHECKS", "the filtered report still sees the other check's use of the receipt")
        own = {R.ckey(a): ev[R.ckey(a)]}; self.assertEqual(self.rows([a], own)[0]["current"], "CURRENT_PROOF", "the control: its own receipt alone is current")
if __name__ == "__main__": unittest.main()
