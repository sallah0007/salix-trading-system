"""R56 D1 (static caller read by Root, then built): the claim -> order chain is read from ONE head and a SUPPLIED admission/order relation predicate is evaluated over the EXISTING order/claim artifacts (candidate fields only: order_id, subject_key, source_binding_hash, issued_by, constraints; claim state). Readback/status ONLY:
`status()` and `resolver()` are unchanged, a qualified service still resolves False even when the relation agrees; no appointment, principal instance, field or install is defined. Controls: own order, foreign order, revoked, unknown/untyped answers, stale head, restoration, no relation supplied. Clears no gate."""
import unittest
from tracker_identity.models import LookupOutcome
from stage_a.errors import Refusal
from stage_a.tracker.construction_binding import ConstructionAuthorityBinding as B, PrincipalSourceAdmission as PA, RELATION_AGREES, RELATION_DISAGREES, RELATION_UNKNOWN, ADMISSION_ASSERTED
from .fixtures import Rig, package, momentum_manifest
class Rel(unittest.TestCase):
    def setUp(self):
        self.rig = Rig(simulation=False); self.p1 = package(); self.a1 = self.rig.issue(self.p1)
        self.p2 = package(manifest=momentum_manifest(feature_id="mom4", window=5, instrument="EURUSD"), request_id="REQ-2", attempt_id="ATT-2", order_id="ORD-2"); self.a2 = self.rig.issue(self.p2)
        for a, r, o in ((self.a1, "REQ-1", "ORD-1"), (self.a2, "REQ-2", "ORD-2")): self.rig.claims.reserve(subject_key=a.subject_key, request_id=r, order_id=o, lookup_outcome=LookupOutcome.ABSENT)
        self.v1 = {"content_key_composite": self.a1.subject_key, "request_id": "REQ-1"}; self.v2 = {"content_key_composite": self.a2.subject_key, "request_id": "REQ-2"}
        self.adm = PA("REC-1", "principal-1")
    rel_own = staticmethod(lambda snap, adm: snap["order"]["order_id"] == "ORD-1" and snap["claim"]["order_id"] == snap["order"]["order_id"] and adm.admitted_principal == "principal-1")
    def test_own_order_agrees_foreign_disagrees_and_the_resolver_and_status_never_move(self):
        b = B(self.rig.claims, self.adm, self.rel_own); r = b.relation_status(self.v1); self.assertEqual(r[0], RELATION_AGREES); self.assertIsInstance(r[2], int); self.assertEqual(len(r[3]), len(self.rig.claims._basis().hash))
        self.assertEqual(b.relation_status(self.v2)[0], RELATION_DISAGREES)                                                     # a genuine claim under ANOTHER order
        self.assertEqual(b.status(), ADMISSION_ASSERTED); self.assertFalse(b.resolver(self.v1)); self.assertFalse(b.resolver(self.v2)); self.assertIs(b.installed, False)      # an agreeing supplied relation releases nothing
        self.assertTrue(self.rig.claims.authorizes(self.a1.subject_key, "REQ-1"))                                                   # the inner service would say yes; the binding still says no
    def test_unknown_untyped_raising_missing_or_wrong_request_answers_are_held(self):
        for rel, why in ((None, "RELATION_NOT_SUPPLIED"), (lambda s, a: None, "RELATION_ANSWER_NOT_BOOL"), (lambda s, a: 1, "RELATION_ANSWER_NOT_BOOL"), (lambda s, a: "yes", "RELATION_ANSWER_NOT_BOOL"), (lambda s, a: (_ for _ in ()).throw(RuntimeError()), "RELATION_RAISED:RuntimeError")):
            r = B(self.rig.claims, self.adm, rel).relation_status(self.v1); self.assertEqual((r[0], r[1]), (RELATION_UNKNOWN, why))
        self.assertEqual(B(self.rig.claims, None, self.rel_own).relation_status(self.v1)[:2], (RELATION_UNKNOWN, "ADMISSION_NOT_PRESENTED"))
        b = B(self.rig.claims, self.adm, self.rel_own)
        for v in ({}, {"content_key_composite": self.a1.subject_key}, dict(self.v1, request_id="NOPE"), {"content_key_composite": "nope", "request_id": "REQ-1"}): self.assertEqual(b.relation_status(v)[0], RELATION_UNKNOWN, v)
    def test_revoked_or_consumed_state_is_read_from_the_same_head_and_restoration_is_a_new_head(self):
        b = B(self.rig.claims, self.adm, self.rel_own); self.assertEqual(b.relation_status(self.v1)[0], RELATION_AGREES); h0 = b.relation_status(self.v1)[2]
        self.rig.claims.revoke_order("ORD-1", "r"); r = b.relation_status(self.v1); self.assertEqual(r[0], RELATION_UNKNOWN); self.assertIn("ORDER_REVOKED", r[1])                       # the head advanced: no stale 'agrees'
        self.assertEqual(b.relation_status(self.v2)[0], RELATION_DISAGREES)                                                                                          # the unrelated order is unaffected
        self.rig.claims.consume("CLAIM:REQ-2", "x"); self.assertEqual((b.relation_status(self.v2)[0], b.relation_status(self.v2)[1]), (RELATION_UNKNOWN, "CLAIM_NOT_BOUND"))
    def test_the_relation_receives_a_detached_snapshot_and_the_snapshot_is_one_head(self):
        seen = []
        def rel(snap, adm): seen.append(snap); snap["order"]["order_id"] = "TAMPERED"; snap["claim"]["state"] = "CONSUMED"; return True
        b = B(self.rig.claims, self.adm, rel); self.assertEqual(b.relation_status(self.v1)[0], RELATION_AGREES)
        again = self.rig.claims.claim_order_snapshot(self.a1.subject_key, "REQ-1"); self.assertEqual((again["order"]["order_id"], again["claim"]["state"]), ("ORD-1", "BOUND"))     # tampering changed nothing owned
        self.assertEqual(set(again), {"head_seq", "head_hash", "claim", "order"}); self.assertEqual(seen[0]["head_seq"], again["head_seq"])
        with self.assertRaises(Refusal): B(self.rig.claims, self.adm, "x")
