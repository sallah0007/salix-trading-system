"""R56 Root249/251: the order-local-contract readback wired through the ACTUAL TrackerPipeline.run on the real issue_order -> accept_build_start -> pipeline chain (verified ClaimService order, SIM world). Matching accepts and consumes the claim; a changed ALLOWED_INPUTS plain reference, a missing local field and a dict-subclass record are refused BEFORE claim/materialization with the full raw store byte-identical; exact restoration of the SAME world accepts; a record with no local field (legacy) is unchanged. Scope: contradictory supplied request evidence in the candidate pipeline ONLY; the governed event-input value grammar, the ALLOWED_INPUTS<->manifest-input relation and qualified acceptance stay held. Candidate/SIM; no gate/hold/A07 effect."""
import copy, dataclasses, unittest
from stage_a.tracker.quant_intake_adapter import admit
from stage_a.composer import order_authority as OA
from stage_a.composer.build_gate import accept_build_start as abs_
from .fixtures import package, SIM_CONF, Rig
from .test_r29_intake_order import issue, br, rec
LOCAL = ("CAUSAL_BOUNDARY_DECISION_T", "SCOPE", "TEMPORAL_EVIDENCE_CONTRACT", "VINTAGE_MODE", "CAUSAL_FEATURE_AVAILABILITY", "ALLOWED_INPUTS", "FORBIDDEN_INPUTS")

def world():
    rig = Rig(); oid = OA.order_id_for("cand-1"); r = rec()
    p = package(order_id=oid, request_record=copy.deepcopy(r))
    sk = admit(p, accepted_fit_generations=rig.fits, conformance=SIM_CONF).subject_key
    issue(rig.claims, subject_key=sk); abs_(rig.claims, oid, br())
    return rig, oid, r
def pk(oid, r, **k): return package(order_id=oid, request_record=r, **k)
def fails(o): return sorted(c for d, c in o.failures if d == "REQUEST_RECORD" and c.startswith("ORDER_LOCAL_CONTRACT"))

class Chain(unittest.TestCase):
    def test_matching_package_accepts_and_consumes_the_claim_with_unchanged_lineage(self):
        rig, oid, r = world(); o = rig.pipe.run(pk(oid, r)); self.assertTrue(o.accepted_ok, o.failures)
        self.assertEqual(rig.claims.claim("CLAIM:REQ-1")["state"], "CONSUMED"); self.assertEqual(rig.claims.lineage(oid, "REQ-1"), ["ORDER_ISSUED", "REQUEST_CLAIM_EXISTS"])
    def test_changed_allowed_inputs_is_refused_before_any_effect_and_exact_restoration_then_accepts_on_the_same_world(self):
        rig, oid, r = world(); before = dict(rig.raw_store._d)
        o = rig.pipe.run(pk(oid, dict(r, ALLOWED_INPUTS="unrelated"))); self.assertFalse(o.accepted_ok); self.assertEqual(fails(o), ["ORDER_LOCAL_CONTRACT_DIFFERS:ALLOWED_INPUTS"])
        self.assertEqual(rig.raw_store._d, before); self.assertIsNone(rig.claims.claim("CLAIM:REQ-1")); self.assertEqual(rig.claims.lineage(oid, "REQ-1"), ["ORDER_ISSUED"])
        o = rig.pipe.run(pk(oid, copy.deepcopy(r))); self.assertTrue(o.accepted_ok, o.failures); self.assertNotEqual(rig.raw_store._d, before)
    def test_each_local_field_changed_or_missing_is_refused_before_any_effect(self):
        for f in LOCAL:
            rig, oid, r = world(); before = dict(rig.raw_store._d)
            o = rig.pipe.run(pk(oid, dict(r, **{f: "drifted"}))); self.assertIn("ORDER_LOCAL_CONTRACT_DIFFERS:" + f, fails(o), f); self.assertEqual(rig.raw_store._d, before, f)
            m = dict(r); del m[f]; o = rig.pipe.run(pk(oid, m, request_id="REQ-2", attempt_id="ATT-2")); self.assertIn("ORDER_LOCAL_CONTRACT_OMITS:" + f, fails(o), f); self.assertEqual(rig.raw_store._d, before, f)
    def test_dict_subclass_record_with_the_changed_value_is_refused_not_admitted_and_plain_restoration_accepts(self):
        class D(dict): pass
        rig, oid, r = world(); before = dict(rig.raw_store._d)
        o = rig.pipe.run(pk(oid, D(r, ALLOWED_INPUTS="unrelated"))); self.assertFalse(o.accepted_ok); self.assertEqual(rig.raw_store._d, before)
        self.assertIn("ORDER_LOCAL_CONTRACT_RECORD_SHAPE_UNSUPPORTED", fails(o))
        d = admit(pk(oid, D(r, ALLOWED_INPUTS="unrelated")), accepted_fit_generations={}, conformance=SIM_CONF, order_contract_of=lambda o: rig.claims.verified_order(o).constraints)
        self.assertIn(("REQUEST_RECORD", "ORDER_LOCAL_CONTRACT_RECORD_SHAPE_UNSUPPORTED"), d.failed); self.assertFalse(d.admissible)           # direct admit, Root251
        o = rig.pipe.run(pk(oid, copy.deepcopy(r))); self.assertTrue(o.accepted_ok, o.failures)                                                  # exact plain restoration
    def test_legacy_record_without_any_local_field_is_unchanged(self):
        rig = Rig(); p = package(order_id="ORD-1"); self.assertFalse([k for k in p.request_record if k in LOCAL])
        sk = admit(p, accepted_fit_generations=rig.fits, conformance=SIM_CONF).subject_key
        issue(rig.claims, subject_key=sk, r=rec()); o = rig.pipe.run(p); self.assertEqual(fails(o), [])           # no local field on the record => not compared (the whole-section omission residual is the build-start gate's, named)
        class D(dict): pass
        self.assertEqual(fails(rig.pipe.run(package(order_id="ORD-1", request_id="R2", attempt_id="A2", request_record=D(p.request_record)))), [])
    def test_build_start_gate_separately_rejects_the_changed_build_field(self):
        rig, oid, r = world(); from stage_a.errors import Refusal
        with self.assertRaises(Refusal) as e: abs_(rig.claims, oid, br(ALLOWED_INPUTS="unrelated"))
        self.assertEqual(e.exception.code, "COMPOSER_BUILD_DIFFERS_FROM_ORDER")
if __name__ == "__main__": unittest.main()
