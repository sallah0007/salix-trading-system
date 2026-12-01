"""R56 BATCH 41/42 (Root201/203): the OPTIONAL SUPPLIED upstream-metadata readback through the ACTUAL TrackerPipeline PUBLIC constructor -> the SAME admit, before claim/materialization/acceptance. ONE rig, ONE pipeline, ONE issued order, ONE package and ONE port whose behaviour is switched per attempt: every negative leaves the full raw ObjectStore map (which holds the claims journal head) byte-identical, and restoring the SAME package dict then accepts on the SAME pipeline. Candidate/SIM only: real metadata instances, the causal relation to the evaluated forecast and custody stay HELD; no Core/Health/B0 emission is implied; nothing admits, qualifies or clears a gate."""
import dataclasses, inspect, unittest
from stage_a.tracker.pipeline import TrackerPipeline
from stage_a.tracker.quant_intake_adapter import admit
from stage_a.composer import order_authority as OA
from stage_a.composer.build_gate import accept_build_start as abs_
from tests.trk_stage_a.fixtures import package, momentum_manifest, SIM_CONF
from tests.trk_stage_a.test_r54_ancestry import FITS, FR, genuine_resolver, Rig
from tests.trk_stage_a.test_r29_intake_order import issue, br
from tests.trk_stage_a.test_r56_upstream_metadata_readback import META, rec
def world(src):
    rig = Rig(fits=FITS, ancestry_resolver=lambda *a: genuine_resolver(*a), upstream_metadata_source=src)            # PUBLIC constructor argument, no private assignment
    oid = OA.order_id_for("cand-1"); p = package(momentum_manifest(fit_refs=FR), order_id=oid); p = dataclasses.replace(p, build_output=dict(p.build_output, **META))
    sk = admit(p, accepted_fit_generations=FITS, conformance=SIM_CONF).subject_key; issue(rig.claims, subject_key=sk); abs_(rig.claims, oid, br())
    return rig, p
class PipelineUpstreamMetadata(unittest.TestCase):
    def test_constructor_stores_and_forwards_the_port_on_one_world_negatives_leave_stores_unchanged_then_restoration_accepts(self):
        calls = []; st = {"mode": "genuine"}
        def src(fk, mid, gid):
            calls.append(st["mode"]); m = st["mode"]
            if m == "foreign": return rec(SUBJECT=("XAUUSD", "H4", "other", "1", "MODEL-TEST", "GEN-TEST"))
            if m == "drift": return rec(UPSTREAM_EVIDENCE_CLASS="x")
            if m == "none": return None
            if m == "raise": raise RuntimeError()
            if m == "mutate": p.build_output["UPSTREAM_MODEL_ID"] = "FOREIGN-MODEL"; p.build_output["UPSTREAM_GENERATION_ID"] = "FOREIGN-GEN"; return rec()
            return rec()
        rig, p = world(src); orig = dict(p.build_output); before = dict(rig.raw_store._d); self.assertEqual(calls, [])
        for mode in ("foreign", "drift", "none", "raise", "mutate"):
            st["mode"] = mode; n = len(calls); o = rig.pipe.run(p)
            self.assertFalse(o.accepted_ok, mode); self.assertTrue([f for f in o.failures if f[0] == "UPSTREAM_METADATA"], mode); self.assertEqual(len(calls), n + 1, mode)      # consulted exactly once per attempt
            self.assertEqual(rig.raw_store._d, before, mode)                                                                                          # full raw store (incl. the claims journal head) identical: refused BEFORE any effect
            p.build_output.clear(); p.build_output.update(orig)                                                                                       # restore the SAME package dict
        st["mode"] = "genuine"; o = rig.pipe.run(p); self.assertTrue(o.accepted_ok, o.failures); self.assertNotEqual(rig.raw_store._d, before)       # SAME pipeline, SAME package: accepted, store changed
    def test_a_failed_persist_of_the_checked_basis_refuses_before_acceptance_and_a_genuine_run_stores_it_one_shot_claim_released_so_not_a_retry(self):
        from unittest import mock
        from stage_a.tracker import upstream_basis as UB
        from stage_a.errors import Refusal
        rig, p = world(lambda *a: rec()); before = dict(rig.raw_store._d)
        with mock.patch.object(UB, "store_basis", side_effect=Refusal("k", code="UPSTREAM_BASIS_PERSIST_FAILED")):
            o = rig.pipe.run(p)
        self.assertFalse(o.accepted_ok); self.assertIn(("UPSTREAM_BASIS", "UPSTREAM_BASIS_PERSIST_FAILED"), o.failures); self.assertFalse([k for k in rig.raw_store._d if "upstream-basis/" in k])      # nothing stored, nothing accepted
        rig, p = world(lambda *a: rec()); o = rig.pipe.run(p); self.assertTrue(o.accepted_ok, o.failures); keys = [k for k in rig.raw_store._d if "upstream-basis/" in k]; self.assertEqual(len(keys), 1)
        self.assertEqual(UB.read_basis(rig.store, o.accepted.body())["UPSTREAM_MODEL_ID"], META["UPSTREAM_MODEL_ID"])
        self.assertEqual(o.upstream_basis_digest, UB.read_basis(rig.store, o.accepted.body(), with_digest=True)[1]); self.assertEqual(len(o.upstream_basis_digest), 64)      # the outcome returns the ORIGINAL record's digest for an anchor held outside the store
    def test_no_port_is_legacy_and_unrelated_package_unchanged(self):
        rig, p = world(None); o = rig.pipe.run(p); self.assertTrue(o.accepted_ok, o.failures); self.assertIsNone(o.upstream_basis_digest)
    def test_constructor_exposes_the_optional_port(self): self.assertIn("upstream_metadata_source", inspect.signature(TrackerPipeline.__init__).parameters)
if __name__ == "__main__": unittest.main()
