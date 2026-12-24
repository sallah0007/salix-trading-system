"""R126 item 4 (SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False; read only, offline, no Power BI, no display credit). TB74 reproductions on 542892ed (`test_r125_reports.full()`): (a) removing ANY of the nine delivered identity columns (Instrument, Exact broker symbol, Timeframe, Variable ID, Check date UTC, Decision cutoff UTC, Units, Value ID and revision, Calculation run) still verified, because absent columns were skipped; (b) with the FW destination fixed, jointly changing the proof AND the identity to the ML recipient, stream B, check 1900 or cutoff 2000 (each separately) still verified. Now a complete typed delivery is required (an omitted column is a hold; a partial legacy display cannot prove use) and the destination, its clocks and its route are bound to the proof identity, so a jointly rewritten proof of another delivery does not verify."""
import unittest
from stage_a.candidate_s3a import sim_local_reports as R
from .test_r119_local_reports import IDENT, PROOF
from .test_r124_reports import VU
from .test_r125_reports import full, CHANGED
class Complete(unittest.TestCase):
    def test_1_the_complete_row_verifies(self): row = full(); self.assertTrue(VU(dict(row), expected=dict(row))["verified_use"])
    def test_2_each_identity_column_omitted_alone_is_a_hold_and_a_partial_display_proves_nothing(self):
        for col in R.IDENTITY_COLUMNS:
            row = full(); exp = dict(row); del row[col]; got = VU(row, expected=exp); self.assertFalse(got["verified_use"], col); self.assertIn("DESTINATION_" + col.upper().replace(" ", "_") + "_MISSING", got["why"], col)
        row = full(); exp = dict(row)
        for col in R.IDENTITY_COLUMNS: del row[col]
        self.assertFalse(VU(row, expected=exp)["verified_use"])
    def test_3_a_blank_or_placeholder_identity_value_is_missing(self):
        for col in R.IDENTITY_COLUMNS:
            for v in ("", "  ", "n/a", "unknown", None, 5):
                row = full(); exp = dict(row); row[col] = v; self.assertFalse(VU(row, expected=exp)["verified_use"], (col, v))
class JointRewrite(unittest.TestCase):
    def joint(self, **chg):
        row = full(); ident = dict(IDENT, **chg); proof = dict(PROOF, **chg); return VU(row, expected=dict(row), ident=ident, proof=proof)
    def test_4_the_proof_and_the_identity_changed_together_to_another_delivery_do_not_verify_the_fixed_destination(self):
        for name, chg in (("recipient ML", {"series": ("ML", "XAUUSD.test", "RANGE", "H1")}), ("stream B", {"stream": "B"}), ("check 1900", {"check": 1900}), ("cutoff 2000", {"cutoff": 2000}), ("route B", {"route": "B"}), ("symbol", {"series": ("FW", "EURUSD", "RANGE", "H1")}), ("timeframe", {"series": ("FW", "XAUUSD.test", "RANGE", "M15")})):
            got = self.joint(**chg); self.assertFalse(got["verified_use"], name)
    def test_5_the_control_with_proof_and_identity_unchanged_verifies(self): self.assertTrue(self.joint()["verified_use"])
    def test_6_the_expected_record_does_not_cover_a_column_the_row_carries(self):
        for col in CHANGED[:9]:
            row = full(); exp = {k: v for k, v in row.items() if k != col}; self.assertFalse(VU(row, expected=exp)["verified_use"], col)
class Producer(unittest.TestCase):
    def test_7_a_missed_gold_check_is_in_the_report_and_its_drilldown_names_the_instrument_and_reason(self):
        c = dict(IDENT, series=("FW", "XAUUSD", "RANGE", "H1"), interval_minutes=15)
        row = R.report([c], {R.ckey(c): dict(produced=False)}, now=c["check"] + 1)["rows"][0]; d = R.drill_down(row, {("A", c["series"]): 500}, [], {R.ckey(c): {"reason": "NO_FEED", "case": "CASE-G", "role": "OPS"}})
        self.assertEqual((row["status"], d["instrument"], d["timeframe"], d["reason"], d["case"], d["first_excluded_check_utc"]), ("missing", "XAUUSD", "H1", "NO_FEED", "CASE-G", 500))
        self.assertFalse(R.verified_use(full(), expected=full(), proof=dict(PROOF, status=row["status"], current=row["current"]), base=__import__("tests.trk_stage_a.test_r124_reports", fromlist=["BASE"]).BASE, identity=IDENT, cadence_known=True, calendar_known=True, adapter_known=True)["verified_use"], "a missed check has no use proof")
if __name__ == "__main__": unittest.main()
