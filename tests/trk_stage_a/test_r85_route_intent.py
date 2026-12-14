"""R85 items 3-4 (SIM; CODER_AUTHORED_EXECUTION): the frozen OPERATION INTENT is enforced INSIDE the Gateway final writer (before any durable decision), a real two-row delivery is correct at step 1, a wrong selector is refused with nothing durable, a cumulative state projection is bound separately from the raw formula value, and a mutation made AFTER the route's checks and just before the owning call commits nothing. The legacy (no-intent) path is characterised, not changed."""
import struct, unittest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G
from stage_a.tracker import sim_value_chain as V
from . import test_r83_strict_route as S
from .r83_world import RouteWorld

RA = S.B79.RA
code = S.code
def two(steps=(("P1", 0.0, 0.0, 8, 20), ("P2", 990.0, 3.0, 10, 21))):
    w = RouteWorld(); w.setUp(); r, rows = w.go_route(steps); return w, r, rows
def outs(w): return len(w.a.raws["B"]._d)
def bits(x): return struct.pack(">d", x)

class T(unittest.TestCase):
    def test_1_historical_miswire_is_characterised_legacy_path_writes_a_durable_final_for_a_step_the_caller_never_meant(self):
        w, r, rows = two(); d, v, h = rows[1]; sn = S.snap(w, 28)
        w.consume("B", "a", 0, which=("fw",), snapshot=sn, pending=True)                        # LEGACY direct consumer call, no intent: step 0 for a derivation of step 1
        self.assertGreater(outs(w), 0)                                                          # a durable decision exists for the WRONG step (historical, unguarded, listed)
    def test_2_real_two_row_delivery_at_step_1_is_correct_for_fw_and_ml_and_leaves_no_wrong_step_decision(self):
        for k in ("FW", "ML"):
            w, r, rows = two(); d, v, h = rows[1]; sn = S.snap(w, 28); o = r.use(d, v, 1, h, snapshot=sn, kinds=(k,), operation="o")
            e = o[k].entry if k == "FW" else o[k].bindings[0].entry
            self.assertEqual((v, e.step_index, e.published_projection_bits, r.status[k]), (993.0, 1, bits(993.0), "FRESH")); self.assertEqual(r.ledger.get("XAUUSD|H1|21|21")["state"], "DECIDED")
    def test_3_a_port_that_supplies_a_different_step_is_refused_by_the_gateway_with_nothing_durable(self):
        for k in ("FW", "ML"):
            w, r, rows = two(); d, v, h = rows[1]; sn = S.snap(w, 28); before = S.counts(w)
            r.ports["deliver"] = lambda kk, dd, vv, ss, intent, w=w: w.consume("B", "a", 0, snapshot=ss, which=(kk.lower(),), pending=True, intent=intent)[kk.lower()]       # the historical closed-over step 0
            c = code(r.use, d, v, 1, h, snapshot=sn, kinds=(k,), operation="o"); self.assertIn("SIM_INTENT_REQUEST_DIFFERS_HELD:step_index", c or "")
            self.assertEqual((outs(w), r.ledger.op_get("o")["legs"][k]["state"]), (0, "PENDING"))             # no decision record, no entry differs AFTER the fact
    def test_4_other_selectors_each_refuse_before_any_write(self):
        for _ in (0,):
            w, r, rows = two(); d, v, h = rows[1]; sn = S.snap(w, 28)
            r.ports["deliver"] = lambda kk, dd, vv, ss, intent, w=w: w.consume("B", "z", intent.step, snapshot=ss, which=(kk.lower(),), pending=True, intent=intent)[kk.lower()]
            c = code(r.use, d, v, 1, h, snapshot=sn, kinds=("FW",), operation="o"); self.assertIn("SIM_INTENT_REQUEST_DIFFERS_HELD:", c or ""); self.assertEqual(outs(w), 0)
    def test_5_equal_value_wrong_identity_is_not_mistaken_for_the_right_row(self):
        w, r, rows = two((("P1", 0.0, 0.0, 8, 20), ("P2", -3.0, 3.0, 10, 21))); d, v, h = rows[1]; sn = S.snap(w, 28); self.assertEqual(v, 0.0)
        r.ports["deliver"] = lambda kk, dd, vv, ss, intent, w=w: w.consume("B", "a", 0, snapshot=ss, which=(kk.lower(),), pending=True, intent=intent)[kk.lower()]
        self.assertIn("SIM_INTENT_REQUEST_DIFFERS_HELD:step_index", code(r.use, d, v, 1, h, snapshot=sn, kinds=("FW",), operation="o") or ""); self.assertEqual(outs(w), 0)
        w, r, rows = two((("P1", 0.0, 0.0, 8, 20), ("P2", -3.0, 3.0, 10, 21))); d, v, h = rows[1]; o = r.use(d, v, 1, h, snapshot=S.snap(w, 28), kinds=("FW",), operation="o"); self.assertEqual(o["FW"].entry.step_index, 1)
    def test_6_cumulative_state_projection_differs_from_the_raw_formula_value_and_is_bound_not_forced_equal(self):
        w, r, rows = two((("P1", 110.0, 3.0, 8, 20), ("P2", 990.0, 3.0, 10, 21))); d, v, h = rows[1]; sn = S.snap(w, 28); self.assertEqual(v, 993.0)
        o = r.use(d, v, 1, h, snapshot=sn, kinds=("FW",), operation="o"); e = o["FW"].entry
        self.assertEqual((e.published_projection_bits, e.step_index), (bits(1106.0), 1)); self.assertNotEqual(e.published_projection_bits, bits(v))          # the AUTHORIZED output (cumulative acc 113+993) is delivered; the formula value is 993
    def test_6b_legacy_equality_default_without_the_projection_port_still_refuses_and_a_tampered_registration_refuses(self):
        w, r, rows = two((("P1", 110.0, 3.0, 8, 20), ("P2", 990.0, 3.0, 10, 21)))
        w2, r2, rows2 = two((("P1", 110.0, 3.0, 8, 20), ("P2", 990.0, 3.0, 10, 21))); d, v, h = rows2[1]; r2.ports.pop("row_projection"); r2._proj.clear()
        self.assertIn("SIM_DELIVERED_PROJECTION_DIFFERS_FROM_DERIVED_VALUE", code(r2.use, d, v, 1, h, snapshot=S.snap(w2, 28), kinds=("FW",), operation="o") or ""); self.assertEqual(outs(w2), 0)
        d, v, h = rows[1]; r._proj[h] = (1, bits(993.0))
        self.assertIn("SIM_DELIVERED_PROJECTION_DIFFERS_FROM_DERIVED_VALUE", code(r.use, d, v, 1, h, snapshot=S.snap(w, 28), kinds=("FW",), operation="o") or ""); self.assertEqual(outs(w), 0)
    def test_7_mutation_after_the_route_checks_and_just_before_the_owning_call_commits_nothing(self):
        for what in ("program", "rights"):
            for k in ("FW", "ML"):
                w, r, rows = two(); d, v, h = rows[1]; sn = S.snap(w, 28); orig = r.ports["deliver"]
                def wrap(kk, dd, vv, ss, intent, w=w, orig=orig, what=what):
                    if what == "program": w.auth.mutate_program(RA, revoked=True)
                    else: w.rights = lambda key, f, av, asof: V.RightsEvidence("ALLOWED", 0, "rights-syn-2", None, 2)
                    return orig(kk, dd, vv, ss, intent)
                r.ports["deliver"] = wrap
                c = code(r.use, d, v, 1, h, snapshot=sn, kinds=(k,), operation="o"); self.assertIsNotNone(c, (what, k))
                self.assertEqual((outs(w), r.ledger.op_get("o")["legs"][k]["state"]), (0, "PENDING"), (what, k, c))        # R84 baseline: FW committed five records before the hold; now NOTHING is durable
    def _mutating_gateway_step(self, name, k):
        w, r, rows = two(); d, v, h = rows[1]; sn = S.snap(w, 28); g = w.o["B"][1].gateway; orig = getattr(g, name); fired = []
        def hook(*a, **kw):
            if not fired: fired.append(1); w.auth.mutate_program(RA, revoked=True)
            return orig(*a, **kw)
        setattr(g, name, hook); c = code(r.use, d, v, 1, h, snapshot=sn, kinds=(k,), operation="o"); return w, r, c, fired
    def test_7b_mutation_inside_the_gateway_before_its_first_durable_write_leaves_no_admission_or_pin(self):
        for k in ("FW", "ML"):
            w, r, c, fired = self._mutating_gateway_step("_check_request_authority", k); self.assertEqual(fired, [1]); self.assertIn("CAND_BOUND_ARTIFACT_REVOKED", c or "")
            self.assertEqual(outs(w), 0, k)                                                       # the live fence at evaluate start runs BEFORE the admission write
    def test_7c_mutation_after_the_admission_and_before_the_commit_leaves_no_FINAL_decision(self):
        for k in ("FW", "ML"):
            w, r, c, fired = self._mutating_gateway_step("_select_policy", k); self.assertEqual(fired, [1]); self.assertIn("CAND_BOUND_ARTIFACT_REVOKED", c or "")
            self.assertEqual(len(list(w.o["B"][1].gateway.final_store.outcomes())), 0, k)        # an admission/pin may exist (pre-decision); NO final outcome exists; the op leg is not DONE
            self.assertEqual(r.ledger.op_get("o")["legs"][k]["state"], "PENDING")
    def test_7d_a_writer_that_decides_a_different_row_is_refused_before_the_final_commit(self):
        import dataclasses as dc
        for field, val in (("step_index", 0), ("canonical_transition_ref", None)):
            w, r, rows = two(); d, v, h = rows[1]; sn = S.snap(w, 28); g = w.o["B"][1].gateway; orig = g._compute
            def bad(*a, **kw):
                res = orig(*a, **kw)
                if isinstance(res, G.Binding): res = dc.replace(res, entry=dc.replace(res.entry, **{field: val}))
                return res
            g._compute = bad; c = code(r.use, d, v, 1, h, snapshot=sn, kinds=("FW",), operation="o")
            self.assertIn("SIM_INTENT_OUTCOME_DIFFERS_HELD:" + field, c or "", field); self.assertEqual(len(list(g.final_store.outcomes())), 0)
    def test_8_row_committed_for_another_derivation_cannot_be_accepted_or_published_after_a_proof_for_d(self):
        w = RouteWorld(); w.setUp(); r = w.make("B"); w.admit("P1", 0.0, 0.0, 8); w.admit("P4", 1.0, 1.0, 5, "H4"); d1 = r.derive(20); v1, _ = r.evaluate(d1); h1 = r.record(0, d1, v1)
        w.admit("P2", 990.0, 3.0, 10); w.admit("P4", 1.0, 1.0, 5, "H4"); d2 = r.derive(21); v2, _ = r.evaluate(d2)
        self.assertEqual(code(r.accept, d2, v2, h1), "SIM_ROW_NOT_RECORDED_FOR_THIS_DERIVATION_HELD"); self.assertEqual(code(r.publish, d2, v2, h1), "SIM_ROW_NOT_RECORDED_FOR_THIS_DERIVATION_HELD")
if __name__ == "__main__": unittest.main()
