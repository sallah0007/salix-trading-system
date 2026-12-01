"""R56: carried-upstream evidence recording (BuildPlan s14A 'recorded as carried evidence') at the ACTUAL `MLConsumerPath.consume` boundary, SAME optional candidate recorder as `Composition.deliver/deliver_ml`.
The decision is made once, after the consumer's own issuance/binding/row validation and BEFORE the snapshot/any later effect; a supplied sink is evidence only (not durable/custodied/admitted). Existing missing-supplier required-use blocker unchanged."""
import unittest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G
from stage_a.health import blast_radius as BR
from stage_a.ml import consumer_path as CP, dataset_manifest as DM, dataset_authority as DA, generation_lifecycle as GL, writer_finalizer as WF
from .health_fixtures import ml_supplier
from .test_r41_separated_caller import supplied, AP, T, R
from .test_r35_dataset_manifest import ds
from .test_r29_generation_lifecycle import man, ev
from .test_r43_ml_integration import NONE_, EXCL
from . import test_r46_ml_j2 as J2
from .test_r41_separated_caller import FB


class MLConsumeCarriedEvidence(J2.J2Correlation):
    test_j2_naming_another_known_feature_does_not_pass_but_the_genuine_j2_and_unrelated_baseline_do = None
    test_r53_separated_child_acceptance_then_BOTH_FW_and_ML_deny_the_unknown_ancestry_feature_and_the_unrelated_BASE_delivers_to_both_before_between_after = None
    def test_consume_records_the_computed_decision_for_affected_unknown_and_independent_and_a_failed_sink_stops_before_the_snapshot(self):
        pb, fkb, cob = self._feature("mom4", 2)
        rb = cob.accept_and_publish(pb, supplied(feature_id=FB), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP, accept_fn=self.acc)
        self.c.declare_ancestry_complete(fkb.key(), "src")
        reg = GL.GenerationRegistry(); wf = WF.GenerationAuthority(reg, {"MANIFEST_WRITER": {"w1"}, "FINALIZER": {"f1"}}, "TEST-LABELS-NOT-PRINCIPALS")
        wf.write_manifest("w1", man("G1")); wf.finalize("f1", "G1", 10, "cert")
        dsr = DM.DatasetRegistry({"w"}, "TEST-GRANT-LABEL"); auth = DA.DatasetAuthority(dsr, reg); dsr.register("w", ds("D1")); auth.declare_union("w", "D1", ())
        eb, ob = self._ml(cob, fkb, rb, "B1", FB, "BIND-B1"); self.assertIsInstance(ob, G.Binding)
        cat = {(eb.feature_id.hex(), eb.feature_version): ("d", "f", "g")}
        def go(rid="ml-B1", **k):
            j = self.joins(eb, "BIND-B1", "D1", "G1", reg.manifest_of("G1"), reg)
            return CP.MLConsumerPath(gateway=cob.gateway, final_store=cob.gateway.final_store, authority=auth, generations=reg, writer=wf, tables=T).consume(
                "w", ds("D1"), eb, ob, rid, row_id="row-B1", generation_ref=R("gen"), generation_manifest_id="G1", event=ev(100), request_start_ts=100, fence=10,
                eligibility_reason=NONE_, exclusion_reason_for_missing=lambda x: EXCL, catalog_snapshot=cat, joins=j, **k)
        Q = b"\x01" * len(eb.feature_id); recs = []
        def boom(r): raise RuntimeError("down")
        for bad, cd in ((boom, "CARRIED_EVIDENCE_SINK_RAISED"), (7, "CARRIED_EVIDENCE_SINK_UNUSABLE_HELD")):
            with self.assertRaises(Refusal) as x: go("ml-B1", health=ml_supplier(eb), carried_evidence_sink=bad)
            self.assertEqual(x.exception.code, cd); self.assertIsNone(reg.issued_snapshot("ml-B1"))                                                                                  # stopped BEFORE the snapshot effect
        ok = go(health=ml_supplier(eb, failed=(Q,), deps={eb.feature_id: ()}), carried_evidence_sink=recs.append)                                                      # failed subject elsewhere, proven independent baseline
        self.assertEqual(ok.blockers, ()); self.assertEqual([(r.consumer_kind, r.consumer_manifest_id, r.feature_id, r.use, r.verdict, r.failed_subject) for r in recs], [("ML", "D1", eb.feature_id, "ALLOW_PROVEN_INDEPENDENT", BR.UNAFFECTED, b"")])
        aff = go(health=ml_supplier(eb, failed=(Q,), deps={eb.feature_id: (Q,)}, closure=(eb.feature_id,)), carried_evidence_sink=recs.append)
        self.assertIn("HEALTH_PROVEN_DEPENDENCY_ON_FAILED_SUBJECT", aff.blockers); self.assertEqual((recs[1].use, recs[1].verdict, recs[1].via), ("BLOCK_PROVEN_DEPENDENCY", BR.AFFECTED, (eb.feature_id,)))   # recorded AND blocked
        un = go(health=ml_supplier(eb, failed=(Q,), deps={}), carried_evidence_sink=recs.append)
        self.assertTrue(any(b.startswith("HEALTH_REQUIRED_ANCESTRY_UNPROVEN") for b in un.blockers)); self.assertEqual((recs[2].use, recs[2].verdict), ("REFUSE_UNPROVEN_INDEPENDENCE", BR.UNDETERMINED))
        unb = go(health=ml_supplier(eb, dsid="OTHER"), carried_evidence_sink=recs.append)
        self.assertIn("HEALTH_REFUSE_CONSUMER_UNBOUND", unb.blockers); self.assertEqual((recs[3].use, recs[3].verdict), ("REFUSE_CONSUMER_UNBOUND", "NOT_EVALUATED"))                                   # no impact fabricated
        n = len(recs); again = go(health=ml_supplier(eb, failed=(), deps={eb.feature_id: ()}), carried_evidence_sink=recs.append)
        self.assertEqual(again.blockers, ()); self.assertEqual((len(recs) - n, recs[-1].verdict), (1, BR.UNAFFECTED))                                                                              # restoration records fresh evidence
        self.assertFalse(any(type(r).AUTHORITATIVE for r in recs))
        before = len(recs)
        with self.assertRaises(Refusal) as x: go("ml-B1", carried_evidence_sink=recs.append)                                                                                                         # sink without a supplier
        self.assertEqual(x.exception.code, "CARRIED_EVIDENCE_REQUIRES_HEALTH_SUPPLIER_HELD"); self.assertEqual(len(recs), before)
        self.assertIn("HEALTH_IMPACT_NOT_EVALUATED_FOR_REQUIRED_USE", go().blockers)                                                                                                                 # legacy no-supplier required-use blocker unchanged
    def test_a_request_the_consumers_own_issuance_validation_refuses_emits_no_record_and_does_not_consult_the_supplier(self):
        pb, fkb, cob = self._feature("mom4", 2)
        rb = cob.accept_and_publish(pb, supplied(feature_id=FB), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=AP, accept_fn=self.acc)
        self.c.declare_ancestry_complete(fkb.key(), "src")
        reg = GL.GenerationRegistry(); wf = WF.GenerationAuthority(reg, {"MANIFEST_WRITER": {"w1"}, "FINALIZER": {"f1"}}, "TEST-LABELS-NOT-PRINCIPALS")
        wf.write_manifest("w1", man("G1")); wf.finalize("f1", "G1", 10, "cert")
        dsr = DM.DatasetRegistry({"w"}, "TEST-GRANT-LABEL"); auth = DA.DatasetAuthority(dsr, reg); dsr.register("w", ds("D1")); auth.declare_union("w", "D1", ())
        eb, ob = self._ml(cob, fkb, rb, "B1", FB, "BIND-B1"); recs = []; reads = []
        sup = ml_supplier(eb); sup._failed = lambda: reads.append(1) or ()
        j = self.joins(eb, "BIND-B1", "D1", "G1", reg.manifest_of("G1"), reg); cat = {(eb.feature_id.hex(), eb.feature_version): ("d", "f", "g")}
        path = CP.MLConsumerPath(gateway=cob.gateway, final_store=cob.gateway.final_store, authority=auth, generations=reg, writer=wf, tables=T)
        kw = dict(row_id="row-B1", generation_ref=R("gen"), generation_manifest_id="G1", event=ev(100), request_start_ts=100, fence=10, eligibility_reason=NONE_, exclusion_reason_for_missing=lambda x: EXCL, catalog_snapshot=cat, joins=j, health=sup, carried_evidence_sink=recs.append)
        with self.assertRaises(Refusal): path.consume("w", ds("D1"), eb, ob, "ml-NEVER-ISSUED", **kw)                                                                                              # foreign / unissued request id
        with self.assertRaises(Refusal): path.consume("not-granted", ds("D1"), eb, ob, "ml-B1", **kw)                                                                                              # caller the authority does not grant
        self.assertEqual((recs, reads), ([], []))
        self.assertEqual(path.consume("w", ds("D1"), eb, ob, "ml-B1", **kw).blockers, ()); self.assertEqual((len(recs), len(reads)), (1, 1))                                                         # genuine own request: consulted once, recorded once
if __name__ == "__main__": unittest.main()
