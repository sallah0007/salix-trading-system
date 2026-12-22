"""R125 S2 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False; no production authority). TB74 reproduction on ae8b4b5f: `run_strict(side_rec('FORWARD_WALK', REQUESTER_TYPE=who, REQUESTER_ID='unresolved-999', REQUEST_CONTEXT='RESEARCH_HYPOTHESIS', **STREAM_B))` was CONSUMED for AI, DIAGNOSTIC, MANUAL_REVIEW, OWNER, MANAGER and FORWARD_WALK. Now the requester of a Stream B exploration is resolved independently (a registered Forward Walk conversion whose scope, purpose, hypothesis and original issue are the record's) at the governed ORDER transition, before issue / build / reuse; missing, revoked and foreign evidence holds. Blueprint 809-810, Composer 352-355 / 484-487, Connected 2379-2385 are cited by ID only. The four paths stay separate: FW A scheduled 15m, FW B demand, ML regular Gateway, ML governed research (research is not a regular-gap fill: NOT BUILT beyond the Stream B guard)."""
import unittest
from .test_r106_intake import side_rec
from .test_r124_intent_authority import run_strict, registered, STREAM_B
WHO = ("AI", "DIAGNOSTIC", "MANUAL_REVIEW", "OWNER", "MANAGER", "FORWARD_WALK")
def rec(who, **k): return side_rec("FORWARD_WALK", REQUESTER_TYPE=who, REQUESTER_ID="unresolved-999", REQUEST_CONTEXT="RESEARCH_HYPOTHESIS", **dict(STREAM_B, **k))
class Requester(unittest.TestCase):
    def test_1_an_unresolved_requester_of_every_type_is_held_before_the_order_is_issued(self):
        for who in WHO:
            for res in (None, "none"):
                rig, stage, why = run_strict(rec(who), resolver=(None if res is None else (lambda rid: None)))
                self.assertEqual(stage, "ISSUE", (who, res)); self.assertIsNone(rig.claims.claim("CLAIM:REQ-1"), who)
    def test_2_only_a_registered_forward_walk_conversion_is_consumed_and_the_registration_must_be_this_requester(self):
        r = rec("FORWARD_WALK"); self.assertEqual(run_strict(r)[1:], ("CONSUMED", None))
        for who in WHO[:-1]: self.assertEqual(run_strict(rec(who))[1], "ISSUE", who)      # a registered FW entry never makes an OWNER / MANAGER / AI / DIAGNOSTIC / MANUAL_REVIEW record a Forward Walk request
    def test_3_revoked_foreign_unconverted_and_edited_registrations_are_held(self):
        r = rec("FORWARD_WALK")
        for name, over in (("revoked", {"status": "REVOKED"}), ("foreign_id", {"requester_id": "someone-else"}), ("not_fw", {"requester_type": "MACHINE_LEARNING"}), ("no_conversion", {"fw_conversion": False}), ("scope", {"scope": "y"}), ("purpose", {"purpose": "other"}), ("hypothesis", {"hypothesis": "other"}), ("original_issue", {"original_issue": "other"})):
            rig, stage, why = run_strict(r, resolver=registered(r, **over)); self.assertEqual(stage, "ISSUE", name); self.assertTrue(why, name)
    def test_4_a_resolver_that_raises_or_a_missing_resolver_is_a_typed_hold_never_a_pass(self):
        r = rec("FORWARD_WALK")
        def boom(rid): raise RuntimeError("registry down")
        self.assertEqual(run_strict(r, resolver=boom)[1], "ISSUE"); self.assertEqual(run_strict(r, resolver=None)[1], "ISSUE")
    def test_5_the_regular_paths_do_not_need_the_stream_b_registry(self):
        for side in ("FORWARD_WALK", "MACHINE_LEARNING"):
            self.assertEqual(run_strict(side_rec(side), resolver=None)[1:], ("CONSUMED", None), side)
if __name__ == "__main__": unittest.main()
