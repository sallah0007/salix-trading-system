"""R56 BATCH 41 (Root201): the OPTIONAL SUPPLIED upstream-metadata readback is threaded through the ACTUAL TrackerPipeline -> the SAME admit, before claim/materialization/acceptance. Same rig as the fitting-manifest pipeline test. Candidate only; real metadata instances, causal relation to the evaluated forecast and custody stay HELD; nothing here admits, qualifies or clears a gate."""
import dataclasses, inspect, unittest
from stage_a.tracker.pipeline import TrackerPipeline
from stage_a.tracker.quant_intake_adapter import admit
from stage_a.composer import order_authority as OA
from stage_a.composer.build_gate import accept_build_start as abs_
from tests.trk_stage_a.fixtures import package, momentum_manifest, SIM_CONF
from tests.trk_stage_a.test_r54_ancestry import FITS, FR, genuine_resolver, Rig
from tests.trk_stage_a.test_r29_intake_order import issue, br
from tests.trk_stage_a.test_r56_upstream_metadata_readback import META, rec
def run(src, *, mutate=None, bo_extra=None):
    rig = Rig(fits=FITS, ancestry_resolver=lambda *a: genuine_resolver(*a)); rig.pipe._upstream_metadata_source = src
    oid = OA.order_id_for("cand-1"); p = package(momentum_manifest(fit_refs=FR), order_id=oid); p = dataclasses.replace(p, build_output=dict(p.build_output, **META, **(bo_extra or {})))
    sk = admit(p, accepted_fit_generations=FITS, conformance=SIM_CONF).subject_key; issue(rig.claims, subject_key=sk); abs_(rig.claims, oid, br())
    if mutate: src_orig = src; rig.pipe._upstream_metadata_source = lambda fk, m, g: (mutate(p), src_orig(fk, m, g))[1]
    return rig.pipe.run(p), rig, p
class PipelineUpstreamMetadata(unittest.TestCase):
    def test_constructor_exposes_the_optional_port(self): self.assertIn("upstream_metadata_source", inspect.signature(TrackerPipeline.__init__).parameters)
    def test_genuine_own_and_legacy_pass_and_the_same_rig_refuses_on_each_negative_before_acceptance(self):
        o, rig, p = run(lambda *a: rec()); self.assertTrue(o.accepted_ok, o.failures)
        self.assertTrue(run(None)[0].accepted_ok)                                                                   # legacy: no port, unchanged
        for name, src in (("foreign", lambda *a: rec(SUBJECT=("XAUUSD", "H4", "other", "1", "MODEL-TEST", "GEN-TEST"))), ("drift", lambda *a: rec(UPSTREAM_EVIDENCE_CLASS="x")), ("none", lambda *a: None), ("raise", lambda *a: 1 / 0)):
            b = run(src)[0]; self.assertFalse(b.accepted_ok, name); self.assertTrue([f for f in b.failures if f[0] == "UPSTREAM_METADATA"], name)
        def mut(p): p.build_output["UPSTREAM_MODEL_ID"] = "FOREIGN-MODEL"; p.build_output["UPSTREAM_GENERATION_ID"] = "FOREIGN-GEN"
        c = run(lambda *a: rec(), mutate=mut)[0]; self.assertFalse(c.accepted_ok); self.assertIn(("UPSTREAM_METADATA", "UPSTREAM_METADATA_PACKAGE_CHANGED_BY_SOURCE"), c.failures)
        self.assertTrue(run(lambda *a: rec())[0].accepted_ok)                                                          # same package after the failed attempts: restoration passes (unsupported-sibling cases live at admit level: the journal cannot canonically store them)
if __name__ == "__main__": unittest.main()
