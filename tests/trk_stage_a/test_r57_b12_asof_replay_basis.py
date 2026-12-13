"""R57 trace correction (Manager, B12 / ADD-4): the consumer-feature eligibility candidate is `TrackerCore.eligible_asof` (stage_a/core/tracker_core.py, as-of replay over the Core's own journal), NOT `stage_a/tracker/historical_eligibility.py`
(which reconstructs ML GENERATION eligibility for a past event under the MLCore two-part gate and is a different object). Earlier closeout rows that mapped B12 to historical_eligibility are corrected in docs (TRK-STAGE-A-R57-D-B-C-SOURCE-TO-DESIGN-PACKAGE.md s10).
These tests pin that a CAPTURED replay basis (asof_seq) is not changed by LATER records, including later-appended records carrying EARLIER timestamps (a backdated correction), and that qualified use stays HELD with the missing source-owned inputs named. Simulation-evidence class only: nothing here is the ADD-4 ledger (its schema/typed
inputs are source-absent) and no qualified eligibility is claimed."""
import unittest
from .test_r24_core import mk, ver


class AsOfBasis(unittest.TestCase):
    def test_a_later_backdated_correction_does_not_change_the_captured_basis_but_changes_head(self):
        c = mk(); ver(c, at=10, age=5); s0 = c._j.head().seq
        self.assertEqual(c.eligible_asof("K", "1", s0, 12)["reasons"], [])
        ver(c, l2="FAIL", at=9, age=5)                                                       # appended LATER (higher seq) but timestamped EARLIER than the first record
        self.assertEqual(c.eligible_asof("K", "1", s0, 12)["reasons"], [])                   # captured basis unchanged
        self.assertEqual(c.eligible_asof("K", "1", c._j.head().seq, 12)["reasons"], ["RECORDING_HEALTH_NOT_HEALTHY"])      # head reflects the correction
        d = type(c)(c._j, simulation=True); self.assertEqual(d.eligible_asof("K", "1", s0, 12)["reasons"], [])            # cold readback over the same journal agrees

    def test_a_later_quarantine_is_invisible_at_the_captured_basis(self):
        c = mk(); ver(c, at=10, age=5); s0 = c._j.head().seq; c.quarantine("K", "late finding")
        self.assertEqual(c.eligible_asof("K", "1", s0, 12)["reasons"], []); self.assertIn("QUARANTINED", c.eligible_asof("K", "1", c._j.head().seq, 12)["reasons"])

    def test_qualified_use_stays_held_and_names_the_missing_source_owned_inputs(self):
        c = mk(sim=False); r = c.eligible_asof("K", "1", c._j.head().seq, 12)
        self.assertEqual((r["state"], r["eligible"], r["mode"]), ("HELD", False, "QUALIFIED_HELD")); self.assertTrue(r["undetermined_inputs"])      # the ADD-4 ledger schema/typed inputs are not supplied


if __name__ == "__main__": unittest.main()
