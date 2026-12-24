"""R128 item 4 (SIM synthetic; read only; no Power BI; no display credit; CODER_AUTHORED_EXECUTION; `qualified` False). Reproduced on 1adc85a9: with the row, the independent expected record, the identity and the proof ALL rewritten together (Sample value 11.25 -> 109, or Route, cadence, revision) `verified_use` stayed True, because every comparison was between values the caller supplies. Why R127 missed it: its tests changed one input at a time. Repair (opt-in, fail closed when required): the INDEPENDENTLY STORED producer record of the receipt must equal the row, expected record, identity and proof; the result says `producer_record` EQUAL / HELD / NOT_SUPPLIED. NOT BUILT here: the real producer store (an appointed source) and the reverse drilldowns / BOM 24/55/67 over it; this is the SIM resolution seam only."""
import unittest
from .test_r119_local_reports import IDENT, PROOF
from .test_r124_reports import VU
from .test_r125_reports import full
def produced(row, ident): return {row["Receipt ID"]: {"row": dict(row), "identity": dict(ident)}}
class Producer(unittest.TestCase):
    def test_1_the_produced_record_equal_to_everything_verifies_and_says_so(self):
        row = full(); g = VU(dict(row), producer=produced(row, IDENT)); self.assertTrue(g["verified_use"], g["why"]); self.assertEqual(g["producer_record"], "EQUAL"); self.assertEqual(VU(dict(row))["producer_record"], "NOT_SUPPLIED")
    def test_2_rewriting_row_expected_identity_and_proof_together_is_held_by_the_produced_record(self):
        for chg, col in (({"sample": "109"}, "Sample value"), ({"route": "B"}, "Route"), ({"cadence": "60"}, "Dispatch cadence"), ({"revision": "r2"}, "Selection revision")):
            row = full(); prod = produced(row, IDENT); new = dict(row); new[col] = chg[next(iter(chg))]; g = VU(dict(new), expected=dict(new), ident=dict(IDENT, **chg), proof=dict(PROOF, **chg), producer=prod)
            self.assertEqual(g["producer_record"], "HELD", chg); self.assertTrue(any(w.startswith("IDENTITY_NOT_THE_PRODUCED_ONE:") for w in g["why"]), (chg, g["why"])); self.assertTrue(any(w.startswith("DESTINATION_ROW_NOT_THE_PRODUCED_ONE:" + col) for w in g["why"]), (chg, g["why"]))
            self.assertEqual(VU(dict(new), expected=dict(new), ident=dict(IDENT, **chg), proof=dict(PROOF, **chg))["producer_record"], "NOT_SUPPLIED", "without the producer record the joint rewrite is reported as NOT producer-checked")
    def test_3_a_required_but_missing_or_malformed_or_foreign_producer_record_is_held(self):
        row = full()
        for prod in (None, {}, {"OTHER": {"row": {}, "identity": {}}}, {row["Receipt ID"]: {"row": dict(row)}}, []):
            g = VU(dict(row), producer=prod, producer_required=True); self.assertFalse(g["verified_use"], prod); self.assertEqual(g["producer_record"], "HELD", prod)
if __name__ == "__main__": unittest.main()
