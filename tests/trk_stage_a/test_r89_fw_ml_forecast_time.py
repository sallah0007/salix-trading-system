"""R89 item 10 (SIM; CODER_AUTHORED_EXECUTION). BASELINE on the R88 code BEFORE repair (Manager): `Conn(ml_as_of=61)` or `1000` with the Gateway fence still 60 (FW pin and window unchanged, package prefix unchanged) resolved with NO blocker: the forecast time was read only from the ML H1 that the caller supplied, so the ML state moved with nothing independent to contradict it. Repair: the forecast time is BOUND AT ISSUANCE (`PredictiveResult.forecast_time`, persisted with the issuance) and must equal BOTH Gateway-pinned H1 times of the ONE window (ML pin and FW pin); any disagreement is `SIM_AUG_FORECAST_TIME_CONFLICT_HELD`; the source availability fence stays a distinct, separately checked bound. The positive 32/33 at 60 is retained.
BLOCKER (exact, not hidden): the REAL `MLConsumerPath.consume` is built (R56 fixture `LearnedProducerConsumer`) on its OWN Gateway/Core/authority/generation registry/writer; its six constructor ports (gateway, final_store, authority, generations, writer, tables) and `issuer.bound_to(gateway)` / `check_binding_request(... gateway=self._g ...)` refuse a Binding issued by another Gateway, so the Feed's ML Binding (issued by the Feed's RouteWorld Gateway) cannot be consumed there. A single-Gateway consume needs a consumer-world factory that accepts an EXTERNAL Gateway/Core (owner of the R56 consume fixture/ML path); the relation still crosses as `upstream_forecast_relation`. Desk/association identities are not yet persisted in the Feed roles (the issuance record is)."""
import unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_fw_ml as X
from . import test_r87_fw_ml_connected as C, test_r84_fw_ml_bridge as BR
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
class T(unittest.TestCase):
    def test_1_the_manager_cases_61_and_1000_are_held_while_the_fw_window_stays_60(self):
        for t in (61, 1000):
            c = C.Conn(ml_as_of=t); c.issue(); self.assertEqual(code(c.adapter().resolve, "ml", c.aug, as_of=c.asof()), "SIM_AUG_FORECAST_TIME_CONFLICT_HELD", t)
            cons = BR.Consumed(); cons.setUp(); self.addCleanup(cons.tearDown); go, fv, m, st, res = cons.build(); s0 = cons.state()
            self.assertEqual(code(c.adapter().upstream_relation, "ml", c.aug, cons.relation(fv, fv["symbol_of"])["readback"], as_of=c.asof()), "SIM_AUG_FORECAST_TIME_CONFLICT_HELD", t); self.assertEqual(cons.state(), s0)      # no relation, so no consume and no effect
    def test_2_the_fw_pin_and_the_issued_decision_are_each_independent_records_of_the_same_window(self):
        c = C.Conn(fw_as_of=59); c.issue(); self.assertEqual(code(c.adapter().resolve, "ml", c.aug, as_of=c.asof()), "SIM_AUG_FORECAST_TIME_CONFLICT_HELD")
        c = C.Conn(); c.issue(forecast_time=59); self.assertEqual(code(c.adapter().resolve, "ml", c.aug, as_of=c.asof()), "SIM_AUG_FORECAST_TIME_CONFLICT_HELD")
        c = C.Conn(ml_as_of=61, fw_as_of=61); c.issue(forecast_time=61); self.assertEqual(code(c.adapter().resolve, "ml", c.aug, as_of=61), "SIM_AUG_FORECAST_TIME_NOT_INDEPENDENTLY_PINNED_HELD")      # R90: three agreeing caller echoes are NOT authority for a time different from the issued fence (the R89 positive here was too permissive: withdrawn)
    def test_2b_the_ml_pin_alone_moved_while_the_issued_decision_and_the_fw_pin_agree_is_held(self):
        for t in (61, 1000): c = C.Conn(ml_as_of=t); c.issue(forecast_time=60); self.assertEqual(code(c.adapter().resolve, "ml", c.aug, as_of=c.asof()), "SIM_AUG_FORECAST_TIME_CONFLICT_HELD", t)
    def test_3_an_unbound_forecast_time_is_held_and_the_positive_32_33_at_60_is_retained(self):
        c = C.Conn(); c.issue(forecast_time=None); self.assertEqual(code(c.adapter().resolve, "ml", c.aug, as_of=c.asof()), "SIM_AUG_PREDICTIVE_FORECAST_TIME_NOT_BOUND_HELD")
        c = C.Conn(); c.issue(); self.assertEqual((c.fwb.entry.event_time + 1, c.asof()), (32, 33)); self.assertEqual(c.h1ml["ELIGIBILITY_AS_OF_T"], 60); self.assertTrue(c.adapter().resolve("ml", c.aug, as_of=c.asof()).usable_for_simulation)
    def test_4_the_as_of_argument_never_moves_the_forecast_time_and_the_source_availability_stays_distinct(self):
        c = C.Conn(); c.issue()
        for as_of in (33, 60, 61, 1000): self.assertTrue(c.adapter().resolve("ml", c.aug, as_of=as_of).usable_for_simulation, as_of)      # as_of is only the causal consume time of the predictive eligibility
        self.assertLess(c.fwb.entry.available_asof, c.h1ml["ELIGIBILITY_AS_OF_T"])      # source availability (22) and forecast time (60) are different quantities
    def test_5_the_bound_forecast_time_is_persisted_with_the_issuance_and_seen_by_a_fresh_adapter(self):
        c = C.Conn(); iss = c.issue(); self.assertEqual(iss.result.forecast_time, 60); fresh = X.SimPredictiveIssuer(c.store).lookup("fw-a", "ret-r87"); self.assertEqual(fresh.result.forecast_time, 60); self.assertEqual(fresh.issuance_id, iss.issuance_id)
        self.assertTrue(c.adapter().resolve("ml", c.aug, as_of=c.asof()).usable_for_simulation)
    def test_6_the_feed_default_ml_leg_has_no_h1_so_its_issuance_binds_no_forecast_time_and_stays_held_after_a_cold_open(self):
        from stage_a.candidate_s3a import sim_feed as F
        f = F.Feed.new(); f.run(); rep = f.report(); self.assertEqual(rep["fw_ml_edge"] if "fw_ml_edge" in rep else f.fw_ml_edge, "SIM_FEED_ML_LEG_HAS_NO_H1_HELD")
        iss = X.SimPredictiveIssuer(f.issuer_store).lookup("fw-a", f.ret); self.assertIsNone(iss.result.forecast_time)      # typed edge, not hidden: no H1 on the ML leg -> nothing bound
        fs, ident = f._fw_ids(); self.assertIsNone(f._pinned_forecast_time(fs, ident))
if __name__ == "__main__": unittest.main()
