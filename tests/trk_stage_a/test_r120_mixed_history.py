"""R120 item 2 (S1; SIM; CODER_AUTHORED_EXECUTION; `qualified` False). FOUND on 6f45bb4f (R119 final): after a VALID association b and a later stored entry that copies b with ONE changed outer field (issuer OTHER, target_consumer opposite, constraints.SCOPE or PURPOSE_STATEMENT changed, nested intent preserved), `issue_order` returned REVIEW_REQUIRED but `verified_order` / the pipeline still CONSUMED the claim through the older matching row (the R119 view kept it usable; R119 test_3 asserted exactly that and is amended). CAUSE: the review lived only in `issue_order`; `ClaimService._with_associations` (the one view every consumer reads: build_gate, quant_intake_adapter, StrictReturn via intent_check) authorised each row on its own. REPAIR: an intent with ANY stored non-valid entry that concerns it is unusable at the one head; positive acknowledgements require the order to verify now. Epochs are cold ClaimService instances over one journal; the file-store process variant is in test_r120_process_history."""
import copy, unittest
from stage_a.composer import order_authority as OA
from tracker_component.claims import ClaimService
from .fixtures import Rig, ANCHOR
from .test_r29_intake_order import lk
from .test_r56_order_local_contract_pipeline import world, pk
from stage_a.tracker import quant_intake_adapter as QA
from .test_r118_assoc_authority import GOOD, view

def alt_of(r, who):
    return dict(r, REQUESTER_ID="agent-2") if who == "new_requester" else dict(r, TARGET_CONSUMER="MACHINE_LEARNING", REQUESTER_TYPE="MACHINE_LEARNING", REQUESTER_ID="agent-ml", REQUEST_ORIGIN="MACHINE_LEARNING", REQUEST_CONTEXT="ML_DATASET_OR_MODEL_NEED")
def issue_alt(c, alt, sk, **k): return OA.issue_order(c, alt, lk(), subject_key=sk, source_binding_hash="SRC-BINDING-1", issued_by="MANAGER", **k)
def changed(e, how):
    e = copy.deepcopy(e)
    if how == "issuer_other": e["authority"]["issued_by"] = "OTHER"
    elif how == "target_opposite": e["target_consumer"] = "MACHINE_LEARNING" if e["target_consumer"] != "MACHINE_LEARNING" else "FORWARD_WALK"
    elif how == "scope": e["constraints"] = dict(e["constraints"], SCOPE="OTHER_SCOPE")
    elif how == "purpose": e["constraints"] = dict(e["constraints"], PURPOSE_STATEMENT="OTHER_PURPOSE")
    return e
HOWS = ("issuer_other", "target_opposite", "scope", "purpose")
def stored_b(c, oid): return {k: copy.deepcopy(v) for k, v in c.order_provenance(oid)[-1].items() if k not in ("seq", "order_id")}

class Mixed(unittest.TestCase):
    def _epochs(self, who, how):
        rig, oid, r = world(); rig.pipe.use_order_pin_policy(QA.PIN_POLICY_STRICT_SIM); sk = rig.claims.order(oid)["subject_key"]; alt = alt_of(r, who)
        self.assertEqual(issue_alt(rig.claims, alt, sk, strict_ack=True)["status"], "ATTACHED_AS_PROVENANCE")      # epoch 1: valid b
        self.assertEqual(len(view(rig.claims, oid)), 1, "b is usable alone")
        c2 = ClaimService(rig.claims_journal, ANCHOR); c2.attach_provenance(oid, changed(stored_b(c2, oid), how))      # epoch 2: the copied row with one changed outer field, unguarded append
        c3 = ClaimService(rig.claims_journal, ANCHOR)      # epoch 3: cold reopen
        return rig, oid, r, alt, sk, c3
    def test_1_32_mixed_histories_are_reviewed_and_never_consumed_by_retry_then_build_or_by_a_direct_build(self):
        n = 0
        for who in ("new_requester", "opposite_side"):
            for how in HOWS:
                for path in ("retry_then_build", "direct_build"):
                    rig, oid, r, alt, sk, c3 = self._epochs(who, how); tag = (who, how, path); n0 = len(c3.order_provenance(oid)); before = dict(rig.raw_store._d)
                    if path == "retry_then_build":
                        got = issue_alt(c3, alt, sk, strict_ack=True); self.assertEqual(got["status"], "REVIEW_REQUIRED", (tag, got)); self.assertEqual(len(c3.order_provenance(oid)), n0, tag)
                    self.assertEqual(view(c3, oid), [], (tag, "no association stays usable once the intent's history is contested"))
                    o = rig.pipe.run(pk(oid, copy.deepcopy(alt))); self.assertFalse(o.accepted_ok, tag); self.assertIsNone(rig.claims.claim("CLAIM:REQ-1"), tag); self.assertEqual(rig.raw_store._d, before, (tag, "no effect"))
                    o = rig.pipe.run(pk(oid, copy.deepcopy(r))); self.assertTrue(o.accepted_ok, (tag, "the ORIGINAL intent is still usable once", o.failures)); self.assertEqual(rig.claims.claim("CLAIM:REQ-1")["state"], "CONSUMED"); n += 1
        self.assertEqual(n, 16)
    def test_2_controls_a_clean_association_and_an_unrelated_requesters_history_stay_usable_and_a_second_use_is_still_refused(self):
        for who in ("new_requester", "opposite_side"):
            rig, oid, r = world(); rig.pipe.use_order_pin_policy(QA.PIN_POLICY_STRICT_SIM); sk = rig.claims.order(oid)["subject_key"]; alt = alt_of(r, who); issue_alt(rig.claims, alt, sk, strict_ack=True)
            third = dict(r, REQUESTER_ID="agent-3"); issue_alt(rig.claims, third, sk, strict_ack=True)      # another requester's own valid association
            c2 = ClaimService(rig.claims_journal, ANCHOR); c2.attach_provenance(oid, changed(stored_b(c2, oid), "issuer_other"))      # contests ONLY the intent of agent-3 (the last stored row)
            self.assertEqual(len(view(c2, oid)), 1, (who, "b, an unrelated intent, stays usable (valid sharing preserved)"))
            o = rig.pipe.run(pk(oid, copy.deepcopy(alt))); self.assertTrue(o.accepted_ok, (who, o.failures)); self.assertEqual(rig.claims.claim("CLAIM:REQ-1")["state"], "CONSUMED")
    def test_3_a_revocation_after_the_mixed_history_still_holds_everything(self):
        rig, oid, r, alt, sk, c3 = self._epochs("new_requester", "scope"); rig.claims.revoke_order(oid, "late")
        self.assertFalse(rig.pipe.run(pk(oid, copy.deepcopy(r))).accepted_ok); self.assertFalse(rig.pipe.run(pk(oid, copy.deepcopy(alt))).accepted_ok)
    def test_4_both_append_orders_and_an_overtaking_append_between_the_retry_read_and_the_build_never_consume(self):
        for order in ("bad_then_valid", "valid_then_bad"):
            rig, oid, r = world(); rig.pipe.use_order_pin_policy(QA.PIN_POLICY_STRICT_SIM); sk = rig.claims.order(oid)["subject_key"]; alt = alt_of(r, "new_requester")
            issue_alt(rig.claims, alt, sk, strict_ack=True); good = stored_b(rig.claims, oid); bad = changed(good, "issuer_other")
            if order == "bad_then_valid":      # the bad row first, then a second valid copy of b: history for the intent is still contested
                rig.claims.attach_provenance(oid, bad); rig.claims.attach_provenance(oid, dict(good, constraints=dict(good["constraints"])))
            else: rig.claims.attach_provenance(oid, bad)
            self.assertEqual(view(rig.claims, oid), [], order); self.assertFalse(rig.pipe.run(pk(oid, copy.deepcopy(alt))).accepted_ok, order)
        rig, oid, r = world(); rig.pipe.use_order_pin_policy(QA.PIN_POLICY_STRICT_SIM); sk = rig.claims.order(oid)["subject_key"]; alt = alt_of(r, "new_requester"); issue_alt(rig.claims, alt, sk, strict_ack=True)
        pkg = pk(oid, copy.deepcopy(alt)); rig.claims.attach_provenance(oid, changed(stored_b(rig.claims, oid), "scope"))      # an append that overtakes the already-read package
        self.assertFalse(rig.pipe.run(pkg).accepted_ok); self.assertIsNone(rig.claims.claim("CLAIM:REQ-1"))

from tracker_component.order import TrustAnchor
from .test_r106_intake import side_rec
from .test_r29_intake_order import issue

class Inactive(unittest.TestCase):
    """48 retries (original / attached x revoked / expired / unanchored issuer / wrong source x warm/cold x strict/not x 3 retry kinds) against an order that no longer verifies: NONE may be acknowledged positively (R119 returned ATTACHED_EXISTING_IDEMPOTENT while build blocked)"""
    def _case(self, who, state, warm, strict, kind):
        vu = 3 if state == "expired" else None
        rig = Rig(); c = rig.claims; base = side_rec("FORWARD_WALK"); oid = issue(c, base, valid_until_seq=vu)["order_id"]
        other = side_rec("FORWARD_WALK", REQUESTER_ID="agent-2")
        if who == "attached": self.assertEqual(issue(c, other, valid_until_seq=vu, strict_ack=True)["status"], "ATTACHED_AS_PROVENANCE")
        target = base if who == "original" else other
        if kind == "contested" and who == "attached": c.attach_provenance(oid, {k: copy.deepcopy(v) for k, v in c.order_provenance(oid)[-1].items() if k not in ("seq", "order_id")})      # an identical repeat row (still a valid association)
        if state == "revoked": c.revoke_order(oid, "x"); svc = c if warm else ClaimService(rig.claims_journal, ANCHOR)
        elif state == "expired":
            for i in range(6): issue(c, side_rec("FORWARD_WALK", CANDIDATE_IDENTITY="cand-adv%d" % i), valid_until_seq=None)
            svc = c if warm else ClaimService(rig.claims_journal, ANCHOR)
        elif state == "unanchored_issuer": svc = ClaimService(rig.claims_journal, TrustAnchor(frozenset({"OTHER"}), "SRC-BINDING-1"))
        else: svc = ClaimService(rig.claims_journal, TrustAnchor(frozenset({"MANAGER"}), "SRC-OTHER"))
        with self.assertRaises(Exception): svc.verified_order(oid)      # the order is really inactive for this reader
        n0 = len(svc.order_provenance(oid)); got = issue(svc, target, valid_until_seq=vu, strict_ack=strict)
        self.assertNotIn(got["status"], ("ATTACHED_EXISTING_IDEMPOTENT", "ATTACHED_AS_PROVENANCE", "ISSUED"), (who, state, warm, strict, kind, got)); self.assertEqual(len(svc.order_provenance(oid)), n0, "no write")
    def test_5_48_inactive_retries_are_never_acknowledged_and_nothing_is_written(self):
        n = 0
        for who in ("original", "attached"):
            for state in ("revoked", "expired", "unanchored_issuer", "wrong_source"):
                for warm in (True, False):
                    for strict in (True, False):
                        for kind in ("plain", "repeat"):
                            if who == "original" and kind == "repeat": continue
                            self._case(who, state, warm, strict, kind); n += 1
        self.assertEqual(n, 48)
    def test_6_control_an_active_order_still_acknowledges_the_exact_retry(self):
        rig = Rig(); c = rig.claims; base = side_rec("FORWARD_WALK"); issue(c, base); other = side_rec("FORWARD_WALK", REQUESTER_ID="agent-2")
        self.assertEqual(issue(c, other, strict_ack=True)["status"], "ATTACHED_AS_PROVENANCE")
        for t in (base, other): self.assertEqual(issue(c, t, strict_ack=True)["status"], "ATTACHED_EXISTING_IDEMPOTENT")
    def test_7_a_revoke_landing_after_a_write_less_attach_is_not_acknowledged(self):
        rig = Rig(); c = rig.claims; base = side_rec("FORWARD_WALK"); oid = issue(c, base)["order_id"]; other = side_rec("FORWARD_WALK", REQUESTER_ID="agent-2")
        orig_read = c.order_provenance; orig_att = c.attach_provenance; st = {}
        def racing_read(o):      # the pre-read sees NO association; an identical one lands before the guarded append
            out = orig_read(o)
            if "done" not in st: st["done"] = 1; issue(ClaimService(rig.claims_journal, ANCHOR), other, strict_ack=True)
            return out
        def attach_then_revoke(o, e, **k):
            r = orig_att(o, e, **k); c.revoke_order(o, "late"); return r
        c.order_provenance = racing_read; c.attach_provenance = attach_then_revoke
        try: got = issue(c, other, strict_ack=True)
        finally: c.order_provenance = orig_read; c.attach_provenance = orig_att
        self.assertNotIn(got["status"], ("ATTACHED_EXISTING_IDEMPOTENT", "ATTACHED_AS_PROVENANCE"), got)
class Typed(unittest.TestCase):
    def test_8_association_exact_is_typed_authority_valid_until_seq_one_is_not_true_not_a_float_not_a_string(self):
        from tracker_component.claims import association_exact
        base = {"intent": {"n": 1}, "authority": {"issued_by": "x", "source_binding_hash": "s", "valid_until_seq": 1}}
        self.assertTrue(association_exact(copy.deepcopy(base), copy.deepcopy(base)))
        for other in (True, 1.0, "1"):
            ctx = copy.deepcopy(base); ctx["authority"]["valid_until_seq"] = other; self.assertFalse(association_exact(base, ctx), repr(other))
            ctx = copy.deepcopy(base); ctx["intent"]["n"] = other; self.assertFalse(association_exact(base, ctx), repr(other))
if __name__ == "__main__": unittest.main()
