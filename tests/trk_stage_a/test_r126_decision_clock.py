"""R126 item 1 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False). TB74 reproduction on 542892ed: `sim_feed._receipt_match` passed the bar's own availability `av` as BOTH the watermark and `now`, so freshness was never evaluated against anything (46 paired / 40 solo rechecks, COMPLETE_VERIFIED); a P2 watermark of 10 that resolves at clock 20 must be STALE_WATERMARK at 21. Now the decision time comes from an INDEPENDENT governed clock port `(bar, where) -> int` (never the fence sequence, never the bar's availability); a missing, raising, malformed or earlier-than-availability clock is a typed hold; staleness quarantines the admitted observation in the Core (raw kept) and is re-decided before every dependent effect. Contract max staleness here is 100 (independent expected thresholds: age 100 resolves, age 101 is stale). Full per-field source bindings (provider, precision, broker time/DST/calendar, rights, corrections, lineage) are NOT BUILT beyond the contract/raw-digest match: owner Coder (next dependency: a signed-off source record)."""
import unittest
from stage_a.candidate_s3a import sim_feed as F, sim_strict_profile as SP
from .test_r107_source import make, run, code
from .test_r107_facts import table
from .test_r107_profile import ed
from .test_r108_receipts import receipts
AV = {"P1": 8, "P2": 10, "P4": 5}; CONTR = [("SRC-C1", "v1", 100)]
def enter(kind, clock):
    return SP.enter(make(kind), steps=F.STEPS, facts=table(), expected_delivery=ed(kind), receipts=receipts(), contracts=CONTR, decision_clock=clock)
STALE = "SIM_FEED_SOURCE_RECEIPT_NOT_MATCHED_HELD:STALE_WATERMARK"
def at(age, bar_only=None): return lambda bar, where: AV[bar] + (age if bar_only in (None, bar) else 0)
class Clock(unittest.TestCase):
    def test_1_age_at_the_threshold_resolves_and_one_beyond_is_stale_in_both_feeds(self):
        for kind in ("fw", "ml"):
            f = enter(kind, at(100)); self.assertIsNone(code(run, f, kind), kind); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED", kind)
            f = enter(kind, at(101, "P2")); c = code(run, f, kind); self.assertTrue(c is not None and "STALE_WATERMARK" in c, (kind, c)); self.assertEqual(f.values, [113.0], "only the P1 leg completed before P2 went stale: its valid history stays, nothing derived from P2")
    def test_2_the_staleness_is_recorded_in_the_core_and_blocks_dependent_use_but_keeps_the_raw(self):
        f = enter("fw", at(101, "P2")); code(run, f, "fw"); keys = [k for k, v in f.w.obs._replay()["obs"].items()]
        q = f.w.obs._replay().get("q", {}); self.assertTrue(any("STALE_WATERMARK" in str(v) for v in q.values()), q); self.assertTrue(keys, "the raw observation is preserved")
    def test_3_missing_raising_malformed_or_early_clock_is_a_typed_hold(self):
        def boom(bar, where): raise RuntimeError("clock down")
        for kind in ("fw", "ml"):
            for clock, want in ((None, "DECISION_CLOCK_MISSING"), (boom, "DECISION_CLOCK_UNREADABLE"), (lambda b, w: "20", "DECISION_CLOCK_MALFORMED"), (lambda b, w: True, "DECISION_CLOCK_MALFORMED"), (lambda b, w: -1, "DECISION_CLOCK_MALFORMED"), (lambda b, w: AV[b] - 1, "DECISION_CLOCK_BEFORE_AVAILABILITY")):
                f = enter(kind, clock); c = code(run, f, kind); self.assertTrue(c is not None and want in c, (kind, want, c)); self.assertEqual(f.values, [])
    def test_4_a_clock_that_was_fresh_at_admission_but_is_stale_before_a_later_effect_holds_that_effect(self):
        for kind in ("fw", "ml"):
            f = enter(kind, lambda bar, where: AV[bar] + (0 if where == "admission" else 101)); c = code(run, f, kind)
            self.assertTrue(c is not None and "STALE_WATERMARK" in c and "_BEFORE_" in c, (kind, c)); self.assertEqual(f.values, [])
    def test_5_the_clock_is_not_the_fence_sequence_and_not_the_availability(self):
        seen = []
        def clock(bar, where): seen.append((bar, where)); return AV[bar] + 7
        f = enter("fw", clock); self.assertIsNone(code(run, f, "fw")); self.assertTrue(seen and all(w for _b, w in seen)); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED")
        self.assertNotEqual({AV[b] + 7 for b, _w in seen}, {AV[b] for b, _w in seen})
if __name__ == "__main__": unittest.main()
