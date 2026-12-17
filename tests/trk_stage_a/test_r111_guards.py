"""R111 item 34 (independent guard review; SIM; CODER_AUTHORED_EXECUTION): tests whose guards a Manager trial removed WITHOUT any test failing on R110. (1) `test_r107_daily_package.test_11` had its raw-coverage assertion hidden inside a comment: a LIVE test here (MN1 bars[:2]+bars[6:], full calendar, cutoff last+100) requires `SIM_DAILY_RAW_COVERAGE_NOT_INDEPENDENTLY_COMPLETE_PACKAGE_HELD`, kept distinct from the late 8/12 case. (2) The closure guard `feature_id not in closure` is exercised with a closure that is well formed but lacks the entry. (3) The typed prior guard `set(p) != {...}` is exercised with a valid prior plus ONE unexpected key, and non-dict values separately. NOT built: governed raw window outside the feature lookback (OPEN)."""
import unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_daily_package as D, sim_native_schedule as N
from .test_r107_daily_package import six, stream, FEATS, code
from .test_r109_schedule import streams
from .test_r107_source import make
class Daily(unittest.TestCase):
    def test_1_missing_raw_closes_hold_the_package_with_its_own_code(self):
        mn = stream("MN1"); short = D.Stream("MN1", mn.bars[:2] + mn.bars[6:], mn.calendar)
        self.assertEqual(code(D.build, six(MN1=short), FEATS, mn.calendar[-1] + 100), "SIM_DAILY_RAW_COVERAGE_NOT_INDEPENDENTLY_COMPLETE_PACKAGE_HELD")
    def test_2_late_8_of_12_is_a_different_outcome_from_missing_raw(self):
        mn = stream("MN1"); late = [(c, x, c + 10**9 if 2 <= i <= 5 else a) for i, (c, x, a) in enumerate(mn.bars)]
        p = D.build(six(MN1=D.Stream("MN1", late, mn.calendar)), FEATS, mn.calendar[-1] + 100); self.assertEqual(p["features"][1]["reasons"], ["INPUT_CLOSES_MISSING:8_OF_12"])
class Guards(unittest.TestCase):
    def test_3_a_closure_that_lacks_the_entry_is_held_even_when_otherwise_well_formed(self):
        f = make("fw")
        with self.assertRaises(Refusal) as cm: f.bind_failed_subjects(lambda: (), {b"x" * 16: ()})
        self.assertEqual(cm.exception.code, "SIM_FEED_FAILED_SUBJECT_CLOSURE_MALFORMED_HELD")
    def test_4_a_valid_prior_with_one_unexpected_key_is_a_typed_hold(self):
        ok = {"close_id": "D1-prev", "available": 100, "stream": "D1", "state": "VERIFIED"}
        self.assertEqual(N.snapshot_gate(1001, streams(D1={"due": False, "prior": ok}))["closes"]["D1"], "D1-prev")
        self.assertEqual(code(N.snapshot_gate, 1001, streams(D1={"due": False, "prior": dict(ok, unexpected=1)})), "SIM_NATIVE_NOT_DUE_STREAM_HAS_NO_TYPED_PRIOR_HELD")
    def test_5_non_dict_priors_are_typed_holds_separately(self):
        for bad in (("D1-prev", 100, "D1", "VERIFIED"), ["D1-prev"], "x", 5, set()): self.assertEqual(code(N.snapshot_gate, 1001, streams(D1={"due": False, "prior": bad})), "SIM_NATIVE_NOT_DUE_STREAM_HAS_NO_TYPED_PRIOR_HELD", repr(bad))
if __name__ == "__main__": unittest.main()
