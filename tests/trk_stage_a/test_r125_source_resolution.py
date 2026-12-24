"""R125 S1 (1) (SIM; CODER_AUTHORED_EXECUTION; `qualified` False). TB74 reproduction on ae8b4b5f: with a wrong P2 digest, a missing P2 receipt, zero or multiple matching contracts the feed held immediately (paired and solo), but the SAME Core could then seal at query/fence 20, `derive(20)` and `evaluate` (113 / 993) in all eight cases. Now the held observation is quarantined IN the Core (its own record, raw preserved, reason kept) so seal, derive and evaluate refuse on every path; the clean control still derives."""
import unittest
from .test_r107_source import make, run, code
from .r126_clock import AV_CLOCK
from .test_r107_facts import table
from .test_r107_profile import ed
from .test_r108_receipts import receipts, CONTRACTS, FP
from stage_a.candidate_s3a import sim_feed as F, sim_strict_profile as SP
def build(kind, case):
    rc = receipts(); f = make(kind)
    if case == "digest": rc["P2"] = dict(rc["P2"], raw_digest="0" * 64)
    if case == "missing": del rc["P2"]
    if case == "zero": f.w.obs.register_contract("SRC-C1", "v1", "NOT-THE-SHAPE", 10, True)
    if case == "multi": f.w.obs.register_contract("SRC-C1", "v1", FP, 10, True); f.w.obs.register_contract("SRC-C2", "v1", FP, 10, True)
    SP.enter(f, steps=F.STEPS, facts=table(), expected_delivery=ed(kind), receipts=rc, contracts=CONTRACTS, decision_clock=AV_CLOCK); return f
def direct(f):
    try: d = f.w.derive(20); v, _ = f.w.evaluate(d); return ("DERIVED", v)
    except Exception as e: return ("REFUSED", getattr(e, "code", type(e).__name__))
class Resolution(unittest.TestCase):
    def test_1_the_eight_held_cases_cannot_be_sealed_derived_or_evaluated_by_the_same_core(self):
        for kind in ("fw", "ml"):
            for case, want in (("digest", "DIFFERS"), ("missing", "MISSING"), ("zero", "ZERO_MATCH"), ("multi", "MULTI_MATCH")):
                f = build(kind, case); c = code(run, f, kind); self.assertIn(want, c, (kind, case)); raw_before = list(f.w.obs._replay()["obs"])
                self.assertEqual(direct(f), ("REFUSED", "MEMBER_BLOCKED"), (kind, case, c)); self.assertEqual(list(f.w.obs._replay()["obs"]), raw_before, "the raw observation is preserved")
                q = f.w.obs._replay()["q"]; self.assertTrue(any(any(r.startswith("SOURCE_RECEIPT") for r in v["reasons"]) for v in q.values()), (kind, case, "the reason is recorded in the Core"))
    def test_2_the_clean_control_completes_and_nothing_is_quarantined(self):
        for kind in ("fw", "ml"):
            f = build(kind, "clean"); self.assertIsNone(code(run, f, kind), kind); self.assertEqual(f.w.obs._replay()["q"], {}, kind)
if __name__ == "__main__": unittest.main()
