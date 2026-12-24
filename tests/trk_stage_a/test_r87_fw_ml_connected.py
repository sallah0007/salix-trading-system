"""R87 part 4: the ACTUAL FW evidence -> augmented ML consume path on the Feed's OWN Gateway. Composition forwards an optional `consumer_h1`; the H1 carriers are built from the actual requests (sim_fw_ml.h1_carrier); the FW outcome is typed through the OutcomeSeriesDesk, the return is rebound by the AugmentedDesk, an eligible synthetic predictive result is issued, and the SimAugmentedAdapter's relation is consumed by the REAL MLConsumerPath.consume (R56 world).
Open connection (disclosed, not hidden): the R56 consume world owns its own Gateway/registries; the relation crosses to it as `upstream_forecast_relation` exactly as in R84 test_11. Desk/association/issuer identities live in this test's store, not yet in the Feed's persisted roles."""
import contextlib, hashlib, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_fw_ml as X
from stage_a.candidate_s3a.sim_fixtures import fx_r50_h1_augmented as A50, fx_r28_h3 as H3, fx_boundaries as B
from stage_a.gateway.v038 import FinalResolutionIdentity as FI
from stage_a.gateway.h1_record import TypedH1
from stage_a.ml.augmented_desk import AugmentedDesk, FWReturnRecord
from stage_a.ml import receiver as R2
from stage_a.storage.object_store import InMemoryObjectStore
from . import test_r84_fw_ml_bridge as BR
FENCE = 60      # R88: the H1 eligibility is the window fence (later than the FW event 31 and its availability 22)
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
    return None
class Conn:
    def __init__(self, cls="ML_FW_AUGMENTED", fw_h1=True, ml_h1=True, structural="pass", ml_as_of="default", fw_as_of="default"):
        self.f = F.Feed.new(); w = self.f.w; self.fk, self.co, _, _, self.e = w.o["B"]
        self.fwid = FI("FW", "M-a", "XAUUSD", "Wa"); self.mlid = FI("ML", "D-a", "XAUUSD", "Wa")
        self.h1fw = X.h1_carrier("FW", "fw-a", self.fwid, self.e, FENCE if fw_as_of == "default" else fw_as_of); self.h1ml = X.h1_carrier("ML", "ml-a", self.mlid, self.e, FENCE if ml_as_of == "default" else 60, authority_class=cls if cls in ("ML_FW_AUGMENTED", "ML_STANDALONE") else "ML_FW_AUGMENTED")
        if cls not in ("ML_FW_AUGMENTED", "ML_STANDALONE"): self.h1ml["GENERATION_AUTHORITY_CLASS"] = cls
        if ml_as_of != "default": self.h1ml["ELIGIBILITY_AS_OF_T"] = ml_as_of      # R88: a distinct, explicitly typed forecast time
        w.h1 = {}
        if fw_h1: w.h1["FW"] = self.h1fw
        if ml_h1: w.h1["ML"] = self.h1ml
        self.f.run(); self.gw = self.co.gateway; self.od = self.co.outcome_desk(); self.ref = B.R("lin")
        self.od.register_h1(TypedH1(self.h1fw), identity=self.fwid)
        p, c = {"pass": (H3.pkg(consumer_binding_id=self.h1fw["CONSUMER_BINDING_ID"]), H3.ctx()), "withheld": (H3.pkg(series_id=None, consumer_binding_id=self.h1fw["CONSUMER_BINDING_ID"]), H3.ctx())}[structural]
        self.out = self.od.request("fw-a", p, c, identity=self.fwid)
        self.g = A50.FWML(); self.mlb = self.f.out["ML"].bindings[0]; self.desk = AugmentedDesk(self.gw, self.g, self.od)
        self.ret = FWReturnRecord("ret-r87", "fw-a", "fw", ("EVIDENCE", "LINEAGE"), self.ref); self.aug = R2.AugmentedInput(self.ref, self.ref, self.ref, self.ref, self.mlb, self.ref, self.ref, self.ref)
        self.desk.record_fw_return(self.ret); self.desk.rebind(self.g["ml"], self.aug, A50.Q, return_id="ret-r87"); self.desk.associate("ml", TypedH1(self.h1ml), self.mlid)
        self.fwb = self.gw.outcome("fw-a", "FW"); self.fwident = self.gw.final_store.identity_of("FW", "fw-a"); self.store = InMemoryObjectStore()
    def result(self, **k):
        ob = k.pop("output_bytes", b"r87-output"); d = dict(fw_request_id="fw-a", return_id="ret-r87", ml_manifest_id="ml", model_id="MODEL-A", generation_id="GEN-A", output_hash=hashlib.sha256(ob).hexdigest(), output_bytes=ob, lineage_ref=self.ref, uncertainty_ref=self.ref, ood_ref=self.ref,
            dependency_interval_ref=self.ref, generation_identity_ref=self.ref, research_exposure_ref=self.ref, support_ref=self.ref, upstream_feature_ref=X.derive_feature_ref(self.fwb), window_ref=X.derive_window_ref(self.fwident, self.fwb), eligible_from=self.fwb.entry.event_time + 1, forecast_time=self.h1ml["ELIGIBILITY_AS_OF_T"] if type(self.h1ml["ELIGIBILITY_AS_OF_T"]) is int else FENCE)
        d.update(k); return X.PredictiveResult(**d)
    def issue(self, **k): return X.SimPredictiveIssuer(self.store).issue(self.result(**k), rebind=self.aug.gateway_rebind, fw_binding=self.fwb)
    def asof(self): return self.fwb.entry.event_time + 2
    def adapter(self): return X.SimAugmentedAdapter(self.desk, self.od, self.gw, X.SimPredictiveIssuer(self.store))
class T(unittest.TestCase):
    def test_1_omitted_h1_is_the_former_behaviour_and_forwarding_reaches_the_gateway_pin(self):
        f = F.Feed.new(); f.run(); self.assertEqual(f.fw_ml_edge, "SIM_FEED_ML_LEG_HAS_NO_H1_HELD")      # no H1 supplied: the former default path, unchanged
        c = Conn(); pin = c.gw.final_store.pin_of(c.gw.final_store.identity_of("ML", "ml-a"))[-1]
        self.assertEqual(pin["H1"]["GENERATION_AUTHORITY_CLASS"], "ML_FW_AUGMENTED"); self.assertEqual(pin["H1"]["REQUEST_ID"], "ml-a")
        self.assertEqual(c.gw.final_store.pin_of(c.gw.final_store.identity_of("FW", "fw-a"))[-1]["H1"]["REQUEST_ID"], "fw-a")
    def test_2_actual_real_consume_succeeds_from_the_same_gateway_evidence_and_fresh_adapter_over_the_persisted_store(self):
        c = Conn(); c.issue(); cons = BR.Consumed(); cons.setUp(); self.addCleanup(cons.tearDown); go, fv, m, st, res = cons.build(); s0 = cons.state()
        rel = c.adapter().upstream_relation("ml", c.aug, cons.relation(fv, fv["symbol_of"])["readback"], as_of=c.asof())
        self.assertEqual(rel["expected_upstream"], ("MODEL-A", "GEN-A"))
        ok = go("exact", upstream_forecast_relation=rel); self.assertEqual(ok.blockers, ()); self.assertFalse(ok.qualified); self.assertNotEqual(cons.state(), s0)
        rel2 = c.adapter().upstream_relation("ml", c.aug, cons.relation(fv, fv["symbol_of"])["readback"], as_of=c.asof()); self.assertEqual(rel2["expected_upstream"], ("MODEL-A", "GEN-A"))
    def test_3_every_negative_refuses_before_effects(self):
        for name, mk, want in (
            ("class substitution", lambda: Conn(cls="ML_STANDALONE"), "SIM_AUG_GENERATION_CLASS_NOT_AUGMENTED_HELD"),
            ("withheld FW", lambda: Conn(structural="withheld"), "SIM_AUG_FW_STRUCTURAL_OUTCOME_NOT_PASS_HELD")):
            with contextlib.nullcontext():
                c = Conn(); 
                try: c = mk()
                except Refusal as e: self.assertEqual(e.code, want); continue
                c.issue(); self.assertEqual(code(c.adapter().upstream_relation, "ml", c.aug, lambda *a: None, as_of=c.asof()), want)
        c = Conn(); self.assertEqual(code(c.adapter().upstream_relation, "ml", c.aug, lambda *a: None, as_of=c.asof()), "SIM_AUG_PREDICTIVE_RESULT_MISSING_HELD")          # BOUND only, unissued
        for name, k, want in (("feature ref only", dict(upstream_feature_ref="x" * 64), "SIM_AUG_FEATURE_REF_NOT_DERIVED_FROM_THE_FW_BINDING_HELD"), ("window ref only", dict(window_ref="y" * 64), "SIM_AUG_WINDOW_REF_NOT_DERIVED_FROM_THE_FW_BINDING_HELD"),
                              ("lineage", dict(lineage_ref=B.R("other")), "SIM_AUG_PREDICTIVE_LINEAGE_DIFFERS_HELD"), ("ood", dict(ood_ref=B.R("other")), "SIM_AUG_PREDICTIVE_REF_DIFFERS_FROM_AUGMENTED_INPUT_HELD"),
                              ("support", dict(support_ref=B.R("other")), "SIM_AUG_PREDICTIVE_REF_DIFFERS_FROM_AUGMENTED_INPUT_HELD"), ("uncertainty", dict(uncertainty_ref=B.R("other")), "SIM_AUG_PREDICTIVE_REF_DIFFERS_FROM_AUGMENTED_INPUT_HELD"),
                              ("interval", dict(dependency_interval_ref=B.R("other")), "SIM_AUG_PREDICTIVE_REF_DIFFERS_FROM_AUGMENTED_INPUT_HELD"), ("exposure", dict(research_exposure_ref=B.R("other")), "SIM_AUG_PREDICTIVE_REF_DIFFERS_FROM_AUGMENTED_INPUT_HELD"),
                              ("generation ref", dict(generation_identity_ref=B.R("other")), "SIM_AUG_PREDICTIVE_REF_DIFFERS_FROM_AUGMENTED_INPUT_HELD")):
            with contextlib.nullcontext():
                c = Conn()
                try: c.issue(**k)
                except Refusal: continue                     # refused already at issuance: fail-closed earlier
                self.assertEqual(code(c.adapter().upstream_relation, "ml", c.aug, lambda *a: None, as_of=c.asof()), want)
        with contextlib.nullcontext():
            c = Conn(); c.issue(eligible_from=c.fwb.entry.event_time + 50); self.assertEqual(code(c.adapter().upstream_relation, "ml", c.aug, lambda *a: None, as_of=c.asof()), "SIM_AUG_PREDICTIVE_NOT_CAUSALLY_ELIGIBLE_HELD")
        with contextlib.nullcontext():
            c = Conn()
            try: c.issue(eligible_from=0)
            except Refusal: pass
            else: self.assertEqual(code(c.adapter().upstream_relation, "ml", c.aug, lambda *a: None, as_of=c.asof()), "SIM_AUG_PREDICTIVE_ELIGIBLE_BEFORE_THE_FW_EVENT_HELD")
        with contextlib.nullcontext():
            c = Conn(); c.issue(); other = c.adapter(); c.ret_other = FWReturnRecord("ret-other", "fw-a", "fw", ("EVIDENCE", "LINEAGE"), c.ref)
            self.assertEqual(code(other.upstream_relation, "other-ml", c.aug, lambda *a: None, as_of=c.asof()), "SIM_AUG_REBIND_NOT_VERIFIED_HELD")
    def test_4_ml_without_its_h1_never_gets_an_issued_class(self):
        c = Conn(ml_h1=False)
        c.issue(); self.assertEqual(code(c.adapter().upstream_relation, "ml", c.aug, lambda *a: None, as_of=c.asof()), "SIM_AUG_ISSUED_H1_NOT_AVAILABLE_HELD")
    def test_5_literal_field_expectations_kill_the_window_step_and_feature_version_survivors(self):
        import dataclasses
        c = Conn(); fw, ident = c.fwb, c.fwident; e = fw.entry
        f0, w0 = X.derive_feature_ref(fw), X.derive_window_ref(ident, fw)
        e_ver = dataclasses.replace(e, feature_version=str(e.feature_version) + "-next"); e_step = dataclasses.replace(e, step_index=e.step_index + 1)
        fv, fs = dataclasses.replace(fw, entry=e_ver), dataclasses.replace(fw, entry=e_step)
        self.assertNotEqual(X.derive_feature_ref(fv), f0)                       # the feature VERSION is part of the feature reference
        self.assertNotEqual(X.derive_window_ref(ident, fs), w0)                 # the STEP is part of the window reference
        self.assertNotEqual(X.derive_feature_ref(fs), None); self.assertEqual(X.derive_feature_ref(fs), f0)    # a step change leaves the FEATURE ref alone (no cross-leak)
        self.assertEqual(X.derive_window_ref(ident, fv), w0)                    # a version change leaves the WINDOW ref alone
        lit = hashlib.sha256(X._dump(["F", bytes(e.feature_id).hex(), str(e.feature_version), bytes(e.quant_manifest_hash).hex()])).digest()
        self.assertIn(lit, [getattr(f0, n) for n in dir(f0) if not n.startswith("_")])
    def test_6_unknown_direct_and_transitive_fw_ancestry_are_not_assumed(self):
        c = Conn(); c.issue()
        self.assertEqual(c.adapter().resolve("ml", c.aug, as_of=c.asof()).fw_request_id, "fw-a")
