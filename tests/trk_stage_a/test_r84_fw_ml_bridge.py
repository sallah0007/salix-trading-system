"""R84 item 4 (SIM; CODER_AUTHORED_EXECUTION): FW evidence bridged to ML through `sim_fw_ml.SimAugmentedAdapter` on the R50 augmented rig (real OutcomeSeriesDesk, real AugmentedDesk, real Gateway-issued FW and ML Bindings, real H1 association) and the REAL `MLConsumerPath.consume` on the R56 learned-producer world (the two fixture worlds are joined ONLY by the adapter's relation: no repository module relates an FW outcome to an UPSTREAM_MODEL_ID). BASELINE (R83 legacy) is reproduced where it is a historical characterisation."""
import dataclasses, unittest
from stage_a.errors import Refusal
from stage_a.fw import outcome_desk as OD
from stage_a.fw.lanes import ConsumerManifest as M
from stage_a.gateway.v038 import FinalResolutionIdentity as FI
from stage_a.gateway.h1_record import TypedH1
from stage_a.gateway import outcome_series as H
from stage_a.ml import receiver as R
from stage_a.ml.augmented_desk import AugmentedDesk
from stage_a.candidate_s3a import sim_fw_ml as X
from . import test_r50_h1_augmented as A, test_boundaries as B, test_r56_learned_producer_consumer as LP
from .test_r28_h3 import pkg, ctx

code = A.code
FW_ID = FI("FW", "M1", "XAUUSD", "W1")
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.fw import outcome_desk as OD2
from stage_a.gateway.v038 import FinalResolutionStore
from stage_a.ml.augmented_desk import FWReturnRecord
from stage_a.ml import receiver as R2
from .test_boundaries import _gw, _health, _entry, I
AUGCLS = "ML_FW_AUGMENTED"
def rig(structural="pass", cls=AUGCLS, associate=True, ml_as_of=100):
    """R85: the ML request is resolved WITH its H1 (so the Gateway pin holds the ISSUED class); a FW return is recorded and rebound through the real desk"""
    gw = _gw(avail=9); gw.final_store = FinalResolutionStore(); ref = B.R("lin"); g = A.FWML(); od = OD2.OutcomeSeriesDesk(gw); fw = FW_ID
    fwh = A.h1(REQUEST_ID="fw-req", ELIGIBILITY_AS_OF_T=ml_as_of); gw.resolve_window("fw-req", fw, _entry(), I, I, 3, 10, _health(), consumer_h1=fwh); od.register_h1(TypedH1(fwh), identity=fw)      # R89: the FW pin carries the window time the ML forecast time must agree with
    p, c = {"pass": (pkg(), ctx()), "undetermined": (pkg(), ctx(authorized_segments=None)), "withheld": (pkg(series_id=None), ctx())}[structural]
    out = od.request("fw-req", p, c, identity=fw)
    ml = FI("ML", "MM1", "XAUUSD", "W2"); h = A.mlh1(GENERATION_AUTHORITY_CLASS=cls, ELIGIBILITY_AS_OF_T=ml_as_of); bd = gw.resolve_window("ml-rq", ml, _entry(), I, I, 3, 10, _health(), consumer_h1=h)
    gw._fd = X.SimForecastDecisions(InMemoryObjectStore()); gw._fd.record("ml-rq", bd, ml_as_of)      # R90: explicit SIM decision record, written once, bound to the issued binding
    desk = AugmentedDesk(gw, g, od); ret = FWReturnRecord("ret1", "fw-req", "fw", ("EVIDENCE", "LINEAGE"), ref); aug = R2.AugmentedInput(ref, ref, ref, ref, bd, ref, ref, ref)
    desk.record_fw_return(ret); desk.rebind(g["ml"], aug, A.Q, return_id="ret1")
    if associate: desk.associate("ml", TypedH1(h), ml)
    return gw, g, desk, ret, aug, ml, out
def result(ret, aug, **k):
    ob = k.pop("output_bytes", b"synthetic-output-1"); import hashlib
    d = dict(fw_request_id=ret.fw_request_id, return_id=ret.return_id, ml_manifest_id="ml", model_id="MODEL-A", generation_id="GEN-A", output_hash=hashlib.sha256(ob).hexdigest(), output_bytes=ob, lineage_ref=aug.fw_lineage_ref, uncertainty_ref=aug.uncertainty_ref, ood_ref=aug.ood_ref,
             dependency_interval_ref=aug.dependency_interval_ref, generation_identity_ref=aug.fw_generation_identity_ref, research_exposure_ref=aug.research_exposure_ref, support_ref=aug.support_ref, upstream_feature_ref=X.derive_feature_ref(FWB[0]), window_ref=X.derive_window_ref(FWID[0], FWB[0]), eligible_from=10, forecast_time=100); d.update(k); return X.PredictiveResult(**d)
def issuer(store=None): return X.SimPredictiveIssuer(store if store is not None else InMemoryObjectStore())
FWB, FWID = [None], [None]
def issued(iss, gw, ret, aug, **k):
    FWB[0] = gw.outcome("fw-req", "FW"); FWID[0] = gw.final_store.identity_of("FW", "fw-req")
    return iss.issue(result(ret, aug, **k), rebind=aug.gateway_rebind, fw_binding=FWB[0])
def adapter(gw, desk, iss): return X.SimAugmentedAdapter(desk, desk._od, gw, iss, getattr(gw, "_fd", None))      # R90: this fixture world has a fence (10) different from its forecast time, so its explicit decision record travels on the gateway object
AS_OF = 12

class Bridge(unittest.TestCase):
    def test_1_baseline_bound_association_is_administrative_for_every_structural_status(self):
        seen = {}
        for s in ("pass", "undetermined", "withheld"):
            gw, g, desk, ret, aug, ml, out = rig(s); r = desk.result_for("ml"); seen[s] = (out.decision.status, out.delivered, r.verified, r.association)
        self.assertEqual(seen, {"pass": (H.PASS_STRUCTURAL, False, True, "BOUND"), "undetermined": (H.UNDETERMINED, False, True, "BOUND"), "withheld": (H.WITHHELD, False, True, "BOUND")})     # REPRODUCED (historical R50 scope): BOUND whatever the H3 status
    def test_2_resolved_evidence_needs_structural_pass_tracker_delivery_a_persisted_issuance_and_is_never_qualified(self):
        gw, g, desk, ret, aug, ml, out = rig(); iss = issuer(); issued(iss, gw, ret, aug); a = adapter(gw, desk, iss); ev = a.resolve("ml", aug, as_of=AS_OF)
        self.assertEqual((ev.usable_for_simulation, ev.qualified, ev.model_id, ev.generation_id, ev.fw_request_id), (True, False, "MODEL-A", "GEN-A", "fw-req")); self.assertEqual(a.resolve("ml", aug, as_of=AS_OF), ev)
        for s in ("undetermined", "withheld"):
            gw2, g2, d2, r2, a2, ml2, o2 = rig(s); i2 = issuer(); issued(i2, gw2, r2, a2); self.assertEqual(code(adapter(gw2, d2, i2).resolve, "ml", a2, as_of=AS_OF), "SIM_AUG_FW_STRUCTURAL_OUTCOME_NOT_PASS_HELD", s)           # BOUND + verified + an issuance still refuse
    def test_3_missing_unissued_or_forged_predictive_results_are_held_and_no_fw_signal_is_read_directly(self):
        gw, g, desk, ret, aug, ml, out = rig(); iss = issuer()
        self.assertEqual(code(adapter(gw, desk, iss).resolve, "ml", aug, as_of=AS_OF), "SIM_AUG_PREDICTIVE_RESULT_MISSING_HELD")                                  # nothing issued: the FW signal is never read directly
        for bad in (None, lambda rq, rid: result(ret, aug), InMemoryObjectStore()): self.assertEqual(code(X.SimAugmentedAdapter, desk, desk._od, gw, bad), "SIM_AUG_ADAPTER_PART_MISSING_HELD")     # a bare callable or store is not an issuer
        class Boom(InMemoryObjectStore):
            def get(self, key): raise OSError("down")
        self.assertEqual(code(adapter(gw, desk, X.SimPredictiveIssuer(Boom())).resolve, "ml", aug, as_of=AS_OF), "SIM_AUG_ISSUER_STORE_FAILED_HELD")
        class Forge(X.SimPredictiveIssuer):
            def lookup(self, rq, rid): return X.IssuedPredictive(result(ret, aug), "f" * 64, "e" * 64)                                                          # an UNPERSISTED, well-typed issuance
            def is_persisted(self, i): return super().is_persisted(i)
        self.assertEqual(code(adapter(gw, desk, Forge(InMemoryObjectStore())).resolve, "ml", aug, as_of=AS_OF), "SIM_AUG_PREDICTIVE_RESULT_NOT_PERSISTED_HELD")
        self.assertEqual(code(lambda: result(ret, aug, model_id="")), "SIM_AUG_PREDICTIVE_RESULT_MALFORMED_HELD"); self.assertEqual(code(lambda: result(ret, aug, output_hash="0" * 64)), "SIM_AUG_PREDICTIVE_OUTPUT_HASH_DIFFERS_HELD")
        self.assertEqual(code(lambda: result(ret, aug, output_bytes=b"")), "SIM_AUG_PREDICTIVE_RESULT_MALFORMED_HELD"); self.assertEqual(code(lambda: result(ret, aug, eligible_from=True)), "SIM_AUG_PREDICTIVE_RESULT_MALFORMED_HELD")
    def test_4_swapped_stale_and_mismatched_reference_results_refuse(self):
        ref = B.R("other")
        cases = (dict(return_id="ret-other"), dict(fw_request_id="other-req"), dict(ml_manifest_id="mlX"), dict(lineage_ref=ref), dict(uncertainty_ref=ref), dict(ood_ref=ref), dict(dependency_interval_ref=ref), dict(generation_identity_ref=ref), dict(research_exposure_ref=ref), dict(support_ref=ref))
        want = ("SIM_AUG_PREDICTIVE_RESULT_MISSING_HELD",) + ("SIM_AUG_PREDICTIVE_RESULT_FOR_ANOTHER_RETURN_HELD",) * 2 + ("SIM_AUG_PREDICTIVE_LINEAGE_DIFFERS_HELD",) + ("SIM_AUG_PREDICTIVE_REF_DIFFERS_FROM_AUGMENTED_INPUT_HELD",) * 6
        for k, c in zip(cases, want):
            gw, g, desk, ret, aug, ml, out = rig(); iss = issuer(); issued(iss, gw, ret, aug, **k); self.assertEqual(code(adapter(gw, desk, iss).resolve, "ml", aug, as_of=AS_OF), c, k)
    def test_5_the_first_issuance_is_immutable_persisted_and_seen_by_fresh_adapters_and_a_restart(self):
        gw, g, desk, ret, aug, ml, out = rig(); store = InMemoryObjectStore(); i1 = issuer(store); issued(i1, gw, ret, aug)
        self.assertEqual(code(i1.issue, result(ret, aug, model_id="MODEL-X"), rebind=aug.gateway_rebind, fw_binding=FWB[0]), "SIM_AUG_PREDICTIVE_RESULT_IMMUTABLE_HELD")                       # REPRODUCED R84: fresh adapters accepted MODEL-A then MODEL-X; now the second issuance refuses
        for _ in range(2):
            fresh = adapter(gw, desk, issuer(store)); ev = fresh.resolve("ml", aug, as_of=AS_OF); self.assertEqual((ev.model_id, ev.generation_id), ("MODEL-A", "GEN-A"))           # a fresh adapter AND a fresh issuer over the same durable store
        self.assertEqual(code(issuer().issue, result(ret, aug), rebind=aug.gateway_rebind, fw_binding=FWB[0]), None)                                                           # a DIFFERENT store is a different world: its own first issuance
        self.assertEqual(code(adapter(gw, desk, issuer()).resolve, "ml", aug, as_of=AS_OF), "SIM_AUG_PREDICTIVE_RESULT_MISSING_HELD")
    def test_6_a_standalone_generation_class_is_never_augmented_evidence(self):
        gw, g, desk, ret, aug, ml, out = rig(cls="ML_STANDALONE"); self.assertEqual(desk.result_for("ml").association, "BOUND")                                       # REPRODUCED R84: BOUND under ML_STANDALONE
        iss = issuer(); issued(iss, gw, ret, aug); self.assertEqual(code(adapter(gw, desk, iss).resolve, "ml", aug, as_of=AS_OF), "SIM_AUG_GENERATION_CLASS_NOT_AUGMENTED_HELD")
        gw2, g2, d2, r2, a2, ml2, o2 = rig(); i2 = issuer(); issued(i2, gw2, r2, a2); self.assertTrue(adapter(gw2, d2, i2).resolve("ml", a2, as_of=AS_OF).usable_for_simulation)      # positive control: explicit augmented class
    def test_7_the_rebind_must_be_the_exact_gateway_issued_content_and_an_in_place_edit_is_caught_and_undone(self):
        gw, g, desk, ret, aug, ml, out = rig(); iss = issuer(); issued(iss, gw, ret, aug); a = adapter(gw, desk, iss); good = a.resolve("ml", aug, as_of=AS_OF)
        e = aug.gateway_rebind.entry; old = e.step_index; object.__setattr__(e, "step_index", 444)
        try: self.assertEqual(code(a.resolve, "ml", aug, as_of=AS_OF), "SIM_AUG_REBIND_CONTENT_DIFFERS_FROM_ISSUANCE_HELD")                                                # REPRODUCED R84: step 444 passed
        finally: object.__setattr__(e, "step_index", old)
        self.assertEqual(a.resolve("ml", aug, as_of=AS_OF), good)                                                                                                    # restoration
        other = dataclasses.replace(aug, gateway_rebind=dataclasses.replace(aug.gateway_rebind, entry=dataclasses.replace(e, step_index=444)))
        self.assertEqual(code(a.resolve, "ml", other, as_of=AS_OF), "SIM_AUG_REBIND_NOT_THE_GATEWAY_ISSUED_ONE_HELD")                                                  # a look-alike Binding is not the issued object
        self.assertEqual(code(a.resolve, "ml", dataclasses.replace(aug, gateway_rebind=gw.outcome("fw-req", "FW")), as_of=AS_OF), "SIM_AUG_REBIND_NOT_THE_GATEWAY_ISSUED_ONE_HELD")
    def test_8_causal_eligibility_is_checked_against_a_supplied_as_of(self):
        gw, g, desk, ret, aug, ml, out = rig(); iss = issuer(); issued(iss, gw, ret, aug, eligible_from=11); a = adapter(gw, desk, iss)
        self.assertEqual(code(a.resolve, "ml", aug), "SIM_AUG_CAUSAL_AS_OF_NOT_SUPPLIED_HELD"); self.assertEqual(code(a.resolve, "ml", aug, as_of=10), "SIM_AUG_PREDICTIVE_NOT_CAUSALLY_ELIGIBLE_HELD"); self.assertTrue(a.resolve("ml", aug, as_of=11).usable_for_simulation)
    def test_9_unknown_rebind_unverified_association_and_unissued_delivery_hold_and_the_owning_lookup_is_public(self):
        t = A.Augmented("test_positive_return_recorded_then_rebind_verified_against_the_issued_binding_and_immutable_and_association_is_HELD"); gw, g, desk, ret, aug, ml = t.rig(issue_fw=False)
        a = adapter(gw, desk, issuer()); self.assertEqual(code(a.resolve, "ml", aug, as_of=AS_OF), "SIM_AUG_REBIND_NOT_VERIFIED_HELD")                                    # nothing recorded
        gw2, g2, d2, r2, a2, ml2, o2 = rig(associate=False); i2 = issuer(); issued(i2, gw2, r2, a2); self.assertEqual(code(adapter(gw2, d2, i2).resolve, "ml", a2, as_of=AS_OF), "SIM_AUG_ASSOCIATION_NOT_BOUND_HELD")
        gw3, g3, d3, r3, a3, ml3, o3 = rig(); i3 = issuer(); issued(i3, gw3, r3, a3); self.assertEqual(code(adapter(gw3, d3, i3).resolve, "ml", "x", as_of=AS_OF), "SIM_AUG_INPUT_MALFORMED_HELD")
        class Bare:
            def result_for(self, m): return d3.result_for(m)
        self.assertEqual(code(X.SimAugmentedAdapter(Bare(), d3._od, gw3, i3).resolve, "ml", a3, as_of=AS_OF), "SIM_AUG_OWNING_RETURN_LOOKUP_MISSING_HELD")               # no public lookup => held, never the private store
        self.assertIs(d3.return_record("ret1"), r3); self.assertIsNone(d3.return_record("nope"))
        import inspect; self.assertNotIn("._ret", inspect.getsource(X))
    def test_10_explicit_standalone_rejects_fw_ancestry_and_a_neutral_control_passes(self):
        fw = M("fw", "FW", (b"a",)); neutral = M("n", "ML", (b"a",)); direct = M("d", "ML", (b"a",), derived_from="fw"); trans = M("t", "ML", (b"a",), derived_from="d"); unk = M("u", "ML", (b"a",), derived_from="nope")
        g = {"fw": fw, "n": neutral, "d": direct, "t": trans, "u": unk}
        self.assertIsInstance(R.check_standalone(neutral, A.Q, g, "ML_STANDALONE"), R.StandaloneCheck)                                                         # neutral control passes (structural lane, never qualified)
        self.assertEqual((code(R.check_standalone, direct, A.Q, g, "ML_STANDALONE"), code(R.check_standalone, trans, A.Q, g, "ML_STANDALONE"), code(R.check_standalone, unk, A.Q, g, "ML_STANDALONE")), ("HIDDEN_FW_ANCESTRY", "HIDDEN_FW_ANCESTRY", "DERIVED_FROM_UNRESOLVED"))
        self.assertEqual(code(R.check_standalone, neutral, A.Q, g, "ML_STANDALONE", edges=[("n", "learned", R.CONTENT_CARRYING)], taint_sources=("learned",)), "HIDDEN_FW_ANCESTRY")
        self.assertEqual(code(R.require_standalone_qualified, R.check_standalone(neutral, A.Q, g, "ML_STANDALONE")), "UNION_CLOSURE_COMPLETENESS_UNPROVEN")
        gw, g2, desk, ret, aug, ml, out = rig(); self.assertEqual(code(desk.rebind, neutral, aug, A.Q, return_id="ret1"), "AUGMENTED_RETURN_FOR_DIFFERENT_FW_MANIFEST")        # a manifest with no FW ancestry cannot be rebound at all

class Consumed(LP.LearnedProducerConsumer):
    """the REAL MLConsumerPath.consume on the R56 world; its inherited tests are nulled"""
for _n in [n for n in dir(Consumed) if n.startswith("test_")]: setattr(Consumed, _n, None)
del _n
Consumed.runTest = lambda self: None

class RealConsume(unittest.TestCase):
    def setUp(self):
        self.c = Consumed(); self.c.setUp(); self.addCleanup(self.c.tearDown)
    def test_11_a_persisted_augmented_issuance_consumes_with_effects_and_made_up_ids_on_both_sides_no_longer_pass(self):
        c = self.c; go, fv, m, st, res = c.build(); so = fv["symbol_of"]; s0 = c.state(); gw, g, desk, ret, aug, ml, out = rig(); store = InMemoryObjectStore(); issued(issuer(store), gw, ret, aug)
        rel_ok = adapter(gw, desk, issuer(store)).upstream_relation("ml", aug, c.relation(fv, so)["readback"], as_of=AS_OF)                                           # a FRESH adapter and issuer over the persisted store
        self.assertEqual(rel_ok["expected_upstream"], ("MODEL-A", "GEN-A"))
        ok = go("exact", upstream_forecast_relation=rel_ok); self.assertEqual(ok.blockers, ()); self.assertFalse(ok.qualified); self.assertNotEqual(c.state(), s0)                    # real consume: the effect exists, still NOT qualified
        c2 = Consumed(); c2.setUp(); self.addCleanup(c2.tearDown); go2, fv2, m2, st2, res2 = c2.build(); s2 = c2.state()
        legacy = go2("exact", upstream_forecast_relation=dict(readback=c2.relation(fv2, fv2["symbol_of"], record_up=("MADE-UP-MODEL", "made-up-generation"))["readback"], expected_upstream=("MADE-UP-MODEL", "made-up-generation")))
        self.assertEqual(legacy.blockers, ()); self.assertNotEqual(c2.state(), s2)                                                                       # REPRODUCED (legacy shortcut, labelled): both sides made up -> no blocker, state changed, not qualified
        c3 = Consumed(); c3.setUp(); self.addCleanup(c3.tearDown); go3, fv3, m3, st3, res3 = c3.build(); s3 = c3.state()
        self.assertEqual(code(adapter(gw, desk, issuer()).upstream_relation, "ml", aug, c3.relation(fv3, fv3["symbol_of"], record_up=("MADE-UP-MODEL", "made-up-generation"))["readback"], as_of=AS_OF), "SIM_AUG_PREDICTIVE_RESULT_MISSING_HELD"); self.assertEqual(c3.state(), s3)     # the SAME two matching unissued strings never pass through the SIM adapter
        gw4, g4, d4, r4, a4, ml4, o4 = rig(); i4 = issuer(); issued(i4, gw4, r4, a4, model_id="MADE-UP-MODEL", generation_id="made-up-generation")
        c4 = Consumed(); c4.setUp(); self.addCleanup(c4.tearDown); go4, fv4, m4, st4, res4 = c4.build(); s4 = c4.state()
        rel = adapter(gw4, d4, i4).upstream_relation("ml", a4, c4.relation(fv4, fv4["symbol_of"])["readback"], as_of=AS_OF)                                            # DELIBERATELY issued synthetic result, but the stored record says MODEL-A
        b = go4("exact", upstream_forecast_relation=rel); self.assertEqual(b.blockers, ("UPSTREAM_FORECAST_RELATION_UPSTREAM_DIFFERS_FROM_EXPECTED",)); self.assertEqual(c4.state(), s4)       # refused BEFORE effects
        c5 = Consumed(); c5.setUp(); self.addCleanup(c5.tearDown); go5, fv5, m5, st5, res5 = c5.build(); s5 = c5.state()
        gw5, g5, d5, r5, a5, ml5, o5 = rig("withheld"); i5 = issuer(); issued(i5, gw5, r5, a5)
        self.assertEqual(code(adapter(gw5, d5, i5).upstream_relation, "ml", a5, c5.relation(fv5, fv5["symbol_of"])["readback"], as_of=AS_OF), "SIM_AUG_FW_STRUCTURAL_OUTCOME_NOT_PASS_HELD"); self.assertEqual(c5.state(), s5)
if __name__ == "__main__": unittest.main()
