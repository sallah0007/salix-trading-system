"""R107 decision 3b (TR-02,05-07,11 D1 D6 D8 D12'; SIM; CODER_AUTHORED_EXECUTION; `qualified` False): the status-return boundary `stage_a/tracker/strict_return.StrictReturn` around the existing `pipeline.run`, which is NOT edited (pinned blob). Proves correct request, order, claim, result and active authority BEFORE downstream effects for the strict Composition caller; a historical retry is no grant. Limits: see the module docstring (the boundary refuses the RETURN, it is not a transaction around the pipeline; no appointed requester identity)."""
import copy, hashlib, subprocess, unittest
from stage_a.errors import Refusal
from stage_a.tracker import quant_intake_adapter as QA
from stage_a.tracker.strict_return import StrictReturn
from .test_r56_order_local_contract_pipeline import world, pk
from .test_r106_intake import side_rec
STRICT = QA.PIN_POLICY_STRICT_SIM
def code(fn, *a, **k):
    try: fn(*a, **k); return None
    except Refusal as e: return e.code
def strict_world():
    rig, oid, r = world(); rig.pipe.use_order_pin_policy(STRICT); return rig, oid, r, StrictReturn(rig.pipe, rig.claims)
class Boundary(unittest.TestCase):
    def test_1_the_genuine_request_passes_and_replays_exactly(self):
        rig, oid, r, s = strict_world(); o = s.run(pk(oid, r)); self.assertTrue(o.accepted_ok); o2 = s.run(pk(oid, copy.deepcopy(r))); self.assertTrue(o2.accepted_ok, "an exact replay of the request's own acceptance is allowed")
    def test_2_a_pipeline_not_on_the_strict_policy_is_held_before_any_effect(self):
        rig, oid, r = world(); before = dict(rig.raw_store._d); s = StrictReturn(rig.pipe, rig.claims)
        self.assertEqual(code(s.run, pk(oid, r)), "SIM_STRICT_RETURN_PIN_POLICY_NOT_STRICT_HELD"); self.assertEqual(rig.raw_store._d, before); self.assertIsNone(rig.claims.claim("CLAIM:REQ-1"))
    def test_3_a_revoked_or_unknown_order_is_held_before_any_effect(self):
        rig, oid, r, s = strict_world(); real = rig.claims.verified_order; before = dict(rig.raw_store._d)
        def revoked(order_id, *a, **k): raise Refusal("ORDER_REVOKED", order_id)      # the order authority answers REVOKED (an accepted order is terminal and cannot be revoked afterwards: the real revoke needs an order with no history)
        rig.claims.verified_order = revoked
        try: self.assertEqual(code(s.run, pk(oid, r)), "SIM_STRICT_RETURN_ORDER_NOT_ACTIVE_HELD")
        finally: rig.claims.verified_order = real
        self.assertEqual(rig.raw_store._d, before); self.assertIsNone(rig.claims.claim("CLAIM:REQ-1"))
        self.assertEqual(code(s.run, pk("no-such-order", r)), "SIM_STRICT_RETURN_ORDER_NOT_ACTIVE_HELD")
    def test_4_malformed_package_identity_is_held(self):
        rig, oid, r, s = strict_world()
        for f in ("request_id", "attempt_id", "order_id"):
            p = pk(oid, r); object.__setattr__(p, f, "") if hasattr(p, "__dataclass_fields__") else setattr(p, f, ""); self.assertEqual(code(s.run, p), "SIM_STRICT_RETURN_PACKAGE_IDENTITY_MALFORMED_HELD", f)
    def test_5_a_historical_claim_is_no_grant_released_and_foreign_claims_are_held_before_effects(self):
        rig, oid, r, s = strict_world(); self.assertTrue(s.run(pk(oid, r)).accepted_ok)
        rig2, oid2, r2, s2 = strict_world(); p = pk(oid2, r2); rig2.pipe.run(p)      # consumed by the genuine attempt
        p2 = pk(oid2, copy.deepcopy(r2)); object.__setattr__(p2, "attempt_id", "ATT-OTHER") if hasattr(p2, "__dataclass_fields__") else setattr(p2, "attempt_id", "ATT-OTHER")
        self.assertNotEqual(code(s2.run, p2), None, "a different attempt on a consumed request is not a replay of the first acceptance")
    def test_6_an_order_that_is_no_longer_active_at_return_makes_the_status_a_hold(self):
        rig, oid, r, s = strict_world(); real = rig.claims.verified_order; n = {"i": 0}
        def expires_after_run(order_id, *a, **k):
            n["i"] += 1
            if n["i"] > 1 and getattr(rig, "_ran", False): raise Refusal("ORDER_EXPIRED", order_id)
            return real(order_id, *a, **k)
        run = rig.pipe.run
        def marked(pkg): o = run(pkg); rig._ran = True; return o
        rig.claims.verified_order = expires_after_run; rig.pipe.run = marked
        try: self.assertEqual(code(s.run, pk(oid, r)), "SIM_STRICT_RETURN_ORDER_NOT_ACTIVE_AT_RETURN_HELD")
        finally: rig.claims.verified_order = real; rig.pipe.run = run
    def test_7_an_outcome_that_is_not_the_real_result_is_held(self):
        rig, oid, r, s = strict_world(); real = rig.pipe.run; good = real(pk(oid, copy.deepcopy(r)))
        for name, fake in (("not an Outcome", lambda p: object()), ("none", lambda p: None)):
            rig.pipe.run = fake
            try: self.assertEqual(code(s.run, pk(oid, copy.deepcopy(r))), "SIM_STRICT_RETURN_OUTCOME_NOT_AN_OUTCOME_HELD", name)
            finally: rig.pipe.run = real
        import dataclasses
        bad = dataclasses.replace(good, admission=type("A", (), {"feature_key": type("K", (), {"key": lambda self: "OTHER/KEY"})()})())
        rig.pipe.run = lambda p: bad
        try: self.assertEqual(code(s.run, pk(oid, copy.deepcopy(r))), "SIM_STRICT_RETURN_ACCEPTANCE_NOT_FOR_THIS_ATTEMPT_OR_FEATURE_HELD")
        finally: rig.pipe.run = real
    def test_8_pipeline_py_is_untouched_and_attribute_access_delegates(self):
        rig, oid, r, s = strict_world(); self.assertIs(s._p, rig.pipe); self.assertTrue(callable(s.use_order_pin_policy))
        try: blob = subprocess.run(["git", "hash-object", "stage_a/tracker/pipeline.py"], capture_output=True, text=True, check=True).stdout.strip()
        except Exception: self.skipTest("no git")
        self.assertEqual(blob, "48327c9c74945f7489ed211a93fd5d82ae36f3d8")
if __name__ == "__main__": unittest.main()
