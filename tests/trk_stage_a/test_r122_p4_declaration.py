"""R122 item 6 (P4; SIM; CODER_AUTHORED_EXECUTION; `qualified` False). FOUND by the Manager on 54afefaa and reproduced here on both routes: with the ACTUAL stored H4 = (1, 1, 5) and the receipt of `test_r119_p4_receipt.with_p4()` UNCHANGED, plans declaring (2, 0, 5), (1.25, 1, 5), (1, .75, 5), (1.25, .75, 5), (1, 1, 4) and (1, 1, 6) all COMPLETED: the receipt was compared with the stored bytes using the DECLARED availability and nothing compared the declaration itself with the stored observation. The full typed declaration (x, y, availability, timeframe) is now compared with the stored observation and its stored availability BEFORE the receipt, any derivation or any write; the reverse (declared (1,1,5), stored time or value altered) is held too."""
import unittest
from .test_r108_receipts import strict2, code, run, table, ed, CONTRACTS
from .r126_clock import AV_CLOCK
from .test_r119_p4_receipt import with_p4
from stage_a.candidate_s3a import sim_feed as F, sim_ml_feed as MF, sim_strict_profile as SP
PLANS = ((2, 0, 5), (1.25, 1, 5), (1, .75, 5), (1.25, .75, 5), (1, 1, 4), (1, 1, 6))
HOLD = "SIM_FEED_P4_DECLARATION_DIFFERS_FROM_STORED_OBSERVATION_HELD_BEFORE_DERIVE"
def feed(kind, declared, stored, tf="H4"):
    cls = F.Feed if kind == "fw" else MF.MlFeed
    f = SP.enter(cls.new_connected(F.STEPS, {"p4": [float(declared[0]), float(declared[1]), declared[2], tf]}), steps=F.STEPS, facts=table(), expected_delivery=ed(kind), receipts=with_p4(), contracts=CONTRACTS, decision_clock=AV_CLOCK)
    f._admit_p4 = lambda: f.w.admit("P4", float(stored[0]), float(stored[1]), stored[2], "H4")      # what the Core role ACTUALLY stores, whatever the plan declares
    return f
class Declaration(unittest.TestCase):
    def test_1_the_control_where_declaration_and_stored_observation_agree_completes_on_both_routes(self):
        for kind in ("fw", "ml"):
            f = feed(kind, (1, 1, 5), (1, 1, 5)); self.assertIsNone(code(run, f, kind), kind); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED", kind)
    def test_2_each_declared_plan_that_differs_from_the_stored_h4_is_held_before_derivation_on_both_routes(self):
        for kind in ("fw", "ml"):
            for plan in PLANS:
                f = feed(kind, plan, (1, 1, 5)); c = code(run, f, kind)
                self.assertEqual(c, HOLD, (kind, plan)); self.assertEqual(f.values, [], (kind, plan, "no derived value")); self.assertNotEqual(f.read()["status"], "COMPLETE_VERIFIED", (kind, plan))
    def test_3_the_reverse_a_stored_value_or_time_that_differs_from_the_declaration_is_held_too(self):
        for kind in ("fw", "ml"):
            for stored in ((2, 0, 5), (1.25, 1, 5), (1, .75, 5), (1, 1, 4), (1, 1, 6)):
                f = feed(kind, (1, 1, 5), stored); c = code(run, f, kind)
                self.assertIsNotNone(c, (kind, stored)); self.assertNotEqual(f.read()["status"], "COMPLETE_VERIFIED", (kind, stored)); self.assertEqual(f.values, [], (kind, stored))
                self.assertTrue(c == HOLD or c.startswith("SIM_FEED_SOURCE_RECEIPT_NOT_MATCHED_HELD"), (kind, stored, c))      # a changed VALUE also fails the receipt; a changed TIME only the declaration check
    def test_4_a_declaration_with_another_timeframe_label_is_refused_at_the_plan(self):
        from stage_a.errors import Refusal
        for kind in ("fw", "ml"):
            with self.assertRaises(Refusal) as c: feed(kind, (1, 1, 5), (1, 1, 5), tf="H1")
            self.assertEqual(c.exception.code, "SIM_FEED_CONFIG_MALFORMED_HELD" if kind == "fw" else "SIM_MLFEED_CONFIG_MALFORMED_HELD", kind)
class Direct(unittest.TestCase):
    def test_5_the_declaration_check_itself_compares_the_timeframe_label_and_each_field(self):
        from stage_a.errors import Refusal
        f = feed("fw", (1, 1, 5), (1, 1, 5)); f._facts_contract = dict(getattr(f, "_facts_contract", None) or {}, P4=(("timeframe", "H4"),)); raw = b"x=1.0;y=1.0;t"
        def go(p4, stored=(raw, 5, True)):
            try: f._p4_declaration(p4, stored, "T")
            except Refusal as e: return e.code
        self.assertIsNone(go((1.0, 1.0, 5, "H4")), "the agreeing declaration passes the check"); bad = "SIM_FEED_P4_DECLARATION_DIFFERS_FROM_STORED_OBSERVATION_HELD_BEFORE_T"
        for p4 in ((1.0, 1.0, 5, "D1"), (2.0, 1.0, 5, "H4"), (1.0, 2.0, 5, "H4"), (1.0, 1.0, 6, "H4")): self.assertEqual(go(p4), bad, p4)
        self.assertEqual(go((1.0, 1.0, 5, "H4"), (raw, 5, False)), bad)
if __name__ == "__main__": unittest.main()
