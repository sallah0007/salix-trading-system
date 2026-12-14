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
def rig(structural="pass"):
    t = A.Augmented("test_positive_return_recorded_then_rebind_verified_against_the_issued_binding_and_immutable_and_association_is_HELD"); gw, g, desk, ret, aug, ml = t.rig(issue_fw=False)
    p, c = {"pass": (pkg(), ctx()), "undetermined": (pkg(), ctx(authorized_segments=None)), "withheld": (pkg(series_id=None), ctx())}[structural]
    out = desk._od.request("fw-req", p, c, identity=FW_ID); desk.record_fw_return(ret); desk.rebind(g["ml"], aug, A.Q, return_id="ret1"); desk.associate("ml", TypedH1(A.mlh1()), ml)
    return gw, g, desk, ret, aug, ml, out
def result(ret, aug, **k):
    d = dict(fw_request_id=ret.fw_request_id, return_id=ret.return_id, ml_manifest_id="ml", model_id="MODEL-A", generation_id="GEN-A", output_hash="o1", lineage_ref=aug.fw_lineage_ref, uncertainty_ref=aug.uncertainty_ref, ood_ref=aug.ood_ref,
             dependency_interval_ref=aug.dependency_interval_ref, generation_identity_ref=aug.fw_generation_identity_ref, research_exposure_ref=aug.research_exposure_ref, support_ref=aug.support_ref); d.update(k); return X.PredictiveResult(**d)
def adapter(gw, desk, port): return X.SimAugmentedAdapter(desk, desk._od, gw, port)

class Bridge(unittest.TestCase):
    def test_1_baseline_bound_association_is_administrative_for_every_structural_status(self):
        seen = {}
        for s in ("pass", "undetermined", "withheld"):
            gw, g, desk, ret, aug, ml, out = rig(s); r = desk.result_for("ml"); seen[s] = (out.decision.status, out.delivered, r.verified, r.association)
        self.assertEqual(seen, {"pass": (H.PASS_STRUCTURAL, False, True, "BOUND"), "undetermined": (H.UNDETERMINED, False, True, "BOUND"), "withheld": (H.WITHHELD, False, True, "BOUND")})     # REPRODUCED (historical R50 scope): BOUND whatever the H3 status
    def test_2_resolved_evidence_needs_structural_pass_tracker_delivery_and_a_matching_predictive_result_and_is_never_qualified(self):
        gw, g, desk, ret, aug, ml, out = rig(); a = adapter(gw, desk, lambda rq, rid: result(ret, aug)); ev = a.resolve("ml", aug)
        self.assertEqual((ev.usable_for_simulation, ev.qualified, ev.model_id, ev.generation_id, ev.fw_request_id), (True, False, "MODEL-A", "GEN-A", "fw-req")); self.assertEqual(a.resolve("ml", aug), ev)
        for s, c in (("undetermined", "SIM_AUG_FW_STRUCTURAL_OUTCOME_NOT_PASS_HELD"), ("withheld", "SIM_AUG_FW_STRUCTURAL_OUTCOME_NOT_PASS_HELD")):
            gw2, g2, d2, r2, a2, ml2, o2 = rig(s); self.assertEqual(code(adapter(gw2, d2, lambda rq, rid: result(r2, a2)).resolve, "ml", a2), c, s)           # BOUND + verified + a predictive result still refuse
    def test_3_missing_or_refused_predictive_owner_is_held_and_no_fw_signal_is_read_directly(self):
        gw, g, desk, ret, aug, ml, out = rig()
        for port, c in ((lambda rq, rid: None, "SIM_AUG_PREDICTIVE_RESULT_MISSING_HELD"), (lambda rq, rid: {"model": "x"}, "SIM_AUG_PREDICTIVE_RESULT_MALFORMED_HELD"), (lambda rq, rid: 1 / 0, "SIM_AUG_PREDICTIVE_PORT_RAISED_HELD")): self.assertEqual(code(adapter(gw, desk, port).resolve, "ml", aug), c)
        self.assertEqual(code(X.SimAugmentedAdapter, desk, desk._od, gw, None), "SIM_AUG_ADAPTER_PART_MISSING_HELD")
    def test_4_swapped_stale_wrong_generation_and_mismatched_reference_results_refuse(self):
        gw, g, desk, ret, aug, ml, out = rig(); ref = B.R("other")
        cases = (dict(return_id="ret-other"), dict(fw_request_id="other-req"), dict(ml_manifest_id="mlX"), dict(lineage_ref=ref), dict(uncertainty_ref=ref), dict(ood_ref=ref), dict(dependency_interval_ref=ref), dict(generation_identity_ref=ref), dict(research_exposure_ref=ref), dict(support_ref=ref))
        want = ("SIM_AUG_PREDICTIVE_RESULT_FOR_ANOTHER_RETURN_HELD",) * 3 + ("SIM_AUG_PREDICTIVE_LINEAGE_DIFFERS_HELD",) + ("SIM_AUG_PREDICTIVE_REF_DIFFERS_FROM_AUGMENTED_INPUT_HELD",) * 6
        for k, c in zip(cases, want): self.assertEqual(code(adapter(gw, desk, lambda rq, rid, k=k: result(ret, aug, **k)).resolve, "ml", aug), c, k)
        self.assertEqual(code(lambda: result(ret, aug, model_id="")), "SIM_AUG_PREDICTIVE_RESULT_MALFORMED_HELD")
        flip = [result(ret, aug), result(ret, aug, generation_id="GEN-B")]; a = adapter(gw, desk, lambda rq, rid: flip.pop(0)); a.resolve("ml", aug); self.assertEqual(code(a.resolve, "ml", aug), "SIM_AUG_PREDICTIVE_RESULT_IMMUTABLE_HELD")     # a re-supplied different result never replaces the first
    def test_5_unknown_rebind_unverified_association_and_unissued_delivery_hold(self):
        t = A.Augmented("test_positive_return_recorded_then_rebind_verified_against_the_issued_binding_and_immutable_and_association_is_HELD"); gw, g, desk, ret, aug, ml = t.rig(issue_fw=False)
        a = adapter(gw, desk, lambda rq, rid: result(ret, aug)); self.assertEqual(code(a.resolve, "ml", aug), "SIM_AUG_REBIND_NOT_VERIFIED_HELD")                          # nothing recorded
        desk._od.request("fw-req", pkg(), ctx(), identity=FW_ID); desk.record_fw_return(ret); desk.rebind(g["ml"], aug, A.Q, return_id="ret1"); self.assertEqual(code(a.resolve, "ml", aug), "SIM_AUG_ASSOCIATION_NOT_BOUND_HELD")      # verified rebind, association still HELD
        desk.associate("ml", TypedH1(A.mlh1()), ml); self.assertTrue(a.resolve("ml", aug).usable_for_simulation); self.assertEqual(code(a.resolve, "ml", "x"), "SIM_AUG_INPUT_MALFORMED_HELD")
    def test_6_explicit_standalone_rejects_fw_ancestry_and_a_neutral_control_passes(self):
        fw = M("fw", "FW", (b"a",)); neutral = M("n", "ML", (b"a",)); direct = M("d", "ML", (b"a",), derived_from="fw"); trans = M("t", "ML", (b"a",), derived_from="d"); unk = M("u", "ML", (b"a",), derived_from="nope")
        g = {"fw": fw, "n": neutral, "d": direct, "t": trans, "u": unk}
        self.assertIsInstance(R.check_standalone(neutral, A.Q, g, "ML_STANDALONE"), R.StandaloneCheck)                                                         # neutral control passes (structural lane, never qualified)
        self.assertEqual((code(R.check_standalone, direct, A.Q, g, "ML_STANDALONE"), code(R.check_standalone, trans, A.Q, g, "ML_STANDALONE"), code(R.check_standalone, unk, A.Q, g, "ML_STANDALONE")), ("HIDDEN_FW_ANCESTRY", "HIDDEN_FW_ANCESTRY", "DERIVED_FROM_UNRESOLVED"))              # direct, transitive, unknown (held, never read as no ancestry)
        self.assertEqual(code(R.check_standalone, neutral, A.Q, g, "ML_STANDALONE", edges=[("n", "learned", R.CONTENT_CARRYING)], taint_sources=("learned",)), "HIDDEN_FW_ANCESTRY")        # a learned FW source reached through a content edge
        self.assertEqual(code(R.require_standalone_qualified, R.check_standalone(neutral, A.Q, g, "ML_STANDALONE")), "UNION_CLOSURE_COMPLETENESS_UNPROVEN")
        # the adapter itself never treats a standalone manifest as augmented: a manifest with no FW ancestry cannot be rebound at all
        gw, g2, desk, ret, aug, ml, out = rig(); self.assertEqual(code(desk.rebind, neutral, aug, A.Q, return_id="ret1"), "AUGMENTED_RETURN_FOR_DIFFERENT_FW_MANIFEST")

class Consumed(LP.LearnedProducerConsumer):
    """the REAL MLConsumerPath.consume on the R56 world; its inherited tests are nulled"""
for _n in [n for n in dir(Consumed) if n.startswith("test_")]: setattr(Consumed, _n, None)
del _n
Consumed.runTest = lambda self: None

class RealConsume(unittest.TestCase):
    def setUp(self):
        self.c = Consumed(); self.c.setUp(); self.addCleanup(self.c.tearDown)
    def test_7_resolved_relation_consumes_with_effects_and_made_up_ids_on_both_sides_no_longer_pass(self):
        c = self.c; go, fv, m, st, res = c.build(); so = fv["symbol_of"]; s0 = c.state(); gw, g, desk, ret, aug, ml, out = rig()
        rel_ok = adapter(gw, desk, lambda rq, rid: result(ret, aug)).upstream_relation("ml", aug, c.relation(fv, so)["readback"])
        self.assertEqual(rel_ok["expected_upstream"], ("MODEL-A", "GEN-A"))
        ok = go("exact", upstream_forecast_relation=rel_ok); self.assertEqual(ok.blockers, ()); self.assertFalse(ok.qualified); self.assertNotEqual(c.state(), s0)                    # real consume: the effect exists, still NOT qualified
        c2 = Consumed(); c2.setUp(); self.addCleanup(c2.tearDown); go2, fv2, m2, st2, res2 = c2.build(); s2 = c2.state()
        made_up = lambda rq, rid: result(ret, aug, model_id="MADE-UP-MODEL", generation_id="made-up-generation")
        legacy = go2("exact", upstream_forecast_relation=dict(readback=c2.relation(fv2, fv2["symbol_of"], record_up=("MADE-UP-MODEL", "made-up-generation"))["readback"], expected_upstream=("MADE-UP-MODEL", "made-up-generation")))
        self.assertEqual(legacy.blockers, ()); self.assertNotEqual(c2.state(), s2)                                                                       # REPRODUCED (legacy shortcut, labelled): both sides made up -> no blocker, state changed, not qualified
        c3 = Consumed(); c3.setUp(); self.addCleanup(c3.tearDown); go3, fv3, m3, st3, res3 = c3.build(); s3 = c3.state()
        rel = adapter(gw, desk, made_up).upstream_relation("ml", aug, c3.relation(fv3, fv3["symbol_of"])["readback"])                              # the resolved pair is made up: the stored record (MODEL-A) differs
        b = go3("exact", upstream_forecast_relation=rel); self.assertEqual(b.blockers, ("UPSTREAM_FORECAST_RELATION_UPSTREAM_DIFFERS_FROM_EXPECTED",)); self.assertEqual(c3.state(), s3)       # refused BEFORE effects
        c4 = Consumed(); c4.setUp(); self.addCleanup(c4.tearDown); go4, fv4, m4, st4, res4 = c4.build(); s4 = c4.state()
        gw5, g5, d5, r5, a5, ml5, o5 = rig("withheld"); self.assertEqual(code(adapter(gw5, d5, lambda rq, rid: result(r5, a5)).upstream_relation, "ml", a5, c4.relation(fv4, fv4["symbol_of"])["readback"]), "SIM_AUG_FW_STRUCTURAL_OUTCOME_NOT_PASS_HELD"); self.assertEqual(c4.state(), s4)
if __name__ == "__main__": unittest.main()
