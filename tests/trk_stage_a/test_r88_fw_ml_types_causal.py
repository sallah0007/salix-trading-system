"""R88 item 10 (SIM; CODER_AUTHORED_EXECUTION). R87 BASELINES (Manager reproductions, recorded before repair): (a) `sim_fw_ml._s` at the end of the module (my R87 helper) REPLACED the exact-nonempty-string predicate `_s` used by `PredictiveResult`, so model_id None, 123 and generation_id True were each persisted and `usable_for_simulation` was True; (b) a predictive eligible at 1000 was consumed at as_of 1000 and changed state although the ML H1 eligibility was 20, the binding fence 60, the FW event 31 and its availability 22. FIX: the helper is renamed (no shadowing) and the typed guard is exact; the actual evaluated ML forecast time (the issued H1 as-of) bounds FW event, FW availability and predictive eligibility; `as_of` never moves it."""
import dataclasses, hashlib, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_fw_ml as X
from stage_a.candidate_s3a.sim_fixtures import fx_boundaries as B
from . import test_r87_fw_ml_connected as C, test_r84_fw_ml_bridge as BR
code = C.code
class Types(unittest.TestCase):
    def test_1_the_guard_predicate_is_the_exact_nonempty_string_and_is_not_shadowed(self):
        self.assertIs(X._s(None), False); self.assertIs(X._s(123), False); self.assertIs(X._s(True), False); self.assertIs(X._s(""), False); self.assertIs(X._s("MODEL-A"), True)
        self.assertNotEqual(X._txt.__name__, "_s")
    def test_2_each_string_field_with_a_wrong_type_or_empty_is_refused_before_any_write(self):
        c = C.Conn(); good = c.result()
        for n in X._STRS:
            for bad in (None, 123, True, "", b"x", ["a"]):
                before = dict(c.store._d) if hasattr(c.store, "_d") else None
                with self.assertRaises(Refusal, msg=(n, bad)) as cx: dataclasses.replace(good, **{n: bad}); 
                self.assertEqual(cx.exception.code, "SIM_AUG_PREDICTIVE_RESULT_MALFORMED_HELD", (n, bad))
        self.assertEqual(len(getattr(c.store, "_d", {})), 0)
    def test_3_each_ref_and_the_other_typed_fields_are_checked(self):
        c = C.Conn(); good = c.result()
        for n in X._ALLREFS:
            for bad in (None, "r", 1, b"r"): self.assertEqual(code(dataclasses.replace, good, **{n: bad}), "SIM_AUG_PREDICTIVE_RESULT_MALFORMED_HELD", (n, bad))
        for bad in (None, "20", 20.0, True, -1): self.assertEqual(code(dataclasses.replace, good, eligible_from=bad), "SIM_AUG_PREDICTIVE_RESULT_MALFORMED_HELD", bad)
        for bad in (b"", "x", None): self.assertEqual(code(dataclasses.replace, good, output_bytes=bad), "SIM_AUG_PREDICTIVE_RESULT_MALFORMED_HELD", bad)
        self.assertEqual(code(dataclasses.replace, good, output_hash="0" * 64), "SIM_AUG_PREDICTIVE_OUTPUT_HASH_DIFFERS_HELD")
    def test_4_a_stored_record_with_a_wrong_type_is_refused_on_readback_not_trusted(self):
        import json
        c = C.Conn(); c.issue(); k = X.SimPredictiveIssuer._key("ret-r87"); body = json.loads(c.store.get(k)[0])
        for field, bad in (("model_id", None), ("model_id", 123), ("generation_id", True)):
            st = type(c.store)(); j = dict(body, result=dict(body["result"], **{field: bad})); st.put_if_absent(k, json.dumps(j, sort_keys=True, separators=(",", ":")).encode())
            self.assertEqual(code(X.SimPredictiveIssuer(st).lookup, "fw-a", "ret-r87"), "SIM_AUG_PREDICTIVE_RESULT_MALFORMED_HELD", (field, bad))
    def test_5_the_valid_result_passes(self):
        c = C.Conn(); c.issue(); self.assertTrue(c.adapter().resolve("ml", c.aug, as_of=c.asof()).usable_for_simulation)
class Causal(unittest.TestCase):
    def test_6_eligibility_after_the_actual_forecast_time_is_held_whatever_as_of_says(self):
        c = C.Conn(); c.issue(eligible_from=1000)
        for as_of in (33, 60, 1000): self.assertEqual(code(c.adapter().resolve, "ml", c.aug, as_of=as_of), "SIM_AUG_PREDICTIVE_NOT_CAUSALLY_ELIGIBLE_HELD" if as_of < 1000 else "SIM_AUG_PREDICTIVE_AFTER_THE_ML_FORECAST_TIME_HELD", as_of)      # as_of 1000 is the Manager's 1000/1000 case: held by the forecast time, not by the argument
    def test_7_boundaries_at_the_forecast_time_are_inclusive_and_one_past_is_held(self):
        c = C.Conn(); ft = c.h1ml["ELIGIBILITY_AS_OF_T"]; c.issue(eligible_from=ft); self.assertTrue(c.adapter().resolve("ml", c.aug, as_of=ft).usable_for_simulation)
        c = C.Conn(); c.issue(eligible_from=ft + 1); self.assertEqual(code(c.adapter().resolve, "ml", c.aug, as_of=ft + 1), "SIM_AUG_PREDICTIVE_AFTER_THE_ML_FORECAST_TIME_HELD")
    def test_8_the_fw_event_and_its_availability_must_be_knowable_at_the_forecast_time(self):
        c = C.Conn(ml_as_of=30, fw_as_of=30); c.issue(eligible_from=32); self.assertEqual(code(c.adapter().resolve, "ml", c.aug, as_of=40), "SIM_AUG_FORECAST_BEFORE_THE_SOURCE_FENCE_HELD")      # R90: FW event 31 > forecast 30, and the forecast also precedes the Gateway-issued source fence 60: the fence hold subsumes (the event check stays as defence in depth; it is unreachable in this world because the Gateway fence is never before the event)
        c = C.Conn(ml_as_of=31, fw_as_of=31); c.issue(eligible_from=31); self.assertEqual(code(c.adapter().resolve, "ml", c.aug, as_of=31), "SIM_AUG_FORECAST_BEFORE_THE_SOURCE_FENCE_HELD")      # R88 positive at 31 withdrawn: a forecast time before the issued fence is never knowable, with or without a decision record
        self.assertTrue(c.fwb.entry.available_asof <= 31)
    def test_9_a_non_integer_forecast_time_is_typed_and_held(self):
        for bad in (None, "60", True, 60.0):
            try: c = C.Conn(ml_as_of=bad)
            except Refusal as e: self.assertTrue(e.code, bad); continue      # the Gateway refuses an untyped H1 earlier: fail-closed before any issuance
            c.issue(); self.assertEqual(code(c.adapter().resolve, "ml", c.aug, as_of=c.asof()), "SIM_AUG_ML_FORECAST_TIME_NOT_TYPED_HELD", bad)
    def test_10_real_consume_unchanged_state_for_the_late_eligibility_and_changed_for_the_valid_one(self):
        cons = BR.Consumed(); cons.setUp(); self.addCleanup(cons.tearDown); go, fv, m, st, res = cons.build(); s0 = cons.state(); c = C.Conn(); c.issue(eligible_from=1000)
        self.assertEqual(code(c.adapter().upstream_relation, "ml", c.aug, cons.relation(fv, fv["symbol_of"])["readback"], as_of=1000), "SIM_AUG_PREDICTIVE_AFTER_THE_ML_FORECAST_TIME_HELD"); self.assertEqual(cons.state(), s0)
        c2 = C.Conn(); c2.issue(eligible_from=c2.fwb.entry.event_time + 1)
        rel = c2.adapter().upstream_relation("ml", c2.aug, cons.relation(fv, fv["symbol_of"])["readback"], as_of=c2.asof()); ok = go("exact", upstream_forecast_relation=rel); self.assertEqual(ok.blockers, ()); self.assertNotEqual(cons.state(), s0); self.assertFalse(ok.qualified)
if __name__ == "__main__": unittest.main()
