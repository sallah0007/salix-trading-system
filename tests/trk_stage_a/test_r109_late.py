"""R109 item 13 (07/08/09/13 P2/4 to P5/6; SIM; CODER_AUTHORED_EXECUTION; `qualified` False): a second matching contract registered AFTER admission makes the same envelope MULTI_MATCH; R108 V2 matched only at admission, so the run still COMPLETE_VERIFIED. Now the scoped receipt is re-resolved by the Core before EVERY later dependent effect (derive, record, accept/publish, use; run and resume). Prior immutable reads stand. NOT built: new-contract refresh/replacement semantics, unknown nested fields, event/server/units, corrections (OPEN)."""
import unittest
from stage_a.candidate_s3a import sim_feed as F, sim_assembly as A
from .test_r107_source import run, code, resume, Stop
from .test_r108_receipts import strict2, cut2, reopen2, FP, stores
def late(f): f.w.obs.register_contract("SRC-C2", "v1", FP, 10, True)
class Late(unittest.TestCase):
    def test_1_the_manager_repro_a_late_second_contract_is_held_at_every_stage_both_feeds(self):
        for k in ("fw", "ml"):
            for label in ("admitted0", "admitted1", "published0", "published1", "accepted1", "committed1"):
                f = strict2(k); state = {"n": 0}
                def st(l, f=f, label=label):
                    if l == label: late(f)
                c = code(run, f, k, stages=st)
                self.assertIsNotNone(c, (k, label)); self.assertIn("MULTI_MATCH", c, (k, label)); self.assertNotEqual(f.read()["status"], "COMPLETE_VERIFIED", (k, label))
    def test_2_the_resolution_the_manager_ran_is_what_the_core_returns(self):
        f = strict2("fw"); self.assertIsNone(code(run, f, "fw")); late(f); raw = A.payload(990., 3., ""); av = int(F.STEPS[1][3])
        self.assertEqual(f.w.obs.resolve_contract(dict(symbol="XAUUSD", timeframe="H1", payload=raw.hex(), watermark=av), raw, av), ("QUARANTINED", "MULTI_MATCH"))
    def test_3_a_late_contract_before_resume_from_published1_holds_before_the_consumer_use_and_a_clean_resume_completes(self):
        for k in ("fw", "ml"):
            f, box = cut2(k, "published1"); g = reopen2(k, box); late(g); c = code(resume, g, k)
            self.assertIn("MULTI_MATCH", c or "", k); self.assertNotEqual(g.read()["status"], "COMPLETE_VERIFIED", k)
            f, box = cut2(k, "published1"); g = reopen2(k, box); self.assertIsNone(code(resume, g, k), k); self.assertEqual(g.read()["status"], "COMPLETE_VERIFIED", k)
    def test_4_the_hold_names_the_effect_it_stopped_and_writes_no_derived_value(self):
        f = strict2("fw")
        def st(l):
            if l == "admitted1": late(f)
        c = code(run, f, "fw", stages=st); self.assertTrue(c.endswith("_BEFORE_DERIVE"), c); self.assertEqual(len(f.values), 1, "only the first (pre-ambiguity) bar was ever derived")
    def test_5_a_clean_v2_run_is_unchanged(self):
        for k in ("fw", "ml"):
            f = strict2(k); self.assertIsNone(code(run, f, k)); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED")
if __name__ == "__main__": unittest.main()
