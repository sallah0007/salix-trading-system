"""R111 items 15/16 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False). Manager repros on R110: (15) a late MULTI_MATCH at solo `consumed` (the receipt store EMPTY) or pair `recorded` (the issuer EMPTY) still rebuilt ML 1106, wrote one receipt/issue and completed; a failed subject appended at `recorded` still issued one. Now the ACTUAL final effects (record, issue, consumer receipt, incl. resume and callbacks) re-decide the scoped receipts and the shared failed-subject source at their own instant, holding with ZERO new writes. (16) popping or substituting `pre_effect`, or replacing the closure, still let ML get 1106: now the bound port and the owned closure are checked at startup, run, every effect and use; the closure is immutable (a rebind is refused) and a reopen binds the closure digest recorded in the plan. NOT built: durable incident/escalation, cross-process takeover (OPEN)."""
import unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_strict_profile as SP
from .test_r107_source import run, code
from .test_r108_receipts import FP
from .test_r109_failed import FID
from .test_r110_connected import Closure, late
_KEEP = []
def setUpModule():      # R111: standalone-run parity with the package conftest; this is the EXPLICIT legacy-fixture label, NOT real settlement (real a,b,c settlement is OPEN, see the R111 closeout)
    from stage_a.gateway import contracts as _G
    _KEEP.append(_G.SimulatedGateway.legacy_fixture_scope)
    if _G.SimulatedGateway.legacy_fixture_scope is None: _G.SimulatedGateway.legacy_fixture_scope = "TEST_LEGACY_FIXTURE_SCOPE_PRE_REV1"
def tearDownModule():
    from stage_a.gateway import contracts as _G
    _G.SimulatedGateway.legacy_fixture_scope = _KEEP.pop()
class Actual(unittest.TestCase):
    def v4(self, k, fail, closure=None): return Closure().v4(k, lambda: tuple(fail), closure or {FID: ()})
    def at(self, k, label, act, fail=None):
        fail = [] if fail is None else fail; f = self.v4(k, fail)
        def st(l):
            if l == label: act(f, fail)
        return f, code(run, f, k, stages=st)
    def test_1_a_late_ambiguity_at_solo_consumed_holds_the_consumer_receipt_with_zero_writes(self):
        f, c = self.at("ml", "consumed", lambda f, fail: late(f)); self.assertIsNotNone(c); self.assertIn("MULTI_MATCH", c); self.assertNotEqual(f.read()["status"], "COMPLETE_VERIFIED"); self.assertIsNone(getattr(f, "receipt_result", None), "no consumer receipt was written")
    def test_2_a_late_ambiguity_at_pair_recorded_holds_the_issue_with_zero_writes(self):
        f, c = self.at("fw", "recorded", lambda f, fail: late(f)); self.assertIsNotNone(c); self.assertIn("MULTI_MATCH", c); self.assertNotEqual(f.read()["status"], "COMPLETE_VERIFIED"); self.assertFalse(getattr(f, "issued", None), "nothing was issued")
    def test_3_a_failed_subject_appended_at_pair_recorded_holds_the_issue(self):
        f, c = self.at("fw", "recorded", lambda f, fail: fail.append(FID)); self.assertIsNotNone(c); self.assertFalse(getattr(f, "issued", None))
    def test_4_clean_runs_still_issue_exactly_once_and_complete(self):
        for k in ("fw", "ml"):
            f, c = self.at(k, "none", lambda f, fail: None); self.assertIsNone(c, k); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED", k)
class Integrity(unittest.TestCase):
    def go(self, k, label, act):
        fail = []; f = Closure().v4(k, lambda: tuple(fail), {FID: ()}); legs = []
        real = f.r.ports["deliver"]
        def dl(*a, **kw): legs.append(a[0]); return real(*a, **kw)
        f.r.ports["deliver"] = dl
        if label is None: act(f)
        def st(l):
            if l == label: act(f)
        return f, code(run, f, k, stages=st), legs
    def test_5_a_removed_or_substituted_pre_effect_port_holds_before_any_ml_delivery(self):
        for label, act in ((None, lambda f: f.r.ports.pop("pre_effect")), ("published1", lambda f: f.r.ports.pop("pre_effect")), ("published1", lambda f: f.r.ports.__setitem__("pre_effect", lambda *a: None)), (None, lambda f: f.r.ports.__setitem__("pre_effect", lambda *a: None))):
            f, c, legs = self.go("fw", label, act); self.assertEqual(c, "SIM_FEED_PRE_EFFECT_PORT_REMOVED_OR_SUBSTITUTED_HELD", label); self.assertNotIn("ML", legs, "ML was never delivered")
    def test_6_the_closure_is_owned_and_cannot_be_replaced(self):
        for label in ("legFW_done", "published1"):
            fail = []; f = Closure().v4("fw", lambda: tuple(fail), {FID: ()})
            def st(l, f=f, fail=fail):
                if l == label: fail.append(Closure.DEP); f.failed_closure = {FID: ()}
            self.assertEqual(code(run, f, "fw", stages=st), "SIM_FEED_FAILED_CLOSURE_IMMUTABLE_HELD", label); self.assertNotEqual(f.read()["status"], "COMPLETE_VERIFIED")
    def test_7_a_changed_private_closure_is_held_by_its_digest(self):
        f = Closure().v4("fw", lambda: (), {FID: ()}); f._fc = ((FID, (b"x" * 16,)),)
        self.assertEqual(code(run, f, "fw"), "SIM_FEED_FAILED_CLOSURE_CHANGED_HELD")
    def test_8_the_returned_closure_is_a_copy(self):
        f = Closure().v4("fw", lambda: (), {FID: ()}); c = f.failed_closure; c[b"zzzzzzzzzzzzzzzz"] = (); self.assertNotIn(b"zzzzzzzzzzzzzzzz", f.failed_closure)
if __name__ == "__main__": unittest.main()
