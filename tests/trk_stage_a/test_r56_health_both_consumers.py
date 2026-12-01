"""R56: Health LOCAL_STATE vs CARRIED_UPSTREAM_STATE on the ACTUAL composed FW (`Composition.deliver`) and ML (`Composition.deliver_ml`) owning bodies, in ONE world.
ONE supplied HealthImpactSupplier (governed ConsumerManifest registry + supplied lineage + supplied failed-subject read) serves BOTH consumers over TWO real committed features.
A carried-upstream failure never edits a feature's LOCAL_STATE (checked by `recording_health`). Candidate wiring only: the failed-subject source, lineage instance and consumer manifests are SUPPLIED test values, not a Health claim."""
import unittest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G
from stage_a.gateway.v038 import FinalResolutionIdentity as FI
from stage_a.tracker.health_wiring import make_supplier as HS
from stage_a.fw import lanes as LN
from .test_boundaries import I, R, T
from .test_r24_core import NONE_
from . import test_r53_real_assembly_base as RA
FA, FB, code = RA.FA, RA.FB, RA.code

Q = b"\x01" * len(FA)


class HealthBothConsumers(unittest.TestCase):
    def world(self, deps, fails, reads=None):
        c, o = RA.Assembly("test_control_the_BASE_is_denied_when_its_own_ancestry_was_never_declared_so_the_positive_is_not_vacuous").build()
        c.declare_ancestry_complete("UP", "src-up"); c.declare_ancestry_complete(o["A"][0].key(), "src-a")            # A is eligible: any denial below is NOT the Core ancestry hold
        reg = {"MF-A": LN.ConsumerManifest("MF-A", "FW", (FA,)), "MF-B": LN.ConsumerManifest("MF-B", "FW", (FB,)),
               "DS-A": LN.ConsumerManifest("DS-A", "ML", (FA,)), "DS-B": LN.ConsumerManifest("DS-B", "ML", (FB,))}
        sup = HS(reg, deps, reads if reads is not None else (lambda: tuple(fails)))
        n = [0]
        def fw(t, w="W1"):
            fk, co, r, b, e = o[t]; n[0] += 1
            return co.deliver("fw-%s-%d" % (t, n[0]), FI("FW", "M-%s-%d" % (t, n[0]), "XAUUSD", w + str(n[0])), e, I, I, 3, 20, r, binding=b, now=12, ref=R("hl"), resolved_at=11, tables=T, health=sup, consumer_manifest_id="MF-" + t)
        def ml(t, w="W1"):
            fk, co, r, b, e = o[t]; n[0] += 1
            return co.deliver_ml("ml-%s-%d" % (t, n[0]), FI("ML", "D-%s-%d" % (t, n[0]), "XAUUSD", w + str(n[0])), e, I, I, 3, 20, r, binding=b, now=12, ref=R("hl"), resolved_at=11, tables=T, row_id="row-%s-%d" % (t, n[0]),
                                generation_ref=R("gen"), vintage_mode="ORIGINAL_AS_OBSERVED", omissions=NONE_, exclusion_reason=lambda x: ("ENUM", "REASON", "HEALTH"), health=sup, consumer_manifest_id="DS-" + t)
        return c, o, fw, ml

    def test_failed_subject_blocks_only_the_proven_dependent_consumer_in_BOTH_bodies_unrelated_BASE_delivers_to_both_and_clearing_restores_exactly(self):
        fails = [Q]; c, o, fw, ml = self.world({FA: (Q,), FB: ()}, fails)
        self.assertEqual(code(fw, "A"), "HEALTH_IMPACT_BLOCK_PROVEN_DEPENDENCY"); self.assertEqual(code(ml, "A"), "HEALTH_IMPACT_BLOCK_PROVEN_DEPENDENCY")          # proven dependent: denied at BOTH bodies
        self.assertIsInstance(fw("B"), G.Binding); rb = ml("B"); self.assertTrue(rb.included); self.assertEqual(len(rb.bindings), 1)                                  # unrelated BASE: delivers to BOTH, same world, same supplier
        kA = o["A"][0]; self.assertEqual(c.recording_health(kA.key(), kA.feature_version, 12).local_state, "HEALTHY")                                                  # carried evidence did not edit A's LOCAL_STATE
        fails.clear()                                                                                                                                                    # failed subject cleared (supplied read)
        self.assertIsInstance(fw("A"), G.Binding); self.assertTrue(ml("A").included)                                                                                     # exact restoration: A delivers to both, nothing else changed

    def test_required_ancestry_unknown_is_refused_for_the_affected_consumer_only_and_an_unreadable_failed_source_refuses_both_fail_closed(self):
        c, o, fw, ml = self.world({FB: ()}, [Q])                                                                                                                         # A's lineage was never supplied
        self.assertEqual(code(fw, "A"), "HEALTH_IMPACT_REFUSE_UNPROVEN_INDEPENDENCE"); self.assertEqual(code(ml, "A"), "HEALTH_IMPACT_REFUSE_UNPROVEN_INDEPENDENCE")
        self.assertIsInstance(fw("B"), G.Binding); self.assertTrue(ml("B").included)                                                                                     # BASE still delivers to both
        c2, o2, fw2, ml2 = self.world({FA: (), FB: ()}, [], reads=lambda: 1 / 0)
        for t in ("A", "B"): self.assertEqual(code(fw2, t), "HEALTH_IMPACT_REFUSE_HEALTH_UNREADABLE"); self.assertEqual(code(ml2, t), "HEALTH_IMPACT_REFUSE_HEALTH_UNREADABLE")   # source unreadable: nobody delivers
        c3, o3, fw3, ml3 = self.world({FA: (), FB: ()}, []); self.assertIsInstance(fw3("A"), G.Binding); self.assertTrue(ml3("A").included)                           # NEW world (not same-world restoration), readable and empty: delivers (control)

    def test_a_malformed_failed_subject_in_the_read_never_lets_either_body_deliver(self):
        for bad in ("not-bytes", 7, None):
            c, o, fw, ml = self.world({FA: (), FB: ()}, [bad])
            for t in ("A", "B"):
                for body in (fw, ml):
                    try: r = body(t)
                    except Refusal: continue
                    self.fail("delivered despite malformed failed subject %r: %r" % (bad, r))


if __name__ == "__main__": unittest.main()
