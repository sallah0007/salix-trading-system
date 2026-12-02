"""R56 Stage 2 (Root225 Binding 6-10 walk): Composer Binding V1 s8 - COMPLETED_CONTAINING_T may not be used as causal decision input. Pre-fix: the intake report only echoed 'DECLARED:<value>' and a package declaring it was not refused for that reason."""
import copy, unittest
from stage_a.tracker.quant_intake_adapter import admit
from .fixtures import package, SIM_CONF

def _failed(cs):
    base = package(); idf = copy.deepcopy(base.identity_fields); idf["completion_semantics"] = cs
    return admit(package(identity_fields=idf), conformance=SIM_CONF, accepted_fit_generations={}).failed

class CompletedContainingT(unittest.TestCase):
    def test_named_token_is_refused_as_causal_input(self):
        self.assertIn(("BUILD_CONFORMANCE", "COMPLETED_CONTAINING_T_NOT_CAUSAL_INPUT"), _failed("COMPLETED_CONTAINING_T"))
    def test_declared_causal_semantics_is_not_refused_for_that_reason(self):
        self.assertNotIn(("BUILD_CONFORMANCE", "COMPLETED_CONTAINING_T_NOT_CAUSAL_INPUT"), _failed("LAST_COMPLETED_BEFORE_T"))
    def test_near_miss_strings_are_not_the_named_token(self):
        for v in ("completed_containing_t", "COMPLETED_CONTAINING_T ", "COMPLETED_CONTAINING_T2"):
            self.assertNotIn(("BUILD_CONFORMANCE", "COMPLETED_CONTAINING_T_NOT_CAUSAL_INPUT"), _failed(v), v)
if __name__ == "__main__": unittest.main()


from tests.trk_stage_a.fixtures import Rig, SIM_CONF
from stage_a.tracker.quant_intake_adapter import admit as _admit
from tracker_component.order import ConstructionOrder

def _world(cs):
    base = package(); idf = copy.deepcopy(base.identity_fields); idf["completion_semantics"] = cs
    p = package(identity_fields=idf); rig = Rig()
    own = _admit(p, conformance=SIM_CONF, accepted_fit_generations={})                    # Root229: the two completion declarations derive DIFFERENT subject keys; each world's order is issued against its OWN derived subject
    assert own.subject_key
    rig.claims.issue_order(ConstructionOrder(p.order_id, own.subject_key, "SRC-BINDING-1", "MANAGER"))
    return rig, p

class ThroughThePipeline(unittest.TestCase):
    def test_allowed_declared_completion_is_accepted(self):
        rig, p = _world("LAST_COMPLETED_BEFORE_T"); o = rig.pipe.run(p)
        self.assertTrue(o.accepted_ok); self.assertEqual(o.report["COMPLETION_SEMANTICS_VERDICT"], "DECLARED:LAST_COMPLETED_BEFORE_T"); self.assertEqual(o.report["OUTCOME_INFORMATION_ACCESS_VERDICT"], "PASS_ON_SUPPLIED_CONFORMANCE_EVIDENCE")
    def test_forbidden_token_is_refused_before_claim_certification_materialization_acceptance(self):
        rig, p = _world("COMPLETED_CONTAINING_T"); before = rig.claims.lineage(p.order_id, p.request_id); o = rig.pipe.run(p)
        self.assertFalse(o.accepted_ok); self.assertIn(("BUILD_CONFORMANCE", "COMPLETED_CONTAINING_T_NOT_CAUSAL_INPUT"), o.failures)
        self.assertEqual(o.report["COMPLETION_SEMANTICS_VERDICT"], "FAIL:COMPLETED_CONTAINING_T_NOT_CAUSAL_INPUT")
        self.assertIsNone(o.accepted); self.assertIsNone(o.materialization); self.assertIsNone(o.certification)
        self.assertEqual(rig.claims.lineage(p.order_id, p.request_id), before)                    # no claim reserved/consumed by the refused attempt
    def test_same_world_restoration_after_refusal(self):
        rig, p = _world("COMPLETED_CONTAINING_T"); self.assertFalse(rig.pipe.run(p).accepted_ok)
        good = package(request_id=p.request_id, attempt_id="ATT-2", order_id="ORD-2")
        rig.claims.issue_order(ConstructionOrder(good.order_id, _admit(good, conformance=SIM_CONF, accepted_fit_generations={}).subject_key, "SRC-BINDING-1", "MANAGER"))   # the restored (allowed) declaration has its own derived subject, so it gets its own order
        o2 = rig.pipe.run(good); self.assertTrue(o2.accepted_ok); self.assertEqual(o2.report["COMPLETION_SEMANTICS_VERDICT"], "DECLARED:LAST_COMPLETED_BEFORE_T")

class ReportVerdictAttribution(unittest.TestCase):
    """Root229: each s28 verdict is attributed to the check that produced it."""
    OIA = "OUTCOME_INFORMATION_ACCESS_VERDICT"
    def _report(self, p, ev=SIM_CONF, verdict="REJECT_FAIL_CLOSED"):
        from stage_a.tracker.quant_intake_adapter import build_safe_intake_report
        from stage_a.clocks import FixedClock
        a = _admit(p, conformance=ev, accepted_fit_generations={}); return a, build_safe_intake_report(p, a, clock=FixedClock(), verdict=verdict, identity_decision="REJECTED_INVALID", registry_ref=None)
    def _pkg(self, cs):
        base = package(); idf = copy.deepcopy(base.identity_fields); idf["completion_semantics"] = cs; return package(identity_fields=idf)
    def test_completion_only_failure_does_not_become_an_oia_failure(self):
        a, r = self._report(self._pkg("COMPLETED_CONTAINING_T"))
        self.assertEqual(a.failed, [("BUILD_CONFORMANCE", "COMPLETED_CONTAINING_T_NOT_CAUSAL_INPUT")])
        self.assertEqual(r["COMPLETION_SEMANTICS_VERDICT"], "FAIL:COMPLETED_CONTAINING_T_NOT_CAUSAL_INPUT"); self.assertEqual(r[self.OIA], "PASS_ON_SUPPLIED_CONFORMANCE_EVIDENCE")
    def test_real_oia_denial_is_still_an_oia_failure_and_not_a_completion_failure(self):
        p = package(); a, r = self._report(p, ev=None)
        self.assertEqual(r[self.OIA], "FAIL:OUTCOME_ACCESS_UNVERIFIED_UNDER_FORBIDDEN"); self.assertEqual(r["COMPLETION_SEMANTICS_VERDICT"], "DECLARED:LAST_COMPLETED_BEFORE_T")
    def test_genuine_recorded_outcome_access_under_forbidden_is_reported_as_oia_alone(self):
        from stage_a.tracker.build_output_check import ConformanceEvidence
        ev = ConformanceEvidence(True, "SIMULATED:test-fixture outcome access recorded")
        a, r = self._report(self._pkg("LAST_COMPLETED_BEFORE_T"), ev=ev)
        self.assertEqual(a.failed, [("BUILD_CONFORMANCE", "OUTCOME_INFORMATION_CONSULTED_UNDER_FORBIDDEN")])
        self.assertEqual(r[self.OIA], "FAIL:OUTCOME_INFORMATION_CONSULTED_UNDER_FORBIDDEN"); self.assertEqual(r["COMPLETION_SEMANTICS_VERDICT"], "DECLARED:LAST_COMPLETED_BEFORE_T")
    def test_combined_genuine_oia_and_completion_failures_keep_their_own_reasons(self):
        from stage_a.tracker.build_output_check import ConformanceEvidence
        ev = ConformanceEvidence(True, "SIMULATED:test-fixture outcome access recorded")
        a, r = self._report(self._pkg("COMPLETED_CONTAINING_T"), ev=ev)
        self.assertEqual(sorted(a.failed), sorted([("BUILD_CONFORMANCE", "OUTCOME_INFORMATION_CONSULTED_UNDER_FORBIDDEN"), ("BUILD_CONFORMANCE", "COMPLETED_CONTAINING_T_NOT_CAUSAL_INPUT")]))
        self.assertEqual(r[self.OIA], "FAIL:OUTCOME_INFORMATION_CONSULTED_UNDER_FORBIDDEN"); self.assertEqual(r["COMPLETION_SEMANTICS_VERDICT"], "FAIL:COMPLETED_CONTAINING_T_NOT_CAUSAL_INPUT")
    def test_both_failures_are_reported_separately(self):
        a, r = self._report(self._pkg("COMPLETED_CONTAINING_T"), ev=None)
        self.assertEqual(r[self.OIA], "FAIL:OUTCOME_ACCESS_UNVERIFIED_UNDER_FORBIDDEN"); self.assertEqual(r["COMPLETION_SEMANTICS_VERDICT"], "FAIL:COMPLETED_CONTAINING_T_NOT_CAUSAL_INPUT")
    def test_pipeline_rejection_report_carries_the_separate_verdicts_and_no_effects(self):
        rig, p = _world("COMPLETED_CONTAINING_T"); before = rig.claims.lineage(p.order_id, p.request_id); o = rig.pipe.run(p)
        self.assertFalse(o.accepted_ok); self.assertEqual(o.report[self.OIA], "PASS_ON_SUPPLIED_CONFORMANCE_EVIDENCE"); self.assertEqual(o.report["COMPLETION_SEMANTICS_VERDICT"], "FAIL:COMPLETED_CONTAINING_T_NOT_CAUSAL_INPUT")
        self.assertIsNone(o.accepted); self.assertIsNone(o.materialization); self.assertIsNone(o.certification); self.assertEqual(rig.claims.lineage(p.order_id, p.request_id), before)

class FutureBearingNegative(unittest.TestCase):
    def test_future_bearing_expression_is_still_refused_with_allowed_declaration(self):
        # the existing expression boundary (non-positive lag window) stays a refusal independent of the declared completion semantics
        from .fixtures import momentum_manifest
        m = momentum_manifest(); m["nodes"][1]["n"] = -1
        rig = Rig(); p = package(manifest=m); a = _admit(p, conformance=SIM_CONF, accepted_fit_generations={})
        self.assertTrue(a.failed); self.assertFalse(a.admissible)
