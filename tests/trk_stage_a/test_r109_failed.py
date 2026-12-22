"""R109 04/13 (P3+P5; SIM; CODER_AUTHORED_EXECUTION; `qualified` False): ONE shared failed-subject source (SIM injection; profile V3 = V2 + that port) is asked through the real Health impact supplier for every consumer leg before publication and before use, on the pair path and the solo path. Before: a failed subject injected into a consumer's supplier blocked that consumer only; the pair feed COMPLETE_VERIFIED. Health owns incident disposition; no escalation owner is appointed here (OPEN: durable escalation/ack to Master Health)."""
import unittest
from stage_a.candidate_s3a import sim_feed as F, sim_ml_feed as MF, sim_strict_profile as SP
from .test_r107_source import make, run, code
from .r126_clock import AV_CLOCK
from .test_r107_facts import table
from .test_r107_profile import ed
from .test_r108_receipts import receipts, CONTRACTS
FID = b"0123456789:;<=>?"
def strict3(kind, failed):
    return SP.enter(make(kind), steps=F.STEPS, facts=table(), expected_delivery=ed(kind), receipts=receipts(), contracts=CONTRACTS, decision_clock=AV_CLOCK, failed_subjects=failed)
class Failed(unittest.TestCase):
    def test_1_a_failed_subject_in_the_shared_source_holds_both_feeds_before_publication_and_use(self):
        for k in ("fw", "ml"):
            f = strict3(k, lambda: (FID,)); c = code(run, f, k)
            self.assertIsNotNone(c, k); self.assertIn("FAILED_SUBJECT", c, k); self.assertNotEqual(f.read()["status"], "COMPLETE_VERIFIED", k)
    def test_2_an_empty_or_unrelated_subject_does_not_block_and_the_run_completes(self):
        for k in ("fw", "ml"):
            for fn in (lambda: (), lambda: (b"other-subject-xx",)):
                f = strict3(k, fn); self.assertIsNone(code(run, f, k), k); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED", k)
    def test_3_an_unreadable_or_raising_source_is_a_hold_never_an_empty_default(self):
        def boom(): raise ValueError("source down")
        for k in ("fw", "ml"):
            c = code(run, strict3(k, boom), k); self.assertIn("FAILED_SUBJECT", c or "", k)
    def test_4_the_profile_v3_needs_the_port_and_v2_cannot_be_upgraded_in_place(self):
        from stage_a.errors import Refusal
        f = make("fw")
        with self.assertRaises(Refusal) as cm: SP.enter(f, steps=F.STEPS, facts=table(), expected_delivery=ed("fw"), failed_subjects=lambda: ())
        self.assertEqual(cm.exception.code, "SIM_STRICT_PROFILE_V3_NEEDS_THE_V2_RECEIPTS_HELD")
        f = make("fw")
        with self.assertRaises(Refusal) as cm: f.bind_failed_subjects(object())
        self.assertEqual(cm.exception.code, "SIM_FEED_FAILED_SUBJECT_SOURCE_MALFORMED_HELD")
        f.bind_failed_subjects(lambda: ())
        with self.assertRaises(Refusal) as cm: f.bind_failed_subjects(lambda: ())
        self.assertEqual(cm.exception.code, "SIM_FEED_FAILED_SUBJECT_SOURCE_REBOUND_HELD")
    def test_5_a_failure_appearing_between_publication_and_use_is_held_before_the_use(self):
        for k in ("fw", "ml"):
            box = {"bad": False}; f = strict3(k, lambda: (FID,) if box["bad"] else ())
            def st(l):
                if l == "published1": box["bad"] = True
            c = code(run, f, k, stages=st); self.assertIn("BEFORE_USE_HELD", c or "", k)
    def test_6_the_consumers_share_the_one_source_not_a_local_empty_default(self):
        from stage_a.candidate_s3a import sim_ml_composition as M, sim_ml_standalone as S
        src = lambda: ()
        from . import r91_world as RW
        f = F.Feed.new_connected(F.STEPS, {"fw_ml": "ML_FW_AUGMENTED", "learned": list(RW.LEARNED)}); f.run(); f.bind_failed_subjects(src); self.assertIs(M.SimFwMlConsume(f).failed_source, src)
        g = strict3("ml", src); self.assertIsNone(code(run, g, "ml")); self.assertIs(g._sa().failed_source, src)
    def test_7_a_failed_subject_present_from_the_start_publishes_nothing(self):
        for k in ("fw", "ml"):
            f = strict3(k, lambda: (FID,)); c = code(run, f, k); self.assertIn("BEFORE_USE_HELD", c or "", k); self.assertEqual(len(f.values), 1, "the first bar was derived but never recorded, accepted or published")
if __name__ == "__main__": unittest.main()
