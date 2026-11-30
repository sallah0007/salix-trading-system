"""R55: the validated Event/Context is READ BACK on the actual consumer paths (`MLConsumerPath.consume`, `OutcomeSeriesDesk.request`) from the Gateway's final-resolution pin, and the pin survives a restart through the EXISTING `DurableFinalResolutionStore` (no new store). Limits: single-process SIM stores; supplied/UNADMITTED instances; the readback proves the consumer is presented the context its identity was resolved with, NOT that the stored facts are true, provider-admitted, or semantically used by a model. ML restart is shown at the store/pin level plus FW end to end."""
import unittest
from stage_a.errors import Refusal
from stage_a.fw import outcome_desk as OD
from stage_a.gateway import contracts as G
from stage_a.gateway.durable_final_store import DurableFinalResolutionStore as DS
from stage_a.gateway.h1_record import TypedH1
from stage_a.gateway.v038 import FinalResolutionIdentity as FI
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.ml import consumer_path as CP, dataset_manifest as DM, dataset_authority as DA, generation_lifecycle as GL, writer_finalizer as WF
from . import health_fixtures as HF
from . import test_r55_gateway_context_delivery as GD
from . import test_r55_consumer_context_path as CC
from . import test_r43_ml_integration as MI
from .test_boundaries import _gw, _entry, _health, I
from .test_r28_h3 import pkg, ctx
from .test_r41_separated_caller import Caller as _Caller, FB, supplied, AP, T, R, ver
from .test_r35_dataset_manifest import ds
from .test_r29_generation_lifecycle import man, ev
NONE_ = ("ENUM", "REASON", "NONE"); EXCL = ("ENUM", "REASON", "REQUIRED_DEPENDENCY_NOT_DELIVERED")
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
class FWRestart(unittest.TestCase):
    def test_the_context_pin_and_outcome_survive_a_fresh_store_and_gateway_instance_and_a_changed_context_is_still_refused(self):
        obj = InMemoryObjectStore(); r = GD.Route(); s = r.store(evs=("E1",)); h1 = CC.fwh1(); h2 = r.bind(s, h1)["h2"]; w = FI("FW", "M1", "XAUUSD", "W1")
        g = _gw(); g.final_store = DS(obj); o = g.resolve_window("rq1", w, _entry(), I, I, 3, CC.FENCE, _health(), consumer_h1=h1, context_h2=h2); self.assertEqual(g.final_store.evaluations, 1)
        g2 = _gw(); g2.final_store = DS(obj); g2.final_store.recover()                                                         # fresh process: new Gateway, new store instance, same durable objects
        o2 = g2.resolve_window("rq1", w, _entry(), I, I, 3, CC.FENCE, _health(), consumer_h1=h1, context_h2=h2); self.assertEqual((o2, g2.final_store.evaluations), (o, 0))   # original outcome, nothing re-evaluated
        self.assertEqual(g2.context_readback("rq1", w, h1, h2), ())
        s.put(CC.ev("E2", rev_at=15, PUBLICLY_AVAILABLE_AT=15, SALIX_RECEIVED_AT=15, AVAILABLE_ASOF=15)); h2b = r.bind(s, h1, event_idents=["E1", "E2"])["h2"]
        self.assertEqual(code(g2.resolve_window, "rq1", w, _entry(), I, I, 3, CC.FENCE, _health(), consumer_h1=h1, context_h2=h2b), "RESOLUTION_IDENTITY_PARAMETERS_DIFFER")   # the later correction cannot rewrite the same window after restart
        self.assertEqual(g2.context_readback("rq1", w, h1, h2b), ("CONTEXT_NOT_THE_RESOLVED_ONES",))
        d = OD.OutcomeSeriesDesk(g2); d.register_h1(TypedH1(h1), identity=w); self.assertEqual(code(d.request, "rq1", pkg(), ctx(), identity=w, consumer_h1=h1, context_h2=h2b), "CONTEXT_NOT_THE_RESOLVED_ONES")
        self.assertEqual(code(d.request, "rq1", pkg(), ctx(), identity=w, consumer_h1=h1, context_h2=None), "CONTEXT_H2_REQUIRED_FOR_REQUESTED_CONTEXT")
        for kw in ({}, {"consumer_h1": None, "context_h2": None}, {"consumer_h1": h1}, {"context_h2": h2}, {"consumer_h1": CC.fwh1(REQUEST_ID="other"), "context_h2": h2}):
            self.assertTrue(code(d.request, "rq1", pkg(), ctx(), identity=w, **kw), kw)                                           # R55 208: BOTH omitted / one omitted / foreign H1 on a context-pinned identity is REFUSED (requirement comes from the issued pin)
        self.assertEqual(code(d.request, "rq1", pkg(), ctx(), identity=w), "CONTEXT_PINNED_IDENTITY_REQUIRES_H1_AND_H2_READBACK")
        self.assertEqual(d.request("rq1", pkg(), ctx(), identity=w, consumer_h1=h1, context_h2=h2).delivered, False)                # genuine: the same context is presented, the FW return is issued
        w2 = FI("FW", "M1", "XAUUSD", "W2"); h1b = CC.fwh1(REQUEST_ID="rq2"); g2.resolve_window("rq2", w2, _entry(), I, I, 3, CC.FENCE, _health(), consumer_h1=h1b, context_h2=r.bind(s, h1b, event_idents=["E1", "E2"])["h2"])   # a new identity gets its own resolution
        self.assertEqual(g2.final_store.pin_of(w2)[-1]["CONTEXT"]["EVENT_RECORD_REFS"], ["E1", "E2"])
    def test_a_legacy_no_context_identity_and_an_unpinned_identity_never_pass_a_context_readback(self):
        r = GD.Route(); s = r.store(); h1 = CC.fwh1(); h2 = r.bind(s, h1)["h2"]; g = _gw(); g.final_store = DS(InMemoryObjectStore()); w = FI("FW", "M1", "XAUUSD", "WB")
        self.assertEqual(g.context_readback("rq1", w, h1, h2), ("CONTEXT_PIN_ABSENT",)); g.resolve_window("rq1", w, _entry(), I, I, 3, CC.FENCE, _health())
        self.assertEqual(g.context_readback("rq1", w, h1, h2), ("CONTEXT_NOT_THE_RESOLVED_ONES",))                                  # a no-context window cannot be presented with context
        self.assertEqual(g.context_readback("rq1", w, None, None), ())                                                           # a genuinely no-context identity is NOT globally blocked when no context is presented
class NotRequested(unittest.TestCase):
    def test_a_genuine_not_requested_window_is_delivered_with_both_context_args_omitted_fresh_and_recovered_and_still_denies_stray_h2(self):
        from tests.trk_stage_a.test_r50_h1_augmented import h1 as H1
        plain = H1(ELIGIBILITY_AS_OF_T=CC.FENCE); w = FI("FW", "M1", "XAUUSD", "WN"); obj = InMemoryObjectStore(); g = _gw(); g.final_store = DS(obj)
        g.resolve_window("rq1", w, _entry(), I, I, 3, CC.FENCE, _health(), consumer_h1=plain, context_h2=None); pn = g.final_store.pin_of(w)[-1]; self.assertEqual((pn["CONSUMER_BINDING_ID"], pn["CONTEXT"]), ("B1", None))
        g2 = _gw(); g2.final_store = DS(obj); g2.final_store.recover(); g2.resolve_window("rq1", w, _entry(), I, I, 3, CC.FENCE, _health(), consumer_h1=plain, context_h2=None); self.assertEqual(g2.final_store.evaluations, 0)
        for gg in (g, g2):
            self.assertEqual(gg.context_readback("rq1", w, None, None), ()); self.assertEqual(gg.context_readback("rq1", w, plain, None), ())          # NOT_REQUESTED is not blocked; no H2 fabricated
            d = OD.OutcomeSeriesDesk(gg); d.register_h1(TypedH1(plain), identity=w)
            for kw in ({}, {"consumer_h1": plain, "context_h2": None}): self.assertEqual(d.request("rq1", pkg(), ctx(), identity=w, **kw).delivered, False)   # delivered False is the held H3 authorization, unchanged
            self.assertEqual(code(d.request, "rq1", pkg(), ctx(), identity=w, consumer_h1=plain, context_h2={"X": 1}), "CONTEXT_H2_SUPPLIED_FOR_UNREQUESTED_CONTEXT")      # a stray H2 on an unrequested window is still refused
class MLReadback(_Caller):
    test_separated_child_acceptance_then_committed_status_core_gateway_with_unknown_ancestry_denied_and_the_unrelated_baseline_delivered = None
    test_a_failed_child_job_never_yields_an_acceptance_or_publication = None
    test_a_non_admissible_package_is_not_staged_claimed_or_run = None
    def test_ml_consume_reads_the_context_back_denies_missing_or_mismatched_and_the_unrelated_base_stays_delivered(self):
        pb, fkb, cob = self._feature("mom4", 2); rb = cob.accept_and_publish(pb, supplied(feature_id=FB), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP, accept_fn=self.acc); self.assertEqual(rb.status, "PUBLISHED_SIMULATION")
        self.c.declare_ancestry_complete(fkb.key(), "src")
        reg = GL.GenerationRegistry(); wf = WF.GenerationAuthority(reg, {"MANIFEST_WRITER": {"w1"}, "FINALIZER": {"f1"}}, "TEST-LABELS-NOT-PRINCIPALS"); wf.write_manifest("w1", man("G1")); wf.finalize("f1", "G1", 10, "cert")
        dsr = DM.DatasetRegistry({"w"}, "TEST-GRANT-LABEL"); auth = DA.DatasetAuthority(dsr, reg)
        for d in ("D1", "D2"): dsr.register("w", ds(d)); auth.declare_union("w", d, ())
        gw = gw_main = cob.gateway; cat = {}                                                                                                   # the separated caller's own Gateway + final store
        def resolve(tag, bind, h1=None, h2=None):
            b = G.HealthBinding(FB, fkb.feature_version, I, I); self.c.associate_subject(fkb.key(), b, "assoc-" + tag); e = __import__("tests.trk_stage_a.test_r41_separated_caller", fromlist=["_entry"])._entry(fid=FB, ver=fkb.feature_version)
            health = self.c.gateway_health(fkb.key(), fkb.feature_version, 12, R("hl-" + tag), 11, binding=b, require_ancestry=True)
            return e, gw.resolve_window("ml-" + tag, FI("ML", bind, "XAUUSD", tag), e, I, I, 3, 20, health, consumer_h1=h1, context_h2=h2)
        def consume(e, o, tag, dsid, _gw=None, **k):
            gw = _gw or gw_main
            j = MI.MLIntegration.joins(self, e, "BIND-" + tag, dsid, "G1", reg.manifest_of("G1"), reg); cat[(e.feature_id.hex(), e.feature_version)] = ("d", "f", "g")
            return CP.MLConsumerPath(gateway=gw, final_store=gw.final_store, authority=auth, generations=reg, writer=wf, tables=T).consume("w", ds(dsid), e, o, "ml-" + tag, row_id="row-" + tag, generation_ref=R("gen"), generation_manifest_id="G1", event=ev(100), request_start_ts=100, joins=j, fence=10,
                                                                                                                              eligibility_reason=NONE_, exclusion_reason_for_missing=lambda x: EXCL, health=HF.ml_supplier(e, dsid), catalog_snapshot=cat or None, **k)
        route = GD.Route(); s = route.store(); h1 = CC.mlh1(); h1.update(REQUEST_ID="ml-C1", MANIFEST_OR_DATASET_BINDING_ID="BIND-C1"); h2 = route.bind(s, h1)["h2"]
        e, o = resolve("C1", "BIND-C1", h1, h2); self.assertIsInstance(o, G.Binding)                                                    # genuine delivered, context-pinned ML window
        good = consume(e, o, "C1", "D1", consumer_h1=h1, context_h2=h2); self.assertEqual(good.blockers, ()); self.assertTrue(good.usable_for_simulation); self.assertFalse(good.qualified)
        for kw, why in (({"consumer_h1": h1, "context_h2": None}, "CONTEXT_H2_REQUIRED_FOR_REQUESTED_CONTEXT"), ({"consumer_h1": h1, "context_h2": dict(h2, EVENT_RECORD_REFS=["E9"])}, "CONTEXT_NOT_THE_RESOLVED_ONES"),
                        ({"consumer_h1": dict(h1, REQUEST_ID="other"), "context_h2": h2}, "CONTEXT_CONTEXT_H1_REQUEST_ID_DIFFERS"), ({"consumer_h1": None, "context_h2": h2}, "CONTEXT_CONTEXT_H2_WITHOUT_H1_BINDING")):
            self.assertIn(why, consume(e, o, "C1", "D1", **kw).blockers, kw)                                                       # missing / mismatched / unbound context is DENIED on the actual consume path
        ib = gw.final_store.identity_of("ML", "ml-C1"); ga = gw.resolve_window("ml-C1b", ib, e, I, I, 3, 20, self.c.gateway_health(fkb.key(), fkb.feature_version, 12, R("hl-C1b"), 11, binding=G.HealthBinding(FB, fkb.feature_version, I, I), require_ancestry=True), consumer_h1=h1, context_h2=h2, alias_of_request_id="ml-C1")
        self.assertIs(ga, o)                                                                                                         # explicit alias: same identity, ORIGINAL unchanged H1/H2, original outcome object
        self.assertEqual(gw.context_readback("ml-C1b", ib, h1, h2, "ml-C1"), ()); self.assertEqual(gw.context_readback("ml-C1b", ib, h1, h2), ("CONTEXT_CONTEXT_H1_REQUEST_ID_DIFFERS",))
        for kw in ({}, {"consumer_h1": None, "context_h2": None}):
            self.assertIn("CONTEXT_PINNED_IDENTITY_REQUIRES_H1_AND_H2_READBACK", consume(e, o, "C1", "D1", **kw).blockers)       # R55 208: BOTH omitted on the actual ML consume of a context-pinned identity is DENIED
        self.assertFalse(consume(e, o, "C1", "D1").usable_for_simulation)
        # ---- RESTART: a NEW Gateway + a NEW DurableFinalResolutionStore instance over the SAME retained durable objects (one Python process; the dataset/generation/writer registries below are the SAME in-memory objects, not durable, and no OS worker is started)
        from stage_a.gateway import durable_final_store as DFS
        import tests.trk_stage_a.test_r38_composition as T38
        gw2 = T38._g(gw.status, self.c); gw2.final_store = DFS.DurableFinalResolutionStore(gw.final_store._o); gw2.final_store.recover(); ev0 = gw2.final_store.evaluations
        health2 = self.c.gateway_health(fkb.key(), fkb.feature_version, 12, R("hl-C1r"), 11, binding=G.HealthBinding(FB, fkb.feature_version, I, I), require_ancestry=True)
        o_r = gw2.resolve_window("ml-C1", FI("ML", "BIND-C1", "XAUUSD", "C1"), e, I, I, 3, 20, health2, consumer_h1=h1, context_h2=h2); self.assertEqual(gw2.final_store.evaluations, ev0)          # the stored outcome is returned, nothing re-evaluated
        again = consume(e, o_r, "C1", "D1", _gw=gw2, consumer_h1=h1, context_h2=h2); self.assertEqual(again.blockers, ()); self.assertTrue(again.usable_for_simulation)           # original context read back from the RECOVERED pin
        self.assertIn("CONTEXT_NOT_THE_RESOLVED_ONES", consume(e, o_r, "C1", "D1", _gw=gw2, consumer_h1=h1, context_h2=dict(h2, EVENT_RECORD_REFS=["E9"])).blockers)                      # a later correction cannot rewrite the same window after restart
        for kw in ({}, {"consumer_h1": h1}): self.assertTrue(consume(e, o_r, "C1", "D1", _gw=gw2, **kw).blockers, kw)                                                                    # missing context is denied on the restarted consume path
        hn = {k: v for k, v in CC.mlh1().items() if not k.startswith(("CONTEXT_", "SOURCE_AVAIL", "COVERAGE_", "EVENT_PRESENCE", "APPLICABILITY_"))}; hn.update(REQUEST_ID="ml-N1", MANIFEST_OR_DATASET_BINDING_ID="BIND-N1")
        en, on = resolve("N1", "BIND-N1", hn, None); self.assertEqual(gw.final_store.pin_of(gw.final_store.identity_of("ML", "ml-N1"))[-1]["CONTEXT"], None)       # genuine NOT_REQUESTED ML window: pin marker with CONTEXT=None
        for kw in ({}, {"consumer_h1": hn}): nr = consume(en, on, "N1", "D2", **kw); self.assertEqual(nr.blockers, ()); self.assertTrue(nr.usable_for_simulation)      # delivered with both omitted and with H1 only; no H2 fabricated
        eb, ob = resolve("B1", "BIND-B1"); base = consume(eb, ob, "B1", "D2"); self.assertEqual(base.blockers, ()); self.assertTrue(base.usable_for_simulation)   # unrelated BASE (no context args) stays delivered
        self.assertTrue(any(b.startswith("CONTEXT_") for b in consume(eb, ob, "B1", "D2", consumer_h1=dict(h1, REQUEST_ID="ml-B1", MANIFEST_OR_DATASET_BINDING_ID="BIND-B1"), context_h2=h2).blockers))   # a no-context window cannot be dressed with context
if __name__ == "__main__": unittest.main()
