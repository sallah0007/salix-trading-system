"""R85 items 5-6 (SIM; CODER_AUTHORED_EXECUTION): a leg is complete only with the owning store's own stored outcome (complete immutable receipt identity), a terminal denial needs the stored resolution and its exact reason, ML multiplicity is exact, replay re-reads the stored outcome read-only and never mints, and a different/absent stored outcome holds."""
import dataclasses as dc, json, types, unittest
import unittest.mock as M
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G
from stage_a.tracker import sim_value_chain as V
from . import test_r83_strict_route as S

code = S.code
def done(x=110.0, y=3.0, op="o", kinds=("FW", "ML")):
    w, r, (d, v, h) = S.world(x, y); sn = S.snap(w); o = r.use(d, v, 0, h, snapshot=sn, operation=op, kinds=kinds); return w, r, d, v, h, sn, o

class T(unittest.TestCase):
    def test_1_bare_non_delivery_and_a_made_up_reason_over_a_real_binding_are_held_not_terminal(self):
        for k in ("FW", "ML"):
            w, r, (d, v, h) = S.world(); sn = S.snap(w); r.ports["deliver"] = lambda *a: (_ for _ in ()).throw(Refusal("no stored outcome", code="NON_DELIVERY"))
            self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn, kinds=(k,), operation="o"), "SIM_NON_DELIVERY_WITHOUT_STORED_RESOLUTION_HELD"); self.assertEqual(r.ledger.get(S.KEY)["state"], "PENDING"); self.assertEqual(r.ledger.op_get("o")["legs"][k]["state"], "PENDING")
        w, r, (d, v, h) = S.world(); sn = S.snap(w); orig = r.ports["deliver"]
        def liar(k, *a):
            orig(k, *a); raise Refusal("made up", code="NON_DELIVERY")                                    # the Gateway really stored a Binding; the receiver never refused it
        r.ports["deliver"] = liar
        self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn, kinds=("FW",), operation="o"), "SIM_NON_DELIVERY_RESOLUTION_DIFFERS_HELD:reason"); self.assertEqual(r.ledger.get(S.KEY)["state"], "PENDING")
    def test_2_ml_multiplicity_is_exact_a_second_binding_with_a_changed_step_is_refused(self):
        w, r, (d, v, h) = S.world(); sn = S.snap(w); orig = r.ports["deliver"]
        def two(k, *a):
            o = orig(k, *a)
            if k != "ML": return o
            b = o.bindings[0]; b2 = dc.replace(b, entry=dc.replace(b.entry, step_index=444)); return dc.replace(o, bindings=tuple(o.bindings) + (b2,))
        r.ports["deliver"] = two; c = code(r.use, d, v, 0, h, snapshot=sn, kinds=("ML",), operation="o"); self.assertEqual(c, "SIM_LEG_RECEIPT_MISSING_HELD"); self.assertEqual(r.ledger.get(S.KEY)["state"], "PENDING")
        w, r, (d, v, h) = S.world(); sn = S.snap(w); orig = r.ports["deliver"]; r.ports["deliver"] = lambda k, *a: dc.replace(orig(k, *a), bindings=())
        self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn, kinds=("ML",), operation="o"), "SIM_LEG_RECEIPT_MISSING_HELD")
    def test_3_a_partial_or_foreign_entry_object_is_not_a_delivered_entry_even_with_a_matching_transition_ref(self):
        w, r, (d, v, h) = S.world(); pub = r.ports["published"](h)[0]
        for e in (types.SimpleNamespace(canonical_transition_ref=pub.canonical_transition_ref), None, object()):
            self.assertTrue(V.delivered_entry_problems(e, pub), repr(e))
    def test_3b_a_lookalike_with_every_field_and_a_returned_object_that_is_not_the_stored_final_are_both_refused(self):
        w, r, (d, v, h) = S.world(); pub = r.ports["published"](h)[0]
        look = types.SimpleNamespace(**{f: getattr(pub, f) for f in V._PUB_FIELDS}); self.assertEqual(V.delivered_entry_problems(look, pub), ("SIM_DELIVERED_ENTRY_NOT_THE_DELIVERED_ENTRY_TYPE",))
        sn = S.snap(w); orig = r.ports["deliver"]; r.ports["deliver"] = lambda k, *a: dc.replace(orig(k, *a), request_id="not-the-stored-request")          # same entry, different decision object
        self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn, kinds=("FW",), operation="o"), "SIM_LEG_STORED_OUTCOME_DIFFERS_HELD"); self.assertEqual(r.ledger.get(S.KEY)["state"], "PENDING")
    def test_4_replay_with_another_worlds_outcomes_a_missing_store_or_a_failing_store_holds_and_exposes_nothing(self):
        w, r, d, v, h, sn, o = done(); w2, r2, d2, v2, h2, sn2, o2 = done(990.0, 3.0)
        r.ports["stored_outcome"] = r2.ports["stored_outcome"]                                              # the Manager probe: another world's real 993 outcomes
        self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn, operation="o"), "SIM_REPLAY_RECEIPT_MISSING_OR_DIFFERENT_HELD")
        r.ports["stored_outcome"] = lambda k: None; self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn, operation="o"), "SIM_REPLAY_RECEIPT_MISSING_OR_DIFFERENT_HELD")
        del r.ports["stored_outcome"]; self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn, operation="o"), "SIM_ROUTE_PORT_MISSING_HELD")
        def boom(k): raise RuntimeError("store interrupted")
        r.ports["stored_outcome"] = boom; self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn, operation="o"), "SIM_STORED_OUTCOME_READ_FAILED_HELD"); self.assertEqual(r.status, {})
    def test_5_a_replay_port_can_no_longer_supply_the_replayed_outcome(self):
        w, r, d, v, h, sn, o = done(); r.ports["replay"] = lambda k, *a: (_ for _ in ()).throw(AssertionError("replay port must not be used")); r.ports.pop("replay")
        o2 = r.use(d, v, 0, h, snapshot=sn, operation="o"); self.assertEqual(set(o2), {"FW", "ML"}); self.assertEqual((r.status["FW"], r.status["ML"]), ("REPLAY_CURRENT", "REPLAY_CURRENT")); self.assertEqual(o2["FW"], o["FW"])
    def test_6_same_bits_different_transition_or_row_does_not_match_the_saved_receipt(self):
        w, r, d, v, h, sn, o = done(0.0, 0.0); w2, r2, d2, v2, h2, sn2, o2 = done(-3.0, 3.0)                  # both value 0.0, different rows/transitions
        self.assertEqual(v, v2); r.ports["stored_outcome"] = r2.ports["stored_outcome"]
        self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn, operation="o"), "SIM_REPLAY_RECEIPT_MISSING_OR_DIFFERENT_HELD")
    def test_7_a_new_operation_reusing_an_old_final_is_labelled_a_replay_and_writes_nothing_new(self):
        w, r, d, v, h, sn, o = done(); before = S.counts(w)
        o2 = r.use(d, v, 0, h, snapshot=sn, operation="OP-2"); self.assertEqual(S.counts(w), before); self.assertEqual((r.status["FW"], r.status["ML"]), ("REPLAY_CURRENT", "REPLAY_CURRENT")); self.assertTrue(r.ledger.op_get("OP-2")["complete"])
    def test_8_crash_between_final_and_receipt_leaves_the_leg_pending_and_the_retry_is_a_replay_of_the_one_final(self):
        w, r, (d, v, h) = S.world(); sn = S.snap(w); first = {"n": 0}; rp = r.ports["receipt"]
        def flaky(*a):
            if first["n"] == 0: first["n"] = 1; raise RuntimeError("crash after final")
            return rp(*a)
        r.ports["receipt"] = flaky
        with self.assertRaises(RuntimeError): r.use(d, v, 0, h, snapshot=sn, kinds=("FW",), operation="o")
        n = S.counts(w)[0]; self.assertGreater(n, 0); self.assertEqual(r.ledger.op_get("o")["legs"]["FW"]["state"], "PENDING"); self.assertEqual(r.status, {})
        r.use(d, v, 0, h, snapshot=sn, kinds=("FW",), operation="o"); self.assertEqual((S.counts(w)[0], r.status["FW"], r.ledger.get(S.KEY)["state"]), (n, "REPLAY_CURRENT", "DECIDED"))
    def test_9_a_malformed_operation_ledger_is_never_a_completion(self):
        w, r, d, v, h, sn, o = done(); k = r.ledger._ok("o"); rec = json.loads(r.ledger._s.get(k)[0])
        def put(rec2): r.ledger._s.put_if_match(k, json.dumps(rec2, sort_keys=True, separators=(",", ":")).encode("ascii"), r.ledger._s.get(k)[1])
        bad = json.loads(json.dumps(rec)); bad["legs"]["ML"] = {"state": "PENDING", "receipt": ""}; put(bad)                                  # complete=True but a PENDING leg
        self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn, operation="o"), "SIM_OPERATION_RECORD_MALFORMED_HELD")
        bad = json.loads(json.dumps(rec)); bad["legs"]["FW"]["receipt"] = ""; put(bad); self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn, operation="o"), "SIM_OPERATION_RECORD_MALFORMED_HELD")
        bad = json.loads(json.dumps(rec)); bad["legs"]["FW"] = {"state": "NON_DELIVERY", "receipt": "x"}; put(bad); self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn, operation="o"), "SIM_OPERATION_RECORD_MALFORMED_HELD")
    def test_10_status_is_per_invocation_and_a_tampered_saved_receipt_holds(self):
        w, r, d, v, h, sn, o = done(); r.use(d, v, 0, h, snapshot=sn, operation="o"); self.assertEqual(r.status["FW"], "REPLAY_CURRENT")
        self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn, operation="o", kinds=("XX",)), "SIM_STRICT_KINDS_NOT_EXACT_SELECTION_HELD"); self.assertEqual(r.status, {})
        k = r.ledger._ok("o"); rec = json.loads(r.ledger._s.get(k)[0]); rec["legs"]["FW"]["receipt"] = "0" * 64; r.ledger._s.put_if_match(k, json.dumps(rec, sort_keys=True, separators=(",", ":")).encode("ascii"), r.ledger._s.get(k)[1])
        self.assertEqual(code(r.use, d, v, 0, h, snapshot=sn, operation="o"), "SIM_REPLAY_RECEIPT_MISSING_OR_DIFFERENT_HELD")
if __name__ == "__main__": unittest.main()
