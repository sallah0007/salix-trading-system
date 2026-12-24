"""R106 S2 P1 (TR-02,05-07,11 D1 D6 D8 D12'; SIM; CODER_AUTHORED_EXECUTION; `qualified` False): incoming FW / ML request intent is protected BEFORE construction or reuse, and the Composer return is bound to the exact original or an authorised association.
FOUND on R105 `c9bd5764` (Manager repros request73 / race73 / composer73): (1) a second issue of the same candidate with the same requester and target but a changed PURPOSE_STATEMENT, REQUEST_CONTEXT or REQUESTED_AT was ATTACHED_EXISTING_IDEMPOTENT and lost (4/4, also after a ClaimService reopen) because the comparison was requester + target only; (2) two ClaimService instances on one journal both attached the same association (seq 2 and 3, 40/40) and a revoke landing between the read and the append still attached (40/40); (3) altered packages (one requester, purpose, context, target, time or REQUEST_CLASS change) reached CANONICAL_ACCEPTANCE and consumed the claim.
R106: `issue_order` compares the whole declared intent; `attach_provenance` re-checks the order is ACTIVE and decides the exact retry INSIDE the append decision at that head; `verified_order` / `verified_open_order` expose the attached intents as a detached `ORDER_ASSOCIATIONS` view; under the strict SIM pins the admission (`_check_order_local_contract`) and the build gate require the exact original intent or an exact association. Default (non-strict) behaviour is unchanged."""
import copy, threading, unittest
from stage_a.composer import order_authority as OA
from stage_a.composer.build_gate import accept_build_start as abs_
from stage_a.tracker import quant_intake_adapter as QA
from tracker_component.claims import ClaimService, Refusal as ClaimRefusal
from .fixtures import ANCHOR
from .test_r29_intake_order import rec, lk, issue, br
from .test_r56_order_local_contract_pipeline import world, pk
STRICT = QA.PIN_POLICY_STRICT_SIM
def side_rec(side, **k):
    ctx = "FW_MANIFEST_NEED" if side == "FORWARD_WALK" else "ML_DATASET_OR_MODEL_NEED"
    return rec(**dict(dict(REQUESTER_TYPE=side, REQUESTER_ID="agent-" + side, REQUEST_ORIGIN=side, TARGET_CONSUMER=side, REQUEST_CONTEXT=ctx), **k))
class Request(unittest.TestCase):
    def test_1_exact_retry_is_idempotent_and_each_changed_intent_part_is_a_recorded_association_for_fw_and_ml(self):
        for side in ("FORWARD_WALK", "MACHINE_LEARNING"):
            for change in (dict(PURPOSE_STATEMENT="new purpose"), dict(REQUEST_CONTEXT="DIAGNOSTIC_GAP"), dict(REQUESTED_AT=9)):
                from .fixtures import Rig
                rig = Rig(); c = rig.claims; r0 = side_rec(side); first = issue(c, r0); self.assertEqual(first["status"], "ISSUED", (side, first))
                self.assertEqual(issue(c, side_rec(side))["status"], "ATTACHED_EXISTING_IDEMPOTENT", "exact retry")
                got = issue(c, side_rec(side, **change)); self.assertEqual(got["status"], "ATTACHED_AS_PROVENANCE", (side, change, got))
                self.assertEqual(issue(c, side_rec(side, **change))["status"], "ATTACHED_EXISTING_IDEMPOTENT", "the exact retry of the changed intent")
                c2 = ClaimService(rig.claims_journal, ANCHOR); self.assertEqual(issue(c2, side_rec(side))["status"], "ATTACHED_EXISTING_IDEMPOTENT", "after a reopen"); self.assertEqual(issue(c2, side_rec(side, **change))["status"], "ATTACHED_EXISTING_IDEMPOTENT")
                self.assertEqual(len(c2.order_provenance(first["order_id"])), 1, "one effective association per exact request")
    def test_2_distinct_requester_and_second_consumer_associations_are_preserved(self):
        from .fixtures import Rig
        rig = Rig(); c = rig.claims; oid = issue(c, side_rec("FORWARD_WALK"))["order_id"]
        self.assertEqual(issue(c, side_rec("FORWARD_WALK", REQUESTER_ID="agent-2"))["status"], "ATTACHED_AS_PROVENANCE"); self.assertEqual(issue(c, side_rec("MACHINE_LEARNING"))["status"], "ATTACHED_AS_PROVENANCE")
        self.assertEqual(len(c.order_provenance(oid)), 2)
class Race(unittest.TestCase):
    def _two(self):
        from .fixtures import Rig
        rig = Rig(); oid = issue(rig.claims, side_rec("FORWARD_WALK"))["order_id"]; a = ClaimService(rig.claims_journal, ANCHOR); b = ClaimService(rig.claims_journal, ANCHOR); return rig, oid, a, b
    def test_3_two_instances_racing_the_same_association_write_exactly_one(self):
        for _ in range(10):
            rig, oid, a, b = self._two(); bar = threading.Barrier(2, timeout=30)
            for s in (a, b):
                real = s.order_provenance
                def hook(o, real=real): r = real(o); bar.wait(); return r      # immediately after each order_provenance read, before the append
                s.order_provenance = hook
            out = {}; r2 = side_rec("FORWARD_WALK", REQUESTER_ID="agent-2")
            ts = [threading.Thread(target=lambda s=s, n=n: out.__setitem__(n, issue(s, r2)["status"])) for n, s in (("a", a), ("b", b))]
            [t.start() for t in ts]; [t.join(60) for t in ts]
            self.assertEqual(sorted(out.values()), ["ATTACHED_AS_PROVENANCE", "ATTACHED_EXISTING_IDEMPOTENT"], out); self.assertEqual(len(ClaimService(rig.claims_journal, ANCHOR).order_provenance(oid)), 1)
    def test_4_a_revoke_between_the_read_and_the_append_attaches_nothing(self):
        for _ in range(10):
            rig, oid, a, b = self._two(); real = a.order_provenance
            def hook(o): r = real(o); b.revoke_order(oid, "revoked between read and append"); return r
            a.order_provenance = hook
            with self.assertRaises(ClaimRefusal) as cm: issue(a, side_rec("FORWARD_WALK", REQUESTER_ID="agent-2"))
            self.assertEqual(cm.exception.code, "ORDER_REVOKED"); self.assertEqual(ClaimService(rig.claims_journal, ANCHOR).order_provenance(oid), [])
class Return(unittest.TestCase):
    def test_5_strict_refuses_every_altered_package_before_any_effect_and_accepts_the_original_and_an_authorised_association(self):
        for change in (dict(REQUESTER_ID="other"), dict(PURPOSE_STATEMENT="changed"), dict(REQUEST_CONTEXT="DIAGNOSTIC_GAP"), dict(TARGET_CONSUMER="MACHINE_LEARNING"), dict(REQUESTED_AT=99), dict(REQUEST_CLASS="STREAM_B_EXPLORATION_REQUEST")):
            rig, oid, r = world(); rig.pipe.use_order_pin_policy(STRICT); before = dict(rig.raw_store._d); o = rig.pipe.run(pk(oid, dict(r, **change)))
            self.assertFalse(o.accepted_ok, change); self.assertTrue(any(c in ("ORDER_INTENT_NOT_THE_ORIGINAL_OR_AN_AUTHORISED_ASSOCIATION", "ORDER_PINNED_FIELD_DIFFERS:REQUEST_CLASS") for d, c in o.failures), (change, o.failures))
            self.assertEqual(rig.raw_store._d, before, "no effect"); self.assertIsNone(rig.claims.claim("CLAIM:REQ-1"), "claim not consumed")
            o = rig.pipe.run(pk(oid, copy.deepcopy(r))); self.assertTrue(o.accepted_ok, o.failures)
        rig, oid, r = world(); rig.pipe.use_order_pin_policy(STRICT); alt = dict(r, REQUESTER_ID="agent-2", PURPOSE_STATEMENT="second purpose")
        self.assertFalse(rig.pipe.run(pk(oid, copy.deepcopy(alt))).accepted_ok, "not yet associated")
        self.assertEqual(OA.issue_order(rig.claims, alt, lk(), subject_key=rig.claims.order(oid)["subject_key"], source_binding_hash="SRC-BINDING-1", issued_by="MANAGER")["status"], "ATTACHED_AS_PROVENANCE")
        o = rig.pipe.run(pk(oid, copy.deepcopy(alt))); self.assertTrue(o.accepted_ok, o.failures); self.assertEqual(rig.claims.claim("CLAIM:REQ-1")["state"], "CONSUMED")
    def test_6_default_behaviour_is_unchanged_and_a_revoked_association_does_not_authorise(self):
        rig, oid, r = world(); o = rig.pipe.run(pk(oid, dict(r, PURPOSE_STATEMENT="changed"))); self.assertTrue(o.accepted_ok, "legacy default: documented unchanged (the reproduced behaviour)")
        rig, oid, r = world(); rig.pipe.use_order_pin_policy(STRICT); alt = dict(r, REQUESTER_ID="agent-2")
        OA.issue_order(rig.claims, alt, lk(), subject_key=rig.claims.order(oid)["subject_key"], source_binding_hash="SRC-BINDING-1", issued_by="MANAGER"); rig.claims.revoke_order(oid, "r")
        self.assertFalse(rig.pipe.run(pk(oid, copy.deepcopy(alt))).accepted_ok)
    def test_7_build_gate_strict_binds_a_stated_intent(self):
        rig, oid, r = world(); good = dict(br(REQUEST_SCHEMA_VERSION="1"), **{k: r[k] for k in OA.INTENT_KEYS if k in r})
        self.assertIsNotNone(abs_(rig.claims, oid, dict(good), pin_policy=STRICT))
        with self.assertRaises(Exception) as cm: abs_(rig.claims, oid, dict(good, PURPOSE_STATEMENT="changed"), pin_policy=STRICT)
        self.assertEqual(getattr(cm.exception, "code", None), "COMPOSER_BUILD_DIFFERS_FROM_ORDER")
if __name__ == "__main__": unittest.main()
