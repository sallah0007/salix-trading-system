"""R84 items 1-2 (SIM; CODER_AUTHORED_EXECUTION): fresh effects need a current valid basis proof at EACH leg; kinds are ONE exact nonempty selection; completion needs durable per-leg receipts; authorization is bound. BASELINE (R83) behaviour is reproduced where it is a historical characterisation."""
import unittest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G
from . import test_r83_strict_route as S

RA = S.B79.RA
def code(f, *a, **k): return S.code(f, *a, **k)
class T(unittest.TestCase):
    def test_1_revoked_program_before_use_refuses_every_fresh_effect_and_pins_nothing(self):
        w, r, (d, v, h) = S.world(); sn = S.snap(w); before = S.counts(w); w.auth.mutate_program(RA, revoked=True)
        self.assertEqual(code(r.evaluate, d), "CAND_BOUND_ARTIFACT_REVOKED")
        self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn), "SIM_STRICT_FRESH_EFFECT_HELD:CAND_BOUND_ARTIFACT_REVOKED")
        self.assertEqual(S.counts(w), before); self.assertIsNone(r.ledger.get(S.KEY))
        w.auth.mutate_program(RA, revoked=False); self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn), "SIM_STRICT_FRESH_EFFECT_HELD:SIM_USE_BASIS_MOVED_HELD")          # un-revoking is a NEW rights version (ABA): the old evaluation is not revived
        r.evaluate(d); self.assertIsInstance(r.use(d, v, 0, h, snapshot=sn)["FW"], G.Binding)                                                                          # positive control: a fresh evaluation on the restored rights delivers
    def test_2_revoke_between_fw_and_ml_stops_the_new_ml_effect_and_keeps_the_fw_decision(self):
        w, r, (d, v, h) = S.world(); sn = S.snap(w); orig = r.ports["deliver"]; seen = []
        def wrap(k, *a):
            o = orig(k, *a); seen.append(k)
            if k == "FW": w.auth.mutate_program(RA, revoked=True)
            return o
        r.ports["deliver"] = wrap
        self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn), "SIM_STRICT_FRESH_EFFECT_HELD:CAND_BOUND_ARTIFACT_REVOKED"); self.assertEqual(seen, ["FW"])
        self.assertEqual(len(w.a.raws["B"]._d), 5); self.assertEqual(r.ledger.get(S.KEY)["state"], "PENDING")             # FW's committed final (5 records) is preserved; ML never ran; NOT decided
        self.assertEqual(r.ledger.op_get("op|%s|%s|FW+ML" % (S.KEY, h))["legs"]["FW"]["state"], "DONE"); self.assertEqual(r.ledger.op_get("op|%s|%s|FW+ML" % (S.KEY, h))["legs"]["ML"]["state"], "PENDING")
        self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn), "SIM_STRICT_FRESH_EFFECT_HELD:CAND_BOUND_ARTIFACT_REVOKED"); self.assertEqual(len(w.a.raws["B"]._d), 5)    # retry still refused
        w.auth.mutate_program(RA, revoked=False); r.ports["deliver"] = orig; r.evaluate(d)
        self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn), "SIM_STRICT_FRESH_EFFECT_HELD:SIM_USE_BASIS_MOVED_SINCE_OPERATION_START")      # the basis moved since the operation began: HELD, not silently continued
        r.use(d, v, 0, h, snapshot=sn, operation="OP-2"); self.assertEqual(r.status["ML"], "FRESH"); self.assertEqual(len(w.a.raws["B"]._d), 10); self.assertEqual(r.ledger.get(S.KEY)["state"], "DECIDED")       # an explicitly NEW operation on a current basis completes; FW's saved final was reused, not rewritten
    def test_3_kinds_must_be_one_exact_nonempty_selection(self):
        for bad in (iter(("FW", "ML")), (), [], ("FW", "FW"), ("FW", "XX"), "FW", {"FW", "ML"}, None, ("fw",), (b"FW",)):
            w, r, (d, v, h) = S.world(); sn = S.snap(w); before = S.counts(w); calls = []; orig = r.ports["deliver"]; r.ports["deliver"] = lambda *a: (calls.append(a[0]), orig(*a))[1]
            self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn, kinds=bad), "SIM_STRICT_KINDS_NOT_EXACT_SELECTION_HELD", repr(bad)); self.assertEqual((calls, S.counts(w), r.ledger.get(S.KEY)), ([], before, None))
        w, r, (d, v, h) = S.world(); o = r.use(d, v, 0, h, snapshot=S.snap(w), kinds=("ML",)); self.assertEqual(list(o), ["ML"]); self.assertEqual(r.ledger.get(S.KEY)["state"], "DECIDED")        # valid singleton permitted
        w, r, (d, v, h) = S.world(); o = r.use(d, v, 0, h, snapshot=S.snap(w), kinds=["ML", "FW"]); self.assertEqual(set(o), {"FW", "ML"})                                                          # both orders
    def test_4_none_or_missing_receipt_is_not_a_completion(self):
        w, r, (d, v, h) = S.world(); sn = S.snap(w); r.ports["deliver"] = lambda *a: None
        self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn), "SIM_LEG_RECEIPT_MISSING_HELD"); self.assertEqual(r.ledger.get(S.KEY)["state"], "PENDING"); self.assertEqual(len(w.a.raws["B"]._d), 0)
        w, r, (d, v, h) = S.world(); sn = S.snap(w); r.ports["receipt"] = lambda *a: False
        self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn), "SIM_LEG_DURABLE_RECEIPT_MISSING_HELD"); self.assertEqual(r.ledger.get(S.KEY)["state"], "PENDING")
        w, r, (d, v, h) = S.world(); sn = S.snap(w); r.ports["receipt"] = lambda *a: 1                                                                            # truthy but not exactly True
        self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn), "SIM_LEG_DURABLE_RECEIPT_MISSING_HELD")
    def test_5_a_bare_non_delivery_refusal_is_not_a_terminal_denial_and_a_real_stored_resolution_is(self):
        w, r, (d, v, h) = S.world(); sn = S.snap(w); orig = r.ports["deliver"]
        def nd(k, *a):
            if k == "ML": raise Refusal("x", code="NON_DELIVERY")
            return orig(k, *a)
        r.ports["deliver"] = nd                                                                                 # R85: a RAISED NON_DELIVERY with no stored resolution is HELD (R84 accepted it as terminal)
        self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn), "SIM_NON_DELIVERY_WITHOUT_STORED_RESOLUTION_HELD"); self.assertEqual(r.ledger.get(S.KEY)["state"], "PENDING"); self.assertEqual(r.ledger.op_get("op|%s|%s|FW+ML" % (S.KEY, h))["legs"]["ML"]["state"], "PENDING")
        import unittest.mock as M                                                                               # a REAL terminal receive-side denial: the owning Gateway stored the Binding, the FW receiver then refuses with NON_DELIVERY
        w, r, (d, v, h) = S.world(); sn = S.snap(w)
        with M.patch("stage_a.tracker.row_snapshot.row_snapshot_blockers", lambda s_, e_: ("SIM_BLOCKER",)):
            o = r.use(d, v, 0, h, snapshot=sn, kinds=("FW",))
        self.assertEqual((list(o), r.status["FW"]), ([], "NON_DELIVERY")); self.assertEqual(r.ledger.get(S.KEY)["state"], "DECIDED")
        leg = r.ledger.op_get("op|%s|%s|FW" % (S.KEY, h))["legs"]["FW"]; self.assertEqual((leg["state"], leg["detail"]["reason"], leg["detail"]["stored_type"]), ("NON_DELIVERY", "SIM_BLOCKER", "Binding")); self.assertEqual(len(leg["receipt"]), 64)
        self.assertEqual(list(r.use(d, v, 0, h, snapshot=sn, kinds=("FW",))), []); self.assertEqual(r.status["FW"], "NON_DELIVERY")          # replay re-reads the stored resolution and matches the saved receipt
    def test_6_partial_retry_second_caller_and_fresh_ledger_object_are_idempotent_and_finals_immutable(self):
        w, r, (d, v, h) = S.world(); sn = S.snap(w); orig = r.ports["deliver"]; boom = {"n": 0}
        def flaky(k, *a):
            if k == "ML" and boom["n"] == 0: boom["n"] = 1; raise RuntimeError("crash after FW")
            return orig(k, *a)
        r.ports["deliver"] = flaky
        with self.assertRaises(RuntimeError): r.use(d, v, 0, h, snapshot=sn)
        self.assertEqual((len(w.a.raws["B"]._d), r.ledger.get(S.KEY)["state"]), (5, "PENDING"))
        r2 = S.SR.SimStrictRoute(r.chain, S.SR.PinLedger(r.ledger._s), r.ports); r2._basis = dict(r._basis)                                                               # a second caller / fresh process object over the same durable store
        o = r2.use(d, v, 0, h, snapshot=sn); self.assertEqual((r2.status["FW"], r2.status["ML"]), ("REPLAY_CURRENT", "FRESH")); self.assertEqual((len(w.a.raws["B"]._d), r2.ledger.get(S.KEY)["state"]), (10, "DECIDED"))
        fw_before = r2.ledger.op_get("op|%s|%s|FW+ML" % (S.KEY, h))["legs"]["FW"]; self.assertEqual(code(r2.ledger.op_leg, "op|%s|%s|FW+ML" % (S.KEY, h), "FW", "PENDING"), "SIM_OPERATION_LEG_IMMUTABLE_HELD")
        r3 = S.SR.SimStrictRoute(r.chain, S.SR.PinLedger(r.ledger._s), r.ports); r3._basis = dict(r._basis); r3.use(d, v, 0, h, snapshot=sn); self.assertEqual((r3.status["FW"], r3.status["ML"]), ("REPLAY_CURRENT", "REPLAY_CURRENT")); self.assertEqual(len(w.a.raws["B"]._d), 10)
        self.assertEqual(r3.ledger.op_get("op|%s|%s|FW+ML" % (S.KEY, h))["legs"]["FW"], fw_before)
    def test_7_replay_after_revocation_is_labelled_stale_and_grants_nothing_new(self):
        w, r, (d, v, h) = S.world(); sn = S.snap(w); r.use(d, v, 0, h, snapshot=sn); w.auth.mutate_program(RA, revoked=True); n = len(w.a.raws["B"]._d)
        r.use(d, v, 0, h, snapshot=sn); self.assertEqual((r.status["FW"], r.status["ML"]), ("REPLAY_STALE", "REPLAY_STALE")); self.assertEqual(len(w.a.raws["B"]._d), n)
        self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn, operation="OP-ANOTHER"), "SIM_STRICT_FRESH_EFFECT_HELD:CAND_BOUND_ARTIFACT_REVOKED")          # a NEW operation never inherits eligibility
    def test_8_operation_id_cannot_be_reused_for_another_request(self):
        w, r, (d, v, h) = S.world(); sn = S.snap(w); r.use(d, v, 0, h, snapshot=sn, kinds=("FW",), operation="OP-1")
        self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn, kinds=("ML",), operation="OP-1"), "SIM_OPERATION_ID_REUSED_FOR_ANOTHER_REQUEST_HELD")
        for bad in ("", 5, b"x"): self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn, operation=bad), "SIM_STRICT_OPERATION_ID_MALFORMED_HELD")
    def test_9_authorization_is_bound_to_exact_id_purpose_scope_operation_and_bindings(self):
        w, r, (d, v, h) = S.world(); r.use(d, v, 0, h, snapshot=S.snap(w)); w.admit("NEW", 123.0, 5.0, 10); fresh = w.derive(20); L = r.ledger
        for bad in ("A1", "A2", "", False, None, {}): self.assertIn(code(r.derive, 20, new_view_audit=bad), ("SIM_VIEW_AUTHORIZATION_NOT_MATCHED_HELD",) if bad is not None else (None,))
        self.assertEqual(r.derive(20, new_view_audit=None).binding_hash, d.binding_hash)
        for kw in ({"purpose": ""}, {"scope": ""}, {"operation": ""}): 
            a = dict(purpose="p", scope="s", operation="o"); a.update(kw); self.assertEqual(code(L.authorize_new_view, S.KEY, fresh.binding_hash, "A1", "why", **a), "SIM_VIEW_AUTHORIZATION_FIELDS_MALFORMED")
        self.assertEqual(code(L.authorize_new_view, S.KEY, fresh.binding_hash, "", "why", purpose="p", scope="s", operation="o"), "SIM_VIEW_AUTHORIZATION_FIELDS_MALFORMED")
        L.authorize_new_view(S.KEY, fresh.binding_hash, "A1", "why", purpose="review", scope="XAUUSD|H1", operation="OP-NEW")
        self.assertEqual(code(L.authorize_new_view, S.KEY, fresh.binding_hash, "A1", "why", purpose="OTHER", scope="XAUUSD|H1", operation="OP-NEW"), "SIM_VIEW_AUTHORIZATION_AUDIT_ID_REUSED")   # reuse for another purpose refused; original preserved
        for k, val in (("audit_id", "A2"), ("purpose", "other"), ("scope", "other"), ("operation", "OP-OTHER")):
            a = dict(S.AUD); a[k] = val; self.assertEqual(code(r.derive, 20, new_view_audit=a), "SIM_VIEW_AUTHORIZATION_NOT_MATCHED_HELD", k)
        self.assertEqual(r.derive(20, new_view_audit=S.AUD).selected.bar_identity, "NEW"); self.assertEqual(r.ledger.get(S.KEY)["binding_hash"], d.binding_hash)
        self.assertEqual(code(L.authorize_new_view, S.KEY, fresh.binding_hash, "A3", "why", purpose="p", scope="s", operation="o") , None)
        self.assertEqual(code(r.derive, 20, new_view_audit=dict(S.AUD, audit_id="A3")), "SIM_VIEW_AUTHORIZATION_NOT_MATCHED_HELD")                        # another id's record never selects via this audit
if __name__ == "__main__": unittest.main()
