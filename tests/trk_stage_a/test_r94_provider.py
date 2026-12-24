"""R94 P2 (SIM; CODER_AUTHORED_EXECUTION; every value SYNTHETIC; no source, clock or policy appointed; no legacy guard weakened). The strict as-known provider requires PROVIDER availability strictly before every applicable use boundary (it is NOT the Tracker's durable canonical acceptance stamp), binds provider identity / observation version / proof mode / causal method / upstream model VERSION as digested extension fields, and a prepared request made through a strict provider is never completed through another provider or a plain cached callable."""
import copy, unittest
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.ml.generation_lifecycle import EventIdentity as EI
from stage_a.candidate_s3a import sim_provider as PV
from .r91_world import world, cold, snap, changed, go, code, PAIR
from .test_r92_provider import ids, ledger_for, prov
from .test_r93_authority import crash_at
def run(av=9, **o):
    f, c = world(True); L, ver = ledger_for(c, available_at=av, **o); b = snap(f); out = code(go, c, readback=prov(L, ver)); return f, c, out, b
class Availability(unittest.TestCase):
    def test_1_availability_must_be_strictly_before_the_use_boundary_59_passes_equality_and_later_are_held(self):
        for av, ok in ((9, True), (59, True), (60, False), (61, False), (123, False), (7, False)):
            f, c, out, b = run(av); self.assertEqual(out is None, ok, (av, out))
            if ok: self.assertEqual((c.effects(), c.read()["status"]), ((1, 1), "VERIFIED"))
            else: self.assertEqual((c.effects(), changed(b, snap(f))), ((0, 0), {}), av); self.assertTrue(out and ("AVAILABLE_AT_NOT_BEFORE" in out or "PREDICTION_AFTER_ITS_AVAILABILITY" in out), (av, out))
    def test_2_the_earlier_of_the_knowledge_boundary_and_the_forecast_is_the_limit_float_bool_and_unknown_domain_are_held(self):
        fid, ver, ev = ids(); f, c = world(True)
        for kb, av, ok in ((50, 49, True), (50, 50, False), (50, 9, True), (70, 59, True), (70, 60, False)):
            L, v = ledger_for(c, available_at=av); p = prov(L, v); e = EI(forecast_ts=ev.forecast_ts, instrument_id=ev.instrument_id, target_horizon_id=ev.target_horizon_id, knowledge_boundary=kb)
            try: p(fid, v, e); got = True
            except Exception: got = False
            self.assertEqual(got, ok, (kb, av))
        for av, extra in ((True, {}), (59.0, {}), (9, dict(clock_domain="UNKNOWN-DOMAIN"))):
            f, c, out, b = run(av, **extra); self.assertTrue(out and "SIM_PROVIDER" in out, (av, extra, out)); self.assertEqual((c.effects(), changed(b, snap(f))), ((0, 0), {}))
class Identity(unittest.TestCase):
    def test_3_provider_identity_observation_version_proof_mode_method_and_model_version_are_in_the_digested_extension_fields(self):
        f, c = world(True); L, v = ledger_for(c); r = prov(L, v)(*ids())
        for k in ("X_PROVIDER_ID", "X_OBSERVATION_VERSION", "X_PROOF_MODE", "X_CAUSAL_METHOD", "X_UPSTREAM_MODEL_VERSION", "X_PROVIDER_AVAILABLE_AT"): self.assertIn(k, r)
        self.assertNotEqual(r["X_UPSTREAM_MODEL_VERSION"], r["UPSTREAM_MODEL_ID"]); self.assertNotEqual(r["X_UPSTREAM_MODEL_VERSION"], r["FEATURE"][1])
        z = go(c, readback=prov(L, v)); self.assertEqual(len(z.evidence["request"]["governed_ext"]), 64); self.assertTrue(z.evidence["request"]["provider_strict"])
    def test_4_two_sources_with_identical_answers_have_distinct_heads_and_distinct_readback_digests(self):
        f, c = world(True); fid, ver, ev = ids()
        def mk(src):
            L = PV.ProviderLedger(InMemoryObjectStore(), src); L.publish(feature=(fid, ver), instrument="XAUUSD", event=(ev.forecast_ts, ev.instrument_id, ev.target_horizon_id), model=PAIR[0], generation=PAIR[1], train_window=(0, 7), prediction_ts=8, evidence_class="ec", clock_domain=PV.SYN_CLOCK, version=ver, available_at=9); return L
        a, b = mk("SRC-SYN-1"), mk("SRC-SYN-2"); self.assertNotEqual(a.head()[1], b.head()[1]); ra, rb = prov(a, ver)(fid, ver, ev), prov(b, ver)(fid, ver, ev)
        self.assertEqual({k: v for k, v in ra.items() if not k.startswith("X_PROVIDER_ID")}, {k: v for k, v in rb.items() if not k.startswith("X_PROVIDER_ID")}); self.assertNotEqual(ra, rb)
class Substitution(unittest.TestCase):
    def prepared(self):
        f, c = world(True); L, v = ledger_for(c); crash_at_with(c, prov(L, v)); g, c2 = cold(f); return g, c2, L, v
    def test_5_a_live_unchanged_provider_and_unrelated_ledger_growth_with_a_valid_proof_still_complete_once(self):
        g, c, L, v = self.prepared(); self.assertEqual(c.read()["status"], "INCOMPLETE"); self.assertIsNone(code(go, c, readback=prov(L, v))); self.assertEqual((c.effects(), c.read()["status"]), ((1, 1), "VERIFIED"))
        g, c, L, v = self.prepared(); L.publish(feature=("other", v), instrument="XAUUSD", event=(1, "XAUUSD", "T1"), model="m", generation="g", train_window=(0, 1), prediction_ts=2, evidence_class="ec", clock_domain=PV.SYN_CLOCK, version=v, available_at=3)
        self.assertIsNone(code(go, c, readback=prov(L, v))); self.assertEqual(c.effects(), (1, 1))      # a refreshed anchor over valid growth
    def test_6_a_revoked_source_with_the_old_anchor_or_a_refreshed_one_is_held_with_nothing_written(self):
        g, c, L, v = self.prepared(); old = prov(L, v); fid, ver, ev = ids(); L.revoke((fid, v), v); b = snap(g)
        for p in (old, prov(L, v)): out = code(go, c, readback=p); self.assertTrue(out and "SIM_PROVIDER" in out, out); self.assertEqual((c.effects(), changed(b, snap(g))), ((0, 0), {}))
    def test_7_another_provider_with_its_own_correct_anchor_a_plain_cached_callback_and_a_changed_observation_version_are_each_refused(self):
        g, c, L, v = self.prepared(); fid, ver, ev = ids(); cached = copy.deepcopy(prov(L, v)(fid, ver, ev)); b = snap(g)
        L2 = PV.ProviderLedger(InMemoryObjectStore(), "SRC-SYN-2"); L2.publish(feature=(fid, v), instrument="XAUUSD", event=(ev.forecast_ts, ev.instrument_id, ev.target_horizon_id), model=PAIR[0], generation=PAIR[1], train_window=(0, 7), prediction_ts=8, evidence_class="ec", clock_domain=PV.SYN_CLOCK, version=v, available_at=9)
        out = code(go, c, readback=prov(L2, v)); self.assertTrue(out and "READBACK_CHANGED_BEFORE_ADOPTION" in out, out)      # substitution
        out = code(go, c, readback=lambda a, b_, e: copy.deepcopy(cached)); self.assertTrue(out and "DOWNGRADED" in out, out)      # downgrade to a plain cached callable
        L3 = PV.ProviderLedger(InMemoryObjectStore(), "SRC-SYN-1"); L3.publish(feature=(fid, v), instrument="XAUUSD", event=(ev.forecast_ts, ev.instrument_id, ev.target_horizon_id), model=PAIR[0], generation=PAIR[1], train_window=(0, 7), prediction_ts=8, evidence_class="ec", clock_domain=PV.SYN_CLOCK, version=v, available_at=9, observation_version="obs-2")
        out = code(go, c, readback=prov(L3, v)); self.assertTrue(out and "READBACK_CHANGED_BEFORE_ADOPTION" in out, out)      # same source id and answers, changed observation version
        self.assertEqual((c.effects(), changed(b, snap(g))), ((0, 0), {}))
    def test_8_a_plain_request_is_not_affected_the_legacy_path_stays_and_neutral_and_learned_strict_runs_pass(self):
        f, c = world(True); z = go(c); self.assertEqual((z.blockers, c.effects(), "provider_strict" in z.evidence["request"]), ((), (1, 1), False))
        for learned in (False, True):
            f, c = world(learned)
            if learned: L, v = ledger_for(c); self.assertIsNone(code(go, c, readback=prov(L, v))); self.assertEqual(c.effects(), (1, 1))
def crash_at_with(c, rb):
    from stage_a.candidate_s3a import sim_ml_composition as M
    def boom(): raise OSError("process exit at after_consume")
    M.HOOKS["after_consume"] = boom
    try: go(c, readback=rb)
    except OSError: pass
    finally: M.HOOKS.clear()
if __name__ == "__main__": unittest.main()
