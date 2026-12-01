"""R56 B17: OPTIONAL SUPPLIED actual-run composer/evaluator provenance (Blueprint p9566 = UFV2 p162, carried by V3 p106/V4 p49) on the EXISTING VerificationResult -> TrackerPipeline route. NOT attestation: opaque strings, no canonical layout/codec/hash rule/currentness; real attestation, source-owner principal and environment INSTANCES stay HELD."""
import dataclasses, unittest
from stage_a.tracker.quant_intake_adapter import admit
from stage_a.tracker import run_provenance as RP
from tests.trk_stage_a.fixtures import package, momentum_manifest, SIM_CONF, Rig
PROV = dict(composer_code_sha="a" * 40, composer_environment="ENV-COMPOSER-OPAQUE", evaluator_code_sha="b" * 40, evaluator_environment="ENV-EVALUATOR-OPAQUE")
def run(src, **kw):
    rig = Rig(); p = package(momentum_manifest(), **kw); rig.issue(p)
    if src != "LEGACY": rig.pipe._provenance_source = src
    o = rig.pipe.run(p); ns = admit(p, accepted_fit_generations={}, conformance=SIM_CONF).feature_key.namespace()
    return o, rig, rig.journals.journal(ns).head().seq
genuine = lambda s: dict(s, **PROV)
class Provenance(unittest.TestCase):
    def test_a_record_echoing_THIS_run_and_carrying_the_four_provenance_fields_is_accepted_and_legacy_without_a_source_is_unchanged(self):
        seen = []; o, rig, h = run(lambda s: seen.append(dict(s)) or genuine(s)); self.assertTrue(o.accepted_ok, o.failures); self.assertEqual(h, 1)
        self.assertEqual(len(seen), 1); s = seen[0]; self.assertEqual((s["verification_hash"], s["materialization_hash"], s["manifest_hash"], s["attempt_id"]), (o.verification.result_hash, o.materialization["materialization_hash"], o.materialization["manifest_hash"], s["attempt_id"]))      # read ONCE, naming the ACTUAL run
        self.assertTrue(run("LEGACY")[0].accepted_ok)
    def test_missing_record_HELD_and_malformed_foreign_dependent_or_raising_evidence_refuse_before_acceptance_with_no_journal_effect(self):
        raising = lambda s: (_ for _ in ()).throw(RuntimeError())
        class D(dict): pass
        cases = [(lambda s: None, "RUN_PROVENANCE_HELD:NO_RECORD"), (raising, "RUN_PROVENANCE_SOURCE_RAISED"), (lambda s: D(genuine(s)), "RUN_PROVENANCE_MALFORMED"), (lambda s: [1], "RUN_PROVENANCE_MALFORMED"),
                 (lambda s: {k: v for k, v in genuine(s).items() if k != "evaluator_environment"}, "RUN_PROVENANCE_HELD:MISSING:evaluator_environment"), (lambda s: dict(genuine(s), composer_code_sha=""), "RUN_PROVENANCE_HELD:MISSING:composer_code_sha"),
                 (lambda s: dict(genuine(s), evaluator_code_sha=123), "RUN_PROVENANCE_MALFORMED"), (lambda s: dict(genuine(s), evaluator_code_sha=PROV["composer_code_sha"]), "RUN_PROVENANCE_EVALUATOR_NOT_INDEPENDENT_OF_COMPOSER")]
        for k in RP.SUBJECT_KEYS: cases.append((lambda s, k=k: dict(genuine(s), **{k: "x" * 8}), "RUN_PROVENANCE_FOREIGN_TO_THIS_RUN:" + k))                      # a record of ANOTHER run/attempt/build/verification/materialization
        for src, code in cases:
            o, rig, h = run(src); self.assertFalse(o.accepted_ok, code); self.assertIn(("RUN_PROVENANCE", code), o.failures, (code, o.failures)); self.assertEqual(h, 0, code)      # nothing accepted, no journal record
        self.assertTrue(run(genuine)[0].accepted_ok)                                                                                                                                     # exact restoration with the genuine record
    def test_a_package_that_names_no_build_cannot_state_the_relation_and_is_HELD_not_defaulted(self):
        p = package(momentum_manifest()); self.assertTrue(p.build_output.get("BUILDER_BUILD_ID"))
        self.assertEqual(RP.check_run_provenance({"attempt_id": "a", "build_id": None, "manifest_hash": "m", "verification_hash": "v", "materialization_hash": "x"}, genuine), ["RUN_PROVENANCE_SUBJECT_NOT_DERIVABLE_HELD"])
    def test_a_non_callable_port_is_refused_at_construction(self):
        from stage_a.errors import Refusal
        with self.assertRaises(Refusal) as e: Rig().pipe.__class__(store=None, claims=None, journals=None, clock=None, events=None, provenance_source=3)
        self.assertEqual(e.exception.code, "PIPELINE_PROVENANCE_PORT_INVALID")
if __name__ == "__main__": unittest.main()
