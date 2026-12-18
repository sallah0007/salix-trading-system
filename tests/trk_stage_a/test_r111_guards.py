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

class Patterns(unittest.TestCase):
    """item 29: all 16 evidence patterns (dispatched/acknowledged/received/used present or absent at ONE cutoff) on both sides, at 180 (before the stop) and 181 (after it); the later-evidence-without-dispatch cases are CONTRADICTORY, never ENDED"""
    def reg(self, side):
        r = N.RecallRegister(__import__("tests.trk_stage_a.test_r109_schedule", fromlist=["DAY"]).DAY)
        r.append("R1", requester="own", reason="stop", authority="A1", decided_at=170, effective_at=181, first_excluded_cutoff=181, before_version="v1", after_version="v2", side=side, variable="MN1_MEAN12", parent_ids=("P",)); return r
    def test_6_sixteen_patterns_both_sides_both_cutoffs(self):
        import itertools
        KS = ("dispatched", "acknowledged", "received", "used")
        for side in ("FW", "ML"):
            r = self.reg(side); other = "ML" if side == "FW" else "FW"
            for c in (180, 181):
                for bits in itertools.product((0, 1), repeat=4):
                    ev = {k: ({c} if b else set()) for k, b in zip(KS, bits)}; got = r.account(side, "MN1_MEAN12", 200, [c], ev)[c]
                    def pre(bits):      # R112: the EXACT expected state of a pre-stop cycle (the ladder), not a membership check
                        d, a, rc, u = bits
                        if not d: return "CONTRADICTORY_EVIDENCE_WITHOUT_DISPATCH" if (a or rc or u) else "EXPECTED_BUT_NO_DISPATCH_EVIDENCE"
                        if bits not in ((1, 0, 0, 0), (1, 1, 0, 0), (1, 1, 1, 0), (1, 1, 1, 1)): return "CONTRADICTORY_EVIDENCE_OUT_OF_ORDER"      # R113 dated edit: 1001, 1010, 1011, 1101 were hidden behind the earlier state
                        return "DISPATCHED_UNACKNOWLEDGED" if not a else "ACKNOWLEDGED_NOT_RECEIVED" if not rc else "RECEIPT_ONLY" if not u else "USED"
                    if c == 180: self.assertEqual(got, pre(bits), (side, c, bits))
                    else:
                        want = "UNEXPECTED_POST_STOP_DELIVERY" if bits[0] else ("CONTRADICTORY_EVIDENCE_WITHOUT_DISPATCH" if any(bits[1:]) else "ENDED"); self.assertEqual(got, want, (side, c, bits))
                    self.assertNotEqual(got, "ENDED" if (bits[0] or any(bits[1:])) else "x", (side, c, bits))
                    self.assertEqual(r.account(other, "MN1_MEAN12", 200, [c], ev)[c], pre(bits), "the other side is never recalled")
class Ledger(unittest.TestCase):
    def test_7_the_bound_export_carries_the_verifier_and_the_ordered_parents(self):
        from .test_r110_ledger_schedule import full
        from .test_r109_ledger import pk
        p = pk(); ok = lambda rid, kind, ref, want, ids: True; L, _ = full(p, ok); b = L.export_bound(); self.assertEqual(b["verifier"], "V1"); self.assertTrue(all(v[2] is not None for v in b["values"] if v[1] is not None))
        self.assertIsNotNone(D.ConsumerLedger.replay(p, b, strict=True, receipt_verify=ok, verifier_id="V1"))
        for kw in ({}, {"receipt_verify": ok, "verifier_id": "V2"}):
            self.assertEqual(code(D.ConsumerLedger.replay, p, b, strict=True, **kw), "SIM_DAILY_CONSUMER_REPLAY_VERIFIER_DIFFERS_OR_MISSING_HELD", kw)
        self.assertEqual(code(D.ConsumerLedger, p, strict=True, receipt_verify=ok), "SIM_DAILY_CONSUMER_RECEIPT_VERIFIER_ID_REQUIRED_HELD")
        L0, _ = full(p); b0 = L0.export_bound(); self.assertIsNone(b0["verifier"]); self.assertEqual(code(D.ConsumerLedger.replay, p, b0, strict=True, receipt_verify=ok, verifier_id="V1"), "SIM_DAILY_CONSUMER_REPLAY_VERIFIER_DIFFERS_OR_MISSING_HELD", "an added verifier is a substitution")
    def test_8_a_history_with_the_same_mean_is_a_different_value_identity(self):
        a = stream("MN1"); bars = list(a.bars); (c0, x0, v0), (c1, x1, v1) = bars[0], bars[1]; bars[0], bars[1] = (c0, x1, v0), (c1, x0, v1)
        pa = D.build(six(), FEATS, a.calendar[-1] + 100); pb = D.build(six(MN1=D.Stream("MN1", bars, a.calendar, raw_ref=a.raw_ref)), FEATS, a.calendar[-1] + 100)
        ga = {r["variable_definition_id"]: r for r in pa["features"]}["MN1_MEAN12"]; gb = {r["variable_definition_id"]: r for r in pb["features"]}["MN1_MEAN12"]
        self.assertEqual(ga["value"], gb["value"]); self.assertNotEqual(ga["value_id"], gb["value_id"]); self.assertNotEqual(pa["downstream_ref"], pb["downstream_ref"])
        L = D.ConsumerLedger(pa, strict=False); self.assertIsNone(code(D.ConsumerLedger.replay, pa, L.export()))
if __name__ == "__main__": unittest.main()
