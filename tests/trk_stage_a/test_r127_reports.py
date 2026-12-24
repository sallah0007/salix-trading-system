"""R127 item 7 (SIM synthetic; read only; no Power BI; no display credit; CODER_AUTHORED_EXECUTION). Reproduced on bf9c92c3 with test_r125_reports.full() and VU with row, proof and identity fixed: changing ONLY the independent expected record (Route A->B, Dispatch cadence 15->60, Selection revision r1->r2, Sample value 11.25->109, Status->Quarantined) still verified (five of five), and a cutoff of 10**30 raised OverflowError out of the verifier. Why the tests missed it: R126 compared the row with expected and with the proof but never asked whether expected itself equals the proven value for these five columns; every R126 clock test used representable instants. Repair: the expected record must equal the proven identity value for those five columns, and an unrepresentable instant is a typed hold. Limit (NOT BUILT): a row, expected record, proof and identity rewritten JOINTLY to the same other value needs an independent typed producer record (owner Coder; next dependency: the real Tracker/Composer producer history route)."""
import unittest
from .test_r119_local_reports import IDENT, PROOF
from .test_r124_reports import VU
from .test_r125_reports import full
class Expected(unittest.TestCase):
    def test_1_the_control_with_everything_equal_verifies(self): row = full(); self.assertTrue(VU(dict(row), expected=dict(row))["verified_use"])
    def test_2_each_column_changed_in_the_expected_record_alone_is_held_for_that_column(self):
        for col, v in (("Route", "B"), ("Dispatch cadence", "60"), ("Selection revision", "r2"), ("Sample value", "109"), ("Status", "Quarantined")):
            row = full(); exp = dict(row); exp[col] = v; g = VU(dict(row), expected=exp); self.assertFalse(g["verified_use"], col); self.assertIn("DESTINATION_" + col.upper().replace(" ", "_") + "_EXPECTED_NOT_THE_PROVEN_ONE", g["why"], col)
    def test_3_a_proof_and_identity_rewrite_without_the_independent_expected_record_is_held(self):
        for chg in ({"sample": "Z"}, {"sample": "unknown"}, {"revision": "r2"}, {"cadence": "60"}, {"route": "B"}):
            row = full(); g = VU(dict(row), expected=dict(row), ident=dict(IDENT, **chg), proof=dict(PROOF, **chg)); self.assertFalse(g["verified_use"], chg)
    def test_4_an_unrepresentable_instant_is_a_typed_hold_not_an_exception(self):
        for key in ("cutoff", "check"):
            for bad in (10 ** 30, -10 ** 30):
                row = full(); g = VU(dict(row), expected=dict(row), ident=dict(IDENT, **{key: bad}), proof=dict(PROOF, **{key: bad})); self.assertFalse(g["verified_use"], (key, bad)); self.assertTrue(any("CLOCK" in w for w in g["why"]), (key, bad, g["why"]))
if __name__ == "__main__": unittest.main()
