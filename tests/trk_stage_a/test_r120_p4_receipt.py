"""R120 item 5 (P4; SIM; CODER_AUTHORED_EXECUTION; `qualified` False). Manager SIM decision: a P4 receipt is REQUIRED whenever the optional auxiliary H4 observation is declared, admitted or used (recovery included); absence is established independently when it is genuinely unused; no fabricated P4; missing evidence is held BEFORE any dependency write; the legacy path (R119: compared only when the receipts table named P4) is versioned and closed. FOUND on 6f45bb4f: a plan declaring P4 with a receipts table that simply omitted P4 completed COMPLETE_VERIFIED on both routes."""
import unittest
from stage_a.candidate_s3a import sim_feed as F
from .test_r108_receipts import receipts, strict2, code, run
from .r126_clock import AV_CLOCK
from .test_r119_p4_receipt import with_p4
from .test_r108_receipts import SP, MF, table, ed, CONTRACTS
def undeclared(kind, rc):
    f = F.Feed.new_connected(F.STEPS, config={"p4": None}) if kind == "fw" else MF.MlFeed.new_connected(F.STEPS, config={"p4": None})
    return SP.enter(f, steps=F.STEPS, facts=table(), expected_delivery=ed(kind), receipts=rc, contracts=CONTRACTS, decision_clock=AV_CLOCK)
PREFIX = "SIM_FEED_P4_"
class P4Required(unittest.TestCase):
    def test_1_a_declared_p4_without_its_receipt_is_held_before_any_effect_on_both_routes_and_the_rule_is_versioned(self):
        self.assertEqual(F.P4_RECEIPT_RULE, "R120_P4_RECEIPT_REQUIRED_WHEN_DECLARED_ADMITTED_OR_USED_V2")
        for kind in ("fw", "ml"):
            f = strict2(kind, receipts(p4=False)); c = code(run, f, kind)
            self.assertTrue(type(c) is str and c.startswith(PREFIX + "DECLARED_WITHOUT_AN_INDEPENDENT_RECEIPT_HELD_BEFORE_"), (kind, c)); self.assertEqual(f.values, [], kind); self.assertNotEqual(f.read()["status"], "COMPLETE_VERIFIED", kind)
    def test_2_the_clean_declared_p4_with_its_receipt_completes_on_both_routes_control(self):
        for kind in ("fw", "ml"):
            f = strict2(kind, with_p4()); self.assertIsNone(code(run, f, kind), kind); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED", kind)
    def test_3_a_p4_receipt_for_an_observation_the_plan_does_not_declare_is_held(self):
        for kind in ("fw", "ml"):
            f = undeclared(kind, with_p4()); c = code(run, f, kind)
            self.assertTrue(type(c) is str and c.startswith(PREFIX + "RECEIPT_FOR_AN_UNDECLARED_OBSERVATION_HELD_BEFORE_"), (kind, c)); self.assertEqual(f.values, [], kind)
    def test_4_an_undeclared_plan_without_p4_raises_no_p4_hold_and_absence_is_read_from_the_stored_observations(self):
        for kind in ("fw", "ml"):
            f = undeclared(kind, receipts(p4=False)); c = code(run, f, kind); self.assertFalse(str(c).startswith(PREFIX), (kind, c, "the expected delivery of the default plan differs, which is a separate named hold"))
            f._stored_observations(); self.assertEqual(f._obs_extra.get("P4"), None, kind)
    def test_5_a_p4_admitted_without_a_declaration_is_held(self):
        for kind in ("fw", "ml"):
            f = undeclared(kind, receipts(p4=False)); f.w.admit("P4", 1.0, 1.0, 5, "H4"); c = code(run, f, kind)
            self.assertTrue(type(c) is str and "P4" in c and c.endswith(tuple(["DERIVE", "RECORD", "ACCEPT", "USE", "PROGRESS"])) or (type(c) is str and c.startswith(PREFIX + "ADMITTED_WITHOUT_A_DECLARATION_HELD_BEFORE_")), (kind, c)); self.assertNotEqual(f.read()["status"], "COMPLETE_VERIFIED", kind)
if __name__ == "__main__": unittest.main()
