"""R115 item 3 (02a/b purpose and origin; SIM; CODER_AUTHORED_EXECUTION; `qualified` False). FOUND on R114 (`test_r106_intake` repro): after a valid `cand-1` order, `issue_order` for the SAME subject by another requester or the opposite recipient under a DIFFERENT issuer (`issued_by`), source binding hash or validity bound (`valid_until_seq`) was ATTACHED_AS_PROVENANCE, and the strict build / StrictReturn then consumed the claim on it. R115: an existing order reused under another authority is REVIEW_REQUIRED (never attached, never idempotent); each association records the authority it was attached under; the use-time association view lists only associations attached under EXACTLY the order's current authority."""
import copy, unittest
from stage_a.composer import order_authority as OA
from stage_a.tracker import quant_intake_adapter as QA
from .fixtures import Rig
from .test_r29_intake_order import rec, lk, issue
from .test_r56_order_local_contract_pipeline import world, pk
from .test_r106_intake import side_rec
STRICT = QA.PIN_POLICY_STRICT_SIM
AUTH = (dict(issued_by="OTHER"), dict(source_binding_hash="SRC-OTHER"), dict(valid_until_seq=0), dict(valid_until_seq=10 ** 6), dict(issued_by="OTHER", source_binding_hash="SRC-OTHER", valid_until_seq=0))
REQ = (dict(REQUESTER_ID="agent-2"), dict(TARGET_CONSUMER="MACHINE_LEARNING"), dict(TARGET_CONSUMER="MACHINE_LEARNING", REQUESTER_TYPE="MACHINE_LEARNING", REQUESTER_ID="agent-ml", REQUEST_ORIGIN="MACHINE_LEARNING", REQUEST_CONTEXT="ML_DATASET_OR_MODEL_NEED"), dict(TARGET_CONSUMER="FORWARD_WALK", REQUESTER_TYPE="FORWARD_WALK", REQUESTER_ID="agent-fw", REQUEST_ORIGIN="FORWARD_WALK", REQUEST_CONTEXT="FW_MANIFEST_NEED"))

class Authority(unittest.TestCase):
    def test_1_a_reuse_under_another_authority_is_reviewed_never_attached_and_never_consumed(self):
        for a in AUTH:
            for q in REQ:
                rig, oid, r = world(); rig.pipe.use_order_pin_policy(STRICT); alt = dict(r, **q); sk = rig.claims.order(oid)["subject_key"]; before = dict(rig.raw_store._d)
                got = OA.issue_order(rig.claims, alt, lk(), subject_key=sk, **dict(dict(source_binding_hash="SRC-BINDING-1", issued_by="MANAGER"), **a))
                self.assertEqual(got["status"], "REVIEW_REQUIRED", (a, q, got)); self.assertTrue(got["reasons"][0].startswith("ORDER_AUTHORITY_DIFFERS:"), got)
                self.assertEqual(rig.claims.order_provenance(oid), [], (a, q, "nothing attached"))
                o = rig.pipe.run(pk(oid, copy.deepcopy(alt))); self.assertFalse(o.accepted_ok, (a, q)); self.assertEqual(rig.raw_store._d, before, "no effect"); self.assertIsNone(rig.claims.claim("CLAIM:REQ-1"), "claim not consumed")
                o = rig.pipe.run(pk(oid, copy.deepcopy(r))); self.assertTrue(o.accepted_ok, (a, q, o.failures)); self.assertEqual(rig.claims.claim("CLAIM:REQ-1")["state"], "CONSUMED")      # the reverse effect: the ORIGINAL order is untouched and still usable
    def test_2_an_exact_retry_under_another_authority_is_not_answered_idempotent(self):
        rig, oid, r = world(); sk = rig.claims.order(oid)["subject_key"]
        self.assertEqual(OA.issue_order(rig.claims, r, lk(), subject_key=sk, source_binding_hash="SRC-BINDING-1", issued_by="MANAGER")["status"], "ATTACHED_EXISTING_IDEMPOTENT")
        self.assertEqual(OA.issue_order(rig.claims, r, lk(), subject_key=sk, source_binding_hash="SRC-BINDING-1", issued_by="OTHER")["status"], "REVIEW_REQUIRED")
    def test_3_legitimate_sharing_under_the_SAME_authority_still_attaches_and_the_strict_return_accepts_it(self):
        for q in REQ:
            rig, oid, r = world(); rig.pipe.use_order_pin_policy(STRICT); alt = dict(r, **q); sk = rig.claims.order(oid)["subject_key"]
            self.assertFalse(rig.pipe.run(pk(oid, copy.deepcopy(alt))).accepted_ok, "not yet associated")
            self.assertEqual(OA.issue_order(rig.claims, alt, lk(), subject_key=sk, source_binding_hash="SRC-BINDING-1", issued_by="MANAGER")["status"], "ATTACHED_AS_PROVENANCE", q)
            self.assertEqual(rig.claims.order_provenance(oid)[0]["authority"], {"issued_by": "MANAGER", "source_binding_hash": "SRC-BINDING-1", "valid_until_seq": None})
            o = rig.pipe.run(pk(oid, copy.deepcopy(alt))); self.assertTrue(o.accepted_ok, (q, o.failures))
    def test_4_an_association_written_without_or_under_another_authority_is_audit_only_at_use(self):
        """the use-time check is independent of `issue_order`: a provenance entry appended directly (a legacy entry with no authority, or one under another authority) never authorises a package"""
        for entry_auth in (None, {"issued_by": "OTHER", "source_binding_hash": "SRC-BINDING-1", "valid_until_seq": None}, {"issued_by": "MANAGER", "source_binding_hash": "SRC-BINDING-1", "valid_until_seq": 0}, {"issued_by": "MANAGER", "source_binding_hash": "SRC-BINDING-1"}):
            rig, oid, r = world(); rig.pipe.use_order_pin_policy(STRICT); alt = dict(r, REQUESTER_ID="agent-2"); intent = {k: alt[k] for k in OA.INTENT_KEYS if k in alt}; e = {"requester_id": "agent-2", "intent": intent}
            if entry_auth is not None: e["authority"] = entry_auth
            rig.claims.attach_provenance(oid, e); self.assertEqual(rig.claims.verified_order(oid).constraints["ORDER_ASSOCIATIONS"], [], entry_auth)
            self.assertFalse(rig.pipe.run(pk(oid, copy.deepcopy(alt))).accepted_ok, entry_auth); self.assertIsNone(rig.claims.claim("CLAIM:REQ-1"))
        rig, oid, r = world(); alt = dict(r, REQUESTER_ID="agent-2"); intent = {k: alt[k] for k in OA.INTENT_KEYS if k in alt}
        rig.claims.attach_provenance(oid, {"requester_id": "agent-2", "intent": intent, "authority": {"issued_by": "MANAGER", "source_binding_hash": "SRC-BINDING-1", "valid_until_seq": None}}); self.assertEqual(rig.claims.verified_order(oid).constraints["ORDER_ASSOCIATIONS"], [intent], "the converse: the exact authority is listed")
