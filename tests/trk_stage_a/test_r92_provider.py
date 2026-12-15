"""R92 A (SIM; CODER_AUTHORED_EXECUTION; all values SYNTHETIC; no governed key/policy/clock appointed). (1) The governed fields of a readback are validated in `consume` BEFORE any effect (the Manager's R91 cases + boundary equality + exact types + extension data). (2) A strict synthetic event/readback provider built from separately created, hash-chained observations persisted OUTSIDE the request, with an independent carried anchor, resolved AT USE and after a cold restart. R56 CHARACTERISATION: the R56 relation itself (event 100; prediction 99/100/101/123, causal flag True, anchors matched) accepts 101 and 123 -- it reads only the five core fields; the SIM check is what refuses them."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.candidate_s3a import sim_provider as PV, sim_ml_composition as M
from . import test_r90_ml_composition as T90
from .r91_world import world, cold, snap, changed, go, RB, PAIR, code
CODES = lambda f, **k: code(go, f, **k)
def spy(c):
    """(fid, ver, event) the SIM hands the readback for this world (captured from a throw-away consume on an identical world)"""
    seen = []
    def rb(fid, ver, ev): seen.append((fid, ver, ev)); return RB(PAIR)(fid, ver, ev)
    return rb, seen
def ids():
    f, c = world(True); rb, seen = spy(c); go(c, readback=rb); return seen[0]
def ledger_for(c, **o):
    fid, ver, ev = ids(); L = PV.ProviderLedger(InMemoryObjectStore(), "SRC-SYN-1"); k = dict(feature=(fid, ver), instrument="XAUUSD", event=(ev.forecast_ts, ev.instrument_id, ev.target_horizon_id), model=PAIR[0], generation=PAIR[1], train_window=(0, 7), prediction_ts=8, evidence_class="ec", clock_domain=PV.SYN_CLOCK, version=ver, available_at=9); k.update(o); L.publish(**k); return L, ver
def prov(L, ver, **o): return PV.StrictProvider(L, PV.Anchor.of(L, ver, **o))
BAD = (("pred61", dict(UPSTREAM_PREDICTION_TS=61)), ("pred_True", dict(UPSTREAM_PREDICTION_TS=True)), ("pred_eq_boundary", dict(UPSTREAM_PREDICTION_TS=60)), ("pred_float", dict(UPSTREAM_PREDICTION_TS=8.0)), ("train_61_62", dict(UPSTREAM_TRAIN_WINDOW=(61, 62))), ("train_reversed", dict(UPSTREAM_TRAIN_WINDOW=(7, 0))), ("train_bool", dict(UPSTREAM_TRAIN_WINDOW=(True, 7))),
       ("instrument", dict(INSTRUMENT_ID="EURUSD")), ("class_UNKNOWN", dict(UPSTREAM_EVIDENCE_CLASS="UNKNOWN")), ("alien_field", dict(FOO=1)), ("clock_domain", dict(UPSTREAM_CLOCK_DOMAIN="OTHER")), ("causal_false", dict(CAUSAL_FOR_EVALUATED_FORECAST=False)))
class Governed(unittest.TestCase):
    def test_1_each_wrong_governed_field_is_held_before_any_effect_in_the_neutral_and_the_learned_world(self):
        for learned in (False, True):
            for name, o in BAD:
                f, c = world(learned); before = snap(f); e0 = c.effects()
                kw = dict(readback=RB(PAIR, **o)); out = CODES(c, **kw)
                self.assertTrue(out is not None or c.effects() == e0, (learned, name))      # a typed hold, or (the causal-false control) a refusal with blockers
                self.assertEqual((c.effects(), changed(before, snap(f))), (e0, {}), (learned, name))      # R91: effects (1,1) for these
    def test_2_controls_the_valid_readback_and_documented_extension_data_pass_and_the_extension_is_digested(self):
        for learned in (False, True):
            f, c = world(learned); z = go(c, readback=RB(PAIR, UPSTREAM_PREDICTION_TS=8, X_note="n1")); self.assertEqual((z.blockers, c.effects(), c.read()["status"]), ((), (1, 1), "VERIFIED")); self.assertEqual(len(z.evidence["request"]["governed_ext"]), 64)      # bound into the durable request
            f2, c2 = world(learned); z2 = go(c2, readback=RB(PAIR, UPSTREAM_PREDICTION_TS=8, X_note="n2")); self.assertNotEqual(z.evidence["request"]["governed_ext"], z2.evidence["request"]["governed_ext"])
        self.assertEqual(PV.check_governed(dict(FEATURE=1, X_a=1), event=ids()[2])[1] != PV.check_governed(dict(FEATURE=1, X_a=2), event=ids()[2])[1], True)      # the extension is bound by digest, never read as governed
    def test_3_the_learned_world_binds_the_readback_to_the_stored_construction(self):
        for name, o in (("pred", dict(UPSTREAM_PREDICTION_TS=9)), ("window", dict(UPSTREAM_TRAIN_WINDOW=(0, 6))), ("model", dict(UPSTREAM_MODEL_ID="OTHER"))):
            f, c = world(True); before = snap(f); out = CODES(c, readback=RB(PAIR, **o)); self.assertTrue(out and "GOVERNED_FIELD_HELD" in out, (name, out)); self.assertEqual(changed(before, snap(f)), {}, name)
        f, c = world(True); z = go(c, readback=RB(PAIR, UPSTREAM_PREDICTION_TS=8, UPSTREAM_TRAIN_WINDOW=(0, 7), INSTRUMENT_ID="XAUUSD", UPSTREAM_EVIDENCE_CLASS="ec")); self.assertEqual((z.blockers, c.effects()), ((), (1, 1)))      # positive control: the stored values
    def test_4_boundaries_59_passes_60_and_61_are_held_strict_less_than_never_less_or_equal(self):
        for ts, ok in ((59, True), (60, False), (61, False)):
            f, c = world(False); out = CODES(c, readback=RB(PAIR, UPSTREAM_PREDICTION_TS=ts, UPSTREAM_TRAIN_WINDOW=(0, 7)))
            self.assertEqual(out is None, ok, ts); self.assertEqual(c.effects(), (1, 1) if ok else (0, 0))
    def test_4b_the_knowledge_boundary_and_the_forecast_are_separately_strict_when_they_differ(self):
        from stage_a.ml.generation_lifecycle import EventIdentity as EI
        ev = EI(forecast_ts=60, instrument_id="XAUUSD", target_horizon_id="T1", knowledge_boundary=55)
        for ts, ok in ((54, True), (55, False), (59, False)): self.assertEqual(not PV.check_governed(dict(UPSTREAM_PREDICTION_TS=ts), event=ev)[0], ok, ts)      # strict against the KNOWLEDGE boundary on its own (they are equal in the Feed's synthetic event, which hides this)
        ev2 = EI(forecast_ts=50, instrument_id="XAUUSD", target_horizon_id="T1", knowledge_boundary=55)
        for ts, ok in ((49, True), (50, False), (54, False)): self.assertEqual(not PV.check_governed(dict(UPSTREAM_PREDICTION_TS=ts), event=ev2)[0], ok, ts)      # and against the FORECAST on its own
    def test_5_r56_characterisation_the_relation_alone_accepts_late_predictions_under_event_100(self):
        f, c = world(False); ev = c._event(); import dataclasses as dc
        for ts in (99, 100, 101, 123):
            rel = c.adapter().upstream_relation(M.MANIFEST, c.aug, RB(PAIR, UPSTREAM_PREDICTION_TS=ts), as_of=c.asof(), accepted_upstream=lambda: PAIR)      # R56 consumer, flag True, anchors matched
            self.assertEqual(tuple(getattr(rel, "blockers", ())), (), ts)      # the R56 relation does not read the prediction time: it accepts every value
            probs, _ = PV.check_governed(RB(PAIR, UPSTREAM_PREDICTION_TS=ts)(*ids()[:2], ev), event=ev); self.assertEqual(bool(probs), ts >= ev.forecast_ts, ts)      # the SIM check is what separates 99 from 100/101/123 (the SIM event here is 60: it uses ITS strict boundary)
        self.assertTrue(True)
    def test_6_removing_the_check_restores_the_r91_pass_so_the_test_can_fail(self):
        f, c = world(False); c._governed = lambda r, ev, rb: ""; z = go(c, readback=RB(PAIR, UPSTREAM_PREDICTION_TS=61)); self.assertEqual((z.blockers, c.effects()), ((), (1, 1)))
class Strict(unittest.TestCase):
    def run_strict(self, mutate=None, **ko):
        f, c = world(True); L, ver = ledger_for(c); p = prov(L, ver)
        if mutate: mutate(L, ver, p)
        before = snap(f); out = code(go, c, readback=p, **ko); return f, c, L, ver, p, out, before
    def test_1_the_strict_provider_passes_through_consume_and_after_a_cold_restart_and_resolves_at_use(self):
        f, c = world(True); L, ver = ledger_for(c); p = prov(L, ver); z = go(c, readback=p); self.assertEqual((z.blockers, c.effects(), c.read()["status"]), ((), (1, 1), "VERIFIED"))
        g, c2 = cold(f); self.assertEqual(c2.read()["status"], "VERIFIED"); b = snap(g); r = go(c2, readback=prov(L, ver)); self.assertEqual((c2.effects(), changed(b, snap(g))), ((1, 1), {}))      # a cold exact retry through a FRESH provider handle writes nothing
    def test_2_every_provider_hold_is_before_any_effect_and_byte_identical(self):
        fid, ver, ev = ids(); cases = {}
        cases["revoked"] = lambda L, v, p: L.revoke((fid, v), v)
        cases["unknown_feature"] = lambda L, v, p: setattr(p, "ledger", PV.ProviderLedger(InMemoryObjectStore(), "SRC-SYN-1"))
        cases["stale_version"] = lambda L, v, p: setattr(p.anchor, "version", "9")
        cases["head_moved_after_anchor"] = lambda L, v, p: L.publish(feature=("other", v), instrument="XAUUSD", event=(1, "XAUUSD", "T1"), model="m", generation="g", train_window=(0, 1), prediction_ts=2, evidence_class="ec", clock_domain=PV.SYN_CLOCK, version=v, available_at=3)
        cases["missing_anchor"] = lambda L, v, p: setattr(p, "anchor", None)
        cases["foreign_source_anchor"] = lambda L, v, p: setattr(p, "anchor", PV.Anchor("SRC-OTHER", 1, "x", v, PV.SYN_CLOCK))
        cases["clock_domain"] = lambda L, v, p: setattr(p.anchor, "clock_domain", "OTHER-CLOCK")
        for name, mut in cases.items():
            f, c, L, ver, p, out, before = self.run_strict(mut); self.assertTrue(out and ("SIM_PROVIDER" in out or "GOVERNED" in out or "ANCHOR" in out), (name, out)); self.assertEqual((c.effects(), changed(before, snap(f))), ((0, 0), {}), name)
    def test_3_ambiguous_changed_answer_restored_and_chain_tamper(self):
        fid, ver, ev = ids()
        def ambiguous(L, v, p): L.publish(feature=(fid, v), instrument="XAUUSD", event=(ev.forecast_ts, ev.instrument_id, ev.target_horizon_id), model=PAIR[0], generation=PAIR[1], train_window=(0, 7), prediction_ts=8, evidence_class="ec", clock_domain=PV.SYN_CLOCK, version="2", available_at=9); p.anchor = PV.Anchor.of(L, v)      # re-anchored: two ACTIVE versions of one event are still AMBIGUOUS
        f, c, L, v, p, out, before = self.run_strict(ambiguous); self.assertIn("SIM_PROVIDER_AMBIGUOUS_HELD", out); self.assertEqual(c.effects(), (0, 0))
        def dup(L, v, p): L.publish(feature=(fid, v), instrument="XAUUSD", event=(ev.forecast_ts, ev.instrument_id, ev.target_horizon_id), model=PAIR[0], generation=PAIR[1], train_window=(0, 7), prediction_ts=7, evidence_class="ec", clock_domain=PV.SYN_CLOCK, version=v, available_at=9); p.anchor = PV.Anchor.of(L, v)
        f, c, L, v, p, out, before = self.run_strict(dup); self.assertIn("SIM_PROVIDER_DUPLICATE_PUBLISH_OF_THE_SAME_VERSION_HELD", out); self.assertEqual(c.effects(), (0, 0))      # a changed answer under the same version is a conflict
        def restored(L, v, p): L.revoke((fid, v), v); L.restore((fid, v), v); p.anchor = PV.Anchor.of(L, v)
        f, c, L, v, p, out, before = self.run_strict(restored); self.assertIsNone(out); self.assertEqual(c.effects(), (1, 1))      # revoked then RESTORED and re-anchored: valid (immutable history kept separate from fresh use)
        def tamper(L, v, p):
            k = sorted(L.st.list_prefix(L.PFX))[0]; got = L.st.get(k); L.st._d[k] = (got[0].replace(b'"prediction_ts": 8', b'"prediction_ts": 7'), got[1])
        f, c, L, v, p, out, before = self.run_strict(tamper); self.assertTrue(out and "SIM_PROVIDER" in out, out); self.assertEqual(c.effects(), (0, 0))
    def test_4_a_disguised_callback_returning_caller_data_is_not_a_provider_and_the_provider_never_trusts_the_request(self):
        f, c = world(True); L, ver = ledger_for(c); p = prov(L, ver); good = p(*ids())
        disguised = lambda fid, v, ev: dict(good)      # same bytes as the provider's answer, but a plain callable: no anchor, no strict mode
        z = go(c, readback=disguised); self.assertEqual((z.blockers, c.effects()), ((), (1, 1)))      # CHARACTERISATION: a plain callable is the old unauthenticated path (core five + checked governed fields); it never earns the strict label
        self.assertFalse(getattr(disguised, "strict_governed", False)); self.assertTrue(getattr(p, "strict_governed"))
        f2, c2 = world(True); partial = lambda fid, v, ev: RB(PAIR)(fid, v, ev)
        partial.strict_governed = True      # a callable that CLAIMS strictness but omits the governed fields
        self.assertIn("MISSING", code(go, c2, readback=partial) or ""); self.assertEqual(c2.effects(), (0, 0))
    def test_5_bool_and_float_times_in_the_ledger_are_refused_by_the_provider(self):
        for o in (dict(prediction_ts=True), dict(prediction_ts=8.0), dict(available_at=9.0), dict(train_window=(0, 7.0))):
            f, c = world(True); L, ver = ledger_for(c, **o); out = code(go, c, readback=prov(L, ver)); self.assertTrue(out and ("SIM_PROVIDER" in out), (o, out)); self.assertEqual(c.effects(), (0, 0))
    def test_6_provider_value_that_disagrees_with_the_stored_construction_is_held(self):
        f, c = world(True); L, ver = ledger_for(c, prediction_ts=7); out = code(go, c, readback=prov(L, ver)); self.assertIn("PREDICTION_TS_DIFFERS_FROM_THE_CONSTRUCTION", out); self.assertEqual(c.effects(), (0, 0))
if __name__ == "__main__": unittest.main()
