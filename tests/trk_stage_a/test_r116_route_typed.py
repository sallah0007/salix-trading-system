"""R116 item 10 (route level; SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False). FOUND on R115 (reproduced on 8459f76b): `SimStrictRoute._delivery_problems` compared the actual delivered object with the independent expectation by Python `==`, so an expectation of `step_index=True` for an actual 0 / 1, or `available_asof=21.0` for 21, passed as the SAME delivery and consumed COMPLETE_VERIFIED. FIX: typed recursive equality on both sides. WHY the R106/R114 tests missed it: every expectation was taken from a clean world built by the same code, so expected and actual always had identical types; no test supplied a loosely-equal value of another type."""
import copy, dataclasses, unittest
from stage_a.gateway import contracts as G
from . import test_r83_strict_route as S
from .test_r106_receiver import EXP, armed, swap
DF = S.SR.DF
HELD = "SIM_DELIVERED_OBJECT_DIFFERS_FROM_EXPECTED_HELD:"
def edit(enc, field, val):
    e = copy.deepcopy(enc); e["f"]["entry"]["f"][field] = val; return e
def run(exp_mut=None, act_mut=None, strict=False):
    w, r, (d, v, h) = armed()
    if strict: r.ports["require_expected_delivery"] = True
    if exp_mut: r.ports["expected_delivery"] = lambda k, dd, step, m=exp_mut: m(copy.deepcopy(EXP[k]), k)
    if act_mut: orig = r.ports["deliver"]; r.ports["deliver"] = lambda k, *a: act_mut(orig(k, *a), k)
    return S.code(r.use, d, v, 0, h, snapshot=S.snap(w)), r
class Typed(unittest.TestCase):
    def test_1_a_clean_expectation_completes_and_a_loosely_equal_expected_value_of_another_type_is_held(self):
        c, r = run(); self.assertIsNone(c); self.assertEqual(r.ledger.get(S.KEY)["state"], "DECIDED")
        for field, val in (("step_index", False), ("available_asof", 21.0), ("event_time", 30.0), ("bound_health_resolved_at", 19.0), ("step_index", 0.0)):
            for kind in ("FW", "ML"):
                def m(x, k, field=field, val=val, kind=kind):
                    if k == kind: x["bindings_encoded"] = tuple(edit(b, field, val) for b in x["bindings_encoded"])
                    return x
                c, r = run(m); self.assertEqual(c, HELD + "bindings", (field, val, kind)); self.assertNotEqual(r.ledger.get(S.KEY)["state"], "DECIDED", (field, val, kind))
    def test_2_the_same_loose_values_on_the_ACTUAL_side_are_held_too(self):
        def act(o, k):
            if k == "FW": return dataclasses.replace(o, entry=dataclasses.replace(o.entry, step_index=False))
            return dataclasses.replace(o, bindings=tuple(dataclasses.replace(b, entry=dataclasses.replace(b.entry, step_index=False)) for b in o.bindings))
        c, r = run(act_mut=act); self.assertEqual(c, HELD + "bindings"); self.assertNotEqual(r.ledger.get(S.KEY)["state"], "DECIDED")
    def test_3_a_list_for_a_tuple_and_a_bool_for_an_int_in_the_attribute_expectation_are_held_under_the_strict_edge(self):
        for field, val in (("absence_applied", []), ("row_id", b"row-a"), ("generation_binding_ref", None)):
            def m(x, k, field=field, val=val):
                if k == "ML": x[field] = val
                return x
            c, _ = run(m, strict=True); self.assertEqual(c, HELD + field, field)
        def m2(x, k):
            if k == "ML": x["absence_applied"] = ()
            return x
        c, _ = run(m2, strict=True); self.assertIsNone(c, "the same typed value in the strict edge completes")
    def test_3b_a_loosely_equal_non_encoded_attribute_expectation_is_held(self):
        for kind, val in (("FW", 60.0), ("FW", True), ("ML", 60.0)):
            def m(x, k, kind=kind, val=val):
                if k == kind: x["fence"] = val      # the delivered Binding's `fence` is the int 60 (non-strict edge: any attribute may be expected)
                return x
            c, r = run(m); self.assertEqual(c, HELD + ("fence" if kind == "FW" else "fence"), (kind, val)); self.assertNotEqual(r.ledger.get(S.KEY)["state"], "DECIDED", (kind, val))
    def test_4_the_encoded_expectation_is_compared_recursively_with_no_loose_numeric_equality_left(self):
        from stage_a.candidate_s3a import sim_route as R
        for a, b in ((1, True), (0, False), (21, 21.0), ([1], (1,)), ({"a": 1}, {"a": True}), ({"f": {"x": (1, 2)}}, {"f": {"x": (1, 2.0)}})): self.assertFalse(R._typed_same(a, b), (a, b)); self.assertFalse(R._typed_same(b, a), (b, a))
        for a in (1, "x", {"f": {"x": (1, 2), "y": None}}, ((1, 2), [3])): self.assertTrue(R._typed_same(a, copy.deepcopy(a)))
if __name__ == "__main__": unittest.main()
