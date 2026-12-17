"""R106 S2 P6 (initial and final receiver; SIM; CODER_AUTHORED_EXECUTION; `qualified` False): the ACTUAL returned FW/ML object is bound to an independent expectation before DONE or any dependent issue.
FOUND on R105 `c9bd5764` (Manager envelope73): after `ML.build_row`, replacing row_id, generation_binding_ref, row_eligibility_reason or absence_applied=(None,) still ended in six DONE with identical bytes: `SimStrictRoute.use` checked only the binding multiplicity and the stored FINAL, never the row's own typed fields.
R106 (opt-in route ports): `expected_delivery(kind, d, step) -> {attr: value, 'bindings_encoded': (...)}` from something other than the producer; `require_expected_delivery=True` HOLDS when none is supplied. The expectation here is taken from a SEPARATE clean world (SIM fixture; NOT an appointed oracle).
LIMIT (named): `sim_ml_standalone` / `sim_ml_composition` `_row_digest` read `self.entry`, so their combined receipt bytes do not cover row_id/generation/eligibility/absences; the binding is made at the route, where the object is returned, not in those digests."""
import dataclasses, unittest
from stage_a.gateway import contracts as G
from . import test_r83_strict_route as S
DF = S.SR.DF
def expectation():
    w, r, (d, v, h) = S.world(); o = r.use(d, v, 0, h, snapshot=S.snap(w)); ml = o["ML"]
    return {"FW": {"bindings_encoded": (DF.encode(o["FW"]),)}, "ML": {"row_id": ml.row_id, "generation_binding_ref": ml.generation_binding_ref, "row_eligibility_reason": ml.row_eligibility_reason, "row_exclusion_reason": ml.row_exclusion_reason, "absence_applied": ml.absence_applied, "bindings_encoded": tuple(DF.encode(b) for b in ml.bindings)}}
EXP = expectation()
def armed(**extra):
    w, r, (d, v, h) = S.world(); r.ports["expected_delivery"] = lambda k, dd, step: EXP[k]; r.ports.update(extra); return w, r, (d, v, h)
def swap(r, **changes):
    orig = r.ports["deliver"]
    def deliver(k, *a):
        o = orig(k, *a)
        return dataclasses.replace(o, **changes) if k == "ML" else o
    r.ports["deliver"] = deliver
class Receiver(unittest.TestCase):
    def test_1_clean_delivery_still_completes_and_matches_the_expectation(self):
        w, r, (d, v, h) = armed(); o = r.use(d, v, 0, h, snapshot=S.snap(w)); self.assertEqual((r.status["FW"], r.status["ML"]), ("FRESH", "FRESH")); self.assertEqual(r.ledger.get(S.KEY)["state"], "DECIDED")
    def test_2_manager_repro_each_substituted_ml_field_is_refused_and_nothing_completes(self):
        for field, val in (("row_id", "OTHER-ROW"), ("generation_binding_ref", "OTHER-GEN"), ("row_eligibility_reason", ("X", "Y")), ("absence_applied", (None,))):
            w, r, (d, v, h) = armed(); swap(r, **{field: val}); before = S.counts(w)
            self.assertEqual(S.code(r.use, d, v, 0, h, snapshot=S.snap(w)), "SIM_DELIVERED_OBJECT_DIFFERS_FROM_EXPECTED_HELD:" + field, field)
            self.assertNotEqual(r.ledger.get(S.KEY)["state"], "DECIDED", field); leg = r.ledger.op_get("op|%s|%s|FW+ML" % (S.KEY, h))["legs"]["ML"]; self.assertNotEqual(leg["state"], "DONE", field)
    def test_3_a_foreign_binding_substituted_into_the_row_is_refused_including_after_validation(self):
        w0, r0, (d0, v0, h0) = S.world(110.25, 3.0); foreign = r0.use(d0, v0, 0, h0, snapshot=S.snap(w0))["ML"].bindings      # a validly built row of ANOTHER value (1106.25-class), same shape
        for name, b, want in (("foreign", foreign, "SIM_DELIVERED_OBJECT_DIFFERS_FROM_EXPECTED_HELD:bindings"), ("empty", (), "SIM_LEG_RECEIPT_MISSING_HELD")):      # R107 (dated open edit): the EXACT intended refusal, not a prefix a crash could satisfy; the empty row is held earlier, by the leg receipt guard
            w, r, (d, v, h) = armed(); swap(r, bindings=b); self.assertEqual(S.code(r.use, d, v, 0, h, snapshot=S.snap(w)), want, name); self.assertNotEqual(r.ledger.get(S.KEY)["state"], "DECIDED", name)
    def test_4_without_an_expectation_the_legacy_path_is_unchanged_and_the_strict_option_holds(self):
        w, r, (d, v, h) = S.world(); swap(r, row_id="OTHER-ROW"); self.assertTrue(r.use(d, v, 0, h, snapshot=S.snap(w)), "legacy: a substituted row id still completes (named gap, not a pass)")
        w, r, (d, v, h) = S.world(); r.ports["require_expected_delivery"] = True; self.assertEqual(S.code(r.use, d, v, 0, h, snapshot=S.snap(w)), "SIM_DELIVERED_OBJECT_DIFFERS_FROM_EXPECTED_HELD:EXPECTATION_NOT_SUPPLIED")
    def test_5_a_wrong_or_missing_expectation_holds_never_passes(self):
        P = "SIM_DELIVERED_OBJECT_DIFFERS_FROM_EXPECTED_HELD:"      # R107 (dated open edit): EXACT codes (the prefix form passed on a crash or on any suffix)
        for bad, want in ((lambda k, d, s: None, P + "EXPECTATION_MISSING"), (lambda k, d, s: {}, P + "EXPECTATION_MISSING"), (lambda k, d, s: {"row_id": "x"} if k == "ML" else {"bindings_encoded": ()}, P + "bindings")):
            w, r, (d, v, h) = S.world(); r.ports["expected_delivery"] = bad; self.assertEqual(S.code(r.use, d, v, 0, h, snapshot=S.snap(w)), want)
if __name__ == "__main__": unittest.main()
