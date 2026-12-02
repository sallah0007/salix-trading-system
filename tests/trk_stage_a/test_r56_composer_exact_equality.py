"""R56 Stage 2: Composer intake / build gate do not trust caller-supplied equality. Pre-fix observations: a lookup whose `state` was a str subclass with a forged __eq__ read as DONE (PROCEED);
the build gate's `!=` against the order's stored constraint accepted a forged-__ne__ value that differed from the order."""
import unittest
from stage_a.composer import intake as IN
from stage_a.composer import request_record as RR
from stage_a.errors import Refusal
from .test_r29_intake_order import rec, lk, issue, br, abs_
from .fixtures import Rig

class Forged(str):
    def __eq__(s, o): return True
    def __ne__(s, o): return False
    __hash__ = str.__hash__

class IntakeExactTypes(unittest.TestCase):
    def test_forged_lookup_state_is_not_done(self):
        l = lk(); l["REGISTRY_LOOKUP"] = {"state": Forged("PENDING"), "ref": "r"}
        self.assertEqual(IN.evaluate_intake(rec(), "ORDER", l).disposition, IN.FAIL_CLOSED)
    def test_forged_lookup_ref_and_nondict_lookup_are_not_done(self):
        l = lk(); l["REGISTRY_LOOKUP"] = {"state": "DONE", "ref": Forged("r")}; self.assertEqual(IN.evaluate_intake(rec(), "ORDER", l).disposition, IN.FAIL_CLOSED)
        class D(dict): pass
        l = lk(); l["REGISTRY_LOOKUP"] = D(state="DONE", ref="r"); self.assertEqual(IN.evaluate_intake(rec(), "ORDER", l).disposition, IN.FAIL_CLOSED)
    def test_forged_enum_values_are_refused(self):
        for k in ("REQUEST_CLASS", "TARGET_CONSUMER", "REQUESTER_TYPE", "REQUEST_CONTEXT", "OUTCOME_INFORMATION_ACCESS"):
            with self.subTest(k): self.assertEqual(IN.evaluate_intake(rec(**{k: Forged("whatever")}), "ORDER", lk()).disposition, IN.FAIL_CLOSED)
    def test_forged_collision_value_is_not_none(self):
        l = lk(); l["ACTIVE_PENDING_REQUEST_LOOKUP"] = {"state": "DONE", "ref": "r", "collision": Forged("CLASH")}
        self.assertEqual(IN.evaluate_intake(rec(), "ORDER", l).disposition, IN.REVIEW_REQUIRED)
    def test_positive_control_still_proceeds(self):
        self.assertEqual(IN.evaluate_intake(rec(), "ORDER", lk()).disposition, IN.PROCEED)

class BuildGateValueEquality(unittest.TestCase):
    def test_forged_ne_value_cannot_pass_as_the_ordered_constraint(self):
        rig = Rig(); c = rig.claims; oid = issue(c)["order_id"]
        abs_(c, oid, br())                                                                      # positive control: exact restatement passes
        for k in ("CANDIDATE_IDENTITY", "EXPECTED_DELIVERY_CONTRACT", "OUTCOME_INFORMATION_ACCESS"):
            with self.subTest(k):
                with self.assertRaises(Refusal) as cm: abs_(c, oid, br(**{k: Forged("something-else")}))
                self.assertEqual(cm.exception.code, "COMPOSER_BUILD_DIFFERS_FROM_ORDER")
    def test_order_id_subclass_is_not_an_order_id(self):
        rig = Rig(); c = rig.claims; oid = issue(c)["order_id"]
        with self.assertRaises(Refusal) as cm: abs_(c, Forged(oid), br())
        self.assertEqual(cm.exception.code, "COMPOSER_BUILD_NEEDS_TRACKER_ORDER_ID")

if __name__ == "__main__": unittest.main()
