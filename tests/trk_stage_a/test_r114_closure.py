"""R114 S1 defect (SP.enter / V4-V6 reopen with failed_closure={FID:('other',)} leaked AttributeError at closure_digest; SIM synthetic; CODER_AUTHORED_EXECUTION): every entry validates the closure BEFORE any digest, plan comparison, binding or write; a valid but CHANGED byte closure on reopen keeps the plan-mismatch hold."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_ml_feed as MF, sim_strict_profile as SP, sim_recording as REC
from . import test_r112_recovery as R
from .r126_clock import AV_CLOCK
from .test_r107_source import code as _code
from .test_r107_facts import table
from .test_r107_profile import ed, make
from .test_r108_receipts import receipts, CONTRACTS
from .test_r109_failed import FID
def code(fn, *a, **k):
    try: fn(*a, **k)
    except Refusal as e: return e.code
    except Exception as e: return 'CRASH:' + type(e).__name__      # a non-typed crash is an ASSERTION failure here, never a pass
HOLD = "SIM_FEED_FAILED_CLOSURE_MALFORMED_HELD"
BAD = ({FID: ("other",)}, {FID: "x"}, {"k": (b"x",)}, {FID: (1,)}, {}, [FID], "closure", 5)
def enter(f, closure, **kw): return SP.enter(f, steps=F.STEPS, facts=table(), expected_delivery=ed("fw"), receipts=receipts(), contracts=CONTRACTS, decision_clock=AV_CLOCK, failed_subjects=lambda: (), failed_closure=closure, **kw)
class Entries(unittest.TestCase):
    def test_1_enter_holds_a_malformed_closure_typed_with_nothing_bound_or_written(self):
        for bad in BAD:
            f = make("fw"); cfg0 = dict(f.cfg); plan0 = f.plan() if hasattr(f, "plan") else None
            self.assertEqual(code(enter, f, bad), HOLD, repr(bad)); self.assertEqual(dict(f.cfg), cfg0); self.assertIsNone(getattr(f, "_profile", None)); self.assertEqual(f.plan() if hasattr(f, "plan") else None, plan0); self.assertIsNone(f.failed_source)
    def test_2_the_direct_bind_entry_and_the_digest_helper_hold_the_same_way(self):
        for bad in BAD:
            self.assertEqual(code(F.Feed.closure_digest, bad), HOLD, repr(bad))
            f = make("fw"); self.assertIn(code(f.bind_failed_subjects, lambda: (), bad), (HOLD, "SIM_FEED_FAILED_SUBJECT_CLOSURE_MALFORMED_HELD"), repr(bad))      # the direct bind entry already had its own typed hold; self.assertIsNone(f.failed_source)
    def test_3_a_valid_closure_still_enters_and_a_none_closure_is_unchanged(self):
        f = make("fw"); self.assertIsNone(code(enter, f, {FID: ()})); self.assertEqual(f._profile, SP.PROFILE_V4)
class Reopen(unittest.TestCase):
    def reopen(self, k, env, box, closure):
        cls = F.Feed if k == "fw" else MF.MlFeed; src = REC.WitnessSource().pin(box["w"])
        return SP.reopen(cls, copy.deepcopy(box["img"]), historical=box["w"], witness_source=src, steps=F.STEPS, facts=table(), expected_delivery=ed(k), receipts=receipts(), contracts=CONTRACTS, decision_clock=AV_CLOCK, failed_subjects=lambda: (), failed_closure=closure, settled_parent=env.sp())
    def test_4_a_malformed_closure_on_a_v6_reopen_is_typed_and_a_changed_valid_one_keeps_the_plan_mismatch(self):
        for k in ("fw", "ml"):
            with R.legacy_off():
                env = R.Env(k)
                with env.active():
                    f, sp, box = R.cut(k, env)
                    for bad in BAD: self.assertEqual(code(self.reopen, k, env, box, bad), HOLD, (k, repr(bad)))
                    changed = code(self.reopen, k, env, box, {FID: (b"X" * 16,)}); self.assertIsNotNone(changed, k); self.assertNotEqual(changed, HOLD); self.assertIn("CLOSURE", changed, k)
                    self.assertIsNone(code(self.reopen, k, env, box, {FID: ()}), "the recorded closure reopens")
