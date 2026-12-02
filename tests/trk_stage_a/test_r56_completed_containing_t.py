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
    ok = _admit(package(), conformance=SIM_CONF, accepted_fit_generations={})          # the order is issued against the SAME subject for both worlds (identity content key does not depend on this refusal)
    rig.claims.issue_order(ConstructionOrder(p.order_id, ok.subject_key, "SRC-BINDING-1", "MANAGER"))
    return rig, p

class ThroughThePipeline(unittest.TestCase):
    def test_allowed_declared_completion_is_accepted(self):
        rig, p = _world("LAST_COMPLETED_BEFORE_T"); o = rig.pipe.run(p)
        self.assertTrue(o.accepted_ok); self.assertEqual(o.report["COMPLETION_SEMANTICS_VERDICT"], "DECLARED:LAST_COMPLETED_BEFORE_T")
    def test_forbidden_token_is_refused_before_claim_certification_materialization_acceptance(self):
        rig, p = _world("COMPLETED_CONTAINING_T"); before = rig.claims.lineage(p.order_id, p.request_id); o = rig.pipe.run(p)
        self.assertFalse(o.accepted_ok); self.assertIn(("BUILD_CONFORMANCE", "COMPLETED_CONTAINING_T_NOT_CAUSAL_INPUT"), o.failures)
        self.assertEqual(o.report["COMPLETION_SEMANTICS_VERDICT"], "FAIL:COMPLETED_CONTAINING_T_NOT_CAUSAL_INPUT")
        self.assertIsNone(o.accepted); self.assertIsNone(o.materialization); self.assertIsNone(o.certification)
        self.assertEqual(rig.claims.lineage(p.order_id, p.request_id), before)                    # no claim reserved/consumed by the refused attempt
    def test_same_world_restoration_after_refusal(self):
        rig, p = _world("COMPLETED_CONTAINING_T"); self.assertFalse(rig.pipe.run(p).accepted_ok)
        good = package(request_id=p.request_id, attempt_id="ATT-2"); self.assertTrue(rig.pipe.run(good).accepted_ok)

class FutureBearingNegative(unittest.TestCase):
    def test_future_bearing_expression_is_still_refused_with_allowed_declaration(self):
        # the existing expression boundary (non-positive lag window) stays a refusal independent of the declared completion semantics
        from .fixtures import momentum_manifest
        m = momentum_manifest(); m["nodes"][1]["n"] = -1
        rig = Rig(); p = package(manifest=m); a = _admit(p, conformance=SIM_CONF, accepted_fit_generations={})
        self.assertTrue(a.failed); self.assertFalse(a.admissible)
