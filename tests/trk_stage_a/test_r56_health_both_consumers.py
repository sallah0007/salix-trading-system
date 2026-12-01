"""R56: Health LOCAL_STATE vs CARRIED_UPSTREAM_STATE on the ACTUAL composed FW (`Composition.deliver`) and ML (`Composition.deliver_ml`) owning bodies, in ONE world.
ONE supplied HealthImpactSupplier (governed ConsumerManifest registry + supplied lineage + supplied failed-subject read) serves BOTH consumers over TWO real committed features.
A carried-upstream failure never edits a feature's LOCAL_STATE (checked by `recording_health`). Candidate wiring only: the failed-subject source, lineage instance and consumer manifests are SUPPLIED test values, not a Health claim."""
import unittest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G
from stage_a.gateway.v038 import FinalResolutionIdentity as FI
from stage_a.tracker.health_wiring import make_supplier as HS
from stage_a.fw import lanes as LN
from stage_a.health import blast_radius as BR
from .test_boundaries import I, R, T
from .test_r24_core import NONE_
from . import test_r53_real_assembly_base as RA
FA, FB, code = RA.FA, RA.FB, RA.code

Q = b"\x01" * len(FA)


class HealthBothConsumers(unittest.TestCase):
    def world(self, deps, fails, reads=None, sink=None):
        c, o = RA.Assembly("test_control_the_BASE_is_denied_when_its_own_ancestry_was_never_declared_so_the_positive_is_not_vacuous").build()
        c.declare_ancestry_complete("UP", "src-up"); c.declare_ancestry_complete(o["A"][0].key(), "src-a")            # A is eligible: any denial below is NOT the Core ancestry hold
        reg = {"MF-A": LN.ConsumerManifest("MF-A", "FW", (FA,)), "MF-B": LN.ConsumerManifest("MF-B", "FW", (FB,)),
               "DS-A": LN.ConsumerManifest("DS-A", "ML", (FA,)), "DS-B": LN.ConsumerManifest("DS-B", "ML", (FB,))}
        sup = HS(reg, deps, reads if reads is not None else (lambda: tuple(fails)))
        n = [0]
        def fw(t, w="W1"):
            fk, co, r, b, e = o[t]; n[0] += 1
            return co.deliver("fw-%s-%d" % (t, n[0]), FI("FW", "M-%s-%d" % (t, n[0]), "XAUUSD", w + str(n[0])), e, I, I, 3, 20, r, binding=b, now=12, ref=R("hl"), resolved_at=11, tables=T, health=sup, consumer_manifest_id="MF-" + t, carried_evidence_sink=sink)
        def ml(t, w="W1"):
            fk, co, r, b, e = o[t]; n[0] += 1
            return co.deliver_ml("ml-%s-%d" % (t, n[0]), FI("ML", "D-%s-%d" % (t, n[0]), "XAUUSD", w + str(n[0])), e, I, I, 3, 20, r, binding=b, now=12, ref=R("hl"), resolved_at=11, tables=T, row_id="row-%s-%d" % (t, n[0]),
                                generation_ref=R("gen"), vintage_mode="ORIGINAL_AS_OBSERVED", omissions=NONE_, exclusion_reason=lambda x: ("ENUM", "REASON", "HEALTH"), health=sup, consumer_manifest_id="DS-" + t, carried_evidence_sink=sink)
        fw.o, fw.n, fw.sup = o, n, sup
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


class CarriedEvidenceRecording(unittest.TestCase):
    """BuildPlan s14A: carried state is RECORDED AS CARRIED EVIDENCE (and never overwrites LOCAL_STATE). OPTIONAL SUPPLIED sink on the owning bodies; INTERNAL CANDIDATE records only; a supplied list is evidence, not custody/Health."""
    def test_both_bodies_record_the_computed_decision_before_any_gateway_effect_for_affected_and_unrelated_base_and_local_state_is_untouched(self):
        recs = []; H = HealthBothConsumers("test_failed_subject_blocks_only_the_proven_dependent_consumer_in_BOTH_bodies_unrelated_BASE_delivers_to_both_and_clearing_restores_exactly")
        fails = [Q]; c, o, fw, ml = H.world({FA: (Q,), FB: ()}, fails, sink=recs.append)
        self.assertEqual(code(fw, "A"), "HEALTH_IMPACT_BLOCK_PROVEN_DEPENDENCY"); self.assertEqual(code(ml, "A"), "HEALTH_IMPACT_BLOCK_PROVEN_DEPENDENCY")
        self.assertEqual([(r.consumer_kind, r.consumer_manifest_id, r.feature_id, r.use, r.verdict, r.failed_subject) for r in recs],
                         [("FW", "MF-A", FA, "BLOCK_PROVEN_DEPENDENCY", BR.AFFECTED, Q), ("ML", "DS-A", FA, "BLOCK_PROVEN_DEPENDENCY", BR.AFFECTED, Q)])          # recorded even though the use was blocked
        self.assertTrue(all(r.via == (FA,) and r.reason for r in recs[:2]))                                                                                                # the proven path and its reason are carried, not just the verdict
        self.assertIsInstance(fw("B"), G.Binding); self.assertTrue(ml("B").included)
        self.assertEqual([(r.consumer_kind, r.consumer_manifest_id, r.use, r.verdict) for r in recs[2:]], [("FW", "MF-B", "ALLOW_PROVEN_INDEPENDENT", BR.UNAFFECTED), ("ML", "DS-B", "ALLOW_PROVEN_INDEPENDENT", BR.UNAFFECTED)])   # unrelated BASE records its OWN evidence and delivers to BOTH
        self.assertEqual(len(recs), 4); self.assertFalse(any(type(r).AUTHORITATIVE for r in recs))
        kA = o["A"][0]; self.assertEqual(c.recording_health(kA.key(), kA.feature_version, 12).local_state, "HEALTHY")                                           # no LOCAL mutation
        with self.assertRaises(Exception): recs[0].use = "X"                                                                                                       # detached frozen record
        fails.clear(); n = len(recs); self.assertIsInstance(fw("A"), G.Binding); self.assertTrue(ml("A").included)                                                 # restoration
        self.assertEqual([r.verdict for r in recs[n:]], [BR.UNAFFECTED, BR.UNAFFECTED])
    def test_unknown_lineage_is_recorded_as_such_and_a_failed_or_unusable_sink_prevents_the_opted_in_delivery_with_no_gateway_effect(self):
        recs = []; H = HealthBothConsumers("test_failed_subject_blocks_only_the_proven_dependent_consumer_in_BOTH_bodies_unrelated_BASE_delivers_to_both_and_clearing_restores_exactly")
        c, o, fw, ml = H.world({FB: ()}, [Q], sink=recs.append); code(fw, "A"); code(ml, "A")
        self.assertEqual([r.use for r in recs], ["REFUSE_UNPROVEN_INDEPENDENCE"] * 2); self.assertTrue(all(r.verdict == BR.UNDETERMINED for r in recs))
        def boom(r): raise RuntimeError("sink down")
        for bad, cd in ((boom, "CARRIED_EVIDENCE_SINK_RAISED"), (7, "CARRIED_EVIDENCE_SINK_UNUSABLE_HELD")):
            c2, o2, fw2, ml2 = H.world({FA: (), FB: ()}, [], sink=bad)
            self.assertEqual(code(fw2, "B"), cd); self.assertEqual(code(ml2, "B"), cd)                                                                          # healthy BASE is NOT delivered when the opted-in record cannot be made
            self.assertIsNone(o2["B"][1].gateway.final_store.identity_of("FW", "fw-B-1")); self.assertIsNone(o2["B"][1].gateway.final_store.identity_of("ML", "ml-B-2"))   # nothing stored
        c3, o3, fw3, ml3 = H.world({FA: (), FB: ()}, [], sink=None); self.assertIsInstance(fw3("B"), G.Binding); self.assertTrue(ml3("B").included)                 # no sink = legacy, unchanged (control)
    def test_a_sink_without_a_health_supplier_is_held_not_silently_unrecorded(self):
        H = HealthBothConsumers("test_failed_subject_blocks_only_the_proven_dependent_consumer_in_BOTH_bodies_unrelated_BASE_delivers_to_both_and_clearing_restores_exactly")
        c, o, fw, ml = H.world({FA: (), FB: ()}, []); fk, co, r, b, e = o["B"]
        with self.assertRaises(Refusal) as x: co.deliver("fw-h", FI("FW", "M-h", "XAUUSD", "Wh"), e, I, I, 3, 20, r, binding=b, now=12, ref=R("hl"), resolved_at=11, tables=T, carried_evidence_sink=[].append)
        self.assertEqual(x.exception.code, "CARRIED_EVIDENCE_REQUIRES_HEALTH_SUPPLIER_HELD")

    def test_a_request_the_existing_owning_guard_refuses_emits_no_carried_evidence_and_never_consults_the_supplier_then_the_genuine_own_request_records_and_delivers(self):
        """Root #314 finding: the supplier + sink used to run BEFORE `_owning_subject`. A foreign publication result, or a result/entry/binding mismatch, is refused by the EXISTING guard first: no record, no supplier read, no Gateway identity."""
        recs = []; reads = []; H = HealthBothConsumers("test_failed_subject_blocks_only_the_proven_dependent_consumer_in_BOTH_bodies_unrelated_BASE_delivers_to_both_and_clearing_restores_exactly")
        c, o, fw, ml = H.world({FA: (), FB: ()}, [], reads=lambda: reads.append(1) or (), sink=recs.append)
        fkA, coA, rA, bA, eA = o["A"]; fkB, coB, rB, bB, eB = o["B"]; sup = fw.sup
        NP, MM, UA = "COMPOSITION_RESULT_NOT_THIS_PUBLICATION", "COMPOSITION_ENTRY_BINDING_SUBJECT_MISMATCH", "COMPOSITION_SUBJECT_ASSOCIATION_UNBOUND"
        cases = (("B's real result through A's composition", rB, eB, bB, "B", NP), ("A's own result with the SAME feature but another version (entry+binding)", rA, __import__("dataclasses").replace(eA, feature_version="v-other"), G.HealthBinding(FA, "v-other", I, I), "A", MM), ("B's result with A's entry/binding", rB, eA, bA, "A", NP), ("A's own result with B's REAL same-version entry/binding (never associated with A's subject)", rA, eB, bB, "B", UA))
        for i, (label, res, e, b, t, want) in enumerate(cases):
            f = code(coA.deliver, "fx%d" % i, FI("FW", "M-fx%d" % i, "XAUUSD", "Wx%d" % i), e, I, I, 3, 20, res, binding=b, now=12, ref=R("hl"), resolved_at=11, tables=T, health=sup, consumer_manifest_id="MF-" + t, carried_evidence_sink=recs.append)
            m = code(coA.deliver_ml, "mx%d" % i, FI("ML", "D-mx%d" % i, "XAUUSD", "Wx%d" % i), e, I, I, 3, 20, res, binding=b, now=12, ref=R("hl"), resolved_at=11, tables=T, row_id="row-mx%d" % i, generation_ref=R("gen"),
                     vintage_mode="ORIGINAL_AS_OBSERVED", omissions=NONE_, exclusion_reason=lambda x: ("ENUM", "REASON", "X"), health=sup, consumer_manifest_id="DS-" + t, carried_evidence_sink=recs.append)
            self.assertEqual((f, m), (want, want), label)
            self.assertIsNone(coA.gateway.final_store.identity_of("FW", "fx%d" % i), label); self.assertIsNone(coA.gateway.final_store.identity_of("ML", "mx%d" % i), label)
        legacy = code(coA.deliver, "fleg", FI("FW", "M-fleg", "XAUUSD", "Wleg"), eB, I, I, 3, 20, rA, binding=bB, now=12, ref=R("hl"), resolved_at=11, tables=T)
        self.assertEqual(legacy, "NON_DELIVERY")                                                                                                   # no sink = legacy unchanged: the Core association hold (SUBJECT_ASSOCIATION_UNBOUND) still denies downstream
        self.assertEqual(recs, [], "a refused request must not emit carried evidence"); self.assertEqual(reads, [], "the supplier must not be consulted before the owning guard")
        self.assertIsInstance(fw("A"), G.Binding); self.assertTrue(ml("A").included); self.assertEqual(len(recs), 2); self.assertEqual(len(reads), 2)                       # genuine own request: delivers, records, consults


if __name__ == "__main__": unittest.main()
